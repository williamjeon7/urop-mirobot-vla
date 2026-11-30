"""W13 사본 (11/23 석환): 사람이 옆에서 보고 집기 성공 · 실패를 판단하는 놓기(--task place) 추론.

원본 server/run_policy.py (동료도 쓰는 공용 코드, 11/23 15:58 작업 트리 그대로, md5 3aaabee3) 를 복사해 아래만 바꿨다.
놓기에서 집기를 자동으로 판정해 실행을 끝내던 세 규칙을 기록(events.jsonl)만 하고 계속 가게 했다.
  1) 닫은 채 40 mm 들었는데 손가락 사이가 비어 보이면 실패로 끝냄 → held_check / missed_grasp_seen 만 적는다
     (11/23 22회: 빨강을 기울여 쥐었는데 손목 사진 아래 150줄에 4325 px 만 잡혀 기준 4500 에 못 미쳐 끊겼다)
  2) 집은 것이 보이기 전에 그리퍼를 다시 열면 실패로 끝냄 → missed_grasp_seen 만 적는다
  3) 다른 색을 들면 실패로 끝냄 → wrong_color_seen 만 적는다 (색마다 처음 한 번)
11/23 추가 (사용자 (가)): --motion-scale-after-pickup S 를 주면 집기가 확인된 다음 동작부터 위치 배율을 S 로 바꾼다.
  집은 뒤 가로 이동이 배율 2 로 한 번에 약 5 cm 씩 가서 가로 0 을 넘었다 돌아오기만 되풀이한 것을 시험한다
  (explain/학습과_추론.md 9절). 주지 않으면 원본과 같다. 바꾼 때는 events.jsonl 에 motion_scale_changed 로 남는다.
그대로 둔 것: 집기 확인(pickup_confirmed) 기록, 집은 뒤 그리퍼를 열면 16동작 뒤 끝내고 초기 자세로 돌아가기,
시간 한도 (place_infer.sh: 집기 3600 s, 전체 7200 s). 끝내는 것은 사람이 Ctrl-c 로 한다.
실행: docs/W13/place_human/place_infer.sh → run_remote.py → run_policy.sh → 이 파일.

원본 설명:
Run the trained policy (W10 wrist-only, W11 wrist + external two_view) through the D405/Mirobot bridge.

The observation mode follows --data-dir (build_summary.json `views`); two_view reads the external camera
colour profile from --data-dir/external_color_profile.json and needs a bridge started with --external-color-profile.

Without --execute this predicts one chunk and writes a G-code preview only.
--offline-smoke uses a recorded observation without connecting to hardware.
See docs/W10/README.md#doc-deploy-mirobot for the three-terminal procedure.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime
import json
import math
import re
from pathlib import Path
import sys
import time
from zoneinfo import ZoneInfo

from server.policy_runtime import CHUNK_SIZE, CosmosPolicy, PolicyConfig, REPO, W10_DATA, detect_views
from common.workspace import MIROBOT_CARTESIAN_LIMITS_MM
from server.start_pose import move, segment_mm
from server.experiment_log import (export_trial, layout_document, manifest, serializable,
                                   trial_root, write_json)

DEFAULT_REFERENCE = REPO / "Mirobot_data/W10/L01_red"


# 11/09: the server has no X/Y/Z box of its own. It only follows the limits the Windows bridge
# enforces (so a target is never refused there); the policy decides everything else.
LEGACY_BRIDGE_Z_FLOOR_MM = 66.0  # bridges installed before 11/08 report no limits
# Bridges installed 11/08-11/09 check this box but do not report it in /health.
LEGACY_BRIDGE_BOX_MM = dict(x=(145.0, 265.0), y=(-175.0, 175.0), z_max=275.0)


def reach_bounds(args):
    """(X, Y, Z) bounds as (low, high) pairs; None means unlimited."""
    x = getattr(args, "reach_x", None) or (None, None)
    y = getattr(args, "reach_y", None) or (None, None)
    return (tuple(x), tuple(y), (args.z_floor, getattr(args, "reach_z_max", None)))


def bridge_limits(client):
    """Limits the bridge will enforce, read from /health (with fallbacks for older bridges)."""
    health = getattr(client, "health", None)
    try:
        limits = (health().get("limits") if callable(health) else None)
    except (OSError, RuntimeError, ValueError):
        limits = None
    if not limits:
        return dict(z_floor=LEGACY_BRIDGE_Z_FLOOR_MM, x=None, y=None, z_max=None)
    if "x_mm" not in limits:
        return dict(z_floor=float(limits["z_floor_mm"]), **LEGACY_BRIDGE_BOX_MM,
                    radius=limits.get("max_radius_mm"), angle=limits.get("max_angle_deg"))
    return dict(z_floor=float(limits["z_floor_mm"]), x=tuple(limits["x_mm"]), y=tuple(limits["y_mm"]),
                z_max=limits.get("z_max_mm"), radius=limits.get("max_radius_mm"),
                angle=limits.get("max_angle_deg"))


def bridge_z_floor(client):
    return bridge_limits(client)["z_floor"]


REACH_MARGIN_MM = 3.0


def radius_limit(z_mm, args):
    """Horizontal radius allowed at height z: args.max_radius, or with --reach-by-height the
    measured height-dependent reach (common/workspace.reach_radius_mm), never above args.max_radius."""
    if getattr(args, "reach_by_height", False):
        from common.workspace import reach_radius_mm
        # 3 mm inside the measured edge: the table is the last pose reached at A=B=C=0, and on 11/13
        # (W11_tune/I5blue) Z 234 / radius 275.6 with A 0.9, B -0.9 was refused (E118).
        return min(args.max_radius, reach_radius_mm(z_mm) - REACH_MARGIN_MM)
    return args.max_radius


def clamp_goal(cart6, args, measured=None):
    """Bring any target inside every limit instead of stopping (never refuse a policy action).

    Position (X/Y/Z box, horizontal radius), orientation and, given `measured`, the per-move
    step are all clamped. Returns (cart6, clamped) where clamped records what was cut.
    """
    cart6 = [float(v) for v in cart6]
    clamped = {}
    for index, (axis, (lower, upper)) in enumerate(zip("XYZ", reach_bounds(args))):
        value = cart6[index]
        if lower is not None and value < lower:
            cart6[index], clamped[axis] = lower, round(value - lower, 3)
        elif upper is not None and value > upper:
            cart6[index], clamped[axis] = upper, round(value - upper, 3)
    radius, allowed = math.hypot(*cart6[:2]), radius_limit(cart6[2], args)
    if radius > allowed - 0.01:
        scale = (allowed - 0.01) / radius  # stays inside after 3-decimal rounding
        cart6[0], cart6[1] = cart6[0] * scale, cart6[1] * scale
        clamped["radius"] = round(radius - allowed, 3)
    limit = args.max_angle - 0.01
    for index, axis in enumerate("ABC", start=3):
        if abs(cart6[index]) > limit:
            clamped[axis] = round(cart6[index], 3)
            cart6[index] = math.copysign(limit, cart6[index])
    if measured is not None:
        measured = [float(v) for v in measured]
        distance = math.dist(cart6[:3], measured[:3])
        if distance > args.max_step_mm:
            fraction = args.max_step_mm / distance
            cart6[:3] = [m + (c - m) * fraction for c, m in zip(cart6[:3], measured[:3])]
            clamped["step_mm"] = round(distance, 3)
        turn = [((c - m + 180) % 360) - 180 for c, m in zip(cart6[3:], measured[3:])]
        largest = max(abs(t) for t in turn)
        if largest > args.max_step_deg:
            fraction = args.max_step_deg / largest
            cart6[3:] = [m + t * fraction for m, t in zip(measured[3:], turn)]
            clamped["step_deg"] = round(largest, 3)
    return tuple(cart6), clamped


def validate_goal(cart6, measured, args) -> dict:
    """Final check after clamp_goal: values must be finite and inside every limit."""
    cart6, measured = tuple(map(float, cart6)), tuple(map(float, measured))
    if len(cart6) != 6 or len(measured) != 6 or not all(map(math.isfinite, (*cart6, *measured))):
        raise ValueError("Target and measured Cartesian states need six finite values")
    if cart6[2] < args.z_floor - 1e-6:
        raise ValueError(f"Target Z {cart6[2]:.2f} mm below floor {args.z_floor:.2f}")
    for axis, value, (lower, upper) in zip("XYZ", cart6[:3], reach_bounds(args)):
        if (lower is not None and value < lower - 1e-6) or (upper is not None and value > upper + 1e-6):
            raise ValueError(f"Target {axis} {value:.2f} mm outside reach [{lower}, {upper}]")
    delta_mm = math.dist(cart6[:3], measured[:3])
    delta_deg = max(abs((a - b + 180) % 360 - 180) for a, b in zip(cart6[3:], measured[3:]))
    if math.hypot(*cart6[:2]) > radius_limit(cart6[2], args):
        raise ValueError(f"Target exceeds {radius_limit(cart6[2], args):.1f} mm horizontal radius at Z {cart6[2]:.1f}")
    if max(abs(v) for v in cart6[3:]) > args.max_angle:
        raise ValueError(f"Target exceeds {args.max_angle:g} degree orientation limit")
    if delta_mm > args.max_step_mm + 1e-6 or delta_deg > args.max_step_deg + 1e-6:
        raise ValueError(f"Target step too large: {delta_mm:.2f} mm, {delta_deg:.2f} deg")
    return dict(delta_mm=delta_mm, delta_deg=delta_deg)


HELD_HSV = {"red": (((0, 100, 50), (12, 255, 255)), ((168, 100, 50), (179, 255, 255))),
            "green": (((35, 70, 40), (90, 255, 255)),), "blue": (((90, 70, 40), (140, 255, 255)),),
            "yellow": (((18, 150, 100), (32, 255, 255)),)}
HELD_MIN_PX = 4500   # docs/W12/place_opt/place_rearrange.held_in_view: 쥔 초록 7459 px, 매트 위 가까운 블록 약 1100 px


def held_color(rgb):
    """손가락 사이(손목 사진 아래 150 줄)에 큰 색 덩어리가 있으면 그 색을 쥐고 있다. VisualPickupDetector 의
    26000 px 기준은 W11 집기 장면에 맞춘 것이라, 11/23 PLACE 에서 실제로 쥔 블록을 두 번 못 알아봤다 (3000 #6, #13)."""
    import cv2
    import numpy as np
    hsv = cv2.cvtColor(np.asarray(rgb, np.uint8), cv2.COLOR_RGB2HSV)[330:]
    counts = {c: int(sum((cv2.inRange(hsv, lo, hi) > 0) for lo, hi in ranges).astype(bool).sum())
              for c, ranges in HELD_HSV.items()}
    best = max(counts, key=counts.get)
    return (best if counts[best] > HELD_MIN_PX else None), counts


class OffsetClient:
    """XY 위치 보정 (11/23, MIROBOT_XY_OFFSET="dx dy" mm). 로봇에는 (명령 + 보정)을 보내고, 모델 · 변환에는
    (측정 − 보정)을 보여 준다. 그래서 정책이 보는 좌표계는 그대로이고 실제 팔만 보정만큼 옮겨진다.
    11/22 PLACE 시행에서 그리퍼를 닫은 자리가 목표보다 Y −4 ~ −9 mm 였다 (docs/W12/place_opt/RESULT 참고)."""

    def __init__(self, client, dx, dy):
        self.client, self.dx, self.dy = client, float(dx), float(dy)

    def __getattr__(self, name):
        return getattr(self.client, name)

    def observation(self):
        obs = self.client.observation()
        obs = dict(obs)
        cart = list(obs["cart6"])
        cart[0] -= self.dx
        cart[1] -= self.dy
        obs["cart6"] = cart
        return obs

    def command(self, command, *a, **k):
        m = MOVE_XY.match(command)
        if m:
            command = (f"{m.group(1)}X{float(m.group(2)) + self.dx:.3f} Y{float(m.group(3)) + self.dy:.3f}{m.group(4)}")
        return self.client.command(command, *a, **k)


import re as _re  # noqa: E402
MOVE_XY = _re.compile(r"^(G0\s+)X(-?[0-9.]+)\s+Y(-?[0-9.]+)(.*)$", _re.I)


def pose_command(cart6) -> str:
    return "G0 " + " ".join(f"{axis}{value:.3f}" for axis, value in zip("XYZABC", cart6))


def scale_motion_action(action, scale) -> tuple[float, ...]:
    """Scale the three position values (clipped to ±1); `scale` is one number or (sx, sy, sz)."""
    values = tuple(float(value) for value in action)
    scales = tuple(float(s) for s in scale) if isinstance(scale, (tuple, list)) else (float(scale),) * 3
    if len(values) != 7 or len(scales) != 3 or not all(math.isfinite(s) and s > 0 for s in scales):
        raise ValueError("A seven-value action and positive finite motion scale(s) are required")
    return tuple(max(-1.0, min(1.0, value * scales[index])) if index < 3 else value
                 for index, value in enumerate(values))


class VisualPickupDetector:
    MIN_CLOSED_FRACTION = 0.8
    MIN_LIFT_MM = 15.0
    # 11/08, from 7 reviewed pickups: blocks really held measured 32k-72k px and touched the dark
    # fingers on 1.5k-2.4k px; false confirmations (block left on the table) were 17k-21k px and
    # 84-275 px. Thresholds sit between the two groups.
    MIN_COLOR_AREA = 26000
    MIN_FINGER_CONTACT_PX = 800
    MAX_CENTER_SHIFT_PX = 40.0
    REQUIRED_STABLE_OBSERVATIONS = 3

    def __init__(self, color: str):
        self.color = color
        self.grasp_z = None
        self.previous = None
        self.stable_observations = 0

    def _clear_evidence(self):
        self.previous = None
        self.stable_observations = 0

    def update(self, rgb, cart6, closure):
        if closure < self.MIN_CLOSED_FRACTION:
            self.grasp_z = None
            self._clear_evidence()
            return None

        z = float(cart6[2])
        if self.grasp_z is None:
            self.grasp_z = z
            return None
        lift_mm = z - self.grasp_z
        if lift_mm < self.MIN_LIFT_MM:
            self._clear_evidence()
            return None

        import cv2

        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
        if self.color == "red":
            mask = (cv2.inRange(hsv, (0, 100, 50), (12, 255, 255)) |
                    cv2.inRange(hsv, (168, 100, 50), (179, 255, 255)))
        elif self.color == "green":
            mask = cv2.inRange(hsv, (35, 70, 40), (90, 255, 255))
        elif self.color == "yellow":  # W12 PLACE eval: docs/W12/yellow_eval/block_layout_yellow.py YELLOW_HSV
            mask = cv2.inRange(hsv, (18, 150, 100), (32, 255, 255))
        else:
            mask = cv2.inRange(hsv, (90, 70, 40), (140, 255, 255))
        count, labels, stats, centroids = cv2.connectedComponentsWithStats(mask, connectivity=8)
        if count <= 1:
            self._clear_evidence()
            return None
        largest = max(range(1, count), key=lambda index: stats[index, cv2.CC_STAT_AREA])
        area = int(stats[largest, cv2.CC_STAT_AREA])
        center = tuple(float(value) for value in centroids[largest])
        if area < self.MIN_COLOR_AREA:
            self._clear_evidence()
            return None
        contact = self.finger_contact(hsv, labels == largest)
        if contact < self.MIN_FINGER_CONTACT_PX:
            self._clear_evidence()  # a block lying on the table, not one between the fingers
            return None

        if self.previous is None:
            self.stable_observations = 1
        else:
            previous_area, previous_center = self.previous
            ratio = area / previous_area
            shift = math.dist(center, previous_center)
            if shift <= self.MAX_CENTER_SHIFT_PX and 0.6 <= ratio <= 1.67:
                self.stable_observations += 1
            else:
                self.stable_observations = 1
        self.previous = (area, center)
        if self.stable_observations < self.REQUIRED_STABLE_OBSERVATIONS:
            return None
        return dict(color=self.color, color_area_px=area, center_px=center, finger_contact_px=contact,
                    lifted_mm=lift_mm, stable_observations=self.stable_observations)

    @staticmethod
    def finger_contact(hsv, region):
        """Dark-grey gripper pixels within ~7 px of the colour region."""
        import cv2
        import numpy as np
        dark = cv2.inRange(hsv, (0, 0, 0), (179, 90, 70)) > 0
        ring = cv2.dilate(region.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
        return int((ring & dark).sum())


class RunLog:
    def __init__(self, directory: Path | None):
        self.started = time.monotonic()
        self.rollout_started = None
        self.observation_count = 0
        self.directory = directory
        self.file = None
        if directory is None:
            return
        directory.mkdir(parents=True, exist_ok=False)
        self.file = (directory / "events.jsonl").open("w", encoding="utf-8")

    def write(self, kind, **values):
        if self.file is None:
            return
        self.file.write(json.dumps(dict(kind=kind, time=datetime.now(ZoneInfo("Asia/Seoul")).isoformat(),
                                        t_s=time.monotonic()-self.started,
                                        rollout_t_s=(time.monotonic()-self.rollout_started
                                                     if self.rollout_started is not None else None),
                                        **serializable(values)), ensure_ascii=False, allow_nan=False) + "\n")
        self.file.flush()

    def image(self, wrist, query, prefix="wrist"):
        if self.file is None:
            return None
        import cv2
        path = self.directory / f"{prefix}_{query:04d}.png"
        ok, png = cv2.imencode(".png", cv2.cvtColor(wrist, cv2.COLOR_RGB2BGR))
        if not ok:
            raise RuntimeError("Cannot encode rollout observation")
        png.tofile(str(path))
        return path.name

    def observation(self, observation, phase, **values):
        image = self.image(observation["rgb"], self.observation_count, prefix="rgb") if "rgb" in observation else None
        self.observation_count += 1
        self.write("observation", phase=phase, image=image,
                   observation={k: v for k, v in observation.items() if k not in IMAGE_KEYS}, **values)

    def configure(self, args, config):
        if self.file is None:
            return
        root = trial_root(self.directory)
        write_json(root / "experiment.json", manifest(root, args, config))
        layout = layout_document(getattr(args, "layout_json", None))
        layout.pop("_photo_source", None)
        write_json(root / "layout.json", layout)

    def features(self, policy, query):
        if self.file is None:
            return None
        arrays = getattr(policy, "last_features", None)
        if not arrays:
            return None
        import numpy as np
        path = self.directory / f"features_{query:04d}.npz"
        np.savez_compressed(path, **arrays)
        return path.name

    def finish(self, summary):
        summary["duration_s"] = time.monotonic() - self.started
        if self.file is not None:
            try:
                write_json(self.directory / "summary.json", summary)
                export_trial(self.directory)
            finally:
                self.file.close()


def wants_recording(args, client):
    return bool(getattr(args, "record_video", False) and client)


def start_recording(args, client, summary, log, attempts=500):
    name = getattr(args, "recording_name", None)
    legacy = re.fullmatch(r"I([1-9][0-9]*)", name or "")
    for _ in range(attempts if legacy else 1):
        try:
            video = client.start_recording(name) if name else client.start_recording()
            break
        except RuntimeError as error:
            # An older Windows bridge refuses a name it already used ("File exists"); try the next one.
            if not legacy or "exist" not in str(error).lower():
                raise
            log.write("recording_name_taken", name=name)
            name = f"I{int(re.fullmatch(r'I([0-9]+)', name)[1]) + 1}"
    else:
        raise RuntimeError("No free Windows recording name found")
    summary["recording_name"] = name
    summary["video"] = video
    log.write("recording_started", video=video)
    print(f"Recording started: {video['path']}", flush=True)


def offline_observation(path, index, frame):
    import h5py
    import numpy as np
    from common.rotation import quat_xyzw_to_wxyz
    with h5py.File(path, "r") as source:
        demo = source["data/demo_0"]
        if not 0 <= index < len(demo["actions"]):
            raise ValueError("--sample-index outside the recorded episode")
        state = np.asarray(demo["robot_states"][index], dtype=np.float32)
        wrist = demo["obs/eye_in_hand_rgb"][index]
        external = demo["obs/agentview_rgb"][index] if demo.attrs.get("observation_mode") == "two_view" else None
    xyz, abc = frame.to_mirobot(state[2:5], quat_xyzw_to_wxyz(state[5:9]))
    observation = dict(cart6=list((*xyz, *abc)), closure=0.0, state="Idle")
    if external is not None:
        observation["external_input"] = external  # already the training 256x256 external image
    return observation, wrist, state


IMAGE_KEYS = ("rgb", "external_rgb", "external_input")  # arrays: never written to JSON logs


def check_camera(camera, profile, name="Bridge camera"):
    if (camera.get("serial") != profile["camera_serial"] or
            any(camera.get(key) != profile[key] for key in ("width", "height", "fps"))):
        raise RuntimeError(f"{name} identity/resolution/fps differs from the training colour profile")
    locked = camera.get("locked_camera_options", {})
    for key, value in profile["camera_options"].items():
        actual = locked.get(key)
        if not isinstance(actual, (int, float)) or not math.isfinite(actual) or abs(actual-value) > max(1, abs(value)*.001):
            raise RuntimeError(f"{name} setting {key} differs from the training colour profile")


def live_input(observation, frame, profile, rotate, external_profile=None):
    """Check the bridge frame(s) and return (wrist image, proprio). two_view also stores the preprocessed
    external image in observation["external_input"], taken from the same observation as the wrist image."""
    from tools.policy_obs import wrist_from_rgb
    check_camera(observation.get("camera", {}), profile)
    if external_profile is not None:
        if "external_rgb" not in observation:
            raise RuntimeError("two_view policy needs an external camera frame; start robot.policy_bridge with --external-color-profile")
        check_camera(observation.get("external", {}).get("camera", {}), external_profile, "External camera")
    if str(observation["state"]).lower() != "idle":
        raise RuntimeError(f"Robot must be Idle, got {observation['state']!r}")
    wrist = wrist_from_rgb(observation["rgb"], profile, rotate)
    if external_profile is not None:
        from tools.policy_obs import external_from_rgb
        observation["external_input"] = external_from_rgb(observation["external_rgb"], external_profile)
    return wrist, frame.proprio(observation["cart6"], observation["closure"])


def run(args):
    from docs.W9.d405.color_calibration import load_profile
    from server.follow_translator import FollowTranslator
    from tools.policy_obs import MirobotFrame

    instruction = (f"put the {args.color} block in the center of the table" if getattr(args, "task", "pick") == "place"
                   else f"pick up the {args.color} block on the table")
    frame = MirobotFrame.from_files(args.reference / "reference.jsonl", args.reference / "source.gcode")
    profile = load_profile(args.reference / "color_profile.json")
    views = detect_views(args.data_dir)
    external_profile = load_profile(args.data_dir / "external_color_profile.json") if views == "two_view" else None
    config = PolicyConfig(checkpoint=args.checkpoint, statistics=args.data_dir / "dataset_statistics.json", views=views,
                          t5_embeddings=args.data_dir / "t5_embeddings.pkl", denoising_steps=args.denoising_steps,
                          seed=getattr(args, "seed", 1),
                          capture_features=not getattr(args, "no_save", False))
    client = None
    if args.offline_smoke:
        episode = getattr(args, "offline_episode", None) or ("T1" if views == "two_view" else "L01")
        files = sorted((args.data_dir / "mirobot_real").glob(f"MIROBOT_{episode}_{args.color}_*.hdf5"))
        if len(files) != 1:
            raise ValueError(f"Expected exactly one {episode} HDF5 for --color in --data-dir")
        observation, wrist, state = offline_observation(files[0], args.sample_index, frame)
    else:
        from server.policy_client import PolicyClient
        client = PolicyClient(args.bridge_url, timeout_s=args.timeout)
        import os
        offset = os.environ.get("MIROBOT_XY_OFFSET", "").split()
        if len(offset) == 2 and any(float(v) for v in offset):
            client = OffsetClient(client, *offset)
            print(f"XY offset correction: dx {offset[0]} mm, dy {offset[1]} mm (robot = policy + offset)")
        observation = client.observation()
        wrist, state = live_input(observation, frame, profile, args.rotate, external_profile)
        if args.bridge_check:
            print(json.dumps({k: v for k, v in observation.items() if k not in IMAGE_KEYS}, indent=2, ensure_ascii=False))
            print("Bridge, latest RGB, Cartesian state and preprocessing: OK (no commands sent)")
            return
        if args.execute and not observation.get("execute_enabled"):
            raise RuntimeError("Bridge is read-only; restart robot.policy_bridge with --execute")

    stamp = datetime.now(ZoneInfo("Asia/Seoul")).strftime("%Y%m%d_%H%M%S_%f")
    mode = "execute" if args.execute else "offline_smoke" if args.offline_smoke else "preview"
    directory = args.log_dir or REPO / "cosmos-policy/W10/evaluations/real" / f"{stamp}_{args.color}_{mode}"
    log = RunLog(None if getattr(args, "no_save", False) else directory)
    translator = None
    summary = dict(status="running", mode=mode, instruction=instruction, steps=0, queries=0,
                   checkpoint=str(config.checkpoint), directory=str(directory))
    print(f"Run log: {directory}")
    live = None
    if client is not None and getattr(args, "live_view_port", 0):
        from server.live_view import attach

        def describe(observation):
            cart = observation.get("cart6") or [float("nan")] * 3
            return (f"{args.color} | query {summary['queries']} step {summary['steps']} | "
                    f"{summary.get('stage', '')} | X {cart[0]:.0f} Y {cart[1]:.0f} Z {cart[2]:.0f} mm")
        live = attach(client, args.live_view_port, describe, log=lambda text: print(text, flush=True))
    recording_requested = False
    until_pickup = getattr(args, "until_pickup", False)
    # Watch every colour: lifting a block of another colour ends the run as a failure.
    place = getattr(args, "task", "pick") == "place"
    # PLACE (W12): watch the pickup the same way but keep going; stop a few steps after the target is released.
    pickup_detectors = ({c: VisualPickupDetector(c) for c in ("red", "green", "blue") + (("yellow",) if place else ())}
                        if until_pickup or place else None)
    release_step = None
    closed_once = False
    missed_grasp = False
    pickup_confirmed = False
    wrong_pickup = None
    wrong_seen = set()  # W13: 다른 색을 든 것이 보이면 색마다 한 번만 적고 계속 간다
    reopened_seen = False  # W13: 집기 확인 전에 다시 연 것도 한 번만 적는다
    held_checked = False  # W13: 40 mm 들었을 때 손가락 사이 검사는 한 번만 (원본은 missed_grasp 로 막고 끝냈다)
    segment = None
    pickup_deadline = None
    rollout_started = None
    try:
        log.configure(args, config)
        log.observation(observation, "initial", query=0, step=0)
        log.write("configuration", args={k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()},
                  instruction=instruction, policy={k: str(v) if isinstance(v, Path) else v for k, v in asdict(config).items()},
                  mapping=frame.settings)
        summary["stage"] = "model_loading"
        policy = CosmosPolicy(config)
        log.write("model_loaded", **policy.load_report)
        translator = FollowTranslator(frame)
        # Get a fresh observation after model initialization; it can take minutes.
        if client:
            observation = client.observation()
            wrist, state = live_input(observation, frame, profile, args.rotate, external_profile)
        log.observation(observation, "ready", query=0, step=0)
        summary["stage"] = "translator_initialization"
        log.write("translator_initialized", **translator.initialize(observation["cart6"], observation["closure"]))
        if args.execute:
            for setup in ("G90", "M20"):
                log.write("command_ack", command=setup, result=client.command(setup), step=0, query=0)
        limits = bridge_limits(client) if client is not None else dict(z_floor=LEGACY_BRIDGE_Z_FLOOR_MM)
        if getattr(args, "z_floor", None) is None:
            args.z_floor = limits["z_floor"]
        args.reach_x, args.reach_y, args.reach_z_max = limits.get("x"), limits.get("y"), limits.get("z_max")
        if limits.get("radius"):
            args.max_radius = min(args.max_radius, float(limits["radius"]))
        if limits.get("angle"):
            args.max_angle = min(args.max_angle, float(limits["angle"]))
        log.write("limits", z_floor=args.z_floor, reach=reach_bounds(args), max_radius=args.max_radius,
                  max_angle=args.max_angle, max_step_mm=args.max_step_mm, max_step_deg=args.max_step_deg)
        if args.execute:
            segment = segment_mm(client)
            log.write("move_segmentation", max_segment_mm=segment)
        rollout_started = time.monotonic()
        log.rollout_started = rollout_started
        if until_pickup:
            pickup_deadline = time.monotonic() + args.pickup_timeout
        previous_s = observation.get("gripper_s")
        while until_pickup or summary["steps"] < args.max_steps:
            summary["stage"] = "observation"
            if pickup_deadline is not None and time.monotonic() >= pickup_deadline:
                raise TimeoutError("Visual pickup was not confirmed before --pickup-timeout")
            if client and summary["queries"]:
                observation = client.observation()
                wrist, state = live_input(observation, frame, profile, args.rotate, external_profile)
            log.observation(observation, "query", query=summary["queries"], step=summary["steps"])
            gap = translator.gap(observation["cart6"])
            # Off by default (inf): clamping makes the real arm lag the virtual one on purpose.
            if gap["position_mm"] > args.max_drift_mm or gap["rotation_deg"] > getattr(args, "max_drift_deg", math.inf):
                raise RuntimeError(f"Measured/virtual tracking gap exceeds limit: {gap}")
            if not args.execute and not recording_requested and wants_recording(args, client):
                recording_requested = True  # set first so a lost start reply still triggers a stop
                start_recording(args, client, summary, log)
            summary["stage"] = "policy_inference"
            external = observation.get("external_input") if views == "two_view" else None
            actions = (policy.predict(wrist, state, instruction, external_rgb=external) if external is not None
                       else policy.predict(wrist, state, instruction))
            log.write("prediction", query=summary["queries"], image=log.image(wrist, summary["queries"]),
                      external_image=log.image(external, summary["queries"], prefix="external") if external is not None else None,
                      cart6=list(map(float, observation["cart6"])), proprio=list(map(float, state)),
                      seconds=policy.last_inference_seconds, actions=actions.tolist(), virtual_gap=gap,
                      features=log.features(policy, summary["queries"]),
                      feature_metadata=getattr(policy, "feature_metadata", {"status": "unavailable"}))
            print(f"Query {summary['queries']}: {policy.last_inference_seconds:.2f} s, actions {actions.shape}")
            summary["queries"] += 1
            count = args.open_loop_steps if until_pickup else min(
                args.open_loop_steps if args.execute else CHUNK_SIZE,
                args.max_steps - summary["steps"])
            measured = list(observation["cart6"])
            for action in actions[:count]:
                if args.execute:
                    summary["stage"] = "pre_command_observation"
                    current = client.observation()
                    log.observation(current, "before_command", query=summary["queries"]-1, step=summary["steps"])
                    live_input(current, frame, profile, args.rotate, external_profile)
                    # A robot moved during inference invalidates that observation.
                    if math.dist(current["cart6"][:3], measured[:3]) > args.max_state_change_mm:
                        raise RuntimeError("Robot changed position during inference or between commands")
                    angle_change = max(abs((a-b+180) % 360-180) for a, b in zip(current["cart6"][3:], measured[3:]))
                    if angle_change > args.max_step_deg:
                        raise RuntimeError("Robot changed orientation during inference or between commands")
                    measured = current["cart6"]
                scale = getattr(args, "motion_scale_xyz", None) or args.motion_scale
                after = getattr(args, "motion_scale_after_pickup", None)
                if place and after is not None and "pickup" in summary:
                    # W13 (사용자 11/23 (가)): 집기가 확인된 다음 동작부터 배율을 바꾼다
                    if not summary.get("motion_scale_after_pickup_step"):
                        summary["motion_scale_after_pickup_step"] = summary["steps"]
                        log.write("motion_scale_changed", step=summary["steps"], before=scale, after=after)
                        print(f"Pickup confirmed: motion scale {scale} -> {after} from step {summary['steps']}")
                    scale = after
                motion_action = scale_motion_action(action, scale)
                target = translator.target(motion_action)
                summary["stage"] = "target_validation"
                goal, clamped = clamp_goal(target.cart6, args, measured)
                if clamped:
                    summary["clamped_steps"] = summary.get("clamped_steps", 0) + 1
                try:
                    delta = validate_goal(goal, measured, args)
                except ValueError as error:
                    log.write("target_rejected", step=summary["steps"], target=list(target.cart6),
                              clamped_target=list(goal), reason=str(error))
                    raise
                command = pose_command(goal)
                print(f"{'send' if args.execute else 'preview'}: {command} ; M4 S{target.gripper_s:g}")
                log.write("target", step=summary["steps"], cart6=list(goal), policy_cart6=list(target.cart6),
                          clamped=clamped, virtual_cart6=list(target.virtual_cart6), command=command,
                          gripper_s=target.gripper_s,
                          motion_scale=list(scale) if isinstance(scale, (list, tuple)) else scale,
                          query=summary["queries"]-1, policy_action=list(map(float, action)),
                          applied_action=list(motion_action), executed=args.execute, **delta)
                if pickup_deadline is not None and time.monotonic() >= pickup_deadline:
                    raise TimeoutError("Visual pickup was not confirmed before --pickup-timeout")
                if args.execute:
                    if not recording_requested and wants_recording(args, client):
                        # Homing, initial pose and model loading are over: record from the first policy motion.
                        recording_requested = True  # set first so a lost start reply still triggers a stop
                        start_recording(args, client, summary, log)
                    summary["stage"] = "robot_command"
                    step_no, query_no = summary["steps"], summary["queries"]-1
                    # Old bridges may refuse a single move longer than 2 mm (see server/start_pose.py):
                    # send it in short segments and wait on this side until the arm has stopped.
                    move(client, measured, goal, segment, sleep=time.sleep,
                         on_command=lambda c, r: log.write("command_ack", command=c, result=r,
                                                           step=step_no, query=query_no))
                    if previous_s != target.gripper_s:
                        result = client.command(f"M4 S{target.gripper_s:g}")
                        log.write("command_ack", command=f"M4 S{target.gripper_s:g}", result=result,
                                  step=summary["steps"], query=summary["queries"]-1)
                        previous_s = target.gripper_s
                    # The bridge waits for Idle; observation verifies arrival.
                    settled = client.observation()
                    log.observation(settled, "after_command", query=summary["queries"]-1, step=summary["steps"])
                    live_input(settled, frame, profile, args.rotate, external_profile)
                    error_mm = math.dist(settled["cart6"][:3], goal[:3])
                    error_deg = max(abs((a-b+180) % 360-180) for a, b in zip(settled["cart6"][3:], goal[3:]))
                    log.write("arrival_check", step=summary["steps"], query=summary["queries"]-1,
                              error_mm=error_mm, error_deg=error_deg, cart6=settled["cart6"],
                              target=list(goal))
                    if error_mm > args.arrival_tolerance_mm or error_deg > args.arrival_tolerance_deg:
                        raise RuntimeError(f"Robot did not reach target: {error_mm:.2f} mm / {error_deg:.2f} deg")
                    measured = settled["cart6"]
                    found = ({c: d.update(settled["rgb"], settled["cart6"], settled["closure"])
                              for c, d in pickup_detectors.items()} if pickup_detectors else {})
                    pickup = found.get(args.color)
                    if pickup is None:
                        wrong_pickup = next((v for c, v in found.items() if c != args.color and v), None)
                else:
                    measured = list(goal)
                    pickup = None
                translator.advance(motion_action)
                summary["steps"] += 1
                if args.execute:
                    time.sleep(args.step_interval)
                if place and pickup is not None:
                    if "pickup" not in summary:
                        summary["pickup"] = pickup
                        log.write("pickup_confirmed", step=summary["steps"], **pickup)
                        print(f"Pickup visually confirmed after {summary['steps']} actions (place: continuing)")
                    pickup = None
                if place and target.gripper_s >= 50:
                    if not closed_once:
                        summary["close_z"] = float(measured[2])
                    closed_once = True
                if (place and args.execute and closed_once and "pickup" not in summary and not held_checked
                        and float(measured[2]) > summary.get("close_z", 1e9) + 40.0):
                    # 닫은 채 40 mm 들었으면 손가락 사이를 직접 본다 (11/23 고침: 감지기만 믿고 끊어 진짜 집기 2회를 실패로 셌다)
                    held_checked = True
                    color, counts = held_color(settled["rgb"])
                    log.write("held_check", step=summary["steps"], color=color, counts=counts)
                    if color == args.color:
                        summary["pickup"] = dict(color=color, method="held_check", counts=counts)
                        log.write("pickup_confirmed", step=summary["steps"], **summary["pickup"])
                        print(f"Held {color} confirmed from the wrist image after {summary['steps']} actions (place: continuing)")
                    elif color is not None:
                        wrong_pickup = dict(color=color, method="held_check", counts=counts)
                    else:
                        # W13: 끝내지 않는다 (missed_grasp 를 세우지 않는다). 판단은 옆의 사람이 한다.
                        summary["missed_grasp_seen_step"] = summary["steps"]
                        log.write("missed_grasp_seen", step=summary["steps"], reason="lifted_40mm_nothing_between_fingers")
                        print(f"Lifted 40 mm after closing, wrist check saw nothing between the fingers at step "
                              f"{summary['steps']}: continuing (person judges)")
                if (place and closed_once and "pickup" not in summary and target.gripper_s < 50
                        and not reopened_seen):
                    # W13: 원본은 여기서 실패로 끝냈다 (사용자 11/22 규칙). 적기만 하고 계속 간다.
                    reopened_seen = True
                    summary["reopened_before_pickup_step"] = summary["steps"]
                    log.write("missed_grasp_seen", step=summary["steps"], reason="reopened_before_pickup")
                    print(f"Gripper reopened before a visual pickup at step {summary['steps']}: continuing (person judges)")
                if place and "pickup" in summary and release_step is None and target.gripper_s < 50:
                    release_step = summary["steps"]
                    summary["release_step"] = release_step
                    log.write("released", step=release_step)
                    print(f"Gripper opened after pickup at step {release_step}")
                if place and release_step is not None and summary["steps"] - release_step >= args.after_release_steps:
                    break
                if pickup is not None:
                    summary["pickup"] = pickup
                    log.write("pickup_confirmed", step=summary["steps"], **pickup)
                    print(f"Pickup visually confirmed after {summary['steps']} actions")
                    pickup_confirmed = True
                    break
                if place and wrong_pickup is not None:
                    # W13: 원본은 다른 색을 들면 실패로 끝냈다. 색마다 처음 한 번 적기만 하고 계속 간다.
                    if wrong_pickup["color"] not in wrong_seen:
                        wrong_seen.add(wrong_pickup["color"])
                        summary.setdefault("wrong_color_seen", []).append(dict(step=summary["steps"], **wrong_pickup))
                        log.write("wrong_color_seen", step=summary["steps"], requested=args.color, **wrong_pickup)
                        print(f"Wrong colour seen lifted ({wrong_pickup['color']}, requested {args.color}) "
                              f"after {summary['steps']} actions: continuing (person judges)")
                    wrong_pickup = None
                if wrong_pickup is not None:
                    summary["wrong_pickup"] = wrong_pickup
                    log.write("wrong_color_pickup", step=summary["steps"], requested=args.color, **wrong_pickup)
                    print(f"Wrong colour lifted ({wrong_pickup['color']}, requested {args.color}) "
                          f"after {summary['steps']} actions: stopping as failure")
                    break
            if pickup_confirmed or wrong_pickup is not None:
                break
            if place and release_step is not None and summary["steps"] - release_step >= args.after_release_steps:
                break
            if missed_grasp:
                break
            if place and rollout_started is not None:
                # 시간 제한 (W12 PLACE, Mirobot_data/W11/TUNING.md: 성공한 집기 155–217 s, 제한 = 성공 시간 × 1.3)
                elapsed = time.monotonic() - rollout_started
                # 블록 높이까지 내려와 있거나(Z < 110 mm, 닫는 높이 70.72) 그리퍼를 닫은 뒤면 집는 중이다:
                # 집을 수 있는지 볼 수 있게 집기 제한을 최대 90 s 늦춘다 (사용자 11/22)
                near = float(measured[2]) < 110.0 or closed_once
                pick_limit = args.place_pick_timeout + (90.0 if near else 0.0)
                if "pickup" not in summary and elapsed > pick_limit:
                    summary["timeout"] = "no_pick"
                    print(f"No visual pickup within {pick_limit:.0f} s: stopping as failure")
                    break
                if elapsed > args.place_total_timeout:
                    summary["timeout"] = "no_place"
                    print(f"Not placed within {args.place_total_timeout:.0f} s: stopping as failure")
                    break
            if not args.execute:
                break  # preview never pretends the real robot followed the commands
        summary["status"] = ("pickup_confirmed" if pickup_confirmed else
                             "wrong_color_pickup" if wrong_pickup is not None else
                             "released" if release_step is not None else
                             "missed_grasp" if missed_grasp else
                             f"timeout_{summary['timeout']}" if summary.get("timeout") else "completed")
        summary["termination_reason"] = ("visual_pickup_heuristic" if pickup_confirmed else
                                         "wrong_color_pickup" if wrong_pickup is not None else
                                         "released_after_pickup" if release_step is not None else
                                         "missed_first_grasp" if missed_grasp else "step_limit")
        print(f"Completed {summary['steps']} steps ({summary['status']}); log: {directory}")
    except BaseException as error:
        summary.update(status="interrupted" if isinstance(error, KeyboardInterrupt) else "failed", error=str(error))
        summary["termination_reason"] = ("operator_interrupt" if isinstance(error, KeyboardInterrupt)
                                         else "timeout" if isinstance(error, TimeoutError) else summary.get("stage"))
        summary["error_type"] = type(error).__name__
        log.write("stopped", **summary)
        raise
    finally:
        video_error = None
        try:
            if recording_requested:
                try:
                    video = client.stop_recording()
                    summary["video"] = video
                    log.write("recording_stopped", video=video)
                    if not video["frames"]:
                        raise RuntimeError("The camera did not record any video frames")
                    print(f"Recording saved: {video['path']} ({video['frames']} frames)", flush=True)
                except (OSError, RuntimeError, ValueError) as error:
                    summary["video_error"] = str(error)
                    print(f"Recording stop failed: {error}", file=sys.stderr)
                    if summary["status"] == "completed":
                        summary["status"] = "failed"
                        video_error = RuntimeError(f"Video could not be finalized: {error}")
        finally:
            summary["rollout_duration_s"] = time.monotonic() - rollout_started if rollout_started is not None else None
            if client is not None:
                summary["stale_observation_retries"] = getattr(client, "stale_retries", 0)
                summary["command_retries"] = getattr(client, "command_retries", 0)
            try:
                if translator is not None:
                    translator.close()
            finally:
                log.finish(summary)
                if live is not None:
                    live.close()
        if video_error is not None:
            raise video_error


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--color", choices=("red", "green", "blue"), default="red")
    p.add_argument("--task", choices=("pick", "place"), default="pick",
                   help="Instruction wording: pick = 'pick up the <color> block on the table' (W10-W12), "
                        "place = 'put the <color> block in the center of the table' (W12 PLACE)")
    p.add_argument("--bridge-url", default="http://127.0.0.1:8891")
    p.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE)
    p.add_argument("--checkpoint", type=Path, default=PolicyConfig().checkpoint)
    p.add_argument("--data-dir", type=Path, default=W10_DATA,
                   help="Training data folder: statistics, T5, observation mode (W11: data/hdf5_w11 → two_view)")
    p.add_argument("--offline-episode", help="--offline-smoke episode id (default L01 for wrist_only, T1 for two_view)")
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--execute", action="store_true", help="Send validated commands to the armed bridge")
    modes.add_argument("--offline-smoke", action="store_true", help="Infer one recorded observation and preview actions")
    modes.add_argument("--bridge-check", action="store_true", help="Check live observation only, without loading the model")
    stop = p.add_mutually_exclusive_group()
    stop.add_argument("--max-steps", type=int, default=4)
    stop.add_argument("--until-pickup", action="store_true", help="Continue until visual pickup confirmation")
    p.add_argument("--pickup-timeout", type=float, default=600.0,
                   help="Safety timeout in seconds for --until-pickup")
    p.add_argument("--place-pick-timeout", type=float, default=300.0,
                   help="--task place: stop as failure when no visual pickup within this many seconds")
    p.add_argument("--place-total-timeout", type=float, default=480.0,
                   help="--task place: stop as failure when the whole pick and place takes longer than this")
    p.add_argument("--after-release-steps", type=int, default=16,
                   help="--task place: stop this many actions after the gripper opens following a visual pickup")
    p.add_argument("--seed", type=int, default=1, help="Sampling seed passed to Cosmos get_action (PolicyConfig.seed)")
    p.add_argument("--open-loop-steps", type=int, default=1, help="Actions to execute before observing/predicting again (1..16)")
    p.add_argument("--motion-scale", type=float, default=1.0,
                   help="Scale XYZ action deltas before applying the same action to the virtual translator")
    p.add_argument("--motion-scale-xyz", type=float, nargs=3, metavar=("SX", "SY", "SZ"),
                   help="Per-axis version of --motion-scale (overrides it)")
    p.add_argument("--motion-scale-after-pickup", type=float, default=None,
                   help="W13: --task place 에서 집기가 확인된 다음 동작부터 쓸 위치 배율 (생략하면 바꾸지 않음)")
    p.add_argument("--sample-index", type=int, default=0)
    p.add_argument("--denoising-steps", type=int, default=5)
    p.add_argument("--rotate", type=int, choices=(0, 90, 180, 270), default=0)
    p.add_argument("--timeout", type=float, default=40.0)
    p.add_argument("--step-interval", type=float, default=0.05)
    p.add_argument("--z-floor", type=float, default=None,
                   help="Lowest flange Z (mm). Default: the floor the Windows bridge reports, else 66")
    p.add_argument("--max-radius", type=float, default=280.0)
    p.add_argument("--reach-by-height", action="store_true",
                   help="Clamp the horizontal radius to the measured reach at the target height "
                        "(docs/W11/README.md#doc-reach-limit) instead of one radius; use with a --full-reach bridge")
    p.add_argument("--limit-margin-mm", type=float, default=math.inf,
                   help="(kept for old commands; targets are always clamped inside the limits)")
    p.add_argument("--max-angle", type=float, default=30.0)
    p.add_argument("--max-step-mm", type=float, default=10.0)
    p.add_argument("--max-step-deg", type=float, default=5.0)
    p.add_argument("--max-drift-mm", type=float, default=math.inf,
                   help="Stop when real and virtual arm differ by more than this (default: never)")
    p.add_argument("--max-drift-deg", type=float, default=math.inf)
    p.add_argument("--max-state-change-mm", type=float, default=2.0)
    p.add_argument("--arrival-tolerance-mm", type=float, default=2.0)
    p.add_argument("--arrival-tolerance-deg", type=float, default=1.0)
    p.add_argument("--log-dir", type=Path)
    p.add_argument("--record-video", action="store_true", help="Record live RGB from the first policy motion (first inference in preview) to the end of the run")
    p.add_argument("--recording-name", help="Remote bridge recording name, e.g. I1")
    p.add_argument("--layout-json", type=Path, help="Initial block layout in the dataset paper coordinate frame (cm)")
    p.add_argument("--no-save", action="store_true", help="One-off check without experiment files or video")
    p.add_argument("--live-view-port", type=int, default=8893,
                   help="Browser view of the observations this run receives (0 turns it off)")
    a = p.parse_args()
    if a.no_save:
        a.record_video = False
    if a.record_video and a.offline_smoke:
        p.error("--record-video needs a live camera bridge; it cannot be combined with --offline-smoke")
    if a.until_pickup:
        a.max_steps = None
        if not a.execute:
            p.error("--until-pickup requires --execute")
    if ((a.max_steps is not None and a.max_steps < 1) or
            not 1 <= a.open_loop_steps <= CHUNK_SIZE or a.denoising_steps < 1):
        p.error("Positive --max-steps/--denoising-steps and --open-loop-steps 1..16 required")
    for key in ("timeout", "max_radius", "max_angle", "max_step_mm", "max_step_deg",
                "max_state_change_mm", "arrival_tolerance_mm", "arrival_tolerance_deg"):
        if not math.isfinite(getattr(a, key)) or getattr(a, key) <= 0:
            p.error(f"--{key.replace('_', '-')} must be finite and positive")
    if (a.z_floor is not None and not math.isfinite(a.z_floor)) or not math.isfinite(a.step_interval) or a.step_interval < 0:
        p.error("Finite --z-floor and nonnegative --step-interval required")
    for key in ("max_drift_mm", "max_drift_deg"):
        if math.isnan(getattr(a, key)) or getattr(a, key) <= 0:
            p.error(f"--{key.replace('_', '-')} must be positive (inf disables it)")
    if not math.isfinite(a.pickup_timeout) or a.pickup_timeout <= 0:
        p.error("--pickup-timeout must be finite and positive")
    if a.motion_scale_xyz is not None and not all(math.isfinite(s) and s > 0 for s in a.motion_scale_xyz):
        p.error("--motion-scale-xyz values must be finite and positive")
    if not math.isfinite(a.motion_scale) or a.motion_scale <= 0:
        p.error("--motion-scale must be finite and positive")
    if a.motion_scale_after_pickup is not None and (not math.isfinite(a.motion_scale_after_pickup)
                                                    or a.motion_scale_after_pickup <= 0):
        p.error("--motion-scale-after-pickup must be finite and positive")
    for key in ("reference", "checkpoint", "data_dir", "log_dir", "layout_json"):
        value = getattr(a, key)
        if value is not None:
            setattr(a, key, value.absolute())
    try:
        run(a)
    except KeyboardInterrupt:
        p.exit(130, "Interrupted; no further commands will be sent.\n")
    except (OSError, ValueError, RuntimeError) as error:
        p.exit(1, f"Policy stopped: {error}\n")


if __name__ == "__main__":
    main()
