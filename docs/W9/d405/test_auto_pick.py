"""Hardware-free checks for the W11 automatic pick (auto_pick.py): plan, virtual keys, full teleop run.

배경: 로봇 없이 자동 수집 경로가 사람 시연과 같은 명령 순서·같은 기록 형식으로 나오는지 확인한다
(docs/W11/README.md#doc-auto-collect 2단계). 실제 robot/inverse_kinematics.py 와 teleop.run 을 가짜 Mirobot 에 연결한다.

    docs/W9/.venv/Scripts/python.exe -m unittest docs.W9.d405.test_auto_pick -v
"""
from __future__ import annotations

import json
import queue
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.run_gcode import pose_of
from .auto_pick import (AutoKeyboard, AutoStop, FAR_RETURN, INITIAL_POSE, ask_unattended, close_z_steps, describe,
                        layout_problems, plan_pick)
from .recording_controls import RecordingControls
from .teleop import run

REPO = Path(__file__).resolve().parents[3]
W10 = REPO/'Mirobot_data/W10'
FAST_GAPS = dict(start=.01, y_to_x=.01, to_down=.01, down_to_close=.01, close_to_lift=.01)
L01_RED = dict(red=[-12.0, 14.0], green=[-4.0, 4.0], blue=[-7.0, -4.0])  # Mirobot_data/W10/L01_red/layout.json
WIDE_GAPS = dict(FAST_GAPS, down_to_side=.01)


def cm_of(x_mm, y_mm):
    """layout.json `blocks` cm that the fit maps exactly onto closing X·Y mm."""
    return [(x_mm - 292.7)/9.87, (y_mm + 3.6)/10.15]


# --wide: 278.6 mm from the base axis (mat 가로 -12.9, 세로 25.0) — beyond the 277 mm of the initial height,
# inside the 280 mm of the closing height.
FAR_XY = (243.67, -135.0)
FAR_RED = dict(L01_RED, red=cm_of(*FAR_XY))


def fake_doc(blocks=L01_RED, errors=None, yaw=0.0):
    """Shape of common.block_layout.estimate_layout output."""
    blocks = {c: list(p) for c, p in blocks.items()}
    return dict(source='auto_wrist_camera_initial_pose' if not errors else 'not_measured', estimated=True,
                blocks=blocks, paper_xy_cm={c: [p[0]+30, p[1]] for c, p in blocks.items()},
                blocks_mat_cm={c: [p[1], p[0]+30] for c, p in blocks.items()},
                yaw_mod_90_deg={c: yaw for c in blocks}, fit_rms_px={c: 1.0 for c in blocks},
                errors=errors or {}, estimation={})


class FakeMirobot:
    """ok for every command; '?' reports Idle at the last commanded pose, like the Mirobot status line."""

    def __init__(self, *args, **kwargs):
        self.lines, self.is_open, self.writes = queue.Queue(), True, []
        self.pose = list(INITIAL_POSE)

    def write(self, value):
        command = value.decode().strip()
        self.writes.append(command)
        if command == '?':
            x, y, z, a, b, c = self.pose
            self.lines.put(f'<Idle,Angle(ABCDXYZ):0,0,0,0,0,0,0,Cartesian coordinate(XYZ RxRyRz):'
                           f'{x:.3f},{y:.3f},{z:.3f},{a:.3f},{b:.3f},{c:.3f},Pump PWM:0>\n'.encode())
            return
        pose = pose_of(command)
        if pose is not None:
            self.pose = pose
        self.lines.put(b'ok\n')

    def readline(self):
        try:
            return self.lines.get(timeout=.005)
        except queue.Empty:
            return b''

    def close(self):
        self.is_open = False

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class PlanTests(unittest.TestCase):
    def test_l01_red_plan_is_the_w10_key_grid(self):
        plan = plan_pick('red', L01_RED['red'])
        self.assertEqual(plan.fitted_mm, (174.26, 138.5))
        self.assertEqual(plan.target_mm, (173.67, 140.0, 70.72))
        self.assertEqual(plan.segments(), [('a', 28, 'start'), ('s', 5, 'y_to_x'),
                                           ('down', 32, 'to_down'), ('right', 1, 'down_to_close')])
        text = describe(plan, fake_doc(), 1.0)
        self.assertIn('a(왼쪽) 28번 (Y 0 -> 140)', text)
        self.assertIn('s(뒤) 5번 (X 198.67 -> 173.67)', text)
        self.assertIn('down 32번 (Z 230.72 -> 70.72)', text)

    def test_runs_without_y_or_x_steps_are_left_out(self):
        plan = plan_pick('red', [(198.67 - 292.7)/9.87, 3.6/10.15])  # exactly the initial X·Y
        self.assertEqual((plan.x_steps, plan.y_steps), (0, 0))
        self.assertEqual(plan.segments()[0], ('down', 32, 'start'))

    def test_close_z_must_be_a_key_height_above_the_floor(self):
        self.assertEqual(close_z_steps(70.72), 32)
        self.assertEqual(close_z_steps(75.72), 31)
        for bad in (70.5, 70.7, 230.72, 240.72, 65.72, float('nan')):  # 65.72 < 66 mm floor (common/workspace.py)
            with self.assertRaises(ValueError, msg=bad):
                close_z_steps(bad)

    def test_target_outside_the_workspace_is_refused(self):
        with self.assertRaises(ValueError):
            plan_pick('red', [5.0, 0.0])   # X 342 mm > 265
        with self.assertRaises(ValueError):
            plan_pick('red', [-10.0, 20.0])  # Y 199 mm > 175

    @unittest.skipUnless(W10.is_dir(), 'W10 data not present')
    def test_every_w10_layout_plans_inside_the_workspace(self):
        layouts = sorted(W10.glob('L[0-9][0-9]_*/layout.json'))
        self.assertEqual(len(layouts), 90)
        for path in layouts:
            layout = json.loads(path.read_text(encoding='utf-8'))
            plan_pick(layout['target'], layout['blocks'][layout['target']])

    def test_measurement_errors_block_and_warnings_inform(self):
        errors, _ = layout_problems(fake_doc(errors={'pose': 'robot not at calibrated initial pose'}), 'red')
        self.assertTrue(errors)
        doc = fake_doc()
        doc['blocks']['green'] = None
        doc['errors'] = {'green': 'green: expected one block, found 0'}
        self.assertEqual(layout_problems(doc, 'red')[0], ['green: green: expected one block, found 0'])
        far = dict(L01_RED, red=[-1.0, 14.0])  # 세로 29 cm: outside the W10 range
        errors, warnings = layout_problems(fake_doc(far, yaw=20.0), 'red')
        self.assertEqual(errors, [])
        self.assertEqual(len(warnings), 2)


class WidePlanTests(unittest.TestCase):
    """capture.py --wide (Mirobot_data/W11/COLLECT_WIDE.md)."""

    def test_target_inside_the_top_reach_keeps_the_usual_keys(self):
        for block in (L01_RED['red'], L01_RED['green'], L01_RED['blue'], cm_of(238.67, -135.0)):  # last: 274.2 mm
            usual, wide = plan_pick('red', block), plan_pick('red', block, wide=True)
            self.assertEqual(wide, usual)
            self.assertEqual(wide.segments(), usual.segments())
            self.assertEqual((wide.pre_down_steps, wide.lift_steps), (0, 32))
            self.assertNotIn('pre_down_steps', wide.as_dict())
            self.assertEqual(describe(wide, fake_doc(), 1.0), describe(usual, fake_doc(), 1.0))

    def test_far_target_goes_down_16_keys_before_y_then_x(self):
        with self.assertRaises(ValueError) as refused:
            plan_pick('red', FAR_RED['red'])  # without --wide: beyond the 277 mm, as before
        self.assertIn('beyond the 277 mm', str(refused.exception))
        plan = plan_pick('red', FAR_RED['red'], wide=True)
        self.assertEqual(plan.target_mm, (243.67, -135.0, 70.72))
        self.assertEqual(plan.segments(), [('down', 16, 'start'), ('d', 27, 'down_to_side'), ('w', 9, 'y_to_x'),
                                           ('down', 16, 'to_down'), ('right', 1, 'down_to_close')])
        self.assertEqual((plan.pre_down_steps, plan.down_steps, plan.lift_steps), (16, 32, 16))
        self.assertEqual(plan.as_dict()['pre_down_steps'], 16)
        text = describe(plan, fake_doc(FAR_RED), 1.0)
        self.assertIn('down 16번 (Z 230.72 -> 150.72) -> d(오른쪽) 27번 (Y 0 -> -135) -> '
                      'w(앞) 9번 (X 198.67 -> 243.67) -> down 16번 (Z 150.72 -> 70.72) -> 닫기', text)
        self.assertIn('Z 150.72 -> X 198.67 -> Y 0 -> Z 230.72 -> 초기 자세', text)

    def test_far_target_straight_ahead_has_no_y_run(self):
        plan = plan_pick('red', cm_of(278.67, 0.0), wide=True)  # 278.67 mm, Y 0
        self.assertEqual(plan.segments(), [('down', 16, 'start'), ('w', 16, 'down_to_side'),
                                           ('down', 16, 'to_down'), ('right', 1, 'down_to_close')])

    def test_targets_outside_the_wide_range_are_refused(self):
        plan_pick('red', cm_of(198.67, 140.0), wide=True)    # +Y edge: mat 가로 14
        plan_pick('red', cm_of(148.67, -220.0), wide=True)   # -Y edge (path corner 296.4 mm)
        plan_pick('red', cm_of(148.67, 0.0), wide=True)      # near edge: first key cell at X >= 145
        for xy, reason in (((248.67, -135.0), 'beyond the 280 mm'),   # 282.9 mm from the base axis
                           ((283.67, 0.0), 'outside the safe range'),  # X > 280
                           ((198.67, -225.0), 'outside the safe range'),
                           ((198.67, 145.0), 'outside the safe range'),
                           ((143.67, 0.0), 'outside the safe range')):
            with self.assertRaises(ValueError, msg=xy) as refused:
                plan_pick('red', cm_of(*xy), wide=True)
            self.assertIn(reason, str(refused.exception), xy)

    def test_far_target_needs_a_close_z_below_the_transit_height(self):
        self.assertEqual(plan_pick('red', FAR_RED['red'], close_z=145.72, wide=True).lift_steps, 1)
        with self.assertRaises(ValueError):
            plan_pick('red', FAR_RED['red'], close_z=150.72, wide=True)


class UnattendedPromptTests(unittest.TestCase):
    def test_yes_runs_a_good_measurement_and_gives_up_on_repeated_failures(self):
        said, waits = [], []
        ask = ask_unattended(retries=2, retry_s=3.0, say=lambda *a, **k: said.append(a[0]), wait=waits.append)
        self.assertEqual(ask('plan', can_run=True), 'run')
        self.assertEqual([ask('failed', can_run=False) for _ in range(3)], ['again', 'again', 'quit'])
        self.assertEqual(waits, [3.0, 3.0])
        self.assertEqual(ask('RESET', can_run=True), 'run')
        self.assertEqual(ask('failed', can_run=False), 'again')  # the count starts again after a good one
        self.assertIn('plan', said)


class PromptTests(unittest.TestCase):
    @unittest.skipUnless(__import__('os').name == 'nt', 'Windows console input')
    def test_enter_typed_before_the_prompt_cannot_confirm_the_plan(self):
        from types import SimpleNamespace
        from .auto_pick import ask_terminal
        pending = ['\r', 'x']   # an Enter (and a key) pressed while the program was starting
        fake = SimpleNamespace(kbhit=lambda: bool(pending), getwch=lambda: pending.pop(0))
        answers = ['r']
        with patch.dict('sys.modules', {'msvcrt': fake}), \
                patch('builtins.input', lambda prompt='': (self.assertEqual(pending, []), answers.pop(0))[1]), \
                patch('builtins.print'):
            self.assertEqual(ask_terminal('plan'), 'again')


class CaptureArgumentTests(unittest.TestCase):
    BASE = ['capture', '--teleop', '--auto', '--color', 'red', '--seed', '2',
            '--reference', str(REPO/'docs/W6/poses/pickup-red-s2.jsonl'),
            '--mapping-gcode', str(REPO/'trajectories/2026_10_11-w6-pickup-red-s2-e5.gcode')]

    def test_bad_auto_options_stop_before_any_device_opens(self):
        import io
        from contextlib import redirect_stderr
        from .capture import main
        existing = Path(tempfile.mkdtemp())
        self.addCleanup(existing.rmdir)
        for argv in (['capture', '--auto', '--color', 'red'], self.BASE + ['--close-z', '70.5'],
                     self.BASE + ['--close-z', '65.72'], self.BASE + ['--homing'],
                     self.BASE + ['--out', str(existing)],
                     ['capture', '--wide'], ['capture', '--yes'],
                     [a for a in self.BASE if a != '--auto'] + ['--wide', '--execute'],
                     [a for a in self.BASE if a != '--auto'] + ['--yes', '--execute']):
            with patch('sys.argv', argv), patch('pyrealsense2.context') as context, \
                    patch('serial.Serial') as serial, redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    main()
            self.assertEqual(caught.exception.code, 2, argv)
            context.assert_not_called()
            serial.assert_not_called()


@unittest.skipUnless((W10/'L13_red/rgb/00000000.png').is_file(), 'W10 data not present')
class PlanOnlyTests(unittest.TestCase):
    def test_plan_only_measures_a_real_wrist_frame_and_sends_only_status_queries(self):
        import cv2
        from .auto_pick import LatestFrame, plan_only_report
        rgb = cv2.cvtColor(cv2.imread(str(W10/'L13_red/rgb/00000000.png')), cv2.COLOR_BGR2RGB)
        latest, stop = LatestFrame(), threading.Event()

        def camera():
            while not stop.is_set():
                latest.update(time.perf_counter_ns(), rgb)
                stop.wait(.03)
        thread = threading.Thread(target=camera)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(stop.set)
        fakes = []

        def serial_factory(*args, **kwargs):
            fakes.append(FakeMirobot())
            return fakes[-1]
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(__import__('shutil').rmtree, folder)
        with patch('serial.Serial', serial_factory), patch('time.sleep'):
            text = plan_only_report('FAKE', latest, 'red', 70.72, 1.0, folder)
        self.assertEqual(set(fakes[0].writes), {'?'})
        saved = json.loads((folder/'auto_plan.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['errors'], [])
        self.assertEqual(saved['layout']['source'], 'auto_wrist_camera_initial_pose')
        measured = json.loads((W10/'L13_red/layout.json').read_text(encoding='utf-8'))['blocks']['red']
        self.assertEqual(tuple(saved['plan']['target_mm']), plan_pick('red', measured).target_mm)
        self.assertIn('경로만 출력', text)
        self.assertTrue((folder/'auto_layout.png').is_file())


class AutoRunTests(unittest.TestCase):
    """The real controller script and teleop session against FakeMirobot."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)/'L31_red'
        self.out.mkdir()
        self.questions = []
        self.answers = []
        self.controls = RecordingControls()
        self.layouts = []

    def ask(self, text, can_run=True):
        self.questions.append((text, can_run))
        return self.answers.pop(0) if self.answers else 'run'

    def keyboard(self, cls=AutoKeyboard, doc=None, **options):
        options.setdefault('ask', self.ask)
        options.setdefault('gaps', FAST_GAPS)
        return cls('red', lambda cart: (doc or fake_doc(), None), gripper_seconds=.05,
                   on_layout=lambda d, rgb, plan: self.layouts.append(plan), **options)

    def run_auto(self, keyboard, **session_options):
        real_sleep = time.sleep
        with patch('serial.Serial', FakeMirobot), patch('time.sleep', lambda s: real_sleep(min(s, .002))):
            run(self.out, time.perf_counter_ns(), threading.Event(), 40, port='FAKE', controls=self.controls,
                skip_homing=True, keyboard=keyboard, auto_stop_seconds=.3, closed_s=60, **session_options)

    def commands(self):
        return [r['cmd'] for r in self.rows() if r['kind'] == 'command' and r['cmd'] != '?']

    def rows(self):
        return [json.loads(r) for r in (self.out/'robot.jsonl').read_text(encoding='utf-8').splitlines()]

    @staticmethod
    def expected_path(plan):
        x, y, z = INITIAL_POSE[:3]
        path = []
        for key, count, _ in plan.segments():
            for _ in range(count):
                if key == 'right':
                    continue
                dx = {'w': 5, 's': -5}.get(key, 0)
                dy = {'a': 5, 'd': -5}.get(key, 0)
                dz = {'up': 5, 'down': -5}.get(key, 0)
                x, y, z = x + dx, y + dy, z + dz
                path.append((round(x, 2), round(y, 2), round(z, 2)))
        return path

    def take(self, rows):
        """Commands of the kept take (prepare.py rule: after the last RESET, F8 to end) and after it."""
        after = max((r['t_s'] for r in rows if r['kind'] == 'capture_reset'), default=-1)
        starts = [r for r in rows if r['kind'] == 'capture_start' and r['t_s'] > after]
        ends = [r for r in rows if r['kind'] == 'capture_end' and r['t_s'] > after]
        self.assertEqual((len(starts), len(ends)), (1, 1))
        t0, t1 = starts[0]['t_s'], ends[0]['t_s']
        commands = [r for r in rows if r['kind'] == 'command' and r['cmd'] != '?']
        inside = [r['cmd'] for r in commands if t0 < r['t_s'] <= t1]
        later = [r['cmd'] for r in commands if r['t_s'] > t1]
        return ends[0], inside, later

    def assert_human_shaped_take(self, inside, plan):
        close = inside.index('M4 S60')
        moves = [tuple(round(v, 2) for v in pose_of(c)[:3]) for c in inside[:close]]
        self.assertEqual(moves, self.expected_path(plan))
        lifts = [round(pose_of(c)[2], 2) for c in inside[close+1:]]
        self.assertTrue(lifts)
        self.assertEqual(lifts, [round(plan.target_mm[2] + 5*(k+1), 2) for k in range(len(lifts))])

    def test_full_auto_take_matches_the_human_sequence_and_places_the_block(self):
        keyboard = self.keyboard()
        self.run_auto(keyboard)
        rows = self.rows()
        plan = keyboard.plan
        end, inside, later = self.take(rows)
        self.assertEqual(end['status'], 'normal')
        self.assert_human_shaped_take(inside, plan)
        # D7: back down to the close Z at the same X·Y, open, rise straight up, initial pose, M30
        x, y, z = plan.target_mm
        opened = later.index('M4 S40')
        before_open = [[round(v, 2) for v in pose_of(c)[:3]] for c in later[:opened]]
        self.assertTrue(before_open)
        self.assertTrue(all(p[:2] == [x, y] for p in before_open))
        self.assertEqual(before_open[-1][2], z)
        self.assertEqual(later[opened+1:], [f'G0 X{x:.3f} Y{y:.3f} Z230.720 A0.000 B0.000 C0.000',
                                            'G0 X198.67 Y0 Z230.72 A0 B0 C0', 'M30'])
        # gripper opened at the initial pose before the measurement and before F8
        commands = [r for r in rows if r['kind'] == 'command']
        start_t = next(r['t_s'] for r in rows if r['kind'] == 'capture_start')
        self.assertIn('M4 S40', [r['cmd'] for r in commands if r['t_s'] < start_t])
        kinds = [r['kind'] for r in rows]
        for kind in ('auto_measure', 'auto_plan', 'auto_place', 'capture_start', 'capture_end'):
            self.assertEqual(kinds.count(kind), 1, kind)
        self.assertEqual(kinds[-1], 'complete')
        self.assertEqual(self.questions[0][1], True)
        self.assertEqual(keyboard.summary()['plan']['target_mm'], (173.67, 140.0, 70.72))
        self.assertEqual(len(self.layouts), 1)

    def test_reset_mid_move_never_steps_from_the_initial_pose_and_retakes(self):
        controls = self.controls

        class ResetOnce(AutoKeyboard):
            fired = False

            def poll(self):
                super().poll()
                if self.phase == 'moves' and self.run_index == 0 and self.run_done == 3 and not self.fired:
                    ResetOnce.fired = True
                    controls.request('reset')  # same path as the RESET button / F10

        keyboard = self.keyboard(ResetOnce)
        self.run_auto(keyboard)
        rows = self.rows()
        reset = next(r for r in rows if r['kind'] == 'capture_reset')
        self.assertTrue(reset['discarded_take'])
        second_start = next(r['t_s'] for r in rows if r['kind'] == 'capture_start' and r['t_s'] > reset['t_s'])
        between = [r['cmd'] for r in rows if r['kind'] == 'command' and reset['t_s'] < r['t_s'] < second_start
                   and r['cmd'] != '?']
        self.assertEqual(between, ['G0 X198.67 Y0 Z230.72 A0 B0 C0', 'M4 S40'])  # back to initial, open again
        end, inside, _ = self.take(rows)
        self.assertEqual(end['status'], 'normal')
        self.assert_human_shaped_take(inside, keyboard.plan)
        self.assertEqual(keyboard.resets, 1)
        self.assertIn('RESET', self.questions[1][0])

    def test_failed_measurement_does_not_move_or_record(self):
        self.answers = ['quit']
        doc = fake_doc(errors={'pose': 'robot not at calibrated initial pose'})
        with self.assertRaises(AutoStop):
            self.run_auto(self.keyboard(doc=doc))
        rows = self.rows()
        moves = [r['cmd'] for r in rows if r['kind'] == 'command' and pose_of(r['cmd'])]
        self.assertEqual(moves, ['G0 X198.67 Y0 Z230.72 A0 B0 C0'])
        self.assertNotIn('capture_start', [r['kind'] for r in rows])
        self.assertEqual(self.questions[0][1], False)  # Enter cannot run a failed measurement
        self.assertEqual(self.layouts, [])

    # --wide: capture.py passes wide=True to the keyboard and far_return=FAR_RETURN to the session
    def wide_keyboard(self, cls=AutoKeyboard, doc=None, **options):
        return self.keyboard(cls, doc=doc, wide=True, gaps=WIDE_GAPS, **options)

    def test_wide_take_inside_the_top_reach_sends_the_same_commands_as_before(self):
        def parts():
            """(commands up to the close, lift Z steps, commands from the release on). The number of lift
            keys in the 3 s tail (and so of the down keys back) depends on timing, not on the plan."""
            commands = self.commands()
            close, opened = commands.index('M4 S60'), len(commands) - 1 - commands[::-1].index('M4 S40')
            lifts = [round(pose_of(c)[2], 2) for c in commands[close+1:opened] if pose_of(c)[2] > 70.72]
            return commands[:close+1], lifts, commands[opened:]

        self.run_auto(self.keyboard())
        usual = parts()
        self.tmp.cleanup()
        self.setUp()
        keyboard = self.wide_keyboard()
        self.run_auto(keyboard, far_return=FAR_RETURN)
        wide = parts()
        self.assertEqual((wide[0], wide[2]), (usual[0], usual[2]))
        for lifts in (usual[1], wide[1]):  # 5 mm keys up from the close Z, as before (not capped at Z 150.72)
            self.assertTrue(set(lifts) <= {round(70.72 + 5*k, 2) for k in range(1, 33)})
        self.assertEqual(keyboard.plan.pre_down_steps, 0)
        self.assertEqual(keyboard.plan.lift_steps, 32)
        self.assertEqual(keyboard.summary()['wide']['far_path'], False)
        self.assertNotIn('wide', self.keyboard().summary())  # without --wide the summary has the old fields only

    def test_wide_far_take_moves_sideways_at_z150_and_returns_at_that_height(self):
        keyboard = self.wide_keyboard(doc=fake_doc(FAR_RED))
        self.run_auto(keyboard, far_return=FAR_RETURN)
        rows = self.rows()
        plan = keyboard.plan
        self.assertEqual(plan.pre_down_steps, 16)
        end, inside, later = self.take(rows)
        self.assertEqual(end['status'], 'normal')
        # recording: down 16 -> Y -> X -> down 16 -> close, 5 mm a key
        close = inside.index('M4 S60')
        moves = [tuple(round(v, 2) for v in pose_of(c)[:3]) for c in inside[:close]]
        self.assertEqual(moves, self.expected_path(plan))
        self.assertEqual(moves[15], (198.67, 0.0, 150.72))                 # 16 down keys first
        self.assertEqual(moves[16], (198.67, -5.0, 150.72))                # then Y at that height
        self.assertEqual(moves[42], (198.67, -135.0, 150.72))
        self.assertEqual(moves[51], (243.67, -135.0, 150.72))              # then X
        self.assertEqual(moves[-1], (243.67, -135.0, 70.72))               # then the other 16 down keys
        self.assertTrue(all(z >= 150.72 for _, y, z in moves if y != -135.0))  # never sideways below Z 150.72
        # lift: straight up, never above Z 150.72
        lifts = [tuple(round(v, 2) for v in pose_of(c)[:3]) for c in inside[close+1:]]
        self.assertTrue(lifts)
        self.assertLessEqual(len(lifts), 16)
        self.assertEqual(lifts, [(243.67, -135.0, round(70.72 + 5*(k+1), 2)) for k in range(len(lifts))])
        # after the recording: down to the close Z, open, Z 150.72, X back, Y back, rise, initial pose
        opened = later.index('M4 S40')
        before_open = [[round(v, 2) for v in pose_of(c)[:3]] for c in later[:opened]]
        self.assertTrue(all(p[:2] == [243.67, -135.0] for p in before_open))
        self.assertEqual(before_open[-1][2], 70.72)
        self.assertEqual(later[opened+1:], ['G0 X243.670 Y-135.000 Z150.720 A0.000 B0.000 C0.000',
                                            'G0 X198.670 Y-135.000 Z150.720 A0.000 B0.000 C0.000',
                                            'G0 X198.670 Y0.000 Z150.720 A0.000 B0.000 C0.000',
                                            'G0 X198.670 Y0.000 Z230.720 A0.000 B0.000 C0.000',
                                            'G0 X198.67 Y0 Z230.72 A0 B0 C0', 'M30'])
        self.assertEqual(rows[-1]['kind'], 'complete')
        summary = keyboard.summary()
        self.assertEqual(summary['wide']['far_path'], True)
        self.assertEqual(summary['plan']['pre_down_steps'], 16)

    def test_wide_reset_far_out_returns_at_z150_before_rising(self):
        controls = self.controls

        class ResetFarOut(AutoKeyboard):
            fired = False

            def poll(self):
                super().poll()
                # second down run: one key was sent (the key of this tick is dropped by the RESET), so the
                # arm is at X 243.67 Y -135 Z 145.72, 278.6 mm out
                if self.phase == 'moves' and self.run_index == 3 and self.run_done == 2 and not self.fired:
                    ResetFarOut.fired = True
                    controls.request('reset')

        keyboard = self.wide_keyboard(ResetFarOut, doc=fake_doc(FAR_RED))
        self.run_auto(keyboard, far_return=FAR_RETURN)
        rows = self.rows()
        reset = next(r for r in rows if r['kind'] == 'capture_reset')
        second_start = next(r['t_s'] for r in rows if r['kind'] == 'capture_start' and r['t_s'] > reset['t_s'])
        between = [r['cmd'] for r in rows if r['kind'] == 'command' and reset['t_s'] < r['t_s'] < second_start
                   and r['cmd'] != '?']
        self.assertEqual(between, ['G0 X243.670 Y-135.000 Z150.720 A0.000 B0.000 C0.000',
                                   'G0 X198.670 Y-135.000 Z150.720 A0.000 B0.000 C0.000',
                                   'G0 X198.670 Y0.000 Z150.720 A0.000 B0.000 C0.000',
                                   'G0 X198.670 Y0.000 Z230.720 A0.000 B0.000 C0.000',
                                   'G0 X198.67 Y0 Z230.72 A0 B0 C0', 'M4 S40'])
        end, inside, _ = self.take(rows)
        self.assertEqual(end['status'], 'normal')
        close = inside.index('M4 S60')
        self.assertEqual([tuple(round(v, 2) for v in pose_of(c)[:3]) for c in inside[:close]],
                         self.expected_path(keyboard.plan))
        self.assertEqual(keyboard.resets, 1)

    def test_yes_runs_without_a_prompt_and_cancels_a_failed_measurement_without_moving(self):
        said = []
        ask = ask_unattended(retries=2, retry_s=0, say=lambda *a, **k: said.append(a[0]))
        self.run_auto(self.keyboard(ask=ask))
        self.assertEqual(self.take(self.rows())[0]['status'], 'normal')
        self.assertEqual(self.questions, [])  # nobody was asked
        self.tmp.cleanup()
        self.setUp()
        doc = fake_doc(errors={'pose': 'robot not at calibrated initial pose'})
        keyboard = self.keyboard(doc=doc, ask=ask_unattended(retries=2, retry_s=0, say=lambda *a, **k: None))
        with self.assertRaises(AutoStop):
            self.run_auto(keyboard)
        self.assertEqual(keyboard.measurements, 3)  # the first and two more
        rows = self.rows()
        self.assertEqual([r['cmd'] for r in rows if r['kind'] == 'command' and pose_of(r['cmd'])],
                         ['G0 X198.67 Y0 Z230.72 A0 B0 C0'])
        self.assertNotIn('capture_start', [r['kind'] for r in rows])

    def test_esc_stops_within_one_step_and_marks_the_take_abnormal(self):
        holder = {}

        class Esc:
            def stop_requested(self):
                k = holder['keyboard']
                return k.phase == 'moves' and k.run_index == 0 and k.run_done >= 2

            def is_pressed(self, key):
                return False

        keyboard = self.keyboard(physical=Esc())
        holder['keyboard'] = keyboard
        with self.assertRaises(AutoStop):
            self.run_auto(keyboard)
        rows = self.rows()
        end = next(r for r in rows if r['kind'] == 'capture_end')
        self.assertEqual(end['status'], 'abnormal')
        start_t = next(r['t_s'] for r in rows if r['kind'] == 'capture_start')
        moves = [r for r in rows if r['kind'] == 'command' and pose_of(r['cmd']) and r['t_s'] > start_t]
        self.assertEqual(len(moves), 2)
        self.assertNotIn('complete', [r['kind'] for r in rows])


if __name__ == '__main__':
    unittest.main()
