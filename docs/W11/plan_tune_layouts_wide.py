"""최대 범위 기준 최적화 배치 H1–H6 를 뽑는다 (사용자 11/15: 최적화는 블록을 둘 수 있는 최대 범위 기준).

usage: python docs/W11/plan_tune_layouts_wide.py [시드 1]
범위와 규칙은 plan_train_layouts_wide.py 와 같다 (반경 280 mm, X 145 mm 이상, Y -220 ~ 140 mm, 블록 간격 7 cm).
T1–T30 · 평가 · 최적화(G, O) · 앞으로 모을 T31–T72 배치와 모두 배치 거리 4 cm 이상 떨어뜨린다.
색마다 범위 전체에 퍼지게 (같은 색 자리끼리 가장 멀게) 뽑는다.
결과: docs/W11/data/tune_layouts_H.json ([가로, 세로]) 과 remote_eval/layouts_rearrange.json 의 H1–H6 ([세로, 가로]).
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan_train_layouts_wide as w  # noqa: E402

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
new = w.load("train_layouts_wide.json", "layouts")
lays = w.pick(random.Random(seed), 6, {c: [] for c in w.COLORS}, w.AVOID + new)
names = [f"H{i + 1}" for i in range(len(lays))]
out = w.HERE / "data/tune_layouts_H.json"
out.write_text(json.dumps({"seed": seed, "format": "[가로, 세로] cm", "layouts": {n: {c: list(l[c]) for c in w.COLORS}
                                                                                   for n, l in zip(names, lays)}},
                          ensure_ascii=False, indent=1), encoding="utf-8")
rj = w.HERE / "remote_eval/layouts_rearrange.json"
doc = json.load(open(rj, encoding="utf-8"))
for n, l in zip(names, lays):
    doc[n] = {c: [l[c][1], l[c][0]] for c in w.COLORS}
rj.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
for n, l in zip(names, lays):
    print(n, {c: l[c] for c in w.COLORS})
