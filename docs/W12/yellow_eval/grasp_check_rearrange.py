"""노랑이 섞인 세 블록을 규칙 기반으로 하나씩 집어 보는 시험. 모델과 GPU 를 쓰지 않는다.

usage (training-server, 저장소 폴더에서):
  urop/bin/python docs/W12/yellow_eval/grasp_check_rearrange.py --colors yellow green blue             # 사진만 (로봇 안 움직임)
  urop/bin/python docs/W12/yellow_eval/grasp_check_rearrange.py --colors yellow green blue --execute --only yellow
  urop/bin/python docs/W12/yellow_eval/grasp_check_rearrange.py --colors yellow green blue --execute --repeat 3

--execute 가 없으면 명령을 하나도 보내지 않는다. --execute 면 로봇이 움직인다.
한 번의 흐름 (docs/W11/remote_eval/rearrange.py 의 carry 와 같은 경로, 넓은 범위 WIDE 경로는 뺐다):
  1. 초기 자세에서 손목 사진으로 세 블록을 잰다. 지시하지 않은 색이 보이거나, 블록끼리 4 cm 안이거나,
     29° 넘게 돌아갔거나, 닿지 않는 자리면 움직이지 않고 멈춘다
  2. 블록 위로 가서 손목을 맞추고 내려가 닫고, 들어 올려 초기 자세로 돌아온다
  3. 쥐었는지 확인한다 (place_back.py 와 같다: 그리퍼를 Y 로 20 mm 옮겨도 화면에서 제자리인 색이 쥔 색)
  4. 지시한 색을 쥐었으면 집은 자리에 내려놓고 초기 자세에서 다시 재서 얼마나 밀렸는지 적는다.
     못 쥐었거나 다른 색을 쥐었으면 그리퍼를 닫은 채 초기 자세에서 멈춘다 (사람 확인)
기록: Mirobot_data/W12/yellow_auto/grasp_check/<시각>/results.jsonl 과 사진.
파일 이름이 rearrange.py 로 끝나서 docs/W11/remote_eval/estop.sh 가 이 프로그램도 멈춘다. 이름을 바꾸지 말 것.
"""
import argparse
import json
import math
import sys
import time
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from block_layout_yellow import COLORS as KNOWN_COLORS, YELLOW_HSV, estimate_layout, measure_external, pose_matches  # noqa: E402
from docs.W9.d405.auto_pick import CLOSE_Z, plan_pick  # noqa: E402
from server.policy_client import PolicyClient  # noqa: E402
from server.start_pose import DIRECT_SEGMENT_MM, INITIAL_POSE, move  # noqa: E402

SHIFT = 30.0            # paper 세로 = blocks X + 30
OPEN_S, CLOSED_S, GRIP_S = 40, 60, 1.0
TOP = INITIAL_POSE[2]
TURN_Z = 150.72         # 손목은 이 높이에서 돌린다 (rearrange.py)
C_SIGN = 1.0            # 잰 각 → 손목 C (rearrange.py, 11/13 로봇으로 확인)
MIN_GAP_CM = 4.0        # 2 cm 블록 사이에 벌린 그리퍼가 들어갈 틈 (rearrange.free_spot)
MAX_TURN_DEG = 29.0     # 브리지의 손목 C 한계 30° 안쪽
OK_MOVED_CM, OK_YAW_DEG = 1.5, 10.0   # 내려놓은 뒤 기준 (rearrange.py 의 배치 기준과 같다)
SHIFT_MM, MIN_AREA, SAME_PX = 20.0, 300, 12.0   # place_back.py 의 쥠 확인 값
HSV = {"red": [((0, 100, 50), (12, 255, 255)), ((168, 100, 50), (179, 255, 255))],
       "green": [((35, 70, 40), (90, 255, 255))], "blue": [((90, 70, 40), (140, 255, 255))],
       "yellow": [YELLOW_HSV]}

parser = argparse.ArgumentParser(description="노랑이 섞인 세 블록 집기 시험")
parser.add_argument("--colors", nargs=3, required=True, choices=KNOWN_COLORS, help="매트에 있는 세 색")
parser.add_argument("--only", nargs="+", choices=KNOWN_COLORS, help="이 색만 집는다 (기본: 세 색 모두)")
parser.add_argument("--repeat", type=int, default=1, help="색마다 몇 번 집을지")
parser.add_argument("--execute", action="store_true", help="로봇을 움직인다. 없으면 사진만 찍는다")
args = parser.parse_args()
colors = tuple(args.colors)
if len(set(colors)) != 3:
    sys.exit("--colors 에는 서로 다른 세 색을 준다")
targets = tuple(args.only or colors)
if set(targets) - set(colors):
    sys.exit(f"--only 의 색은 --colors 안에 있어야 한다: {targets}")
if args.repeat < 1:
    sys.exit("--repeat 는 1 이상")

client = PolicyClient("http://127.0.0.1:8891", timeout_s=120)
pose = list(INITIAL_POSE)
out = REPO / "Mirobot_data/W12/yellow_auto/grasp_check" / datetime.now().strftime("%Y%m%d_%H%M%S")
out.mkdir(parents=True, exist_ok=True)


def log(row):
    with (out / "results.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def save(name, rgb):
    cv2.imwrite(str(out / f"{name}.png"), cv2.cvtColor(np.asarray(rgb, np.uint8), cv2.COLOR_RGB2BGR))


def go(goal):
    global pose
    settled = move(client, pose, goal, DIRECT_SEGMENT_MM, settle=False)
    pose = list(settled["cart6"])
    if math.dist(pose[:3], goal[:3]) > 2:
        raise RuntimeError(f"도착 실패: {pose[:3]} != {goal[:3]}")


def to_initial():
    go([INITIAL_POSE[0], pose[1], pose[2], 0, 0, 0])
    go([pose[0], pose[1], TOP, 0, 0, 0])
    go([INITIAL_POSE[0], pose[1], TOP, 0, 0, 0])
    go(list(INITIAL_POSE))


def above(xy):  # Y first at the initial X, then X (plan_pick checks exactly these corners)
    go([pose[0], pose[1], TOP, 0, 0, 0])
    go([INITIAL_POSE[0], pose[1], TOP, 0, 0, 0])
    go([INITIAL_POSE[0], xy[1], TOP, 0, 0, 0])
    go([xy[0], xy[1], TOP, 0, 0, 0])


def xy_of(color, paper):  # (세로, 가로) cm -> closing X, Y mm. 닿지 않는 자리면 ValueError
    return plan_pick(color, (paper[0] - SHIFT, paper[1])).target_mm[:2]


def grip(s):
    client.command(f"M4 S{s}")
    time.sleep(GRIP_S)


def measure():
    """초기 자세에서 움직이지 않고 잰다. (위치, 돌아간 각 −45..45°, 문제 목록, 관측)"""
    for _ in range(5):  # 손목 사진 한 장에서 가끔 색 덩어리가 둘로 잡힌다 (rearrange.py, 11/15)
        obs = client.observation()
        doc = estimate_layout(obs["rgb"], list(obs["cart6"]))
        found = {c: tuple(doc["paper_xy_cm"][c]) if doc["paper_xy_cm"].get(c) else None for c in colors}
        if all(found.values()):
            break
        time.sleep(3)
    problems = [f"{c}: 손목 사진에서 못 찾음 ({(doc.get('errors') or {}).get(c)})" for c in colors if not found[c]]
    external = measure_external(obs["external_rgb"]) if obs.get("external_rgb") is not None else {}
    for c in KNOWN_COLORS:
        if c in colors:
            continue
        error = (doc.get("errors") or {}).get(c, "")
        if doc["paper_xy_cm"].get(c) or (error and "found 0" not in error):
            problems.append(f"{c}: 매트에 없어야 하는데 손목 사진에 보임")
        if external.get(c):
            problems.append(f"{c}: 매트에 없어야 하는데 외부 사진에 보임 {external[c]}")
    yaw = {}
    for c in colors:
        v = (doc.get("yaw_mod_90_deg") or {}).get(c)
        yaw[c] = 0.0 if v is None else (v if v <= 45 else v - 90)
    placed = [c for c in colors if found[c]]
    for i, a in enumerate(placed):
        for b in placed[i + 1:]:
            if math.dist(found[a], found[b]) < MIN_GAP_CM:
                problems.append(f"{a} · {b}: {math.dist(found[a], found[b]):.1f} cm 로 너무 가깝다 ({MIN_GAP_CM:g} cm 이상)")
    for c in placed:
        if abs(yaw[c]) > MAX_TURN_DEG:
            problems.append(f"{c}: {yaw[c]:.0f}° 돌아감 (손목 한계 {MAX_TURN_DEG:g}°)")
        try:
            xy_of(c, found[c])
        except ValueError as error:
            problems.append(str(error))
    for c in placed:
        ext = f", 외부 {external[c]}" if external.get(c) else ", 외부 못 잼"
        print(f"  {c}: 세로 {found[c][0]:.1f}, 가로 {found[c][1]:.1f}, 돌아간 각 {yaw[c]:+.0f}°{ext}", flush=True)
    return found, yaw, problems, obs


def blobs(rgb):
    hsv = cv2.cvtColor(np.asarray(rgb, np.uint8), cv2.COLOR_RGB2HSV)
    result = {}
    for color, ranges in HSV.items():
        mask = sum(cv2.inRange(hsv, lo, hi) for lo, hi in ranges).clip(0, 255).astype(np.uint8)
        n, _, stats, centroids = cv2.connectedComponentsWithStats(mask, connectivity=8)
        if n > 1:
            i = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            result[color] = (int(stats[i, cv2.CC_STAT_AREA]), tuple(float(v) for v in centroids[i]))
    return result


def held_colors(name):
    """그리퍼를 Y 로 20 mm 옮겨도 화면에서 제자리인 색 (place_back.py). 초기 자세에서 시작하고 끝난다."""
    time.sleep(0.3)
    rgb = client.observation()["rgb"]
    save(name, rgb)
    first = blobs(rgb)
    side = list(INITIAL_POSE)
    side[1] += SHIFT_MM
    go(side)
    time.sleep(0.3)
    second = blobs(client.observation()["rgb"])
    go(list(INITIAL_POSE))
    return [c for c in HSV if first.get(c) and second.get(c) and min(first[c][0], second[c][0]) >= MIN_AREA
            and math.dist(first[c][1], second[c][1]) <= SAME_PX]


def pick(color, src, turn):
    a = xy_of(color, src)
    c = max(-MAX_TURN_DEG, min(MAX_TURN_DEG, C_SIGN * turn))
    print(f"  {color}: 집기 X {a[0]:.1f} Y {a[1]:.1f}" + (f", 손목 C {c:+.0f}°" if c else ""), flush=True)
    grip(OPEN_S)
    above(a)
    go([a[0], a[1], TURN_Z, 0, 0, 0])
    go([a[0], a[1], TURN_Z, 0, 0, c])
    go([a[0], a[1], CLOSE_Z, 0, 0, c])
    grip(CLOSED_S)
    go([a[0], a[1], TURN_Z, 0, 0, c])
    go([a[0], a[1], TURN_Z, 0, 0, 0])
    to_initial()
    return a


def put_down(a):
    above(a)
    go([a[0], a[1], CLOSE_Z, 0, 0, 0])
    grip(OPEN_S)
    go([a[0], a[1], TOP, 0, 0, 0])
    to_initial()


health = client.health()
if health.get("fault"):
    sys.exit(f"브리지 오류 상태: {health['fault']}")
start = client.observation()
if str(start.get("state", "")).lower() != "idle":
    sys.exit(f"로봇이 Idle 이 아님: {start.get('state')}")
if not pose_matches(list(start["cart6"])):
    sys.exit(f"초기 자세가 아니어서 재지 않음: {[round(v, 1) for v in start['cart6']]}")
pose = list(start["cart6"])
print(f"기록 폴더: {out}", flush=True)
print("측정:", flush=True)
found, yaw, problems, obs = measure()
save("start_wrist", obs["rgb"])
if obs.get("external_rgb") is not None:
    save("start_external", obs["external_rgb"])
log(dict(kind="start", colors=colors, targets=targets, repeat=args.repeat, execute=args.execute, found=found, yaw=yaw,
         problems=problems))
if problems:
    print("시작하지 않음:", *problems, sep="\n  ", flush=True)
    sys.exit(2)
if not args.execute:
    print("MEASURE_OK 세 블록을 다 잼. 로봇은 움직이지 않았다.", flush=True)
    sys.exit(0)

client.command("M20")   # 전원을 새로 켜면 관절 모드로 시작한다 (rearrange.py, 11/16)
client.command("G90")
passed, total = 0, 0
for round_no in range(1, args.repeat + 1):
    for color in targets:
        total += 1
        name = f"{color}_{round_no}"
        print(f"=== {name}", flush=True)
        found, yaw, problems, _ = measure()
        if problems:
            log(dict(kind="stopped", trial=name, problems=problems))
            print("멈춤 (로봇은 초기 자세):", *problems, sep="\n  ", flush=True)
            sys.exit(2)
        src, turn = found[color], yaw[color]
        spot = pick(color, src, turn)
        held = held_colors(f"{name}_held")
        print(f"  쥔 색: {held or '없음'}", flush=True)
        if held != [color]:
            log(dict(kind="grasp", trial=name, color=color, src=src, turn_deg=turn, close_xy=spot, held=held, passed=False))
            print(f"GRASP_FAIL {name}: 쥔 색 {held or '없음'}. 그리퍼를 닫은 채 초기 자세에서 멈췄다. "
                  "블록을 쥐고 있을 수 있으니 매트와 그리퍼를 보고 다시 시작한다.", flush=True)
            sys.exit(3)
        put_down(spot)
        after, after_yaw, problems, obs = measure()
        save(f"{name}_after", obs["rgb"])
        moved = math.dist(after[color], src) if after.get(color) else None
        ok = moved is not None and moved <= OK_MOVED_CM and abs(after_yaw[color]) <= OK_YAW_DEG
        passed += ok
        log(dict(kind="grasp", trial=name, color=color, src=src, turn_deg=turn, close_xy=spot, held=held,
                 after=after.get(color), moved_cm=moved and round(moved, 2), yaw_after_deg=after_yaw[color], passed=ok))
        print(f"  내려놓은 뒤: 밀림 {'못 잼' if moved is None else f'{moved:.1f} cm'}, 돌아간 각 {after_yaw[color]:+.0f}° → "
              f"{'통과' if ok else '기준 벗어남'}", flush=True)
print(f"GRASP_DONE 통과 {passed}/{total}. 기록: {out / 'results.jsonl'}", flush=True)
sys.exit(0 if passed == total else 4)
