"""3단계 재현 검사: 식에 쓰지 않은 W10 배치 L21–L30 에서 자동 경로가 사람이 닫은 위치와 얼마나 다른가.

배경: 닫는 위치 식을 90개로 맞췄으니 같은 90개로 확인하면 오차가 작게 나온다(docs/W11/README.md#doc-auto-collect 6절, 사용자 결정 11/10).
L01–L20(60개)으로 식을 다시 맞추고, L21–L30(30개)의 첫 손목 사진을 자동 측정(보정값도 L01–L20 으로만 맞춘 것)해
실제 자동 수집과 같은 계산(auto_pick.plan_pick)으로 경로를 만든 뒤 사람이 닫은 위치와 비교한다. 로봇·카메라 없음.

    docs/W9/.venv/Scripts/python.exe docs/W11/step3_holdout.py      # 요약 + docs/W11/data/step3_holdout.csv
"""
from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(REPO), str(HERE)]

import cv2  # noqa: E402

import w10_demo_stats as demos  # noqa: E402
from common.block_layout import estimate_layout  # noqa: E402
from docs.W9.d405.auto_pick import CLOSE_Z, FIT_X, FIT_Y, GAPS_S, plan_pick  # noqa: E402

KEY_INTERVAL_S = 0.171  # W10 median same-direction interval, AUTO_COLLECT.md 4-4
AUTO_STOP_S = 3.0


def fit_line(rows, target, column):
    a, b = np.polyfit([r[column] for r in rows], [r[target] for r in rows], 1)
    return float(a), float(b)


def predicted_times(plan):
    """F8→close and recording length the virtual keyboard would give, from W10 medians."""
    t = 0.0
    for key, count, gap in plan.segments():
        t += GAPS_S[gap] + (count - 1) * KEY_INTERVAL_S
    return t, t + GAPS_S['close_to_lift'] + AUTO_STOP_S


def last_cart_before(events, t):
    states = [r for r in events if r['kind'] == 'state' and r.get('cart') and r['t_s'] <= t]
    return states[-1]['cart']


def stats(values):
    a = np.abs(np.asarray(values, float))
    return f'평균 {a.mean():.1f} · p95 {np.percentile(a, 95):.1f} · 최대 {a.max():.1f}'


def main():
    folders = sorted(p for p in demos.DATA.glob('L[0-9][0-9]_*') if p.is_dir())
    rows = {p.name: demos.analyse(p) for p in folders}
    train = [r for r in rows.values() if int(r['layout'][1:]) <= 20]
    test = [r for r in rows.values() if int(r['layout'][1:]) > 20]
    fit20 = (fit_line(train, 'close_x', 'bx'), fit_line(train, 'close_y', 'by'))
    fit90 = (FIT_X, FIT_Y)
    print(f'L01–L20 {len(train)}개로 맞춘 식: X = {fit20[0][0]:.2f}·x + {fit20[0][1]:.1f}, '
          f'Y = {fit20[1][0]:.2f}·y {fit20[1][1]:+.1f}   (90개 식 X = {FIT_X[0]}·x + {FIT_X[1]}, Y = {FIT_Y[0]}·y {FIT_Y[1]:+})')

    out = []
    for r in test:
        folder = demos.DATA / r['name']
        events = demos.read_jsonl(folder / 'robot.jsonl')
        _, start, _ = demos.take_window(events)
        rgb = cv2.cvtColor(cv2.imread(str(folder / 'rgb/00000000.png')), cv2.COLOR_BGR2RGB)
        doc = estimate_layout(rgb, last_cart_before(events, start['t_s']))
        auto = doc['blocks'][r['color']]
        row = dict(name=r['name'], color=r['color'], planned_x_cm=r['bx'], planned_y_cm=r['by'],
                   auto_x_cm=None if auto is None else auto[0], auto_y_cm=None if auto is None else auto[1],
                   measure_errors=';'.join(f'{k}: {v}' for k, v in doc['errors'].items()),
                   human_x=r['close_x'], human_y=r['close_y'], human_z=r['close_z'],
                   human_t_close=r['t_close'], human_t_total=r['t_total'])
        for label, block, fit in (('auto20', auto, fit20), ('planned20', (r['bx'], r['by']), fit20),
                                  ('auto90', auto, fit90)):
            if block is None:
                continue
            plan = plan_pick(r['color'], block, CLOSE_Z, fit=fit)
            row[f'{label}_x'], row[f'{label}_y'] = plan.target_mm[:2]
            row[f'{label}_fx'], row[f'{label}_fy'] = plan.fitted_mm
            row[f'{label}_dx'] = round(plan.target_mm[0] - r['close_x'], 2)
            row[f'{label}_dy'] = round(plan.target_mm[1] - r['close_y'], 2)
            row[f'{label}_dist'] = round(math.hypot(row[f'{label}_dx'], row[f'{label}_dy']), 2)
            row[f'{label}_fdist'] = round(math.hypot(plan.fitted_mm[0] - r['close_x'],
                                                     plan.fitted_mm[1] - r['close_y']), 2)
            if label == 'auto20':
                row['pred_t_close'], row['pred_t_total'] = (round(v, 2) for v in predicted_times(plan))
        out.append(row)

    ok = [r for r in out if 'auto20_dist' in r]
    print(f'L21–L30 {len(out)}개, 자동 측정 성공 {len(ok)}개', [r['name'] + ' ' + r['measure_errors']
                                                         for r in out if 'auto20_dist' not in r])
    d_meas = [math.hypot(r['auto_x_cm'] - r['planned_x_cm'], r['auto_y_cm'] - r['planned_y_cm']) * 10 for r in ok]
    print(f'자동 측정 − 계획 좌표 (mm): {stats(d_meas)}')
    print('\n계획한 닫는 위치 − 사람이 닫은 위치 (mm), L21–L30')
    for label, name in (('auto20', 'L01–L20 식 + 자동 측정 (③ 본 결과)'), ('planned20', 'L01–L20 식 + 계획 좌표'),
                        ('auto90', '90개 식 + 자동 측정 (참고: 식에 이 30개가 들어 있음)')):
        sub = [r for r in out if f'{label}_dist' in r]
        dx = np.array([r[f'{label}_dx'] for r in sub])
        dy = np.array([r[f'{label}_dy'] for r in sub])
        exact = sum(r[f'{label}_dist'] < 1e-6 for r in sub)
        print(f'  {name:44s} 거리 {stats([r[f"{label}_dist"] for r in sub])} | 5 mm 칸 반올림 전 '
              f'{stats([r[f"{label}_fdist"] for r in sub])} | dX 평균 {dx.mean():+.1f} dY 평균 {dy.mean():+.1f} '
              f'| 같은 칸 {exact} · 한 칸(5 mm) 이내 {sum(r[f"{label}_dist"] <= 5 + 1e-6 for r in sub)} · '
              f'10 mm 넘음 {sum(r[f"{label}_dist"] > 10 + 1e-6 for r in sub)}')
    train_d = [math.hypot(fit20[0][0]*r['bx'] + fit20[0][1] - r['close_x'],
                          fit20[1][0]*r['by'] + fit20[1][1] - r['close_y']) for r in train]
    print(f'  참고: L01–L20 식을 L01–L20 자신에 (반올림 전) 거리 {stats(train_d)}')
    print('\n큰 순서 (L01–L20 식 + 자동 측정):')
    for r in sorted(ok, key=lambda r: -r['auto20_dist'])[:6]:
        print(f"  {r['name']:10s} 계획 X{r['auto20_x']} Y{r['auto20_y']}  사람 X{r['human_x']:.2f} Y{r['human_y']:.2f}  "
              f"dX {r['auto20_dx']:+.0f} dY {r['auto20_dy']:+.0f}  자동측정 ({r['auto_x_cm']:.2f}, {r['auto_y_cm']:.2f}) "
              f"계획좌표 ({r['planned_x_cm']}, {r['planned_y_cm']})")
    print('\n닫는 Z: 계획 70.72, 사람', {z: sum(abs(r['human_z'] - z) < 1e-6 for r in out) for z in (60.72, 65.72, 70.72, 75.72)})
    tc = np.array([r['pred_t_close'] - r['human_t_close'] for r in ok])
    tt = np.array([r['pred_t_total'] - r['human_t_total'] for r in ok])
    print(f"시간 (자동 예상 − 사람): F8→닫기 평균 {tc.mean():+.1f} s (범위 {tc.min():+.1f}…{tc.max():+.1f}), "
          f"녹화 길이 평균 {tt.mean():+.1f} s; 자동 예상 녹화 길이 "
          f"{np.median([r['pred_t_total'] for r in ok]):.1f} s (사람 {np.median([r['human_t_total'] for r in ok]):.1f} s), 중앙값")

    path = HERE / 'data/step3_holdout.csv'
    keys = list(dict.fromkeys(k for r in out for k in r))
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, keys)
        writer.writeheader()
        writer.writerows({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()} for r in out)
    print('\nCSV', path.relative_to(REPO))


if __name__ == '__main__':
    main()
