#!/usr/bin/env bash
# W12 놓기(place) 데이터 T1–T20 60개로 W11 b32 와 같은 설정의 학습을 처음부터 끝까지 돌린다 (석환 쪽). tmux 안에서 부른다.
#   bash docs/W12/train_place.sh
# W11 b32 (docs/W11/train_batch.sh 32) 와 같은 것: LIBERO 가중치(Hugging Face nvidia/Cosmos-Policy-LIBERO-Predict2-2B)에서 출발,
# GPU 2,3, GPU당 batch 1 × 2장 × accum 16 = 유효 batch 32, 학습률 1e-5, update 3000, 포트 12342.
# 다른 것은 데이터(T1–T20 놓기 60개)와 job 이름뿐이다.
#
# 석환과 민수가 같은 60개로 각자 학습한다 (11/19 미팅). 섞이지 않게 석환 것은 따로 둔다 (사용자 11/20):
#   데이터  data/hdf5_w12_place_seokhwan/   HDF5 는 공용 data/hdf5_w12_place 로 링크(읽기만), T5 · 통계 · 검사 결과는 이 폴더
#   출력    outputs/seokhwan/cosmos_policy/w9_mirobot/<job>/ 과 <job>.log
# 공용 폴더 data/hdf5_w12_place 에는 쓰지 않는다. 그 안의 검사 결과 · 통계 파일은 민수 것이라 그대로 둔다.
# 로더와 학습은 --data-dir 에 dataset_statistics_post_norm.json 이 없으면 만들어 쓰고, 검사 결과도 기본으로 그 폴더에 쓴다.
# 그래서 데이터 폴더도 따로 둔다.
#
# 순서 (앞 단계가 실패하면 멈춘다. 다시 치면 끝난 단계는 건너뛴다):
#   0) 석환 데이터 폴더 — 공용 HDF5 60개 링크, 통계는 data/hdf5_mix 에서 복사(W11 과 같은 공식 LIBERO 통계),
#      T5 는 공용 폴더 것을 복사 (11/20 18:24 CPU 로 만든 것, explain/학습과_추론.md 6-2)
#   1) T5 지시문 임베딩 — 0) 에서 복사했으면 건너뛴다. 없으면 GPU 2 에서 T5-11B 로 만든다 (약 10분)
#   2) 학습 로더 검사 — GPU 안 씀 (약 1분). two_view 이고 training_ready 여야 한다
#   3) 학습 설정 풀어 보기 (--dryrun) — GPU 2,3 이 보여야 한다
#   4) 학습 — W11 b32 를 혼자 돌린 속도로 약 10시간 (docs/W11/README.md#doc-batch-size 3절), 다른 학습과 같이 돌면 더 걸린다
# STEPS=3 bash docs/W12/train_place.sh 처럼 update 수를 바꿀 수 있다 (job 이름에 들어간다).
# PREP_ONLY=1 이면 3) 까지만 하고 멈춘다 (GPU 를 쓰지 않는 준비 확인).
set -uo pipefail

GPUS=2,3; ACCUM=16; PORT=12342; STEPS=${STEPS:-3000}
SRC=data/hdf5_w12_place               # 공용 (읽기만)
P=data/hdf5_w12_place_seokhwan        # 석환 데이터 폴더
cd "$HOME/UROP" || exit 1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export IMAGINAIRE_OUTPUT_ROOT=$PWD/outputs/seokhwan
PY=cosmos-policy/.venv/bin/python
CKPT=$PWD/cosmos-policy/models/Cosmos-Policy-LIBERO-Predict2-2B/Cosmos-Policy-LIBERO-Predict2-2B.pt
OUT=$IMAGINAIRE_OUTPUT_ROOT/cosmos_policy/w9_mirobot
JOB=w12_place_t01_t20_two_view_b32_${STEPS}

[ -f "$CKPT" ] || { echo "초기 가중치가 없다: $CKPT"; exit 1; }
[ -d "$SRC/mirobot_real" ] || { echo "공용 데이터가 없다: $SRC/mirobot_real"; exit 1; }
if [ -e "$OUT/$JOB" ]; then
  echo "이미 $OUT/$JOB 가 있다 — 이어 갈지 처음부터 할지 정하고, 처음부터면 그 폴더와 $OUT/$JOB.log 를 지운다"; exit 1
fi

echo "== 0) 석환 데이터 폴더 $P $(date '+%F %T')"
if [ ! -d "$P/mirobot_real" ]; then
  mkdir -p "$P/mirobot_real"
  for f in "$PWD/$SRC"/mirobot_real/*.hdf5; do ln -s "$f" "$P/mirobot_real/"; done
fi
[ -f "$P/dataset_statistics.json" ] || cp data/hdf5_mix/dataset_statistics.json "$P/"
[ -f "$P/t5_embeddings.pkl" ] || { [ -f "$SRC/t5_embeddings.pkl" ] && cp "$SRC/t5_embeddings.pkl" "$P/"; }
n=$(find "$P/mirobot_real" -name '*.hdf5' | wc -l)
[ "$n" -eq 60 ] || { echo "HDF5 가 60개가 아니다: $n"; exit 1; }
echo "HDF5 링크 $n 개 | 통계 md5 $(md5sum < "$P/dataset_statistics.json" | cut -c1-8) | T5 $( [ -f "$P/t5_embeddings.pkl" ] && md5sum < "$P/t5_embeddings.pkl" | cut -c1-8 || echo 없음)"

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
[ -n "${PREP_ONLY:-}" ] && { echo "PREP_ONLY — 학습은 시작하지 않는다"; exit 0; }

mkdir -p "$OUT"
echo "== 4) 학습 시작 $(date '+%F %T') | job $JOB | GPU $GPUS | 유효 batch $((2 * ACCUM)) (2 x 1 x $ACCUM) | 포트 $PORT | update $STEPS"
CUDA_VISIBLE_DEVICES=$GPUS $PY -m docs.W9.d405.train \
  --cosmos-repo cosmos-policy --data-dir "$P" --checkpoint "$CKPT" \
  --gpus 2 --batch-size 1 --accum "$ACCUM" --steps "$STEPS" --master-port "$PORT" \
  --job-name "$JOB" --run 2>&1 | tee "$OUT/$JOB.log"
echo "끝 $(date '+%F %T') | 종료 코드 ${PIPESTATUS[0]} | 로그 $OUT/$JOB.log"
