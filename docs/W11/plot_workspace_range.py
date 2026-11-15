"""매트 격자(가로 · 세로 cm) 위에 로봇이 닿는 범위와 빨 · 초 · 파 블록을 둘 수 있는 범위를 그린다.

usage (WSL): /root/cosmos-venv/bin/python docs/W11/plot_workspace_range.py [out.png]
변환식: docs/W9/d405/auto_pick.py (FIT_X, FIT_Y, 5 mm 격자, 작업 공간 X 145–265 · Y ±175, 초기 높이 반경 277).
닿는 끝: docs/W11/REACH_LIMIT.md (높이별 수평 반경, Z 150 에서 301 mm), 11/15 -Y 끝 확인 (X 198.67, Y -226, Z 150).
"""
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

for f in ("/mnt/c/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/malgun.ttf"):
    if Path(f).exists():
        font_manager.fontManager.addfont(f)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name()
plt.rcParams["axes.unicode_minus"] = False

FIT_X, FIT_Y, STEP, X0, Y0 = (9.87, 292.7), (10.15, -3.6), 5.0, 198.67, 0.0
LIM_X, LIM_Y, TOP_REACH = (145.0, 265.0), (-175.0, 175.0), 277.0
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "data/workspace_range.png"


def mm_to_paper(x, y):  # 로봇 X · Y mm → (가로, 세로) cm
    return (y - FIT_Y[1]) / FIT_Y[0], (x - FIT_X[1]) / FIT_X[0] + 30


def rearrange_ok(g, s):  # auto_pick.plan_pick 과 같은 검사 (rearrange.py 가 블록을 옮길 수 있는 자리)
    x = X0 + STEP * math.floor((FIT_X[0] * (s - 30) + FIT_X[1] - X0) / STEP + 0.5)
    y = Y0 + STEP * math.floor((FIT_Y[0] * g + FIT_Y[1] - Y0) / STEP + 0.5)
    return (LIM_X[0] <= x <= LIM_X[1] and LIM_Y[0] <= y <= LIM_Y[1]
            and math.hypot(X0, y) <= TOP_REACH and math.hypot(x, y) <= TOP_REACH)


fig, ax = plt.subplots(figsize=(11, 9), dpi=130)
G0, G1, S0, S1 = -32, 32, -2, 31
for v in range(G0, G1 + 1):
    ax.axvline(v, color="#000", lw=0.6 if v % 5 == 0 else 0.15, alpha=0.5 if v % 5 == 0 else 0.35, zorder=0)
for v in range(S0, S1 + 1):
    ax.axhline(v, color="#000", lw=0.6 if v % 5 == 0 else 0.15, alpha=0.5 if v % 5 == 0 else 0.35, zorder=0)

base = mm_to_paper(0, 0)
cm_per_mm = 1 / ((FIT_X[0] + FIT_Y[0]) / 2)
ax.add_patch(Circle(base, 301 * cm_per_mm, fc="#9ecae1", ec="#3182bd", lw=1.5, alpha=0.25, zorder=1,
                    label="팔 끝이 닿는 한계 (Z 150, 반경 301 mm)"))
ax.add_patch(Circle(base, TOP_REACH * cm_per_mm, fc="none", ec="#3182bd", lw=1.2, ls="--", zorder=2,
                    label="초기 높이 Z 230 에서 닿는 한계 (반경 277 mm)"))

# 블록을 둘 수 있는 최대 범위: 11/15 블록을 실제로 놓아 보며 확인한 범위 (verify_place_range.py, plan_train_layouts_wide.in_range)
import csv as _csv  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan_train_layouts_wide import in_range  # noqa: E402
import numpy as np  # noqa: E402
_g, _s = np.meshgrid(np.arange(G0, G1 + 0.01, 0.1), np.arange(S0, S1 + 0.01, 0.1))
_m = np.vectorize(in_range)(_g, _s)
ax.contourf(_g, _s, _m, levels=[0.5, 1.5], colors=["#bcbddc"], alpha=0.55, zorder=1.5)
ax.contour(_g, _s, _m, levels=[0.5], colors=["#54278f"], linewidths=2.0, zorder=1.6)
ax.add_patch(Rectangle((0, 0), 0, 0, fc="#bcbddc", ec="#54278f", lw=2,
                       label="블록을 둘 수 있는 최대 범위 (11/15 실측: 반경 280 mm, 세로 15.5~27.5, 가로 -17.5~14)"))
probe = Path(__file__).resolve().parent / "data/place_range_verify.csv"
for r in (_csv.DictReader(open(probe, encoding="utf-8")) if probe.exists() else []):
    if not r["paper_g_cm"]:
        continue
    seen = r["seen"] == "True"
    ax.plot(float(r["paper_g_cm"]), float(r["paper_s_cm"]), marker="o" if seen else "X", ms=8, mew=1.2,
            color="#1a9850" if seen else "#d73027", mec="k", zorder=7)
ax.plot([], [], "o", color="#1a9850", mec="k", label="놓아 봄: 팔이 닿고 손목 카메라로 재짐")
ax.plot([], [], "X", color="#d73027", mec="k", label="놓아 봄: 팔은 닿지만 손목 카메라가 못 잼")

pts = [(g / 4, s / 4) for g in range(G0 * 4, G1 * 4 + 1) for s in range(S0 * 4, S1 * 4 + 1)]
okp = [p for p in pts if rearrange_ok(*p)]
import numpy as np  # noqa: E402
gg, ss = np.meshgrid(np.arange(G0, G1 + 0.01, 0.25), np.arange(S0, S1 + 0.01, 0.25))
mask = np.vectorize(rearrange_ok)(gg, ss)
ax.contourf(gg, ss, mask, levels=[0.5, 1.5], colors=["#74c476"], alpha=0.45, zorder=2)
ax.contour(gg, ss, mask, levels=[0.5], colors=["#238b45"], linewidths=1.2, zorder=2)
ax.add_patch(Rectangle((0, 0), 0, 0, fc="#74c476", ec="#238b45", alpha=0.6, label="자동 재배치가 블록을 옮길 수 있는 자리"))
ax.add_patch(Rectangle((-10, 18), 24, 9, fc="none", ec="#e6550d", lw=2.2, zorder=3,
                       label="학습 데이터 범위 (가로 -10~14, 세로 18~27)"))
ax.add_patch(Rectangle((-9, 19), 22, 7, fc="#fdae6b", ec="#a63603", lw=1.4, alpha=0.35, zorder=3,
                       label="블록 배치에 쓰는 범위 (가로 -9~13, 세로 19~26)"))

ax.plot(*base, marker="o", ms=16, color="#444", zorder=4)
ax.annotate("로봇 베이스", base, xytext=(base[0] + 1.5, base[1] - 1.2), fontsize=10, zorder=5)
ym = mm_to_paper(198.67, -226)
ax.plot(*ym, marker="x", ms=11, mew=2.5, color="#08519c", zorder=5)
ax.annotate("11/15 -Y 끝 (Y -226 mm, Z 150)", ym, xytext=(ym[0] + 1, ym[1] + 1.6), fontsize=9, zorder=5)
for name, (g, s), col in (("빨강", (3, 19), "#d62728"), ("초록", (13, 19), "#2ca02c"), ("파랑", (-9, 20), "#1f77b4")):
    ax.add_patch(Rectangle((g - 1, s - 1), 2, 2, fc=col, ec="k", lw=0.8, zorder=6))
ax.text(-31, 30.3, "예: 배치 G3 (빨강 가로 3·세로 19, 초록 13·19, 파랑 -9·20), 블록 한 변 2 cm", fontsize=9)

ax.set_xlim(G0, G1)  # 외부 카메라처럼 로봇 맞은편에서 본 방향: 로봇이 위, 가로 + (로봇 기준 왼쪽) 가 오른쪽
ax.set_ylim(S1, S0)
ax.set_aspect("equal")
ax.set_xlabel("가로 (cm, + = 로봇 기준 왼쪽, 로봇 Y)")
ax.set_ylabel("세로 (cm, 로봇에서 멀어지는 쪽, 로봇 X)")
ax.set_title("매트 격자 위 로봇이 닿는 범위와 블록 배치 범위")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=2, fontsize=8.5, framealpha=0.95)
fig.tight_layout()
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT)
ok_g = [p[0] for p in okp]
ok_s = [p[1] for p in okp]
print(OUT, "재배치 가능: 가로", min(ok_g), "~", max(ok_g), "세로", min(ok_s), "~", max(ok_s), "베이스", [round(v, 1) for v in base])
