"""W12 PLACE 모델 실물 최적화 (사용자 11/22, cosmos-wac 세션이 전달). 체크포인트 1000 · 2000 · 3000 을 같은 장면 · 목표 순서로
번갈아 돌리며 체크포인트마다 실행 설정을 따로 좁혀 간다. 한 시행 = 4블록 재배치 → 정책 실행(GPU 1) → 손목 사진으로 판정 → 기록.

usage (training-server, 저장소 폴더, 브리지 터널 127.0.0.1:8891):
  urop/bin/python docs/W12/place_opt/place_opt.py [--deadline 2026-11-23T05:40] [--dry]

장면: P1–P20 (Mirobot_data/W12/COLLECT_PLACE.md, 학습 범위 가로 −16..13, 세로 17..26) 중 하나의 세 자리에
네 색 중 세 개를 무작위로, 남은 하나는 범위 밖(세로 15.5 줄). 노랑이 범위 안 : RGB 만 = 3 : 1 (사용자).
목표는 범위 안의 빨강 · 초록 · 파랑 중 무작위. 한 장면을 세 체크포인트가 같은 목표로 한 번씩 돈다.
판정: pick = 정책 실행 중 목표 색을 쥐고 15 mm 넘게 든 것이 보였다(server/run_policy.py VisualPickupDetector)
place = 끝난 뒤 초기 자세 손목 사진에서 목표 블록 중심이 놓을 자리(세로 25, 가로 0)에서 PLACE_OK_CM 안
success = pick and place and 다른 색을 들지 않음.
기록: Mirobot_data/W12/place_opt/episodes.jsonl (시행마다 한 줄), state.json (단계 · 고른 설정),
로봇 노트북 C:\\mirobot-vla\\outputs\\place_opt\\progress.csv · latest.jpg (cosmos-wac 세션이 본다).
"""
from __future__ import annotations

import argparse
import base64
import csv
import io
import json
import math
import os
import random
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "docs/W12/place_opt"))
from block_layout_place import estimate_layout, measure_external  # noqa: E402
from docs.W9.d405.auto_pick import plan_pick  # noqa: E402
from server.policy_client import PolicyClient  # noqa: E402

OUT = REPO / "Mirobot_data/W12/place_opt"
CKPT_ROOT = Path.home().joinpath("wac_cosmos/place_hp/outputs/cosmos_policy/w9_mirobot/"
                 "place_t01_t20_b32_lr3e-5_3000/checkpoints")
CKPTS = {"1000": CKPT_ROOT / "iter_000001000/model_consolidated.pt",
         "2000": CKPT_ROOT / "iter_000002000/model_consolidated.pt",
         "3000": CKPT_ROOT / "iter_000003000/model_consolidated.pt"}
DATA = REPO / "data/place_opt_runtime"   # hdf5_w12_place 의 통계 · T5 · build_summary + W11 과 같은 외부 색 보정 파일
GPU = "1"
PLACE_SPOT = (25.0, 0.0)
PLACE_OK_CM = 3.0
# 범위 밖 블록 자리: 앞줄 세로 15.5 (학습 세로 최소 17 밖, 로봇 X 148.7 ≥ 안전 하한 145). 처음엔 가로 −20.5(넓은 범위 끝)에 두려 했으나
# 11/22 20:15 시험에서 거기서 다시 집다가 빗나가 블록을 밀었다 → 일반 경로로 확실히 집히는 앞줄에서, 범위 안 블록과 가장 먼 칸.
# +가로 쪽은 로봇 케이블이 블록을 끈 적이 있어 6 까지만 (auto_pick.py, 11/15).
OUT_ROW = 15.5
OUT_COLS = (-16.5, -12.0, 6.0, -6.0, 0.0)   # 바깥 칸부터
MIN_GAP_CM = 6.0         # place_rearrange.CLEAR_CM 과 같게
COLORS = ("red", "green", "blue")
ALL = COLORS + ("yellow",)
LAPTOP_DIR = r"C:\mirobot-vla\outputs\place_opt"
# 11/23 01:20: 파랑이 복구 호밍 중 받침 옆(세로 0.3, 가로 −24.9, 로봇이 닿지 않음)에 떨어졌다. 그 뒤 장면은 파랑을 범위 밖에 그대로 두고
# 빨강 · 초록 · 노랑으로만 만든다 (노랑은 늘 범위 안, 목표는 빨강 · 초록). 학습 범위 · 카메라에서 멀리 둔다는 범위 밖 조건에도 맞는다.
LOST = tuple(x for x in os.environ.get("PLACE_LOST", "").split(",") if x)

P = {  # COLLECT_PLACE.md 표 (가로, 세로) → 여기서는 (세로, 가로)
    "P1": [(-13, 23), (-9, 17), (5, 18)], "P2": [(12, 17), (-10, 21), (-16, 17)], "P3": [(-9, 17), (2, 18), (-13, 24)],
    "P4": [(-15, 18), (-4, 17), (13, 17)], "P5": [(-13, 20), (13, 17), (7, 22)], "P6": [(5, 17), (-13, 17), (-3, 18)],
    "P7": [(-11, 22), (7, 21), (0, 17)], "P8": [(1, 18), (-13, 23), (8, 18)], "P9": [(-7, 26), (8, 19), (-15, 20)],
    "P10": [(6, 21), (-15, 19), (-5, 17)], "P11": [(7, 17), (-9, 19), (7, 25)], "P12": [(10, 18), (0, 17), (-13, 20)],
    "P13": [(-5, 17), (10, 17), (-14, 17)], "P14": [(-2, 17), (5, 17), (-11, 17)], "P15": [(-15, 22), (-4, 19), (7, 20)],
    "P16": [(3, 18), (-11, 24), (9, 22)], "P17": [(-16, 20), (11, 21), (-9, 17)], "P18": [(10, 20), (-11, 17), (-16, 22)],
    "P19": [(8, 21), (-16, 18), (-11, 24)], "P20": [(13, 19), (-7, 26), (-14, 22)],
}
P = {k: [(float(s), float(g)) for g, s in v] for k, v in P.items()}

# 출발 설정 = W11 b32 실물 평가에서 쓴 설정 (docs/W11/remote_eval/eval_episode.sh: 배율 2, denoising 3, 칸 16,
# --max-step-mm 24 --reach-by-height --max-radius 301, 제어 간격 기본 0.05 s, 그리퍼 경계 0)
BASE = dict(ol=16, dn=3, ms=2.0, seed=1, gth=0.0, si=0.05)
# 단계: (이름, 시험할 설정 바꾸기 목록, 설정마다 장면 수). 앞 단계에서 고른 값 위에서 하나씩 바꾼다 (사용자 우선순위 순).
STAGES = [
    ("S1_chunk", [dict(ol=16), dict(ol=8), dict(ol=4)], 3),
    ("S2_scale", [dict(ms=1.0), dict(ms=1.5)], 3),       # 2.0 은 지금 기준 설정이라 S1 결과로 비교
    ("S3_denoise", [dict(dn=5), dict(dn=10)], 3),        # 3 은 지금 기준
    ("S4_seed", [dict(seed=2), dict(seed=3)], 2),
    ("S5_confirm", [dict()], 6),
]


def log(text):
    line = f"{datetime.now():%m/%d %H:%M:%S} {text}"
    print(line, flush=True)
    with (OUT / "run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def _unused_reachable(spot):
    try:
        plan_pick("red", (spot[0] - 30.0, spot[1]))
        return True
    except ValueError:
        return False


def make_scenes(n, seed=20261122):
    """4 장면마다 RGB 만 1 · 노랑 포함 3 (범위 밖 색: 빨 · 초 · 파 하나씩)."""
    rng = random.Random(seed + (1000 if LOST else 0))
    scenes = []
    while len(scenes) < n:
        outs = ["yellow", "red", "green", "blue"] if not LOST else list(LOST) * 4
        rng.shuffle(outs)
        for out in outs:
            while True:  # 앞줄에 6 cm 빈 칸이 없는 배치는 다시 뽑는다
                # 11/22 22:32: 로봇 케이블이 초기 자세 손목 화면의 가로 +10 근처(세로 20–27)를 가리고 블록에 닿을 수 있다 →
                # 세 자리가 모두 가로 9 이하인 P 배치만 (P1 P3 P6 P7 P8 P9 P10 P11 P14 P15 P16 P19, 학습 범위 안)
                name = rng.choice([k for k in sorted(P) if all(g <= 9 for _, g in P[k])])
                slots = P[name][:]
                inside = [c for c in ALL if c != out]
                rng.shuffle(inside)
                layout = dict(zip(inside, slots))
                # 11/22 21:40: 가운데 앞(가로 0)에 둔 범위 밖 블록을 정책이 집으러 갔다(S4). 사용자 "최대한 멀리" →
                # 바깥(가로 큰 쪽)부터 차례로, 범위 안 블록과 6 cm 떨어진 첫 칸
                spot = next(((OUT_ROW, g) for g in OUT_COLS if _unused_reachable((OUT_ROW, g)) and
                             min(math.dist((OUT_ROW, g), v) for v in layout.values()) >= MIN_GAP_CM), None)
                if spot is not None:
                    break
            layout[out] = spot
            if LOST:
                layout.pop(out, None)   # 잃어버린 색은 재배치 대상이 아니다
            target = rng.choice([c for c in COLORS if c != out])
            scenes.append(dict(scene=len(scenes) + 1 + (100 if LOST else 0), lost=list(LOST), P=name, out=out, yellow_in=int(out != "yellow"),
                               target=target, layout={c: list(layout[c]) for c in ALL if c in layout}))
    return scenes[:n]


def opts_of(cfg):
    o = ["--open-loop-steps", str(cfg["ol"]), "--denoising-steps", str(cfg["dn"]), "--motion-scale", str(cfg["ms"]),
         "--seed", str(cfg["seed"]), "--step-interval", str(cfg["si"])]
    if cfg.get("zs", 1.0) != 1.0:  # x · y 는 ms, z 만 ms × zs (W11 TUNING.md 의 z ×1.25)
        o += ["--motion-scale-xyz", str(cfg["ms"]), str(cfg["ms"]), str(round(cfg["ms"] * cfg["zs"], 3))]
    return o


def cfg_text(cfg):
    return ";".join(f"{k}={cfg.get(k, 1.0 if k == 'zs' else '')}" for k in ("ol", "dn", "ms", "zs", "seed", "gth", "si"))


def health():
    return PolicyClient("http://127.0.0.1:8891", timeout_s=20).health()


def measure():
    try:
        return _measure()
    except Exception as error:  # noqa: BLE001
        log(f"측정 실패: {error}")
        return {}, 1.0


def _measure():
    client = PolicyClient("http://127.0.0.1:8891", timeout_s=60)
    for _ in range(4):
        obs = client.observation()
        doc = estimate_layout(obs["rgb"], list(obs["cart6"]))
        found = {c: v for c, v in (doc.get("paper_xy_cm") or {}).items() if v}
        if len(found) >= 3:
            break
        time.sleep(2)
    global LAST_EXTERNAL
    try:  # 외부 카메라로도 잰다 (사용자: 손목 + 외부 둘 다로 확인)
        import cv2
        import numpy as np
        raw = json.loads(build_opener(ProxyHandler({})).open("http://127.0.0.1:8891/observation", timeout=30).read())
        img = cv2.imdecode(np.frombuffer(base64.b64decode(raw["external"]["image_rgb_png_base64"]), np.uint8), cv2.IMREAD_COLOR)
        LAST_EXTERNAL = {c: v for c, v in measure_external(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).items() if v}
    except Exception as error:  # noqa: BLE001
        LAST_EXTERNAL = {}
        log(f"외부 카메라 측정 실패: {error}")
    return found, float(obs.get("closure") or 0)


LAST_EXTERNAL = {}
# 11/23 고침 2: 그리퍼를 닫은 자리가 목표보다 Y −4 ~ −9 mm (2000 · 3000 시행 22회, 성공 6회 모두 Y −4 ~ −8) →
# 로봇에 Y +6 mm 를 더해 보낸다 (server/run_policy.OffsetClient). PLACE_XY_OFFSET="0 0" 이면 끈다
XY_OFFSET = os.environ.get("PLACE_XY_OFFSET", "0 6")
TIMEOUTS = (180, 360)
EXTERNAL_OK_CM = 4.0   # 외부 카메라는 손목보다 약 1.2 cm 덜 정확 (common/block_layout.measure_external)


def snapshot(path):
    raw = json.loads(build_opener(ProxyHandler({})).open("http://127.0.0.1:8891/observation", timeout=30).read())
    import cv2
    import numpy as np
    tiles = []
    for key in ("image_rgb_png_base64",):
        tiles.append(cv2.imdecode(np.frombuffer(base64.b64decode(raw[key]), np.uint8), cv2.IMREAD_COLOR))
    if raw.get("external"):
        tiles.append(cv2.imdecode(np.frombuffer(base64.b64decode(raw["external"]["image_rgb_png_base64"]), np.uint8),
                                  cv2.IMREAD_COLOR))
    img = np.hstack([t for t in tiles if t is not None])
    cv2.imwrite(str(path), img, [cv2.IMWRITE_JPEG_QUALITY, 80])


def ssh_ps(script, timeout=60):
    enc = base64.b64encode(script.encode("utf-16-le")).decode()
    return subprocess.run(["ssh", "robot", f"powershell -NoProfile -EncodedCommand {enc}"], capture_output=True,
                          timeout=timeout)


def laptop_report(row, note=""):
    """progress.csv 한 줄 + latest.jpg (실패해도 최적화는 계속)."""
    try:
        line = ",".join(str(x).replace(",", " ") for x in (
            row.get("time", datetime.now().isoformat(timespec="seconds")), row.get("checkpoint", ""), row.get("trial", ""),
            row.get("params", ""), row.get("blocks_in_range", ""), row.get("target", ""), row.get("success", ""), note))
        script = (f"New-Item -ItemType Directory -Force -Path '{LAPTOP_DIR}' | Out-Null\n"
                  f"$f = '{LAPTOP_DIR}\\progress.csv'\n"
                  "if (-not (Test-Path $f)) { [IO.File]::WriteAllText($f, \"time,checkpoint,trial,params,blocks_in_range,target,success,note`n\", [Text.UTF8Encoding]::new($false)) }\n"
                  f"[IO.File]::AppendAllText($f, '{line.replace(chr(39), '')}' + \"`n\", [Text.UTF8Encoding]::new($false))\n")
        ssh_ps(script)
        jpg = OUT / "latest.jpg"
        snapshot(jpg)
        subprocess.run(["scp", "-q", str(jpg), f"robot:{LAPTOP_DIR.replace(chr(92), '/')}/latest.jpg"], timeout=60)
    except Exception as error:  # noqa: BLE001
        log(f"노트북 기록 실패 (계속): {error}")


def recover(reason):
    """브리지 재시작 → 초기 위치 → 호밍 (recover.sh). 기록은 recover.log 와 progress.csv note."""
    log(f"복구 시작: {reason}")
    r = subprocess.run(["bash", str(REPO / "docs/W12/place_opt/recover.sh")], cwd=REPO, capture_output=True, text=True,
                       timeout=900)
    with (OUT / "recover.log").open("a", encoding="utf-8") as f:
        f.write(f"--- {datetime.now():%m/%d %H:%M:%S} {reason}\n{r.stdout}{r.stderr}\n")
    ok = r.returncode == 0 and "RECOVER_OK" in r.stdout
    log(f"복구 {'성공' if ok else '실패'}: {(r.stdout.strip().splitlines() or [''])[-1]}")
    laptop_report({"checkpoint": "-"}, f"RECOVER {'ok' if ok else 'FAILED'}: {reason}"[:150])
    return ok


def safe_health():
    try:
        return health()
    except Exception as error:  # noqa: BLE001
        return {"fault": f"health 실패: {error}"}


def ready(why):
    """브리지 정상이 될 때까지 복구를 3번까지. 끝내 안 되면 False (사람 확인)."""
    for attempt in range(3):
        h = safe_health()
        if not h.get("fault"):
            return True
        if not recover(f"{why}: {h['fault']} (시도 {attempt + 1})"):
            time.sleep(30)
    return not safe_health().get("fault")


def rearrange(scene, tries=2):
    for attempt in range(1, tries + 1):
        r = subprocess.run([str(REPO / "urop/bin/python"), str(REPO / "docs/W12/place_opt/place_rearrange.py"),
                            json.dumps(scene["layout"]), f"S{scene['scene']}"],
                           cwd=REPO, capture_output=True, text=True, timeout=1500)
        tail = (r.stdout + r.stderr).strip().splitlines()[-6:]
        with (OUT / "rearrange.log").open("a", encoding="utf-8") as f:
            f.write(f"--- {datetime.now():%m/%d %H:%M:%S} S{scene['scene']} attempt {attempt} code {r.returncode}\n{r.stdout}{r.stderr}\n")
        if r.returncode == 0 and any(x.startswith("REARRANGED") for x in tail):
            return True
        log(f"재배치 실패 S{scene['scene']} (시도 {attempt}): {' | '.join(tail)}")
        h = safe_health()
        if h.get("fault"):
            if not ready("재배치 중 fault"):
                return False
    return False


def times_of(trial):
    """(집기 확인까지 s, 놓기(열기)까지 s) — policy/events.jsonl 의 rollout_t_s."""
    pick = place = None
    try:
        last_t = 0.0
        for line in (trial / "policy/events.jsonl").open():
            e = json.loads(line)
            last_t = e.get("rollout_t_s", last_t) or last_t
            if e.get("kind") == "pickup_confirmed" and pick is None:
                pick = round(last_t, 1)
            if e.get("kind") == "released" and place is None:
                place = round(last_t, 1)
    except (OSError, ValueError, TypeError):
        pass
    return pick, place


def timeouts(cfg):
    """시간 제한 (사용자 11/22: 오래 걸리면 실패, 단 블록 앞까지 갔으면 끝까지 본다, 최적의 시간도 찾아).
    실측 (11/22 ck1000 #1–#3): 로봇이 한 step 에 약 2.0 s (명령 0.5 + 멈춤 확인 · 새 사진 0.9 + 도착 검사 0.3 + 관측 0.15 s).
    수집의 집기는 약 300 step(15 s × 20 Hz)을 배율로 나눈 만큼이라, 집기 제한 = 300 / 배율 × 2.0 s × 1.15,
    전체 = 집기 × 2.2 (놓기 구간도 비슷한 길이). 블록 높이까지 내려와 있으면 run_policy 가 집기 제한을 90 s 늦춘다.
    성공이 쌓이면 (성공 시간을 그 배율로 환산한 최댓값) × 1.3 과 비교해 큰 쪽."""
    base = 300.0 / cfg["ms"] * 2.0 * 1.15
    ok = []
    for f in OUT.parent.glob("ck*/episodes.jsonl"):
        ok += [json.loads(x) for x in f.open()]
    ok = [r for r in ok if r.get("success") and r.get("pick_s") and r.get("place_s")]
    pick = max([base] + [1.3 * r["pick_s"] * r["cfg_ms"] / cfg["ms"] for r in ok])
    total = max([2.2 * base] + [1.3 * r["place_s"] * r["cfg_ms"] / cfg["ms"] + 20 for r in ok])
    return round(min(pick, 600)), round(min(total, 1200))


def run_policy(ck, cfg, scene, root):
    env = os.environ.copy()
    env.update(CUDA_VISIBLE_DEVICES=GPU, MIROBOT_GPU=GPU, NO_BROWSER="1", MIROBOT_GRIPPER_THRESHOLD=str(cfg["gth"]),
               MIROBOT_XY_OFFSET=XY_OFFSET)
    # 영상 녹화 켬 (11/22 사용자: 시행을 추가 학습 데이터로 쓸 수 있게 손목 · 외부 MP4 + 프레임 시각을 남긴다)
    cmd = ["bash", "tools/run_mirobot_local.sh", "--remote", "--execute", "--output-root", str(root),
           "--task", "place", "--color", scene["target"], "--max-steps", "1600", "--after-release-steps", "16",
           "--place-pick-timeout", str(TIMEOUTS[0]), "--place-total-timeout", str(TIMEOUTS[1]),  # timeouts() 로 매 시행 다시 정함
           *opts_of(cfg), "--max-step-mm", "24", "--reach-by-height", "--max-radius", "301", "--live-view-port", "0",
           "--checkpoint", str(CKPTS[ck]), "--data-dir", str(DATA)]
    started = time.monotonic()
    r = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True, timeout=1800)
    (root / "last_run.log").write_text(r.stdout + r.stderr, encoding="utf-8")
    trials = sorted((p for p in root.glob(f"I*{scene['target']}") if (p / "policy/summary.json").exists()),
                    key=lambda p: p.stat().st_mtime)
    summary = json.loads((trials[-1] / "policy/summary.json").read_text()) if trials else {}
    return r.returncode, summary, (trials[-1] if trials else None), time.monotonic() - started


def judge(scene, summary, found, closure):
    t = scene["target"]
    wrong = (summary.get("wrong_pickup") or {}).get("color")
    pick = int(bool(summary.get("pickup")))
    d = math.dist(found[t], PLACE_SPOT) if t in found else None
    place = int(d is not None and d <= PLACE_OK_CM and closure < 0.5)
    # 놓은 블록이 다른 색이면 (노랑 등) 그 색이 놓을 자리에 있다
    at_spot = [c for c, v in found.items() if math.dist(v, PLACE_SPOT) <= PLACE_OK_CM]
    picked = wrong or (t if pick else (at_spot[0] if at_spot else None))
    if place and not pick:  # 검출기가 놓쳤어도 목표가 놓을 자리로 옮겨졌으면 집은 것이다
        pick, picked = 1, t
    moved = {c: round(math.dist(found[c], scene["layout"][c]), 1) for c in found if c != t and c in scene["layout"]}
    ext = LAST_EXTERNAL.get(t)
    ext_d = round(math.dist(ext, PLACE_SPOT), 1) if ext else None
    ext_ok = ext_d is not None and ext_d <= EXTERNAL_OK_CM
    disturbed = any(m > 1.5 for m in moved.values()) or len([c for c in scene["layout"] if c != t and c not in found
                                                             and scene["layout"][c][0] > 16]) > 0
    # 엄격 판정 (사용자 11/22): 손목 · 외부 둘 다 놓을 자리, 다른 블록 1.5 cm 넘게 안 밀림, 다른 색 안 듦. 애매하면 실패
    return dict(pick=pick, place=place, success=int(pick and place and ext_ok and not wrong and not disturbed),
                external_dist_cm=ext_d, picked_color=picked,
                target_dist_cm=None if d is None else round(d, 1), others_moved_cm=moved, closure_end=round(closure, 2),
                wrong_color=wrong)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    c = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    m = (p + z * z / (2 * n)) / (1 + z * z / n)
    return (max(0.0, m - c), min(1.0, m + c))


def score(rows):
    """주 기준: 노랑이 범위 안인 시행의 성공률, 다음 전체 성공률, 다음 놓기 · 집기 수."""
    y = [r for r in rows if r["yellow_in"]]
    return (sum(r["success"] for r in y) / max(1, len(y)), sum(r["success"] for r in rows) / max(1, len(rows)),
            sum(r["place"] for r in rows), sum(r["pick"] for r in rows))


# 11/22 20:55 사용자 "모든 파라미터": seed(표본 변동)와 z 배율(W11 2차 최적화의 z ×1.25 후보)도 넣는다.
# 넣지 않은 것과 이유는 docs/W12/place_opt/PARAMS.md
LEVELS = dict(ol=(16, 8, 4), dn=(3, 5, 10), ms=(1.5, 2.0, 2.5), si=(0.05, 0.08), gth=(0.0, 0.3),
              seed=(1, 2, 3), zs=(1.0, 1.25))
N_DESIGN = 28


def make_design(n=N_DESIGN, tries=4000, seed=7):
    """균형 배정표 (사용자 11/22): 각 항목의 값이 고르게 나오게, 두 항목 사이 조합 수도 가능한 고르게.
    여러 무작위 배정 중 두 항목 조합 수의 분산이 가장 작은 것을 고른다. 모든 체크포인트가 같은 표 · 같은 장면 순서를 쓴다."""
    import itertools
    rng = random.Random(seed)
    best, best_cost = None, None
    for _ in range(tries):
        cols = {}
        for k, lv in LEVELS.items():
            col = [lv[i % len(lv)] for i in range(n)]
            rng.shuffle(col)
            cols[k] = col
        cost = 0.0
        for a, b in itertools.combinations(LEVELS, 2):
            counts = {}
            for x, y in zip(cols[a], cols[b]):
                counts[(x, y)] = counts.get((x, y), 0) + 1
            cells = len(LEVELS[a]) * len(LEVELS[b])
            mean = n / cells
            cost += sum((counts.get((x, y), 0) - mean) ** 2 for x in LEVELS[a] for y in LEVELS[b])
        if best_cost is None or cost < best_cost:
            best, best_cost = cols, cost
    return [{k: best[k][i] for k in LEVELS} for i in range(n)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deadline", default="2026-11-23T05:55")
    ap.add_argument("--dry", action="store_true", help="배정표 · 장면만 출력 (로봇 안 움직임)")
    ap.add_argument("--only-ckpt", nargs="*", default=["1000"])
    ap.add_argument("--fixed", help="최종 확인: 'ol=8;dn=3;ms=2.0;si=0.05;gth=0.0' 하나를 장면 순서대로 반복")
    ap.add_argument("--tag", default="design")
    ap.add_argument("--n", type=int, default=N_DESIGN)
    a = ap.parse_args()
    global OUT
    OUT = OUT / ("ck" + "_".join(a.only_ckpt))
    OUT.mkdir(parents=True, exist_ok=True)
    deadline = datetime.fromisoformat(a.deadline)
    scenes = make_scenes(max(a.n, N_DESIGN) + 40)
    if a.fixed:
        cfg = {"seed": 1, "zs": 1.0}   # 11/23 05:06: dict(seed=1, **고정값) 이 seed 가 겹쳐 TypeError 로 최종 확인이 바로 끝났다
        cfg.update({k: (int(v) if k in ("ol", "dn", "seed") else float(v))
                    for k, v in (x.split("=") for x in a.fixed.split(";"))})
        plan = [dict(cfg) for _ in range(a.n)]
        offset = N_DESIGN  # 최종 확인은 배정표에 쓰지 않은 다음 장면부터
    else:
        plan = make_design(a.n)
        offset = 0
    (OUT.parent / "design.json").write_text(json.dumps(dict(levels=LEVELS, design=make_design(), scenes=scenes),
                                                       ensure_ascii=False, indent=1))
    if a.dry:
        for k, (cfg, sc) in enumerate(zip(plan, scenes[offset:])):
            print(k + 1, cfg_text(cfg), sc["P"], "out", sc["out"], "target", sc["target"])
        return
    rows_path = OUT / "episodes.jsonl"
    rows = [json.loads(x) for x in rows_path.open()] if rows_path.exists() else []
    done = {(r.get("tag"), r.get("k")) for r in rows}   # 배정표 줄 번호로 (잃어버린 색 뒤 장면 번호가 바뀌어도 이어지게)
    log(f"== ck{a.only_ckpt[0]} {a.tag} 시작: 시행 {len(plan)}회, 기한 {deadline:%m/%d %H:%M}")
    ck = a.only_ckpt[0]
    for k, cfg in enumerate(plan):
        scene = scenes[offset + k]
        if (a.tag, k + 1) in done:
            continue
        if datetime.now() >= deadline:
            log("기한에 닿아 멈춤")
            break
        mine = [r for r in rows if r.get("tag") == a.tag]
        if a.tag == "design" and len(mine) >= 6 and not any(r["pick"] for r in mine):  # 10 → 6 (11/22 21:20: 한 시행 약 9 분이라 10 회면 1.5 시간)
            # 계획표 (사용자 11/22): 한 체크포인트가 확실히 낮으면 그 시간을 남은 체크포인트에 넘긴다. 사전 기준: 6회 동안 한 번도 못 집음
            log(f"ck{a.only_ckpt[0]}: {len(mine)}회 동안 집기 0 — 확실히 낮아 다음 체크포인트로 넘긴다")
            laptop_report({"checkpoint": a.only_ckpt[0]}, f"ck{a.only_ckpt[0]} dropped: 0 picks in {len(mine)} trials")
            break
        if not ready("시행 전"):
            log("복구 3번 실패 — 초기 자세에서 멈춤 (사람 확인)")
            laptop_report({"checkpoint": ck}, "STOP recovery failed 3 times - needs a person")
            return 3
        if not rearrange(scene):
            if not (recover(f"S{scene['scene']} 재배치 실패") and rearrange(scene)):
                log(f"S{scene['scene']} 재배치를 끝내 못 함 — 이 장면은 건너뛴다")
                laptop_report({"checkpoint": ck}, f"SKIP scene {scene['scene']}: rearrange failed")
                continue
        root = OUT / a.tag
        root.mkdir(parents=True, exist_ok=True)
        start = PolicyClient("http://127.0.0.1:8891", timeout_s=30).observation()
        start_ok = math.dist(start["cart6"][:3], (198.67, 0.0, 230.72)) <= 3.0 and float(start["closure"]) < 0.2
        global TIMEOUTS
        TIMEOUTS = timeouts(cfg)
        code, summary, trial, secs = run_policy(ck, cfg, scene, root)
        pick_s, place_s = times_of(trial) if trial else (None, None)
        fault = safe_health().get("fault")
        if fault:  # 리밋 · 알람으로 잠김: 판정 전에 복구 (블록은 그대로 둔다)
            ready("정책 실행 뒤 fault")
        found, closure = measure()
        j = judge(scene, summary, found, closure)
        fail = ("" if j["success"] else
                "wrong_color" if j["wrong_color"] else
                "limit_or_fault" if fault else
                "error" if code != 0 and not summary.get("pickup") else
                "missed_first_grasp" if summary.get("status") == "missed_grasp" else
                "no_pick" if not j["pick"] else
                "place_off" if j["target_dist_cm"] is not None else "held_or_lost")
        row = dict(time=datetime.now().isoformat(timespec="seconds"), checkpoint=ck, tag=a.tag, k=k + 1,
                   scene=scene["scene"], P=scene["P"], out=scene["out"], yellow_in=scene["yellow_in"],
                   target=scene["target"], params=cfg_text(cfg), **{f"cfg_{x}": cfg[x] for x in cfg}, **j,
                   fail_type=fail, cable_hit=0, disturbed=int(any(m > 1.5 for m in j["others_moved_cm"].values())),
                   status=summary.get("status"), termination=summary.get("termination_reason"),
                   error=summary.get("error"), fault=fault or None, steps=summary.get("steps"),
                   queries=summary.get("queries"), episode_s=round(secs), start_ok=start_ok, returncode=code,
                   pick_s=pick_s, place_s=place_s, pick_timeout_s=TIMEOUTS[0], total_timeout_s=TIMEOUTS[1],
                   xy_offset_mm=XY_OFFSET,
                   trial=str(trial.relative_to(OUT)) if trial else None,
                   found={c: [round(x, 1) for x in v2] for c, v2 in found.items()})
        rows.append(row)
        with rows_path.open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        log(f"ck{ck} {a.tag} #{k + 1} S{scene['scene']} {scene['P']} out={scene['out']} target={scene['target']} "
            f"{cfg_text(cfg)} → pick {j['pick']} place {j['place']} success {j['success']} {fail} "
            f"(d {j['target_dist_cm']} cm, picked {j['picked_color']}, {summary.get('status')}, {round(secs)} s)")
        laptop_report(dict(row, trial=f"{a.tag}#{k + 1}", blocks_in_range="+".join(c for c in ALL if c != scene["out"])),
                      fail or "")
    k_all = sum(r["success"] for r in rows if r.get("tag") == a.tag)
    n_all = len([r for r in rows if r.get("tag") == a.tag])
    log(f"== ck{ck} {a.tag} 끝: 성공 {k_all}/{n_all}")


def finish(state, rows, ckpts):
    lines = []
    for ck in ckpts:
        cfg = cfg_text(state["best"][ck])
        rs = [r for r in rows if r["checkpoint"] == ck and r["params"] == cfg]
        for label, sub in (("all", rs), ("yellow_in", [r for r in rs if r["yellow_in"]]),
                           ("rgb_only", [r for r in rs if not r["yellow_in"]])):
            k, n = sum(r["success"] for r in sub), len(sub)
            lo, hi = wilson(k, n)
            lines.append(dict(checkpoint=ck, config=cfg, subset=label, success=k, trials=n,
                              rate=round(k / n, 3) if n else None, ci95=[round(lo, 3), round(hi, 3)]))
    (OUT / "final.json").write_text(json.dumps(dict(state=state, final=lines), ensure_ascii=False, indent=1))
    for x in lines:
        log(f"최종 ck{x['checkpoint']} {x['config']} {x['subset']}: {x['success']}/{x['trials']} CI95 {x['ci95']}")


if __name__ == "__main__":
    sys.exit(main())
