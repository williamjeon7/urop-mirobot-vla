#!/usr/bin/env python3
"""Mirobot 대화형 프로브 — 포트를 한 번 열어 둔 채 명령을 하나씩 보낸다. (로봇 노트북 전용)

손으로 조작할 때 쓴다 — 호밍, 지금 자세 보기, 홈 자세로·Z 만 이동, 집게 열고 닫기, 임의 G-code,
G-code 파일 실행(`run`). 응답은 원문 그대로 찍고 data/probe/<시각>.jsonl 에 전부 남긴다.
`run` 의 기록은 run_gcode 와 같은 형식으로 data/gcode_run/<시각>--<파일>.jsonl 에 따로 남는다.

    urop\Scripts\Activate.ps1
    python -m serial.tools.list_ports -v           # 포트 번호부터 본다 — 꽂는 USB 구멍에 따라 바뀐다
    python -m tools.probe_mirobot --port COM4

**Z 하한** — `send`·`dz`·`go`·`run` 은 플랜지 Z 가 하한(기본 66mm, run_gcode 와 같은 값) 아래인 이동을 보내지 않는다.
집게를 닫은 채 작업대에 닿는 플랜지 Z 가 60.7mm 다 (10/5). 바꾸려면 `--z-floor` 로 띄운다.
`send` 는 Z 를 절대 좌표로 읽는다 — `G91`(상대) 로 바꿔 쓰면 이 검사가 맞지 않는다.

처음에는 W2 실물 확인용으로 만들었다(docs/W2/README.md#doc-checklist §4). 그때의 실험 명령은 help 아래쪽에 묶어 남겼다.
`Probe` 클래스와 상태 줄 함수(`fields` 등)는 run_gcode·roundtrip_check 가 같이 쓴다 — 바꾸면 그쪽도 확인한다.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import statistics
import time
from pathlib import Path

try:
    import serial
except ImportError:
    serial = None

from common.gcode import HOME_SEQUENCE
from common.workspace import MIROBOT_HOME_MM
from robot.serial_bridge import STATUS_READ_TIMEOUT_S, parse_status_lines

HELP = """\
  home                        호밍 ($22=1 $H M20 G90). 전원을 켠 뒤에는 먼저 한 번 — 로봇이 크게 움직인다
  raw                         지금 자세 한 줄 — 상태 · 플랜지 X Y Z A B C · 관절 J1~J6 · 집게 S
  go home                     홈 자세(X198.67 Y0 Z230.72 A0 B0 C0)로 이동. 호밍이 아니다 — 원점은 다시 잡지 않는다
  dz <mm>                     지금 자리에서 Z 만 올리거나(+) 내린다(-). 한 번에 ±100mm 까지
  open / close                집게 활짝 열기 M4 S30 / 완전히 닫기 M4 S70 — 기다리지 않는다. 그 사이 값은 send M4 S50
  send <gcode>                임의 명령을 그대로 보낸다. G0/G1 의 Z 가 하한 아래면 보내지 않는다
  run <파일> [--auto] [--dry-run] [--z-floor N]
                              G-code 파일을 이 포트로 실행한다 — run_gcode 와 같다 (기본은 줄마다 Enter, q 중단)
  help / quit

  W2 실험 명령 — 펌웨어 동작을 알아볼 때 (raw full · timing · moving · line · joint · euler)
  raw full [n]                ? 원문 + 필드별 값 + serial_bridge 파서 결과
  timing [n]                  ? 왕복 시간 n회 (기본 100)
  moving <dx_mm> [sec]        G0 을 보내고 ok 를 기다리지 않고 ? 폴링 — 이동 중 위치 보고 여부, ok 시점
  line <x|y|z> <len> <step>   EE 직선 이동, 스텝마다 관절각 기록 — 튀는 구간 탐지
  joint <X|Y|Z|A|B|C> <deg>   관절 모드로 한 축만 움직였다 되돌림 — Angle(ABCDXYZ) 순서 확인
  euler [deg]                 관절 모드로 B(J5) 기울이고 C(J6) 돌림, 매 이동 정지 확인 — RxRyRz 합성 규약 (기본 10)
  moving·line·joint·euler 끝에 --stay 를 붙이면 끝난 자세에 그대로 둔다 (시작 자세로 복귀 안 함)
                              예) line x 50 5 --stay"""

# label:숫자,숫자,... 한 덩어리. "Cartesian coordinate(XYZ RxRyRz):1,2,3" 처럼 괄호와 공백을 허용한다.
FIELD_RE = re.compile(
    r"([A-Za-z][A-Za-z_ ]*(?:\([^)]*\))?)\s*:\s*(-?\d+(?:\.\d+)?(?:\s*,\s*-?\d+(?:\.\d+)?)*)"
)
JOINT_JUMP_WARN_DEG = 10.0  # line 에서 스텝 하나에 이보다 크게 변한 관절을 표시
MAX_MOVE_MM = 100.0
MAX_JOINT_DEG = 15.0
STAY_FLAG = "--stay"


def is_ok(line: str) -> bool:
    return line.lower().startswith("ok")


def is_error(line: str) -> bool:
    low = line.lower()
    return low.startswith("error") or "reset to continue" in low


def is_status(line: str) -> bool:
    return line.startswith("<") and line.endswith(">")


def fields(status_line: str) -> dict[str, list[float]]:
    body = status_line.strip("<>")
    return {label.strip(): [float(v) for v in nums.split(",")] for label, nums in FIELD_RE.findall(body)}


def find_field(parsed: dict[str, list[float]], prefix: str) -> list[float] | None:
    for label, values in parsed.items():
        if label.lower().startswith(prefix.lower()):
            return values
    return None


def angle_letters(parsed: dict[str, list[float]]) -> str:
    for label in parsed:
        match = re.match(r"Angle\((\w+)\)", label)
        if match:
            return match.group(1)
    return ""


def state_of(status_line: str) -> str:
    return re.split(r"[,|]", status_line.strip("<>"), maxsplit=1)[0].strip()


def g0(pose: list[float]) -> str:
    x, y, z, a, b, c = pose
    return f"G0 X{x:.2f} Y{y:.2f} Z{z:.2f} A{a:.2f} B{b:.2f} C{c:.2f}"


def fmt(values: list[float] | None) -> str:
    return " ".join(f"{v:8.2f}" for v in values) if values else "-"


def pose_summary(status_line: str) -> str:
    """상태 줄 → 한 줄. 관절은 J1~J6 순서로 바꿔 적는다 (`Angle(ABCDXYZ)` = [J4, J5, J6, D, J1, J2, J3], W2 4절)."""
    parsed = fields(status_line)
    cart = find_field(parsed, "Cartesian")
    angle = find_field(parsed, "Angle")
    pwm = find_field(parsed, "Pump")
    parts = [state_of(status_line)]
    if cart and len(cart) >= 6:
        parts.append("X {:.2f} Y {:.2f} Z {:.2f}".format(*cart[:3]))
        parts.append("A {:.2f} B {:.2f} C {:.2f}".format(*cart[3:6]))
    if angle and len(angle) == 7 and angle_letters(parsed) == "ABCDXYZ":
        joints = [angle[4], angle[5], angle[6], angle[0], angle[1], angle[2]]
        parts.append("J1~J6 " + " ".join(f"{v:.2f}" for v in joints))
    if pwm:
        parts.append(f"집게 S{pwm[0]:g}")
    return "  " + " | ".join(parts)


def clamp(value: float, limit: float) -> float:
    if abs(value) > limit:
        print(f"  {value} → ±{limit} 로 제한")
        return limit if value > 0 else -limit
    return value


def pop_stay(args: list[str]) -> tuple[list[str], bool]:
    """인자에서 --stay 를 떼어낸다. 있으면 명령이 끝나도 시작 자세로 되돌리지 않는다."""
    return [a for a in args if a != STAY_FLAG], STAY_FLAG in args


def confirm(message: str) -> bool:
    return input(f"  {message}  실행? [y/N] ").strip().lower() == "y"


class Probe:
    port = "?"
    z_floor: float | None = None  # None 이면 run_gcode 의 Z_FLOOR_MM

    def __init__(self, ser, log_path: Path):
        self.ser = ser
        self.log_file = log_path.open("a", encoding="utf-8")

    def log(self, kind: str, **data) -> None:
        record = {"t_wall": time.time(), "t_perf": time.perf_counter(), "kind": kind, **data}
        self.log_file.write(json.dumps(record, ensure_ascii=False) + "\n")
        self.log_file.flush()

    # --- 저수준 ---

    def read_lines(self, timeout_s: float, until=None) -> list[tuple[float, str]]:
        """timeout_s 동안 줄을 모은다. until(line) 이 참이면 바로 멈춘다. [(perf_counter, line)]"""
        deadline = time.perf_counter() + timeout_s
        out: list[tuple[float, str]] = []
        pending = b""
        while time.perf_counter() < deadline:
            chunk = self.ser.readline()
            if not chunk:
                continue
            pending += chunk
            if not pending.endswith(b"\n"):  # readline 이 타임아웃으로 줄 중간에서 끊겼다
                continue
            line = pending.decode("utf-8", errors="replace").strip()
            pending = b""
            if not line:
                continue
            out.append((time.perf_counter(), line))
            if until is not None and until(line):
                break
        if pending.strip():
            out.append((time.perf_counter(), pending.decode("utf-8", errors="replace").strip() + "  [잘림]"))
        return out

    def send(self, command: str, timeout_s: float = 30.0) -> tuple[list[tuple[float, str]], float | None]:
        """명령을 보내고 ok/error 까지 읽는다. (응답 줄, ok 까지 걸린 초)"""
        self.ser.reset_input_buffer()
        t0 = time.perf_counter()
        self.ser.write((command + "\n").encode())
        lines = self.read_lines(timeout_s, until=lambda l: is_ok(l) or is_error(l))
        for _, line in lines:
            print(f"  recv: {line}")
        done = bool(lines) and (is_ok(lines[-1][1]) or is_error(lines[-1][1]))
        elapsed = lines[-1][0] - t0 if done else None
        if not done:
            print(f"  !! {timeout_s}s 안에 ok 없음")
        self.log("send", cmd=command, lines=[l for _, l in lines], elapsed_s=elapsed)
        return lines, elapsed

    def status(self, timeout_s: float = 1.0, flush: bool = True):
        """? 한 번. (상태 줄 또는 None, 걸린 초, 그 사이 받은 다른 줄 [(perf_counter, line)])"""
        if flush:
            self.ser.reset_input_buffer()
        t0 = time.perf_counter()
        self.ser.write(b"?\n")
        lines = self.read_lines(timeout_s, until=is_status)
        if lines and is_status(lines[-1][1]):
            return lines[-1][1], lines[-1][0] - t0, lines[:-1]
        return None, None, lines

    def current_pose(self) -> list[float] | None:
        status_line, _, _ = self.status()
        if status_line is None:
            print("  ? 응답 없음")
            return None
        cart = find_field(fields(status_line), "Cartesian")
        if cart is None or len(cart) < 6:
            print(f"  Cartesian 값이 6개가 아니다: {cart} — 자세를 몰라 이동 명령을 만들 수 없다")
            return None
        return cart[:6]

    def wait_settled(self, timeout_s: float = 15.0) -> tuple[str | None, float | None]:
        """Idle 이면서 위치·관절각이 3회 연속 같으면 멈춘 것으로 본다."""
        t0 = time.perf_counter()
        recent: list[tuple] = []
        last = None
        while time.perf_counter() - t0 < timeout_s:
            status_line, _, _ = self.status(flush=False)
            if status_line is None:
                continue
            last = status_line
            parsed = fields(status_line)
            recent = (recent + [(find_field(parsed, "Cartesian"), find_field(parsed, "Angle"))])[-3:]
            if len(recent) == 3 and recent[0] == recent[1] == recent[2] and state_of(status_line).lower() == "idle":
                return status_line, time.perf_counter() - t0
            time.sleep(0.05)
        print(f"  !! {timeout_s}s 안에 멈추지 않음 (마지막: {last})")
        return last, None

    def move_and_poll(self, target: list[float], duration_s: float):
        """G0 을 보내고 ok 를 기다리지 않은 채 duration_s 동안 ? 를 폴링한다."""
        command = g0(target)
        self.ser.reset_input_buffer()
        t0 = time.perf_counter()
        self.ser.write((command + "\n").encode())
        rows, ok_ms, misses = [], None, 0
        while time.perf_counter() - t0 < duration_s:
            status_line, _, others = self.status(timeout_s=0.5, flush=False)
            for t, line in others:  # ok 는 다음 폴링에서 읽히므로 폴링 간격만큼 늦게 찍힌다
                if is_ok(line) and ok_ms is None:
                    ok_ms = round((t - t0) * 1000)
                elif is_error(line):
                    print(f"  !! {line}")
            if status_line is None:
                misses += 1
                continue
            parsed = fields(status_line)
            rows.append({
                "t_ms": round((time.perf_counter() - t0) * 1000),
                "state": state_of(status_line),
                "cart": find_field(parsed, "Cartesian"),
                "angle": find_field(parsed, "Angle"),
            })
        self.log("moving", cmd=command, ok_ms=ok_ms, misses=misses, rows=rows)
        return command, ok_ms, misses, rows

    # --- 명령 ---

    def cmd_home(self, args: list[str]) -> None:
        if not confirm("$H 는 로봇이 크게 움직인다. 주변을 비웠나?"):
            return
        for command in HOME_SEQUENCE:
            print(f"send: {command}")
            self.send(command, timeout_s=120.0)

    def floor(self) -> float:
        if self.z_floor is not None:
            return self.z_floor
        from tools.run_gcode import Z_FLOOR_MM  # run_gcode 가 이 파일을 import 하므로 여기서 늦게 부른다
        return Z_FLOOR_MM

    def below_floor(self, command: str) -> bool:
        """이동 줄의 Z 가 하한 아래면 알리고 True."""
        from tools.run_gcode import z_of
        z = z_of(command)
        if z is not None and z < self.floor():
            print(f"  !! Z {z:g} 는 하한 {self.floor():g}mm 아래라 보내지 않는다 "
                  f"(작업대에 닿는 플랜지 Z: 연 55.7, 닫은 60.7mm). 바꾸려면 --z-floor 로 다시 띄운다")
            return True
        return False

    def move_to(self, target: list[float]) -> None:
        """G0 하나를 보내고 멈출 때까지 기다린 뒤 자세 한 줄을 찍는다."""
        command = g0(target)
        if self.below_floor(command):
            return
        print(f"send: {command}")
        lines, _ = self.send(command)
        if lines and is_error(lines[-1][1]):
            return
        status_line, settle_s = self.wait_settled()
        if status_line:
            print(pose_summary(status_line) + (f"  ({settle_s:.2f}s)" if settle_s else ""))
            self.log("raw", lines=[[0.0, status_line]])  # roundtrip_check 가 send 다음의 상태 줄로 읽는다

    def cmd_raw(self, args: list[str]) -> None:
        if not args or args[0] != "full":
            status_line, elapsed, _ = self.status()
            if status_line is None:
                print("  ? 응답 없음")
                return
            print(pose_summary(status_line))
            self.log("raw", lines=[[round(elapsed * 1000, 1), status_line]])
            return
        args = args[1:]
        n = int(args[0]) if args else 1
        for i in range(n):
            self.ser.reset_input_buffer()
            t0 = time.perf_counter()
            self.ser.write(b"?\n")
            lines = self.read_lines(1.5)  # 상태 줄에서 멈추지 않는다 — 뒤에 뭐가 더 오는지 본다
            print(f"--- ? #{i + 1}: {len(lines)}줄")
            for t, line in lines:
                print(f"  +{(t - t0) * 1000:6.1f}ms  {line!r}")
            for line in (l for _, l in lines if is_status(l)):
                print(f"  상태: {state_of(line)}")
                for label, values in fields(line).items():
                    print(f"  {label:<36} ({len(values)}개) {values}")
            print(f"  현재 파서 결과: {parse_status_lines([l for _, l in lines])}")
            self.log("raw", lines=[[round((t - t0) * 1000, 1), l] for t, l in lines])

    def cmd_timing(self, args: list[str]) -> None:
        n = int(args[0]) if args else 100
        self.ser.reset_input_buffer()
        times: list[float] = []
        for _ in range(n):
            status_line, elapsed, _ = self.status(timeout_s=2.0, flush=False)
            if status_line is not None:
                times.append(elapsed)
        misses = n - len(times)
        self.log("timing", n=n, misses=misses, times_s=times)
        print(f"  응답 {len(times)}/{n}, 누락 {misses}")
        if times:
            s = sorted(times)
            median = statistics.median(s)
            p95 = s[min(len(s) - 1, int(len(s) * 0.95))]
            print(f"  min {s[0] * 1000:.1f} / median {median * 1000:.1f} / p95 {p95 * 1000:.1f} / max {s[-1] * 1000:.1f} ms")
            print(f"  → 로봇 응답 기준 상한 약 {1 / median:.1f} Hz")
        print(
            f"  참고: serial_bridge.query_robot_status 는 상태 줄을 받고도 "
            f"STATUS_READ_TIMEOUT_S={STATUS_READ_TIMEOUT_S}s 를 다 기다린다 → 지금 코드로는 1Hz 이하"
        )

    def cmd_moving(self, args: list[str]) -> None:
        args, stay = pop_stay(args)
        dx = clamp(float(args[0]) if args else 30.0, MAX_MOVE_MM)
        duration_s = float(args[1]) if len(args) > 1 else 4.0
        start = self.current_pose()
        if start is None:
            return
        target = list(start)
        target[0] += dx
        if not confirm(f"{g0(start)}  →  {g0(target)}{'  (복귀 안 함)' if stay else ''}"):
            return
        command, ok_ms, misses, rows = self.move_and_poll(target, duration_s)
        print(f"send: {command}")
        print(f"  ok 수신: {f'+{ok_ms}ms' if ok_ms is not None else '폴링 중 안 옴'}  |  ? 응답 {len(rows)}회, 무응답 {misses}회")
        print(f"  {'t(ms)':>6}  {'state':<8} {'X':>8} {'Y':>8} {'Z':>8}   Angle")
        for row in rows:
            cart = row["cart"] or [float("nan")] * 3
            print(f"  {row['t_ms']:>6}  {row['state']:<8} {cart[0]:8.2f} {cart[1]:8.2f} {cart[2]:8.2f}   {fmt(row['angle'])}")
        lo, hi = sorted((start[0], target[0]))
        between = {round(r["cart"][0], 1) for r in rows if r["cart"] and lo + 0.5 < r["cart"][0] < hi - 0.5}
        if between:
            print(f"  → 이동 중 위치가 갱신된다 (중간 X 값 {len(between)}종)")
        else:
            print("  → 중간 위치가 안 보인다 — 정지 상태만 보고하거나, 이동 중 ? 에 응답하지 않거나, 이동이 폴링보다 빠르다")
        if stay:
            print("  --stay: 도착 자세에 그대로 둔다")
            return
        print("  시작 위치로 복귀")
        self.move_and_poll(start, duration_s)

    def cmd_line(self, args: list[str]) -> None:
        args, stay = pop_stay(args)
        axis = args[0].lower()
        idx = "xyz".index(axis)
        length = clamp(float(args[1]), MAX_MOVE_MM)
        step = abs(float(args[2]))
        n_steps = int(abs(length) // step)
        start = self.current_pose()
        if start is None:
            return
        sign = 1.0 if length > 0 else -1.0
        if not confirm(f"{axis} 방향 {length}mm 를 {step}mm × {n_steps}스텝, 시작 {g0(start)}{'  (복귀 안 함)' if stay else ''}"):
            return

        rows = []
        prev_angle = None
        letters = ""
        for i in range(n_steps + 1):
            target = list(start)
            target[idx] += sign * step * i
            command = g0(target)
            print(f"send: {command}")
            lines, ok_s = self.send(command)
            if lines and is_error(lines[-1][1]):
                print("  에러 — 여기서 멈춘다 (도달 불가 좌표일 수 있다)")
                break
            status_line, settle_s = self.wait_settled()
            if status_line is None:
                break
            parsed = fields(status_line)
            letters = letters or angle_letters(parsed)
            angle = find_field(parsed, "Angle")
            jump = max((abs(a - b) for a, b in zip(angle, prev_angle)), default=0.0) if angle and prev_angle else 0.0
            prev_angle = angle or prev_angle
            rows.append({"i": i, "target": target, "cart": find_field(parsed, "Cartesian"), "angle": angle,
                         "jump_deg": jump, "ok_s": ok_s, "settle_s": settle_s})
        self.log("line", axis=axis, length=length, step=step, start=start, stay=stay, rows=rows)

        print(f"  {'i':>3} {'목표':>8} {'실측':>8}  max|Δ관절|   Angle({letters})")
        for row in rows:
            actual = row["cart"][idx] if row["cart"] else float("nan")
            flag = "  <-- 튐" if row["jump_deg"] > JOINT_JUMP_WARN_DEG else ""
            print(f"  {row['i']:>3} {row['target'][idx]:8.2f} {actual:8.2f}  {row['jump_deg']:9.2f}   {fmt(row['angle'])}{flag}")
        print(f"  스텝 {step}mm 에 관절이 {JOINT_JUMP_WARN_DEG}° 넘게 변하면 '튐' 표시. J5 범위(-200°~+30°, W4)는 joint 로 순서를 확인한 뒤 읽을 것")
        if stay:
            print("  --stay: 마지막 스텝 자세에 그대로 둔다")
            return
        print("  시작 위치로 복귀")
        self.send(g0(start))
        self.wait_settled()

    def cmd_joint(self, args: list[str]) -> None:
        args, stay = pop_stay(args)
        letter = args[0].upper()
        if letter not in "XYZABC" or len(letter) != 1:
            print("  축은 X Y Z A B C 중 하나")
            return
        deg = clamp(float(args[1]), MAX_JOINT_DEG)
        if not confirm(f"관절 모드(M21) 상대 이동 G0 {letter}{deg:+.2f} 후 {'그대로 둠' if stay else '되돌림'}. 홈 근처에서만"):
            return
        before, _ = self.wait_settled()
        for command in ("M21", "G91", f"G0 {letter}{deg:.2f}"):
            print(f"send: {command}")
            self.send(command)
        moved, _ = self.wait_settled()
        # --stay 여도 G90·M20 은 보낸다 — 관절·상대 모드로 남으면 다음 좌표 명령이 관절각으로 읽힌다
        restore = ("G90", "M20") if stay else (f"G0 {letter}{-deg:.2f}", "G90", "M20")
        for command in restore:
            print(f"send: {command}")
            self.send(command)
        after, _ = self.wait_settled()
        self.log("joint", letter=letter, deg=deg, stay=stay, before=before, moved=moved, after=after)
        if not (before and moved):
            return
        f_before, f_moved = fields(before), fields(moved)
        a_before, a_moved = find_field(f_before, "Angle"), find_field(f_moved, "Angle")
        letters = angle_letters(f_moved) or "?" * len(a_moved or [])
        print(f"  G0 {letter}{deg:+.2f} 에 대해 Angle({letters}) 변화:")
        for i, (b, m) in enumerate(zip(a_before or [], a_moved or [])):
            mark = "  <--" if abs(m - b) > 0.5 else ""
            label = letters[i] if i < len(letters) else "?"
            print(f"    [{i}] {label}: {b:8.2f} → {m:8.2f}{mark}")
        if after:
            print(f"  {'끝난 뒤' if stay else '복귀 후'} Angle: {fmt(find_field(fields(after), 'Angle'))}")

    def cmd_euler(self, args: list[str]) -> None:
        """관절 모드에서 J5(B) 를 기울이고 J6(C) 를 돌린 뒤 정지 상태를 찍는다 — RxRyRz 합성 규약 확인."""
        args, stay = pop_stay(args)
        deg = clamp(float(args[0]) if args else 10.0, MAX_JOINT_DEG)
        if not confirm(f"관절 모드(M21) 상대 이동 G0 B{deg:+.2f} → G0 C{deg:+.2f}, 매 이동 정지 확인 후 {'그대로 둠' if stay else '역순 복귀'}. 홈 근처에서만"):
            return
        before, _ = self.wait_settled()
        settled: dict[str, str | None] = {}
        steps = [("", "M21"), ("", "G91"), ("tilt", f"G0 B{deg:.2f}"), ("spin", f"G0 C{deg:.2f}")]
        if not stay:
            steps += [("", f"G0 C{-deg:.2f}"), ("", f"G0 B{-deg:.2f}")]
        for label, command in steps:
            print(f"send: {command}")
            lines, _ = self.send(command)
            if lines and is_error(lines[-1][1]):
                print("  에러 — 여기서 멈춘다. G90, M20 을 직접 보내 모드를 되돌릴 것")
                self.log("euler", deg=deg, before=before, error=lines[-1][1], **settled)
                return
            if command.startswith("G0"):
                line, _ = self.wait_settled()  # ok 는 수신 시점이라 멈출 때까지 기다린 뒤 다음 명령
                if label:
                    settled[label] = line
        for command in ("G90", "M20"):
            print(f"send: {command}")
            self.send(command)
        after, _ = self.wait_settled()
        self.log("euler", deg=deg, stay=stay, before=before, after=after, **settled)
        for name, line in (("before", before), ("tilt", settled.get("tilt")), ("spin", settled.get("spin")), ("after", after)):
            if line:
                parsed = fields(line)
                print(f"  {name:<6} {state_of(line):<5} Angle {fmt(find_field(parsed, 'Angle'))}  |  Cart {fmt(find_field(parsed, 'Cartesian'))}")

    def cmd_send(self, args: list[str]) -> None:
        command = " ".join(args)
        if not command:
            print("  사용: send <gcode>   예) send G0 X198.67 Y0 Z230.72 A0 B0 C0")
            return
        if self.below_floor(command):
            return
        print(f"send: {command}")
        self.send(command, timeout_s=60.0)

    def cmd_go(self, args: list[str]) -> None:
        if args != ["home"]:
            print("  사용: go home")
            return
        self.move_to([*MIROBOT_HOME_MM, 0.0, 0.0, 0.0])

    def cmd_dz(self, args: list[str]) -> None:
        if not args:
            print("  사용: dz <mm>   예) dz 20 (올리기), dz -10 (내리기)")
            return
        dz = clamp(float(args[0]), MAX_MOVE_MM)
        start = self.current_pose()
        if start is None:
            return
        target = list(start)
        target[2] += dz
        self.move_to(target)

    def cmd_open(self, args: list[str]) -> None:
        print("send: M4 S30")
        self.send("M4 S30")

    def cmd_close(self, args: list[str]) -> None:
        print("send: M4 S70")
        self.send("M4 S70")

    def cmd_run(self, args: list[str]) -> None:
        """G-code 파일을 이미 열린 이 포트로 실행한다. 검사·실행·끝 표는 run_gcode 와 같은 함수다."""
        from tools import run_gcode as rg

        parser = argparse.ArgumentParser(prog="run", add_help=False)
        parser.add_argument("gcode", type=Path)
        parser.add_argument("--auto", action="store_true")
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--z-floor", type=float, default=self.floor())
        try:
            opts = parser.parse_args(args)
        except SystemExit:
            print("  사용: run <파일> [--auto] [--dry-run] [--z-floor N]")
            return
        if not opts.gcode.is_file():
            print(f"  파일이 없다: {opts.gcode}")
            return

        entries, moves, blocked, mid = rg.check_file(opts.gcode, opts.z_floor)
        if opts.dry_run:
            print("\n--dry-run: 아무것도 보내지 않았다")
            return
        reason = rg.refuse_reason(blocked, mid, stream=False)
        if reason:
            print(reason)
            return
        if input(f"\n{self.port} 로 보낸다. 비상정지에 손이 닿는가? [y/N] ").strip().lower() != "y":
            print("취소")
            return

        log_dir = Path("data/gcode_run")
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / f"{time.strftime('%Y%m%d_%H%M%S')}--{opts.gcode.stem}.jsonl"
        runner = Probe(self.ser, log_path)  # 같은 포트, 기록만 따로
        runner.log("run_gcode_open", port=self.port, gcode=str(opts.gcode), auto=opts.auto,
                   z_floor=opts.z_floor, via="probe_mirobot")
        print(f"log: {log_path}")
        try:
            results = rg.execute(runner, entries, moves, auto=opts.auto, log_path=log_path)
        finally:
            runner.log_file.close()
        if results is not None:
            rg.print_results(results, log_path)
        self.log("run", gcode=str(opts.gcode), log=str(log_path), auto=opts.auto,
                 waypoints=len(results or []))


def main() -> None:
    parser = argparse.ArgumentParser(description="Mirobot 대화형 프로브 — 포트를 열어 둔 채 명령을 하나씩 보낸다.")
    parser.add_argument("--port", default="COM4", help="시리얼 포트. python -m serial.tools.list_ports -v 로 확인")
    parser.add_argument("--baudrate", type=int, default=115200)
    parser.add_argument("--log-dir", default="data/probe")
    parser.add_argument("--z-floor", type=float, default=None,
                        help="플랜지 Z 하한 mm — send·dz·go·run 이 이보다 낮은 이동을 보내지 않는다 (기본은 run_gcode 와 같은 66)")
    args = parser.parse_args()

    if serial is None:
        raise RuntimeError("pyserial is not installed. Run: python -m pip install pyserial")

    log_dir = Path(args.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"{time.strftime('%Y%m%d_%H%M%S')}.jsonl"

    ser = serial.Serial(port=args.port, baudrate=args.baudrate, timeout=0.05)
    probe = Probe(ser, log_path)
    probe.port = args.port
    probe.z_floor = args.z_floor
    time.sleep(2)  # 열자마자 들어오는 줄을 받는다. 같은 전원에서 포트만 다시 열어서는 리셋되지 않았다 (10/5)
    boot = probe.read_lines(0.5)
    for _, line in boot:
        print(f"  boot: {line}")
    probe.log("open", port=args.port, boot=[l for _, l in boot])
    print(f"log: {log_path}")
    print(f"Z 하한 {probe.floor():g}mm · 명령 목록은 help")

    commands = {
        "home": probe.cmd_home,
        "raw": probe.cmd_raw,
        "timing": probe.cmd_timing,
        "moving": probe.cmd_moving,
        "line": probe.cmd_line,
        "joint": probe.cmd_joint,
        "euler": probe.cmd_euler,
        "send": probe.cmd_send,
        "go": probe.cmd_go,
        "dz": probe.cmd_dz,
        "open": probe.cmd_open,
        "close": probe.cmd_close,
        "run": probe.cmd_run,
    }
    try:
        while True:
            try:
                entered = input("probe> ").strip()
            except EOFError:
                break
            if not entered:
                continue
            # Windows 경로의 \ 를 / 로 — shlex 가 \ 를 지워 버린다. G-code 에는 \ 가 없다
            name, *rest = shlex.split(entered.replace("\\", "/"))
            if name in ("quit", "exit", "q"):
                break
            if name == "help":
                print(HELP)
                print(f"\n  Z 하한 {probe.floor():g}mm")
                continue
            handler = commands.get(name)
            if handler is None:
                print("  모르는 명령. help")
                continue
            try:
                handler(rest)
            except KeyboardInterrupt:
                print("\n  중단 — 로봇은 마지막으로 받은 명령을 계속 수행할 수 있다")
            except (ValueError, IndexError) as exc:
                print(f"  인자 오류: {exc}")
            except SystemExit as exc:  # 명령 하나가 끝내려 해도 프로브는 계속 연다
                if exc.code not in (None, 0):
                    print(f"  {exc.code}")
    finally:
        ser.close()
        probe.log_file.close()
        print("serial closed")


if __name__ == "__main__":
    main()
