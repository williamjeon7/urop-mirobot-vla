"""Measure the Mirobot's limits (X·Y·Z axes, horizontal radius per height, A·B·C angles) and film both D405.

배경: 11/10 T9 초록 (매트 13, 26)에서 자동 경로가 맨 위 높이 Z 230.72 에서 옆으로 가다 로봇이 다음 명령을
거부했다(E118 The given location is outside the workspace). 11/06 끝점 탐색(docs/W10/README.md#doc-deploy-mirobot 6절:
홈에서 축 하나씩 — Z 66–280, X 140–270 (Y 0), Y ±180 (X 200))은 정한 값까지만 가 봤고, 높이별 수평 반경은
재지 않았다. 같은 방식(홈에서 축 하나씩)으로 로봇이 거부할 때까지 가고, 높이별 반경과 자세각을 더 잰다.
결과: docs/W11/README.md#doc-reach-limit

방법: 선 하나마다 시작점에서 2 mm(각도는 2°)씩 나가며 G0 을 보낸다. 로봇이 거부(Error)하면 마지막 성공 위치부터
0.5 mm(0.5°)씩 다시 재 한계를 정한다. 각 이동은 Idle·목표 1 mm/1° 안을 확인한다. Alarm·응답 없음이면 모두 멈춘다.
선이 끝나면 시작점으로 돌아가고, 전체가 끝나면 초기 자세로 돌아간다.
로봇이 거부하지 않아도 멈추는 곳(안전 상한): −Z 는 Z 66 mm(매트에 닿는 높이, 11/06), −X 는 X 80 mm,
옆으로 쓰는 높이는 Z 110.72 이상(블록 위), 자세각 ±90°.

    docs/W9/.venv/Scripts/python.exe docs/W11/probe_reach.py --port COM6 --out docs/W11/data/reach_probe.csv \
        --video-dir docs/W11

영상: <video-dir>/mirobot_camera_limit_wrist.mp4, mirobot_camera_limit_external.mp4 (아래에 현재 명령·마지막 결과).
"""
from __future__ import annotations

import argparse
import csv
import math
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.probe_mirobot import fields, find_field, is_error, is_ok, is_status, state_of  # noqa: E402

INITIAL = (198.67, 0.0, 230.72, 0.0, 0.0, 0.0)
HEIGHTS = (230.72, 190.72, 150.72, 110.72)          # sideways sweeps stay above the blocks
THETAS = (-50, -40, -30, -20, -10, 0, 10, 20, 30, 40, 50)
X_MIN_CAP, Z_FLOOR, ANGLE_CAP = 80.0, 66.0, 90.0    # safety caps, not robot refusals
R_START = 240.0                                     # radial lines start here (reached at every height)


def pose6(p):
    return tuple(p) + (0.0,)*(6-len(p))


class Robot:
    def __init__(self, port, status_hook=None):
        import serial
        self.ser = serial.Serial(port=port, baudrate=115200, timeout=0.05)
        self.hook = status_hook or (lambda text: None)
        time.sleep(2)
        self.ser.reset_input_buffer()

    def line(self, timeout):
        end = time.perf_counter() + timeout
        buf = b''
        while time.perf_counter() < end:
            buf += self.ser.readline()
            if buf.endswith(b'\n'):
                return buf.decode('utf-8', errors='replace').strip()
        return None

    def status(self):
        self.ser.write(b'?\n')
        end = time.perf_counter() + 1.0
        while time.perf_counter() < end:
            text = self.line(0.3)
            if text and is_status(text):
                cart = find_field(fields(text), 'Cartesian')
                return state_of(text), cart[:6] if cart else None
        raise TimeoutError('no status reply')

    def command(self, text, timeout=5.0):
        """'ok' or the error line; raises on silence."""
        self.ser.write((text + '\n').encode('ascii'))
        end = time.perf_counter() + timeout
        while time.perf_counter() < end:
            reply = self.line(0.5)
            if not reply:
                continue
            if is_ok(reply):
                return 'ok'
            if is_error(reply):
                return reply
        raise TimeoutError(f'no reply to {text}')

    def move(self, p):
        """(True, pose) when the arm is Idle within 1 mm / 1 deg of p; (False, reason) when refused."""
        p = pose6(p)
        x, y, z, a, b, c = p
        text = f'X{x:.1f} Y{y:.1f} Z{z:.1f} A{a:.1f} B{b:.1f} C{c:.1f}'
        self.hook(f'G0 {text}')
        reply = self.command(f'G0 X{x:.3f} Y{y:.3f} Z{z:.3f} A{a:.3f} B{b:.3f} C{c:.3f}')
        if reply != 'ok':
            self.hook(f'REFUSED {text}: {reply}')
            return False, reply
        end = time.perf_counter() + 15
        while time.perf_counter() < end:
            state, cart = self.status()
            if state.lower() == 'alarm':
                raise RuntimeError(f'Alarm at {cart}')
            if (state.lower() == 'idle' and cart and math.dist(cart[:3], p[:3]) <= 1.0 and
                    max(abs((u-v+180) % 360-180) for u, v in zip(cart[3:], p[3:])) <= 1.0):
                return True, cart
            time.sleep(0.05)
        state, cart = self.status()
        return False, f'not at goal: {state} {cart}'


def probe_line(robot, kind, name, origin, unit, s_max, coarse=2.0, fine=0.5, log=print):
    """Walk origin + unit*s outward until the robot refuses (or s_max); return the last reached point."""
    origin, unit = pose6(origin), pose6(unit)
    at = lambda s: tuple(o + u*s for o, u in zip(origin, unit))
    ok, info = robot.move(at(0.0))
    if not ok:
        log(f'{name:30s} start point refused: {info}')
        return dict(kind=kind, line=name, x=None, y=None, z=None, a=None, b=None, c=None, radius_mm=None,
                    travel=None, refused_travel=0.0, limited_by='start refused', reason=info)
    good, reason = 0.0, None
    while good + coarse <= s_max + 1e-9:
        ok, info = robot.move(at(good + coarse))
        if not ok:
            reason = info
            break
        good += coarse
    refused = None
    if reason is not None:
        robot.move(at(good))
        refused = good + coarse
        while good + fine < refused - 1e-9:
            ok, info = robot.move(at(good + fine))
            if not ok:
                refused, reason = good + fine, info
                break
            good += fine
    robot.move(at(0.0))
    x, y, z, a, b, c = at(good)
    row = dict(kind=kind, line=name, x=round(x, 2), y=round(y, 2), z=round(z, 2), a=round(a, 2), b=round(b, 2),
               c=round(c, 2), radius_mm=round(math.hypot(x, y), 2), travel=good, refused_travel=refused,
               limited_by='robot' if refused is not None else f'safety cap {s_max:g}', reason=reason)
    log(f'{name:30s} reach X {x:7.2f} Y {y:7.2f} Z {z:7.2f} A {a:6.1f} B {b:6.1f} C {c:6.1f} '
        f'(r {row["radius_mm"]:6.1f}) {row["limited_by"]}')
    return row


class Film:
    """Each D405 into its own MP4, with the current command and last result written under the image."""

    NAMES = dict(wrist='mirobot_camera_limit_wrist.mp4', external='mirobot_camera_limit_external.mp4')

    def __init__(self, folder, fps=15):
        import pyrealsense2 as rs
        from docs.W9.d405.capture import Stream, open_stream
        from docs.W9.d405.color_calibration import load_profile
        self.folder, self.fps = Path(folder), fps
        self.text, self.last = 'start', ''
        self.stop = threading.Event()
        self.latest = {}
        cal = Path('docs/W9/data/calibration')
        self.streams = [Stream('wrist', '262422272124', Path('.'), load_profile(cal/'classic_mini.json')),
                        Stream('external', '262422270733', Path('.'), load_profile(cal/'classic_mini_270733.json'))]
        for s in self.streams:
            open_stream(rs, s, 640, 480, 30)
        self.work = Path(tempfile.mkdtemp(prefix='reach_video_'))
        self.threads = [threading.Thread(target=self.grab, args=(s,)) for s in self.streams]
        self.threads.append(threading.Thread(target=self.write))
        for t in self.threads:
            t.start()

    def grab(self, stream):
        import numpy as np
        while not self.stop.is_set():
            frame = stream.pipe.wait_for_frames(2000).get_color_frame()
            if frame:
                self.latest[stream.name] = np.asanyarray(frame.get_data()).copy()

    def write(self):
        import cv2
        from docs.W9.d405.color_calibration import apply_rgb
        writers = {s.name: cv2.VideoWriter(str(self.work/f'{s.name}.mp4'), cv2.VideoWriter_fourcc(*'mp4v'),
                                           self.fps, (640, 560)) for s in self.streams}
        start, n = time.perf_counter(), 0
        while not self.stop.is_set():
            time.sleep(max(0.0, start + n/self.fps - time.perf_counter()))
            if len(self.latest) < 2:
                time.sleep(0.02)
                continue
            for s in self.streams:  # both files get a frame at the same instant
                view = cv2.cvtColor(apply_rgb(self.latest[s.name], s.color_profile), cv2.COLOR_RGB2BGR)
                view = cv2.copyMakeBorder(view, 0, 80, 0, 0, cv2.BORDER_CONSTANT, value=(25, 25, 25))
                cv2.putText(view, f'{s.name} {s.serial}', (10, 24), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 255, 255), 2)
                cv2.putText(view, f't {time.perf_counter()-start:6.1f}s  {self.text}'[:95], (8, 505),
                            cv2.FONT_HERSHEY_SIMPLEX, .42, (255, 255, 255), 1, cv2.LINE_AA)
                cv2.putText(view, self.last[:95], (8, 540), cv2.FONT_HERSHEY_SIMPLEX, .42, (120, 255, 120), 1,
                            cv2.LINE_AA)
                writers[s.name].write(view)
            n += 1
        for w in writers.values():
            w.release()

    def close(self):
        self.stop.set()
        for t in self.threads:
            t.join(timeout=10)
        for s in self.streams:
            s.pipe.stop()
        self.folder.mkdir(parents=True, exist_ok=True)
        for name, filename in self.NAMES.items():
            shutil.copyfile(self.work/f'{name}.mp4', self.folder/filename)
            print('video', self.folder/filename)


def plan(heights, thetas):
    """(kind, name, origin, unit, max travel) in the order the arm runs them."""
    x0, y0, ztop = INITIAL[:3]
    lines = [  # 11/06 방식: 홈에서 축 하나씩
        ('axis', '+X (Y 0, Z 230.72)', INITIAL, (1, 0, 0), 200.0),
        ('axis', '-X (Y 0, Z 230.72)', INITIAL, (-1, 0, 0), x0 - X_MIN_CAP),
        ('axis', '+Y (X 198.67, Z 230.72)', INITIAL, (0, 1, 0), 400.0),
        ('axis', '-Y (X 198.67, Z 230.72)', INITIAL, (0, -1, 0), 400.0),
        ('axis', '+Z (X 198.67, Y 0)', INITIAL, (0, 0, 1), 250.0),
    ]
    for axis, letter in ((3, 'A'), (4, 'B'), (5, 'C')):
        for sign in (1, -1):
            unit = [0.0]*6
            unit[axis] = sign
            lines.append(('angle', f'{"+" if sign > 0 else "-"}{letter} (home)', INITIAL, tuple(unit), ANGLE_CAP))
    for z in heights:
        for t in thetas:
            r = math.radians(t)
            lines.append(('radial', f'radial {t:+d} deg (Z {z:.2f})', (R_START*math.cos(r), R_START*math.sin(r), z),
                          (math.cos(r), math.sin(r), 0), 160.0))
        if z != ztop:
            lines += [('axis', f'+Y (X 198.67, Z {z:.2f})', (x0, 0.0, z), (0, 1, 0), 400.0),
                      ('axis', f'-Y (X 198.67, Z {z:.2f})', (x0, 0.0, z), (0, -1, 0), 400.0)]
    # down: away from the blocks (mat 가로 ~6, 세로 20.5), stop where the gripper meets the mat
    lines.append(('axis', '-Z (X 198.67, Y 60)', (x0, 60.0, ztop), (0, 0, -1), ztop - Z_FLOOR))
    return lines


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--port', required=True)
    p.add_argument('--out', type=Path, required=True, help='CSV of the limits')
    p.add_argument('--video-dir', type=Path, help='Film both D405 into <dir>/mirobot_camera_limit_{wrist,external}.mp4')
    p.add_argument('--z', type=float, nargs='+', default=list(HEIGHTS))
    p.add_argument('--theta', type=int, nargs='+', default=list(THETAS))
    a = p.parse_args()
    if min(a.z) < 100:
        p.error('Sideways sweeps below Z 100 can hit the blocks; use --z 100 or higher.')
    film = Film(a.video_dir) if a.video_dir else None
    hook = (lambda text: setattr(film, 'text', text)) if film else None
    robot = Robot(a.port, hook)
    rows = []
    try:
        state, cart = robot.status()
        if state.lower() != 'idle' or math.dist(cart[:3], INITIAL[:3]) > 2:
            raise SystemExit(f'Start at the initial pose (home first): {state} {cart}')
        a.out.parent.mkdir(parents=True, exist_ok=True)
        current_z = INITIAL[2]
        for kind, name, origin, unit, s_max in plan(a.z, a.theta):
            if abs(origin[2] - current_z) > 1e-6:  # change height straight up/down at X 240, Y 0
                robot.move((R_START, 0.0, current_z))
                robot.move((R_START, 0.0, origin[2]))
                current_z = origin[2]
            row = probe_line(robot, kind, name, origin, unit, s_max)
            rows.append(row)
            if film:
                film.last = (f'{name}: X {row["x"]} Y {row["y"]} Z {row["z"]} r {row["radius_mm"]} '
                             f'({row["limited_by"]})')
            with a.out.open('w', newline='', encoding='utf-8') as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
    finally:
        try:
            state, cart = robot.status()
            if cart and cart[2] < INITIAL[2] - 1:
                robot.move((cart[0], cart[1], INITIAL[2]))
            robot.move(INITIAL)
        finally:
            robot.ser.close()
            if film:
                film.close()
    print('saved', a.out)


if __name__ == '__main__':
    main()
