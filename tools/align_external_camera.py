"""외부 D405 를 W11 학습 때 자리로 다시 맞추기 — 1초마다 어긋남을 재서 알려 준다 (docs/W11/README.md#doc-run-two-view 2-2).

배경: 11/13 확인에서 외부 카메라가 수집 때보다 원본 약 10 px 어긋나 있었다. 모델은 외부 사진을 고정 ROI 로 잘라 배웠으므로
카메라를 학습 때 자리로 되돌린다. 노트북 연결 프로그램에 GET /observation 만 보낸다 — 로봇에 명령을 보내지 않는다.

    cosmos-policy/.venv/bin/python -m tools.align_external_camera          # Ctrl+C 로 끝낸다

기준 화면: data/hdf5_w11 90개 녹화의 첫 장면(외부, 학습 전처리 후 256×256)을 평균한 것. 블록은 녹화마다 자리가 달라 흐려지고
로봇 · 매트 · 책상 같은 고정 배경이 남는다. 첫 장면은 모두 초기 자세라, 맞추는 동안 로봇은 초기 자세에 두고 움직이지 않는다.

출력: 256 px 기준 어긋남 dx(+ 오른쪽) · dy(+ 아래) 와 회전(도), 고칠 방향. 겹친 그림 outputs/align_external_latest.png
(왼쪽 기준 · 가운데 지금 · 오른쪽 겹침: 빨강 = 기준에만 있는 선, 초록 = 지금에만 있는 선, 노랑 = 겹침).
"""
from __future__ import annotations

import argparse
import glob
import time
from pathlib import Path

import cv2
import h5py
import numpy as np

REPO = Path(__file__).resolve().parents[1]
TOLERANCE_PX = 1.0   # 256 px 기준. 학습 녹화끼리는 0.2 px 안이었다


def reference_image(data_dir: Path) -> np.ndarray:
    frames = []
    for path in sorted(glob.glob(str(data_dir / "mirobot_real/*.hdf5"))):
        with h5py.File(path, "r") as source:
            frames.append(source["data/demo_0/obs/agentview_rgb"][0].astype(np.float32))
    if not frames:
        raise SystemExit(f"no HDF5 in {data_dir / 'mirobot_real'}")
    return np.mean(frames, axis=0).astype(np.uint8)


def gray(image):
    return cv2.cvtColor(image, cv2.COLOR_RGB2GRAY).astype(np.float32)


def measure(reference, live):
    """지금 화면이 기준에서 얼마나 옮겨졌나: (dx, dy, 회전 도, 신뢰도). dx>0 = 지금 화면 내용이 오른쪽으로 가 있다."""
    (dx, dy), response = cv2.phaseCorrelate(gray(reference), gray(live))
    angle = float("nan")
    try:  # 회전은 ECC(회전+이동)로 따로 본다. 실패하면 비워 둔다
        warp = np.eye(2, 3, dtype=np.float32)
        warp[0, 2], warp[1, 2] = dx, dy
        _, warp = cv2.findTransformECC(gray(reference), gray(live), warp, cv2.MOTION_EUCLIDEAN,
                                       (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 100, 1e-5), None, 5)
        angle = float(np.degrees(np.arctan2(warp[1, 0], warp[0, 0])))
    except cv2.error:
        pass
    return float(dx), float(dy), angle, float(response)


def advice(dx, dy, angle):
    """화면 내용을 기준 쪽으로 되돌리려면 카메라를 어느 쪽으로 돌리나 (카메라 뒤에서 렌즈 방향으로 볼 때).
    부호는 가짜 사진으로 확인했다 (11/13): 내용을 오른쪽 5 · 아래 3 px 옮기면 dx +5.0 · dy +3.1, 반시계 1° 돌리면 회전 −1.00."""
    parts = []
    if abs(dx) > TOLERANCE_PX:
        # 카메라를 오른쪽으로 돌리면 화면 내용은 왼쪽으로 간다
        parts.append(f"{'오른' if dx > 0 else '왼'}쪽으로 조금 돌리기 (화면 내용이 {'왼' if dx > 0 else '오른'}쪽으로 {abs(dx):.1f} px 가야 함)")
    if abs(dy) > TOLERANCE_PX:
        # 카메라를 아래로 숙이면 화면 내용은 위로 간다
        parts.append(f"{'아래로 숙이기' if dy > 0 else '위로 들기'} (화면 내용이 {'위' if dy > 0 else '아래'}로 {abs(dy):.1f} px 가야 함)")
    if np.isfinite(angle) and abs(angle) > 0.3:
        # angle < 0 = 화면 내용이 반시계로 돌았다 = 카메라가 시계 방향으로 기울었다 → 카메라를 반시계로 되돌린다
        parts.append(f"렌즈 축으로 {'반시계' if angle < 0 else '시계'} 방향 {abs(angle):.1f}° 돌리기")
    return " / ".join(parts) if parts else "맞음 — 이 자리에서 고정"


def overlay(reference, live):
    edges = lambda image: cv2.Canny(cv2.cvtColor(image, cv2.COLOR_RGB2GRAY), 50, 150)
    mix = np.zeros_like(reference)
    mix[..., 0], mix[..., 1] = edges(reference), edges(live)   # 빨강 = 기준, 초록 = 지금, 노랑 = 겹침
    return np.hstack([reference, live, mix])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bridge-url", default="http://127.0.0.1:8891")
    p.add_argument("--data-dir", type=Path, default=REPO / "data/hdf5_w11")
    p.add_argument("--image", type=Path, default=REPO / "outputs/align_external_latest.png")
    p.add_argument("--interval", type=float, default=1.0)
    p.add_argument("--count", type=int, default=0, help="몇 번 재고 끝낼지 (0 = Ctrl+C 까지)")
    a = p.parse_args()
    from docs.W9.d405.color_calibration import load_profile
    from server.policy_client import PolicyClient
    from tools.policy_obs import external_from_rgb
    profile = load_profile(a.data_dir / "external_color_profile.json")
    reference = reference_image(a.data_dir)
    client = PolicyClient(a.bridge_url, timeout_s=40)
    a.image.parent.mkdir(parents=True, exist_ok=True)
    print(f"기준: {a.data_dir} 첫 장면 평균. 그림: {a.image}. 허용 ±{TOLERANCE_PX} px (256 기준). Ctrl+C 로 끝.")
    n = 0
    try:
        while not a.count or n < a.count:
            n += 1
            observation = client.observation()
            if "external_rgb" not in observation:
                raise SystemExit("외부 카메라 사진이 없다 — 노트북 연결 프로그램을 외부 카메라와 함께 다시 띄운다 (RUN_TWO_VIEW.md 3-1)")
            live = external_from_rgb(observation["external_rgb"], profile)
            dx, dy, angle, response = measure(reference, live)
            cv2.imwrite(str(a.image), cv2.cvtColor(overlay(reference, live), cv2.COLOR_RGB2BGR))
            rot = f"{angle:+.2f}°" if np.isfinite(angle) else "?"
            print(f"[{n:3d}] dx {dx:+5.1f}  dy {dy:+5.1f} px  회전 {rot}  (신뢰도 {response:.2f})  → {advice(dx, dy, angle)}", flush=True)
            time.sleep(a.interval)
    except KeyboardInterrupt:
        print("끝.")


if __name__ == "__main__":
    main()
