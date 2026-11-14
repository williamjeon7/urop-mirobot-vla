"""평가 결과 정리: 모델 · 색 · 배치별 성공률, 실패 유형, 닫은 위치가 목표 블록에서 얼마나 벗어났나.

    python docs/W11/remote_eval/analyze_eval.py Mirobot_data/W11/inference [out.json]

episodes.jsonl (결과 한 줄 = 한 회)과 docs/W11/data/eval_layouts_15.json (목표 배치)만 읽는다. 로봇 · 카메라 없음.
빗나감: 그리퍼를 닫은 X·Y(로봇 mm)와 지시한 색 블록의 목표 X·Y(auto_pick.plan_pick 변환) 차이.
"""
import collections, json, math, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from docs.W9.d405.auto_pick import plan_pick  # noqa: E402

root = Path(sys.argv[1])
rows = [json.loads(l) for l in (root / "episodes.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
L = json.loads((REPO / "docs/W11/data/eval_layouts_15.json").read_text(encoding="utf-8"))["layouts"]
COLORS = ("red", "green", "blue")


def target_xy(layout, color):
    g, s = L[layout][color]
    return plan_pick(color, (s - 30, g)).target_mm[:2]


def nearest_other(layout, color, xy):
    best = None
    for o in COLORS:
        if o == color:
            continue
        t = target_xy(layout, o)
        d = math.dist(t, xy)
        best = min(best, (d, o), key=lambda v: v[0]) if best else (d, o)
    return best


out = {"models": {}}
for m in sorted({r["model"] for r in rows}):
    s = [r for r in rows if r["model"] == m]
    ok = [r for r in s if r["outcome"] == "success"]
    by_color = {c: [sum(r["outcome"] == "success" for r in s if r["color"] == c), sum(r["color"] == c for r in s)] for c in COLORS}
    by_layout = {}
    for r in s:
        by_layout.setdefault(r["layout"], [0, 0])
        by_layout[r["layout"]][0] += r["outcome"] == "success"
        by_layout[r["layout"]][1] += 1
    offsets = []
    for r in s:
        if not r.get("close_xyz"):
            continue
        t = target_xy(r["layout"], r["color"])
        dx, dy = r["close_xyz"][0] - t[0], r["close_xyz"][1] - t[1]
        d_other, other = nearest_other(r["layout"], r["color"], r["close_xyz"][:2])
        offsets.append(dict(trial=r["trial"], layout=r["layout"], color=r["color"], outcome=r["outcome"],
                            dx=round(dx), dy=round(dy), dist=round(math.hypot(dx, dy)), close_z=r["close_xyz"][2],
                            nearest_other=other, nearest_other_mm=round(d_other)))
    miss = [o for o in offsets if o["outcome"] != "success" and o["dist"] < 40]
    times = sorted(r["pickup_at_s"] for r in ok if r.get("pickup_at_s"))
    out["models"][m] = dict(
        n=len(s), success=len(ok), rate=round(len(ok) / len(s), 3) if s else None,
        outcomes=dict(collections.Counter(r["outcome"] for r in s)), by_color=by_color, by_layout=by_layout,
        pickup_s_median=times[len(times) // 2] if times else None,
        near_miss_mean_dx=round(sum(o["dx"] for o in miss) / len(miss), 1) if miss else None,
        near_miss_mean_dy=round(sum(o["dy"] for o in miss) / len(miss), 1) if miss else None,
        offsets=offsets)
    print(f"{m}: {len(ok)}/{len(s)}  색 {by_color}  유형 {out['models'][m]['outcomes']}")
    if miss:
        print(f"   목표 4 cm 안에서 놓친 {len(miss)}회 평균 차이 dx {out['models'][m]['near_miss_mean_dx']} mm, dy {out['models'][m]['near_miss_mean_dy']} mm")
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
