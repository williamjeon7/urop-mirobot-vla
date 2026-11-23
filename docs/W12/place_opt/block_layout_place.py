"""docs/W12/yellow_eval/block_layout_yellow.py 의 W12 PLACE 최적화용 사본 (원본은 그대로 둔다).
11/22 21:22: 로봇 케이블이 손목 화면에서 초록 블록을 가로질러 한 색이 두 조각으로 잡혔다(S4). 같은 색 조각들의 중심이
70 px 안이면 한 블록으로 합친다(점을 모아 볼록 껍질). REPO 경로는 parents[3] 그대로 (docs/W12/place_opt/ → 저장소).

이하 원본 설명: common/block_layout.py 의 복사본에 노랑을 더한 것 (W12 노랑 평가 전용).

원본과 다른 곳: REPO 경로, COLORS 에 yellow, YELLOW_HSV, colored_contour 의 노랑 분기, EXTERNAL_HSV 의 yellow.

Estimate the initial block positions from the wrist RGB at the initial pose.

Paper coordinates (cm), as printed on the mat: x = 세로 (0 at the robot base centre, + away from
the robot, about -9..30), y = 가로 (0 on the centre line, + to the robot's left, -30..30).
The dataset `layout.json` `blocks` frame is the same with x shifted: blocks X = x - 30.

Method (no user input, no robot motion): the D405 colour camera pose relative to the paper was
fitted from the printed grid on 2026-11-02 at the same initial pose (flange X198.67 Y0 Z230.72,
ABC 0). Each colour silhouette is fitted with a 2 cm cube (tools/reconstruct_w9_layouts.fit_cube,
re-implemented here without pyrealsense2), then a constant offset measured on W10 L01-L20
is added. Validation numbers are kept in CALIBRATION["validation"].
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
CALIBRATION_DIR = REPO / "docs/W9/data/calibration/depth_registration_20261102_01"
COLORS = ("red", "green", "blue", "yellow")
# 11/18 실측: 색상 19–24, 채도 약 218. 11/19 11/18 사진 3장으로 손목 · 외부 모두 한 덩어리임을 계산으로 확인
YELLOW_HSV = ((18, 150, 100), (32, 255, 255))
SIDE_CM = 2.0  # nominal cube edge used only to model the silhouette
PAPER_X_SHIFT_CM = 30.0  # paper x (세로) = dataset blocks X + 30
PAPER_RANGE_CM = {"x": (-9.0, 30.0), "y": (-30.0, 30.0)}
INITIAL_POSE = (198.67, 0.0, 230.72, 0.0, 0.0, 0.0)  # flange pose of the calibration snapshot
POSE_TOLERANCE = (2.0, 1.0)  # mm, deg: estimates are only valid at the calibrated pose
CALIBRATION = {
    "camera_pose": "docs/W9/data/calibration/depth_registration_20261102_01/grid_fit.json",
    "intrinsics": "docs/W9/data/calibration/depth_registration_20261102_01/metadata.json color_intrinsics",
    # Mean (measured - fitted) over W10 L01-L20 (60 blocks), dataset frame, cm.
    "offset_cm": [0.795, 0.300],
    "validation": {
        "uncorrected_L01_L20": {"n": 60, "mean_cm": 0.87, "max_cm": 1.16},
        "corrected_leave_one_layout_out_L01_L20": {"n": 60, "mean_cm": 0.20, "p95_cm": 0.35, "max_cm": 0.50},
        "corrected_vs_planned_L21_L30": {"n": 30, "mean_cm": 0.15, "max_cm": 0.29},
        "checked": "2026-11-08",
    },
}


def load_camera():
    intrinsics = json.loads((CALIBRATION_DIR / "metadata.json").read_text())["color_intrinsics"]
    pose = json.loads((CALIBRATION_DIR / "grid_fit.json").read_text())
    return intrinsics, np.asarray(pose["R"], float), np.asarray(pose["t_cm"], float)


def pixel_rays(pixels, intrinsics):
    """librealsense 2.59 rs2_deproject_pixel_to_point at depth 1 (10-step inverse Brown-Conrady)."""
    pixels = np.asarray(pixels, float).reshape(-1, 2)
    x = (pixels[:, 0] - intrinsics["ppx"]) / intrinsics["fx"]
    y = (pixels[:, 1] - intrinsics["ppy"]) / intrinsics["fy"]
    model = str(intrinsics.get("model", "")).removeprefix("distortion.")
    c = intrinsics.get("coeffs", [0.0] * 5)
    if model == "inverse_brown_conrady":
        xo, yo = x, y
        for _ in range(10):
            r2 = x * x + y * y
            icdist = 1 / (1 + ((c[4] * r2 + c[1]) * r2 + c[0]) * r2)
            xq, yq = x / icdist, y / icdist
            dx = 2 * c[2] * xq * yq + c[3] * (r2 + 2 * xq * xq)
            dy = 2 * c[3] * xq * yq + c[2] * (r2 + 2 * yq * yq)
            x, y = (xo - dx) * icdist, (yo - dy) * icdist
    elif model not in ("none", "") and any(abs(v) > 1e-12 for v in c):
        raise ValueError(f"Unsupported distortion model: {model}")
    return np.column_stack([x, y, np.ones_like(x)])


def pixel_to_paper(pixel, intrinsics, R, t, height_cm=0.0):
    ray = pixel_rays(pixel, intrinsics)[0] @ R
    center = -R.T @ t
    return (center + (height_cm - center[2]) / ray[2] * ray)[:2]


def colored_contour(bgr, color):
    """Same thresholds as tools/reconstruct_w9_layouts.colored_contour (one block per colour)."""
    import cv2
    saturation = 20 if color == "green" else 65
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    if color == "yellow":
        mask = cv2.inRange(hsv, *YELLOW_HSV)
    else:
        lo, hi = dict(red=(0, 13), green=(30, 89), blue=(90, 135))[color]
        mask = cv2.inRange(hsv, (lo, saturation, 35), (hi, 255, 255))
    if color == "red":
        mask |= cv2.inRange(hsv, (170, saturation, 35), (179, 255, 255))
    mask[:185] = 0  # gripper fingers in the upper image
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    viable = [c for c in contours if 400 < cv2.contourArea(c) < 4000]
    if len(viable) > 1:  # 케이블에 잘린 한 블록: 가장 큰 조각 근처(70 px)의 조각을 합친다
        import numpy as np
        def centre(c):
            m = cv2.moments(c)
            return np.array([m["m10"] / m["m00"], m["m01"] / m["m00"]])
        main = max(viable, key=cv2.contourArea)
        near = [c for c in viable if np.linalg.norm(centre(c) - centre(main)) < 70]
        if len(near) == len(viable):
            hull = cv2.convexHull(np.vstack(near))
            if cv2.contourArea(hull) < 4000:
                viable = [hull]
    if len(viable) != 1:
        raise ValueError(f"{color}: expected one block, found {len(viable)}")
    return viable[0].reshape(-1, 2).astype(float)


def _cube(x, y, yaw):
    c, s = np.cos(np.deg2rad(yaw)), np.sin(np.deg2rad(yaw))
    square = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * SIDE_CM / 2 @ np.array([[c, -s], [s, c]]).T + [x, y]
    return np.column_stack([np.tile(square, (2, 1)), np.repeat([0.0, SIDE_CM], 4)])


def _samples(polygon, count=6):
    w = np.arange(count) / count
    return (polygon[:, None] * (1 - w)[None, :, None] + np.roll(polygon, -1, 0)[:, None] * w[None, :, None]).reshape(-1, 2)


def _distance(points, polygon):
    a, v = polygon, np.roll(polygon, -1, 0) - polygon
    alpha = np.clip(np.sum((points[:, None] - a) * v, axis=2) / np.sum(v * v, axis=1), 0, 1)
    delta = points[:, None] - a - alpha[:, :, None] * v
    return np.min(np.sum(delta * delta, axis=2), axis=1)


def fit_cube(contour, intrinsics, R, t):
    """Pose (x, y, yaw) of a 2 cm cube whose projected hull matches the silhouette (dataset frame)."""
    import cv2
    scale = np.array([intrinsics["fx"], intrinsics["fy"]])
    observed = cv2.convexHull((pixel_rays(contour, intrinsics)[:, :2] * scale).astype(np.float32)).reshape(-1, 2)
    samples = _samples(observed)
    m = cv2.moments(contour.astype(np.float32))
    initial = pixel_to_paper([m["m10"] / m["m00"], m["m01"] / m["m00"]], intrinsics, R, t, SIDE_CM / 2)

    def loss(p):
        camera = _cube(*p) @ R.T + t
        hull = cv2.convexHull((camera[:, :2] / camera[:, 2, None] * scale).astype(np.float32)).reshape(-1, 2)
        return (np.mean(_distance(samples, hull)) + np.mean(_distance(_samples(hull), observed))) / 2

    best, best_loss = None, float("inf")
    for yaw in (0.0, 30.0, 60.0):
        p = np.r_[initial, yaw]
        value = loss(p)
        for level in range(8):
            steps = np.array([0.24, 0.24, 12.0]) / 2 ** level
            for _ in range(18):
                previous = value
                for axis in range(3):
                    for sign in (-1, 1):
                        candidate = p.copy()
                        candidate[axis] += sign * steps[axis]
                        v = loss(candidate)
                        if v < value:
                            p, value = candidate, v
                if previous - value < 1e-8:
                    break
        if value < best_loss:
            best, best_loss = p, value
    if best_loss > 9:
        raise ValueError(f"poor cube fit ({best_loss ** 0.5:.1f} px)")
    return best, float(best_loss ** 0.5)


def pose_matches(cart6):
    if cart6 is None or len(cart6) != 6:
        return False
    position = np.linalg.norm(np.subtract(cart6[:3], INITIAL_POSE[:3]))
    angle = max(abs((a - b + 180) % 360 - 180) for a, b in zip(cart6[3:], INITIAL_POSE[3:]))
    return position <= POSE_TOLERANCE[0] and angle <= POSE_TOLERANCE[1]


# 11/15: 손목 카메라를 초기 자세에서 옆으로만 옮긴 자세(같은 높이 · 같은 방향)에서도 잰다.
# 손목 카메라는 플랜지에 붙어 있으므로 자세각이 같으면 카메라는 플랜지와 같이 평행 이동한다:
# camera = R (world - d) + t, d = 플랜지 이동량 (mm → 데이터셋 cm, auto_pick.FIT 기울기).
# 먼 쪽(세로 27.5 너머)과 -Y 쪽(가로 -17.5 너머)은 초기 자세 화면 밖이라 이 자세로 재야 한다.
MM_PER_CM = (9.87, 10.15, 10.0)
SHIFTED_POSE_TOLERANCE = (2.0, 1.0)  # Z mm, A·B·C deg — X·Y 는 자유


def shifted_pose_ok(cart6):
    if cart6 is None or len(cart6) != 6:
        return False
    angle = max(abs((a - b + 180) % 360 - 180) for a, b in zip(cart6[3:], INITIAL_POSE[3:]))
    return abs(cart6[2] - INITIAL_POSE[2]) <= SHIFTED_POSE_TOLERANCE[0] and angle <= SHIFTED_POSE_TOLERANCE[1]


def estimate_layout(rgb, cart6, allow_shift=False):
    """Layout document for layout.json; never raises (failures are recorded per colour).

    allow_shift: the flange may be moved in X·Y from the initial pose (same Z, A·B·C 0); the camera pose is
    translated with it. The W10 offset correction was fitted at the initial pose only.
    """
    import cv2
    document = dict(unit="cm", source="auto_wrist_camera_initial_pose", estimated=True,
                    paper_frame="mat print: x=세로 (robot base centre 0, + away), y=가로 (centre 0, + left)",
                    paper_xy_cm={c: None for c in COLORS}, blocks={c: None for c in COLORS},
                    blocks_mat_cm={c: None for c in COLORS}, yaw_mod_90_deg={c: None for c in COLORS},
                    fit_rms_px={c: None for c in COLORS}, errors={},
                    estimation=dict(method="2 cm cube silhouette fit + W10 offset", robot_cart6=list(cart6 or []),
                                    **CALIBRATION))
    if not (pose_matches(cart6) or (allow_shift and shifted_pose_ok(cart6))):
        document.update(source="not_measured", estimated=False,
                        errors={"pose": f"robot not at calibrated initial pose {INITIAL_POSE}: {cart6}"})
        return document
    try:
        intrinsics, R, t = load_camera()
    except (OSError, KeyError, ValueError) as error:
        document.update(source="not_measured", estimated=False, errors={"calibration": str(error)})
        return document
    if allow_shift and not pose_matches(cart6):
        d = np.array([(cart6[i] - INITIAL_POSE[i]) / MM_PER_CM[i] for i in range(3)])
        t = t - R @ d
        document["source"] = "auto_wrist_camera_shifted_pose"
    bgr = cv2.cvtColor(np.asarray(rgb, dtype=np.uint8), cv2.COLOR_RGB2BGR)
    for color in COLORS:
        try:
            (x, y, yaw), rms = fit_cube(colored_contour(bgr, color), intrinsics, R, t)
        except ValueError as error:
            document["errors"][color] = str(error)
            continue
        X, Y = x + CALIBRATION["offset_cm"][0], y + CALIBRATION["offset_cm"][1]
        paper = [round(X + PAPER_X_SHIFT_CM, 2), round(Y, 2)]
        document["paper_xy_cm"][color] = paper
        document["blocks"][color] = [round(X, 2), round(Y, 2)]
        document["blocks_mat_cm"][color] = [paper[1], paper[0]]  # dataset order: [가로, 세로]
        document["yaw_mod_90_deg"][color] = round(float(yaw % 90), 1)
        document["fit_rms_px"][color] = round(rms, 2)
        (lo_x, hi_x), (lo_y, hi_y) = PAPER_RANGE_CM["x"], PAPER_RANGE_CM["y"]
        if not (lo_x <= paper[0] <= hi_x and lo_y <= paper[1] <= hi_y):
            document["errors"][color] = f"outside paper range {PAPER_RANGE_CM}: {paper}"
    if all(document["paper_xy_cm"][c] is None for c in COLORS):
        document.update(source="not_measured", estimated=False)
    return document


# 11/15: 외부 카메라(고정 D405)로 매트 전체를 잰다. 손목 카메라 화면 밖(베이스 옆, 먼 쪽, ±Y 끝)에 놓인 블록용.
# 실제로 블록을 놓은 51 자리로 이미지 px → 매트 cm 사영 변환을 맞췄다 (docs/W11/fit_external_homography.py,
# 하나씩 빼고 맞춘 오차 중간 0.28 cm, 최대 0.99 cm). 매트 cm 는 auto_pick.FIT 로 로봇 X·Y 에 바로 대응하는 값이다.
EXTERNAL_HOMOGRAPHY = REPO / "docs/W11/data/external_homography.json"
EXTERNAL_HSV = {"red": [((0, 120, 60), (8, 255, 255)), ((172, 120, 60), (180, 255, 255))],
                "green": [((45, 80, 40), (80, 255, 255))], "blue": [((100, 120, 40), (130, 255, 255))],
                "yellow": [YELLOW_HSV]}
EXTERNAL_MIN_FROM_BASE_CM = 12.0   # 팔은 베이스에서 13.5 cm 안쪽에 블록을 못 놓는다 (11/15 실측 r 140 mm)
EXTERNAL_AREA_PX = (100, 900)   # 640x480 에서 2 cm 블록 한 개 (초록 테이프 같은 긴 띠는 모양으로 뺀다)


def measure_external(rgb):
    """{색: [세로, 가로] cm 또는 None} — 외부 카메라 RGB 한 장에서. 블록 아랫면 중심 = 색 덩어리 아래 1/3 의 중심."""
    import cv2
    H = np.array(json.loads(EXTERNAL_HOMOGRAPHY.read_text(encoding="utf-8"))["H_px_to_paper_cm"])
    hsv = cv2.cvtColor(cv2.cvtColor(np.asarray(rgb, dtype=np.uint8), cv2.COLOR_RGB2BGR), cv2.COLOR_BGR2HSV)
    out = {}
    for color, ranges in EXTERNAL_HSV.items():
        mask = sum(cv2.inRange(hsv, lo, hi) for lo, hi in ranges).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(mask)
        best = None
        for k in range(1, n):
            w, h, area = st[k, cv2.CC_STAT_WIDTH], st[k, cv2.CC_STAT_HEIGHT], st[k, cv2.CC_STAT_AREA]
            if not (EXTERNAL_AREA_PX[0] <= area <= EXTERNAL_AREA_PX[1]) or max(w, h) > 2.2 * min(w, h):
                continue
            ys, xs = np.nonzero(lab == k)
            low = ys >= np.percentile(ys, 66)
            g, s = cv2.perspectiveTransform(np.float32([[[xs[low].mean(), ys[low].mean()]]]), H)[0, 0]
            (lo_x, hi_x), (lo_y, hi_y) = PAPER_RANGE_CM["x"], PAPER_RANGE_CM["y"]
            near_base = np.hypot(s - 0.3, g - 0.4) < EXTERNAL_MIN_FROM_BASE_CM   # 베이스 밑 초록 테이프
            if lo_x <= s <= hi_x + 2 and lo_y <= g <= hi_y and not near_base and (best is None or area > best[0]):
                best = (area, [round(float(s), 2), round(float(g), 2)])
        out[color] = best[1] if best else None
    return out


def fill_from_external(document, rgb):
    """손목 카메라가 못 잰 색을 외부 카메라 값으로 채운다 (손목 값이 있으면 그대로 두고 비교값만 적는다)."""
    if set(document.get("errors") or {}) & {"pose", "calibration"} or rgb is None:
        return document
    ext = measure_external(rgb)
    document["external_paper_xy_cm"] = ext
    filled = []
    for color in COLORS:
        if document["paper_xy_cm"].get(color) is None and ext.get(color):
            paper = ext[color]
            document["paper_xy_cm"][color] = paper
            document["blocks"][color] = [round(paper[0] - PAPER_X_SHIFT_CM, 2), paper[1]]
            document["blocks_mat_cm"][color] = [paper[1], paper[0]]
            document["errors"].pop(color, None)
            filled.append(color)
    if filled:
        document["external_filled"] = filled
        if document.get("source") == "not_measured":
            document.update(source="auto_wrist_camera_initial_pose", estimated=True)
    return document
