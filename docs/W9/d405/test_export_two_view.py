"""Two-camera HDF5 export (W11, docs/W11/README.md#doc-external-crop, docs/W11/README.md#doc-hdf5-convert).

The ROI test needs no data. The recording tests use a received W11 recording when it is on this
machine (recordings are not in git) and skip otherwise. Action labels use a stub so no simulator runs.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import cv2
import h5py
import numpy as np

from .export_hdf5 import wrist_image
from .export_real_hdf5 import EXTERNAL_ROI, export_episode, external_image

REPO = Path(__file__).resolve().parents[3]
SAMPLE = REPO/'Mirobot_data/W11/T1_blue'


def stub_actions(aligned, reference, scale):
    n = len(aligned['gripper_actions'])
    return np.zeros((n, 7)), np.zeros((n, 2)), dict(method='stub_for_test')


class ExternalRoiTest(unittest.TestCase):
    def test_crop_is_the_fixed_box_resized(self):
        rng = np.random.default_rng(0)
        bgr = rng.integers(0, 256, (480, 640, 3), dtype=np.uint8)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'f.png'
            cv2.imwrite(str(path), bgr)
            got = external_image(path)
        x0, y0, x1, y1 = EXTERNAL_ROI
        want = cv2.resize(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)[y0:y1, x0:x1], (256, 256),
                          interpolation=cv2.INTER_AREA)
        self.assertEqual(got.shape, (256, 256, 3))
        self.assertTrue(np.array_equal(got, want))

    def test_wrong_source_size_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'f.png'
            cv2.imwrite(str(path), np.zeros((240, 320, 3), np.uint8))
            with self.assertRaises(ValueError):
                external_image(path)


@unittest.skipUnless((SAMPLE/'aligned.npz').exists(), 'W11 recording not on this machine')
class TwoViewExportTest(unittest.TestCase):
    def test_two_view_uses_external_roi_and_reruns_as_existing(self):
        from .color_calibration import load_profile
        with tempfile.TemporaryDirectory() as tmp:
            r = export_episode(SAMPLE, tmp, 'blue', real_success=True, skip_existing=True,
                               action_generator=stub_actions, views='two_view')
            self.assertEqual(r['status'], 'created')
            with h5py.File(r['path'], 'r') as f:
                demo = f['data/demo_0']
                agent, wrist = demo['obs/agentview_rgb'], demo['obs/eye_in_hand_rgb']
                self.assertNotEqual(agent.id, wrist.id)
                self.assertEqual(demo.attrs['observation_mode'], 'two_view')
                self.assertFalse(demo.attrs['agentview_is_wrist_alias'])
                self.assertEqual(json.loads(demo.attrs['external_roi_xyxy']), list(EXTERNAL_ROI))
                k = len(demo['actions'])//2
                ext = demo['external_frame_indices'][k]
                frames = [json.loads(line) for line in
                          (SAMPLE/'external_camera/frames.jsonl').read_text().splitlines()]
                want = external_image(SAMPLE/'external_camera'/frames[ext]['file'],
                                      load_profile(SAMPLE/'external_camera/color_profile.json'))
                self.assertTrue(np.array_equal(agent[k], want))
                wi = demo['frame_indices'][k]
                wframes = [json.loads(line) for line in
                           (SAMPLE/'wrist_camera/frames.jsonl').read_text().splitlines()]
                want_w = wrist_image(SAMPLE/'wrist_camera'/wframes[wi]['file'], 0,
                                     load_profile(SAMPLE/'wrist_camera/color_profile.json'))
                self.assertTrue(np.array_equal(wrist[k], want_w))
                keys = json.loads(demo.attrs['source_png_sha256'])
                self.assertTrue(all(key.startswith(('wrist_camera/', 'external_camera/')) for key in keys))
            again = export_episode(SAMPLE, tmp, 'blue', real_success=True, skip_existing=True,
                                   action_generator=stub_actions, views='two_view')
            self.assertEqual(again['status'], 'existing')
            with self.assertRaises(ValueError):  # same file, other mode: never silently reused
                export_episode(SAMPLE, tmp, 'blue', real_success=True, skip_existing=True,
                               action_generator=stub_actions, views='wrist_only')

    def test_wrist_only_still_aliases_and_reruns_on_two_camera_recording(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = export_episode(SAMPLE, tmp, 'blue', real_success=True, skip_existing=True,
                               action_generator=stub_actions)
            with h5py.File(r['path'], 'r') as f:
                demo = f['data/demo_0']
                self.assertEqual(demo['obs/agentview_rgb'].id, demo['obs/eye_in_hand_rgb'].id)
                self.assertEqual(demo.attrs['observation_mode'], 'wrist_only')
            again = export_episode(SAMPLE, tmp, 'blue', real_success=True, skip_existing=True,
                                   action_generator=stub_actions)
            self.assertEqual(again['status'], 'existing')


if __name__ == '__main__':
    unittest.main()
