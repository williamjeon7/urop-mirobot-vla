"""W10 사람 시연 90개(L01–L30 × 3색)의 녹화 구간 명령을 읽어 자동 수집의 목표 위치·닫는 Z·키 간격 근거를 잰다.

배경: W11 데이터 수집 자동화(docs/W11/README.md#doc-auto-collect)는 사람과 같은 키 입력을 흉내 낸다. 사람이 어디서, 어떤 순서와
간격으로 눌렀는지를 로봇·카메라 없이 robot.jsonl 과 layout.json 만으로 확인한다.

    docs/W9/.venv/Scripts/python.exe docs/W11/w10_demo_stats.py          # 요약 출력 + docs/W11/data/w10_demo_stats.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / 'Mirobot_data/W10'
INITIAL = (198.67, 0.0, 230.72, 0.0, 0.0, 0.0)
AXES = 'XYZABC'
CLOSED_S, OPEN_S = 60.0, 40.0
SERVER_FIT = dict(X=(9.87, 292.7), Y=(10.15, -3.6))  # 11/09 서버 채팅에서 구한 식 (blocks cm → mm)
CANONICAL = re.compile(r'^(Y[+-] )?(X[+-] )?Z- close Z\+$')


def read_jsonl(path):
    with open(path, encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def pose_of(cmd):
    if not re.match(r'\s*G0\b', cmd, re.I):
        return None
    values = dict(re.findall(r'([XYZABC])(-?\d+(?:\.\d+)?)', cmd.upper()))
    return tuple(float(values[a]) for a in AXES) if set(values) == set(AXES) else None


def gripper_of(cmd):
    match = re.fullmatch(r'\s*M4\s+S(\d+(?:\.\d+)?)\s*', cmd, re.I)
    return float(match[1]) if match else None


def take_window(events):
    """prepare.py 와 같은 규칙: 마지막 RESET 뒤의 F8 시작–종료 하나."""
    after = max((r['t_s'] for r in events if r['kind'] == 'capture_reset'), default=-math.inf)
    starts = [r for r in events if r['kind'] == 'capture_start' and r['t_s'] > after]
    ends = [r for r in events if r['kind'] == 'capture_end' and r['t_s'] > after]
    if len(starts) != 1 or len(ends) != 1 or ends[0]['t_s'] <= starts[0]['t_s']:
        raise ValueError('need exactly one F8–end interval after the last reset')
    return after, starts[0], ends[0]


def step_label(prev, pose):
    diff = [b - a for a, b in zip(prev, pose)]
    changed = [i for i, d in enumerate(diff) if abs(d) > 1e-6]
    if not changed:
        return 'same'
    if len(changed) > 1:
        return 'multi'
    i = changed[0]
    return AXES[i] + ('+' if diff[i] > 0 else '-')


def labelled_commands(commands, pose):
    """command 이벤트 → (t, label, pose, cmd). pose 는 그 명령 뒤 스크립트의 목표 자세."""
    out = []
    for r in commands:
        cmd = r['cmd']
        target = pose_of(cmd)
        if target is not None:
            out.append((r['t_s'], step_label(pose, target), target, cmd))
            pose = target
            continue
        s = gripper_of(cmd)
        if s is not None:
            out.append((r['t_s'], 'close' if s == CLOSED_S else 'open' if s == OPEN_S else f'S{s:g}', pose, cmd))
        elif cmd.strip() != '?':
            out.append((r['t_s'], cmd.strip(), pose, cmd))
    return out, pose


def runs(labelled):
    """같은 label 이 이어진 묶음 → [label, count, first_t, last_t, times]."""
    groups = []
    for t, lab, _, _ in labelled:
        if groups and groups[-1][0] == lab and lab not in ('close', 'open'):
            groups[-1][1] += 1
            groups[-1][3] = t
            groups[-1][4].append(t)
        else:
            groups.append([lab, 1, t, t, [t]])
    return groups


def on_grid(pose):
    k = [(pose[0] - INITIAL[0]) / 5, (pose[1] - INITIAL[1]) / 5, (pose[2] - INITIAL[2]) / 5]
    return all(abs(v - round(v)) < 1e-3 for v in k) and all(abs(a) < 1e-6 for a in pose[3:])


def analyse(folder):
    events = read_jsonl(folder / 'robot.jsonl')
    layout = json.loads((folder / 'layout.json').read_text(encoding='utf-8'))
    after, start, end = take_window(events)
    t0, t1 = start['t_s'], end['t_s']
    commands = [r for r in events if r['kind'] == 'command']
    before, pose0 = labelled_commands([r for r in commands if r['t_s'] <= t0], INITIAL)
    inside, _ = labelled_commands([r for r in commands if t0 < r['t_s'] <= t1], pose0)
    post, _ = labelled_commands([r for r in commands if r['t_s'] > t1], inside[-1][2] if inside else pose0)
    groups = runs(inside)
    tokens = ' '.join(g[0] for g in groups)
    closes = [x for x in inside if x[1] == 'close']
    if not closes:
        raise ValueError('no M4 S60 inside the recording')
    t_close, _, close_pose, _ = closes[0]
    lifts = [x for x in inside if x[0] > t_close and x[1] == 'Z+']
    states = [r for r in events if r['kind'] == 'state' and r.get('cart')]
    at_close = max((r for r in states if r['t_s'] <= t_close), key=lambda r: r['t_s'])
    pickup = next((r for r in events if r['kind'] == 'pickup_close' and r['t_s'] > after), None)
    grip_before = [x for x in before if x[1] in ('open', 'close') and x[0] > after]
    moves_inside = [x for x in inside if x[1] not in ('close', 'open')]
    bx, by = layout['blocks'][layout['target']]
    intervals = [b - a for g in groups if g[0] in ('X+', 'X-', 'Y+', 'Y-', 'Z+', 'Z-')
                 for a, b in zip(g[4], g[4][1:])]
    gaps = {}
    for g, h in zip(groups, groups[1:]):
        key = f"{g[0][0] if g[0][0] in 'XY' else g[0]}→{h[0][0] if h[0][0] in 'XY' else h[0]}"
        gaps.setdefault(key, h[2] - g[3])
    return dict(
        name=folder.name, layout=layout['layout_id'], color=layout['target'], source=layout.get('source'),
        bx=bx, by=by, end_status=end.get('status'), resets=sum(r['kind'] == 'capture_reset' for r in events),
        start_pose_initial=all(abs(a - b) < 1e-6 for a, b in zip(pose0, INITIAL)),
        tokens=tokens, canonical=bool(CANONICAL.match(tokens)),
        runs=' '.join(f'{g[0]}×{g[1]}' if g[1] > 1 else g[0] for g in groups),
        n_cmd=len(inside), n_move=len(moves_inside),
        close_x=close_pose[0], close_y=close_pose[1], close_z=close_pose[2], close_on_grid=on_grid(close_pose),
        close_abc=close_pose[3:], meas_x=at_close['cart'][0], meas_y=at_close['cart'][1], meas_z=at_close['cart'][2],
        meas_state=at_close.get('state'), meas_age_ms=(t_close - at_close['t_s']) * 1000,
        baseline_z=pickup.get('baseline_z') if pickup else None,
        t_first_move=(moves_inside[0][0] - t0) if moves_inside else None, t_close=t_close - t0,
        t_close_to_lift=(lifts[0][0] - t_close) if lifts else None,
        t_lift_to_end=(t1 - lifts[0][0]) if lifts else None, n_lift=len(lifts), t_total=t1 - t0,
        lift_end_z=lifts[-1][2][2] if lifts else None,
        open_before=(grip_before[-1][1] == 'open') if grip_before else None,
        open_lead_s=(t0 - grip_before[-1][0]) if grip_before else None,
        post=' '.join(f'{g[0]}×{g[1]}' if g[1] > 1 else g[0] for g in runs(post)),
        min_z=min(x[2][2] for x in moves_inside), intervals=intervals, gaps=gaps,
        xy_range=(min(x[2][0] for x in moves_inside), max(x[2][0] for x in moves_inside),
                  min(x[2][1] for x in moves_inside), max(x[2][1] for x in moves_inside)),
    )


def q(values, *ps):
    values = np.asarray([v for v in values if v is not None], float)
    return [float(np.percentile(values, p)) for p in ps]


def fit(rows, target, columns):
    A = np.column_stack([[r[c] for r in rows] for c in columns] + [np.ones(len(rows))])
    y = np.array([r[target] for r in rows])
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    return coef, y - A @ coef


def describe(res):
    a = np.abs(res)
    return f'평균 {a.mean():.1f} · p95 {np.percentile(a, 95):.1f} · 최대 {a.max():.1f} mm'


def summary(rows):
    print(f'녹화 {len(rows)}개, 녹화 구간: prepare.py 규칙 (마지막 RESET 뒤 F8–종료)')
    print('종료 상태', Counter(r['end_status'] for r in rows), ' 시작 자세=초기 자세',
          sum(r['start_pose_initial'] for r in rows))
    print('\n## 순서')
    print('정형(Y→X→Z-→닫기→Z+)', sum(r['canonical'] for r in rows))
    for tokens, n in Counter(r['tokens'] for r in rows).most_common():
        names = [r['name'] for r in rows if r['tokens'] == tokens]
        print(f'  {n:3d}  {tokens}   {", ".join(names) if n <= 6 else ""}')
    print('닫은 자세 5 mm 격자·ABC 0', sum(r['close_on_grid'] for r in rows))
    print('녹화 전 열기(S40) 있음', Counter(r['open_before'] for r in rows), ' 열기→F8 초',
          [round(v, 1) for v in q([r['open_lead_s'] for r in rows], 0, 50, 100)])
    print('\n## 녹화 뒤 명령 (capture_end 이후)')
    for post, n in Counter(re.sub(r'×\d+', '×n', r['post']) for r in rows).most_common(8):
        print(f'  {n:3d}  {post}')

    print('\n## 변환식 (닫기 직전 명령 X·Y vs 목표 블록 layout.json blocks cm)')
    for label, sub in (('전체', rows), ('measured', [r for r in rows if r['source'] == 'measured']),
                       ('planned', [r for r in rows if r['source'] == 'planned'])):
        (ax, bx_), rx = fit(sub, 'close_x', ['bx'])
        (ay, by_), ry = fit(sub, 'close_y', ['by'])
        print(f'{label:9s} n={len(sub):2d}  X = {ax:.2f}·x + {bx_:.1f}  ({describe(rx)})   '
              f'Y = {ay:.2f}·y {by_:+.1f}  ({describe(ry)})   2D {describe(np.hypot(rx, ry))}')
    _, rx2 = fit(rows, 'close_x', ['bx', 'by'])
    _, ry2 = fit(rows, 'close_y', ['bx', 'by'])
    cx, _ = fit(rows, 'close_x', ['bx', 'by'])
    cy, _ = fit(rows, 'close_y', ['bx', 'by'])
    print(f'x·y 둘 다   X = {cx[0]:.2f}·x {cx[1]:+.2f}·y {cx[2]:+.1f} ({describe(rx2)})   '
          f'Y = {cy[0]:.2f}·x {cy[1]:+.2f}·y {cy[2]:+.1f} ({describe(ry2)})   2D {describe(np.hypot(rx2, ry2))}')
    sx = np.array([r['close_x'] - (SERVER_FIT['X'][0] * r['bx'] + SERVER_FIT['X'][1]) for r in rows])
    sy = np.array([r['close_y'] - (SERVER_FIT['Y'][0] * r['by'] + SERVER_FIT['Y'][1]) for r in rows])
    print(f'서버 식 그대로  X {describe(sx)}  Y {describe(sy)}  2D {describe(np.hypot(sx, sy))}')
    for target_m, target_c in (('meas_x', 'X'), ('meas_y', 'Y')):
        coef, res = fit(rows, target_m, ['bx' if target_c == 'X' else 'by'])
        print(f'실제 위치({target_m}) {target_c} = {coef[0]:.2f}·{"x" if target_c == "X" else "y"} {coef[1]:+.1f}  ({describe(res)})')
    dx = np.array([r['meas_x'] - r['close_x'] for r in rows])
    dy = np.array([r['meas_y'] - r['close_y'] for r in rows])
    print(f'명령 − 실제 (닫는 순간)  X {dx.mean():+.2f}±{dx.std():.2f}  Y {dy.mean():+.2f}±{dy.std():.2f} mm  '
          f'state 나이 {[round(v) for v in q([r["meas_age_ms"] for r in rows], 50, 100)]} ms  '
          f'상태 {Counter(r["meas_state"] for r in rows)}')
    print('거리(베이스→블록 cm)별 2D 오차 (서버 식):')
    dist = np.array([math.hypot(r['bx'] + 30, r['by']) for r in rows])
    err = np.hypot(sx, sy)
    for lo, hi in ((15, 21), (21, 24), (24, 27), (27, 35)):
        m = (dist >= lo) & (dist < hi)
        if m.any():
            print(f'  {lo}–{hi} cm  n={m.sum():2d}  평균 {err[m].mean():.1f}  최대 {err[m].max():.1f} mm')
    worst = sorted(zip(err, rows), key=lambda e: -e[0])[:5]
    print('  큰 순서:', ', '.join(f'{r["name"]} {e:.1f} mm (dx {r["close_x"] - SERVER_FIT["X"][0] * r["bx"] - SERVER_FIT["X"][1]:+.1f}, '
                                   f'dy {r["close_y"] - SERVER_FIT["Y"][0] * r["by"] - SERVER_FIT["Y"][1]:+.1f})' for e, r in worst))

    print('\n## 닫는 Z')
    print('명령 Z', Counter(round(r['close_z'], 2) for r in rows).most_common())
    by_z = defaultdict(list)
    for r in rows:
        by_z[round(r['close_z'], 2)].append(r)
    for z, sub in sorted(by_z.items()):
        d = [math.hypot(r['bx'] + 30, r['by']) for r in sub]
        print(f'  Z {z:6.2f} n={len(sub):2d}  거리 {np.mean(d):.1f} cm ({min(d):.1f}–{max(d):.1f})  '
              f'세로 {np.mean([r["bx"] + 30 for r in sub]):.1f}  가로 {np.mean([r["by"] for r in sub]):+.1f}  '
              f'색 {dict(Counter(r["color"] for r in sub))}  '
              f'배치 {dict(Counter("L01–10" if int(r["layout"][1:]) <= 10 else "L11–20" if int(r["layout"][1:]) <= 20 else "L21–30" for r in sub))}  '
              f'실제 Z(baseline) {np.mean([r["baseline_z"] for r in sub]):.2f}')
    zc, zres = fit(rows, 'close_z', ['bx', 'by'])
    dist_col = [dict(r, dist=math.hypot(r['bx'] + 30, r['by'])) for r in rows]
    zd, zdres = fit(dist_col, 'close_z', ['dist'])
    print(f'Z = {zc[0]:+.2f}·x {zc[1]:+.2f}·y {zc[2]:+.1f} ({describe(zres)})   Z = {zd[0]:+.2f}·거리 {zd[1]:+.1f} ({describe(zdres)})'
          f'   고정 70.72 ({describe(np.array([r["close_z"] - 70.72 for r in rows]))})')
    print(f'상관: Z~세로 {np.corrcoef([r["bx"] for r in rows], [r["close_z"] for r in rows])[0, 1]:+.2f}  '
          f'Z~가로 {np.corrcoef([r["by"] for r in rows], [r["close_z"] for r in rows])[0, 1]:+.2f}  '
          f'Z~거리 {np.corrcoef([d["dist"] for d in dist_col], [r["close_z"] for r in rows])[0, 1]:+.2f}  '
          f'Z~배치번호 {np.corrcoef([int(r["layout"][1:]) for r in rows], [r["close_z"] for r in rows])[0, 1]:+.2f}')
    bz = np.array([r['baseline_z'] - r['close_z'] for r in rows])
    print(f'실제 Z − 명령 Z (pickup_close baseline_z) {bz.mean():+.2f}±{bz.std():.2f} mm  범위 {bz.min():+.2f}…{bz.max():+.2f}')
    print('구간 안 최저 명령 Z', min(r['min_z'] for r in rows), '  X 범위', min(r['xy_range'][0] for r in rows),
          max(r['xy_range'][1] for r in rows), '  Y 범위', min(r['xy_range'][2] for r in rows), max(r['xy_range'][3] for r in rows))

    print('\n## 시간')
    iv = [v for r in rows for v in r['intervals']]
    print(f'같은 방향 키 간격 n={len(iv)}  p10/50/90 = {[round(v, 3) for v in q(iv, 10, 50, 90)]} s, '
          f'0.3 s 넘는 것 {sum(v > .3 for v in iv)}개')
    keys = Counter(k for r in rows for k in r['gaps'])
    for key, n in keys.most_common(12):
        vals = [r['gaps'][key] for r in rows if key in r['gaps']]
        print(f'  전환 {key:10s} n={n:2d}  p10/50/90 = {[round(v, 2) for v in q(vals, 10, 50, 90)]} s')
    for name, label in (('t_first_move', 'F8→첫 이동'), ('t_close', 'F8→닫기'), ('t_close_to_lift', '닫기→첫 올리기'),
                        ('t_lift_to_end', '첫 올리기→종료'), ('t_total', '녹화 길이'), ('n_cmd', '명령 수'),
                        ('n_move', '이동 명령 수'), ('n_lift', '올리기 명령 수'), ('lift_end_z', '올린 마지막 Z')):
        print(f'  {label:12s} min/p50/max = {[round(v, 2) for v in q([r[name] for r in rows], 0, 50, 100)]}')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--csv', type=Path, default=REPO / 'docs/W11/data/w10_demo_stats.csv')
    args = parser.parse_args()
    folders = sorted(p for p in DATA.glob('L[0-9][0-9]_*') if p.is_dir())
    rows = [analyse(p) for p in folders]
    summary(rows)
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    skip = {'intervals', 'gaps', 'xy_range', 'close_abc'}
    with args.csv.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, [k for k in rows[0] if k not in skip])
        writer.writeheader()
        for r in rows:
            writer.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k not in skip})
    print('\nCSV', args.csv.relative_to(REPO))


if __name__ == '__main__':
    main()
