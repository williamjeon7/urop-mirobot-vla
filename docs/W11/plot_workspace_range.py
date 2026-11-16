"""매트 격자 위에, 블록을 실제로 팔 끝 한계까지 가져다 놓아 본 결과만 그린다 (11/15).

usage: python docs/W11/plot_workspace_range.py [out.png]
자료: docs/W11/data/place_range_*.csv (docs/W11/verify_place_range.py). 점마다 빨강 블록을 집어 그 자리까지 가져가
잡는 높이(Z 70.72)로 내려 놓아 보고, 초기 자세 손목 사진으로 다시 쟀다.
- 초록 동그라미: 놓았고 손목 카메라로 재짐
- 주황 네모: 놓았지만 손목 카메라로는 못 잼 (외부 카메라로 재는 것은 따로 확인)
- 빨간 X: 로봇이 스스로 거부한 첫 자리 (A102 관절 한계 · E118). 브리지 소프트웨어 제한으로 막힌 자리는 그리지 않는다
- 보라 영역: 10° 방향마다 놓은 점 중 가장 가까운 · 먼 반경을 이은 띠. 초록 점선: 손목 카메라로 재진 점의 볼록 껍질
"""
import csv
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

for f in ("/mnt/c/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/malgun.ttf"):
    if Path(f).exists():
        font_manager.fontManager.addfont(f)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name()
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
FIT_X, FIT_Y = (9.87, 292.7), (10.15, -3.6)
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "data/workspace_range.png"


def paper(x, y):  # 로봇 X · Y mm → (가로, 세로) cm
    return (y - FIT_Y[1]) / FIT_Y[0], (x - FIT_X[1]) / FIT_X[0] + 30


placed, unseen, refused, CABLE_SEEN = [], [], [], []
for f in sorted((HERE / "data").glob("place_range_*.csv")):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        if r.get("point") == "이어서":
            continue
        if r["reached_x_mm"]:
            xy = (float(r["reached_x_mm"]), float(r["reached_y_mm"]))
            (placed if r["seen"] == "True" else unseen).append(xy)
        why = r.get("refused") or ""
        if why and "cable" in why:   # 11/16: 내려가기 전 손목 사진에 케이블이 보여 뺀 자리
            CABLE_SEEN.append(tuple(float(v) for v in why.split(":")[0].split(",")))
        if why and ("Robot error" in why or "E118" in why):
            refused.append(tuple(float(v) for v in why.split(":")[0].split(",")))

# 같은 방향(10° 칸)에서 그보다 안쪽 · 바깥쪽에 실제로 놓은 점이 있으면 그 거부는 팔 한계가 아니다
# (11/15: 곧은 선으로 옆으로 가다 베이스 옆을 지나 거부된 것. 원호로 돌아가게 고친 뒤 반경 170 mm 까지 놓았다)
def _dir(x, y):
    return round(math.degrees(math.atan2(y, x)) / 10)


def _contradicted(x, y):
    r = math.hypot(x, y)
    same = [math.hypot(*q) for q in placed + unseen if _dir(*q) == _dir(x, y)]
    return any(q < r for q in same) and any(q > r for q in same)


refused = [q for q in refused if not _contradicted(*q)]
CABLE = [(145.0, 246.0)]   # +Y 쪽: 놓으러 가는 동안 로봇 케이블에 블록이 끌려 7 cm 밀렸다 (11/15)
fig, ax = plt.subplots(figsize=(11, 8.6), dpi=130)
G0, G1, S0, S1 = -32, 32, -6, 32
for v in range(G0, G1 + 1):
    ax.axvline(v, color="#000", lw=0.6 if v % 5 == 0 else 0.15, alpha=0.5 if v % 5 == 0 else 0.35, zorder=0)
for v in range(S0, S1 + 1):
    ax.axhline(v, color="#000", lw=0.6 if v % 5 == 0 else 0.15, alpha=0.5 if v % 5 == 0 else 0.35, zorder=0)

pts = placed + unseen
def band(points, step=15):
    """방향(step° 칸)마다 놓은 점 중 가장 가까운 · 가장 먼 반경을 이은 띠 (베이스를 둘러싼 반쪽 도넛)."""
    bins = {}
    for x, y in points:
        bins.setdefault(round(math.degrees(math.atan2(y, x)) / step) * step, []).append(math.hypot(x, y))
    angs = sorted(bins)
    ring = [(max(bins[a]), a) for a in angs] + [(min(bins[a]), a) for a in reversed(angs)]
    return [paper(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for r, a in ring]


if len(pts) >= 3:
    poly = band(pts)
    ax.fill([q[0] for q in poly], [q[1] for q in poly], fc="#bcbddc", ec="#54278f", lw=2, alpha=0.45, zorder=1,
            label="팔이 블록을 놓을 수 있었던 범위 (방향마다 가장 가까운 · 먼 놓은 점)")
def hull(points):
    """볼록 껍질 (손목 카메라로 재진 점은 매트 앞쪽 한 덩어리라 볼록 껍질로 충분하다)."""
    p = sorted(set(points))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])  # noqa: E731
    lo, hi = [], []
    for q in p:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(p):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    return lo[:-1] + hi[:-1]


if len(placed) >= 3:
    poly = hull([paper(x, y) for x, y in placed])
    ax.plot([q[0] for q in poly + poly[:1]], [q[1] for q in poly + poly[:1]], color="#1a9850", lw=2, ls="--", zorder=2,
            label="그중 손목 카메라로 재진 범위")
ax.add_patch(plt.Rectangle((-10, 18), 24, 9, fc="none", ec="#e6550d", lw=2, zorder=2, label="T1–T30 학습 데이터 범위"))
# 브리지 제한(정책 실행 때 브리지가 받아 주는 곳): 반경 301 mm, X 133.7 mm 이상 (robot/policy_bridge.py --full-reach)
arc = [paper(301 * math.cos(math.radians(a)), 301 * math.sin(math.radians(a))) for a in range(-90, 91)]
arc = [q for q, a in zip(arc, range(-90, 91)) if 301 * math.cos(math.radians(a)) >= 133.7]
yb = math.sqrt(301 ** 2 - 133.7 ** 2)
edge = [paper(133.7, yb), paper(133.7, -yb)]
poly = [edge[1]] + arc + [edge[0]]
ax.plot([q[0] for q in poly + poly[:1]], [q[1] for q in poly + poly[:1]], color="#3182bd", lw=1.6, ls=":", zorder=2,
        label="브리지 제한 (반경 301 mm, X 133.7 mm 이상)")
# 수집 범위: docs/W11/plan_train_layouts_wide.py 가 학습 배치를 뽑는 자리 (블록 중심)
sys.path.insert(0, str(HERE))
import plan_train_layouts_wide as w  # noqa: E402
ax.scatter([q[0] for q in w.SPOTS], [q[1] for q in w.SPOTS], s=3, marker="s", c="#f4a582", lw=0, zorder=1,
           label=f"T31부터 수집 범위 (세로 {w.S_MIN:g}~, 가로 {w.G_MIN:g}~{w.G_MAX:g}, 반경 {w.R_MAX:g} mm)")
for lst, kw, lab in ((placed, dict(marker="o", color="#1a9850"), "놓음 · 손목 카메라로 재짐"),
                     (unseen, dict(marker="s", color="#fd8d3c"), "놓음 · 손목 화면 밖 (외부 카메라로 확인)"),
                     (refused, dict(marker="X", color="#d73027"), "로봇이 거부한 자리 (팔 끝 한계 밖)")):
    if lst:
        ax.scatter(*zip(*[paper(x, y) for x, y in lst]), s=60, edgecolors="k", lw=0.6, zorder=5, label=lab, **kw)
ax.scatter(*zip(*[paper(x, y) for x, y in CABLE + CABLE_SEEN]), s=110, marker="*", color="#7f3b08", edgecolors="k",
           lw=0.6, zorder=6, label="케이블이 닿는 자리 (뺐다)")
# 케이블 경계선: 매트 위에서 케이블이 처음 보인 자리(갈색 별 중 매트 안쪽 가장자리)들에 맞춘 직선 (가로 = a·세로 + b)
import numpy as np  # noqa: E402
edge = [paper(x, y) for x, y in CABLE_SEEN if math.hypot(x, y) < 270]
if len(edge) >= 2:
    gs, ss = np.array([q[0] for q in edge]), np.array([q[1] for q in edge])
    a, b = np.polyfit(ss, gs, 1)
    s_line = np.array([S0, S1])
    ax.plot(a * s_line + b, s_line, color="#7f3b08", lw=2.2, ls="-.", zorder=4,
            label=f"케이블 경계선 (가로 = {a:.2f}·세로 + {b:.1f}, 이 선 오른쪽은 뺀다)")
base = paper(0, 0)
ax.plot(*base, "o", ms=16, color="#444", zorder=6)
ax.annotate("로봇 베이스", base, xytext=(base[0] + 1.5, base[1] - 1.0), fontsize=10)
ax.set_xlim(G0, G1)
ax.set_ylim(S1, S0)
ax.set_aspect("equal")
ax.set_xlabel("가로 (cm, + = 로봇 기준 왼쪽, 로봇 Y)")
ax.set_ylabel("세로 (cm, 로봇에서 멀어지는 쪽, 로봇 X)")
ax.set_title(f"팔 끝 한계까지 블록을 가져다 놓아 본 결과 (놓음 {len(pts)}곳, 거부 {len(refused)}곳)")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=2, fontsize=9)
fig.tight_layout()
fig.savefig(OUT)
print(OUT, len(placed), len(unseen), len(refused))
