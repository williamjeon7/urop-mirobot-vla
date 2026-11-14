"""W11 평가 배치 15개 — 확정 E1–E5 는 그대로 두고 같은 규칙으로 F1–F10 을 더한다 (원격 45회 = 15 배치 × 3색).

    python docs/W11/plan_eval15.py <T1–T30 좌표 json> <시드> [out.json]

T 좌표 json: {"T1": {"red": [가로, 세로], ...}, ...} (로봇 노트북 Mirobot_data/W11/T*_*/layout.json 의
auto_measurement.paper_xy_cm 에서 뽑은 것). 로봇·카메라 없음.

규칙 (EVAL_LAYOUTS.md 2절과 같음): 가로 -9..13, 세로 19..26 cm 정수, 한 배치 블록 간격 7 cm 이상, 자동 경로 도달 검사,
T1–T30 · 최적화 배치 O1–O4 · 다른 평가 배치 모두와 배치 거리 4 cm 이상.
15개 전체에서 색마다 오른쪽(가로 -3 이하) · 가운데 · 왼쪽(가로 5 초과) 을 각각 3번 이상, 가까운 쪽(세로 22 이하) 6–9번.
점수: 색마다 빈 곳 최대(15개로 잼) → 15×3 블록 전체 빈 곳 최대. 찾는 법은 plan_eval_layouts.py 와 같다 (F 만 옮긴다).
"""
import itertools, json, math, random, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from docs.W9.d405.auto_pick import plan_pick

COLORS = ('red', 'green', 'blue')
G, S = range(-9, 14), range(19, 27)
N_NEW = 10
T = {k: {c: tuple(v[c]) for c in COLORS} for k, v in json.load(open(sys.argv[1], encoding='utf-8')).items()}
E = [{c: tuple(l[c]) for c in COLORS}
     for l in json.load(open(REPO / 'docs/W11/data/eval_layouts_E1_E5.json', encoding='utf-8'))['layouts']]
# 최적화 배치 O1–O4 (Mirobot_data/W11/local_run/tune_layouts.json, [세로, 가로]) — 최적화에서 본 배치라 피한다
O = {'O1': {'red': (12, 20), 'green': (3, 19), 'blue': (-3, 24)},
     'O2': {'red': (-6, 26), 'green': (12, 24), 'blue': (2, 25)},
     'O3': {'red': (4, 26), 'green': (-8, 19), 'blue': (13, 23)},
     'O4': {'red': (-9, 19), 'green': (-1, 20), 'blue': (11, 26)}}
AVOID = list(T.values()) + list(O.values())


def reachable(color, p):
    try:
        plan_pick(color, (p[1] - 30, p[0]))
        return True
    except ValueError:
        return False


SPOTS = {c: [(g, s) for g in G for s in S if reachable(c, (g, s))] for c in COLORS}
ALL = sorted(set().union(*SPOTS.values()))
zone = lambda p: 'R' if p[0] <= -3 else 'C' if p[0] <= 5 else 'L'
near = lambda p: p[1] <= 22
cfg = lambda a, b: max(math.dist(a[c], b[c]) for c in COLORS)
gap = lambda l: min(math.dist(l[a], l[b]) for a, b in itertools.combinations(COLORS, 2))


def ok_one(lay, others):
    return gap(lay) >= 7 and all(cfg(lay, t) >= 4 for t in AVOID) and all(cfg(lay, o) >= 4 for o in others)


def valid(new):
    lays = E + new
    if not all(ok_one(l, lays[:i]) for i, l in enumerate(lays) if i >= len(E)):
        return False
    for c in COLORS:
        zs = [zone(l[c]) for l in lays]
        if min(zs.count(z) for z in 'RCL') < 3 or not 6 <= sum(near(l[c]) for l in lays) <= 9:
            return False
    return True


fill = lambda pts, region: max(min(math.dist(q, p) for p in pts) for q in region)


def score(new):
    lays = E + new
    return (round(max(fill([l[c] for l in lays], SPOTS[c]) for c in COLORS), 3),
            round(fill([l[c] for l in lays for c in COLORS], ALL), 3))


def random_start(rng):
    while True:
        new = []
        for _ in range(20000):
            lay = {c: rng.choice(SPOTS[c]) for c in COLORS}
            if ok_one(lay, E + new):
                new.append(lay)
            if len(new) == N_NEW:
                break
        if len(new) == N_NEW and valid(new):
            return new


def search(seed, restarts=12, steps=4000):
    rng = random.Random(seed)
    best = None
    for _ in range(restarts):
        new = random_start(rng)
        cur = score(new)
        for _ in range(steps):
            i, c = rng.randrange(N_NEW), rng.choice(COLORS)
            trial = [dict(l) for l in new]
            trial[i][c] = rng.choice(SPOTS[c])
            if valid(trial) and (s := score(trial)) <= cur:
                new, cur = trial, s
        if best is None or cur < best[0]:
            best = (cur, new)
    return best


if __name__ == '__main__':
    seed = int(sys.argv[2])
    (per_color, overall), new = search(seed)
    new.sort(key=lambda l: (-l['red'][0], l['red'][1]))
    lays = E + new
    names = [f'E{i}' for i in range(1, 6)] + [f'F{i}' for i in range(1, N_NEW + 1)]
    spread = min(min(math.dist(a[c], b[c]) for a, b in itertools.combinations(lays, 2)) for c in COLORS)
    print(f'seed {seed}: 색마다 빈 곳 최대 {per_color:.1f} cm, 전체 빈 곳 최대 {overall:.1f} cm, 같은 색 두 자리 최소 {spread:.1f} cm')
    for n, lay in zip(names, lays):
        nt = min(AVOID, key=lambda t: cfg(lay, t))
        print(f'  {n:>3}', '  '.join(f'{c} ({lay[c][0]:>3},{lay[c][1]})' for c in COLORS),
              f'| 간격 {gap(lay):.1f} | 학습·최적화 배치와 최소 {cfg(lay, nt):.1f} cm')
    if len(sys.argv) > 3:
        json.dump({'seed': seed, 'per_color_fill_cm': per_color, 'overall_fill_cm': overall, 'same_color_min_cm': spread,
                   'format': '[가로, 세로] 매트 cm', 'layouts': {n: {c: list(l[c]) for c in COLORS} for n, l in zip(names, lays)}},
                  open(sys.argv[3], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
