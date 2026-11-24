"""W11 두 카메라(two_view) 실행 경로 — 연결 프로그램의 외부 사진, 서버 수신, 실행기 전처리, 관측 모드 (docs/W11/README.md#doc-motion-scale 4절)."""
import base64
import importlib.util
import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from robot.policy_bridge import PolicyBridge, RobotIO, make_handler
from server.policy_client import PolicyClient
from server.policy_runtime import TWO_VIEW_OPTS, VIEW_OPTS, detect_views
from tests.test_policy_bridge import FakeSerial

REPO = Path(__file__).resolve().parents[1]
HAVE_CV = bool(importlib.util.find_spec("cv2") and importlib.util.find_spec("numpy"))


class TestViews(unittest.TestCase):
    def test_detect_views_from_build_summary(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            self.assertEqual(detect_views(root), "wrist_only")  # W10 folders have no build_summary.json
            (root / "build_summary.json").write_text(json.dumps({"views": "two_view"}))
            self.assertEqual(detect_views(root), "two_view")
            (root / "build_summary.json").write_text(json.dumps({"views": "three_view"}))
            with self.assertRaises(ValueError):
                detect_views(root)

    def test_two_view_options_match_training(self):
        # docs/W9/d405/train.py: two_view → state_t 9, 4 conditional frames, 33 frames
        self.assertEqual(VIEW_OPTS["two_view"], TWO_VIEW_OPTS)
        self.assertIn("model.config.state_t=9", TWO_VIEW_OPTS)
        self.assertIn("model.config.tokenizer.chunk_duration=33", TWO_VIEW_OPTS)

    @unittest.skipUnless((REPO / "data/hdf5_w11/build_summary.json").is_file(), "W11 dataset summary absent")
    def test_w11_dataset_is_two_view(self):
        self.assertEqual(detect_views(REPO / "data/hdf5_w11"), "two_view")


def png_camera(rgb, serial, age=.001, skew=-.001):
    import cv2
    _, png = cv2.imencode(".png", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))

    class Camera:
        error = ""
        video_dir = None
        metadata = {"serial": serial, "width": rgb.shape[1], "height": rgb.shape[0], "fps": 30,
                    "encoding": "png", "color_order": "RGB", "preprocessing": "none"}

        def snapshot(self, timestamp, *args):
            return {"image_rgb_png_base64": base64.b64encode(png.tobytes()).decode(), "camera": dict(self.metadata),
                    "frame_age_s": age, "frame_state_skew_s": skew}
    return Camera()


@unittest.skipUnless(HAVE_CV, "OpenCV/numpy required for PNG round trip")
class TestExternalCameraHTTP(unittest.TestCase):
    def serve(self, bridge):
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(bridge))
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .01}, daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), thread.join(timeout=2)))
        return PolicyClient(f"http://127.0.0.1:{server.server_port}")

    def test_external_frame_round_trip(self):
        import numpy as np
        wrist = np.array([[[250, 15, 5], [10, 240, 20]], [[1, 2, 230], [6, 7, 8]]], dtype=np.uint8)
        external = wrist[::-1].copy()
        client = self.serve(PolicyBridge(RobotIO(FakeSerial()), png_camera(wrist, "wrist"),
                                         external=png_camera(external, "ext")))
        health = client.health()
        self.assertEqual(health["external_camera"]["serial"], "ext")
        obs = client.observation()
        np.testing.assert_array_equal(obs["rgb"], wrist)
        np.testing.assert_array_equal(obs["external_rgb"], external)
        self.assertEqual(obs["external"]["camera"]["serial"], "ext")
        self.assertNotIn("image_rgb_png_base64", obs["external"])

    def test_wrist_only_bridge_sends_no_external(self):
        import numpy as np
        wrist = np.zeros((2, 2, 3), np.uint8)
        client = self.serve(PolicyBridge(RobotIO(FakeSerial()), png_camera(wrist, "wrist")))
        self.assertIsNone(client.health()["external_camera"])
        self.assertNotIn("external_rgb", client.observation())

    def test_stale_external_frame_is_rejected(self):
        import numpy as np
        wrist = np.zeros((2, 2, 3), np.uint8)
        client = self.serve(PolicyBridge(RobotIO(FakeSerial()), png_camera(wrist, "wrist"),
                                         external=png_camera(wrist, "ext", skew=.5)))
        with self.assertRaisesRegex(RuntimeError, "External camera observation is stale"):
            client._observation_once()


class TestLiveInput(unittest.TestCase):
    PROFILE = {"camera_serial": "wrist", "width": 640, "height": 480, "fps": 30, "camera_options": {"exposure": 100}}
    EXTERNAL = {"camera_serial": "ext", "width": 640, "height": 480, "fps": 30, "camera_options": {"exposure": 50}}

    def observation(self, external=True):
        obs = {"camera": {"serial": "wrist", "width": 640, "height": 480, "fps": 30,
                          "locked_camera_options": {"exposure": 100}},
               "state": "Idle", "rgb": "raw_wrist", "cart6": [0] * 6, "closure": 0}
        if external:
            obs["external"] = {"camera": {"serial": "ext", "width": 640, "height": 480, "fps": 30,
                                          "locked_camera_options": {"exposure": 50}}}
            obs["external_rgb"] = "raw_external"
        return obs

    def live_input(self, obs, external_profile):
        from server import run_policy
        fake = SimpleNamespace(wrist_from_rgb=lambda rgb, profile, rotate: f"wrist({rgb})",
                               external_from_rgb=lambda rgb, profile: f"external({rgb},{profile['camera_serial']})")
        frame = SimpleNamespace(proprio=lambda cart6, closure: "proprio")
        with patch.dict("sys.modules", {"tools.policy_obs": fake}):
            return run_policy.live_input(obs, frame, self.PROFILE, 0, external_profile)

    def test_two_view_stores_external_from_same_observation(self):
        obs = self.observation()
        self.assertEqual(self.live_input(obs, self.EXTERNAL), ("wrist(raw_wrist)", "proprio"))
        self.assertEqual(obs["external_input"], "external(raw_external,ext)")

    def test_two_view_without_external_frame_stops(self):
        with self.assertRaisesRegex(RuntimeError, "external-color-profile"):
            self.live_input(self.observation(external=False), self.EXTERNAL)

    def test_wrong_external_camera_stops(self):
        obs = self.observation()
        obs["external"]["camera"]["serial"] = "other"
        with self.assertRaisesRegex(RuntimeError, "External camera identity"):
            self.live_input(obs, self.EXTERNAL)

    def test_wrist_only_ignores_external(self):
        obs = self.observation()
        self.assertEqual(self.live_input(obs, None), ("wrist(raw_wrist)", "proprio"))
        self.assertNotIn("external_input", obs)


@unittest.skipUnless(HAVE_CV and (REPO / "Mirobot_data/W11/T1_red/external_camera/frames.jsonl").is_file()
                     and (REPO / "data/hdf5_w11/mirobot_real").is_dir(), "W11 recordings/HDF5 absent")
class TestExternalPreprocessMatchesTraining(unittest.TestCase):
    def test_live_preprocessing_equals_training_hdf5(self):
        import glob
        import h5py
        import numpy as np
        from docs.W9.d405.color_calibration import load_profile
        from tools.policy_obs import external_from_rgb, read_rgb
        profile = load_profile(REPO / "data/hdf5_w11/external_color_profile.json")
        episode = REPO / "Mirobot_data/W11/T1_red/external_camera"
        frames = [json.loads(line) for line in (episode / "frames.jsonl").read_text().splitlines()]
        path = glob.glob(str(REPO / "data/hdf5_w11/mirobot_real/MIROBOT_T1_red_*.hdf5"))[0]
        with h5py.File(path, "r") as source:
            demo = source["data/demo_0"]
            index = int(demo["external_frame_indices"][0])
            live = external_from_rgb(read_rgb(episode / frames[index]["file"]), profile)
            np.testing.assert_array_equal(live, demo["obs/agentview_rgb"][0])


if __name__ == "__main__":
    unittest.main()
