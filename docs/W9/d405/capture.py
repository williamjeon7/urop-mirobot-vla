"""D405 RGB PNG + per-frame timestamps, optionally execute validated Mirobot G-code."""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import queue
import shutil
import threading
import sys
import time
from pathlib import Path



class Stream:
    """One D405 RGB stream saving folder/rgb/*.png + folder/frames.jsonl while recording is set."""

    def __init__(self, name, serial, folder, color_profile):
        self.name, self.serial, self.folder, self.color_profile = name, serial, Path(folder), color_profile
        self.pipe = None
        self.ready, self.first_recorded_frame = threading.Event(), threading.Event()
        self.set_aside = queue.Queue()  # RESET requests; only this stream's thread touches its frame files
        self.thread = None


def open_stream(rs, stream, width, height, fps):
    """Start the stream, let auto exposure/WB settle, lock supported controls; return its metadata."""
    pipe, config = rs.pipeline(), rs.config()
    config.enable_device(stream.serial)
    config.enable_stream(rs.stream.color, width, height, rs.format.rgb8, fps)
    profile = pipe.start(config)
    stream.pipe = pipe
    color_profile = stream.color_profile
    info = {}
    intr = profile.get_stream(rs.stream.color).as_video_stream_profile().get_intrinsics()
    info['intrinsics'] = dict(width=intr.width, height=intr.height, fx=intr.fx, fy=intr.fy,
                              ppx=intr.ppx, ppy=intr.ppy, coeffs=intr.coeffs, model=str(intr.model))
    # Auto exposure/WB settle before recording; lock supported controls.
    for _ in range(45):
        pipe.wait_for_frames(2000)
    locked = {}
    for sensor in profile.get_device().query_sensors():
        for auto, value in [(rs.option.enable_auto_exposure, rs.option.exposure),
                            (rs.option.enable_auto_white_balance, rs.option.white_balance)]:
            if sensor.supports(auto) and sensor.supports(value):
                measured = (color_profile['camera_options'].get(str(value), sensor.get_option(value))
                            if color_profile else sensor.get_option(value))
                sensor.set_option(auto, 0)
                sensor.set_option(value, measured)
                locked[str(value)] = measured
        for option in [rs.option.gain, rs.option.gamma, rs.option.saturation,
                       rs.option.brightness, rs.option.contrast, rs.option.hue, rs.option.sharpness]:
            if sensor.supports(option):
                measured = sensor.get_option(option)
                if color_profile and str(option) in color_profile['camera_options']:
                    measured = color_profile['camera_options'][str(option)]
                    sensor.set_option(option, measured)
                locked[str(option)] = measured
    info['locked_camera_options'] = locked
    if color_profile:
        for key, value in color_profile['camera_options'].items():
            if key not in locked or abs(locked[key]-value) > max(1, abs(value)*.001):
                raise ValueError(f'{stream.name} D405 {stream.serial}: cannot reproduce the colour-profile '
                                 'camera settings.')
        # Discard buffered frames from before the profile settings took effect.
        # The SDK option readback can update before delivered RGB frames do.
        for _ in range(15):
            pipe.wait_for_frames(2000)
        info['profile_settle_frames'] = 15
    return info


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--list', action='store_true', help='List RealSense devices and RGB profiles; no robot motion')
    output = p.add_mutually_exclusive_group()
    output.add_argument('--out', type=Path, help='Explicit new episode folder (e.g. chart_001)')
    output.add_argument('--out-root', type=Path, help='Numbered episode parent; default docs/W9/data/raw')
    output.add_argument('--trial-root', type=Path,
                        help='Two-camera trials: record into the next free <root>/T<n>_<colour> '
                             '(deleted whole trials are renumbered first). Mirobot_data/W11/multicamera_dataset.md')
    p.add_argument('--first-trial', type=int, default=1,
                   help='With --trial-root: number trials from T<n> (default 1). Lower-numbered trials in the '
                        'folder are left alone, so T31- can go into a new folder (11/17)')
    p.add_argument('--serial', help='D405 serial; required if more than one D405 is connected')
    p.add_argument('--external-serial',
                   help='Second D405 (fixed external view) recorded into <out>/external/ on the same clock '
                        'and the same start/stop; requires --serial for the wrist camera')
    p.add_argument('--external-color-profile', type=Path,
                   help='Classic Mini profile of the --external-serial camera (e.g. classic_mini_270733.json)')
    p.add_argument('--width', type=int, default=640)
    p.add_argument('--height', type=int, default=480)
    p.add_argument('--fps', type=int, default=30)
    p.add_argument('--seconds', type=float, default=10, help='Camera-only duration')
    p.add_argument('--preview', action='store_true')
    p.add_argument('--color', choices=['red', 'green', 'blue'], default='red')
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--reference', type=Path, help='Original W6 Panda pose JSONL used to create G-code')
    p.add_argument('--gcode', type=Path)
    p.add_argument('--teleop', action='store_true', help='Use existing robot/inverse_kinematics.py; F8/F9 mark episode')
    p.add_argument('--homing', action='store_true',
                   help='Teleop: run the original $H at start and q exit. By default homing is skipped and '
                        'the arm only moves to the initial pose; home separately with '
                        'python -m docs.W9.d405.home_robot after power-on or a collision.')
    p.add_argument('--no-homing', action='store_true', help=argparse.SUPPRESS)  # old commands; now the default
    p.add_argument('--auto', action='store_true',
                   help='With --teleop: measure the blocks at the initial pose and press the W10 human key '
                        'sequence automatically (docs/W11/README.md#doc-auto-collect). Without --execute: plan only, '
                        'the robot is only queried with ?')
    p.add_argument('--wide', action='store_true',
                   help='--auto: also pick blocks beyond the 277 mm reach of the initial height. Such a target is '
                        'approached at Z 150.72 (16 keys down, then Y, X, down) and the arm returns at that height '
                        '(Mirobot_data/W11/COLLECT_WIDE.md). Targets inside the 277 mm keep the usual path')
    p.add_argument('--yes', action='store_true',
                   help='--auto: do not wait for Enter. A good measurement runs at once; a failed one is measured '
                        'again a few times and then cancelled. Esc and F10 still work')
    p.add_argument('--start-on-motion', action='store_true',
                   help='With --teleop: start recording at the first robot motion command instead of F8 '
                        '(end unchanged: 3 s after the first upward Z command after the grip)')
    p.add_argument('--close-z', type=float, default=70.72,
                   help='--auto: closing Z in mm, one of 230.72 - 5k (default 70.72, decision D6)')
    p.add_argument('--mapping-gcode', type=Path, help='Coordinate mapping header only; not executed in teleop mode')
    p.add_argument('--color-profile', type=Path, help='Fixed Classic Mini correction; raw PNG remains unmodified')
    p.add_argument('--layout', type=Path, help='Manually measured initial paper coordinates JSON (cm)')
    p.add_argument('--layout-photo', type=Path, help='Initial-layout PNG/JPEG, overriding the template photo path')
    p.add_argument('--port', help='Robot serial device, e.g. /dev/serial/by-id/... (not the D405)')
    p.add_argument('--execute', action='store_true', help='Execute G-code; omission means validate only')
    p.add_argument('--gripper-seconds', type=float, default=1.0, help='Measured servo transition/hold seconds')
    p.add_argument('--auto-stop-seconds', type=float, default=3.0, help='Recording tail after post-Close upward Z command')
    p.add_argument('--pickup-timeout', type=float, default=15.0)
    p.add_argument('--episode-timeout', type=float, default=120.0)
    p.add_argument('--initial-s', type=float, default=40, help='Actual gripper command before capture')
    p.add_argument('--open-s', type=float, default=40)
    p.add_argument('--closed-s', type=float, default=60)
    a = p.parse_args()
    if a.seconds <= 0 or a.gripper_seconds <= 0 or a.open_s == a.closed_s:
        p.error('Positive durations and distinct open/closed S values required.')
    if not all(__import__('math').isfinite(v) and v > 0 for v in
               (a.auto_stop_seconds, a.pickup_timeout, a.episode_timeout)):
        p.error('Auto-stop and timeout durations must be finite positive seconds.')
    if a.start_on_motion and not a.teleop:
        p.error('--start-on-motion needs --teleop (the robot commands start the recording).')
    if a.external_color_profile and not a.external_serial:
        p.error('--external-color-profile requires --external-serial.')
    if a.external_serial and (not a.serial or a.serial == a.external_serial):
        p.error('--external-serial needs --serial (the wrist D405), and the two serials must differ.')
    layout_inputs = None
    if a.layout_photo and not a.layout:
        p.error('--layout-photo requires --layout with all three measured block centres.')
    if a.layout:
        from .layout_record import load_capture_layout
        try:
            layout_inputs = load_capture_layout(a.layout, a.color, a.layout_photo)
        except (OSError, ValueError, KeyError) as error:
            p.error(f'Invalid layout: {error}')
    entries = None
    if (a.homing or a.no_homing) and not a.teleop:
        p.error('--homing / --no-homing only apply to --teleop.')
    if a.homing and a.no_homing:
        p.error('Choose either --homing or the default (no homing), not both.')
    plan_only = a.auto and not a.execute
    if (a.wide or a.yes) and not a.auto:
        p.error('--wide and --yes only apply to --auto.')
    if a.auto:
        if not a.teleop:
            p.error('--auto runs the teleop controller; add --teleop.')
        if a.layout or a.layout_photo or a.homing:
            p.error('--auto measures the layout itself and never homes; drop --layout/--layout-photo/--homing.')
        from .auto_pick import close_z_steps
        try:
            close_z_steps(a.close_z)
        except ValueError as error:
            p.error(str(error))
        if a.out is not None and a.out.exists():
            p.error(f'{a.out} already exists; move it to trash/<week>/ first (Mirobot_data/README.md).')
    if a.teleop:
        if a.gcode or not a.reference or not a.mapping_gcode:
            p.error('--teleop requires --reference and --mapping-gcode; do not pass --gcode.')
        if not a.execute and not a.auto:
            print('Teleop launch requires --execute. Homing is skipped unless --homing is given.')
            return
        if os.name == 'posix' and not sys.stdin.isatty():
            p.error('Teleop needs an interactive terminal; use SSH with -t or VS Code terminal.')
        ref = json.loads(a.reference.read_text(encoding='utf-8').splitlines()[0])['meta']
        if ref['seed'] != a.seed or ref['task'] != a.color:
            p.error('Reference seed/task differ from --seed/--color.')
    if a.gcode:
        from .robot_capture import validate_gcode
        entries = validate_gcode(a.gcode)
        import re
        for _, command in entries:
            match = re.fullmatch(r'M4\s+S(\d+(?:\.\d+)?)', command, re.I)
            if match and not min(a.open_s, a.closed_s) <= float(match.group(1)) <= max(a.open_s, a.closed_s):
                p.error('G-code gripper S is outside --open-s/--closed-s endpoints.')
        print(f'Validated {len(entries)} commands, absolute coordinates, Z >= 66 mm.')
        if not a.execute:
            print('Validation only. Add --execute to capture and run the robot.')
            return
        if not a.reference:
            p.error('--reference is required for robot capture.')
        ref = json.loads(a.reference.read_text(encoding='utf-8').splitlines()[0])['meta']
        if ref['seed'] != a.seed or ref['task'] != a.color:
            p.error('Reference seed/task differ from --seed/--color.')
    elif a.execute and not a.teleop:
        p.error('--execute requires --gcode.')

    if (a.teleop or entries) and (a.execute or a.auto) and not a.port:
        if os.name == 'nt':
            a.port = 'COM3' if a.teleop else 'COM4'
        else:
            p.error('Specify the robot serial device with --port /dev/serial/by-id/...')
    if a.preview and sys.platform.startswith('linux') and not (
            os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
        p.error('No GUI display. Remove --preview when capturing over headless SSH.')

    import cv2
    import numpy as np
    import pyrealsense2 as rs
    devices = list(rs.context().query_devices())
    if a.list:
        print(f'RealSense devices: {len(devices)}')
        for dev in devices:
            print(dev.get_info(rs.camera_info.name), dev.get_info(rs.camera_info.serial_number))
            for sensor in dev.query_sensors():
                profiles = sorted({(v.as_video_stream_profile().width(), v.as_video_stream_profile().height(),
                                    v.fps(), str(v.format())) for v in sensor.get_stream_profiles()
                                   if v.stream_type() == rs.stream.color})
                for row in profiles:
                    print('  RGB profile:', row)
        return
    d405 = {d.get_info(rs.camera_info.serial_number) for d in devices if 'D405' in d.get_info(rs.camera_info.name)}
    candidates = [s for s in sorted(d405) if not a.serial or s == a.serial]
    if len(candidates) != 1:
        p.error(f'Expected one D405, found {len(candidates)}. Check USB / --serial / --list.')
    serial_number = candidates[0]
    if a.external_serial and a.external_serial not in d405:
        p.error(f'External D405 {a.external_serial} not connected (found {sorted(d405)}).')
    from .capture_storage import (EXTERNAL_FOLDER, WRIST_FOLDER, clear_take, compact_trials, next_trial_name,
                                  reserve_episode, reserve_trial, write_image)
    from .color_calibration import load_profile

    def checked_profile(path, serial):
        if not path:
            return None
        loaded = load_profile(path)
        if (loaded['camera_serial'] != serial or
                (loaded['width'], loaded['height'], loaded['fps']) != (a.width, a.height, a.fps)):
            raise ValueError(f'Colour profile {path} camera / resolution / fps differs from D405 {serial} '
                             f'{a.width}x{a.height}@{a.fps}.')
        return loaded
    # Check both profiles before any folder is created.
    color_profile = checked_profile(a.color_profile, serial_number)
    external_profile = checked_profile(a.external_color_profile, a.external_serial)
    if plan_only:
        # Nothing is recorded: work in a temporary folder so the real --execute run can use --out.
        import tempfile
        name = a.out.name if a.out else 'plan'
        if a.trial_root:
            if a.trial_root.is_dir():
                compact_trials(a.trial_root, start=a.first_trial)
            name = next_trial_name(a.trial_root, a.color, a.first_trial)
            print(f'trial: --execute would record {a.trial_root / name}', flush=True)
        a.out, a.trial_root = Path(tempfile.mkdtemp(prefix='auto_plan_')) / name, None
    if a.trial_root:
        a.out = reserve_trial(a.trial_root, a.color, start=a.first_trial)
    elif a.out is None:
        a.out = reserve_episode(a.out_root or Path(__file__).resolve().parents[1] / 'data' / 'raw')
    else:
        a.out.mkdir(parents=True, exist_ok=False)  # never overwrite an episode
    print('Recording folder:', a.out, flush=True)
    source_gcode = a.mapping_gcode if a.teleop else a.gcode
    if source_gcode:
        shutil.copyfile(source_gcode, a.out / 'source.gcode')
        shutil.copyfile(a.reference, a.out / 'reference.jsonl')
    # One camera: rgb/ + frames.jsonl at the top (as before). Two cameras: one folder per camera.
    two = bool(a.external_serial)
    streams = [Stream('wrist', serial_number, a.out / WRIST_FOLDER if two else a.out, color_profile)]
    if two:
        streams.append(Stream('external', a.external_serial, a.out / EXTERNAL_FOLDER, external_profile))
    for stream, profile_path in zip(streams, (a.color_profile, a.external_color_profile)):
        (stream.folder / 'rgb').mkdir(parents=True)
        if profile_path:
            shutil.copyfile(profile_path, stream.folder / 'color_profile.json')
    wrist = streams[0]
    clock_ns = time.perf_counter_ns()
    from datetime import datetime
    meta = dict(format='w9-d405/1', clock='perf_counter_ns, shared process', clock_ns=clock_ns,
                recorded_at=datetime.now().astimezone().isoformat(timespec='seconds'),  # local wall time
                serial=serial_number, color=a.color, seed=a.seed, gripper_seconds=a.gripper_seconds,
                initial_s=a.initial_s, open_s=a.open_s, closed_s=a.closed_s,
                real_success=None, complete=False, robot=bool(entries or a.teleop), teleop=a.teleop,
                width=a.width, height=a.height, fps=a.fps, timestamp_basis='host receipt; NOT exposure time',
                robot_port=a.port,
                packages={n: importlib.metadata.version(n) for n in
                          ['pyrealsense2', 'numpy', 'opencv-python', 'pyserial', 'h5py']})
    camera_docs = {}
    if two:
        # Same process clock and the same recording on/off for both cameras (multicamera_dataset.md).
        meta['cameras'] = {s.name: dict(folder=s.folder.name, serial=s.serial,
                                        review_mp4=f'{s.folder.name}/{s.folder.name}.mp4') for s in streams}
        for stream in streams:
            camera_docs[stream.name] = dict(
                camera=stream.name, serial=stream.serial,
                role='wrist (forearm) view; block measurement' if stream is wrist else 'fixed external view',
                width=a.width, height=a.height, fps_requested=a.fps, frames='frames.jsonl', images='rgb/',
                color_profile='color_profile.json' if stream.color_profile else None,
                clock='perf_counter_ns, shared process; t_s = seconds since ../metadata.json clock_ns',
                timestamp_basis='host receipt; NOT exposure time', review_mp4=f'{stream.folder.name}.mp4')
    if a.teleop:
        meta['homing'] = '$H at start and q exit' if a.homing else 'skipped; initial-pose move only'
        meta['discarded_takes'] = 0  # RESET count; robot.jsonl has a capture_reset mark for each
    meta_path = a.out / 'metadata.json'
    def save_meta():
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding='utf-8')
    save_meta()
    if layout_inputs is not None:
        from .layout_record import create_layout
        coordinates, photo = layout_inputs
        create_layout(a.out, coordinates, photo, target=a.color)
    stop = threading.Event()
    recording = threading.Event()  # one switch for every camera: they start and stop together
    from .recording_controls import RecordingControls
    controls = RecordingControls() if a.teleop else None
    if not a.teleop:
        recording.set()
    errors = queue.Queue()
    preview_title = 'D405 live - recording controls' if a.teleop else 'D405 - Esc stops capture'
    latest = None
    if a.auto:
        from .auto_pick import LatestFrame
        latest = LatestFrame()  # newest raw wrist frame for the block measurement at the initial pose
    latest_external = None
    if a.auto and a.wide and a.external_serial:
        from .auto_pick import LatestFrame
        latest_external = LatestFrame()  # --wide: blocks outside the wrist view are measured on the external camera
    def camera_loop(stream):
        log = None
        main_view = stream is wrist  # the preview window and the block measurement use the wrist camera only
        preview = a.preview and main_view
        try:
            if preview:
                cv2.namedWindow(preview_title)
                if controls:
                    cv2.setMouseCallback(preview_title, controls.mouse)
            log = (stream.folder / 'frames.jsonl').open('x', encoding='utf-8')
            index = 0
            while not stop.is_set():
                try:
                    request = stream.set_aside.get_nowait()
                except queue.Empty:
                    request = None
                if request is not None:
                    # RESET: delete the discarded take and restart numbering at 0.
                    log.close()
                    clear_take(stream.folder)
                    log = (stream.folder / 'frames.jsonl').open('x', encoding='utf-8')
                    index = 0
                    request['done'].set()
                frames = stream.pipe.wait_for_frames(2000)
                receipt_ns = time.perf_counter_ns()
                frame = frames.get_color_frame()
                if not frame:
                    continue
                image = np.asanyarray(frame.get_data())
                if main_view and latest is not None and not recording.is_set():
                    latest.update(receipt_ns, image)  # measured before F8 only; no extra work while saving
                if stream is not wrist and latest_external is not None and not recording.is_set():
                    latest_external.update(receipt_ns, image)
                if recording.is_set():
                    name = f'rgb/{index:08d}.png'
                    write_image(stream.folder / name, cv2.cvtColor(image, cv2.COLOR_RGB2BGR))
                    log.write(json.dumps(dict(file=name, t_s=(receipt_ns-clock_ns)/1e9,
                                             device_ms=frame.get_timestamp(),
                                             domain=str(frame.get_frame_timestamp_domain()),
                                             number=frame.get_frame_number())) + '\n')
                    log.flush()
                    stream.first_recorded_frame.set()
                    index += 1
                stream.ready.set()
                if preview:
                    from .color_calibration import apply_rgb
                    view = cv2.cvtColor(apply_rgb(image, color_profile), cv2.COLOR_RGB2BGR)
                    cv2.imshow(preview_title, controls.draw(view) if controls else view)
                    if cv2.waitKey(1) & 0xff == 27:
                        stop.set()
        except Exception as e:
            errors.put(RuntimeError(f'{stream.name} D405 {stream.serial}: {type(e).__name__}: {e}'))
            stop.set()
        finally:
            if log is not None:
                log.close()
            if preview:
                cv2.destroyAllWindows()
    try:
        for stream in streams:
            info = open_stream(rs, stream, a.width, a.height, a.fps)
            if stream is wrist:
                meta.update(info)  # top-level fields stay the wrist camera's, as in one-camera recordings
            size = (info['intrinsics']['width'], info['intrinsics']['height'])
            if size != (a.width, a.height):  # both cameras must deliver the same, requested resolution
                raise RuntimeError(f'{stream.name} D405 {stream.serial} delivers {size[0]}x{size[1]}, '
                                   f'not {a.width}x{a.height}.')
            if two:
                camera_docs[stream.name].update(info)
                (stream.folder / 'camera.json').write_text(
                    json.dumps(camera_docs[stream.name], indent=2, ensure_ascii=False), encoding='utf-8')
            save_meta()
        for stream in streams:
            stream.thread = threading.Thread(target=camera_loop, args=(stream,), name=f'd405-{stream.name}')
            stream.thread.start()
        for stream in streams:
            if not stream.ready.wait(10) or stop.is_set():
                raise RuntimeError(f'{stream.name} D405 {stream.serial} did not become ready.')
        if plan_only:
            from .auto_pick import plan_only_report
            print(plan_only_report(a.port, latest, a.color, a.close_z, a.gripper_seconds, a.out, wide=a.wide),
                  flush=True)
            return
        if a.teleop:
            from .teleop import run
            def start_recording():
                for stream in streams:
                    stream.first_recorded_frame.clear()  # every take (also after RESET) waits for its own frame
                recording.set()
                for stream in streams:
                    if not stream.first_recorded_frame.wait(5) or stop.is_set():
                        raise RuntimeError(f'{stream.name} D405 did not save a frame after recording started.')
            def discard_take():
                recording.clear()  # RESET: stop saving frames of the discarded take
                meta['discarded_takes'] += 1
                requests = [dict(number=meta['discarded_takes'], done=threading.Event()) for _ in streams]
                for stream, request in zip(streams, requests):
                    stream.set_aside.put(request)  # each camera thread deletes its own discarded frames
                for stream, request in zip(streams, requests):
                    if not request['done'].wait(10) or stop.is_set():
                        raise RuntimeError(f'{stream.name} D405 did not clear the discarded take.')
            meta['teleop_recording_mode'] = 'buttons_or_f8_f9_after_initial_idle'
            meta['recording_start'] = 'first_motion_command' if a.start_on_motion else 'f8'
            keyboard = physical = None
            session_options = {}
            if a.auto:
                from .auto_pick import AutoKeyboard, PhysicalKeys, frame_measure, write_auto_layout
                try:
                    physical = PhysicalKeys() if os.name == 'nt' else None  # Esc stop, F10 RESET
                except Exception as error:  # e.g. no desktop to hook keys in (SSH session)
                    if not a.yes:
                        raise
                    print(f'AUTO --yes: Esc/F10 keys are not available here ({type(error).__name__}: {error}).',
                          flush=True)
                keyboard_options = {}
                if a.wide:  # keyword only when asked, so a run without --wide builds the same objects as before
                    from .auto_pick import FAR_RETURN
                    keyboard_options['wide'] = True
                    session_options['far_return'] = FAR_RETURN
                if a.yes:
                    from .auto_pick import ask_unattended
                    keyboard_options['ask'] = ask_unattended()
                keyboard = AutoKeyboard(a.color, frame_measure(latest, latest_external), close_z=a.close_z,
                                        gripper_seconds=a.gripper_seconds, physical=physical,
                                        start_on_motion=a.start_on_motion,
                                        on_layout=lambda doc, rgb, plan: write_auto_layout(a.out, doc, rgb, plan),
                                        **keyboard_options)
                meta['teleop_recording_mode'] = 'auto_virtual_keyboard'
                print('AUTO: keys come from the plan, not the keyboard. Esc stops, F10/RESET discards the take.')
            else:
                print('Live preview during homing. After initial Idle: START/F8, STOP/F9, '
                      'RESET discards the take, q saves and exits.')
            if len(streams) > 1:
                print(f'Cameras: wrist {serial_number} -> {WRIST_FOLDER}/, external {a.external_serial} -> '
                      f'{EXTERNAL_FOLDER}/ (same start/stop).', flush=True)
            try:
                run(a.out, clock_ns, stop, a.initial_s, port=a.port, controls=controls,
                    on_start=start_recording, on_end=recording.clear,
                    on_reset=discard_take, skip_homing=not a.homing,
                    auto_stop_seconds=a.auto_stop_seconds, pickup_timeout=a.pickup_timeout,
                    episode_timeout=a.episode_timeout, closed_s=a.closed_s, keyboard=keyboard,
                    start_on_motion=a.start_on_motion, **session_options)
            finally:
                if keyboard is not None:
                    meta['auto_collect'] = keyboard.summary()
                if physical is not None:
                    physical.close()
        elif entries:
            from .robot_capture import run_robot
            run_robot(a.port, entries, a.out, clock_ns, stop, a.gripper_seconds, a.initial_s)
        else:
            stop.wait(a.seconds)
        if stop.is_set():
            raise RuntimeError('Capture interrupted before completion.')
        meta['complete'] = True
    except BaseException as e:
        meta['error'] = f'{type(e).__name__}: {e}'
        raise
    finally:
        stop.set()
        for stream in streams:
            if stream.thread:
                stream.thread.join(timeout=5)
        for stream in streams:
            if stream.pipe is not None:
                stream.pipe.stop()
        if not errors.empty():
            meta['complete'] = False
            meta['error'] = str(errors.get())
        result_path = a.out / 'capture_result.json'
        if result_path.exists():
            meta.update(json.loads(result_path.read_text(encoding='utf-8')))
        if a.teleop and meta.get('termination_status') in ('task_failed', 'abnormal', 'timeout'):
            meta['complete'] = False
            meta.setdefault('error', meta.get('termination_reason'))
        save_meta()
    if not meta['complete']:
        raise RuntimeError(meta.get('error', 'Incomplete capture'))
    print('Saved:', a.out, '(real_success still needs review)')
    from .preview import create_review
    if two:
        from .preview import shared_fps
        fps = shared_fps([s.folder for s in streams])  # same resolution and same MP4 frame rate
        for stream in streams:
            create_review(stream.folder, out=stream.folder / f'{stream.folder.name}.mp4', fps=fps)
    else:
        create_review(a.out)


if __name__ == '__main__':
    main()
