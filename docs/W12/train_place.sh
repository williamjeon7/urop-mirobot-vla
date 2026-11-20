#!/usr/bin/env bash
# W12 놓기(place) 데이터 T1–T20 60개로 W11 b32 와 같은 설정의 학습을 처음부터 끝까지 돌린다. tmux 안에서 부른다.
#   bash docs/W12/train_place.sh
# W11 b32 (docs/W11/train_batch.sh 32) 와 같은 것: LIBERO 가중치에서 출발, GPU 2,3, GPU당 batch 1 × 2장 × accum 16 = 유효 batch 32,
# update 3000, 포트 12342. 다른 것은 데이터(data/hdf5_w12_place)와 job 이름뿐이다.
# 순서 (앞 단계가 실패하면 멈춘다. 다시 치면 끝난 단계는 건너뛴다):
#   1) T5 지시문 임베딩 — 지시문이 새 문장이라 GPU 2 에서 T5-11B 로 만든다 (약 10분, 11/02 hdf5_mix 567초)
#   2) 학습 로더 검사 — GPU 안 씀 (약 1분). two_view 이고 training_ready 여야 한다
#   3) 학습 설정 풀어 보기 (--dryrun) — GPU 2,3 이 보여야 한다
#   4) 학습 — W11 b32 를 혼자 돌린 속도로 약 10시간 (docs/W11/BATCH_SIZE.md 3절), 다른 학습과 같이 돌면 더 걸린다
# STEPS=3 bash docs/W12/train_place.sh 처럼 update 수를 바꿀 수 있다 (job 이름에 들어간다).
set -uo pipefail

GPUS=2,3; ACCUM=16; PORT=12342; STEPS=${STEPS:-3000}
P=data/hdf5_w12_place
cd ~/UROP || exit 1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
PY=cosmos-policy/.venv/bin/python
CKPT=$PWD/cosmos-policy/models/Cosmos-Policy-LIBERO-Predict2-2B/Cosmos-Policy-LIBERO-Predict2-2B.pt
OUT=outputs/cosmos_policy/w9_mirobot
JOB=w12_place_t01_t20_two_view_b32_${STEPS}

[ -f "$CKPT" ] || { echo "초기 가중치가 없다: $CKPT"; exit 1; }
[ -d "$P/mirobot_real" ] || { echo "데이터가 없다: $P/mirobot_real"; exit 1; }
if [ -e "$OUT/$JOB" ]; then
  echo "이미 $OUT/$JOB 가 있다 — 이어 갈지 처음부터 할지 정하고, 처음부터면 그 폴더와 $OUT/$JOB.log 를 지운다"; exit 1
fi

echo "== 1) T5 임베딩 $(date '+%F %T')"
if [ -f "$P/t5_embeddings.pkl" ]; then
  echo "이미 있다: $P/t5_embeddings.pkl"
else
  CUDA_VISIBLE_DEVICES=${GPUS%%,*} $PY -m docs.W9.d405.make_t5 "$P" --model cosmos-policy/models/t5-11b 2>&1 | tee "$P/t5.log"
  [ "${PIPESTATUS[0]}" -eq 0 ] && [ -f "$P/t5_embeddings.pkl" ] || { echo "T5 실패 — $P/t5.log"; exit 1; }
fi

echo "== 2) 학습 로더 검사 $(date '+%F %T')"
CUDA_VISIBLE_DEVICES='' $PY -m tools.check_cosmos_dataset --data-dir "$P" --statistics "$P/dataset_statistics.json" \
  --t5 "$P/t5_embeddings.pkl" --report "$P/loader_validation.json" 2>&1 | tail -5
$PY - "$P/loader_validation.json" <<'PY' || exit 1
import json, sys
r = json.load(open(sys.argv[1]))
ok = r.get("status") == "passed" and r.get("training_ready") and r.get("observation_mode") == "two_view"
print("로더 검사:", r.get("status"), "| training_ready", r.get("training_ready"), "|", r.get("observation_mode"),
      "|", r.get("episodes"), "개", r.get("steps"), "칸")
sys.exit(0 if ok else 1)
PY

echo "== 3) 학습 설정 풀어 보기 $(date '+%F %T')"
CUDA_VISIBLE_DEVICES=$GPUS $PY -m docs.W9.d405.train --cosmos-repo cosmos-policy --data-dir "$P" --checkpoint "$CKPT" \
  --gpus 2 --batch-size 1 --accum "$ACCUM" --steps "$STEPS" --master-port "$PORT" --job-name "$JOB" --dryrun 2>&1 | tail -5
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "설정 풀기 실패"; exit 1; }

mkdir -p "$OUT"
echo "== 4) 학습 시작 $(date '+%F %T') | job $JOB | GPU $GPUS | 유효 batch $((2 * ACCUM)) (2 x 1 x $ACCUM) | 포트 $PORT | update $STEPS"
CUDA_VISIBLE_DEVICES=$GPUS $PY -m docs.W9.d405.train \
  --cosmos-repo cosmos-policy --data-dir "$P" --checkpoint "$CKPT" \
  --gpus 2 --batch-size 1 --accum "$ACCUM" --steps "$STEPS" --master-port "$PORT" \
  --job-name "$JOB" --run 2>&1 | tee "$OUT/$JOB.log"
echo "끝 $(date '+%F %T') | 종료 코드 ${PIPESTATUS[0]} | 로그 $OUT/$JOB.log"
