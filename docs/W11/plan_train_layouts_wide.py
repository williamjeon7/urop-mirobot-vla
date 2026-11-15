"""T31부터 모을 학습 데이터의 블록 배치를 "블록을 둘 수 있는 최대 범위" 안에서 뽑는다 (사용자 11/15).

usage: python docs/W11/plan_train_layouts_wide.py [시드 1] [out.json] [out.png]

범위 (블록 중심, 매트 가로 · 세로 cm). 11/15 블록을 팔 끝 한계까지 실제로 놓아 보며 쟀다
(docs/W11/verify_place_range.py, Mirobot_data/W11/WORKSPACE_RANGE.md):
- 잡는 높이(Z 70.72)에서 모든 방향 284–286 mm 까지 놓였다 → 반경 280 mm 까지 (5 mm 칸 반올림 뒤)
- X 145 mm 이상 (세로 15.5): 앞쪽 안쪽 한계 140 mm, 베이스 옆은 축 방향 키 경로로 못 간다
- Y -220 ~ 140 mm (가로 약 -21.3 ~ 14): -쪽은 경로가 꺾이는 (198.67, Y) 점의 도달 반경 299 mm, +쪽은 로봇 케이블
- 손목 화면 밖은 외부 카메라로 잰다 (common/block_layout.fill_from_external)

배치 고르는 규칙:
- T1–T30 에서 이미 모은 배치는 쓰지 않는다. 색마다 T1–T30 의 그 색 자리와 이미 고른 자리에서 가장 먼 후보를 고른다
  (그래서 T1–T30 이 덮은 가로 -10~14 · 세로 18~27 안쪽에는 비어 있던 자리만 들어간다)
- 블록끼리 7 cm 이상, T1–T30 · 평가(E1–E5, F1–F10) · 최적화(G1–G6, O1–O4) 배치와 배치 거리 4 cm 이상
- 학습 배치만 뽑는다 (검증 배치는 쓰지 않음, 사용자 11/15)
"""
import itertools
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIT_X, FIT_Y = (9.87, 292.7), (10.15, -3.6)   # docs/W9/d405/auto_pick.py
S_MIN, S_MAX, G_MIN, G_MAX, R_MAX = 16.5, 29.0, -20.5, 13.0, 270.0  # 한계에서 1 cm · 10 mm 안쪽: 재배치 오차(1.5 cm 허용)로 수집 한계를 넘지 않게 (11/15 T31 red X 143.67)
GAP, CFG = 7.0, 4.0
N_TRAIN = 42
COLORS = ("red", "green", "blue")
O = [{"red": (12, 20), "green": (3, 19), "blue": (-3, 24)}, {"red": (-6, 26), "green": (12, 24), "blue": (2, 25)},
     {"red": (-8, 20), "green": (9, 26), "blue": (1, 21)}, {"red": (6, 23), "green": (-5, 25), "blue": (12, 21)}]


def to_mm(g, s):
    return FIT_X[0] * (s - 30) + FIT_X[1], FIT_Y[0] * g + FIT_Y[1]


def in_range(g, s):
    # capture --wide 는 5 mm 칸으로 반올림한 닫는 점을 280 mm 와 비교한다 (auto_pick.plan_pick)
    x, y = to_mm(g, s)
    x, y = 198.67 + 5 * math.floor((x - 198.67) / 5 + 0.5), 5 * math.floor(y / 5 + 0.5)
    return S_MIN <= s <= S_MAX and G_MIN <= g <= G_MAX and math.hypot(x, y) <= R_MAX and x >= 145 and -220 <= y <= 140


SPOTS = [(g / 2, s / 2) for g in range(int(G_MIN * 2), int(G_MAX * 2) + 1)
         for s in range(int(S_MIN * 2), int(S_MAX * 2) + 1) if in_range(g / 2, s / 2)]


def load(name, key=None):
    d = json.load(open(HERE / "data" / name, encoding="utf-8"))
    d = d[key] if key else d
    return [{c: tuple(v[c]) for c in COLORS} for v in d.values()]


T = load("train_layouts_T1_T30.json")
AVOID = T + load("eval_layouts_15.json", "layouts") + load("tune_layouts_G.json", "layouts") + O
gap = lambda l: min(math.dist(l[a], l[b]) for a, b in itertools.combinations(COLORS, 2))  # noqa: E731
cfg = lambda a, b: max(math.dist(a[c], b[c]) for c in COLORS)  # noqa: E731


def pick(rng, n, used, avoid):
    out = []
    for _ in range(n):
        best = None
        for _ in range(3000):
            lay = {c: rng.choice(SPOTS) for c in COLORS}
            if gap(lay) < GAP or any(cfg(lay, a) < CFG for a in avoid + out):
                continue
            score = min(min((math.dist(lay[c], q) for q in used[c]), default=99.0) for c in COLORS)
            if best is None or score > best[0]:
                best = (score, lay)
        out.append(best[1])
        for c in COLORS:
            used[c].append(best[1][c])
    return out


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "data/train_layouts_wide.json"
    png = Path(sys.argv[3]) if len(sys.argv) > 3 else HERE / "data/train_layouts_wide.png"
    rng = random.Random(seed)
    used = {c: [t[c] for t in T] for c in COLORS}
    train = pick(rng, N_TRAIN, used, AVOID)
    names = [f"T{31 + i}" for i in range(len(train))]
    old = lambda p: -10 <= p[0] <= 14 and 18 <= p[1] <= 27  # noqa: E731
    doc = {"seed": seed, "format": "[가로, 세로] cm, 블록 중심 (가로 + = 로봇 기준 왼쪽)",
           "region": dict(s=[S_MIN, S_MAX], g=[G_MIN, G_MAX], r_mm=R_MAX, gap_cm=GAP, cfg_cm=CFG),
           "note": "이름은 수집 순서. 실제 녹화 폴더 번호는 수집 스크립트가 따로 적는다",
           "layouts": {n: {c: list(l[c]) for c in COLORS} for n, l in zip(names, train)}}
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    pts = [l[c] for l in train for c in COLORS]
    print(out, f"학습 {N_TRAIN} 배치 ({3 * N_TRAIN}회), 후보 자리 {len(SPOTS)},"
               f" 블록 중 T1–T30 범위 밖 {sum(not old(p) for p in pts)} / 안 {sum(old(p) for p in pts)}")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in ("/mnt/c/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/malgun.ttf"):
        if Path(f).exists():
            font_manager.fontManager.addfont(f)
            plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name()
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(10, 6.4), dpi=130)
    ax.scatter(*zip(*SPOTS), s=4, c="#e3e3e3", marker="s", lw=0, label="블록을 둘 수 있는 최대 범위")
    ax.add_patch(plt.Rectangle((-10, 18), 24, 9, fc="none", ec="#e6550d", lw=1.8, label="T1–T30 이 덮은 범위"))
    for c, col in zip(COLORS, ("#d62728", "#2ca02c", "#1f77b4")):
        ax.scatter([t[c][0] for t in T], [t[c][1] for t in T], s=16, facecolors="none", edgecolors=col, lw=0.8)
        ax.scatter([l[c][0] for l in train], [l[c][1] for l in train], s=30, c=col, edgecolors="k", lw=0.4)
    ax.scatter([], [], s=16, facecolors="none", edgecolors="#555", label="T1–T30 (이미 모음)")
    ax.scatter([], [], s=30, c="#888", edgecolors="k", label=f"새 학습 배치 T31–T{30 + N_TRAIN}")
    ax.plot(0.4, 0.3, "o", ms=12, c="#444")
    ax.set_xlim(-21, 17)
    ax.set_ylim(30, 12)
    ax.set_aspect("equal")
    ax.grid(alpha=0.3)
    ax.set_xlabel("가로 (cm, + = 로봇 기준 왼쪽)")
    ax.set_ylabel("세로 (cm, 로봇에서 멀어지는 쪽)")
    ax.set_title(f"T31부터 모을 학습 배치 (색 = 블록 색, 시드 {seed})")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(png)
    print(png)


if __name__ == "__main__":
    main()
