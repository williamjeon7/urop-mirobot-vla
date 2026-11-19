"""최적화 시행 사이에 블록을 규칙 기반으로 옮겨 원하는 배치를 만든다. **최적화 중에만 쓴다** (사용자 11/13).

usage (WSL, /root/UROP): urop/bin/python <this> <tune_layouts.json> <배치 이름, 예: O1>
1. 초기 자세에서 손목 사진으로 블록 위치를 잰다 (common.block_layout.estimate_layout — 실행 기록 layout.json 과 같은 측정)
2. 목표와 1.5 cm 넘게 다른 블록을 옮긴다. 목표 자리 6 cm 안에 다른 블록이 있으면 그 블록부터 옮기고,
   서로 막히면 막는 블록을 빈 자리(주차)로 먼저 뺀다.
   집기 · 놓기 위치는 W11 자동 수집과 같은 변환식(docs/W9/d405/auto_pick.plan_pick: 블록 cm → 닫는 X·Y, 닫는 Z 70.72).
   경로도 같다: 초기 높이 Z 230.72 에서 Y 먼저, 그다음 X, 내려가서 닫기/열기, 다시 Z 230.72.
   11/17 (사용자): 블록을 집으면 든 채로 초기 자세로 돌아온 뒤 놓으러 가고, 놓은 뒤에도 초기 자세로 돌아온다.
   초기 자세에 올 때마다 손목 사진으로 다시 재서 갈 곳을 정한다 — 든 채로 와서는 나머지 블록을 재 놓을 자리가
   비었는지 보고(막혔으면 빈 자리로), 놓고 와서는 세 블록을 다 재서 다음에 옮길 블록을 고른다 (닫힌 고리).
3. 다시 재서 목표와의 차이를 찍는다. 1.5 cm 넘게 벗어났거나 10° 넘게 돌아간 블록이 있으면 다시 옮긴다 (최대 3번).
   그래도 맞지 않으면 시행하지 않고 멈춘다 (사람 확인). 여유는 두지 않는다 — 똑바로 정렬된 배치에서만 시행 (사용자 11/13).
"""
import itertools
import json
import math
import os
import sys
import time
from pathlib import Path

# WSL(GPU 노트북)에서는 배포본 /root/UROP, 로봇 노트북(Windows)에서는 이 저장소를 쓴다
sys.path.insert(0, "/root/UROP" if os.path.isdir("/root/UROP") else str(Path(__file__).resolve().parents[3]))
from common.block_layout import estimate_layout  # noqa: E402
from docs.W9.d405.auto_pick import CLOSE_Z, FIT_X, FIT_Y, plan_pick  # noqa: E402
from server.policy_client import PolicyClient  # noqa: E402
from server.start_pose import DIRECT_SEGMENT_MM, INITIAL_POSE, move  # noqa: E402

SHIFT = 30.0            # paper 세로 = blocks X + 30
COLORS = ("red", "green", "blue")
OK_CM, YAW_OK_DEG, CLEAR_CM = 1.5, float(os.environ.get("YAW_OK_DEG", "10")), 6.0  # 10° = auto_pick.YAW_WARN_DEG; 수집은 45 (11/15: 30° 넘게 돌아간 블록은 손목 C 한계 30° 와 홈 파인 손가락 때문에 바로 세우지 못한다)
C_SIGN = float(os.environ.get("C_SIGN", "1"))  # measured turn → wrist C; checked on the robot 11/13
OPEN_S, CLOSED_S, GRIP_S = 40, 60, 1.0
TOP = INITIAL_POSE[2]
TURN_Z = 150.72  # widest reach (docs/W11/REACH_LIMIT.md), above the 2 cm blocks
# WIDE=1 (11/15): 블록을 둘 수 있는 최대 범위까지 옮긴다 (Mirobot_data/W11/WORKSPACE_RANGE.md).
# 옆으로는 Z 150.72 에서만 움직이고(반경 301 mm), 잡는 높이 한계는 실측 284 mm 에서 4 mm 안쪽을 쓴다.
# 284 mm 를 넘으면 로봇이 A102 Soft limit 으로 거부하고 브리지가 fault 로 잠긴다.
WIDE = os.environ.get("WIDE") == "1"
WIDE_X_MIN, WIDE_Y, WIDE_REACH = 145.0, (-220.0, 140.0), 280.0  # auto_pick.WIDE_LIMITS_MM 와 같게 (+Y 140: 가로 14 = Y 138.5)
TRAVEL = TURN_Z if WIDE else TOP

layouts = json.load(open(sys.argv[1], encoding="utf-8-sig"))  # collect_wide.ps1 (PowerShell 5.1) 은 BOM 을 붙인다
target = {c: tuple(v) for c, v in layouts[sys.argv[2]].items()}  # (세로, 가로)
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
    plan = plan_pick("red", (paper[0] - SHIFT, paper[1]))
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
    if missing and WIDE:  # 손목 화면 밖(가로 -17.6 너머, 세로 27.5 너머)은 외부 카메라로 (common.block_layout)
        import base64
        import json as _json
        from urllib.request import urlopen
        import cv2
        import numpy as np
        from common.block_layout import measure_external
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
    """목표에서 1.5 cm 넘게 벗어났거나 10° 넘게 돌아간 블록 (사용자 11/13: 똑바로 정렬된 상태에서만 진행)."""
    return [c for c in COLORS if math.dist(found[c], target[c]) > OK_CM or abs(yaw[c]) > YAW_OK_DEG]


ALIGN_REF_PX = (330.0, 195.0)   # Z 150.72 에서 손가락 바로 아래 블록이 손목 사진에 보이는 곳 (11/15 파랑으로 확인)
_J = None                        # px / mm, 처음 맞출 때 ±5 mm 움직여 잰다
# 11/17 밤: 정렬이 13–18 mm 를 고친 곳에서 집다가 블록을 치거나(T38) 빈손으로 9수를 되풀이했다(T47).
# 손목 측정은 약 2 mm 로 맞으니 10 mm 넘게 고치라면 정렬 쪽을 믿지 않는다.
ALIGN_MAX_MM = 10.0
ALIGN_X_MIN = 140.0              # 이 안쪽은 carry 의 B 15° 집기 몫. T38 은 X 133.4 로 고치려다 브리지 하한 133.7 에 막혔다


def _blob(color):
    import cv2
    import numpy as np
    from common.block_layout import EXTERNAL_HSV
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
    블록 4 cm = 2 cm 블록 사이에 벌린 그리퍼가 들어갈 틈. 목표 4 cm 안이면 나중에 그 목표에 놓을 때 닿을 수 있다."""
    for from_block, from_target in ((7, 7), (5, 6), (4, 4)):
        for s, g in itertools.product(range(19, 27), range(-9, 14)):
            spot = (float(s), float(g))
            try:
                xy_of(spot)
            except ValueError:
                continue
            if (all(math.dist(spot, o) >= from_block for o in blocks)
                    and all(math.dist(spot, t) >= from_target for t in targets)):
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
print(f"배치 {sys.argv[2]} 목표 " + " ".join(f"{c}(세로 {v[0]}, 가로 {v[1]})" for c, v in target.items()), flush=True)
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
        sys.exit(f"배치를 맞추지 못함 (1.5 cm · 10° 기준, {MAX_MOVES} 수): {bad} — 사람 확인 필요")
    color, dst, park = next_move(found, yaw, bad)
    carry(color, found[color], dst, yaw[color], park=park)
grip(OPEN_S)
to_initial()
print(f"REARRANGED {sys.argv[2]} " + json.dumps({c: [round(v, 1) for v in found[c]] for c in COLORS}), flush=True)
