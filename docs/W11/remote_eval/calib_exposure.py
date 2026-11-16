"""두 D405 카메라의 노출을 T1–T30 녹화 밝기에 맞춘다 (로봇 노트북, 브리지를 끈 상태에서, 11/16).

usage: docs/W9/.venv/Scripts/python.exe docs/W11/remote_eval/calib_exposure.py [저장소 루트 ...]
로봇을 초기 자세에 둔 채 실행한다 (T1–T30 기준도 초기 자세 첫 프레임). 화이트밸런스 · 게인 등은 색 프로파일 그대로 두고
노출로 평균 밝기를, 화이트밸런스로 R − B 비율을 T1–T30 기준에 맞춘다. 결과는 각 저장소 루트의 camera_exposure.json
({"<serial>": {"exposure": µs, "white_balance": K}}) 에 쓴다. docs/W9/d405/color_calibration.load_profile 이 이 파일을 읽어 브리지 · 녹화가 같은 노출을 쓴다.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pyrealsense2 as rs

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
CAMERAS = {  # serial: (색 프로파일, T1–T30 첫 프레임 평균 밝기, T1–T30 R 비율 − B 비율, 이름) — 90개 녹화 평균
    "262422272124": ("docs/W9/data/calibration/classic_mini.json", 180.7, 0.3457 - 0.3336, "wrist"),
    "262422270733": ("docs/W9/data/calibration/classic_mini_270733.json", 138.2, 0.3512 - 0.3204, "external"),
}
TOL = 3.0
ROOTS = [Path(p) for p in sys.argv[1:]] or [REPO]


def measure(pipe, n=5):
    """(평균 밝기, R 비율 − B 비율)"""
    vals, rb = [], []
    for _ in range(n):
        img = np.asanyarray(pipe.wait_for_frames(2000).get_color_frame().get_data()).reshape(-1, 3).astype(float)
        m = img.mean(0)  # RGB
        vals.append(float(m.mean()))
        rb.append(float((m[0] - m[2]) / m.sum()))
    return float(np.mean(vals)), float(np.mean(rb))


def mean_brightness(pipe, n=5):
    return measure(pipe, n)[0]


result = {}
for serial, (profile_path, target, rb_target, name) in CAMERAS.items():
    profile = json.loads((REPO / profile_path).read_text(encoding="utf-8"))
    opts = profile.get("camera_options", {})
    pipe, cfg = rs.pipeline(), rs.config()
    cfg.enable_device(serial)
    cfg.enable_stream(rs.stream.color, 640, 480, rs.format.rgb8, 30)
    active = pipe.start(cfg)
    sensor = [s for s in active.get_device().query_sensors() if s.supports(rs.option.exposure)][0]
    sensor.set_option(rs.option.enable_auto_exposure, 0)
    if sensor.supports(rs.option.enable_auto_white_balance):
        sensor.set_option(rs.option.enable_auto_white_balance, 0)
    for key in ("White Balance", "Gain", "Gamma", "Saturation", "Brightness", "Contrast", "Hue", "Sharpness"):
        opt = {"White Balance": rs.option.white_balance, "Gain": rs.option.gain, "Gamma": rs.option.gamma,
               "Saturation": rs.option.saturation, "Brightness": rs.option.brightness, "Contrast": rs.option.contrast,
               "Hue": rs.option.hue, "Sharpness": rs.option.sharpness}[key]
        if key in opts and sensor.supports(opt):
            sensor.set_option(opt, opts[key])
    rng = sensor.get_option_range(rs.option.exposure)
    exposure = float(opts.get("Exposure", 33000.0))
    for it in range(10):
        sensor.set_option(rs.option.exposure, exposure)
        time.sleep(0.4)
        mean_brightness(pipe, 3)  # 바뀐 노출이 반영될 때까지 버린다
        m = mean_brightness(pipe)
        print(f"{name} it{it}: exposure {exposure:.0f} us -> mean {m:.1f} (target {target})", flush=True)
        if abs(m - target) <= TOL:
            break
        ratio = target / max(m, 1.0)
        exposure = float(np.clip(exposure * ratio ** 1.8, rng.min, rng.max))  # 감마 때문에 밝기는 노출보다 덜 변한다
    # 화이트밸런스: 낮 햇빛이 섞이면 사진이 푸르게 찍힌다(11/16 R 비율 2%p 낮음). R − B 비율을 T1–T30 에 맞춘다.
    wb_rng = sensor.get_option_range(rs.option.white_balance)
    wb = float(opts.get("White Balance", 5200.0))
    lo, hi = wb_rng.min, wb_rng.max
    for it in range(12):
        sensor.set_option(rs.option.white_balance, wb)
        time.sleep(0.4)
        measure(pipe, 3)
        m, rb = measure(pipe)
        print(f"{name} wb{it}: white balance {wb:.0f} K -> R-B {rb:+.4f} (target {rb_target:+.4f}), mean {m:.1f}", flush=True)
        if abs(rb - rb_target) <= 0.002:
            break
        # 값이 클수록 사진이 따뜻(빨강)해지는지 작을수록인지 처음 두 번으로 정한 뒤 이분 탐색
        if rb < rb_target:
            lo = wb
        else:
            hi = wb
        wb = float(np.clip(round(((lo + hi) / 2) / wb_rng.step) * wb_rng.step, wb_rng.min, wb_rng.max))
        if hi - lo < 2 * wb_rng.step:
            break
    for it in range(6):  # 화이트밸런스를 바꾸면 밝기도 조금 바뀐다: 노출을 다시 맞춘다
        sensor.set_option(rs.option.exposure, exposure)
        time.sleep(0.4)
        measure(pipe, 3)
        m, rb = measure(pipe)
        if abs(m - target) <= TOL:
            break
        exposure = float(np.clip(exposure * (target / max(m, 1.0)) ** 1.8, rng.min, rng.max))
    result[serial] = {"exposure": round(exposure), "white_balance": round(wb)}
    print(f"{name}: exposure {exposure:.0f} us, white balance {wb:.0f} K, mean {m:.1f}, R-B {rb:+.4f}", flush=True)
    pipe.stop()

for root in ROOTS:
    (root / "camera_exposure.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print("wrote", root / "camera_exposure.json", flush=True)
print("CALIB_DONE", json.dumps(result), flush=True)
