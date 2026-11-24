#!/usr/bin/env bash
# W11 batch 비교 학습 감시. 지켜보는 학습 중 하나라도 끝나거나(완료) 멈추면(kill·오류) 한 줄씩 출력하고 종료한다.
# 기다리는 동안은 아무것도 출력하지 않는다 — Claude 가 백그라운드로 돌리면 끝날 때만 깨어난다 (Trainingbatch.md 3-3절).
#   bash docs/W11/watch_training.sh          → batch 16, 32 둘 다
#   bash docs/W11/watch_training.sh 32       → 남은 것만
# 출력 형식: DONE|FAILED <job> | <내용>    마지막 줄: STILL_RUNNING <남은 batch> (없으면 ALL_FINISHED)
set -uo pipefail

STEPS=${STEPS:-3000}
POLL=${POLL:-60}                    # 몇 초마다 확인
OUT="$HOME/UROP/outputs/cosmos_policy/w9_mirobot"
BATCHES=("$@"); [ ${#BATCHES[@]} -eq 0 ] && BATCHES=(16 32)

job() { echo "w11_t01_t30_two_view_b$1_${STEPS}"; }
alive() { pgrep -f "docs.W9.d405.train.*--job-name $(job "$1")( |\$)" >/dev/null; }
last_iter() {  # 마지막 진행 줄: "<step> : iter_speed <초> … | Loss: <값>", 없으면 "Iteration <n>"
  local L=$OUT/$(job "$1").log x
  x=$(grep -a -oE "[0-9]+ : iter_speed [0-9.]+ seconds per iteration \| Loss: [0-9.]+" "$L" 2>/dev/null | tail -1)
  [ -z "$x" ] && x=$(grep -a -oE "Iteration [0-9]+: .*Loss: [0-9.]+" "$L" 2>/dev/null | tail -1)
  echo "${x:-진행 기록 없음}"
}

status() {  # 끝났으면 한 줄 출력하고 0, 아직 돌면 1
  local b=$1 j L; j=$(job "$b"); L=$OUT/$j.log
  if [ ! -f "$L" ]; then echo "FAILED $j | 로그가 없다 ($L)"; return 0; fi
  if alive "$b"; then return 1; fi
  local ckpt; ckpt=$(cat "$OUT/$j/checkpoints/latest_checkpoint.txt" 2>/dev/null)
  if grep -aq "Done with training." "$L" && [ "$ckpt" = "$(printf 'iter_%09d' "$STEPS")" ]; then
    echo "DONE $j | $(date '+%m-%d %H:%M') | 마지막 체크포인트 $ckpt | $(last_iter "$b")"
  else
    local err; err=$(grep -a -m1 -oE "CUDA out of memory|OutOfMemoryError|ChildFailedError|Killed|[A-Za-z]+Error: [^|]{0,80}" "$L" | head -1)
    echo "FAILED $j | $(date '+%m-%d %H:%M') | 프로세스 없음 | 마지막 체크포인트 ${ckpt:-없음} | 오류: ${err:-로그에 오류 없음(외부에서 kill?)} | $(last_iter "$b")"
  fi
  return 0
}

while true; do
  ended=(); left=()
  for b in "${BATCHES[@]}"; do
    if line=$(status "$b"); then echo "$line"; ended+=("$b"); else left+=("$b"); fi
  done
  if [ ${#ended[@]} -gt 0 ]; then
    if [ ${#left[@]} -gt 0 ]; then echo "STILL_RUNNING ${left[*]}"; else echo "ALL_FINISHED"; fi
    exit 0
  fi
  sleep "$POLL"
done
