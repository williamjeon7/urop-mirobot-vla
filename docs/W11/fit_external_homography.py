"""외부 카메라 사진의 빨강 블록 위치 → 매트 (가로, 세로) cm 사영 변환을 맞춘다 (11/15).

usage: python docs/W11/fit_external_homography.py
자료: docs/W11/data/place_range_*.csv 에서 놓은 자리(로봇 X·Y)와 place_range_snaps/<점>_external.png.
빨강 블록 아랫면 중심(마스크 아래쪽 1/3 의 중심)을 쓰고, 하나씩 빼고 맞춰 본 오차(leave-one-out)를 낸다.
결과: docs/W11/data/external_homography.json (H: 이미지 px → [가로, 세로] cm)
"""
import csv
import json
import math
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
FIT_X, FIT_Y = (9.87, 292.7), (10.15, -3.6)


def paper(x, y):
    return (y - FIT_Y[1]) / FIT_Y[0], (x - FIT_X[1]) / FIT_X[0] + 30


def red_px(path):
    img = cv2.imread(str(path))
    if img is None:
        return None
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, (0, 120, 60), (8, 255, 255)) | cv2.inRange(hsv, (172, 120, 60), (180, 255, 255))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    if n < 2:
        return None
    i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    if st[i, cv2.CC_STAT_AREA] < 40:
        return None
    ys, xs = np.nonzero(lab == i)
    lo = ys >= np.percentile(ys, 66)
    return float(xs[lo].mean()), float(ys[lo].mean()), int(st[i, cv2.CC_STAT_AREA])


rows = []
for f in sorted((HERE / "data").glob("place_range_*.csv")):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        if not r.get("reached_x_mm") or r.get("point") == "이어서":
            continue
        snap = HERE / "data/place_range_snaps" / (r["point"].replace(" ", "_").replace("°", "deg") + "_external.png")
        px = red_px(snap) if snap.exists() else None
        if px:
            rows.append((r["point"], px, paper(float(r["reached_x_mm"]), float(r["reached_y_mm"]))))
print("점", len(rows))
src = np.float32([p[1][:2] for p in rows])
dst = np.float32([p[2] for p in rows])
H, inl = cv2.findHomography(src, dst, cv2.RANSAC, 1.5)
errs = []
for k in range(len(rows)):
    keep = [i for i in range(len(rows)) if i != k and inl[i]]
    Hk, _ = cv2.findHomography(src[keep], dst[keep], 0)
    q = cv2.perspectiveTransform(src[k:k + 1, None], Hk)[0, 0]
    e = math.dist(q, dst[k])
    errs.append(e)
    print(f"{rows[k][0]:<22} 실제 ({dst[k][0]:6.1f},{dst[k][1]:5.1f}) 잰 ({q[0]:6.1f},{q[1]:5.1f}) 오차 {e:.2f} cm"
          + ("" if inl[k] else "  [RANSAC 제외]"))
good = [e for e, i in zip(errs, inl) if i]
print(f"leave-one-out 오차 (RANSAC 안): 중간 {np.median(good):.2f} cm, 최대 {max(good):.2f} cm, 제외 {len(rows) - len(good)}")
(HERE / "data/external_homography.json").write_text(json.dumps(
    {"H_px_to_paper_cm": H.tolist(), "points": len(rows), "inliers": int(inl.sum()),
     "loo_median_cm": round(float(np.median(good)), 2), "loo_max_cm": round(float(max(good)), 2)}, indent=1))
