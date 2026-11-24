"""W12 놓기 학습 배치 P1–P20 의 블록 자리 60개를 한 그림에 찍는다 (팀원 B 평가 배치 고르기용, 11/23).

배치표: Mirobot_data/W12/COLLECT_PLACE.md "블록 놓는 자리" (가로, 세로 cm, 열 순서 빨강 · 초록 · 파랑).
그림 방향: 로봇 뒤에서 본 방향. 가로 + 가 왼쪽, 세로는 로봇에서 멀어지는 쪽(위).
로봇이 닿는 한계(세로 15 이하 못 닿음)는 docs/W9/d405/auto_pick.py plan_pick 으로 로봇 없이 계산한 값.

usage: cosmos-policy/.venv/bin/python docs/W12/data/plot_place_positions.py [--layout "노랑=-9,16 초록=4,14 파랑=6,24"]
"""
import argparse
import math
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

P = {
    "P1": [(-13, 23), (-9, 17), (5, 18)], "P2": [(12, 17), (-10, 21), (-16, 17)], "P3": [(-9, 17), (2, 18), (-13, 24)],
    "P4": [(-15, 18), (-4, 17), (13, 17)], "P5": [(-13, 20), (13, 17), (7, 22)], "P6": [(5, 17), (-13, 17), (-3, 18)],
    "P7": [(-11, 22), (7, 21), (0, 17)], "P8": [(1, 18), (-13, 23), (8, 18)], "P9": [(-7, 26), (8, 19), (-15, 20)],
    "P10": [(6, 21), (-15, 19), (-5, 17)], "P11": [(7, 17), (-9, 19), (7, 25)], "P12": [(10, 18), (0, 17), (-13, 20)],
    "P13": [(-5, 17), (10, 17), (-14, 17)], "P14": [(-2, 17), (5, 17), (-11, 17)], "P15": [(-15, 22), (-4, 19), (7, 20)],
    "P16": [(3, 18), (-11, 24), (9, 22)], "P17": [(-16, 20), (11, 21), (-9, 17)], "P18": [(10, 20), (-11, 17), (-16, 22)],
    "P19": [(8, 21), (-16, 18), (-11, 24)], "P20": [(13, 19), (-7, 26), (-14, 22)],
}
COLORS = ("빨강", "초록", "파랑")
STYLE = {"빨강": ("#d23f3f", "o"), "초록": ("#23945a", "^"), "파랑": ("#2f66c8", "s"), "노랑": ("#d9a400", "D")}
PLACE = (0, 25)
INK, MUTED, GRID = "#222222", "#6b6b6b", "#e3e3e3"


def parse_layout(text):
    out = {}
    for part in (text or "").split():
        name, xy = part.split("=")
        g, s = (float(v) for v in xy.split(","))
        out[name] = (g, s)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--layout", default="", help='지금 놓은 배치, 예: "노랑=-9,16 초록=4,14 파랑=6,24" (가로,세로)')
    ap.add_argument("--layout-name", default="지금 배치 A")
    ap.add_argument("--out", type=Path, default=Path(__file__).with_name("place_P1_P20_positions.png"))
    a = ap.parse_args()

    plt.rcParams["font.family"] = "UnDotum"
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(10.5, 6.4), dpi=150)
    fig.patch.set_facecolor("white")

    # 로봇이 닿지 못하는 띠, 학습 범위, 놓을 자리와 7 cm 원 (범위와 원은 범례에 적는다)
    ax.axhspan(9, 15.1, color="#f1f1f1", zorder=0)
    ax.text(18.5, 12.5, "로봇이 닿지 못함 (세로 15 이하)", color=MUTED, fontsize=9, ha="left", va="center")
    ax.add_patch(Rectangle((-16, 17), 29, 9, fill=False, ls="--", lw=1.2, ec="#8a8a8a", zorder=1))
    ax.add_patch(Circle(PLACE, 7, fill=False, ls=":", lw=1.2, ec="#8a8a8a", zorder=1))
    ax.plot(*PLACE, marker="*", ms=16, mfc="#ffffff", mec=INK, mew=1.4, zorder=5, ls="none")
    ax.text(PLACE[0], PLACE[1] - 1.0, "놓을 자리", color=INK, fontsize=9, ha="center", va="top", zorder=5)

    # 같은 자리에 여러 블록이 있으면 작게 벌려 그린다
    groups = defaultdict(list)
    for name, spots in P.items():
        for color, xy in zip(COLORS, spots):
            groups[xy].append((name, color))
    for (g, s), items in groups.items():
        n = len(items)
        for i, (name, color) in enumerate(items):
            dg, ds = (0.0, 0.0) if n == 1 else (0.45 * math.cos(2 * math.pi * i / n), 0.45 * math.sin(2 * math.pi * i / n))
            hexc, mk = STYLE[color]
            ax.plot(g + dg, s + ds, marker=mk, ms=8, mfc=hexc, mec="white", mew=1.0, ls="none", zorder=3)

    # 범례: P1–P20 세 색, 지금 놓은 배치(빈 모양, 좌표), 놓을 자리, 학습 범위, 7 cm 원
    for color in COLORS:
        hexc, mk = STYLE[color]
        ax.plot([], [], marker=mk, ms=8, mfc=hexc, mec="white", ls="none", label=f"P1–P20 {color} (20개)")
    for color, (g, s) in parse_layout(a.layout).items():
        hexc, mk = STYLE[color]
        ax.plot(g, s, marker=mk, ms=12, mfc="none", mec=hexc, mew=2.2, ls="none", zorder=6,
                label=f"{a.layout_name} {color} ({g:g}, {s:g})")
    ax.plot([], [], marker="*", ms=12, mfc="white", mec=INK, ls="none", label="놓을 자리 (0, 25)")
    ax.plot([], [], ls="--", lw=1.2, color="#8a8a8a", label="학습 범위 가로 -16 ~ 13, 세로 17 ~ 26")
    ax.plot([], [], ls=":", lw=1.2, color="#8a8a8a", label="놓을 자리에서 7 cm")
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=9, labelcolor=INK)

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
    ax.set_title("W12 놓기 학습 배치 P1–P20 블록 자리 60개", color=INK, fontsize=13, loc="left", pad=22)
    ax.text(0, 1.015, "로봇 뒤에서 본 방향. 같은 자리에 겹친 블록은 조금 벌려 그렸다. 좌표는 (가로, 세로) cm. 배치표: Mirobot_data/W12/COLLECT_PLACE.md",
            transform=ax.transAxes, color=MUTED, fontsize=8.5, ha="left", va="bottom")
    ax.annotate("로봇 쪽", xy=(0, 9.2), xytext=(0, 10.6), color=MUTED, fontsize=9, ha="center",
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=1))

    fig.tight_layout()
    fig.savefig(a.out, facecolor="white")
    print(a.out)


if __name__ == "__main__":
    main()
