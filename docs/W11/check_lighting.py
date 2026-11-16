"""녹화 하나가 T1–T30 과 같은 밝기 · 색에서 찍혔는지 본다 (collect_wide.ps1 이 녹화마다 부른다, 11/16).

usage: docs/W9/.venv/Scripts/python.exe docs/W11/check_lighting.py <녹화 폴더>
손목 · 외부 첫 프레임의 평균 밝기와 R − B 비율을 T1–T30 90개 녹화 기준(docs/W11/remote_eval/calib_exposure.py 와 같은 값)과 비교한다.
벗어나면 그 녹화는 버리고 노출 · 화이트밸런스를 다시 맞춘 뒤 다시 찍는다 (사용자 11/16: 다른 밝기에서 진행한 것은 버린다).
종료 코드: 0 = 기준 안, 1 = 벗어남, 2 = 사진 없음.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

# 카메라: (평균 밝기 기준, 허용 ±, R−B 비율 기준, 허용 ±). 밝기 허용은 T1–T30 표준편차(약 5)의 2배,
# R−B 허용은 표준편차(약 0.003)의 2.5배다.
REF = {"wrist_camera": (180.7, 10.0, 0.0121, 0.008), "external_camera": (138.2, 10.0, 0.0308, 0.008)}


def first_frame_stats(folder, cam):
    frames = sorted((Path(folder) / cam / "rgb").glob("*.png"))
    if not frames:
        return None
    m = cv2.imread(str(frames[0])).reshape(-1, 3).mean(0)[::-1]  # RGB
    return float(m.mean()), float((m[0] - m[2]) / m.sum())


if __name__ == "__main__":
    bad, parts = False, []
    for cam, (b0, bt, rb0, rbt) in REF.items():
        st = first_frame_stats(sys.argv[1], cam)
        if st is None:
            print("LIGHTING_NO_FRAMES", cam)
            sys.exit(2)
        b, rb = st
        ok = abs(b - b0) <= bt and abs(rb - rb0) <= rbt
        bad |= not ok
        parts.append(f"{cam.split('_')[0]} {b:.1f}/{rb:+.4f}{'' if ok else ' OUT'}")
    print(f"LIGHTING {'OUT' if bad else 'OK'} " + ", ".join(parts))
    sys.exit(1 if bad else 0)
