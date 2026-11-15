"""넓은 범위 수집 전에 배치마다 세 색의 자동 경로를 계산해 본다 (로봇 · 카메라 없이). collect_wide.ps1 이 부른다.

usage: docs/W9/.venv/Scripts/python.exe docs/W11/collect_wide_check.py <train_layouts_wide.json> <배치 이름>...
배치 좌표는 [가로, 세로] cm. capture --auto --wide 와 같은 plan_pick(wide=True) 를 쓴다
(layout.json `blocks` = (세로 − 30, 가로)). 경로를 못 만드는 색이 하나라도 있으면 종료 코드 1.
실제 수집에서는 손목 사진으로 잰 값으로 다시 계산하므로, 놓인 자리가 조금 다르면 결과도 조금 다를 수 있다.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from docs.W9.d405.auto_pick import COLORS, plan_pick  # noqa: E402


def check(layout):
    """{색: (Plan 또는 None, 오류 문자열)}"""
    out = {}
    for color in COLORS:
        g, s = layout[color]
        try:
            out[color] = (plan_pick(color, (s - 30, g), wide=True), '')
        except ValueError as error:
            out[color] = (None, str(error))
    return out


def main():
    doc = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    bad = []
    for name in sys.argv[2:]:
        layout = doc['layouts'][name]
        results = check(layout)
        for color, (plan, error) in results.items():
            g, s = layout[color]
            where = f'{name} {color:5} (가로 {g:g}, 세로 {s:g})'
            if plan is None:
                print(f'  {where}: 경로 없음 — {error}')
            else:
                x, y, _ = plan.target_mm
                kind = 'Z 150.72 로 내려가 옆으로' if plan.pre_down_steps else '보통 경로'
                print(f'  {where}: 닫는 X {x:g} Y {y:g}, {kind}')
        if any(plan is None for plan, _ in results.values()):
            bad.append(name)
    if bad:
        print(f'CHECK_FAIL {len(bad)}/{len(sys.argv) - 2} 배치: {" ".join(bad)}')
        sys.exit(1)
    print(f'CHECK_OK {len(sys.argv) - 2} 배치')


if __name__ == '__main__':
    main()
