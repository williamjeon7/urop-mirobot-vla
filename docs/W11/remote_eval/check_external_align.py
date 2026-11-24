"""외부 카메라가 학습 때 자리에서 얼마나 어긋났나 (읽기만, 로봇 명령 없음).

    python check_external_align.py [횟수 5]

기준: docs/W11/data/external_reference.png (W11 학습 녹화 90개 첫 장면 원본 640×480 평균)을 학습 전처리(external_from_rgb)한 것.
지금: 브리지 /observation 의 외부 사진을 같은 전처리. 둘 다 256×256 에서 tools/align_external_camera.measure 로 잰다
(위상 상관 dx·dy, ECC 회전). 허용은 ±1 px · ±0.3° (학습 녹화끼리 0.2 px 안, RUN_TWO_VIEW.md 2-2).
로봇은 초기 자세에 있어야 한다 (기준이 모두 초기 자세 첫 장면).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from docs.W9.d405.color_calibration import load_profile  # noqa: E402
from server.policy_client import PolicyClient  # noqa: E402
from tools.align_external_camera import measure  # noqa: E402
from tools.policy_obs import external_from_rgb  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
profile = load_profile(Path(__file__).resolve().parents[3] / "data/hdf5_w11/external_color_profile.json")
ref_raw = cv2.cvtColor(cv2.imread(str(REPO / "docs/W11/data/external_reference.png")), cv2.COLOR_BGR2RGB)
import os
_saved = os.environ.pop("MIROBOT_EXTERNAL_ALIGN", None)  # 기준은 보정 없이
reference = external_from_rgb(ref_raw, profile)
if _saved is not None:
    os.environ["MIROBOT_EXTERNAL_ALIGN"] = _saved
client = PolicyClient("http://127.0.0.1:8891", timeout_s=40)
vals = []
for i in range(n):
    obs = client.observation()
    print(f"pose {[round(v, 1) for v in obs['cart6'][:3]]}", end="  ")
    live = external_from_rgb(obs["external_rgb"], profile)
    dx, dy, ang, resp = measure(reference, live)
    vals.append((dx, dy, ang))
    print(f"dx {dx:+.2f}  dy {dy:+.2f} px  회전 {ang:+.2f}°  (신뢰도 {resp:.2f})")
    if i == 0:
        cv2.imwrite("/tmp/external_align_check.png", cv2.cvtColor(np.hstack([reference, live]), cv2.COLOR_RGB2BGR))
a = np.array(vals)
print(f"평균 dx {a[:,0].mean():+.2f} dy {a[:,1].mean():+.2f} px, 회전 {np.nanmean(a[:,2]):+.2f}°  (허용 ±1 px, ±0.3°)")
