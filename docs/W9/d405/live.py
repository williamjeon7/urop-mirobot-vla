"""Show the connected D405 RGB (optionally depth) live. Nothing is saved; no robot motion."""
from __future__ import annotations

import argparse
import sys
import time


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--serial', help='D405 serial; required if more than one D405 is connected')
    p.add_argument('--width', type=int, default=640)
    p.add_argument('--height', type=int, default=480)
    p.add_argument('--fps', type=int, default=30)
    p.add_argument('--depth', action='store_true', help='Also show the depth stream next to RGB')
    p.add_argument('--color-profile', type=str,
                   help='Apply a Classic Mini RGB correction to the view (camera settings are not changed)')
    a = p.parse_args()

    import cv2
    import numpy as np
    import pyrealsense2 as rs

    devices = [d for d in rs.context().query_devices() if 'D405' in d.get_info(rs.camera_info.name)
               and (not a.serial or d.get_info(rs.camera_info.serial_number) == a.serial)]
    if len(devices) != 1:
        sys.exit(f'Expected one D405, found {len(devices)}. Check USB, close RealSense Viewer, or pass --serial.')
    serial = devices[0].get_info(rs.camera_info.serial_number)

    profile = None
    if a.color_profile:
        from .color_calibration import apply_rgb, load_profile
        profile = load_profile(a.color_profile)

    pipe, config = rs.pipeline(), rs.config()
    config.enable_device(serial)
    config.enable_stream(rs.stream.color, a.width, a.height, rs.format.rgb8, a.fps)
    if a.depth:
        config.enable_stream(rs.stream.depth, a.width, a.height, rs.format.z16, a.fps)
    pipe.start(config)
    align = rs.align(rs.stream.color) if a.depth else None
    colorizer = rs.colorizer() if a.depth else None
    title = f'D405 {serial} live  (q / Esc: quit)'
    print(f'D405 {serial}: {a.width}x{a.height}@{a.fps}. Press q or Esc in the window to quit.')
    last, shown, rate = time.perf_counter(), 0, 0.0
    try:
        while True:
            frames = pipe.wait_for_frames(5000)
            if align is not None:
                frames = align.process(frames)
            color = frames.get_color_frame()
            if not color:
                continue
            rgb = np.asanyarray(color.get_data())
            if profile is not None:
                rgb = apply_rgb(rgb, profile)
            view = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
            if a.depth:
                depth = frames.get_depth_frame()
                if depth:
                    view = np.hstack([view, np.asanyarray(colorizer.colorize(depth).get_data())[:, :, ::-1]])
            shown += 1
            now = time.perf_counter()
            if now - last >= 1.0:
                rate, shown, last = shown / (now - last), 0, now
            cv2.putText(view, f'{rate:.1f} fps', (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.imshow(title, view)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord('q'), 27) or cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
                break
    finally:
        pipe.stop()
        cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
