"""explain/ 문서에 넣는 그림을 만든다 (11/17, 11/18 두 장 추가).

usage: cosmos-policy/.venv/bin/python explain/img/make_figures.py <TEST1 사진 폴더>
       cosmos-policy/.venv/bin/python explain/img/make_figures.py --aug      # 증강 예시만
       cosmos-policy/.venv/bin/python explain/img/make_figures.py --inputs <TEST1 사진 폴더>   # 추론 입력 예
       cosmos-policy/.venv/bin/python explain/img/make_figures.py --wrist-view   # 손목 화면 범위 (카메라 보정으로 계산)
       cosmos-policy/.venv/bin/python explain/img/make_figures.py --rearrange <collect_console.log>   # 재배치 실패 자리
  <TEST1 사진 폴더>: 로봇 노트북 Mirobot_data/W12/TEST1/T1_red 에서 가져온 사진 네 장
  (wrist_auto_layout.png = wrist_camera/auto_layout.png, wrist_last.png = wrist_camera/rgb/00000190.png,
   external_first.png = external_camera/rgb/00000000.png, external_last.png = external_camera/rgb/00000190.png)

만드는 것:
  explain/img/녹화_한_개_T31_빨강.jpg   — 녹화 하나의 처음과 끝 (손목 · 외부 카메라)
  explain/img/가동_범위_빠진_영역.jpg    — docs/W11/data/workspace_range.png 에 빠진 영역 ①–④ 표시
  explain/img/외부_사진_증강_예.jpg      — 학습 때 외부 사진에 걸리는 증강 (--aug)
  explain/img/추론_입력_예.jpg           — 실행 때 모델이 받는 두 사진과 지시문 · 로봇 상태 (--inputs)
  explain/img/손목_화면_범위.jpg         — 학습 배치 그림 위에 초기 자세 손목 카메라 범위 (--wrist-view)
  explain/img/재배치_실패_자리.jpg       — W12 재배치가 블록을 집으러 간 자리와 결과 (--rearrange <collect_console.log>)
"""
import json
import sys
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
for f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "C:/Windows/Fonts/malgun.ttf"):
    if Path(f).exists():
        font_manager.fontManager.addfont(f)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name()
        break


def save_jpg(fig, out):
    png = out.with_suffix(".tmp.png")
    fig.savefig(png, dpi=110, bbox_inches="tight")
    plt.close(fig)
    cv2.imwrite(str(out), cv2.imread(str(png)), [cv2.IMWRITE_JPEG_QUALITY, 85])
    png.unlink()
    print(out, out.stat().st_size // 1024, "KB")


def recording_panel(src):
    rgb = lambda name: cv2.cvtColor(cv2.imread(str(src / name)), cv2.COLOR_BGR2RGB)  # noqa: E731
    panels = [("wrist_auto_layout.png", "① 손목 카메라 · 녹화 전 (블록 위치를 잰 사진)"),
              ("external_first.png", "② 외부 카메라 · 녹화 시작"),
              ("external_last.png", "③ 외부 카메라 · 녹화 끝 (빨강을 들어 올림)"),
              ("wrist_last.png", "④ 손목 카메라 · 녹화 끝 (집기 검사에 쓰는 사진)")]
    fig, axes = plt.subplots(2, 2, figsize=(11, 8.6))
    for ax, (name, title) in zip(axes.flat, panels):
        ax.imshow(rgb(name))
        ax.set_title(title, fontsize=12)
        ax.axis("off")
    fig.suptitle("녹화 하나: 11/16 TEST1, 배치 T31 빨강 (원격 시작)", fontsize=14)
    fig.tight_layout()
    save_jpg(fig, HERE / "녹화_한_개_T31_빨강.jpg")


def range_regions():
    img = plt.imread(REPO / "docs/W11/data/workspace_range.png")
    # 그림 픽셀 ↔ 매트 cm: 가로 0 = x 745, 세로 0 = y 243, 1 cm = 20.83 px (눈금에서 읽음)
    px = lambda g, s: (745 + 20.83 * g, 243 + 20.83 * s)  # noqa: E731
    fig, ax = plt.subplots(figsize=(13, 10.2))
    ax.imshow(img)
    ax.axis("off")
    labels = [((-19, 5), (-27, -4.5), "① 베이스 옆 왼쪽"),
              ((-3, 15.4), (-6, 7.5), "② 앞쪽 안쪽 띠"),
              ((-23, 13), (-31, 9), "③ 먼 왼쪽"),
              ((14.2, 17.5), (19, 9), "④ 케이블 선 앞")]
    for target, text, label in labels:
        ax.annotate(label, xy=px(*target), xytext=px(*text), fontsize=15, color="#b2182b", weight="bold",
                    bbox=dict(boxstyle="round", fc="white", ec="#b2182b", alpha=0.9),
                    arrowprops=dict(arrowstyle="->", color="#b2182b", lw=2.2))
    save_jpg(fig, HERE / "가동_범위_빠진_영역.jpg")


if __name__ == "__main__" and len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
    recording_panel(Path(sys.argv[1]))
    range_regions()


def augmentation_examples(seed=3):
    """explain/img/외부_사진_증강_예.jpg — 학습 때 외부 사진에 걸리는 증강(cosmos apply_image_aug, stronger) 네 번."""
    import torch
    sys.path.insert(0, str(REPO / "cosmos-policy"))
    from cosmos_policy.datasets.dataset_utils import apply_image_aug
    ref = cv2.cvtColor(cv2.imread(str(REPO / "docs/W11/data/external_reference.png")), cv2.COLOR_BGR2RGB)
    roi = cv2.resize(ref[40:440, 140:540], (256, 256), interpolation=cv2.INTER_AREA)   # 학습 입력 (ROI 400 → 256)
    torch.manual_seed(seed)
    fig, axes = plt.subplots(1, 5, figsize=(16, 3.6))
    axes[0].imshow(roi)
    axes[0].set_title("학습 입력 (증강 전)", fontsize=11)
    for ax in axes[1:]:
        img = torch.from_numpy(roi).permute(2, 0, 1)[:, None]   # (C, T=1, H, W) — 학습 코드가 받는 모양
        out = apply_image_aug(img, stronger=True)[:, 0].permute(1, 2, 0).numpy()
        ax.imshow(out)
        ax.set_title("증강 한 번", fontsize=11)
    for ax in axes:
        ax.axis("off")
    fig.suptitle("외부 사진 학습 증강: 90% 무작위 자르기 · ±5° 회전 · 밝기/대비/채도/색 흔들기 (T1–T30 평균 사진)", fontsize=12)
    fig.tight_layout()
    save_jpg(fig, HERE / "외부_사진_증강_예.jpg")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "--aug":
    augmentation_examples()


def policy_inputs(src):
    """explain/img/추론_입력_예.jpg — 실행할 때 모델이 받는 두 사진 (TEST1 T31 빨강 첫 장면을 학습과 같은 전처리로)."""
    sys.path.insert(0, str(REPO))
    from docs.W9.d405.color_calibration import load_profile
    from tools.policy_obs import external_from_rgb, wrist_from_rgb
    rgb = lambda name: cv2.cvtColor(cv2.imread(str(src / name)), cv2.COLOR_BGR2RGB)  # noqa: E731
    wrist = wrist_from_rgb(rgb("wrist_auto_layout.png"), load_profile(REPO / "docs/W9/data/calibration/classic_mini.json"))
    ext = external_from_rgb(rgb("external_first.png"), load_profile(REPO / "data/hdf5_w11/external_color_profile.json"))
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), gridspec_kw=dict(width_ratios=[1, 1, 1.1]))
    axes[0].imshow(wrist)
    axes[0].set_title("① 손목 카메라 256×256", fontsize=12)
    axes[1].imshow(ext)
    axes[1].set_title("② 외부 카메라 256×256 (ROI 400 → 256)", fontsize=12)
    axes[2].text(0.02, 0.62, '③ 지시문\n"pick up the red block on the table"', fontsize=12, va="center")
    axes[2].text(0.02, 0.30, "④ 로봇 상태 9개\n손가락 2 · 위치 3 · 자세(쿼터니언) 4", fontsize=12, va="center")
    for ax in axes:
        ax.axis("off")
    fig.suptitle("실행(추론) 때 모델이 받는 것 — 블록 좌표는 없다", fontsize=14)
    fig.tight_layout()
    save_jpg(fig, HERE / "추론_입력_예.jpg")


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[1] == "--inputs":
    policy_inputs(Path(sys.argv[2]))


def wrist_view_on_layouts():
    """explain/img/손목_화면_범위.jpg — docs/W11/data/train_layouts_wide.png 위에 초기 자세 손목 카메라가 보는 범위 (11/18).
    카메라 보정(common.block_layout: 내부 파라미터 + 11/02 매트 격자로 맞춘 자세)으로 화면 테두리를 매트에 투영한다.
    블록 위치 측정은 화면 위쪽 185줄(세로 약 29 너머)을 버리므로 그 줄 아래만 쓴다. 블록을 잴 수 있는 곳은
    2 cm 블록의 아랫면 네 모서리(매트 높이)와 윗면 네 모서리(2 cm 높이)가 모두 그 화면 안에 드는 중심이다."""
    import importlib.util
    import numpy as np
    from matplotlib.path import Path as MPath
    sys.path.insert(0, str(REPO))
    from common.block_layout import CALIBRATION, PAPER_X_SHIFT_CM, load_camera, pixel_to_paper
    spec = importlib.util.spec_from_file_location("plan_wide", REPO / "docs/W11/plan_train_layouts_wide.py")
    plan = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(plan)
    doc = json.load(open(REPO / "docs/W11/data/train_layouts_wide.json", encoding="utf-8"))
    train = [{c: tuple(v[c]) for c in plan.COLORS} for v in doc["layouts"].values()]

    K, R, t = load_camera()
    off = CALIBRATION["offset_cm"]

    def outline(top_row, height, left=0, right=639, bottom=479):   # 화면 테두리 → 매트 (가로, 세로) cm
        xs, ys = np.linspace(left, right, 60), np.linspace(top_row, bottom, 40)
        edge = ([(x, top_row) for x in xs] + [(right, y) for y in ys] + [(x, bottom) for x in xs[::-1]]
                + [(left, y) for y in ys[::-1]])
        pts = []
        for p in edge:
            x, y = pixel_to_paper(p, K, R, t, height)
            pts.append((y + off[1], x + off[0] + PAPER_X_SHIFT_CM))
        return np.array(pts)

    full = outline(0, 0.0)
    # 모델 손목 입력: 가운데 480×480 (tools/policy_obs.wrist_from_rgb) → 실행 때 가운데 넓이 90% (한 변 0.949)
    side = 480 * 0.9 ** 0.5
    a, b = 320 - side / 2, 320 + side / 2
    model_in = outline(240 - side / 2, 0.0, a, b, 240 + side / 2)
    floor, top = MPath(outline(185, 0.0)), MPath(outline(185, 2.0))
    half = 1.0
    corners = np.array([(-half, -half), (half, -half), (half, half), (-half, half)])
    gs = np.arange(-24, 24.01, 0.25)
    ss = np.arange(8, 32.01, 0.25)
    ok = np.zeros((len(ss), len(gs)), bool)
    for i, s in enumerate(ss):
        for j, g in enumerate(gs):
            c = corners + (g, s)
            ok[i, j] = floor.contains_points(c).all() and top.contains_points(c).all()

    colors = {"red": "#d62728", "green": "#2ca02c", "blue": "#1f77b4"}
    fig, ax = plt.subplots(figsize=(10, 6.4), dpi=130)
    ax.contourf(gs, ss, ok.astype(float), levels=[0.5, 1.5], colors=["#9ecae1"], alpha=0.35)
    ax.contour(gs, ss, ok.astype(float), levels=[0.5], colors=["#08519c"], linewidths=1.6)
    ax.plot(*np.vstack([full, full[:1]]).T, ls="--", c="#08519c", lw=1.0)
    ax.plot(*np.vstack([model_in, model_in[:1]]).T, ls="-.", c="#6a3d9a", lw=1.6)
    ax.scatter(*zip(*plan.SPOTS), s=4, c="#e3e3e3", marker="s", lw=0)
    ax.add_patch(plt.Rectangle((-10, 18), 24, 9, fc="none", ec="#e6550d", lw=1.8))
    for c, col in colors.items():
        ax.scatter([l[c][0] for l in plan.T], [l[c][1] for l in plan.T], s=16, facecolors="none", edgecolors=col, lw=0.8)
        ax.scatter([l[c][0] for l in train], [l[c][1] for l in train], s=30, c=col, edgecolors="k", lw=0.4)
    handles = [plt.Line2D([], [], ls="", marker="s", ms=4, c="#e3e3e3", label="블록을 둘 수 있는 최대 범위"),
               plt.Rectangle((0, 0), 1, 1, fc="none", ec="#e6550d", lw=1.8, label="T1–T30 이 덮은 범위"),
               plt.Line2D([], [], ls="", marker="o", ms=4, mfc="none", mec="#555", label="T1–T30 (이미 모음)"),
               plt.Line2D([], [], ls="", marker="o", ms=5, mfc="#888", mec="k", label="새 학습 배치 T31–T72"),
               plt.Rectangle((0, 0), 1, 1, fc="#9ecae1", alpha=0.6, ec="#08519c", lw=1.6,
                             label="초기 자세 손목 화면에서 블록을 잴 수 있는 곳 (블록 중심)"),
               plt.Line2D([], [], ls="--", c="#08519c", lw=1.0, label="손목 화면 전체가 비추는 매트 (측정에서 버리는 위쪽 포함)"),
               plt.Line2D([], [], ls="-.", c="#6a3d9a", lw=1.6, label="모델이 받는 손목 사진 (가운데 480×480 → 실행 때 가운데 90%)")]
    ax.plot(0.4, 0.3, "o", ms=12, c="#444")
    ax.set_xlim(-25, 25)
    ax.set_ylim(32, 8)
    ax.set_aspect("equal")
    ax.grid(alpha=0.3)
    ax.set_xlabel("가로 (cm, + = 로봇 기준 왼쪽)")
    ax.set_ylabel("세로 (cm, 로봇에서 멀어지는 쪽)")
    ax.set_title("학습 배치와 초기 자세 손목 카메라 범위 (카메라 보정으로 계산)")
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=8.5)
    g_in = gs[ok.any(axis=0)]
    s_in = ss[ok.any(axis=1)]
    print(f"잴 수 있는 블록 중심: 가로 {g_in.min():.2f} ~ {g_in.max():.2f}, 세로 {s_in.min():.2f} ~ {s_in.max():.2f}")
    outside = [(l[c], c) for l in train for c in plan.COLORS
               if not ok[np.abs(ss - l[c][1]).argmin(), np.abs(gs - l[c][0]).argmin()]]
    print(f"T31–T72 블록 {len(train) * 3}개 중 손목 화면 밖 {len(outside)}개:", outside)
    print(f"모델 손목 입력이 보는 매트: 가로 {model_in[:, 0].min():.1f} ~ {model_in[:, 0].max():.1f}, 세로 {model_in[:, 1].min():.1f} ~ {model_in[:, 1].max():.1f}")
    inside = MPath(model_in)
    gone = [(l[c], c) for l in train for c in plan.COLORS if not inside.contains_points(corners + l[c]).all()]
    gone_t = [(l[c], c) for l in plan.T for c in plan.COLORS if not inside.contains_points(corners + l[c]).all()]
    print(f"모델 손목 입력에 블록이 다 안 들어가는 것: T31–T72 {len(gone)}/{len(train) * 3}, T1–T30 {len(gone_t)}/{len(plan.T) * 3}")
    fig.tight_layout()
    save_jpg(fig, HERE / "손목_화면_범위.jpg")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "--wrist-view":
    wrist_view_on_layouts()


def rearrange_fail_map(console_log):
    """explain/img/재배치_실패_자리.jpg — W12 수집 콘솔 기록(collect_console.log)에서 재배치가 블록을 집으러 간 자리와 결과 (11/18).
    console_log: 로봇 노트북 Mirobot_data/W12/collect_console.log 를 그대로 복사한 파일.
    이 기록은 UTF-8 한글이 cp949 로 한 번 잘못 읽힌 채 저장돼 있어 줄마다 되돌려 읽는다. 숫자만 쓴다.
    성공 = 다음 측정에서 그 블록이 목표 1.5 cm 안이거나 1 cm 넘게 움직였음. 실패 = 그대로이거나 정렬이 X 하한 밖으로 가 오류."""
    import math
    import re
    raw = Path(console_log).read_bytes().decode("utf-8-sig")
    lines = [l.encode("cp949", errors="replace").decode("utf-8", errors="replace") for l in raw.split("\n")]
    num = r"(-?\d+(?:\.\d+)?)"
    meas = re.compile(r"측정 (\d+): red ([\d.]+)cm/(-?\d+)° green ([\d.]+)cm/(-?\d+)° blue ([\d.]+)cm/(-?\d+)°")
    rows, last, cur = [], None, None
    for l in lines:
        if re.search(r"배치 (T\d+) 목표", l):
            last, cur = None, None
            continue
        m = meas.search(l)
        if m:
            d = dict(red=float(m.group(2)), green=float(m.group(4)), blue=float(m.group(6)))
            if cur is not None and "after" not in cur:
                cur["after"] = d[cur["color"]]
            last, cur = d, None
            continue
        m = re.match(r"^      (red|green|blue): \(.*?" + num + r", .*?" + num + r"\) \?\?\(", l)
        if m:
            cur = dict(color=m.group(1), src=(float(m.group(2)), float(m.group(3))), before=last[m.group(1)] if last else None)
            rows.append(cur)
            continue
        if "Target X" in l and "RuntimeError" in l and cur is not None and "after" not in cur:
            cur["after"] = "ERR"
    for r in rows:
        a, b = r.get("after"), r["before"]
        r["ok"] = None if a is None or b is None else (False if a == "ERR" else a <= 1.5 or abs(a - b) > 1.0)
    rows = [r for r in rows if r["ok"] is not None]
    ok = [r for r in rows if r["ok"]]
    lim = [r for r in rows if r.get("after") == "ERR"]
    miss = [r for r in rows if not r["ok"] and r.get("after") != "ERR"]
    fig, ax = plt.subplots(figsize=(10, 6.4), dpi=130)
    ax.add_patch(plt.Rectangle((-10, 18), 24, 9, fc="none", ec="#e6550d", lw=1.8, label="T1–T30 이 덮은 범위"))
    ax.scatter([r["src"][1] for r in ok], [r["src"][0] for r in ok], s=40, facecolors="none", edgecolors="#2ca02c", lw=1.4,
               label=f"집어서 옮김 {len(ok)}")
    ax.scatter([r["src"][1] for r in miss], [r["src"][0] for r in miss], s=46, marker="x", c="#d62728", lw=1.6,
               label=f"정렬 뒤 놓침 · 빈손 {len(miss)}")
    ax.scatter([r["src"][1] for r in lim], [r["src"][0] for r in lim], s=46, marker="^", c="#ff7f0e",
               label=f"정렬이 X 하한 밖으로 (명령 거부) {len(lim)}")
    ax.plot(0.4, 0.3, "o", ms=12, c="#444")
    ax.set_xlim(-25, 25)
    ax.set_ylim(32, 8)
    ax.set_aspect("equal")
    ax.grid(alpha=0.3)
    ax.set_xlabel("가로 (cm, + = 로봇 기준 왼쪽)")
    ax.set_ylabel("세로 (cm, 로봇에서 멀어지는 쪽)")
    ax.set_title(f"W12 재배치에서 블록을 집으러 간 자리 (11/17–18, 결과가 남은 {len(rows)}번)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=9)
    fig.tight_layout()
    save_jpg(fig, HERE / "재배치_실패_자리.jpg")
    print(f"성공 {len(ok)}, 놓침 {len(miss)}, X 하한 {len(lim)}")


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[1] == "--rearrange":
    rearrange_fail_map(sys.argv[2])
