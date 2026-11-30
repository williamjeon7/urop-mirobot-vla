"""Automatic pick recording: press the keys a person pressed in W10, computed from the measured blocks.

배경: W11 데이터 수집 자동화(docs/W11/README.md#doc-auto-collect). 사람 조작 스크립트(robot/inverse_kinematics.py)와 teleop
기록 코드는 그대로 두고, 키보드만 계산된 키를 누르는 객체(AutoKeyboard)로 바꾼다. 그래서 명령 생성·robot.jsonl
기록·자동 종료·저장이 사람 시연과 같은 코드로 돈다.

No serial port or camera opens just by importing this file.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import threading
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from common.workspace import MIROBOT_CARTESIAN_LIMITS_MM

COLORS = ('red', 'green', 'blue')
INITIAL_POSE = (198.67, 0.0, 230.72, 0.0, 0.0, 0.0)  # robot/inverse_kinematics.py initial G0
STEP_MM = 5.0                                         # robot/inverse_kinematics.py step_linear
CLOSE_Z = 70.72                                       # D6 (11/10)
# W10 90 demos: closing X·Y (mm) from layout.json `blocks` (cm). docs/W11/README.md#doc-auto-collect 4-2
FIT_X = (9.87, 292.7)
FIT_Y = (10.15, -3.6)
# W10 medians (s) before the first press of each run, docs/W11/README.md#doc-auto-collect 4-4. Presses inside a run
# need no delay: the script loop (ok wait + 0.1 s sleep) already gives the human 0.17 s interval.
GAPS_S = dict(start=1.09, y_to_x=0.74, to_down=0.84, down_to_close=0.61, close_to_lift=0.76)
PLACE_START_S = 0.3   # after the recording ends, before lowering the block back (D7; not from W10)
W10_PAPER_RANGE_CM = dict(x=(18.0, 27.0), y=(-10.0, 14.0))  # 세로·가로 covered by W10 and the fit
YAW_WARN_DEG = 10.0   # the automatic path never turns the wrist
# The path moves X·Y at the initial height Z 230.72 before going down, where the arm reaches least far.
# Measured 11/10 (docs/W11/README.md#doc-reach-limit): at Z 230.72 every direction reaches 277.0 mm from the base axis and
# 277.5 mm is refused (E118); lower heights reach 293-301 mm. The X/Y box in common/workspace.py misses this corner.
TOP_REACH_MM = 277.0
# --wide (11/15, Mirobot_data/W11/COLLECT_WIDE.md): blocks the path above cannot reach. A target whose path
# corners lie beyond TOP_REACH_MM is approached lower: 16 down keys to Z 150.72, where the arm reaches farthest
# (301.0 mm measured, docs/W11/README.md#doc-reach-limit), then Y, then X, then the remaining down keys. The lift after the
# close stops at Z 150.72 again, and the return pulls X and Y in at that height before rising (teleop far_return).
WIDE_TRANSIT_STEPS = 16
WIDE_TRANSIT_Z = round(INITIAL_POSE[2] - STEP_MM*WIDE_TRANSIT_STEPS, 2)   # 150.72
WIDE_TRANSIT_REACH_MM = 299.0   # 2 mm inside the measured 301.0
# Measured 11/15 by carrying a block to the limits (docs/W11/verify_place_range.py, Mirobot_data/W11/WORKSPACE_RANGE.md):
# at the closing height the arm placed blocks at radius 284-286 mm in every direction and refused 288-290 mm
# (Error,A102,Soft limit:Y). -Y: the Y-then-X path turns at (198.67, Y) at Z 150.72, which must stay inside
# WIDE_TRANSIT_REACH_MM: |Y| <= 223 -> -220. +Y ends at mat 가로 14: beyond it the robot's own cable dragged the
# block 7 cm (11/15); FIT_Y gives 138.5 mm there, the 5 mm key cell Y 140. X >= 145: the front inner limit is
# radius 140 mm (130 refused), and beside the base the axis-aligned key path cannot get round the base.
WIDE_GRASP_REACH_MM = 280.0
WIDE_LIMITS_MM = ((145.0, WIDE_GRASP_REACH_MM), (-220.0, 140.0), MIROBOT_CARTESIAN_LIMITS_MM[2])
WIDE_GAPS_S = dict(down_to_side=0.84)   # before the first sideways press after the 16 down keys (= to_down)
FAR_RETURN = dict(beyond_mm=TOP_REACH_MM, z_mm=WIDE_TRANSIT_Z)   # teleop.TeleopSession(far_return=...)
AUTO_SOURCE = 'auto_wrist_camera_initial_pose'        # common/block_layout.estimate_layout
STEP_KEYS = dict(x=('w', 's'), y=('a', 'd'), z=('up', 'down'))  # (+, -), Mirobot_data/README.md table
MOTION_KEYS = {'w', 's', 'a', 'd', 'up', 'down', 'left', 'right', 'q'}
KEY_WORDS = dict(w='w(앞)', s='s(뒤)', a='a(왼쪽)', d='d(오른쪽)', up='up', down='down', right='닫기')


class AutoStop(RuntimeError):
    """Esc or cancel. teleop.run marks an open take abnormal and closes the serial port."""


def grid_steps(value, origin):
    return math.floor((value - origin) / STEP_MM + 0.5)


def close_z_steps(close_z):
    """Down presses from the initial height; only 230.72 - 5k is reachable with keys (D6)."""
    steps = (INITIAL_POSE[2] - close_z) / STEP_MM
    if not math.isfinite(close_z) or abs(steps - round(steps)) > 1e-6 or round(steps) < 1:
        raise ValueError(f'close Z {close_z} is not reachable with 5 mm keys from Z {INITIAL_POSE[2]}; '
                         f'use {INITIAL_POSE[2]} - 5k such as 70.72')
    zmin = MIROBOT_CARTESIAN_LIMITS_MM[2][0]
    if close_z < zmin:
        raise ValueError(f'close Z {close_z} is below the safe floor {zmin} mm (common/workspace.py)')
    return int(round(steps))


@dataclass(frozen=True)
class Plan:
    color: str
    block_cm: tuple       # layout.json `blocks` frame (x = 세로 - 30, y = 가로)
    fitted_mm: tuple      # FIT_X / FIT_Y before rounding
    target_mm: tuple      # X, Y on the 5 mm grid, close Z
    y_steps: int          # + = a (left)
    x_steps: int          # + = w (away from the robot)
    down_steps: int
    pre_down_steps: int = 0   # --wide far target: down keys before the sideways moves (to Z 150.72)

    @property
    def lift_steps(self):
        """Most up presses after the close: back to the height the sideways moves used."""
        return self.down_steps - self.pre_down_steps

    def segments(self):
        """Recording keys in order: (key, presses, gap name before the first press)."""
        runs = []
        if self.pre_down_steps:
            runs.append(('down', self.pre_down_steps, 'start'))
        side = 'down_to_side' if runs else 'start'
        if self.y_steps:
            runs.append((STEP_KEYS['y'][self.y_steps < 0], abs(self.y_steps), side))
            side = 'y_to_x'
        if self.x_steps:
            runs.append((STEP_KEYS['x'][self.x_steps < 0], abs(self.x_steps), side))
        runs.append(('down', self.down_steps - self.pre_down_steps, 'to_down' if runs else 'start'))
        runs.append(('right', 1, 'down_to_close'))
        return runs

    def as_dict(self):
        doc = dict(asdict(self), segments=[list(s) for s in self.segments()])
        if not self.pre_down_steps:
            del doc['pre_down_steps']   # a path without the wide detour is recorded with the same fields as before
        return doc


def plan_pick(color, block_cm, close_z=CLOSE_Z, limits=None, fit=(FIT_X, FIT_Y), wide=False):
    """fit: ((a, b) for X, (c, d) for Y); other fits only for checks such as docs/W11/step3_holdout.py.

    wide=False: the W10–W11 path and limits (common/workspace.py box, 277 mm at the top height).
    wide=True: WIDE_LIMITS_MM and WIDE_GRASP_REACH_MM. A target inside the 277 mm gets the same path as
    wide=False; one beyond it gets pre_down_steps (see WIDE_TRANSIT_STEPS).
    """
    if limits is None:
        limits = WIDE_LIMITS_MM if wide else MIROBOT_CARTESIAN_LIMITS_MM
    x_cm, y_cm = (float(v) for v in block_cm)
    (ax, bx), (ay, by) = fit
    fitted = (ax*x_cm + bx, ay*y_cm + by)
    down = close_z_steps(close_z)
    xs, ys = grid_steps(fitted[0], INITIAL_POSE[0]), grid_steps(fitted[1], INITIAL_POSE[1])
    target = (round(INITIAL_POSE[0] + STEP_MM*xs, 2), round(INITIAL_POSE[1] + STEP_MM*ys, 2), round(close_z, 2))
    for value, (lo, hi), name in zip(target, limits, 'XYZ'):
        if not lo <= value <= hi:
            raise ValueError(f'{color}: target {name} {value} mm is outside the safe range {lo}..{hi} mm '
                             + ('(--wide, auto_pick.WIDE_LIMITS_MM)' if wide else '(common/workspace.py)'))
    # Y first at the initial X, then X: both corners of the path must be reachable at the height it moves sideways.
    corners = ((INITIAL_POSE[0], target[1]), target[:2])
    pre_down = 0
    if wide:
        radius = math.hypot(*target[:2])
        if radius > WIDE_GRASP_REACH_MM:
            raise ValueError(f'{color}: target X {target[0]:.2f} Y {target[1]:.2f} is {radius:.1f} mm from the base '
                             f'axis, beyond the {WIDE_GRASP_REACH_MM:g} mm the arm reaches at the closing height '
                             '(--wide). Move the block closer to the robot.')
        if any(math.hypot(x, y) > TOP_REACH_MM for x, y in corners):
            pre_down = WIDE_TRANSIT_STEPS
            if down <= pre_down:
                raise ValueError(f'{color}: close Z {close_z} is not below Z {WIDE_TRANSIT_Z}, the height the '
                                 '--wide path moves sideways at.')
            for x, y in corners:
                if math.hypot(x, y) > WIDE_TRANSIT_REACH_MM:
                    raise ValueError(f'{color}: path point X {x:.2f} Y {y:.2f} at Z {WIDE_TRANSIT_Z} is '
                                     f'{math.hypot(x, y):.1f} mm from the base axis, beyond the '
                                     f'{WIDE_TRANSIT_REACH_MM:g} mm used at that height (--wide).')
    else:
        for x, y in corners:
            if math.hypot(x, y) > TOP_REACH_MM:
                raise ValueError(f'{color}: path point X {x:.2f} Y {y:.2f} at Z {INITIAL_POSE[2]} is '
                                 f'{math.hypot(x, y):.1f} mm from the base axis, beyond the {TOP_REACH_MM:g} mm the '
                                 'arm reaches at that height. Move the block closer to the robot or nearer the '
                                 'centre line.')
    return Plan(color, (x_cm, y_cm), tuple(round(v, 2) for v in fitted), target, ys, xs, down, pre_down)


def layout_problems(doc, color):
    """(errors that block the run, warnings to read before Enter) for an estimate_layout document."""
    errors, warnings = [], []
    if doc.get('source') != AUTO_SOURCE:
        errors.append(f"not measured: {doc.get('errors') or doc.get('source')}")
    for name, reason in (doc.get('errors') or {}).items():
        if doc.get('source') == AUTO_SOURCE:
            errors.append(f'{name}: {reason}')
    for c in COLORS:
        paper = (doc.get('paper_xy_cm') or {}).get(c)
        if paper is None:
            continue
        (xlo, xhi), (ylo, yhi) = W10_PAPER_RANGE_CM['x'], W10_PAPER_RANGE_CM['y']
        if not (xlo <= paper[0] <= xhi and ylo <= paper[1] <= yhi):
            warnings.append(f'{c}: 매트 (가로 {paper[1]:.1f}, 세로 {paper[0]:.1f}) cm 가 W10 범위 '
                            f'(가로 {ylo:g}..{yhi:g}, 세로 {xlo:g}..{xhi:g}) 밖 — 변환식을 확인하지 않은 곳')
    yaw = (doc.get('yaw_mod_90_deg') or {}).get(color)
    if yaw is not None and min(yaw, 90 - yaw) > YAW_WARN_DEG:
        warnings.append(f'{color}: 블록이 {min(yaw, 90 - yaw):.0f}° 돌아가 있음 — 자동 경로는 손목을 돌리지 않는다')
    return errors, warnings


def describe(plan, doc, gripper_seconds):
    mat = doc.get('blocks_mat_cm') or {}
    lines = ['[auto] 측정 매트 (가로, 세로) cm: ' + '  '.join(
        f'{c} ({mat[c][0]:.1f}, {mat[c][1]:.1f})' if mat.get(c) else f'{c} 없음' for c in COLORS)]
    x, y, z = plan.target_mm
    lines.append(f'[auto] 목표 {plan.color}: 식 X {plan.fitted_mm[0]:.2f} Y {plan.fitted_mm[1]:.2f} '
                 f'-> 5 mm 칸 X {x:.2f} Y {y:.2f}, 닫는 Z {z:.2f}')
    pose = list(INITIAL_POSE[:3])
    steps = []
    for key, count, _ in plan.segments():
        if key == 'right':
            steps.append('닫기')
            continue
        axis = next(a for a, keys in STEP_KEYS.items() if key in keys)
        i = 'xyz'.index(axis)
        start = pose[i]
        pose[i] += STEP_MM*count*(1 if key == STEP_KEYS[axis][0] else -1)
        steps.append(f'{KEY_WORDS[key]} {count}번 ({axis.upper()} {start:g} -> {pose[i]:g})')
    if plan.pre_down_steps:
        lines.insert(2, f'[auto] 넓은 범위: 목표가 베이스 축에서 {math.hypot(x, y):.1f} mm — 초기 높이에서는 '
                        f'{TOP_REACH_MM:g} mm 까지만 닿아 Z {WIDE_TRANSIT_Z:g} 로 먼저 내려가 옆으로 간다')
        lines.append('[auto] 녹화: ' + ' -> '.join(steps) + f' -> up (Z {WIDE_TRANSIT_Z:g} 까지, 첫 올리기 3초 뒤 녹화 끝)')
        lines.append(f'[auto] 녹화 뒤 (D7): down 으로 Z {z:.2f} -> 열기 -> {gripper_seconds:g}초 -> '
                     f'Z {WIDE_TRANSIT_Z:g} -> X {INITIAL_POSE[0]:g} -> Y {INITIAL_POSE[1]:g} -> '
                     f'Z {INITIAL_POSE[2]:g} -> 초기 자세')
        return '\n'.join(lines)
    lines.append('[auto] 녹화: ' + ' -> '.join(steps) + ' -> up (첫 올리기 3초 뒤 녹화 끝)')
    lines.append(f'[auto] 녹화 뒤 (D7): down 으로 Z {z:.2f} -> 열기 -> {gripper_seconds:g}초 -> '
                 f'Z {INITIAL_POSE[2]:g} -> 초기 자세')
    return '\n'.join(lines)


def drain_typed_ahead():
    """Drop keys typed before the prompt: an Enter pressed during start-up must not confirm a plan unread.

    L31_blue (11/10) was confirmed 0.02 s after the measurement by such an Enter (docs/W11/README.md#doc-auto-collect 7-3).
    """
    try:
        if os.name == 'nt':
            import msvcrt
            while msvcrt.kbhit():
                msvcrt.getwch()
        elif sys.stdin.isatty():
            import termios
            termios.tcflush(sys.stdin.fileno(), termios.TCIFLUSH)
    except (ImportError, OSError, ValueError):
        pass


def ask_terminal(text, can_run=True):
    drain_typed_ahead()
    print(text, flush=True)
    prompt = ('[auto] 터미널에서 Enter = 실행, r = 다시 측정, q = 취소: ' if can_run else
              '[auto] r = 다시 측정, q = 취소: ')
    while True:
        answer = input(prompt).strip().lower()
        if answer == '' and can_run:
            return 'run'
        if answer == 'r':
            return 'again'
        if answer == 'q':
            return 'quit'


def ask_unattended(retries=5, retry_s=3.0, say=print, wait=time.sleep):
    """capture.py --yes: the answer a person would type, for runs nobody watches.

    A good measurement runs without Enter (warnings are printed, they never block). A failed one is measured
    again up to `retries` times, `retry_s` apart (one wrist frame sometimes splits a block into two blobs), and
    then the run is cancelled before the arm leaves the initial pose. A RESET continues with a new take.
    """
    failed = [0]

    def ask(text, can_run=True):
        say(text, flush=True)
        if can_run:
            failed[0] = 0
            say('[auto] --yes: Enter 를 기다리지 않고 실행한다.', flush=True)
            return 'run'
        failed[0] += 1
        if failed[0] > retries:
            say(f'[auto] --yes: 측정이 {failed[0]}번 실패해 취소한다.', flush=True)
            return 'quit'
        say(f'[auto] --yes: {retry_s:g}초 뒤 다시 측정한다 ({failed[0]}/{retries}).', flush=True)
        wait(retry_s)
        return 'again'
    return ask


class LatestFrame:
    """Newest raw RGB frame from the camera thread, for the measurement at the initial pose."""

    def __init__(self):
        self.condition = threading.Condition()
        self.t_ns, self.rgb = None, None

    def update(self, t_ns, rgb):
        with self.condition:
            self.t_ns, self.rgb = t_ns, rgb.copy()
            self.condition.notify_all()

    def newer_than(self, t_ns, timeout=3.0):
        with self.condition:
            if not self.condition.wait_for(lambda: self.t_ns is not None and self.t_ns > t_ns, timeout):
                raise TimeoutError('No new camera frame for the block measurement.')
            return self.rgb


def frame_measure(latest, latest_external=None):
    """measure(cart6) for AutoKeyboard: a frame taken after the robot settled -> estimate_layout.

    latest_external (11/15, --wide): the fixed external camera fills colours the wrist view misses
    (common/block_layout.fill_from_external)."""
    def measure(cart):
        from common.block_layout import estimate_layout, fill_from_external
        rgb = latest.newer_than(time.perf_counter_ns())
        doc = estimate_layout(rgb, list(cart))
        if latest_external is not None:
            fill_from_external(doc, latest_external.newer_than(time.perf_counter_ns()))
        return doc, rgb
    return measure


class PhysicalKeys:
    """Windows global keys (the `keyboard` package W10 teleop uses): Esc stops, F10 keeps RESET."""

    def __init__(self):
        import keyboard
        self.keyboard = keyboard
        self.stop = threading.Event()
        self.hook = keyboard.on_press_key('esc', lambda event: self.stop.set())

    def stop_requested(self):
        return self.stop.is_set()

    def is_pressed(self, key):
        return self.keyboard.is_pressed(key)

    def close(self):
        self.keyboard.unhook(self.hook)


RECORDING_PHASES = {'moves', 'lift', 'after', 'place', 'release', 'release_wait'}


class AutoKeyboard:
    """Keyboard object for robot/inverse_kinematics.py: one planned key per script tick.

    Flow (docs/W11/README.md#doc-auto-collect 2-3): open S40 at the initial pose -> measure -> print plan, wait Enter ->
    F8 -> Y -> X -> down -> close -> up until the 3 s tail ends -> down to the close Z, open, wait -> q
    (teleop rises to the initial height and returns to the initial pose).
    wide=True (capture.py --wide): plan_pick(wide=True). A far target goes down 16 keys before Y and X, lifts
    only back to Z 150.72, and teleop (far_return) pulls X and Y in at that height before rising.
    """

    def __init__(self, color, measure, close_z=CLOSE_Z, ask=ask_terminal, gaps=None, gripper_seconds=1.0,
                 physical=None, on_layout=None, clock=time.perf_counter, say=print, start_on_motion=False,
                 wide=False):
        if color not in COLORS:
            raise ValueError(f'color must be one of {COLORS}')
        close_z_steps(close_z)
        self.color, self.measure, self.close_z, self.ask = color, measure, close_z, ask
        self.wide = wide
        self.gaps = {**GAPS_S, **(WIDE_GAPS_S if wide else {}), **(gaps or {})}
        self.gripper_seconds, self.physical, self.on_layout = gripper_seconds, physical, on_layout
        self.clock, self.say = clock, say
        # start_on_motion: no F8; teleop starts recording at the first move command (multicamera_dataset.md)
        self.start_on_motion = start_on_motion
        self.take_seen = False  # this take's recording has started (a later not-started means RESET)
        self.session = None
        self.phase = 'open'
        self.keys = set()
        self.plan = self.layout = None
        self.measurements = self.resets = 0
        self.wait_until = self.last_press = self.f8_time = None
        self.run_index = self.run_done = self.lift_presses = 0

    def attach(self, session):
        self.session = session

    # keyboard interface used by teleop.tick() and the original script
    def poll(self):
        self.keys.clear()
        if self.physical is not None and self.physical.stop_requested():
            raise AutoStop('Esc: automatic run stopped (a 5 mm step already sent may still finish).')
        if self.session.started:
            self.take_seen = True
        if self.phase in RECORDING_PHASES and self.take_seen and not self.session.started:
            self._after_reset()
            return
        getattr(self, '_' + self.phase)(self.clock())

    def is_pressed(self, key):
        if key == 'f10':
            return self.physical is not None and bool(self.physical.is_pressed('f10'))
        if key not in self.keys:
            return False
        self.keys.discard(key)
        if key in MOTION_KEYS and self.phase in RECORDING_PHASES and self.take_seen and not self.session.started:
            return False  # RESET in this tick: never step away from the re-synced initial pose
        return True

    def press(self, key, now):
        self.keys.add(key)
        self.last_press = now

    # phases
    def _open(self, now):
        self.press('left', now)  # S40 before measuring, also after a RESET (docs/W11 4-5)
        self.wait_until = now + self.gripper_seconds
        self.phase = 'settle'

    def _settle(self, now):
        if now >= self.wait_until:
            self.phase = 'measure'
            self._measure(now)

    def _measure(self, now):
        goal = INITIAL_POSE
        cart = self.session.wait_idle_at(goal, timeout=30, what='Initial pose before the block measurement')
        doc, rgb = self.measure(cart)
        self.measurements += 1
        errors, warnings = layout_problems(doc, self.color)
        plan = None
        if not errors:
            try:
                plan = plan_pick(self.color, doc['blocks'][self.color], self.close_z, wide=self.wide)
            except ValueError as error:
                errors.append(str(error))
        if errors:
            text = '[auto] 블록 측정 실패 — 로봇을 움직이지 않는다:\n  ' + '\n  '.join(errors)
        else:
            text = describe(plan, doc, self.gripper_seconds)
        if warnings:
            text += '\n[auto] 주의:\n  ' + '\n  '.join(warnings)
        self.session.emit('auto_measure', number=self.measurements, cart=list(cart), source=doc.get('source'),
                          blocks=doc.get('blocks'), paper_xy_cm=doc.get('paper_xy_cm'),
                          yaw_mod_90_deg=doc.get('yaw_mod_90_deg'), errors=errors, warnings=warnings)
        choice = self.ask(text, can_run=not errors)
        if choice == 'quit':
            raise AutoStop('Cancelled before recording; the arm did not leave the initial pose.')
        if choice != 'run' or errors:
            self.phase = 'settle'  # 'again': measure a new frame on the next tick
            self.wait_until = self.clock()
            return
        self.plan, self.layout = plan, doc
        if self.on_layout:
            self.on_layout(doc, rgb, plan)
        self.session.emit('auto_plan', **plan.as_dict())
        self.phase = 'start'

    def _start(self, now):
        if not self.start_on_motion:
            self.press('f8', now)
        self.f8_time = now
        self.run_index = self.run_done = self.lift_presses = 0
        self.phase = 'moves'

    def _moves(self, now):
        runs = self.plan.segments()
        key, count, gap = runs[self.run_index]
        if self.run_done == 0:
            due = (self.f8_time if gap == 'start' else self.last_press) + self.gaps[gap]
            if now < due:
                return
        self.press(key, now)
        self.run_done += 1
        if self.run_done == count:
            self.run_index, self.run_done = self.run_index + 1, 0
            if self.run_index == len(runs):
                self.wait_until = now + self.gaps['close_to_lift']
                self.phase = 'lift'

    def _lift(self, now):
        if self.session.ended:
            self.phase = 'after'
            self.wait_until = now + PLACE_START_S
        elif now >= self.wait_until and self.lift_presses < self.plan.lift_steps:
            self.press('up', now)
            self.lift_presses += 1

    def _after(self, now):
        if self.session.close_time is None:  # ended before the close: nothing held
            self.phase = 'quit'
        elif now >= self.wait_until:
            self.phase = 'place'
            self._place(now)

    def _place(self, now):
        z = self.session.last_motion[2]
        if z > self.close_z + 1e-6:
            self.press('down', now)
            return
        x, y = self.session.last_motion[:2]
        goal = (x, y, self.close_z, 0.0, 0.0, 0.0)
        self.session.wait_idle_at(goal, timeout=30, what='Lowering the block back to the mat')
        self.session.emit('auto_place', pose=list(goal))
        self.phase = 'release'

    def _release(self, now):
        self.press('left', now)
        self.wait_until = now + self.gripper_seconds
        self.phase = 'release_wait'

    def _release_wait(self, now):
        if now >= self.wait_until:
            self.phase = 'quit'
            self._quit(now)

    def _quit(self, now):
        self.press('q', now)  # teleop: end_capture, rise to the initial height, initial pose, M30
        self.phase = 'done'

    def _done(self, now):
        pass

    def _after_reset(self):
        self.resets += 1
        self.take_seen = False
        self.phase = 'open'
        choice = self.ask('[auto] RESET — 이번 녹화를 지우고 초기 자세로 돌아왔다. 다음에 집게를 연다 '
                          '(S40). 집게에 블록이 있으면 손으로 받친다. 블록 배치를 확인한다.', can_run=True)
        if choice == 'quit':
            raise AutoStop('Cancelled after RESET.')

    def summary(self):
        doc = dict(mode='virtual_keyboard', doc='docs/W11/README.md#doc-auto-collect', close_z=self.close_z,
                   step_mm=STEP_MM, fit_mm_from_cm=dict(x=FIT_X, y=FIT_Y), gaps_s=self.gaps,
                   gripper_seconds=self.gripper_seconds, randomization=None,
                   recording_start='first motion command' if self.start_on_motion else 'F8 before the first gap',
                   after_recording='lower to close Z, open, rise, initial pose (D7)',
                   measurements=self.measurements, resets=self.resets,
                   plan=None if self.plan is None else self.plan.as_dict())
        if self.wide:
            far = bool(self.plan and self.plan.pre_down_steps)
            doc['wide'] = dict(doc='Mirobot_data/W11/COLLECT_WIDE.md', far_path=far, transit_z=WIDE_TRANSIT_Z,
                               transit_steps=WIDE_TRANSIT_STEPS, top_reach_mm=TOP_REACH_MM,
                               transit_reach_mm=WIDE_TRANSIT_REACH_MM, grasp_reach_mm=WIDE_GRASP_REACH_MM,
                               limits_mm=WIDE_LIMITS_MM)
            if far:
                doc['after_recording'] = ('lower to close Z, open, rise to the transit Z, X then Y back at that '
                                          'height, rise, initial pose')
        return doc


def write_auto_layout(out, doc, rgb, plan):
    """layout.json in the W10 dataset frame, marked as an automatic measurement; real_success waits for review."""
    from .capture_storage import write_image
    import cv2
    out = Path(out)
    camera = 'wrist_camera/' if (out/'wrist_camera').is_dir() else ''  # two cameras: wrist files in its folder
    write_image(out/f'{camera}auto_layout.png', cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    match = re.match(r'([A-Z]+\d+)_', out.name)  # L31_red (W11), T1_red (two cameras)
    layout = dict(layout_id=match.group(1) if match else out.name, target=plan.color, unit='cm',
                  blocks=doc['blocks'], blocks_mat_cm=doc['blocks_mat_cm'],
                  yaw_mod_90_deg=doc.get('yaw_mod_90_deg'),
                  photo=f'{camera}rgb/00000000.png',
                  measured_photo=f'{camera}auto_layout.png', estimated=True, source=doc['source'],
                  coordinate_frame=dict(id='paper_top_border_zero_Xup_Yleft_cm', robot_base_center_cm=[-30, 0]),
                  real_success=None, measured_at=datetime.now().astimezone().isoformat(timespec='seconds'),
                  auto_measurement=dict(paper_xy_cm=doc.get('paper_xy_cm'), fit_rms_px=doc.get('fit_rms_px'),
                                        errors=doc.get('errors'), estimation=doc.get('estimation'),
                                        external_paper_xy_cm=doc.get('external_paper_xy_cm'),
                                        external_filled=doc.get('external_filled')),
                  auto_plan=plan.as_dict())
    (out/'layout.json').write_text(json.dumps(layout, indent=2, ensure_ascii=False), encoding='utf-8')


def plan_only_report(port, latest, color, close_z, gripper_seconds, folder, wide=False):
    """capture.py --teleop --auto without --execute: measure and print the plan; the robot only gets '?'."""
    from .capture_storage import write_image
    import cv2
    cart = query_pose(port)
    doc, rgb = frame_measure(latest)(cart)
    errors, warnings = layout_problems(doc, color)
    plan = None
    if not errors:
        try:
            plan = plan_pick(color, doc['blocks'][color], close_z, wide=wide)
        except ValueError as error:
            errors.append(str(error))
    folder = Path(folder)
    write_image(folder/'auto_layout.png', cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    (folder/'auto_plan.json').write_text(json.dumps(
        dict(cart=list(cart), layout=doc, plan=plan.as_dict() if plan else None, errors=errors, warnings=warnings),
        indent=2, ensure_ascii=False), encoding='utf-8')
    lines = ['[auto] 경로만 출력 — 로봇에는 ? (위치 묻기)만 보냈다. 로봇 위치 '
             + ' '.join(f'{v:.2f}' for v in cart)]
    lines.append(describe(plan, doc, gripper_seconds) if plan else
                 '[auto] 블록 측정 실패 — 실제 실행도 움직이지 않고 멈춘다:\n  ' + '\n  '.join(errors))
    if warnings:
        lines.append('[auto] 주의:\n  ' + '\n  '.join(warnings))
    lines.append(f'[auto] 측정 사진·계획: {folder}')
    return '\n'.join(lines)


def query_pose(port, settle_s=2.0, timeout=5.0):
    """Plan-only: send only '?' (no motion) and return the idle Cartesian pose."""
    import serial
    from tools.probe_mirobot import fields, find_field, is_status, state_of
    with serial.Serial(port=port, baudrate=115200, timeout=0.1) as ser:
        time.sleep(settle_s)  # same connection settling as robot/inverse_kinematics.py
        deadline = time.perf_counter() + timeout
        while time.perf_counter() < deadline:
            ser.write(b'?\n')
            line = ser.readline().decode('utf-8', errors='replace').strip()
            if is_status(line):
                cart = find_field(fields(line), 'Cartesian')
                if cart and len(cart) >= 6 and state_of(line).lower() == 'idle':
                    return cart[:6]
        raise TimeoutError('No Idle status from the robot.')
