"""Hardware-free checks for two-camera trials: T<n>_<colour> numbering and per-camera folders.

    docs/W9/.venv/Scripts/python.exe -m unittest docs.W9.d405.test_multicamera -v

Mirobot_data/W11/multicamera_dataset.md
"""
import json
import tempfile
import unittest
from pathlib import Path

from .capture_storage import (EXTERNAL_FOLDER, WRIST_FOLDER, compact_trials, external_dir, next_trial_name,
                              reserve_trial, trial_numbers, wrist_dir)


class TrialNumberTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.said = []

    def make(self, *names):
        for name in names:
            (self.root/name).mkdir()
            (self.root/name/'layout.json').write_text(json.dumps(dict(layout_id=name.split('_')[0])))

    def reserve(self, colour):
        return reserve_trial(self.root, colour, say=self.said.append).name

    def test_first_trial_and_next_colours(self):
        self.assertEqual(self.reserve('red'), 'T1_red')
        self.assertEqual(self.reserve('green'), 'T1_green')
        self.assertEqual(self.reserve('blue'), 'T1_blue')
        self.assertEqual(self.reserve('red'), 'T2_red')
        self.assertIn('T1 already has red', self.said[1])

    def test_deleted_colour_is_filled_again(self):
        self.make('T1_red', 'T1_green', 'T1_blue', 'T2_green', 'T2_blue', 'T3_red')
        self.assertEqual(next_trial_name(self.root, 'red'), 'T2_red')
        self.assertEqual(self.reserve('red'), 'T2_red')
        self.assertEqual(self.reserve('red'), 'T4_red')

    def test_deleted_trial_moves_later_trials_down(self):
        self.make('T1_red', 'T1_green', 'T3_red', 'T3_green', 'T3_blue', 'T5_red', 'T1_red_old')
        moves = compact_trials(self.root, say=self.said.append)
        self.assertEqual([(m['old'], m['new']) for m in moves],
                         [('T3_blue', 'T2_blue'), ('T3_green', 'T2_green'), ('T3_red', 'T2_red'),
                          ('T5_red', 'T3_red')])
        self.assertEqual(trial_numbers(self.root), {1: {'red', 'green'}, 2: {'red', 'green', 'blue'}, 3: {'red'}})
        self.assertEqual(json.loads((self.root/'T2_red/layout.json').read_text())['layout_id'], 'T2')
        self.assertTrue((self.root/'T1_red_old').is_dir())  # not a trial name: left alone
        history = [json.loads(r) for r in (self.root/'renumber_history.jsonl').read_text().splitlines()]
        self.assertEqual(len(history[0]['moves']), 4)
        self.assertEqual(compact_trials(self.root), [])
        self.assertEqual(self.reserve('blue'), 'T1_blue')

    def test_first_trial_in_empty_folder(self):
        # 11/17: T31– into a new folder (collect_wide.ps1 -TrialRoot Mirobot_data/W12, --first-trial 31)
        r = lambda colour: reserve_trial(self.root, colour, say=self.said.append, start=31).name  # noqa: E731
        self.assertEqual([r('red'), r('green'), r('blue'), r('red')], ['T31_red', 'T31_green', 'T31_blue', 'T32_red'])
        self.assertEqual(compact_trials(self.root, start=31), [])

    def test_first_trial_leaves_lower_trials_alone(self):
        self.make('T1_red', 'T3_red', 'T31_red', 'T31_green', 'T33_red', 'T33_green', 'T33_blue')
        moves = compact_trials(self.root, say=self.said.append, start=31)
        self.assertEqual([(m['old'], m['new']) for m in moves],
                         [('T33_blue', 'T32_blue'), ('T33_green', 'T32_green'), ('T33_red', 'T32_red')])
        self.assertTrue((self.root/'T3_red').is_dir())  # below 31: gap T2 not closed
        self.assertEqual(next_trial_name(self.root, 'blue', 31), 'T31_blue')
        self.assertEqual(next_trial_name(self.root, 'green', 31), 'T33_green')

    def test_reserve_compacts_first(self):
        self.make('T2_red', 'T2_green', 'T2_blue')
        self.assertEqual(self.reserve('red'), 'T2_red')  # T2 -> T1 first, then a new trial
        self.assertEqual(sorted(p.name for p in self.root.iterdir() if p.is_dir()),
                         ['T1_blue', 'T1_green', 'T1_red', 'T2_red'])


class ReachTests(unittest.TestCase):
    def test_far_corner_is_refused_before_moving(self):
        from .auto_pick import plan_pick
        # T9 (11/10): green at mat (13.0, 26.1) -> X 253.67 Y 130; the arm stopped at X 243.7 Y 125
        with self.assertRaises(ValueError) as caught:
            plan_pick('green', [26.1 - 30, 13.0])
        self.assertIn('beyond the 277 mm', str(caught.exception))
        plan_pick('green', [26.13 - 30, 10.95])  # T3_green (11/10), reached and picked

    def test_every_w10_and_w11_layout_still_plans(self):
        import glob
        from .auto_pick import plan_pick
        paths = glob.glob(str(Path(__file__).resolve().parents[3]/'Mirobot_data/W1[01]/[LT]*_*/layout.json'))
        for path in paths:
            layout = json.loads(Path(path).read_text(encoding='utf-8'))
            if layout.get('blocks') and layout['blocks'].get(layout['target']):
                plan_pick(layout['target'], layout['blocks'][layout['target']])


class FolderTests(unittest.TestCase):
    def test_one_camera_keeps_top_level_and_two_cameras_use_subfolders(self):
        with tempfile.TemporaryDirectory() as tmp:
            ep = Path(tmp)
            self.assertEqual(wrist_dir(ep), ep)
            self.assertIsNone(external_dir(ep))
            (ep/WRIST_FOLDER).mkdir()
            (ep/EXTERNAL_FOLDER).mkdir()
            self.assertEqual(wrist_dir(ep), ep/WRIST_FOLDER)
            self.assertEqual(external_dir(ep), ep/EXTERNAL_FOLDER)


class StartOnMotionTests(unittest.TestCase):
    """--start-on-motion: the first move command starts recording; the end stays 3 s after the first lift."""

    def run_take(self, keyboard_cls=None):
        from .test_auto_pick import AutoRunTests
        case = AutoRunTests('test_full_auto_take_matches_the_human_sequence_and_places_the_block')
        case.setUp()
        self.addCleanup(case.tmp.cleanup)
        keyboard = case.keyboard(keyboard_cls, start_on_motion=True) if keyboard_cls else \
            case.keyboard(start_on_motion=True)
        from unittest.mock import patch
        import threading
        import time
        from .test_auto_pick import FakeMirobot
        from .teleop import run
        real_sleep = time.sleep
        with patch('serial.Serial', FakeMirobot), patch('time.sleep', lambda s: real_sleep(min(s, .002))):
            run(case.out, time.perf_counter_ns(), threading.Event(), 40, port='FAKE', controls=case.controls,
                skip_homing=True, keyboard=keyboard, auto_stop_seconds=.3, closed_s=60, start_on_motion=True)
        return case, keyboard, case.rows()

    def test_recording_starts_at_the_first_move_and_ends_like_before(self):
        from tools.run_gcode import pose_of
        case, keyboard, rows = self.run_take()
        start = next(i for i, r in enumerate(rows) if r['kind'] == 'capture_start')
        self.assertEqual(rows[start]['trigger'], 'motion')
        first_move = rows[start+1]
        self.assertEqual(first_move['kind'], 'command')
        self.assertEqual(first_move['cmd'], rows[start]['cmd'])
        before = [r['cmd'] for r in rows[:start] if r['kind'] == 'command' and r['cmd'] != '?']
        self.assertEqual(before[-2:], ['G0 X198.67 Y0 Z230.72 A0 B0 C0', 'M4 S40'])  # initial pose, open: no recording
        end, inside, _ = case.take(rows)
        self.assertEqual(end['status'], 'normal')
        case.assert_human_shaped_take(inside, keyboard.plan)
        lift = next(r for r in rows if r['kind'] == 'pickup_lift_command')
        self.assertGreaterEqual(end['t_s'] - lift['t_s'], .3)  # auto_stop_seconds after the first lift
        self.assertEqual(keyboard.summary()['recording_start'], 'first motion command')
        self.assertTrue(pose_of(first_move['cmd']))

    def test_reset_return_move_does_not_start_a_recording(self):
        from .auto_pick import AutoKeyboard
        holder = {}

        class ResetOnce(AutoKeyboard):
            fired = False

            def poll(self):
                super().poll()
                if self.phase == 'moves' and self.run_index == 0 and self.run_done == 3 and not ResetOnce.fired:
                    ResetOnce.fired = True
                    holder['controls'].request('reset')

        from .test_auto_pick import AutoRunTests
        original = AutoRunTests.keyboard

        def keyboard(case, cls=AutoKeyboard, **options):
            holder['controls'] = case.controls
            return original(case, cls, **options)
        from unittest.mock import patch
        with patch.object(AutoRunTests, 'keyboard', keyboard):
            case, kb, rows = self.run_take(ResetOnce)
        reset = next(r for r in rows if r['kind'] == 'capture_reset')
        starts = [r for r in rows if r['kind'] == 'capture_start']
        self.assertEqual(len(starts), 2)
        second = starts[1]
        between = [r['cmd'] for r in rows if r['kind'] == 'command' and reset['t_s'] < r['t_s'] < second['t_s']
                   and r['cmd'] != '?']
        self.assertEqual(between, ['G0 X198.67 Y0 Z230.72 A0 B0 C0', 'M4 S40'])
        end, inside, _ = case.take(rows)
        self.assertEqual(end['status'], 'normal')
        case.assert_human_shaped_take(inside, kb.plan)


if __name__ == '__main__':
    unittest.main()
