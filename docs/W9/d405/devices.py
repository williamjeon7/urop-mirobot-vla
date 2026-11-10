"""List robot serial ports and RealSense USB identities without moving hardware."""
from __future__ import annotations

import argparse
import json


def inspect_devices():
    report = dict(robot_serial_ports=[], realsense_cameras=[], errors=[])
    try:
        from serial.tools import list_ports
        for port in list_ports.comports():
            if (port.vid is not None or port.pid is not None or
                    port.device.upper().startswith('COM') or
                    port.device.startswith(('/dev/ttyUSB', '/dev/ttyACM'))):
                report['robot_serial_ports'].append({
                    key: getattr(port, key, None) for key in
                    ('device', 'description', 'hwid', 'vid', 'pid', 'serial_number', 'location')})
    except ImportError:
        report['errors'].append('pyserial is missing; use the W9 capture environment.')
    try:
        import pyrealsense2 as rs
        for device in rs.context().query_devices():
            row = {}
            for key in ('name', 'serial_number', 'physical_port', 'usb_type_descriptor'):
                info = getattr(rs.camera_info, key, None)
                row[key] = device.get_info(info) if info is not None and device.supports(info) else None
            report['realsense_cameras'].append(row)
    except ImportError:
        report['errors'].append('pyrealsense2 is missing; use the W9 capture environment.')
    except (RuntimeError, OSError) as error:
        report['errors'].append(f'RealSense device lookup failed: {error}')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--robot-port', default='COM3')
    parser.add_argument('--camera-serial', help='Required D405 serial; default accepts any connected D405')
    parser.add_argument('--camera-only', action='store_true',
                        help='Camera-only laptop: ignore the robot port in the report and --check')
    parser.add_argument('--check', action='store_true', help='Fail if the selected robot/camera is not connected')
    args = parser.parse_args()
    report = inspect_devices()
    d405 = [c for c in report['realsense_cameras'] if 'D405' in (c['name'] or '')]
    report['selected_camera_serial'] = args.camera_serial
    report['camera_found'] = any(args.camera_serial in (None, c['serial_number']) for c in d405)
    if not args.camera_only:
        report['selected_robot_port'] = args.robot_port
        report['robot_found'] = any(p['device'] == args.robot_port for p in report['robot_serial_ports'])
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if args.check and not (report['camera_found'] and (args.camera_only or report['robot_found'])):
        parser.exit(1, 'Connect the D405' + ('' if args.camera_only else ' and robot') +
                    ' USB to this PC' + ('' if args.camera_only else ' and select its robot serial port') + '.\n')


if __name__ == '__main__':
    main()
