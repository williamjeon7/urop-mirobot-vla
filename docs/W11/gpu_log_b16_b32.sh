#!/usr/bin/env bash
# W11 batch 16·32 학습 중 GPU 메모리·전력·사용률을 INTERVAL 초마다 CSV 로 남긴다.
# GPU 0·1 = batch 16, 2·3 = batch 32 (Trainingbatch.md 0절). 그 batch 의 학습이 살아 있을 때만 그 GPU 줄을 적는다
# — 먼저 끝난 쪽의 빈 GPU 값이 평균에 섞이지 않게. 두 학습이 다 끝나면 스스로 끝난다.
#   tmux new -d -s w11_gpu 'bash docs/W11/gpu_log_b16_b32.sh; exec bash'
# 요약: python3 docs/W11/gpu_stats_b16_b32.py
set -uo pipefail
INTERVAL=${INTERVAL:-10}
CSV=${CSV:-"$HOME/UROP/docs/W11/data/gpu_b16_b32.csv"}
alive() { pgrep -f "docs.W9.d405.train.*--job-name w11_t01_t30_two_view_b$1_3000( |\$)" >/dev/null; }
[ -f "$CSV" ] || echo "time,batch,gpu,memory_used_mib,power_w,util_pct" > "$CSV"
while :; do
  a16=0; a32=0; alive 16 && a16=1; alive 32 && a32=1
  [ $a16 -eq 0 ] && [ $a32 -eq 0 ] && { echo "$(date '+%m-%d %H:%M') 두 학습 모두 끝 — 기록 종료"; exit 0; }
  t=$(date '+%Y-%m-%d %H:%M:%S')
  nvidia-smi --query-gpu=index,memory.used,power.draw,utilization.gpu --format=csv,noheader,nounits |
  while IFS=', ' read -r i m p u; do
    case $i in 0|1) b=16; on=$a16 ;; 2|3) b=32; on=$a32 ;; *) continue ;; esac
    [ "$on" -eq 1 ] && echo "$t,$b,$i,$m,$p,$u"
  done >> "$CSV"
  sleep "$INTERVAL"
done
