"""시행 뒤: 블록을 쥐고 있는지 확인하고(held check), 쥐고 있으면 집었던 자리에 내려놓고 초기 위치로 간다.

usage (WSL, ~/UROP): urop/bin/python <this> <trial dir>     **최적화 중에만 쓴다** (사용자 11/13)

held check — 자동 판정(VisualPickupDetector)은 블록을 깊게 쥐면 블록이 손목 화면 아래로 빠져 놓친다
(11/13 I6red: 실제로 쥐었는데 빨강 3,900 px < 기준 26,000 px). 그래서 움직임으로 확인한다:
  초기 자세에서 손목 사진 → 그리퍼를 Y 로 20 mm 옮겨 다시 찍기 → 원래 자리로.
  쥔 블록은 그리퍼와 같이 움직여 화면에서 제자리에 있고, 매트 위 블록은 20 mm 만큼(수십 px) 밀린다.
  색마다 가장 큰 덩어리가 두 사진 모두 300 px 이상이고 중심이 12 px 안에서 같으면 그 색을 쥔 것으로 본다.
내려놓기 — 그리퍼를 처음 닫은 칸(events 의 target gripper_s 60)의 X·Y, 그 Z + 2 mm 에서 연다 (AUTO_COLLECT.md D7 과 같은 방식).
결과: <trial>/held.json  {"held": "red"|"green"|"blue"|null, ...}
"""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from server.policy_client import PolicyClient  # noqa: E402
from server.start_pose import DIRECT_SEGMENT_MM, INITIAL_POSE, OPEN_S, move, return_to_initial  # noqa: E402

# MIN_AREA: 깊게 쥔 블록은 화면 아래로 빠져 약 1,000 px 만 보인다 (11/13 I8red 1,125 px — 1,500 기준이 놓쳤다).
# 매트 위 블록도 1,000–1,300 px 라 넓이로는 못 가른다. 가르는 것은 움직임: 쥔 블록 6 px, 매트 블록 33–38 px (20 mm 이동).
SHIFT_MM, MIN_AREA, SAME_PX, PLACE_MARGIN_MM = 20.0, 300, 12.0, 2.0
HSV = {"red": [((0, 100, 50), (12, 255, 255)), ((168, 100, 50), (179, 255, 255))],
       "green": [((35, 70, 40), (90, 255, 255))], "blue": [((90, 70, 40), (140, 255, 255))]}  # VisualPickupDetector 와 같은 범위

trial = Path(sys.argv[1])
client = PolicyClient("http://127.0.0.1:8891", timeout_s=120)
log = lambda text: print(text, flush=True)  # noqa: E731


def blobs(rgb):
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    found = {}
    for color, ranges in HSV.items():
        mask = sum(cv2.inRange(hsv, lo, hi) for lo, hi in ranges).clip(0, 255).astype(np.uint8)
        n, _, stats, centroids = cv2.connectedComponentsWithStats(mask, connectivity=8)
        if n > 1:
            i = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            found[color] = (int(stats[i, cv2.CC_STAT_AREA]), tuple(float(v) for v in centroids[i]))
    return found


def at(pose):
    current = list(client.observation()["cart6"])
    settled = move(client, current, pose, DIRECT_SEGMENT_MM, settle=False)
    if math.dist(settled["cart6"][:3], pose[:3]) > 2:
        raise RuntimeError(f"도착 실패 {settled['cart6'][:3]} != {pose[:3]}")
    time.sleep(0.3)
    return client.observation()


health = client.health()
if health.get("fault"):
    sys.exit(f"place_back: 브리지 오류 상태 — 브리지를 다시 켜고 호밍: {health['fault']}")
if str(client.observation().get("state", "")).lower() != "idle":
    sys.exit("place_back: 로봇이 Idle 이 아님")
# Pull X in at the current height before return_to_initial goes straight up: from a far pose (radius 282
# at Z 207, 11/13) the straight lift to Z 230.72 (reach 277) is refused with E118.
_now = list(client.observation()["cart6"])
if math.hypot(_now[0], _now[1]) > 270:
    move(client, _now, [INITIAL_POSE[0], _now[1], _now[2]] + _now[3:], DIRECT_SEGMENT_MM, settle=False)
events = return_to_initial(client, log=lambda t: None)
first = blobs(at(list(INITIAL_POSE))["rgb"])
side = list(INITIAL_POSE)
side[1] += SHIFT_MM
second = blobs(at(side)["rgb"])
at(list(INITIAL_POSE))
held = None
for color in HSV:
    a, b = first.get(color), second.get(color)
    if a and b and min(a[0], b[0]) >= MIN_AREA and math.dist(a[1], b[1]) <= SAME_PX:
        held = color
record = dict(held=held, first={c: [v[0], [round(x) for x in v[1]]] for c, v in first.items()},
              shifted={c: [v[0], [round(x) for x in v[1]]] for c, v in second.items()},
              shift_mm=SHIFT_MM, min_area_px=MIN_AREA, same_px=SAME_PX)
(trial / "held.json").write_text(json.dumps(record), encoding="utf-8")
log(f"place_back: held={held} " + " ".join(f"{c}:{first.get(c, (0,))[0]}px/{second.get(c, (0,))[0]}px" for c in HSV))
if held:
    rows = [json.loads(line) for line in (trial / "policy/events.jsonl").open(encoding="utf-8")]
    close = next(e for e in rows if e.get("kind") == "target" and e.get("gripper_s") == 60)
    x, y, z = close["cart6"][:3]
    # far spots (beyond the 277 mm the arm reaches at the top height): travel at Z 150.72 (reach 301), 11/15 WIDE
    top = 150.72 if max(math.hypot(INITIAL_POSE[0], y), math.hypot(x, y)) > 270 else INITIAL_POSE[2]
    above = [x, y, top, 0, 0, 0]
    if top != INITIAL_POSE[2]:
        at([INITIAL_POSE[0], 0.0, top, 0, 0, 0])
    at([INITIAL_POSE[0], y, top, 0, 0, 0])  # Y first, then X (auto_pick path)
    at(above)
    at([x, y, z + PLACE_MARGIN_MM, 0, 0, 0])
    client.command(f"M4 S{OPEN_S}")
    time.sleep(1.0)
    at(above)
    at([INITIAL_POSE[0], y, top, 0, 0, 0])
    if top != INITIAL_POSE[2]:
        at([INITIAL_POSE[0], 0.0, top, 0, 0, 0])
    at(list(INITIAL_POSE))
    log(f"place_back: {held} 내려놓음 X {x:.1f} Y {y:.1f} Z {z + PLACE_MARGIN_MM:.1f}")
log("place_back: 초기 위치")
