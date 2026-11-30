"""로봇 노트북에서: 외부 D405 실시간 화면 위에 W11 학습 때 화면의 윤곽선을 겹쳐 보여 준다 (docs/W11/README.md#doc-run-two-view 2-2).

배경: 11/13 외부 카메라가 수집 때보다 원본 약 10 px 어긋나 있었다. 숫자만 보고 돌리기 어려워, 하늘색 기준 윤곽선이
실제 로봇 · 매트 윤곽에 겹치도록 눈으로 맞춘다. 이 파일과 기준 사진(external_reference.png)만 있으면 돈다
(cv2 · numpy · pyrealsense2). 아무것도 저장하지 않고 로봇에 명령을 보내지 않는다.

    python tools/align_external_view.py      # 저장소에서: 기준 사진 docs/W11/data/external_reference.png (LFS 아님)

노트북 연결 프로그램(robot.policy_bridge)이 켜져 있으면 카메라를 열 수 없다 — 먼저 끈다.
키: q / Esc 끝, b 기준 사진 반투명 겹치기 켜고 끄기, e 윤곽선 켜고 끄기, a 윤곽선 전부 / 특징만 바꾸기.
11/17: 기본은 특징 윤곽만 — 책상 가장자리 · 로봇 베이스 · 카메라 팔 같은 긴 윤곽(하늘색)과 초록 테이프(보라). 매트 격자는 뺀다.
어긋남은 특징점(ORB)으로 이동 · 회전 · 크기를 함께 재고, 화면 네 모서리가 움직인 평균이 10 px(--tol) 안이면 맞음으로 본다.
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
CORNER_OK_PX = 10.0                # 11/17: 네 모서리 평균 이동이 이 안이면 맞음 (--tol 로 바꾼다). 학습 녹화끼리 0.5 px.
                                   # 학습 증강(무작위 90% 자르기 · ±5° 회전)이 원본 화면 약 ±10 px 흔들림을 이미 보여 준다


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


def key_contours(reference_bgr, top=8, min_len=180):
    """11/17: 맞출 때 볼 윤곽만 — 흐리게 한 뒤 강한 경계 중 긴 것 top 개(매트 격자 · 잔무늬는 빠진다)와 초록 테이프."""
    gray = cv2.cvtColor(reference_bgr, cv2.COLOR_BGR2GRAY)
    edges = cv2.dilate(cv2.Canny(cv2.GaussianBlur(gray, (9, 9), 0), 60, 160), np.ones((3, 3), np.uint8))
    lines, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    lines = sorted([c for c in lines if cv2.arcLength(c, False) >= min_len], key=lambda c: -cv2.arcLength(c, False))[:top]
    lines = [cv2.approxPolyDP(c, 2.0, False) for c in lines]
    tape = cv2.inRange(cv2.cvtColor(reference_bgr, cv2.COLOR_BGR2HSV), (45, 90, 40), (90, 255, 200))
    tape = cv2.morphologyEx(tape, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    tapes, _ = cv2.findContours(tape, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return lines, [c for c in tapes if cv2.contourArea(c) > 400]


_ORB = cv2.ORB_create(2000)


def pose_shift(reference_gray8, live_gray8):
    """11/17: 특징점으로 기준 → 지금 닮음 변환. (모서리 평균 px, 가운데 dx, dy, 회전°, 크기) 또는 None."""
    kr, dr = _ORB.detectAndCompute(reference_gray8, None)
    kl, dl = _ORB.detectAndCompute(live_gray8, None)
    if dr is None or dl is None:
        return None
    m = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(dr, dl)
    if len(m) < 30:
        return None
    pr = np.float32([kr[x.queryIdx].pt for x in m])
    pl = np.float32([kl[x.trainIdx].pt for x in m])
    M, inliers = cv2.estimateAffinePartial2D(pr, pl, method=cv2.RANSAC, ransacReprojThreshold=3)
    if M is None or inliers.sum() < 30:
        return None
    h, w = reference_gray8.shape
    corners = np.float32([[0, 0], [w, 0], [0, h], [w, h]])
    moved = corners @ M[:, :2].T + M[:, 2]
    centre = np.float32([w / 2, h / 2]) @ M[:, :2].T + M[:, 2]
    return (float(np.linalg.norm(moved - corners, axis=1).mean()), float(centre[0] - w / 2), float(centre[1] - h / 2),
            float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))), float(np.hypot(M[0, 0], M[1, 0])))


def pose_advice(corner, dx, dy, angle, scale):
    """(창 영어, 터미널 한국어). 회전 · 크기는 화면 내용이 어떻게 바뀌었는지로 적는다."""
    if corner <= CORNER_OK_PX:
        return "ALIGNED - fix it here", f"맞음 — 이 자리에서 고정 (모서리 평균 {corner:.1f} px, 기준 {CORNER_OK_PX:g} px)"
    en, ko = [], []
    if abs(dx) > TOLERANCE_PX:
        en.append(f"turn {'RIGHT' if dx > 0 else 'LEFT'}")
        ko.append(f"카메라를 {'오른' if dx > 0 else '왼'}쪽으로 (화면 내용이 {abs(dx):.0f} px {'오른' if dx > 0 else '왼'}쪽에 있음)")
    if abs(dy) > TOLERANCE_PX:
        en.append(f"tilt {'DOWN' if dy > 0 else 'UP'}")
        ko.append(f"카메라를 {'아래로 숙이기' if dy > 0 else '위로 들기'} (화면 내용이 {abs(dy):.0f} px {'아래' if dy > 0 else '위'}에 있음)")
    if abs(angle) > 0.3:
        en.append(f"roll {angle:+.1f}deg")
        ko.append(f"화면 내용이 {'시계' if angle > 0 else '반시계'} 방향으로 {abs(angle):.1f}° 돌아감 — 윤곽선을 보며 카메라를 반대로 돌리기")
    if abs(scale - 1) > 0.01:
        en.append("move BACK" if scale > 1 else "move CLOSER")
        ko.append(f"화면 내용이 {abs(scale - 1) * 100:.0f}% {'크게' if scale > 1 else '작게'} 보임 — 카메라를 {'뒤로 빼기' if scale > 1 else '앞으로 당기기'}")
    return " / ".join(en) or f"corner {corner:.1f}px", " / ".join(ko) or f"모서리 평균 {corner:.1f} px"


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


def draw(live_bgr, reference_bgr, reference_edges, show_edges, show_blend, dx, dy, text, key=None):
    view = cv2.addWeighted(live_bgr, .5, reference_bgr, .5, 0) if show_blend else live_bgr.copy()
    if show_edges and key is not None:                         # 11/17 기본: 특징 윤곽만
        cv2.drawContours(view, key[0], -1, (255, 255, 0), 2)  # 하늘색 = 학습 때 긴 윤곽
        cv2.drawContours(view, key[1], -1, (255, 0, 255), 2)  # 보라 = 학습 때 초록 테이프
    elif show_edges:
        view[reference_edges > 0] = (255, 255, 0)              # 하늘색 = 학습 때 윤곽 (전부)
    x0, y0, x1, y1 = ROI
    cv2.rectangle(view, (x0, y0), (x1, y1), (0, 255, 255), 1)  # 노랑 = 모델이 보는 부분
    ok = "ALIGNED" in text
    lines = text.split(" -> ") if text.startswith("corner") else [f"dx {dx:+5.1f}  dy {dy:+5.1f} px  ->  {text}"]
    cv2.rectangle(view, (0, 0), (639, 8 + 18 * len(lines)), (0, 0, 0), -1)
    for i, line in enumerate(lines):   # 11/17: 숫자 한 줄, 고칠 방향 한 줄
        cv2.putText(view, line, (6, 18 + 18 * i), cv2.FONT_HERSHEY_SIMPLEX, .5,
                    (0, 255, 0) if ok else (0, 200, 255), 1, cv2.LINE_AA)
    return view


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--reference", help="기준 사진 (기본: 이 파일 옆 external_reference.png)")
    p.add_argument("--serial", default=SERIAL)
    p.add_argument("--tol", type=float, default=CORNER_OK_PX, help="맞음으로 볼 모서리 평균 이동 (원본 px, 기본 10)")
    a = p.parse_args()
    globals()["CORNER_OK_PX"] = a.tol
    import pyrealsense2 as rs

    reference = cv2.imread(str(find_reference(a.reference)))
    if reference is None or reference.shape != (480, 640, 3):
        raise SystemExit("기준 사진은 640×480 이어야 한다")
    reference_gray = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY).astype(np.float32)
    reference_edges = cv2.Canny(cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY), 50, 150)
    reference_gray8 = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY)
    key = key_contours(reference)
    pipe, config = rs.pipeline(), rs.config()
    config.enable_device(a.serial)
    config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
    try:
        pipe.start(config)
    except RuntimeError as error:
        raise SystemExit(f"외부 D405 {a.serial} 를 열 수 없다 ({error}). 노트북 연결 프로그램이 켜져 있으면 끈다:\n"
                         "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object CommandLine -like "
                         "'*robot.policy_bridge*' | ForEach-Object { Stop-Process -Id $_.ProcessId }")
    title = "external D405 alignment (q: quit, b: blend, e: edges, a: all/key edges)"
    show_edges, show_blend, show_all, n, last = True, False, False, 0, None
    try:
        while True:
            frames = pipe.wait_for_frames(5000)
            live = np.asanyarray(frames.get_color_frame().get_data()).copy()
            n += 1
            if n % 10 == 1:   # 3번/초 정도만 잰다
                live_gray8 = cv2.cvtColor(live, cv2.COLOR_BGR2GRAY)
                pose = pose_shift(reference_gray8, live_gray8)   # 11/17: 이동 · 회전 · 크기
                if pose is not None:
                    corner, dx, dy, angle, scale = pose
                    text, korean = pose_advice(corner, dx, dy, angle, scale)
                    text = f"corner {corner:4.1f}px rot {angle:+.1f} x{scale:.3f} -> {text}"
                    korean = f"모서리 평균 {corner:5.1f} px | {korean}"
                else:          # 특징점이 모자라면 예전처럼 이동만
                    dx, dy, _ = shift(reference_gray, live_gray8.astype(np.float32))
                    text, korean = advice(dx, dy)
                if korean != last:
                    print(f"dx {dx:+5.1f}  dy {dy:+5.1f} px → {korean}", flush=True)
                    last = korean
            cv2.imshow(title, draw(live, reference, reference_edges, show_edges, show_blend, dx, dy, text,
                                   None if show_all else key))
            pressed = cv2.waitKey(1) & 0xFF
            if pressed in (ord("q"), 27) or cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
                break
            if pressed == ord("b"):
                show_blend = not show_blend
            if pressed == ord("e"):
                show_edges = not show_edges
            if pressed == ord("a"):
                show_all = not show_all
    finally:
        pipe.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
