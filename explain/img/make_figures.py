"""explain/ 문서에 넣는 그림 두 장을 만든다 (11/17).

usage: cosmos-policy/.venv/bin/python explain/img/make_figures.py <TEST1 사진 폴더>
       cosmos-policy/.venv/bin/python explain/img/make_figures.py --aug      # 증강 예시만
       cosmos-policy/.venv/bin/python explain/img/make_figures.py --inputs <TEST1 사진 폴더>   # 추론 입력 예
  <TEST1 사진 폴더>: 로봇 노트북 Mirobot_data/W12/TEST1/T1_red 에서 가져온 사진 네 장
  (wrist_auto_layout.png = wrist_camera/auto_layout.png, wrist_last.png = wrist_camera/rgb/00000190.png,
   external_first.png = external_camera/rgb/00000000.png, external_last.png = external_camera/rgb/00000190.png)

만드는 것:
  explain/img/녹화_한_개_T31_빨강.jpg   — 녹화 하나의 처음과 끝 (손목 · 외부 카메라)
  explain/img/가동_범위_빠진_영역.jpg    — docs/W11/data/workspace_range.png 에 빠진 영역 ①–④ 표시
  explain/img/외부_사진_증강_예.jpg      — 학습 때 외부 사진에 걸리는 증강 (--aug)
  explain/img/추론_입력_예.jpg           — 실행 때 모델이 받는 두 사진과 지시문 · 로봇 상태 (--inputs)
"""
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
