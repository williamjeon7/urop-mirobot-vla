"""블록을 둘 수 있는 최대 범위를 실제로 블록을 옮겨 놓아 보며 확인한다 (사용자 11/15).

usage (WSL, ~/UROP, 브리지 터널 127.0.0.1:8891): urop/bin/python <this> [out.csv]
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
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.block_layout import estimate_layout  # noqa: E402
from server.policy_client import PolicyClient  # noqa: E402
from server.start_pose import DIRECT_SEGMENT_MM, INITIAL_POSE, move  # noqa: E402

FIT_X, FIT_Y = (9.87, 292.7), (10.15, -3.6)   # docs/W9/d405/auto_pick.py: paper cm -> closing mm
CLOSE_Z, TRAVEL_Z = 70.72, float(__import__("os").environ.get("TRAVEL_Z", "150.72"))  # 11/15: 베이스 근처는 Z 150.72 에서 관절 한계(A102), 낮은 높이로 다시 잰다
OPEN_S, CLOSED_S, GRIP_S = 40, 60, 1.0
PARK = {"green": (21.0, 5.0), "blue": (21.0, -5.0)}   # (세로, 가로)
HOME_RED = (21.0, 0.0)
HERE = Path(__file__).resolve().parent
OUT = sys.argv[1] if len(sys.argv) > 1 else str(HERE / "data/place_range_verify.csv")
c = PolicyClient("http://127.0.0.1:8891", timeout_s=120, max_frame_age_s=6.0)  # 11/16: 터널이 느릴 때 사진 받는 데 1.6–3.4 s — 측정은 사진 시점이 중요하지 않다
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


def obs():
    """observation with retries: right after a refusal or a slow frame the bridge can answer 503/stale."""
    for _ in range(30):
        try:
            return c.observation()
        except RuntimeError:
            time.sleep(2)
    return c.observation()


def read_pose():
    for _ in range(30):  # right after a refusal or a bridge restart the cameras take ~20 s to sync (11/16)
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


def travel(x, y, z):
    """옆으로 갈 때 곧은 선이 베이스 가까이(반경 200 mm 안)를 지나면 원호를 따라 15° 씩 돌아간다
    (11/15: +Y 에서 -90° 로 곧장 가다 베이스 옆을 지나 A102 로 거부됐다)."""
    x0, y0 = pose[0], pose[1]
    dx, dy = x - x0, y - y0
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, -(x0 * dx + y0 * dy) / L2))
    if math.hypot(x0 + t * dx, y0 + t * dy) >= 200 or L2 == 0:
        go(x, y, z)
        return
    a0, a1 = math.atan2(y0, x0), math.atan2(y, x)
    r = max(220.0, min(math.hypot(x0, y0), math.hypot(x, y)))
    n = max(1, int(abs(math.degrees(a1 - a0)) // 15))
    for k in range(1, n + 1):
        a = a0 + (a1 - a0) * k / (n + 1)
        go(r * math.cos(a), r * math.sin(a), z)
    go(x, y, z)


def cable_near():
    """11/16: Z 150 에서 놓을 자리를 내려다본 손목 사진에 케이블(검정 · 파랑 선)이 블록 자리 근처에 보이면 True.
    파랑 선만 보고 파랑 블록과 헷갈리지 않게 시험 블록이 파랑이면 검정만 본다."""
    import cv2
    import numpy as np
    o = obs()
    hsv = cv2.cvtColor(cv2.cvtColor(np.asarray(o["rgb"], np.uint8), cv2.COLOR_RGB2BGR), cv2.COLOR_BGR2HSV)
    box = hsv[95:330, 230:430]            # Z 150 에서 바로 아래 블록이 보이는 곳 (가운데 (330, 195) ± 2 블록)
    # 11/16: 방이 어두우면 매트 격자 · 그림자도 V<60 이 된다 → 사진 밝기에 비례한 기준(중앙값의 30%, 회색 그리퍼는 넘지 않는다)으로 케이블만 본다
    v_ref = float(np.median(hsv[:, :, 2]))
    dark = cv2.inRange(box, (0, 0, 0), (180, 255, int(min(60, 0.3 * v_ref))))
    blue = cv2.inRange(box, (95, 120, 60), (125, 255, 255)) if TEST != "blue" else dark * 0
    n = int((dark > 0).sum() + (blue > 0).sum())
    return n > 1500, n  # 11/16: 노출을 낮춘 뒤 그림자만으로 659–717 px, 실제 케이블은 2541 px


def try_reach(x, y, cable=False):
    """Sideways at TRAVEL_Z to (x, y), then straight down to CLOSE_Z. Returns '' or the refusal text."""
    global pose
    try:
        if pose[2] < TRAVEL_Z - 1:
            go(pose[0], pose[1], TRAVEL_Z)
        travel(x, y, TRAVEL_Z)
        if cable and os.environ.get("CABLE_CHECK"):  # 새 자리에 놓을지 정할 때만 (다시 집을 때는 보지 않는다)
            near, n = cable_near()
            if near:
                print(f"CABLE ({x:.0f}, {y:.0f}) 손목 사진 케이블 {n} px — 이 자리는 뺀다", flush=True)
                return f"cable ({n} px)"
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
    travel(INITIAL_POSE[0], 0.0, TRAVEL_Z)
    go(*INITIAL_POSE[:3])
    doc = {}
    for _ in range(5):
        o = obs()
        doc = estimate_layout(o["rgb"], list(o["cart6"]))
        if not doc.get("errors"):
            break
        time.sleep(3)
    if SHIFTS:  # 11/15: 초기 자세 화면 밖(먼 쪽, -Y 쪽)은 같은 높이에서 옆으로 옮긴 자세에서도 잰다
        doc["shifted"] = {}
        for dx, dy in SHIFTS:
            go(INITIAL_POSE[0] + dx, dy, INITIAL_POSE[2])
            for _ in range(3):
                o = obs()
                d2 = estimate_layout(o["rgb"], list(o["cart6"]), allow_shift=True)
                if (d2.get("paper_xy_cm") or {}).get("red"):
                    break
                time.sleep(2)
            doc["shifted"][f"{dx:+.0f},{dy:+.0f}"] = dict(red=(d2.get("paper_xy_cm") or {}).get("red"),
                                                         error=(d2.get("errors") or {}).get("red", ""))
            if SNAP_NAME:
                import base64
                import json as _json
                from urllib.request import urlopen
                raw = _json.loads(urlopen("http://127.0.0.1:8891/observation", timeout=20).read())
                SNAP_DIR.mkdir(parents=True, exist_ok=True)
                (SNAP_DIR / f"{SNAP_NAME}_wrist_{dx:+.0f}_{dy:+.0f}.png").write_bytes(base64.b64decode(raw["image_rgb_png_base64"]))
        go(*INITIAL_POSE[:3])
    if SNAP_NAME:  # 11/15: 점마다 두 카메라 사진을 남긴다 (몸체에 닿았는지 사람이 볼 수 있게)
        import base64
        import json as _json
        from urllib.request import urlopen
        raw = _json.loads(urlopen("http://127.0.0.1:8891/observation", timeout=20).read())
        SNAP_DIR.mkdir(parents=True, exist_ok=True)
        (SNAP_DIR / f"{SNAP_NAME}_wrist.png").write_bytes(base64.b64decode(raw["image_rgb_png_base64"]))
        ext = (raw.get("external") or {}).get("image_rgb_png_base64")
        if ext:
            (SNAP_DIR / f"{SNAP_NAME}_external.png").write_bytes(base64.b64decode(ext))
    travel(INITIAL_POSE[0], 0.0, TRAVEL_Z)
    return doc


EXT_H = HERE / "data/external_homography.json"   # docs/W11/fit_external_homography.py (이미지 px -> [가로, 세로] cm)


TEST = os.environ.get("TEST_COLOR", "red")   # 11/16: 빨강이 케이블 옆에 끼어 초록으로 잴 수 있게


def ext_red():
    """외부 카메라로 잰 시험 블록(TEST) 자리 (세로, 가로) cm, 못 찾으면 None (common/block_layout.measure_external)."""
    import base64
    import json as _json
    from urllib.request import urlopen
    import cv2
    import numpy as np
    from common.block_layout import measure_external
    for _ in range(3):
        raw = _json.loads(urlopen("http://127.0.0.1:8891/observation", timeout=20).read())
        b = (raw.get("external") or {}).get("image_rgb_png_base64")
        if b:
            img = cv2.imdecode(np.frombuffer(base64.b64decode(b), np.uint8), cv2.IMREAD_COLOR)
            v = measure_external(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).get(TEST)
            if v:
                return float(v[0]), float(v[1])
        time.sleep(2)
    return None


def held(color=None):
    color = color or TEST
    """들어 올린 뒤 손목 사진 아래 가운데(손가락 사이)에 빨강이 크게 보이면 쥔 것 (11/15: 블록을 끌기만 한 것을
    집은 것으로 본 일이 있어 외부 카메라 대신 이것으로 판단한다)."""
    import cv2
    import numpy as np
    for _ in range(3):
        o = obs()
        hsv = cv2.cvtColor(cv2.cvtColor(np.asarray(o["rgb"], np.uint8), cv2.COLOR_RGB2BGR), cv2.COLOR_BGR2HSV)
        from common.block_layout import EXTERNAL_HSV
        m = sum(cv2.inRange(hsv, lo, hi) for lo, hi in EXTERNAL_HSV[color]).astype(np.uint8)
        area = int((m[240:, 160:520] > 0).sum())
        if area > 3500:  # check_grasp.AREA_PX 와 같게
            return True
        time.sleep(1)
    print(f"NOT_HELD 손가락 사이 {color} {area} px", flush=True)
    return False


PICK_OFFSETS_MM = [(0, 0), (0, 8), (0, -8), (8, 0), (-8, 0), (6, 6), (-6, -6), (6, -6), (-6, 6)]


def pick(xy, color=None):
    color = color or TEST
    """집고 들어 올린 뒤 외부 카메라로 블록이 매트에서 사라졌는지 본다. 그대로면 조금씩 옮겨 다시 집는다
    (11/15: 돌아간 블록을 놓쳐 빈 손으로 시험한 일이 있었다)."""
    if color != TEST:  # 치우기(초록 · 파랑)는 손목 확인 없이 한 번만
        grip(OPEN_S)
        must_reach(*xy)
        grip(CLOSED_S)
        go(xy[0], xy[1], TRAVEL_Z)
        return
    before = ext_red()
    for dx, dy in PICK_OFFSETS_MM:
        x, y = xy[0] + dx, xy[1] + dy
        grip(OPEN_S)
        if math.hypot(x, y) > 284 or try_reach(x, y):  # 11/16: 끝자리에서 옮겨 집다 반경 288 로 A102 — 그 자리는 건너뛴다
            continue
        grip(CLOSED_S)
        go(x, y, TRAVEL_Z)
        if held(TEST):
            return
        now = ext_red() or before or to_paper(xy)
        print(f"PICK_MISS ({x:.0f}, {y:.0f}) — 블록이 그대로 ({now[0]:.1f}, {now[1]:.1f})", flush=True)
        if (dx, dy) == (0, 0):  # 11/15: A102 거부가 쌓이면 로봇이 위치를 잃어 Z 가 떠 있었다 — 호밍하고 같은 자리 다시
            global pose
            print("REHOME 호밍 (브리지 다시 켜고 /prepare)", flush=True)
            subprocess.run(["bash", RESTART], timeout=300)  # resume.sh 는 먼 자리에서 반경 301 밖 경로를 잡는다 (11/16)
            c.prepare()
            c.command("G90")
            pose = read_pose()
            grip(OPEN_S)
            must_reach(x, y)
            grip(CLOSED_S)
            go(x, y, TRAVEL_Z)
            if held(TEST):
                return
            now = ext_red() or before or to_paper(xy)
        if before is not None and math.dist(now, before) > 0.5 and not os.environ.get("TRUST_REACHED"):  # 밀렸으면 새 자리 기준으로
            xy, before = to_mm(now), now
    raise SystemExit("빨강을 집지 못함 — 멈춘다")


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

import json as _j  # noqa: E402
import os  # noqa: E402
if os.environ.get("TESTS_JSON"):  # [[이름, [[x, y], ...]], ...] — 후보는 닿는 쪽에서 끝 쪽 순서
    TESTS = [(n, [tuple(p) for p in cands]) for n, cands in _j.loads(open(os.environ["TESTS_JSON"], encoding="utf-8").read())]
SNAP_DIR = HERE / "data/place_range_snaps"
SNAP_NAME = ""
SHIFTS = [tuple(float(v) for v in p.split(",")) for p in os.environ.get("SHIFTS", "").split()]  # 예: "50,0 0,-50"
START = int(sys.argv[2]) if len(sys.argv) > 2 else 0
rows = []
clear_fault()
c.command("M20")
c.command("G90")
pose = read_pose()
if START:  # resumed with red in the gripper
    rows = list(csv.DictReader(open(OUT, encoding="utf-8")))[:START]
    last = [r for r in rows if r["reached_x_mm"]][-1]
    held_from = (float(last["reached_x_mm"]), float(last["reached_y_mm"]))
else:
    doc = measure()
    found = {k: tuple(v) for k, v in (doc.get("paper_xy_cm") or {}).items() if v}
    if set(found) != {"red", "green", "blue"}:  # 손목으로 못 잰 색은 외부 카메라 값으로 (common/block_layout)
        import base64
        import json as _json
        from urllib.request import urlopen
        import cv2
        import numpy as np
        from common.block_layout import measure_external
        raw = _json.loads(urlopen("http://127.0.0.1:8891/observation", timeout=20).read())
        img = cv2.imdecode(np.frombuffer(base64.b64decode(raw["external"]["image_rgb_png_base64"]), np.uint8),
                           cv2.IMREAD_COLOR)
        for k, v in measure_external(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).items():
            if k not in found and v:
                found[k] = tuple(v)
    print("start", {k: [round(float(a), 1) for a in v] for k, v in found.items()}, doc.get("errors"), flush=True)
    if TEST not in found and os.environ.get("RED_AT"):  # 마지막으로 놓은 자리를 알 때 (세로,가로)
        found[TEST] = tuple(float(v) for v in os.environ["RED_AT"].split(","))
    if TEST not in found or (not os.environ.get("NO_PARK") and set(found) != {"red", "green", "blue"}):
        sys.exit("블록을 다 찾지 못함 — 시작하지 않음")  # NO_PARK: 빨강만 있으면 된다
    for color, spot in ({} if os.environ.get("NO_PARK") else PARK).items():
        if math.dist(found[color], spot) > 1.0:
            pick(to_mm(found[color]), color)
            place(to_mm(spot))
            print("parked", color, spot, flush=True)
    held_from = to_mm(found[TEST])
    pick(held_from)
for name, candidates in TESTS[START:]:
    refused, reached = "", None
    for x, y in candidates:  # inside -> outside: stop at the first refusal
        why = try_reach(x, y, cable=True)
        if why:
            refused = f"{x:.0f},{y:.0f}: {why}"
            break
        reached = (x, y)
    if reached is None:  # nowhere on this line: put the block back where it came from
        place(held_from)
        row = dict(point=name, reached_x_mm="", reached_y_mm="", radius_mm="", paper_s_cm="", paper_g_cm="",
                   seen="", seen_s_cm="", seen_g_cm="", yaw_deg="", refused=refused, camera_error="", shifted="",
                   ext_s_cm="", ext_g_cm="")
    else:
        must_reach(*reached)
        grip(OPEN_S)
        go(reached[0], reached[1], TRAVEL_Z)
        SNAP_NAME = name.replace(" ", "_").replace("°", "deg")
        d = measure()
        seen = (d.get("paper_xy_cm") or {}).get(TEST)
        s, g = to_paper(reached)
        ext = ext_red()
        if ext is None:  # 11/16: 외부 카메라 변환이 아직 맞춰지지 않은 곳(+Y 끝) — 사진은 남기고 계속한다 (집기는 손목으로 확인)
            print(f"EXT_NONE 외부 카메라로 못 찾음 (놓은 자리 {s:.1f}, {g:.1f}) — 사진으로 나중에 확인", flush=True)
            ext = (s, g)
        elif math.dist(ext, (s, g)) > 6.0:  # 11/16: +Y 쪽은 케이블이 블록을 끈다 — 멈추지 않고 끌림으로 적고 실제 자리에서 다시 집는다
            print(f"DRAGGED 놓은 자리 ({s:.1f}, {g:.1f}) 에서 {math.dist(ext, (s, g)):.1f} cm 떨어진 ({ext[0]:.1f}, {ext[1]:.1f})", flush=True)
        if math.dist(ext, (s, g)) > 1.5:
            print(f"OFF 놓은 자리 ({s:.1f}, {g:.1f}) 와 외부 카메라 ({ext[0]:.1f}, {ext[1]:.1f}) 가 "
                  f"{math.dist(ext, (s, g)):.1f} cm 다름 — 실제 자리에서 다시 집는다", flush=True)
        row = dict(point=name, reached_x_mm=round(reached[0], 1), reached_y_mm=round(reached[1], 1),
                   radius_mm=round(math.hypot(*reached), 1), paper_s_cm=round(s, 1), paper_g_cm=round(g, 1),
                   seen=bool(seen), seen_s_cm=round(float(seen[0]), 1) if seen else "",
                   seen_g_cm=round(float(seen[1]), 1) if seen else "",
                   yaw_deg=(d.get("yaw_mod_90_deg") or {}).get(TEST, ""), refused=refused,
                   camera_error=str((d.get("errors") or {}).get(TEST, "")),
                   shifted=_j.dumps(d.get("shifted", {}), ensure_ascii=False),
                   ext_s_cm=round(ext[0], 1), ext_g_cm=round(ext[1], 1))
        held_from = to_mm(ext) if math.dist(ext, (s, g)) > 1.5 and not os.environ.get("TRUST_REACHED") else reached
    rows.append(row)
    print("POINT", row, flush=True)
    if row.get("seen") is True and math.dist((row["seen_s_cm"], row["seen_g_cm"]), (row["paper_s_cm"], row["paper_g_cm"])) > 2.0:
        print(f"OFF 손목 카메라로 잰 자리가 놓은 자리와 2 cm 넘게 다름 (외부 카메라 값으로 다시 집는다): {row['point']}", flush=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    pick(held_from)
place(to_mm(HOME_RED))
travel(INITIAL_POSE[0], 0.0, TRAVEL_Z)
go(*INITIAL_POSE[:3])
print("VERIFY_DONE", time.strftime("%T"), OUT, flush=True)
