"""평가 동안 외부 카메라가 움직였나: 회마다 첫 외부 사진(policy/external_0000.png)을 학습 기준과 비교한다 (읽기만).

    python align_over_time.py <기록 폴더, 예: Mirobot_data/W11/inference>
"""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
os.environ.pop("MIROBOT_EXTERNAL_ALIGN", None)
import cv2  # noqa: E402
from docs.W9.d405.color_calibration import load_profile  # noqa: E402
from tools.align_external_camera import measure  # noqa: E402
from tools.policy_obs import external_from_rgb  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
root = Path(sys.argv[1])
profile = load_profile(Path(__file__).resolve().parents[3] / "data/hdf5_w11/external_color_profile.json")
ref = external_from_rgb(cv2.cvtColor(cv2.imread(str(REPO / "docs/W11/data/external_reference.png")), cv2.COLOR_BGR2RGB), profile)
rows = [json.loads(l) for l in (root / "episodes.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
for r in rows:
    p = root / r["trial"] / "policy/external_0000.png"
    if not p.exists():
        continue
    img = cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB)
    live = img if img.shape[:2] == (256, 256) else external_from_rgb(img, profile)
    dx, dy, ang, resp = measure(ref, live)
    t = (root / r["trial"] / "launch.json").stat().st_mtime
    print(f"{r['trial']:<14} {r['layout']:<4} dx {dx:+5.2f} dy {dy:+5.2f} 회전 {ang:+5.2f}  ({int(t)})")
