"""W12 PLACE 최적화: 블록 네 개(빨강·초록·파랑·노랑)를 규칙 기반으로 옮겨 원하는 배치를 만든다 (사용자 11/22).

Mirobot_data/W12/pick_place/rearrange.py (로봇 노트북에만 있는 놓기 수집용 사본) 를 복사해 고쳤다. 원본은 그대로 둔다.
원본과 다른 곳: 노랑을 더한 네 블록 (docs/W12/yellow_eval/block_layout_yellow.py 로 잼), 목표 배치를 JSON 인자로,
정렬 기준 OK_CM 기본 1.0 cm, 시작할 때 그리퍼에 블록을 쥐고 있으면 빈 자리에 먼저 내려놓는다,
주차 자리를 세로 15–27 로 넓혔다. 넓은 범위(WIDE) 경로는 쓰지 않는다 — 모든 집기 · 놓기 자리는
docs/W9/d405/auto_pick.plan_pick 이 common/workspace.py 안전 범위(X 145–265, Y ±175 mm)와 초기 높이 도달 반경
277 mm 를 검사한 뒤에만 간다. 파일 이름이 rearrange.py 로 끝나서 docs/W11/remote_eval/estop.sh 가 이 프로그램도 멈춘다.

usage (OASYS, 저장소 폴더, 브리지 터널 127.0.0.1:8891): urop/bin/python <this> '<{"red": [세로, 가로], ...}>' [이름]
"""
import itertools
import json
import math
import os
import sys
import time
from pathlib import Path

# WSL(GPU 노트북)에서는 배포본 ~/UROP, 로봇 노트북(Windows)에서는 이 저장소를 쓴다
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from block_layout_place import EXTERNAL_HSV, estimate_layout, measure_external  # noqa: E402
from docs.W9.d405.auto_pick import CLOSE_Z, FIT_X, FIT_Y, plan_pick  # noqa: E402
from server.policy_client import PolicyClient  # noqa: E402
from server.start_pose import DIRECT_SEGMENT_MM, INITIAL_POSE, move  # noqa: E402

SHIFT = 30.0            # paper 세로 = blocks X + 30
PLACE_SPOT, PLACE_CLEAR_CM = (25.0, 0.0), 5.0   # W12 사본: 놓을 자리 (세로, 가로) cm = auto_pick.PLACE_MAT_CM, PLACE_CLEAR_CM
# PLACE_LOST (11/23 01:20): 로봇이 닿지 않는 곳에 떨어진 색은 옮기지도 재지도 않는다 (파랑이 받침 옆 세로 0.3, 가로 −24.9 에 떨어짐)
LOST = tuple(x for x in os.environ.get("PLACE_LOST", "").split(",") if x)
COLORS = tuple(c for c in ("red", "green", "blue", "yellow") if c not in LOST)
OK_CM = float(os.environ.get("OK_CM", "1.0"))  # W12 사본 (사용자 11/19): 예전 1.5 cm → 0.3 (가장자리 가로 +10–11 에서 정렬이 8 mm 어긋나 못 맞춤) → 0.5. 손목 측정 오차 평균 0.2, p95 0.35 cm
YAW_OK_DEG, CLEAR_CM = float(os.environ.get("YAW_OK_DEG", "10")), 6.0  # 10° = auto_pick.YAW_WARN_DEG; 수집은 45 (11/15: 30° 넘게 돌아간 블록은 손목 C 한계 30° 와 홈 파인 손가락 때문에 바로 세우지 못한다)
C_SIGN = float(os.environ.get("C_SIGN", "1"))  # measured turn → wrist C; checked on the robot 11/13
OPEN_S, CLOSED_S, GRIP_S = 40, 60, 1.0
TOP = INITIAL_POSE[2]
TURN_Z = 150.72  # widest reach (docs/W11/README.md#doc-reach-limit), above the 2 cm blocks
# WIDE=1 (11/15): 블록을 둘 수 있는 최대 범위까지 옮긴다 (Mirobot_data/W11/WORKSPACE_RANGE.md).
# 옆으로는 Z 150.72 에서만 움직이고(반경 301 mm), 잡는 높이 한계는 실측 284 mm 에서 4 mm 안쪽을 쓴다.
# 284 mm 를 넘으면 로봇이 A102 Soft limit 으로 거부하고 브리지가 fault 로 잠긴다.
WIDE = False  # 11/22 20:15: 넓은 범위 끝(가로 −20.5)에서 다시 집기가 빗나가 블록을 밀었다 → 일반 경로만 (plan_pick 검사, 손목 측정)
PARK = (16.0, -20.5)   # place_opt.PARK 와 같게. 로봇 X 154.5 · Y −211.7 mm, 반경 262 (넓은 범위 X≥145, Y≥−220, 반경≤280 안)
PARK_OK_CM = 3.0       # 주차 블록은 외부 카메라로만 잰다 (손목보다 약 1.2 cm 덜 정확, common/block_layout.measure_external)
WIDE_X_MIN, WIDE_Y, WIDE_REACH = 145.0, (-220.0, 140.0), 280.0  # auto_pick.WIDE_LIMITS_MM 와 같게 (+Y 140: 가로 14 = Y 138.5)
TRAVEL = TURN_Z if WIDE else TOP

target = {c: tuple(v) for c, v in json.loads(sys.argv[1]).items() if c in COLORS}  # (세로, 가로)
NAME = sys.argv[2] if len(sys.argv) > 2 else "layout"
assert set(target) == set(COLORS), f"네 색의 목표가 필요: {sorted(target)}"
client = PolicyClient("http://127.0.0.1:8891", timeout_s=120)
pose = list(INITIAL_POSE)


def go(goal):
    global pose
    settled = move(client, pose, goal, DIRECT_SEGMENT_MM, settle=False)
    pose = list(settled["cart6"])
    if math.dist(pose[:3], goal[:3]) > 2:
        raise RuntimeError(f"도착 실패: {pose[:3]} != {goal[:3]}")


def to_initial():
    # Pull X in at the current height first: the arm can be left far out (radius 282 at Z 207 after a
    # b16 run on 11/13), where going straight up to Z 230.72 (reach 277) is refused with E118.
    if WIDE:  # 11/15: (198.67, Y -201) 에서 Z 230.72 로 올리면 반경 283 > 277 로 E118 — Z 150.72 에서 X·Y 모두 들인다
        if pose[2] < TURN_Z - 1:
            go([pose[0], pose[1], TURN_Z, 0, 0, 0])
        go([INITIAL_POSE[0], 0.0, pose[2], 0, 0, 0])
    go([INITIAL_POSE[0], pose[1], pose[2], 0, 0, 0])
    go([pose[0], pose[1], TOP, 0, 0, 0])
    go([INITIAL_POSE[0], pose[1], TOP, 0, 0, 0])
    go(list(INITIAL_POSE))


def above(xy):  # Y first at the initial X, then X (plan_pick checks exactly these corners)
    if WIDE:  # straight to the spot at the widest-reach height
        if abs(pose[2] - TURN_Z) > 1:
            go([pose[0], pose[1], TURN_Z, 0, 0, 0])
        go([xy[0], xy[1], TURN_Z, 0, 0, 0])
        return
    go([pose[0], pose[1], TOP, 0, 0, 0])
    go([INITIAL_POSE[0], pose[1], TOP, 0, 0, 0])
    go([INITIAL_POSE[0], xy[1], TOP, 0, 0, 0])
    go([xy[0], xy[1], TOP, 0, 0, 0])


def xy_of(paper, pick=False):  # (세로, 가로) cm -> closing X, Y mm
    if WIDE:
        x, y = FIT_X[0] * (paper[0] - SHIFT) + FIT_X[1], FIT_Y[0] * paper[1] + FIT_Y[1]
        # 집을 때는 X 124 까지: 집고 놓을 때마다 블록이 베이스 쪽으로 1–2 cm 씩 밀린다 (11/15 T33 X 133).
        # X 140 안쪽은 손목을 B 15° 기울여 집는다 (carry). 브리지 X 하한은 수집 동안 bridge_x_min.txt 로 120
        if x < (124.0 if pick else WIDE_X_MIN) or not WIDE_Y[0] <= y <= WIDE_Y[1] or math.hypot(x, y) > WIDE_REACH:
            raise ValueError(f"(세로 {paper[0]}, 가로 {paper[1]}) 는 넓은 범위 밖: X {x:.0f} Y {y:.0f} mm")
        return (x, y)
    try:
        plan = plan_pick("red", (paper[0] - SHIFT, paper[1]))
    except ValueError:
        # 블록이 안전 하한(X 145 = 세로 15.13) 바로 앞에 있으면(정책 · 떨어뜨림으로 밀린 경우) 0.5 cm 까지는 하한에서 집는다.
        # 그리퍼가 벌어진 폭 안이라 블록 안쪽을 잡는다. 더 멀면 그대로 실패시킨다 (11/22 21:00 S1)
        lo = paper[0]
        for _ in range(12):           # plan_pick 이 받아 주는 가장 앞쪽 세로를 0.05 cm 씩 찾는다 (최대 0.6 cm)
            lo += 0.05
            try:
                plan = plan_pick("red", (lo - SHIFT, paper[1]))
                break
            except ValueError:
                plan = None
        if not pick or plan is None:
            raise
        print(f"    세로 {paper[0]:.2f} 는 안전 하한 앞: 세로 {lo:.2f} 에서 집는다", flush=True)
    return plan.target_mm[:2]


def grip(s):
    client.command(f"M4 S{s}")
    time.sleep(GRIP_S)


def measure(skip=()):
    """(위치 {색: (세로, 가로)}, 돌아간 각 {색: −45..45°}) — yaw mod 90 을 가장 가까운 반듯한 방향 기준 부호 있는 각으로.
    skip: 재지 않을 색 (11/17: 그리퍼에 든 블록). 그 색은 None 으로 돌려준다."""
    to_initial()
    for _ in range(5):  # 손목 사진 한 장에서 가끔 색 덩어리가 둘로 잡힌다 (11/15 green found 2): 몇 장 더 찍어 본다
        obs = client.observation()
        doc = estimate_layout(obs["rgb"], list(obs["cart6"]))
        found = {c: tuple(v) if v else None for c, v in (doc.get("paper_xy_cm") or {}).items()}
        for c in skip:
            found[c] = None
        missing = [c for c in COLORS if found.get(c) is None and c not in skip]
        if not missing:
            break
        time.sleep(3)
    if missing:  # 손목 화면 밖이거나 케이블에 가려 못 잰 블록은 외부 카메라로 (11/22 22:32: 케이블이 가로 +10 근처를 가림)
        import base64
        import json as _json
        from urllib.request import urlopen
        import cv2
        import numpy as np
        raw = _json.loads(urlopen("http://127.0.0.1:8891/observation", timeout=20).read())
        img = cv2.imdecode(np.frombuffer(base64.b64decode(raw["external"]["image_rgb_png_base64"]), np.uint8),
                           cv2.IMREAD_COLOR)
        ext = measure_external(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        for c in missing:
            if ext.get(c):
                found[c] = tuple(ext[c])
                print(f"  {c}: 외부 카메라로 잼 {found[c]}", flush=True)
        missing = [c for c in COLORS if found.get(c) is None and c not in skip]
    if missing:
        raise RuntimeError(f"블록을 못 찾음: {missing} ({doc.get('errors')}) — 사람 확인 필요")
    yaw = {c: (v if v <= 45 else v - 90) for c, v in ((c, (doc.get("yaw_mod_90_deg") or {}).get(c)) for c in COLORS)
           if v is not None}
    return found, {c: yaw.get(c, 0.0) for c in COLORS}


def misplaced(found, yaw):
    """목표에서 OK_CM 넘게 벗어났거나 10° 넘게 돌아간 블록 (사용자 11/13: 똑바로 정렬된 상태에서만 진행)."""
    def tol(c):
        return PARK_OK_CM if math.dist(target[c], PARK) < 0.5 else OK_CM
    return [c for c in COLORS if math.dist(found[c], target[c]) > tol(c) or
            (abs(yaw[c]) > YAW_OK_DEG and math.dist(target[c], PARK) >= 0.5)]


ALIGN_REF_PX = (330.0, 195.0)   # Z 150.72 에서 손가락 바로 아래 블록이 손목 사진에 보이는 곳 (11/15 파랑으로 확인)
_J = None                        # px / mm, 처음 맞출 때 ±5 mm 움직여 잰다
# 11/17 밤: 정렬이 13–18 mm 를 고친 곳에서 집다가 블록을 치거나(T38) 빈손으로 9수를 되풀이했다(T47).
# 손목 측정은 약 2 mm 로 맞으니 10 mm 넘게 고치라면 정렬 쪽을 믿지 않는다.
ALIGN_MAX_MM = 10.0
ALIGN_X_MIN = 140.0              # 이 안쪽은 carry 의 B 15° 집기 몫. T38 은 X 133.4 로 고치려다 브리지 하한 133.7 에 막혔다


def _blob(color):
    import cv2
    import numpy as np
    rgb = np.asarray(client.observation()["rgb"], np.uint8)
    hsv = cv2.cvtColor(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), cv2.COLOR_BGR2HSV)
    m = sum(cv2.inRange(hsv, lo, hi) for lo, hi in EXTERNAL_HSV[color]).astype(np.uint8)
    m[340:] = 0                                    # 손가락
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    if n < 2:
        return None
    i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    return np.array(cen[i]) if st[i, cv2.CC_STAT_AREA] > 800 else None


def align(color, xy):
    """11/16 사용자: 그리퍼로 블록을 치지 않게. Z 150.72 에서 손목 사진의 블록이 손가락 바로 아래(ALIGN_REF_PX)에
    오도록 X · Y 를 고친 뒤에만 내려간다. 블록이 안 보이거나, ALIGN_MAX_MM 넘게 고쳐야 하거나,
    X 가 ALIGN_X_MIN 안쪽으로 가면 원래 자리를 쓴다."""
    global _J
    import numpy as np
    x, y = xy
    p = _blob(color)
    if p is None:
        return xy
    if _J is None:
        go([x + 5, y, TURN_Z, 0, 0, 0]); px = _blob(color)
        go([x, y + 5, TURN_Z, 0, 0, 0]); py = _blob(color)
        go([x, y, TURN_Z, 0, 0, 0])
        if px is None or py is None:
            return xy
        _J = np.column_stack([(px - p) / 5.0, (py - p) / 5.0])
        print(f"    정렬 J (px/mm) {np.round(_J, 2).tolist()}", flush=True)
    for _ in range(3):
        d = np.linalg.solve(_J, np.array(ALIGN_REF_PX) - p)
        if np.hypot(*d) < 1.5:
            break
        x, y = x + float(d[0]), y + float(d[1])
        if math.dist((x, y), xy) > ALIGN_MAX_MM or x < ALIGN_X_MIN:
            print(f"    정렬 {color}: ({x:.1f}, {y:.1f}) 로 {math.dist((x, y), xy):.0f} mm 고치라 함 — 믿지 않고 원래 자리로 집는다",
                  flush=True)
            return xy
        go([x, y, TURN_Z, 0, 0, 0])
        p = _blob(color)
        if p is None:
            return xy
    if math.dist((x, y), xy) > 1:
        print(f"    정렬 {color}: ({xy[0]:.0f}, {xy[1]:.0f}) → ({x:.1f}, {y:.1f})", flush=True)
    return (x, y)


def place_target(color, dst, park):
    """11/17: 블록을 든 채 초기 자세에서 나머지 두 블록을 다시 재서 놓을 곳을 정한다.
    목표에 놓으러 가는 길이면 목표 6 cm 안이 비었는지, 빈 자리에 빼 두는 길이면 그 자리가 아직 비었는지 본다.
    막혔으면 지금 잰 위치로 빈 자리를 새로 고른다. 재지 못하면 처음 정한 곳 그대로."""
    try:
        now, _ = measure(skip=(color,))
    except Exception as error:  # noqa: BLE001
        print(f"    {color}: 든 채로 다시 재지 못함 ({error}) — 처음 정한 곳에 놓는다", flush=True)
        return dst
    others = [now[o] for o in COLORS if o != color and now.get(o)]
    need = 4.0 if park else CLEAR_CM
    if all(math.dist(dst, o) >= need for o in others):
        return dst
    spot = free_spot(others, [target[x] for x in COLORS])
    print(f"    {color}: 놓을 자리 (세로 {dst[0]:.1f}, 가로 {dst[1]:.1f}) 가 막혀 빈 자리 (세로 {spot[0]:.1f}, 가로 {spot[1]:.1f}) 로", flush=True)
    return spot


def carry(color, src, dst, turn_deg=0.0, park=False):
    """Pick at src, place at dst. turn_deg: the block's signed rotation from square (−45..45).
    The wrist (C) turns to match it before closing and back to 0 after lifting, so the block is
    put down square. A turned 2 cm cube is up to 2.8 cm across and the open gripper only pushes it
    (11/13 O2). C is limited to ±30° by the bridge; C_SIGN maps the measured angle to C."""
    a, b = xy_of(src, pick=True), xy_of(dst)
    c = max(-29.0, min(29.0, C_SIGN * turn_deg))
    print(f"  {color}: (세로 {src[0]:.1f}, 가로 {src[1]:.1f}) → (세로 {dst[0]:.1f}, 가로 {dst[1]:.1f})"
          + (f", 손목 C {c:+.0f}°" if c else ""), flush=True)
    if WIDE and a[0] < 140.0:  # 앞쪽 안쪽 한계(반경 140 mm) 근처: B 15° 기울이면 X 125 까지 닿는다 (11/15 확인)
        print(f"    X {a[0]:.0f}: 손목 B 15° 로 기울여 집는다", flush=True)
        grip(OPEN_S)
        above(a)
        tx = a[0] + 12.0  # B 15° 면 손가락 끝이 베이스 쪽으로 간다: +12 mm 에서 집혔다 (11/16 X 126 파랑, 0 · +20 · +30 은 놓침)
        go([tx, a[1], TURN_Z, 0, 15, 0])
        go([tx, a[1], CLOSE_Z + 2, 0, 15, 0])
        grip(CLOSED_S)
        go([tx, a[1], TURN_Z, 0, 15, 0])
        go([max(tx, 150.0), a[1], TURN_Z, 0, 15, 0])
        go([max(tx, 150.0), a[1], TURN_Z, 0, 0, 0])
        to_initial()   # 11/17 사용자: 든 채로 초기 자세로 돌아온 뒤, 다시 재서 놓을 곳을 정한다
        dst = place_target(color, dst, park)
        b = xy_of(dst)
        above(b)
        go([b[0], b[1], CLOSE_Z, 0, 0, 0])
        grip(OPEN_S)
        go([b[0], b[1], TRAVEL, 0, 0, 0])
        to_initial()   # 놓은 뒤에도 초기 자세로 — 다음 수는 여기서 세 블록을 다시 재서 정한다
        return dst
    grip(OPEN_S)
    above(a)
    if WIDE:
        if abs(pose[2] - TURN_Z) > 1:
            go([a[0], a[1], TURN_Z, 0, 0, 0])
        a = align(color, a)
    # Turn the wrist at Z 150 (reach 301 mm), not at the top height (277 mm): a turned wrist at the
    # top was refused with E118 on 11/13.
    go([a[0], a[1], TURN_Z, 0, 0, 0])
    go([a[0], a[1], TURN_Z, 0, 0, c])
    go([a[0], a[1], CLOSE_Z, 0, 0, c])
    grip(CLOSED_S)
    go([a[0], a[1], TURN_Z, 0, 0, c])
    go([a[0], a[1], TURN_Z, 0, 0, 0])
    to_initial()   # 11/17 사용자: 든 채로 초기 자세로 돌아온 뒤, 다시 재서 놓을 곳을 정한다
    dst = place_target(color, dst, park)
    b = xy_of(dst)
    above(b)
    go([b[0], b[1], CLOSE_Z, 0, 0, 0])
    grip(OPEN_S)
    go([b[0], b[1], TRAVEL, 0, 0, 0])
    to_initial()   # 놓은 뒤에도 초기 자세로 — 다음 수는 여기서 세 블록을 다시 재서 정한다
    return dst


def free_spot(blocks, targets):
    """주차 자리: 다른 블록 · 세 목표 자리에서 떨어진 매트 위 정수 자리.
    처음엔 7 cm (11/13 최적화 그대로). 15 배치 평가에서는 두 블록이 서로의 목표를 막을 때 7 cm 자리가
    없었다 (11/14 E1) → 블록 5 · 목표 6 cm, 그다음 블록 4 · 목표 4 cm 로 줄여 찾는다.
    블록 4 cm = 2 cm 블록 사이에 벌린 그리퍼가 들어갈 틈. 목표 4 cm 안이면 나중에 그 목표에 놓을 때 닿을 수 있다.
    W12 사본 (11/19 pick and place): 놓을 자리(PLACE_SPOT)도 목표처럼 피한다. 단계가 줄어도 PLACE_CLEAR_CM(5 cm)
    안으로는 주차하지 않는다 — 그 안에 블록이 남으면 capture --place 가 움직이지 않고 멈춘다."""
    for from_block, from_target in ((7, 7), (5, 6), (4, 4)):
        for s, g in itertools.product(range(15, 28), range(-16, 14)):
            spot = (float(s), float(g))
            try:
                xy_of(spot)
            except ValueError:
                continue
            if (all(math.dist(spot, o) >= from_block for o in blocks)
                    and all(math.dist(spot, t) >= from_target for t in targets)
                    and math.dist(spot, PLACE_SPOT) >= max(from_target, PLACE_CLEAR_CM)):
                return spot
    raise RuntimeError("주차할 빈 자리가 없음")


def next_move(found, yaw, pending):
    """(옮길 색, 놓을 곳, 빈 자리로 빼는가). 목표 6 cm 안이 빈 색부터, 모두 막혔으면 막는 블록 하나를 빈 자리로.
    11/17: 한 번에 한 수만 정하고, 옮긴 뒤 초기 자세에서 다시 재서 다음 수를 정한다."""
    for c in pending:
        if all(math.dist(target[c], found[o]) >= CLEAR_CM for o in COLORS if o != c):
            return c, target[c], False
    c = pending[0]
    blocker = next(o for o in COLORS if o != c and math.dist(target[c], found[o]) < CLEAR_CM)
    return blocker, free_spot([found[o] for o in COLORS if o != blocker], [target[x] for x in COLORS]), True


health = client.health()
if health.get("fault"):
    sys.exit(f"브리지 오류 상태: {health['fault']}")
client.command("M20")  # 전원을 새로 켜면 관절 모드(Motion_MODE 0)로 시작한다 (11/16)
client.command("G90")
start = client.observation()
if str(start.get("state", "")).lower() != "idle":
    sys.exit(f"로봇이 Idle 이 아님: {start.get('state')}")
pose = list(start["cart6"])
def held_in_view(rgb):
    """손목 사진 아래쪽(손가락 사이)에 큰 색 덩어리가 있으면 쥔 블록이다. 브리지를 다시 켜면 closure 가 0 으로
    읽혀 쥔 것을 모른다 (11/23 04:15 초록). 반환: 색 또는 None."""
    import cv2
    import numpy as np
    hsv = cv2.cvtColor(cv2.cvtColor(np.asarray(rgb, np.uint8), cv2.COLOR_RGB2BGR), cv2.COLOR_BGR2HSV)
    for c in COLORS:
        m = sum(cv2.inRange(hsv, lo, hi) for lo, hi in EXTERNAL_HSV[c]).astype(np.uint8)
        if int((m[330:] > 0).sum()) > 4500:   # 쥔 초록 7459 px, 매트 위 가까운 블록 약 1100 px (11/23 04:16 사진)
            return c
    return None


held_color = held_in_view(start["rgb"]) if math.dist(start["cart6"][:3], INITIAL_POSE[:3]) < 3 else None
if held_color:
    print(f"손목 사진에서 쥔 블록을 봄: {held_color}", flush=True)
if float(start.get("closure") or 0) >= 0.5 or held_color:
    # 정책이 블록을 쥔 채 끝났다: 초기 자세에서 나머지 블록을 재고, 빈 자리에 내려놓는다
    print(f"시작할 때 그리퍼가 닫혀 있음 (closure {start.get('closure')}) — 빈 자리에 내려놓는다", flush=True)
    to_initial()
    obs = client.observation()
    seen = {c: tuple(v) for c, v in (estimate_layout(obs["rgb"], list(obs["cart6"])).get("paper_xy_cm") or {}).items() if v}
    spot = free_spot(list(seen.values()), [target[x] for x in COLORS])
    b = xy_of(spot)
    above(b)
    go([b[0], b[1], CLOSE_Z + 5, 0, 0, 0])
    grip(OPEN_S)
    go([b[0], b[1], TRAVEL, 0, 0, 0])
    to_initial()
print(f"배치 {NAME} 목표 " + " ".join(f"{c}(세로 {v[0]}, 가로 {v[1]})" for c, v in target.items()), flush=True)
def report(label, found, yaw):
    print(f"{label}: " + " ".join(f"{c} {math.dist(found[c], target[c]):.1f}cm/{yaw[c]:.0f}°" for c in COLORS), flush=True)


MAX_MOVES = 9   # 11/17: 한 수씩 옮기고 다시 잰다. 블록 셋 × 3번 안에 맞지 않으면 실패 (collect_wide 가 3번까지 다시 시도)
for move_no in range(MAX_MOVES + 1):
    found, yaw = measure()   # 늘 초기 자세에서 세 블록을 다시 잰다
    report(f"측정 {move_no + 1}", found, yaw)
    bad = misplaced(found, yaw)
    if not bad:
        break
    if move_no == MAX_MOVES:  # no slack: the trial runs only on a correctly arranged layout
        sys.exit(f"배치를 맞추지 못함 ({OK_CM} cm · {YAW_OK_DEG:g}° 기준, {MAX_MOVES} 수): {bad} — 사람 확인 필요")
    color, dst, park = next_move(found, yaw, bad)
    carry(color, found[color], dst, yaw[color], park=park)
grip(OPEN_S)
to_initial()
print(f"REARRANGED {NAME} " + json.dumps({c: [round(v, 1) for v in found[c]] for c in COLORS}), flush=True)
