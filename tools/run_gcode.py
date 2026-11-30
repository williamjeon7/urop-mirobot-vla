#!/usr/bin/env python3
"""G-code 파일을 Mirobot 에 한 줄씩 보낸다. (로봇 노트북 전용 — 시리얼 직결)

`tools/libero_to_mirobot_gcode.py` 가 만든 파일을 실행한다. `G0` 마다 **멈춘 것을 확인한 뒤** 다음 줄로 가고,
줄마다 `?` 보고값을 남긴다. 그 기록이 Mirobot → LIBERO 방향(5-1)의 입력이 된다.

    python -m tools.run_gcode trajectories/2026_09_17-compound-relative.gcode --port COM4 --dry-run
    python -m tools.run_gcode trajectories/2026_09_17-compound-relative.gcode --port COM4

기본은 **줄마다 확인**이다 (Enter 보냄 / s 건너뜀 / q 중단). 익숙해지면 `--auto`.
전송·정지 판정·기록은 `tools/probe_mirobot.py` 의 `Probe` 를 그대로 쓴다 (9/13·9/17 실물에서 쓰인 코드).

**세 가지 모드** — 멈추느냐, 무엇을 남기느냐가 다르다.

| | 묻나 | waypoint 마다 멈추나 | 남는 기록 |
|---|---|---|---|
| 기본 | 줄마다 | 예 | waypoint 마다 정지 자세 하나 |
| `--auto` | 아니오 | 예 | waypoint 마다 정지 자세 하나 |
| `--stream` | 아니오 | **아니오 — 이어서 흐른다** | **움직이는 내내 시간 찍힌 자세** (`--poll-hz`, 기본 20Hz) |

`--stream` 이 성립하는 근거 둘, 모두 9/13 실물에서 확인한 것이다 (`docs/W2/README.md#doc-checklist` 719줄).

1. `G0` 의 `ok` 는 **도착이 아니라 접수** 신호다 — ≤66ms 에 오는데 이동은 ≈1.15s 걸린다.
   그래서 `ok` 만 보고 다음 줄을 보내면 펌웨어 버퍼에 쌓여 멈추지 않고 이어진다.
   버퍼가 차면 `ok` 가 늦게 오면서 **저절로 속도가 맞는다** (GRBL 의 send-response 흐름 제어)
2. `?` 는 **실시간 명령**이라 버퍼를 쓰지 않고 즉시 답한다 — 30mm 이동 1.15s 동안 **89회, 무응답 0**.
   움직이는 중에도 계속 받을 수 있다

그래서 멈추지 않으면서 기록도 남는다. 다만 **자세의 성격이 다르다.**

- `--auto` 는 **도착해서 선** 자세다. 명령값과 바로 대 볼 수 있어 5-1 변환 검증의 입력이 된다
- `--stream` 은 **지나가는 중**의 자세다. 버퍼가 이어 붙이며 모서리를 깎으므로 waypoint 를 정확히 밟지 않는다.
  끝에 waypoint 마다 **가장 가까이 지나간 거리**를 찍어 준다 — 그 값이 모서리가 얼마나 깎였는지다

변환이 맞는지 보려면 `--auto`, 실제로 쓰는 모습(연속 동작·연속 기록)을 보려면 `--stream`.

**`--stream` 주의** — 보낸 줄은 취소되지 않는다. 중간에 `Ctrl-C` 를 눌러도 이미 버퍼에 들어간 이동은 끝까지 간다.
처음 보는 궤적은 `--auto` 로 먼저 돌려 보고 나서 쓸 것.

**Z 하한 (10/5)** — 플랜지 Z 가 66mm 보다 낮은 이동 줄이 **하나라도 있으면 아무것도 보내지 않는다** (71mm 아래는 경고만).
보내기 전에 파일 전체를 본다. 집게를 닫은 채 작업대에 닿는 높이(60.7mm)에 여유를 얹은 값이다 (`Z_FLOOR_MM` 주석).
`--dry-run` 은 막지 않고 어느 줄인지만 보여준다. Zt 측정처럼 일부러 내려가는 파일은 `--z-floor 40` 처럼 낮춰서 보낸다.

**주의** — `--home` 을 주지 않으면 호밍하지 않는다. 파일의 첫 줄이 보통 홈 근처라, 로봇이 엉뚱한 자세에 있으면
첫 이동이 크다. 처음에는 `--dry-run` 으로 좌표를 보고, 비상정지에 손이 닿는 곳에서 시작할 것.
**전원을 다시 넣은 뒤에는 축이 잠겨** 첫 줄이 `Error,A106,Locked status of each axis` 로 거부된다 — `--home` 을 붙인다
(10/5. 같은 전원에서 포트만 다시 여는 것으로는 잠기지 않았다).
"""

from __future__ import annotations

import argparse
import math
import re
import time
from array import array
from bisect import bisect_left
from pathlib import Path

from common.gcode import HOME_SEQUENCE
from common.workspace import MIROBOT_HOME_MM
from tools.probe_mirobot import Probe, fields, find_field, fmt, is_error, is_ok, serial, state_of

REACH_WARN_MM = 280.0  # 수평 거리. 도달 약 315mm — 여유를 둔다
ANGLE_WARN_DEG = 30.0
# 세로 하한 — 플랜지 Z (10/5 실측, docs/W5/README.md#doc-table-alignment 7절). 집게를 닫은 채 끝단이 작업대에 닿는 플랜지 Z 가
# 60.713mm 다 (연 상태 55.715 — 닫으면 끝단이 5mm 더 내려온다). 여유 5mm(종이 시험 ±1, 장착부 처짐 2, 자리별 1)를
# 얹은 66 아래는 **보내지 않고**, 10mm 를 얹은 71 아래는 경고한다. Mirobot 은 힘을 못 느껴 누르면 스텝을 잃는다.
# 공구 축이 수직(A0 B0 C0)일 때 잰 값이다 — 기울면 끝단 높이가 달라지는데 따로 재지 않았다.
# 작업대나 장착이 바뀌면 다시 잰다. 일부러 낮게 가는 파일(Zt 측정)은 `--z-floor` 로 낮춘다
Z_FLOOR_MM = 66.0
Z_WARN_MM = 71.0
AXIS_LETTERS = "XYZABC"
MOVE_RE = re.compile(r"^\s*G0?[01](?!\d)", re.IGNORECASE)  # G0 G00 G1 G01


def parse_file(path: Path) -> list[tuple[str, str]]:
    """(설명, 명령) 목록. ';' 줄은 바로 다음 명령의 설명으로 쓴다."""
    out, label = [], ""
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(";"):
            label = line.lstrip("; ").split("  (")[0].strip()[:20]  # "seg1-end  (step 55, hold)" → "seg1-end"
            continue
        out.append((label, line))
        label = ""
    return out


def pose_of(command: str) -> list[float] | None:
    """`G0 X.. Y.. Z.. A.. B.. C..` → [X, Y, Z, A, B, C]. G0 가 아니면 None."""
    if not command.upper().startswith("G0"):
        return None
    found = {m.group(1).upper(): float(m.group(2)) for m in re.finditer(r"([A-Za-z])(-?\d+(?:\.\d+)?)", command[2:])}
    return [found.get(letter, 0.0) for letter in AXIS_LETTERS] if set(AXIS_LETTERS) <= set(found) else None


def stream_blocker(entries) -> str | None:
    """--stream 이 순서를 지킬 수 없는 줄 — 첫 이동 뒤에 오는 이동 아닌 줄 (예: 그리퍼 M4). 없으면 None."""
    seen_move = False
    for _, command in entries:
        if pose_of(command) is not None:
            seen_move = True
        elif seen_move:
            return command
    return None


def z_of(command: str) -> float | None:
    """이동 줄(G0/G1)의 Z. 여섯 축이 다 없어도 Z 만 있으면 읽는다 — `G0 Z50` 같은 줄이 하한 검사에서 빠지지 않게.

    `pose_of` 는 여섯 축이 다 있어야 자세로 치고, 아니면 설정 줄로 보낸다. 그 틈으로 낮은 줄이 지나가면 안 된다.
    값은 절대 좌표(G90)로 읽는다 — 우리 파일은 모두 G90 이다.
    """
    move = MOVE_RE.match(command)
    if not move:
        return None
    z = re.search(r"Z\s*(-?\d+(?:\.\d+)?)", command[move.end():], re.IGNORECASE)
    return float(z.group(1)) if z else None


def low_lines(entries, below_mm: float) -> list[tuple[str, str, float]]:
    """Z 가 `below_mm` 보다 낮은 이동 줄 — (어느 줄, 설명, Z).

    어느 줄은 `show_plan` 의 # 번호(`#12`)다. 여섯 축이 다 없는 줄은 번호가 없어서 명령 그대로 적는다.
    """
    out, n = [], 0
    for label, command in entries:
        full = pose_of(command) is not None
        n += full
        z = z_of(command)
        if z is not None and z < below_mm:
            out.append((f"#{n}" if full else f"'{command.strip()}'", label, z))
    return out


def show_plan(entries, z_floor: float = Z_FLOOR_MM) -> None:
    print(f"\n{'#':>2} {'설명':<12} | {'X':>8} {'Y':>8} {'Z':>8} | {'A':>7} {'B':>7} {'C':>7} | {'수평':>6} | {'홈에서':>7}")
    n = 0
    for label, command in entries:
        pose = pose_of(command)
        if pose is None:
            print(f"{'':2} {'[설정]':<12} | {command}")
            continue
        n += 1
        reach = math.hypot(pose[0], pose[1])
        from_home = math.dist(pose[:3], MIROBOT_HOME_MM)
        flags = []
        if reach > REACH_WARN_MM:
            flags.append(f"수평 {reach:.0f}mm")
        if max(abs(v) for v in pose[3:]) > ANGLE_WARN_DEG:
            flags.append("각도 큼")
        if pose[2] < z_floor:
            flags.append(f"Z 하한 {z_floor:g} 아래")
        elif pose[2] < Z_WARN_MM:
            flags.append("Z 낮음")
        print(f"{n:2d} {label:<12} | {pose[0]:8.2f} {pose[1]:8.2f} {pose[2]:8.2f} | {pose[3]:7.2f} {pose[4]:7.2f} {pose[5]:7.2f}"
              f" | {reach:6.1f} | {from_home:6.1f}mm{'  !! ' + ', '.join(flags) if flags else ''}")


def run_stream(probe, entries, moves: int, poll_timeout: float, settle_timeout: float,
               poll_hz: float = 20.0) -> int:
    """멈추지 않고 보내면서 `?` 로 계속 받는다. 보낸 줄 수를 돌려준다.

    한 바퀴마다 (1) 보낼 줄이 남았고 앞 줄의 `ok` 가 왔으면 한 줄 쓰고, (2) `?` 를 한 번 물어 기록한다.
    `ok` 를 기다렸다 보내는 것이 GRBL 의 흐름 제어다 — 버퍼가 차면 `ok` 가 늦어지며 저절로 맞춰진다.
    `?` 는 버퍼를 쓰지 않으므로 그 사이에 끼워 넣어도 이동에 영향이 없다.

    기록 속도는 `poll_hz` 로 묶는다. 기본 20Hz 는 **LIBERO 제어 주기와 같은 값**이라, 나중에 이 기록을
    그대로 시뮬 쪽과 스텝 단위로 맞춰 볼 수 있다.

    **실제로 몇 Hz 가 나오는지는 `?` 왕복 시간 T 에 달렸다.** T 가 주기보다 짧으면 설정대로 나오고,
    길면 격자 칸을 건너뛰어 그 아래 배수로 떨어진다 (끌리지는 않는다). 9/21 첫 실물 실행은 9.3Hz 였는데
    **그것은 여기 페이싱 버그 때문**이었고 (주기가 `period + T` 였다) 고쳤다. 고친 뒤 실물 T 는 아직 안 봤다 —
    끝에 간격 min/중앙/max 를 찍으니 다음 실행에서 확인할 것. 참고로 9/13 `move_and_poll` 은 77Hz 를 냈다.
    """
    moves_todo = [(label, command, pose) for label, command in entries
                  if (pose := pose_of(command)) is not None]
    samples, sent, misses, recent = [], [], 0, []
    index, awaiting_ok, failed, done_at = 0, False, None, None
    period = 1.0 / poll_hz if poll_hz > 0 else 0.0
    slot = 0  # 고정 격자의 몇 번째 칸을 기다리는 중인가
    t0 = time.perf_counter()

    while True:
        if not awaiting_ok and index < len(moves_todo):
            label, command, pose = moves_todo[index]
            probe.ser.write((command + "\n").encode())
            index += 1
            t_send = time.perf_counter() - t0
            sent.append({"index": index, "label": label, "commanded": pose, "t_s": round(t_send, 4)})
            probe.log("stream_send", index=index, label=label, cmd=command, commanded=pose, t_s=t_send)
            print(f"[{index}/{moves}] +{t_send:6.2f}s  {label:<14} {command}")
            awaiting_ok = True

        # 고정 격자 t0 + k·period 에 맞춰 묻는다. "마지막 샘플 + period" 로 재면 왕복 시간 T 가 매번 더해져
        # 주기가 period + T 가 된다 (9/21 실물에서 20Hz 설정이 9.3Hz 로 찍힌 원인).
        if period:
            now = time.perf_counter() - t0
            slot = max(slot, int(now / period) + 1)  # 못 따라가면 빈 칸은 건너뛴다
            wait = slot * period - now
            if wait > 0:
                time.sleep(wait)
        status_line, _, others = probe.status(timeout_s=poll_timeout, flush=False)
        for _, line in others:
            if is_ok(line):
                awaiting_ok = False
            elif is_error(line):
                failed = line
        if failed:
            print(f"  !! {failed} — 보내기를 멈춘다 (버퍼에 든 이동은 계속 간다)")
            break

        if status_line is None:
            misses += 1
            continue
        parsed = fields(status_line)
        cart, angle = find_field(parsed, "Cartesian"), find_field(parsed, "Angle")
        row = {"t_s": round(time.perf_counter() - t0, 4), "state": state_of(status_line),
               "cart": cart, "angle": angle}
        samples.append(row)  # 샘플마다 log() 하면 write+flush 가 루프에 들어간다 — 끝에 한 번 쓴다

        # 다 보냈으면 마지막 이동이 끝나기를 기다린다 — 판정은 wait_settled 와 같다
        recent = (recent + [(cart, angle)])[-3:]
        if index >= len(moves_todo) and not awaiting_ok:
            if done_at is None:
                done_at = time.perf_counter()
            if len(recent) == 3 and recent[0] == recent[1] == recent[2] \
                    and state_of(status_line).lower() == "idle":
                break
            if time.perf_counter() - done_at > settle_timeout:
                print(f"  !! 다 보내고 {settle_timeout}s 안에 멈추지 않았다 (마지막: {status_line})")
                break

    total_s = time.perf_counter() - t0
    # 에러로 멈췄으면 그 줄을 같이 남긴다 — 10/5 의 A106 두 번은 화면에만 찍혀 기록에 원문이 없었다
    probe.log("stream", total_s=total_s, poll_hz=poll_hz, misses=misses, error=failed, sent=sent, rows=samples)
    hz = len(samples) / total_s if total_s else 0.0
    gaps = [b["t_s"] - a["t_s"] for a, b in zip(samples, samples[1:])]
    spread = (f"  간격 {min(gaps)*1000:.0f}~{max(gaps)*1000:.0f}ms, 중앙 "
              f"{sorted(gaps)[len(gaps)//2]*1000:.0f}ms" if gaps else "")
    print(f"\n{len(samples)}개 자세를 받았다 — {total_s:.1f}s 동안 {hz:.1f}Hz (무응답 {misses}회){spread}")
    if failed or not samples:
        print("  (에러로 멈췄거나 받은 자세가 없어 Hz 는 판정하지 않는다)")
    elif poll_hz > 0 and hz < poll_hz * 0.8:
        print(f"  !! {poll_hz:.0f}Hz 를 못 맞췄다 — `?` 왕복이 {1000/poll_hz:.0f}ms 보다 오래 걸린다는 뜻이다")

    print_closest(sent, samples)
    return index


def rot_gap(cart, commanded) -> float:
    """보고 자세와 명령의 A·B·C 차 중 가장 큰 것 (°)."""
    return max(abs(r - c) for r, c in zip(cart[3:6], commanded[3:6]))


def monotone_match(earliest: list[int], n_samples: int, cost) -> list[int]:
    """waypoint k 마다 샘플 j_k 를 하나씩 고른다 — **j 는 줄 순서대로 줄지 않고**, `j_k ≥ earliest[k]`, 비용 합이 가장 작게.

    동적 계획법: D[k][j] = cost(k, j) + min_{j' ≤ j} D[k−1][j']. 표 크기는 waypoint × 샘플
    (10/5 1157줄 기록이면 1157 × 1529 ≈ 180만 칸, 몇 초). 모든 k 에 `earliest[k] < n_samples` 여야 한다.
    """
    inf = float("inf")
    prefix = [0.0] * n_samples                 # min_{j' ≤ j} D[k−1][j']
    back: list[array] = []                     # 그 최소를 낸 j' — 거꾸로 따라가는 데 쓴다
    for k, lo in enumerate(earliest):
        best, arg = inf, -1
        new_prefix, new_back = [inf] * n_samples, array("i", [-1]) * n_samples
        for j in range(lo, n_samples):
            d = cost(k, j) + prefix[j]
            if d < best:
                best, arg = d, j
            new_prefix[j], new_back[j] = best, arg
        prefix = new_prefix
        back.append(new_back)
    picks, bound = [0] * len(earliest), n_samples - 1
    for k in range(len(earliest) - 1, -1, -1):
        picks[k] = back[k][bound]
        bound = picks[k]
    return picks


def closest_passes(sent, samples) -> list[dict]:
    """waypoint 마다 **가장 가까이 지나간 곳** — 위치와 자세를 따로 찾는다.

    두 조건 아래에서 고른다 — (1) 그 줄을 보낸 뒤의 샘플, (2) **줄 순서대로** (뒤 waypoint 의 샘플이 앞 waypoint
    의 샘플보다 이르지 않다). 그 안에서 오차 합이 가장 작은 짝을 `monotone_match` 로 찾는다.
    욕심껏 하나씩 고르면 두 가지로 틀린다.
    - 앞 waypoint 를 찾은 자리부터 끝까지 찾으면, 자세가 거의 일정한 구간에서 자세 최근접이 아무 데나 찍히고 그 자리가
      다음 탐색의 시작이 되어 실행 끝까지 밀린다 — 10/5 1157줄 기록의 화면 표가 그래서 중앙 23 · 최대 77mm 로 틀렸다
      (로봇 노트북이 보낸 뒤 2초로 묶어 다시 센 값은 0.31 · 4.33mm)
    - 보낸 뒤 몇 초로 묶으면, 버퍼가 차서 실행이 보내기보다 늦을 때(9/21 61줄) 같은 자세가 되풀이되는
      구간(홈 → A20 → 홈 → B20)에서 앞의 홈을 집는다
    """
    usable = [r for r in samples if r["cart"] and len(r["cart"]) >= 6]
    times = [r["t_s"] for r in usable]
    rows = [{"label": m["label"], "t_s": m["t_s"]} for m in sent]
    marks = [(k, m, bisect_left(times, m["t_s"])) for k, m in enumerate(sent)]
    marks = [(k, m, lo) for k, m, lo in marks if lo < len(usable)]  # 마지막 샘플 뒤에 보낸 줄은 "기록 없음"
    if not marks:
        return rows
    earliest = [lo for _, _, lo in marks]
    pos = monotone_match(earliest, len(usable),
                         lambda i, j: math.dist(usable[j]["cart"][:3], marks[i][1]["commanded"][:3]))
    rot = monotone_match(earliest, len(usable), lambda i, j: rot_gap(usable[j]["cart"], marks[i][1]["commanded"]))
    for (k, m, _), jp, jr in zip(marks, pos, rot):
        rows[k].update(pos_mm=math.dist(usable[jp]["cart"][:3], m["commanded"][:3]), pos_t=usable[jp]["t_s"],
                       rot_deg=rot_gap(usable[jr]["cart"], m["commanded"]), rot_t=usable[jr]["t_s"])
    return rows


def print_closest(sent, samples) -> None:
    """`closest_passes` 를 표로. 줄이 많으면 앞뒤만 찍고 요약(중앙 · 95% · 최대)을 붙인다.

    지나가는 중의 기록이라 waypoint 를 정확히 밟지 않는다 — 버퍼가 이어 붙이며 모서리를 깎기 때문이다.
    위치와 자세를 섞어 하나의 수로 만들려면 "1° 를 몇 mm 로 칠까" 를 정해야 하는데 근거가 없어서, 따로 센다.
    홈 근처 waypoint 들처럼 **XYZ 가 같고 각도만 다른** 구간에서는 위치 열이 0 이고 자세 열이 정보를 갖는다.
    """
    rows = closest_passes(sent, samples)
    print(f"\n{'설명':14} | {'보낸 때':>7} | {'위치':>9} {'그때':>7} | {'자세':>8} {'그때':>7}")
    shown = rows if len(rows) <= 40 else rows[:10] + [None] + rows[-10:]
    for r in shown:
        if r is None:
            print(f"{'...':14} | (가운데 {len(rows) - 20}줄 생략)")
        elif "pos_mm" not in r:
            print(f"{r['label']:14} | {r['t_s']:6.2f}s | {'기록 없음':>9}")
        else:
            print(f"{r['label']:14} | {r['t_s']:6.2f}s | {r['pos_mm']:6.2f}mm {r['pos_t']:6.2f}s | "
                  f"{r['rot_deg']:6.2f}° {r['rot_t']:6.2f}s")
    found = [r for r in rows if "pos_mm" in r]
    if found:
        def summary(key, unit):
            v = sorted(r[key] for r in found)
            worst = max(found, key=lambda r: r[key])
            return (f"중앙 {v[len(v) // 2]:.2f} · 95% {v[min(len(v) - 1, int(0.95 * len(v)))]:.2f} · "
                    f"최대 {v[-1]:.2f}{unit} ({worst['label']})")
        print(f"\n{len(found)}/{len(rows)}줄 — 위치 {summary('pos_mm', 'mm')}, 자세 {summary('rot_deg', '°')}")
    print("\n두 열은 **모서리가 얼마나 깎였는지**다 — 0 에 가까우면 그 waypoint 를 거의 밟고 지나갔다는 뜻.")
    print("변환 검증에 쓸 '도착해서 선' 자세가 필요하면 --auto 로 다시 돌린다")


def check_file(path: Path, z_floor: float = Z_FLOOR_MM, stream: bool = False):
    """파일을 읽어 계획표와 경고를 찍는다. (entries, 이동 수, 하한 아래 줄, 이동 사이 설정 줄) 을 돌려준다.

    보내기 전에 파일 전체를 보는 단계다 — `run_gcode` 와 `probe_mirobot` 의 `run` 이 같이 쓴다.
    """
    entries = parse_file(path)
    moves = sum(1 for _, c in entries if pose_of(c) is not None)
    print(f"{path} — 명령 {len(entries)}줄 (이동 {moves}개)"
          f"{'  [stream — 멈추지 않고 이어서, 보고값 안 남음]' if stream else ''}")
    show_plan(entries, z_floor)

    # 세로 하한은 보내기 전에 파일 전체로 본다 — --stream 은 버퍼에 들어간 이동을 취소할 수 없어서
    # 줄마다 보다가 멈추는 방식으로는 막지 못한다
    blocked = low_lines(entries, z_floor)
    low = [row for row in low_lines(entries, Z_WARN_MM) if row[2] >= z_floor]
    if z_floor != Z_FLOOR_MM:
        print(f"\n!! Z 하한을 {z_floor:g}mm 로 바꿨다 (기본 {Z_FLOOR_MM:g})")
    if low:
        print(f"\n!  Z {Z_WARN_MM:g}mm 아래 {len(low)}줄 (경고) — 처음 {', '.join(f'{w} Z{z:g}' for w, _, z in low[:5])}")
    if blocked:
        print(f"\n!! Z 하한 {z_floor:g}mm 아래 {len(blocked)}줄 — 처음 {', '.join(f'{w} Z{z:g}' for w, _, z in blocked[:5])}")
    # --stream 은 설정 줄을 먼저 몰아 보낸다 — 이동 사이의 그리퍼 M4 는 순서가 바뀐다
    mid = stream_blocker(entries)
    if mid:
        print(f"\n!  이동 사이에 설정 줄이 있다 ({mid}) — --auto 로만 실행한다 (--stream 은 거부)")
    return entries, moves, blocked, mid


def refuse_reason(blocked, mid, stream: bool) -> str | None:
    """보내면 안 되는 이유. 없으면 None."""
    if stream and mid:
        return f"\n--stream 은 설정 줄을 먼저 몰아 보내서 {mid} 의 순서가 바뀐다. --auto 로 실행한다"
    if blocked:
        return (f"\n하한 아래 줄이 있어 보내지 않는다. 일부러 내려가는 파일이면 --z-floor 로 낮춘다 "
                f"(작업대에 닿는 플랜지 Z: 연 55.7, 닫은 60.7mm)")
    return None


def execute(probe, entries, moves: int, *, auto: bool, stream: bool = False, home: bool = False,
            settle_timeout: float = 20.0, poll_timeout: float = 0.3, poll_hz: float = 20.0,
            log_path: Path | None = None):
    """이미 열린 포트(`probe`)로 파일을 보낸다. 포트를 열고 닫는 것은 부르는 쪽이 한다.

    줄마다 결과 [(설명, 명령 자세, 보고 자세, 정지까지 초)] 를 돌려준다. 끝 표를 찍을 것이 없으면
    (호밍을 거절했거나 --stream) None. `Ctrl-C` 는 여기서 받아, 그때까지의 결과를 돌려준다.
    """
    results = []
    try:
        if home:
            if input("호밍한다. 로봇이 크게 움직인다. 진행? [y/N] ").strip().lower() != "y":
                return None
            for command in HOME_SEQUENCE:
                probe.send(command, timeout_s=60.0)

        if stream:
            for _, command in entries:  # G90, M20 같은 설정 줄을 먼저
                if pose_of(command) is None:
                    print(f"[설정] {command}")
                    probe.send(command)
            index = run_stream(probe, entries, moves, poll_timeout, settle_timeout, poll_hz)
            print(f"\n{index}개 이동을 보냈다\nlog: {log_path}")
            return None

        index = 0
        for label, command in entries:
            pose = pose_of(command)
            if pose is None:  # G90, M20 같은 설정 줄
                print(f"\n[설정] {command}")
                probe.send(command)
                continue

            index += 1
            print(f"\n[{index}/{moves}] {label}  {command}")
            if not auto:
                answer = input("  보낼까? [Enter 보냄 / s 건너뜀 / q 중단] ").strip().lower()
                if answer == "q":
                    print("  중단")
                    break
                if answer == "s":
                    continue

            lines, _ = probe.send(command)
            if any(is_error(line) for _, line in lines):
                print("  !! 에러 — 멈춘다")
                break

            status_line, settle_s = probe.wait_settled(settle_timeout)
            reported = find_field(fields(status_line), "Cartesian") if status_line else None
            diff = [r - c for r, c in zip(reported[:6], pose)] if reported and len(reported) >= 6 else None
            print(f"  보고: {fmt(reported[:6] if reported else None)}  ({state_of(status_line) if status_line else '?'},"
                  f" {settle_s:.2f}s)" if status_line else "  보고 없음")
            if diff:
                print(f"  차이: {fmt([round(v, 3) for v in diff])}   위치 {math.dist(reported[:3], pose[:3]):.2f}mm")
            probe.log("waypoint", label=label, cmd=command, commanded=pose, reported=reported, settle_s=settle_s)
            results.append((label, pose, reported, settle_s))
    except KeyboardInterrupt:
        print("\n중단 — 로봇은 마지막 명령을 계속 수행할 수 있다")
    return results


def print_results(results, log_path: Path) -> None:
    print(f"\n{'설명':14} | {'위치 차이':>9} | {'자세 차이 (A B C)':>24} | {'정지까지':>7}")
    for label, pose, reported, settle_s in results:
        if not reported or len(reported) < 6:
            print(f"{label:14} | {'보고 없음':>9}")
            continue
        print(f"{label:14} | {math.dist(reported[:3], pose[:3]):8.2f}mm | "
              f"{', '.join(f'{r - c:+.2f}' for r, c in zip(reported[3:6], pose[3:6])):>24} | "
              f"{(f'{settle_s:.2f}s' if settle_s else '미정지'):>7}")
    print(f"\nlog: {log_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("gcode", type=Path)
    parser.add_argument("--port", default="COM4")
    parser.add_argument("--baudrate", type=int, default=115200)
    parser.add_argument("--auto", action="store_true", help="줄마다 묻지 않는다")
    parser.add_argument("--stream", action="store_true",
                        help="멈추지 않고 연달아 보내면서 `?` 로 계속 자세를 받는다 (실제 운용에 가까운 모습)")
    parser.add_argument("--poll-timeout", type=float, default=0.3, help="--stream 에서 `?` 한 번을 기다리는 초")
    parser.add_argument("--poll-hz", type=float, default=20.0,
                        help="--stream 기록 속도. 기본 20Hz 는 LIBERO 제어 주기와 같다. 0 이면 상한 없음")
    parser.add_argument("--dry-run", action="store_true", help="보내지 않고 계획만 보여준다")
    parser.add_argument("--home", action="store_true", help="시작 전에 호밍 ($22=1 $H M20 G90) — 로봇이 크게 움직인다")
    parser.add_argument("--settle-timeout", type=float, default=20.0)
    parser.add_argument("--log-dir", default="data/gcode_run")
    parser.add_argument("--z-floor", type=float, default=Z_FLOOR_MM,
                        help=f"플랜지 Z 하한 mm — 이보다 낮은 이동 줄이 하나라도 있으면 아무것도 보내지 않는다 "
                             f"(기본 {Z_FLOOR_MM:g}, 10/5 실측). Zt 측정처럼 일부러 내려가는 파일만 낮춘다 (예: 40)")
    args = parser.parse_args()

    if args.stream:
        args.auto = True

    entries, moves, blocked, mid = check_file(args.gcode, args.z_floor, args.stream)
    if args.dry_run:
        print("\n--dry-run: 아무것도 보내지 않았다")
        return
    reason = refuse_reason(blocked, mid, args.stream)
    if reason:
        raise SystemExit(reason)

    if serial is None:
        raise SystemExit("pyserial 이 없다: python -m pip install pyserial")
    if args.stream:
        print("\n!! stream: 보낸 줄은 취소되지 않는다. Ctrl-C 를 눌러도 버퍼에 들어간 이동은 끝까지 간다")
    if input(f"\n{args.port} 로 보낸다. 비상정지에 손이 닿는가? [y/N] ").strip().lower() != "y":
        print("취소")
        return

    log_dir = Path(args.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"{time.strftime('%Y%m%d_%H%M%S')}--{args.gcode.stem}.jsonl"
    ser = serial.Serial(port=args.port, baudrate=args.baudrate, timeout=0.05)
    probe = Probe(ser, log_path)
    time.sleep(2)  # 열자마자 들어오는 줄을 받는다. 같은 전원에서 포트만 다시 열어서는 리셋되지 않았다 (10/5)
    for _, line in probe.read_lines(0.5):
        print(f"  boot: {line}")
    probe.log("run_gcode_open", port=args.port, gcode=str(args.gcode), auto=args.auto, z_floor=args.z_floor)
    print(f"log: {log_path}")

    try:
        results = execute(probe, entries, moves, auto=args.auto, stream=args.stream, home=args.home,
                          settle_timeout=args.settle_timeout, poll_timeout=args.poll_timeout,
                          poll_hz=args.poll_hz, log_path=log_path)
    finally:
        ser.close()
        probe.log_file.close()
    if results is not None:
        print_results(results, log_path)


if __name__ == "__main__":
    main()
