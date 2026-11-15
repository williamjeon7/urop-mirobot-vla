"""다음 학습 데이터(b32 다시 학습)용 블록 배치를 넓은 범위에서 뽑는다.

usage: python docs/W11/plan_train_layouts_wide.py <배치 수, 예: 90> <시드> [out.json] [out.png]
범위 (매트 가로 · 세로 cm, 블록 중심):
- 팔이 잡는 높이에서 닿는 곳: 베이스에서 반경 R_IN ~ R_OUT mm (지금은 추정 134 ~ 299; verify_place_range.py 실측이 나오면 바꾼다)
- 초기 자세 손목 카메라가 보는 곳: 가로 -20.6 ~ 21.4, 세로 9 ~ 41 (common/block_layout 보정으로 화면 모서리를 매트에 투영)
- 둘 다 가장자리에서 MARGIN 만큼 안쪽 (블록 반 변 1 cm + 여유)
규칙: 블록끼리 7 cm 이상. 색마다 자리가 범위 전체에 고르게 퍼지게 (이미 뽑힌 같은 색 자리와 가장 먼 후보를 고른다).
W10 학습 배치 범위(가로 -10~14, 세로 18~27) 안과 밖이 넓이 비율대로 섞인다.
"""
import itertools
import json
import math
import random
import sys
from pathlib import Path

R_IN, R_OUT = 134.0, 299.0          # mm
BASE = (0.4, 0.3)                   # 매트 (가로, 세로) cm, plot_workspace_range.mm_to_paper(0, 0)
CAM_G, CAM_S = (-20.6, 21.4), (9.2, 40.9)
MARGIN, GAP = 1.5, 7.0
COLORS = ("red", "green", "blue")


def ok(p):
    g, s = p
    r = math.hypot(g - BASE[0], s - BASE[1]) * 10
    return (R_IN + MARGIN * 10 <= r <= R_OUT - MARGIN * 10 and CAM_G[0] + MARGIN <= g <= CAM_G[1] - MARGIN
            and CAM_S[0] + MARGIN <= s <= CAM_S[1] - MARGIN and s >= BASE[1])


SPOTS = [(g / 2, s / 2) for g in range(-44, 45) for s in range(0, 84) if ok((g / 2, s / 2))]


def plan(n, seed):
    rng = random.Random(seed)
    used = {c: [] for c in COLORS}
    lays = []
    for _ in range(n):
        best = None
        for _ in range(400):
            lay = {c: rng.choice(SPOTS) for c in COLORS}
            if min(math.dist(lay[a], lay[b]) for a, b in itertools.combinations(COLORS, 2)) < GAP:
                continue
            # 같은 색 기존 자리와 가장 가까운 거리의 최솟값을 키운다 (고르게 퍼지게)
            score = min(min((math.dist(lay[c], q) for q in used[c]), default=99) for c in COLORS)
            if best is None or score > best[0]:
                best = (score, lay)
        lay = best[1]
        for c in COLORS:
            used[c].append(lay[c])
        lays.append(lay)
    return lays


def main():
    n, seed = int(sys.argv[1]), int(sys.argv[2])
    here = Path(__file__).resolve().parent
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else here / "data/train_layouts_wide.json"
    png = Path(sys.argv[4]) if len(sys.argv) > 4 else here / "data/train_layouts_wide.png"
    lays = plan(n, seed)
    doc = {"seed": seed, "format": "[가로, 세로] cm, 블록 중심", "region": dict(r_mm=[R_IN, R_OUT], cam_g=CAM_G, cam_s=CAM_S,
                                                                          margin_cm=MARGIN, gap_cm=GAP),
           "layouts": {f"W{i + 1}": {c: list(l[c]) for c in COLORS} for i, l in enumerate(lays)}}
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    inside = sum(-10 <= l[c][0] <= 14 and 18 <= l[c][1] <= 27 for l in lays for c in COLORS)
    print(out, f"{n} 배치 = {3 * n} 회, W10 범위 안 {inside} / 밖 {3 * n - inside}, 후보 자리 {len(SPOTS)}")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib import font_manager
        plt.rcParams["axes.unicode_minus"] = False
        for f in ("/mnt/c/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/malgun.ttf"):
            if Path(f).exists():
                font_manager.fontManager.addfont(f)
                plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name()
        fig, ax = plt.subplots(figsize=(10, 7), dpi=120)
        ax.scatter(*zip(*SPOTS), s=3, c="#ddd", label="둘 수 있는 자리 (0.5 cm 간격)")
        for c, col in zip(COLORS, ("#d62728", "#2ca02c", "#1f77b4")):
            ax.scatter([l[c][0] for l in lays], [l[c][1] for l in lays], s=22, c=col, edgecolors="k", lw=0.4, label=c)
        ax.add_patch(plt.Rectangle((-10, 18), 24, 9, fc="none", ec="#e6550d", lw=2, label="W10 학습 범위"))
        ax.plot(*BASE, "o", ms=12, c="#444")
        ax.set_xlim(-32, 32)
        ax.set_ylim(42, -2)
        ax.set_aspect("equal")
        ax.grid(alpha=0.3)
        ax.set_xlabel("가로 (cm)")
        ax.set_ylabel("세로 (cm)")
        ax.set_title(f"다음 학습 배치 추천 {n}개 ({3 * n}회), 시드 {seed}")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=5, fontsize=8)
        fig.tight_layout()
        fig.savefig(png)
        print(png)
    except ImportError:
        pass


if __name__ == "__main__":
    main()
