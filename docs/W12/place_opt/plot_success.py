"""밤샘 놓기 최적화(11/22–23)에서 성공한 시행의 블록 위치를 매트 위에 그린다.

usage: python docs/W12/place_opt/plot_success.py
자료: data/ck*/rearrange.log (시행 직전 재배치한 실제 자리), data/ck*/episodes.jsonl (시행 결과 · 끝난 뒤 잰 블록 자리 `found`).
좌표는 매트 (세로, 가로) cm. 그림은 가로를 x, 세로를 y(아래로 커짐)로 그린다 (docs/W11/plot_workspace_range.py 와 같은 방향).
"""
import json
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
DATA = HERE / "data"
OUT = DATA / "place_success.png"
PLACE_SPOT = (25.0, 0.0)  # (세로, 가로)
COL = {"red": "#d62728", "green": "#2ca02c", "blue": "#1f77b4", "yellow": "#e6c200"}

import re  # noqa: E402

# 시행 직전 재배치가 실제로 맞춘 자리(REARRANGED 줄, 손목 · 외부 카메라로 잼). 시간 순으로 마지막 것을 쓴다
started = {}
for ck in ("ck1000", "ck2000", "ck3000"):
    f = DATA / ck / "rearrange.log"
    if f.exists():
        for line in open(f, encoding="utf-8", errors="replace"):
            m = re.match(r"REARRANGED S(\d+) (\{.*\})", line.strip())
            if m:
                started[(ck[2:], int(m.group(1)))] = json.loads(m.group(2))
rows = []
for ck in ("ck1000", "ck2000", "ck3000"):
    for line in open(DATA / ck / "episodes.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if r.get("success"):
            rows.append(r)

fig, ax = plt.subplots(figsize=(9, 7.5), dpi=130)
ax.add_patch(plt.Circle((PLACE_SPOT[1], PLACE_SPOT[0]), 3.0, fc="#fff3c4", ec="#b8860b", lw=1.5, zorder=1,
                        label="놓을 자리 (세로 25, 가로 0), 성공 기준 3 cm"))
for i, r in enumerate(rows, 1):
    t = r["target"]
    start = started.get((r["checkpoint"], r["scene"]), {}).get(t)
    end = (r.get("found") or {}).get(t)
    if start:
        ax.scatter(start[1], start[0], s=140, marker="s", color=COL[t], edgecolors="k", lw=0.8, zorder=4)
        ax.annotate(str(i), (start[1], start[0]), xytext=(4, 4), textcoords="offset points", fontsize=9, weight="bold")
    if end:
        ax.scatter(end[1], end[0], s=60, marker="o", color=COL[t], edgecolors="k", lw=0.6, zorder=5)
    if start and end:
        ax.annotate("", (end[1], end[0]), (start[1], start[0]),
                    arrowprops=dict(arrowstyle="->", color=COL[t], lw=1.3, alpha=0.8), zorder=3)
    print(i, r["time"][5:16], "ck" + r["checkpoint"], r["P"], t, "start", start, "end", end, "d", r.get("external_dist_cm"))
ax.scatter([], [], s=140, marker="s", color="#999", edgecolors="k", label="목표 블록 처음 자리 (번호 = 아래 표 순서)")
ax.scatter([], [], s=60, marker="o", color="#999", edgecolors="k", label="놓인 자리 (시행 뒤 손목 · 외부 카메라로 잼)")
base = (0.3, 0.4)
ax.plot(base[1], base[0], "o", ms=14, color="#444", zorder=6)
ax.annotate("로봇 베이스", (base[1], base[0]), xytext=(1.2, -0.8), fontsize=9)
ax.set_xlim(-20, 20)
ax.set_ylim(30, -2)
ax.set_aspect("equal")
ax.grid(alpha=0.3)
ax.set_xlabel("가로 (cm, + = 로봇 기준 왼쪽)")
ax.set_ylabel("세로 (cm, 로봇에서 멀어지는 쪽)")
ax.set_title(f"놓기 밤샘 최적화 성공 {len(rows)}회 — 목표 블록 처음 자리 → 놓인 자리")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=1, fontsize=9)
fig.tight_layout()
fig.savefig(OUT)
print(OUT)
