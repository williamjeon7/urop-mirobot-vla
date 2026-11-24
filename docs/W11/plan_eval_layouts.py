"""W11 독립 평가 배치 5개를 고른다 — 색마다 다섯 자리가 범위를 빈 곳 없이 덮게 (docs/W11/README.md#doc-eval-layouts 4절).

배경: W10 평가 배치 I1–I5 는 15개 중 서로 다른 자리가 5곳뿐이라 새로 고른다 (11/12 사용자).
학습 배치 T1–T30 의 layout.json 만 읽는다. 로봇·카메라 없음.

    urop/bin/python docs/W11/plan_eval_layouts.py 1 out.json      # 시드 1

규칙 (EVAL_LAYOUTS.md 2절): 매트 가로 -9..13, 세로 19..26 cm 정수, 한 배치 블록 간격 7 cm 이상, 자동 경로 도달 검사,
T1–T30 모든 배치와 배치 거리(같은 색끼리 거리의 최댓값) 4 cm 이상, 평가 배치끼리도 4 cm 이상,
색마다 오른쪽(가로 -3 이하)·가운데·왼쪽(가로 5 초과) 모두, 가까운 쪽(세로 22 이하) 2–3번.
점수 (작을수록 좋다): 1) 색마다 "범위 안 정수 자리 → 그 색의 가장 가까운 평가 블록" 거리의 최댓값, 세 색 중 가장 큰 것
                    2) 같은 거리를 세 색 블록 15개 전체로 잰 것.
찾는 법: 규칙을 채우는 무작위 배치에서 시작해, 블록 하나를 다른 정수 자리로 옮겨 점수가 나빠지지 않으면 받아들인다.
"""
import glob, itertools, json, math, random, re, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from docs.W9.d405.auto_pick import plan_pick

COLORS = ('red', 'green', 'blue')
G, S = range(-9, 14), range(19, 27)          # 가로, 세로 (cm)
T = {}                                         # 학습 배치: (가로, 세로)
for p in glob.glob(str(REPO / 'Mirobot_data/W11/T*_*/layout.json')):
    k = re.search(r'(T\d+)_', p).group(1)
    xy = json.load(open(p, encoding='utf-8'))['auto_measurement']['paper_xy_cm']
    T.setdefault(k, {c: (xy[c][1], xy[c][0]) for c in COLORS})
assert len(T) == 30, len(T)


def reachable(color, p):
    try:
        plan_pick(color, (p[1] - 30, p[0]))
        return True
    except ValueError:
        return False


SPOTS = {c: [(g, s) for g in G for s in S if reachable(c, (g, s))] for c in COLORS}
zone = lambda p: 'R' if p[0] <= -3 else 'C' if p[0] <= 5 else 'L'
near = lambda p: p[1] <= 22
cfg = lambda a, b: max(math.dist(a[c], b[c]) for c in COLORS)


def valid(lays):
    for i, lay in enumerate(lays):
        if min(math.dist(lay[a], lay[b]) for a, b in itertools.combinations(COLORS, 2)) < 7:
            return False
        if any(cfg(lay, t) < 4 for t in T.values()) or any(cfg(lay, o) < 4 for o in lays[:i]):
            return False
    for c in COLORS:
        if {zone(l[c]) for l in lays} != set('RCL') or sum(near(l[c]) for l in lays) not in (2, 3):
            return False
    return True


def fill(points, region):
    return max(min(math.dist(q, p) for p in points) for q in region)


def score(lays):
    per_color = max(fill([l[c] for l in lays], SPOTS[c]) for c in COLORS)
    overall = fill([l[c] for l in lays for c in COLORS], sorted(set().union(*SPOTS.values())))
    return round(per_color, 3), round(overall, 3)


def random_start(rng):
    while True:
        lays = []
        for _ in range(2000):
            lay = {c: rng.choice(SPOTS[c]) for c in COLORS}
            if valid(lays + [lay]) or (len(lays) < 4 and valid_partial(lays + [lay])):
                lays.append(lay)
            if len(lays) == 5:
                break
        if len(lays) == 5 and valid(lays):
            return lays


def valid_partial(lays):
    """색 배분 조건 없이 간격·독립만 본다 (다섯 개가 다 차기 전)."""
    for i, lay in enumerate(lays):
        if min(math.dist(lay[a], lay[b]) for a, b in itertools.combinations(COLORS, 2)) < 7:
            return False
        if any(cfg(lay, t) < 4 for t in T.values()) or any(cfg(lay, o) < 4 for o in lays[:i]):
            return False
    return True


def search(seed, restarts=40, steps=6000):
    rng = random.Random(seed)
    best = None
    for _ in range(restarts):
        lays = random_start(rng)
        cur = score(lays)
        for _ in range(steps):
            i, c = rng.randrange(5), rng.choice(COLORS)
            trial = [dict(l) for l in lays]
            trial[i][c] = rng.choice(SPOTS[c])
            if not valid(trial):
                continue
            new = score(trial)
            if new <= cur:
                lays, cur = trial, new
        if best is None or cur < best[0]:
            best = (cur, lays)
    return best


if __name__ == '__main__':
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    (per_color, overall), lays = search(seed)
    lays.sort(key=lambda l: -l['red'][0])
    spread = min(min(math.dist(a[c], b[c]) for a, b in itertools.combinations(lays, 2)) for c in COLORS)
    print(f'seed {seed}: 색마다 빈 곳 최대 {per_color:.1f} cm, 15개 전체 빈 곳 최대 {overall:.1f} cm, '
          f'같은 색 두 자리 최소 {spread:.1f} cm')
    for n, lay in enumerate(lays, 1):
        nt = min(T, key=lambda t: cfg(lay, T[t]))
        gap = min(math.dist(lay[a], lay[b]) for a, b in itertools.combinations(COLORS, 2))
        print(f'  E{n}', '  '.join(f'{c} 가로 {lay[c][0]:>3} 세로 {lay[c][1]}' for c in COLORS),
              f'| 블록 간격 최소 {gap:.1f} | 가장 가까운 학습 배치 {nt} {cfg(lay, T[nt]):.1f} cm')
    if len(sys.argv) > 2:
        json.dump({'seed': seed, 'per_color_fill_cm': per_color, 'overall_fill_cm': overall, 'same_color_min_cm': spread,
                   'layouts': [{c: list(l[c]) for c in COLORS} for l in lays]},
                  open(sys.argv[2], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
