#!/usr/bin/env bash
# W11 b32 가중치(집기 T1–T30 90개로 학습)에서 출발해 놓기 60개를 더 가르친다 (석환 쪽, 학습 2). tmux 안에서 부른다.
#   bash docs/W12/train_place_from_w11.sh            # 집기 90개 + 놓기 60개 섞기 (기본)
#   PICK=0 bash docs/W12/train_place_from_w11.sh     # 놓기 60개만
# 학습 1 (docs/W12/train_place.sh, LIBERO 에서 출발) 과 다른 것은 출발 가중치와 데이터뿐이다.
# GPU 2,3, GPU당 batch 1 × 2장 × accum 16 = 유효 batch 32, 학습률 1e-5, update 3000, 포트 12342 는 같다.
#
# 섞기 폴더 data/hdf5_w12_pickplace_seokhwan/ (PICK=1):
#   mirobot_real/  data/hdf5_w11 의 집기 HDF5 90개 + 공용 data/hdf5_w12_place 의 놓기 HDF5 60개를 링크 (복사 없음)
#   t5_embeddings.pkl  W11 것(집기 지시문 3개)과 석환 놓기 폴더 것(놓기 지시문 3개)을 합친 6개. 값은 원본 그대로
#   dataset_statistics.json  data/hdf5_w11 것 복사 (공식 LIBERO 통계, 학습 1 · W11 과 같은 파일)
# 로더는 모든 칸을 같은 확률로 뽑으므로 칸 수대로 섞인다: 집기 25,511 : 놓기 35,264 (약 42 : 58).
# PICK=0 이면 학습 1 의 석환 놓기 폴더 data/hdf5_w12_place_seokhwan 을 그대로 쓴다.
#
# 순서 (앞 단계가 실패하면 멈춘다):
#   0) 데이터 폴더  1) T5 합치기  2) 학습 로더 검사 (GPU 안 씀)  3) 설정 풀기 (--dryrun)
#   4) 디스크 여유 확인 — 저장 3번(1,000 · 2,000 · 3,000)에 약 33 GB (가중치 3.7 + optimizer 7.3, 학습 1 실측)
#   5) 학습
# PREP_ONLY=1 이면 3) 까지만 한다.
set -uo pipefail

GPUS=2,3; ACCUM=16; PORT=12342; STEPS=${STEPS:-3000}; PICK=${PICK:-1}
NEED_GB=${NEED_GB:-36}
cd ~/UROP || exit 1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export IMAGINAIRE_OUTPUT_ROOT=$PWD/outputs/seokhwan
PY=cosmos-policy/.venv/bin/python
INIT=$PWD/outputs/cosmos_policy/w9_mirobot/w11_t01_t30_two_view_b32_3000/checkpoints/iter_000003000/model_consolidated.pt
OUT=$IMAGINAIRE_OUTPUT_ROOT/cosmos_policy/w9_mirobot
PLACE=data/hdf5_w12_place_seokhwan          # 학습 1 의 석환 놓기 폴더 (T5 · 통계)
if [ "$PICK" = 1 ]; then
  P=data/hdf5_w12_pickplace_seokhwan; N=150; JOB=w12_from_w11b32_pick90_place60_b32_${STEPS}
else
  P=$PLACE; N=60; JOB=w12_from_w11b32_place60_b32_${STEPS}
fi

[ -f "$INIT" ] || { echo "출발 가중치가 없다: $INIT"; exit 1; }
if [ -e "$OUT/$JOB" ]; then
  echo "이미 $OUT/$JOB 가 있다 — 이어 갈지 처음부터 할지 정하고, 처음부터면 그 폴더와 $OUT/$JOB.log 를 지운다"; exit 1
fi

echo "== 0) 데이터 폴더 $P $(date '+%F %T')"
if [ "$PICK" = 1 ] && [ ! -d "$P/mirobot_real" ]; then
  mkdir -p "$P/mirobot_real"
  for f in "$PWD"/data/hdf5_w11/mirobot_real/*.hdf5 "$PWD"/data/hdf5_w12_place/mirobot_real/*.hdf5; do ln -s "$f" "$P/mirobot_real/"; done
fi
[ -f "$P/dataset_statistics.json" ] || cp data/hdf5_w11/dataset_statistics.json "$P/"
n=$(find "$P/mirobot_real" -name '*.hdf5' | wc -l)
[ "$n" -eq "$N" ] || { echo "HDF5 가 $N 개가 아니다: $n"; exit 1; }
echo "HDF5 $n 개 (집기 $(ls "$P/mirobot_real" | grep -c pick_up) · 놓기 $(ls "$P/mirobot_real" | grep -c put_the)) | 통계 md5 $(md5sum < "$P/dataset_statistics.json" | cut -c1-8)"

echo "== 1) T5 임베딩 $(date '+%F %T')"
if [ -f "$P/t5_embeddings.pkl" ]; then
  echo "이미 있다: $P/t5_embeddings.pkl"
else
  $PY - "$P/t5_embeddings.pkl" data/hdf5_w11/t5_embeddings.pkl "$PLACE/t5_embeddings.pkl" <<'PY' || exit 1
import pickle, sys, torch
out, *srcs = sys.argv[1:]
merged = {}
for s in srcs:
    with open(s, "rb") as f:
        d = pickle.load(f)
    for k, v in d.items():
        if k in merged and not torch.equal(merged[k], v):
            sys.exit(f"같은 지시문인데 값이 다르다: {k}")
        merged[k] = v
with open(out, "wb") as f:
    pickle.dump(merged, f)
print(f"합친 지시문 {len(merged)}개:")
for k in sorted(merged):
    print("  " + k)
PY
fi

echo "== 2) 학습 로더 검사 $(date '+%F %T')"
CUDA_VISIBLE_DEVICES='' $PY -m tools.check_cosmos_dataset --data-dir "$P" --statistics "$P/dataset_statistics.json" \
  --t5 "$P/t5_embeddings.pkl" --report "$P/loader_validation.json" 2>&1 | tail -5
$PY - "$P/loader_validation.json" "$N" <<'PY' || exit 1
import json, sys
r = json.load(open(sys.argv[1]))
ok = (r.get("status") == "passed" and r.get("training_ready") and r.get("observation_mode") == "two_view"
      and r.get("episodes") == int(sys.argv[2]))
print("로더 검사:", r.get("status"), "| training_ready", r.get("training_ready"), "|", r.get("observation_mode"),
      "|", r.get("episodes"), "개", r.get("steps"), "칸")
sys.exit(0 if ok else 1)
PY

echo "== 3) 학습 설정 풀어 보기 $(date '+%F %T')"
CUDA_VISIBLE_DEVICES=$GPUS $PY -m docs.W9.d405.train --cosmos-repo cosmos-policy --data-dir "$P" --checkpoint "$INIT" \
  --gpus 2 --batch-size 1 --accum "$ACCUM" --steps "$STEPS" --master-port "$PORT" --job-name "$JOB" --dryrun 2>&1 | tail -5
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "설정 풀기 실패"; exit 1; }
[ -n "${PREP_ONLY:-}" ] && { echo "PREP_ONLY — 학습은 시작하지 않는다"; exit 0; }

echo "== 4) 디스크 여유 $(date '+%F %T')"
free_gb=$(df -BG --output=avail "$PWD/outputs" | tail -1 | tr -dc 0-9)
echo "여유 ${free_gb} GB, 필요 약 ${NEED_GB} GB"
[ "$free_gb" -ge "$NEED_GB" ] || { echo "디스크가 모자라다 — 3번째 저장에서 멈출 수 있어 시작하지 않는다"; exit 1; }

mkdir -p "$OUT"
echo "== 5) 학습 시작 $(date '+%F %T') | job $JOB | 출발 W11 b32 | GPU $GPUS | 유효 batch $((2 * ACCUM)) | 포트 $PORT | update $STEPS"
CUDA_VISIBLE_DEVICES=$GPUS $PY -m docs.W9.d405.train \
  --cosmos-repo cosmos-policy --data-dir "$P" --checkpoint "$INIT" \
  --gpus 2 --batch-size 1 --accum "$ACCUM" --steps "$STEPS" --master-port "$PORT" \
  --job-name "$JOB" --run 2>&1 | tee "$OUT/$JOB.log"
echo "끝 $(date '+%F %T') | 종료 코드 ${PIPESTATUS[0]} | 로그 $OUT/$JOB.log"
