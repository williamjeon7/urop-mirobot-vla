"""로봇 노트북에서: 외부 D405 실시간 화면 위에 W11 학습 때 화면의 윤곽선을 겹쳐 보여 준다 (docs/W11/RUN_TWO_VIEW.md 2-2).

배경: 11/13 외부 카메라가 수집 때보다 원본 약 10 px 어긋나 있었다. 숫자만 보고 돌리기 어려워, 하늘색 기준 윤곽선이
실제 로봇 · 매트 윤곽에 겹치도록 눈으로 맞춘다. 이 파일과 기준 사진(external_reference.png)만 있으면 돈다
(cv2 · numpy · pyrealsense2). 아무것도 저장하지 않고 로봇에 명령을 보내지 않는다.

    python tools/align_external_view.py      # 저장소에서: 기준 사진 docs/W11/data/external_reference.png (LFS 아님)

노트북 연결 프로그램(robot.policy_bridge)이 켜져 있으면 카메라를 열 수 없다 — 먼저 끈다.
키: q / Esc 끝, b 기준 사진 반투명 겹치기 켜고 끄기, e 윤곽선 켜고 끄기.
기준: data/hdf5_w11 90개 녹화의 첫 장면 원본(640×480)을 평균한 것. 블록은 흐려지고 고정 배경이 남는다. 로봇은 초기 자세에 둔다.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np

SERIAL = "262422270733"            # W11 외부 D405 (data/hdf5_w11/external_color_profile.json)
ROI = (140, 40, 540, 440)          # 모델이 잘라 쓰는 부분 (docs/W9/d405/export_real_hdf5.py EXTERNAL_ROI)
TOLERANCE_PX = 1.5                 # 원본 px. 256 기준 약 1 px


def find_reference(given):
    here = Path(__file__).resolve().parent
    for path in ([Path(given)] if given else []) + [here / "external_reference.png",
                                                     here.parent / "docs/W11/data/external_reference.png"]:
        if path.is_file():
            return path
    raise SystemExit("external_reference.png 를 찾지 못했다 — 이 파일과 같은 폴더에 두거나 --reference 로 준다")


def shift(reference_gray, live_gray):
    """ROI 안에서 지금 화면 내용이 기준보다 얼마나 옮겨졌나 (원본 px, dx>0 = 오른쪽, dy>0 = 아래)."""
    x0, y0, x1, y1 = ROI
    (dx, dy), response = cv2.phaseCorrelate(reference_gray[y0:y1, x0:x1], live_gray[y0:y1, x0:x1])
    return dx, dy, response


def advice(dx, dy):
    """(창에 쓸 영어, 터미널에 쓸 한국어). 카메라 뒤에서 렌즈 방향으로 볼 때. 화면 내용은 카메라와 반대로 움직인다."""
    en, ko = [], []
    if abs(dx) > TOLERANCE_PX:
        en.append(f"turn camera {'RIGHT' if dx > 0 else 'LEFT'}")
        ko.append(f"카메라를 {'오른' if dx > 0 else '왼'}쪽으로 조금 (화면 내용이 {'왼' if dx > 0 else '오른'}쪽으로 {abs(dx):.0f} px 가야 함)")
    if abs(dy) > TOLERANCE_PX:
        en.append(f"tilt camera {'DOWN' if dy > 0 else 'UP'}")
        ko.append(f"카메라를 {'아래로 숙이기' if dy > 0 else '위로 들기'} (화면 내용이 {'위' if dy > 0 else '아래'}로 {abs(dy):.0f} px 가야 함)")
    if not en:
        return "ALIGNED - fix it here", "맞음 — 이 자리에서 고정"
    return " / ".join(en), " / ".join(ko)


def draw(live_bgr, reference_bgr, reference_edges, show_edges, show_blend, dx, dy, text):
    view = cv2.addWeighted(live_bgr, .5, reference_bgr, .5, 0) if show_blend else live_bgr.copy()
    if show_edges:
        view[reference_edges > 0] = (255, 255, 0)              # 하늘색 = 학습 때 윤곽
    x0, y0, x1, y1 = ROI
    cv2.rectangle(view, (x0, y0), (x1, y1), (0, 255, 255), 1)  # 노랑 = 모델이 보는 부분
    ok = text.startswith("ALIGNED")
    cv2.rectangle(view, (0, 0), (639, 26), (0, 0, 0), -1)
    cv2.putText(view, f"dx {dx:+5.1f}  dy {dy:+5.1f} px  ->  {text}", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, .5,
                (0, 255, 0) if ok else (0, 200, 255), 1, cv2.LINE_AA)
    return view


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--reference", help="기준 사진 (기본: 이 파일 옆 external_reference.png)")
    p.add_argument("--serial", default=SERIAL)
    a = p.parse_args()
    import pyrealsense2 as rs

    reference = cv2.imread(str(find_reference(a.reference)))
    if reference is None or reference.shape != (480, 640, 3):
        raise SystemExit("기준 사진은 640×480 이어야 한다")
    reference_gray = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY).astype(np.float32)
    reference_edges = cv2.Canny(cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY), 50, 150)
    pipe, config = rs.pipeline(), rs.config()
    config.enable_device(a.serial)
    config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
    try:
        pipe.start(config)
    except RuntimeError as error:
        raise SystemExit(f"외부 D405 {a.serial} 를 열 수 없다 ({error}). 노트북 연결 프로그램이 켜져 있으면 끈다:\n"
                         "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object CommandLine -like "
                         "'*robot.policy_bridge*' | ForEach-Object { Stop-Process -Id $_.ProcessId }")
    title = "external D405 alignment (q: quit, b: blend, e: edges)"
    show_edges, show_blend, n, last = True, False, 0, None
    try:
        while True:
            frames = pipe.wait_for_frames(5000)
            live = np.asanyarray(frames.get_color_frame().get_data()).copy()
            n += 1
            if n % 10 == 1:   # 3번/초 정도만 잰다
                dx, dy, _ = shift(reference_gray, cv2.cvtColor(live, cv2.COLOR_BGR2GRAY).astype(np.float32))
                text, korean = advice(dx, dy)
                if korean != last:
                    print(f"dx {dx:+5.1f}  dy {dy:+5.1f} px → {korean}", flush=True)
                    last = korean
            cv2.imshow(title, draw(live, reference, reference_edges, show_edges, show_blend, dx, dy, text))
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27) or cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
                break
            if key == ord("b"):
                show_blend = not show_blend
            if key == ord("e"):
                show_edges = not show_edges
    finally:
        pipe.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
