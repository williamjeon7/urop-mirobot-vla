"""석환 놓기 모델 1 · 2 가 학습에서 본 블록 자리를 모델마다 한 그림으로 (11/23, docs/W12/README.md 의 '석환 놓기 모델 1, 2 노랑 섞기 평가' 5번).

데이터: docs/W12/data/train_block_positions.json (녹화마다 손목 사진으로 잰 blocks_mat_cm 를 배치별 평균, (가로, 세로) cm).
  모델 1 = LIBERO → 놓기 P1–P20 (20배치 × 블록 3 = 60점)
  모델 2 = LIBERO → W11 집기 T1–T30 (30배치 × 3 = 90점, W11 b32) → 놓기 P1–P20 (60점), 모두 150점
그림 방향: 로봇 뒤에서 본 방향. 가로 + 가 왼쪽, 세로는 로봇에서 멀어지는 쪽(위).

usage: cosmos-policy/.venv/bin/python docs/W12/data/plot_train_positions.py [--eval "노랑=-3,17 초록=-11,21 파랑=7,26"]
"""
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle  # noqa: E402

HERE = Path(__file__).resolve().parent
COLOR_KO = {"red": "빨강", "green": "초록", "blue": "파랑", "yellow": "노랑"}
STYLE = {"빨강": ("#d23f3f", "o"), "초록": ("#23945a", "^"), "파랑": ("#2f66c8", "s"), "노랑": ("#d9a400", "D")}
PLACE = (0, 25)
INK, MUTED, GRID = "#222222", "#6b6b6b", "#e3e3e3"


def points(layouts):
    for lid, blocks in layouts.items():
        for color, (g, s, _n) in blocks.items():
            yield lid, COLOR_KO[color], g, s


def parse_eval(text):
    out = {}
    for part in (text or "").split():
        name, xy = part.split("=")
        out[name] = tuple(float(v) for v in xy.split(","))
    return out


def draw(ax, sets, eval_layout, eval_name):
    ax.axhspan(9, 15.1, color="#f1f1f1", zorder=0)
    ax.text(18.5, 12.5, "로봇이 닿지 못함 (세로 15 이하)", color=MUTED, fontsize=9, ha="left", va="center")
    ax.add_patch(Circle(PLACE, 7, fill=False, ls=":", lw=1.2, ec="#8a8a8a", zorder=1))
    ax.plot(*PLACE, marker="*", ms=16, mfc="#ffffff", mec=INK, mew=1.4, zorder=5, ls="none")
    ax.text(PLACE[0], PLACE[1] - 1.0, "놓을 자리", color=INK, fontsize=9, ha="center", va="top", zorder=5)
    for label, layouts, filled in sets:
        for _lid, color, g, s in points(layouts):
            hexc, mk = STYLE[color]
            if filled:
                ax.plot(g, s, marker=mk, ms=8, mfc=hexc, mec="white", mew=1.0, ls="none", zorder=3, alpha=0.95)
            else:
                ax.plot(g, s, marker=mk, ms=8, mfc="none", mec=hexc, mew=1.3, ls="none", zorder=2, alpha=0.8)
    for color, (g, s) in eval_layout.items():
        ax.plot(g, s, marker="x", ms=13, mec=INK, mew=2.4, ls="none", zorder=6)
        ax.text(g - 0.8, s + 0.4, f"{color}", color=INK, fontsize=8.5, ha="left", va="bottom", zorder=6)

    # 범례
    for label, layouts, filled in sets:
        n = sum(1 for _ in points(layouts))
        for color in ("빨강", "초록", "파랑"):
            hexc, mk = STYLE[color]
            kw = dict(mfc=hexc, mec="white") if filled else dict(mfc="none", mec=hexc, mew=1.3)
            ax.plot([], [], marker=mk, ms=8, ls="none", label=f"{label} {color}", **kw)
        ax.plot([], [], ls="none", label=f"   ({label} 모두 {n}점)")
    if eval_layout:
        ax.plot([], [], marker="x", ms=10, mec=INK, mew=2.2, ls="none", label=f"{eval_name} (×)")
    ax.plot([], [], marker="*", ms=12, mfc="white", mec=INK, ls="none", label="놓을 자리 (0, 25)")
    ax.plot([], [], ls=":", lw=1.2, color="#8a8a8a", label="놓을 자리에서 7 cm")
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=8.5, labelcolor=INK)

    ax.set_xlim(19, -22)          # 가로 + 가 왼쪽 (로봇 뒤에서 본 방향)
    ax.set_ylim(9, 30)
    ax.set_aspect("equal")
    ax.set_xticks(range(-20, 19, 2))
    ax.set_yticks(range(10, 31, 2))
    ax.grid(color=GRID, lw=0.7, zorder=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#9a9a9a")
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.set_xlabel("가로 (cm)   ← + 로봇 기준 왼쪽", color=INK, fontsize=10)
    ax.set_ylabel("세로 (cm)   로봇에서 멀어지는 쪽 ↑", color=INK, fontsize=10)
    ax.annotate("로봇 쪽", xy=(0, 9.2), xytext=(0, 10.6), color=MUTED, fontsize=9, ha="center",
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", default="", help='평가 배치, 예: "노랑=-3,17 초록=-11,21 파랑=7,26" (가로,세로)')
    ap.add_argument("--eval-name", default="평가 배치 A (빨강 뺌)")
    a = ap.parse_args()
    data = json.loads((HERE / "train_block_positions.json").read_text(encoding="utf-8"))
    P, T = data["place_P1_P20"], data["w11_T1_T30"]
    ev = parse_eval(a.eval)
    plt.rcParams["font.family"] = "UnDotum"
    plt.rcParams["axes.unicode_minus"] = False
    figs = [
        ("place_train_positions_model1.png", "모델 1 (LIBERO → 놓기 60개) 이 학습에서 본 블록 자리",
         "놓기 P1–P20 의 블록 60개. 녹화마다 손목 사진으로 잰 위치를 배치별로 평균. 좌표는 (가로, 세로) cm, 로봇 뒤에서 본 방향",
         [("놓기 P1–P20", P, True)]),
        ("place_train_positions_model2.png", "모델 2 (LIBERO → W11 집기 90개 → 놓기 60개) 가 학습에서 본 블록 자리",
         "빈 모양 = W11 집기 T1–T30 (W11 b32 가 먼저 배운 것), 채운 모양 = 놓기 P1–P20. 같은 축, 같은 측정 방법",
         [("W11 집기 T1–T30", T, False), ("놓기 P1–P20", P, True)]),
    ]
    for name, title, sub, sets in figs:
        fig, ax = plt.subplots(figsize=(11, 6.4), dpi=150)
        fig.patch.set_facecolor("white")
        draw(ax, sets, ev, a.eval_name)
        ax.set_title(title, color=INK, fontsize=13, loc="left", pad=22)
        ax.text(0, 1.015, sub, transform=ax.transAxes, color=MUTED, fontsize=8.5, ha="left", va="bottom")
        fig.tight_layout()
        fig.savefig(HERE / name, facecolor="white")
        plt.close(fig)
        print(HERE / name)


if __name__ == "__main__":
    main()
