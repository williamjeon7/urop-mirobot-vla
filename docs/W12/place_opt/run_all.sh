#!/usr/bin/env bash
# W12 PLACE 최적화: 체크포인트마다 균형 배정표 28회 (1000 → 2000 → 3000, 같은 표 · 같은 장면 순서). tmux place_opt.
# 04:40 부터의 최종 확인(--fixed)은 세 결과를 본 뒤 따로 띄운다.
cd "$(dirname "$0")/../../.."
export PLACE_LOST=${PLACE_LOST-blue}   # 11/23 01:20 파랑을 잃음 (place_opt.py LOST)
L=Mirobot_data/W12/place_opt
mkdir -p $L
urop/bin/python docs/W12/place_opt/place_opt.py --only-ckpt 1000 --deadline ${D1:-2026-11-22T23:20} 2>&1 | tee -a $L/console.log
urop/bin/python docs/W12/place_opt/place_opt.py --only-ckpt 2000 --deadline ${D2:-2026-11-23T02:10} 2>&1 | tee -a $L/console.log
urop/bin/python docs/W12/place_opt/place_opt.py --only-ckpt 3000 --deadline ${D3:-2026-11-23T05:00} 2>&1 | tee -a $L/console.log
echo "DESIGN_DONE $(date)" | tee -a $L/console.log
# 최종 확인 (자동, 사람 · Claude 없이도 돈다): 사전 기준으로 고른 체크포인트 · 설정을 05:55 까지 반복
read CK CFG < <(urop/bin/python docs/W12/place_opt/final_pick.py)
echo "FINAL_PICK $CK $CFG $(date)" | tee -a $L/console.log
urop/bin/python docs/W12/place_opt/place_opt.py --only-ckpt "$CK" --fixed "$CFG" --tag final --n 40 --deadline ${D4:-2026-11-23T06:25} 2>&1 | tee -a $L/console.log
echo "FINAL_DONE $(date)" | tee -a $L/console.log
