#!/usr/bin/env bash
# W11 유효 batch 비교 학습 한 개를 실행한다. tmux 안에서 부른다 (Trainingbatch.md 3절).
#   bash docs/W11/train_batch.sh 16   → GPU 0,1 · accum 8  · 포트 12341
#   bash docs/W11/train_batch.sh 32   → GPU 2,3 · accum 16 · 포트 12342
# STEPS=3 bash docs/W11/train_batch.sh 16 처럼 update 수를 바꿀 수 있다 (기본 3000, job 이름에 들어간다).
set -uo pipefail

B=${1:-}
case "$B" in
  16) GPUS=0,1; ACCUM=8;  PORT=12341 ;;
  32) GPUS=2,3; ACCUM=16; PORT=12342 ;;
  *) echo "사용법: bash docs/W11/train_batch.sh 16|32"; exit 2 ;;
esac
STEPS=${STEPS:-3000}

cd "$HOME/UROP" || exit 1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
CKPT=$PWD/cosmos-policy/models/Cosmos-Policy-LIBERO-Predict2-2B/Cosmos-Policy-LIBERO-Predict2-2B.pt
OUT=outputs/cosmos_policy/w9_mirobot
JOB=w11_t01_t30_two_view_b${B}_${STEPS}

if [ ! -f "$CKPT" ]; then echo "초기 가중치가 없다: $CKPT"; exit 1; fi
if [ -e "$OUT/$JOB" ]; then
  echo "이미 $OUT/$JOB 가 있다 — 이어 갈지 처음부터 할지 정하고, 처음부터면 그 폴더와 $OUT/$JOB.log 를 지운다"; exit 1
fi
mkdir -p "$OUT"

echo "시작 $(date '+%F %T') | job $JOB | GPU $GPUS | 유효 batch $((2 * ACCUM)) (2 x 1 x $ACCUM) | 포트 $PORT | update $STEPS"
CUDA_VISIBLE_DEVICES=$GPUS cosmos-policy/.venv/bin/python -m docs.W9.d405.train \
  --cosmos-repo cosmos-policy --data-dir data/hdf5_w11 --checkpoint "$CKPT" \
  --gpus 2 --batch-size 1 --accum "$ACCUM" --steps "$STEPS" --master-port "$PORT" \
  --job-name "$JOB" --run 2>&1 | tee "$OUT/$JOB.log"
echo "끝 $(date '+%F %T') | 종료 코드 ${PIPESTATUS[0]} | 로그 $OUT/$JOB.log"
