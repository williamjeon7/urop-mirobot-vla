"""W11 유효 batch 16 · 32 학습 loss 비교 그림 (논문 피겨 형식).

(a) update step 기준, (b) 본 샘플 수(step × batch) 기준. 옅은 점 = 5 update 마다 찍힌 한 배치 loss,
선 = 이동 평균(100 update 창). 세로 점선 = 체크포인트(1,000 · 2,000 · 3,000 step).

    cosmos-policy/.venv/bin/python docs/W11/plot_loss_b16_b32.py
    → docs/W11/data/loss_b16_b32.pdf, .png

matplotlib 은 cosmos-policy/.venv 에 있다 (시스템 python3 에는 없음).
"""
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LOG = str(ROOT / "outputs/cosmos_policy/w9_mirobot/w11_t01_t30_two_view_b{}_3000.log")
OUT = ROOT / "docs/W11/data/loss_b16_b32"
PAT = re.compile(r"(\d+) : iter_speed ([0-9.]+) seconds per iteration \| Loss: ([0-9.]+)")
WINDOW = 100  # update
CKPTS = (1000, 2000, 3000)
# 범주 색 1·2번 (dataviz 기본 팔레트) + 선 모양으로도 구분 (흑백 인쇄)
STYLE = {16: dict(color="#2a78d6", ls="-"), 32: dict(color="#eb6834", ls="--")}


def load(b):
    d = {}
    for it, _, loss in PAT.findall(Path(LOG.format(b)).read_text(errors="ignore")):
        d[int(it)] = float(loss)  # 같은 step 이 두 번 나오면 마지막 값
    steps = np.array(sorted(d))
    return steps, np.array([d[s] for s in steps])


def smooth(steps, loss):
    """step 기준 이동 평균 (창 WINDOW update, 끝 쪽은 있는 점만)."""
    return np.array([loss[(steps > s - WINDOW) & (steps <= s)].mean() for s in steps])


def main():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 9,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#888", "axes.linewidth": 0.6,
        "xtick.color": "#555", "ytick.color": "#555", "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "pdf.fonttype": 42,
    })
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.7), sharey=True, constrained_layout=True)
    data = {b: load(b) for b in (16, 32)}
    ymax = 0
    for ax, xkey in zip(axes, ("step", "samples")):
        for b, (steps, loss) in data.items():
            if len(steps) == 0:
                continue
            x = steps if xkey == "step" else steps * b / 1000
            st = STYLE[b]
            ax.scatter(x, loss, s=3, color=st["color"], alpha=0.18, linewidths=0, rasterized=True)
            sm = smooth(steps, loss)
            ax.plot(x, sm, color=st["color"], ls=st["ls"], lw=1.6, label=f"batch {b}")
            ymax = max(ymax, sm.max())
        if xkey == "step":
            for c in CKPTS:
                ax.axvline(c, color="#bbb", lw=0.6, ls=":", zorder=0)
            ax.set_xlabel("Update step")
            ax.set_title("(a) Loss vs. update step", loc="left")
            ax.set_xlim(0, 3100)
        else:
            ax.set_xlabel("Training samples seen (×10³)")
            ax.set_title("(b) Loss vs. samples seen (step × batch)", loc="left")
            ax.set_xlim(0, 100)
        ax.grid(axis="y", color="#e6e6e6", lw=0.6)
    axes[0].set_ylabel(f"Training loss ({WINDOW}-step moving avg.)")
    axes[0].set_ylim(0, ymax * 1.08)  # 평균선이 다 보이게 (옅은 점 몇 개는 위로 잘릴 수 있다)
    axes[0].legend(frameon=False, loc="upper right", handlelength=2.4)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(f"{OUT}.{ext}", dpi=300)
    for b, (steps, _) in data.items():
        print(f"b{b}: {len(steps)} points, last step {steps[-1] if len(steps) else '-'}")
    print(f"saved {OUT}.pdf, {OUT}.png")


if __name__ == "__main__":
    main()
