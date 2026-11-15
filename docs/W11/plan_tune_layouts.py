"""W11 2차 최적화용 배치 G1–G6 — 학습(T1–T30) · 평가(E1–E5, F1–F10) · 1차 최적화(O1–O4) 배치와 모두 4 cm 이상 떨어지게.

    python docs/W11/plan_tune_layouts.py <T1–T30 좌표 json> <시드> [out.json]

값을 고르는 데만 쓰고 평가에는 쓰지 않는다. 규칙은 평가 배치와 같다 (plan_eval15.py): 가로 -9..13, 세로 19..26 cm 정수,
블록 간격 7 cm 이상, 자동 경로 도달 검사, 다른 배치와 배치 거리 4 cm 이상. 6개 전체에서 색마다 오른쪽 · 가운데 · 왼쪽을
한 번 이상, 가까운 쪽(세로 22 이하) 2–4번. 점수는 색마다 빈 곳 최대(작을수록 매트를 고르게 덮음).
"""
import itertools, json, math, random, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from docs.W9.d405.auto_pick import plan_pick

COLORS = ('red', 'green', 'blue')
G, S = range(-9, 14), range(19, 27)
N = 6
T = [{c: tuple(v[c]) for c in COLORS} for v in json.load(open(sys.argv[1], encoding='utf-8')).values()]
EV = [{c: tuple(l[c]) for c in COLORS}
      for l in json.load(open(REPO / 'docs/W11/data/eval_layouts_15.json', encoding='utf-8'))['layouts'].values()]
O = [{'red': (12, 20), 'green': (3, 19), 'blue': (-3, 24)}, {'red': (-6, 26), 'green': (12, 24), 'blue': (2, 25)},
     {'red': (4, 26), 'green': (-8, 19), 'blue': (13, 23)}, {'red': (-9, 19), 'green': (-1, 20), 'blue': (11, 26)}]
AVOID = T + EV + O


def reachable(c, p):
    try:
        plan_pick(c, (p[1] - 30, p[0]))
        return True
    except ValueError:
        return False


SPOTS = {c: [(g, s) for g in G for s in S if reachable(c, (g, s))] for c in COLORS}
zone = lambda p: 'R' if p[0] <= -3 else 'C' if p[0] <= 5 else 'L'
cfg = lambda a, b: max(math.dist(a[c], b[c]) for c in COLORS)
gap = lambda l: min(math.dist(l[a], l[b]) for a, b in itertools.combinations(COLORS, 2))
ok_one = lambda l, others: gap(l) >= 7 and all(cfg(l, t) >= 4 for t in AVOID + others)


def valid(lays):
    if not all(ok_one(l, lays[:i]) for i, l in enumerate(lays)):
        return False
    return all({zone(l[c]) for l in lays} == set('RCL') and 2 <= sum(l[c][1] <= 22 for l in lays) <= 4 for c in COLORS)


def score(lays):
    return max(max(min(math.dist(q, l[c]) for l in lays) for q in SPOTS[c]) for c in COLORS)


rng = random.Random(int(sys.argv[2]))
best = None
for _ in range(30):
    while True:
        lays = []
        for _ in range(20000):
            l = {c: rng.choice(SPOTS[c]) for c in COLORS}
            if ok_one(l, lays):
                lays.append(l)
            if len(lays) == N:
                break
        if len(lays) == N and valid(lays):
            break
    cur = score(lays)
    for _ in range(3000):
        i, c = rng.randrange(N), rng.choice(COLORS)
        t = [dict(l) for l in lays]
        t[i][c] = rng.choice(SPOTS[c])
        if valid(t) and score(t) <= cur:
            lays, cur = t, score(t)
    if best is None or cur < best[0]:
        best = (cur, lays)
cur, lays = best
print(f"색마다 빈 곳 최대 {cur:.1f} cm")
names = [f"G{i}" for i in range(1, N + 1)]
for n, l in zip(names, lays):
    print(n, '  '.join(f"{c} ({l[c][0]:>3},{l[c][1]})" for c in COLORS), f"| 간격 {gap(l):.1f} | 다른 배치와 최소 {min(cfg(l, t) for t in AVOID):.1f} cm")
if len(sys.argv) > 3:
    json.dump({'format': '[가로, 세로] 매트 cm', 'layouts': {n: {c: list(l[c]) for c in COLORS} for n, l in zip(names, lays)}},
              open(sys.argv[3], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
