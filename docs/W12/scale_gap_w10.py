"""배율 차이 A1 (로봇 없이, 기록만 읽음) — W10 실물 시행 기록과 W10 학습 데이터로, 실물에서 배율 2 가 필요한 이유가
'모델이 작게 낸다'(①)인지 '변환·실행에서 줄어든다'(②)인지 나눈다. 배경: 오프라인 배율 k 는 1 근처인데 실물은 2 로 돈다 (MOTION_SCALE_GAP.md).

집게를 닫기 전 칸만 본다. 위치 action 크기 |a| = action 앞 3개(x·y·z)의 길이 (action 단위).
- 학습: W10 학습 HDF5 90개의 라벨 |a|, 녹화 aligned.npz 의 로봇 위치(Panda 좌표 m → Mirobot mm, 배율 0.663)로 한 칸(0.05 s) 실제 이동
- 실물: Mirobot_data/W10/I*/policy/events.jsonl 의 target — policy_action(모델 출력), applied_action(배율 뒤), delta_mm(보낸 목표 한 칸), arrival_check
사용: conda activate urop && python docs/W12/scale_gap_w10.py
"""
import glob
import hashlib
import json
from pathlib import Path

import h5py
import numpy as np

R = str(Path(__file__).resolve().parents[2])
TRAIN = f"{R}/cosmos-policy/W10/datasets/real/mirobot_l01_l30/processed/mirobot_real"   # W10 체크포인트가 학습한 90개
PANDA_TO_MIROBOT = 0.663   # Mirobot_data/W10/L*/source.gcode 머리말 "배율 0.663" (Panda 손 좌표 → Mirobot)


def pct(x):
    return " · ".join(f"{p}% {np.percentile(x, p):.3f}" for p in (25, 50, 75))


# 학습 쪽
by_sha = {hashlib.sha256(open(p, "rb").read()).hexdigest(): p for p in glob.glob(f"{R}/Mirobot_data/W10/L*_*/aligned.npz")}
lab, move = [], []
for f in sorted(glob.glob(f"{TRAIN}/*.hdf5")):
    with h5py.File(f, "r") as h:
        for k in h["data"]:
            d = h["data"][k]
            a = d["actions"][:]
            pos = np.load(by_sha[d.attrs["aligned_sha256"]])["positions"]
            assert len(pos) == len(a) + 1, f
            pre = a[:, 6] < 0
            lab.append(np.linalg.norm(a[pre, :3], axis=1))
            move.append(np.linalg.norm(np.diff(pos, axis=0), axis=1)[pre] * 1000 * PANDA_TO_MIROBOT)
lab, move = np.concatenate(lab), np.concatenate(move)
lab_med = np.median(lab)
print(f"학습 라벨 (녹화 {len(glob.glob(f'{TRAIN}/*.hdf5'))}개 파일, 닫기 전 {lab.size}칸): |a| 중앙 {lab_med:.3f}, 평균 {lab.mean():.3f} ({pct(lab)})")
print(f"  사람 시연 한 칸 로봇 이동 중앙 {np.median(move):.2f} mm · action 1단위당 {move.sum() / lab.sum():.1f} mm")

# 실물 쪽
rows = []
for d in sorted(glob.glob(f"{R}/Mirobot_data/W10/I*")):
    try:
        ev = [json.loads(line) for line in open(f"{d}/policy/events.jsonl")]
    except FileNotFoundError:
        continue
    t = [e for e in ev if e["kind"] == "target" and e.get("policy_action")]
    if not t:
        continue
    pa = np.array([e["policy_action"] for e in t])
    aa = np.array([e["applied_action"] for e in t])
    pre = pa[:, 6] < 0
    if pre.sum() < 5:
        continue
    arr = {e["step"]: e["error_mm"] for e in ev if e["kind"] == "arrival_check"}
    rows.append(dict(name=d.split("/")[-1], scale=t[0]["motion_scale"],
                     raw=np.linalg.norm(pa[pre, :3], axis=1), app=np.linalg.norm(aa[pre, :3], axis=1),
                     dmm=np.array([e["delta_mm"] for e in t])[pre],
                     err=np.array([arr.get(e["step"], np.nan) for e in t])[pre]))

print(f"\n{'시행':8s} 배율  칸수  모델 |a| 중앙  학습 대비  보낸 목표 한 칸 mm  action 1단위당 mm  도착 오차 mm")
for r in rows:
    print(f"{r['name']:8s} {r['scale']:>4}  {r['raw'].size:4d}  {np.median(r['raw']):.3f}         {np.median(r['raw']) / lab_med:.2f}"
          f"       {np.median(r['dmm']):.2f}               {r['dmm'].sum() / r['app'].sum():.1f}             {np.nanmedian(r['err']):.2f}")
for s in sorted({r["scale"] for r in rows}):
    g = [r for r in rows if r["scale"] == s]
    raw, app, dmm, err = (np.concatenate([r[k] for r in g]) for k in ("raw", "app", "dmm", "err"))
    print(f"\n배율 {s}: 시행 {len(g)}개 · 닫기 전 {raw.size}칸")
    print(f"  모델 출력 |a| 중앙 {np.median(raw):.3f} (학습 라벨 중앙의 {np.median(raw) / lab_med:.2f}배), 평균 {raw.mean():.3f} (학습 평균의 {raw.mean() / lab.mean():.2f}배)")
    print(f"  보낸 목표 한 칸 중앙 {np.median(dmm):.2f} mm · action 1단위당 {dmm.sum() / app.sum():.1f} mm · 도착 오차 중앙 {np.nanmedian(err):.2f} mm")
