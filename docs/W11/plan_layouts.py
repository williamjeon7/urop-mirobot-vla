"""새 배치(블록 세 개 자리)를 고른다: 같은 색이 아직 놓인 적 없는 자리를 채우고, 평가용 배치와 겹치지 않게.

배경: W11 자동 수집 5단계(docs/W11/README.md#doc-auto-collect 8절). 사람이 매번 자리를 정하면 W10 에서 많이 쓴 자리로 몰린다.
기존 배치(W10 L01–L30, W11 L31)의 layout.json 만 읽는다. 로봇·카메라 없음.

    docs/W9/.venv/Scripts/python.exe docs/W11/plan_layouts.py 1      # 시드 1 → L32–L40 (11/10 표)

11/12: 평가 배치에 W11 E1–E5 를 더했다. 그 전에도 OASYS 에서 시드 1 결과는 11/10 표와 달랐다 (원인 미확인).
기존 배치에 W11 T1–T30 은 아직 없다 — 2주차 수집 배치를 고르기 전에 넣어야 한다 (docs/W11/README.md#doc-eval-layouts 6절).

규칙: 매트 가로 −9..13, 세로 19..26 cm 정수(W10 범위 안쪽 1 cm), 블록 사이 7 cm 이상, 기존·평가용(I1–I6, E1–E5) 배치와 배치 거리
(같은 색끼리 거리의 최댓값) 4 cm 이상, 색마다 오른쪽·가운데·왼쪽 3번씩·가까운 쪽(세로 22 이하) 4–5번, 자동 경로가 작업 범위 안.
점수: 새 블록마다 같은 색의 가장 가까운 기존·새 블록까지 거리의 합 (클수록 새 자리).
"""
import json, glob, math, itertools, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from docs.W9.d405.auto_pick import plan_pick
COLORS = ('red', 'green', 'blue')
old = {}
for p in sorted(glob.glob('Mirobot_data/W10/L*_*/layout.json')):
    d = json.load(open(p, encoding='utf-8'))
    old.setdefault(d['layout_id'], {c: (v[1], v[0] + 30) for c, v in d['blocks'].items()})
d = json.load(open('Mirobot_data/W11/L31_red/layout.json', encoding='utf-8'))
old['L31'] = {c: tuple(v) for c, v in d['blocks_mat_cm'].items()}
evals = {  # (가로, 세로), docs/W10/README.md#doc-experimentresult 6절 + I6 layout.json
    'I1': dict(red=(-2.0, 22.0), green=(3.9, 21.0), blue=(-7.9, 20.7)),
    'I2': dict(red=(3.9, 20.9), green=(-8.0, 20.7), blue=(-2.1, 21.8)),
    'I3': dict(red=(-8.0, 20.6), green=(-2.1, 21.7), blue=(3.9, 20.8)),
    'I4': dict(red=(0.0, 26.7), green=(-8.9, 20.6), blue=(9.0, 19.8)),
    'I5': dict(red=(-9.1, 20.8), green=(8.9, 20.2), blue=(-0.3, 26.9)),
    'I6': dict(red=(5.14, 17.86), green=(-3.06, 22.78), blue=(-9.84, 19.65)),
}
# W11 독립 평가 배치 E1–E5 (11/12 확정, docs/W11/README.md#doc-eval-layouts). 매주 평가는 이 자리에서 하므로 새 시연 수집 배치는 피한다.
for i, lay in enumerate(json.load(open('docs/W11/data/eval_layouts_E1_E5.json', encoding='utf-8'))['layouts'], 1):
    evals[f'E{i}'] = {c: tuple(v) for c, v in lay.items()}
G = range(-9, 14)   # 가로, margin inside W10 -10..14
S = range(19, 27)   # 세로, margin inside W10 18..27
zone = lambda p: ('R' if p[0] <= -3 else 'C' if p[0] <= 5 else 'L')
near = lambda p: p[1] <= 22
def cfg_dist(a, b):
    return max(math.dist(a[c], b[c]) for c in COLORS)
def ok(lay, chosen):
    if min(math.dist(lay[a], lay[b]) for a, b in itertools.combinations(COLORS, 2)) < 7:
        return False
    for ref in list(old.values()) + list(evals.values()) + chosen:
        if cfg_dist(lay, ref) < 4:
            return False
    try:
        for c in COLORS:
            plan_pick(c, (lay[c][1] - 30, lay[c][0]))
    except ValueError:
        return False
    return True
def score(chosen):
    """Sum over new blocks of the distance to the nearest earlier block of the SAME colour (W10, L31, other new)."""
    s = 0
    for c in COLORS:
        pts = [b[c] for b in old.values()]
        new = [lay[c] for lay in chosen]
        for i, q in enumerate(new):
            s += min(math.dist(q, r) for r in pts + new[:i] + new[i+1:])
    return s
def balanced(chosen):
    for c in COLORS:
        zs = [zone(l[c]) for l in chosen]
        if sorted(zs.count(z) for z in 'RCL') != [3, 3, 3]:
            return False
        n = sum(near(l[c]) for l in chosen)
        if n not in (4, 5):
            return False
    return True
random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
best = None
for trial in range(4000):   # 11/12: 400 → 4000. E1–E5 를 피하면서 400번으로는 9개를 못 채웠다 (시드 1·2)
    chosen = []
    attempts = 0
    while len(chosen) < 9 and attempts < 4000:
        attempts += 1
        zs = random.sample('RCL', 3)
        lay = {}
        for c, z in zip(COLORS, zs):
            g = [x for x in G if zone((x, 0)) == z]
            lay[c] = (random.choice(g), random.choice(list(S)))
        if ok(lay, chosen):
            chosen.append(lay)
    if len(chosen) == 9 and balanced(chosen):
        sc = score(chosen)
        if best is None or sc > best[0]:
            best = (sc, chosen)
if best is None:
    sys.exit('규칙을 모두 채우는 9개 배치를 찾지 못했다 — 다른 시드로 돌리거나 시도 횟수를 늘린다')
print('score', round(best[0], 1))
for i, lay in enumerate(best[1]):
    m = min(math.dist(lay[a], lay[b]) for a, b in itertools.combinations(COLORS, 2))
    near_old = min(cfg_dist(lay, r) for r in old.values())
    near_eval = min(cfg_dist(lay, r) for r in evals.values())
    print(f"L{32+i}", {c: lay[c] for c in COLORS}, 'min gap %.1f' % m, 'nearest W10/L31 cfg %.1f' % near_old, 'nearest I cfg %.1f' % near_eval)
json.dump([{c: list(l[c]) for c in COLORS} for l in best[1]], open(sys.argv[2], 'w'), indent=1) if len(sys.argv) > 2 else None
