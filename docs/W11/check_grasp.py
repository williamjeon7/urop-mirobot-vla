"""녹화 하나가 블록을 실제로 집었는지 손목 마지막 사진으로 본다 (collect_wide.ps1 이 녹화마다 부른다, 11/16).

usage: docs/W9/.venv/Scripts/python.exe docs/W11/check_grasp.py <녹화 폴더> <색>
마지막 손목 사진 3장 중 하나라도 그 색이 손가락 사이(행 240 아래, 열 160–520)에 5000 px 넘게 보이면 쥔 것.
T31–T36 18개에서 외부 카메라 첫 · 끝 사진 비교와 결과가 같았다 (docs/W11/data/collect_wide_review.json).
종료 코드: 0 = 집음, 1 = 놓침, 2 = 사진 없음.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.block_layout import EXTERNAL_HSV  # noqa: E402

AREA_PX = 3500  # 11/16: 성공인데 블록이 사진 아래로 일부 잘려 4017 px, 놓침은 최대 2913 px


def held_area(folder, color):
    frames = sorted((Path(folder) / "wrist_camera" / "rgb").glob("*.png"))[-3:]
    if not frames:
        return None
    areas = []
    for f in frames:
        hsv = cv2.cvtColor(cv2.imread(str(f)), cv2.COLOR_BGR2HSV)
        mask = sum(cv2.inRange(hsv, lo, hi) for lo, hi in EXTERNAL_HSV[color]).astype(np.uint8)
        areas.append(int((mask[240:, 160:520] > 0).sum()))
    return max(areas)


if __name__ == "__main__":
    area = held_area(sys.argv[1], sys.argv[2])
    if area is None:
        print("GRASP_NO_FRAMES")
        sys.exit(2)
    print(f"GRASP {'HELD' if area > AREA_PX else 'MISS'} {area} px")
    sys.exit(0 if area > AREA_PX else 1)
