"""블록을 둘 수 있는 최대 범위를 실제로 블록을 옮겨 놓아 보며 확인한다 (사용자 11/15).

usage (WSL, /root/UROP, 브리지 터널 127.0.0.1:8891): urop/bin/python <this> [out.csv]
빨강 블록 하나를 범위 가장자리 점마다 규칙 기반으로 옮겨 놓고(잡는 높이 Z 70.72 까지 내려가 놓는다),
초기 자세로 돌아가 손목 사진으로 그 블록이 보이는지 · 어디로 재지는지 적는다. 그다음 놓은 자리에서 다시 집어 다음 점으로 간다.
선마다 안쪽 후보부터 바깥으로 나가며 내려가 보고, 로봇이 거부하면 마지막으로 닿은 곳에 블록을 놓는다.
낮은 높이의 먼 곳은 E118 이 아니라 A102 Soft limit:Y (어깨 관절 한계)로 거부되고 브리지가 fault 로 잠긴다 (11/15 확인,
로봇은 움직이지 않고 Idle). 그때는 브리지만 다시 켜고(remote_eval/bridge_restart.sh) 이어서 한다.
usage 2: <this> <out.csv> <시작 번호> — 빨강을 쥔 채 멈춘 뒤 그 번호 선부터 이어서 한다 (CSV 에 덧붙인다).

옆으로는 Z 150.72 (가장 멀리 닿는 높이, 반경 301 mm)에서만 움직인다. 초록 · 파랑은 먼저 가운데(세로 21, 가로 ±5)로 치운다.
시험하는 가장자리 (로봇 X · Y mm):
- 바깥 원호: 방향 -40° ~ +27°, 반경 274 → 299 mm 를 5 mm 씩 늘려 가며 마지막으로 닿는 곳
- -Y 쪽 끝: Y -196 (가로 -19, 손목 화면 끝) / +Y 쪽 끝: Y +138 (가로 14)
  +Y 쪽은 로봇이 아니라 매트 옆 상자와 케이블 때문에 가로 14 에서 멈춘다 (11/15 외부 · 손목 사진으로 확인)
- 안쪽 끝: X 145 (세로 15). 그보다 베이스 쪽은 팔 · 카메라가 몸체에 닿는지 사람이 보면서 해야 해서 재지 않는다
브리지 fault 가 생기면 바로 끝낸다. 끝나면 빨강을 가운데에 두고 초기 자세로 돌아간다.
"""
import csv
import math
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, "/root/UROP")
from common.block_layout import estimate_layout  # noqa: E402
from server.policy_client import PolicyClient  # noqa: E402
from server.start_pose import DIRECT_SEGMENT_MM, INITIAL_POSE, move  # noqa: E402

FIT_X, FIT_Y = (9.87, 292.7), (10.15, -3.6)   # docs/W9/d405/auto_pick.py: paper cm -> closing mm
CLOSE_Z, TRAVEL_Z = 70.72, 150.72
OPEN_S, CLOSED_S, GRIP_S = 40, 60, 1.0
PARK = {"green": (21.0, 5.0), "blue": (21.0, -5.0)}   # (세로, 가로)
HOME_RED = (21.0, 0.0)
HERE = Path(__file__).resolve().parent
OUT = sys.argv[1] if len(sys.argv) > 1 else str(HERE / "data/place_range_verify.csv")
c = PolicyClient("http://127.0.0.1:8891", timeout_s=120)
pose = [0.0] * 6


def to_mm(paper):
    return FIT_X[0] * (paper[0] - 30) + FIT_X[1], FIT_Y[0] * paper[1] + FIT_Y[1]


def to_paper(xy):
    return (xy[0] - FIT_X[1]) / FIT_X[0] + 30, (xy[1] - FIT_Y[1]) / FIT_Y[0]


RESTART = str(HERE / "remote_eval/bridge_restart.sh")


def clear_fault():
    """A refused move can latch the bridge fault (A102): restart the bridge only. The robot stays where it is."""
    time.sleep(2)
    try:
        faulted = bool(c.health().get("fault"))
    except RuntimeError:  # the client raises when /health says ok=false
        faulted = True
    if faulted:
        subprocess.run(["bash", RESTART], check=True, timeout=240)
        c.command("G90")


def read_pose():
    for _ in range(6):  # right after a refusal the bridge can answer 503 once or twice
        try:
            return list(c.observation()["cart6"])
        except RuntimeError:
            time.sleep(2)
    return list(c.observation()["cart6"])


def go(x, y, z):
    global pose
    pose = list(move(c, pose, [x, y, z, 0, 0, 0], DIRECT_SEGMENT_MM, settle=False)["cart6"])
    if math.dist(pose[:3], (x, y, z)) > 2:
        raise RuntimeError(f"not at goal: {[round(v, 1) for v in pose[:3]]}")


def grip(s):
    c.command(f"M4 S{s}")
    time.sleep(GRIP_S)


def try_reach(x, y):
    """Sideways at TRAVEL_Z to (x, y), then straight down to CLOSE_Z. Returns '' or the refusal text."""
    global pose
    try:
        if pose[2] < TRAVEL_Z - 1:
            go(pose[0], pose[1], TRAVEL_Z)
        go(x, y, TRAVEL_Z)
        go(x, y, CLOSE_Z)
        return ""
    except Exception as exc:  # noqa: BLE001 — the robot's refusal comes back as an error
        clear_fault()
        pose = read_pose()
        if pose[2] < TRAVEL_Z - 1:
            go(pose[0], pose[1], TRAVEL_Z)
        return str(exc)[:90] or "refused"


def must_reach(x, y):
    why = try_reach(x, y)
    if why:
        raise SystemExit(f"could not reach a known-good point {x:.0f}, {y:.0f}: {why}")


def measure():
    """Layout document from the wrist photo at the initial pose (a few photos: one can split a blob)."""
    if pose[2] < TRAVEL_Z - 1:
        go(pose[0], pose[1], TRAVEL_Z)
    go(INITIAL_POSE[0], 0.0, TRAVEL_Z)
    go(*INITIAL_POSE[:3])
    doc = {}
    for _ in range(5):
        o = c.observation()
        doc = estimate_layout(o["rgb"], list(o["cart6"]))
        if not doc.get("errors"):
            break
        time.sleep(3)
    go(INITIAL_POSE[0], 0.0, TRAVEL_Z)
    return doc


def pick(xy):
    grip(OPEN_S)
    must_reach(*xy)
    grip(CLOSED_S)
    go(xy[0], xy[1], TRAVEL_Z)


def place(xy):
    must_reach(*xy)
    grip(OPEN_S)
    go(xy[0], xy[1], TRAVEL_Z)


arc = lambda th, r: (r * math.cos(math.radians(th)), r * math.sin(math.radians(th)))  # noqa: E731
RADII = (274, 279, 284, 289, 294, 299)
TESTS = [("-Y 끝 안쪽", [(145, -196)]), ("-Y 끝 바깥쪽", [(190, -196)])]
TESTS += [(f"원호 {th:+d}°", [arc(th, r) for r in RADII]) for th in (-40, -30, -20, -10, 0, 10, 20, 27)]
TESTS += [("+Y 끝 바깥쪽", [(200, 128), (200, 138)]), ("+Y 끝 안쪽", [(145, 128), (145, 138)]),
          ("안쪽 끝 +Y", [(145, 70)]), ("안쪽 끝 가운데", [(145, 0)]), ("안쪽 끝 -Y", [(145, -100)]),
          ("손목 화면 -Y 쪽 가로 -17", [(190, -176)]), ("손목 화면 -Y 쪽 가로 -15", [(190, -156)])]

START = int(sys.argv[2]) if len(sys.argv) > 2 else 0
rows = []
clear_fault()
c.command("G90")
pose = read_pose()
if START:  # resumed with red in the gripper
    rows = list(csv.DictReader(open(OUT, encoding="utf-8")))[:START]
    last = [r for r in rows if r["reached_x_mm"]][-1]
    held_from = (float(last["reached_x_mm"]), float(last["reached_y_mm"]))
else:
    doc = measure()
    found = {k: tuple(v) for k, v in (doc.get("paper_xy_cm") or {}).items() if v}
    print("start", {k: [round(float(a), 1) for a in v] for k, v in found.items()}, doc.get("errors"), flush=True)
    if set(found) != {"red", "green", "blue"}:
        sys.exit("세 블록을 다 찾지 못함 — 시작하지 않음")
    for color, spot in PARK.items():
        if math.dist(found[color], spot) > 1.0:
            pick(to_mm(found[color]))
            place(to_mm(spot))
            print("parked", color, spot, flush=True)
    held_from = to_mm(found["red"])
    pick(held_from)
for name, candidates in TESTS[START:]:
    refused, reached = "", None
    for x, y in candidates:  # inside -> outside: stop at the first refusal
        why = try_reach(x, y)
        if why:
            refused = f"{x:.0f},{y:.0f}: {why}"
            break
        reached = (x, y)
    if reached is None:  # nowhere on this line: put the block back where it came from
        place(held_from)
        row = dict(point=name, reached_x_mm="", reached_y_mm="", radius_mm="", paper_s_cm="", paper_g_cm="",
                   seen="", seen_s_cm="", seen_g_cm="", yaw_deg="", refused=refused, camera_error="")
    else:
        must_reach(*reached)
        grip(OPEN_S)
        go(reached[0], reached[1], TRAVEL_Z)
        d = measure()
        seen = (d.get("paper_xy_cm") or {}).get("red")
        s, g = to_paper(reached)
        row = dict(point=name, reached_x_mm=round(reached[0], 1), reached_y_mm=round(reached[1], 1),
                   radius_mm=round(math.hypot(*reached), 1), paper_s_cm=round(s, 1), paper_g_cm=round(g, 1),
                   seen=bool(seen), seen_s_cm=round(float(seen[0]), 1) if seen else "",
                   seen_g_cm=round(float(seen[1]), 1) if seen else "",
                   yaw_deg=(d.get("yaw_mod_90_deg") or {}).get("red", ""), refused=refused,
                   camera_error=str((d.get("errors") or {}).get("red", "")))
        held_from = reached
    rows.append(row)
    print("POINT", row, flush=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    pick(held_from)
place(to_mm(HOME_RED))
go(INITIAL_POSE[0], 0.0, TRAVEL_Z)
go(*INITIAL_POSE[:3])
print("VERIFY_DONE", time.strftime("%T"), OUT, flush=True)
