#!/usr/bin/env bash
# Cosmos Policy 파인튜닝. GPU 서버의 저장소 맨 위에서, 오래 걸리니 tmux 안에서 부른다.
#   bash scripts/train.sh <데이터 폴더> [출발 가중치 .pt]
#   예) PREP_ONLY=1 bash scripts/train.sh data/hdf5_w12_place     # 검사만 (학습은 시작하지 않는다)
#       GPUS=0,1 bash scripts/train.sh data/hdf5_w12_place         # LIBERO 가중치에서 놓기 60개로 학습
#       bash scripts/train.sh data/hdf5_w12_place <W11 집기 model_consolidated.pt>   # 집기 모델에서 이어 배우기
# 순서와 준비물은 docs/TUTORIAL.md 에 있다.
#
# 데이터 폴더: Hugging Face 데이터 저장소의 tar 를 data/ 아래에 푼 폴더. mirobot_real/*.hdf5,
#   dataset_statistics.json, t5_embeddings.pkl 이 있어야 한다.
# 출발 가중치: 주지 않으면 LIBERO 사전학습 가중치(INIT 기본값). 이미 학습한 model_consolidated.pt 를 주면
#   그 가중치만 읽고 optimizer 와 학습 단계 수는 새로 시작한다.
#
# 환경 변수 (괄호 안이 기본값. W11 b32 · W12 놓기 학습과 같은 설정이다):
#   GPUS (0,1)          쓸 GPU 번호. 장 수만큼 프로세스를 띄운다
#   ACCUM (16)          gradient accumulation. 유효 batch = GPU 장 수 × 1 × ACCUM (2장이면 32)
#   STEPS (3000)        optimizer update 수. 1,000 마다 체크포인트를 저장한다
#   PORT (12341)        학습 프로세스끼리 쓰는 포트. 학습 두 개를 같이 돌리면 서로 다르게 준다
#   JOB                 출력 이름 (기본: <데이터 폴더 이름>_b<유효 batch>_<STEPS>)
#   OUTPUT_ROOT (outputs)   체크포인트는 $OUTPUT_ROOT/cosmos_policy/w9_mirobot/$JOB/checkpoints/iter_*/
#   COSMOS_REPO (cosmos-policy), PY ($COSMOS_REPO/.venv/bin/python)
#   INIT (LIBERO 가중치 경로), NEED_GB (36: 저장 한 번에 약 11 GB × 3번), PREP_ONLY (1 이면 3) 까지만)
#
# 순서 (앞 단계가 실패하면 멈춘다):
#   0) 준비물 확인  1) 학습 로더 검사 (GPU 안 씀)  2) 학습 설정 풀어 보기 (--dryrun)  3) 디스크 여유  4) 학습
# 검사 결과 파일은 데이터 폴더가 아니라 $OUTPUT_ROOT/reports/$JOB/ 에 쓴다 (저장소에 들어 있는 파일을 덮어쓰지 않게).
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1   # 아래 경로는 모두 저장소 맨 위 기준이다

DATA=${1:-}
[ -n "$DATA" ] || { echo "사용법: bash scripts/train.sh <데이터 폴더> [출발 가중치 .pt]"; exit 1; }
DATA=${DATA%/}
GPUS=${GPUS:-0,1}; ACCUM=${ACCUM:-16}; STEPS=${STEPS:-3000}; PORT=${PORT:-12341}; NEED_GB=${NEED_GB:-36}
COSMOS_REPO=${COSMOS_REPO:-cosmos-policy}
PY=${PY:-$COSMOS_REPO/.venv/bin/python}
INIT=${2:-${INIT:-$COSMOS_REPO/models/Cosmos-Policy-LIBERO-Predict2-2B/Cosmos-Policy-LIBERO-Predict2-2B.pt}}
NGPU=$(echo "$GPUS" | tr ',' '\n' | grep -c .)
JOB=${JOB:-$(basename "$DATA")_b$((NGPU * ACCUM))_${STEPS}}
OUTPUT_ROOT=$(realpath -m "${OUTPUT_ROOT:-outputs}")
OUT=$OUTPUT_ROOT/cosmos_policy/w9_mirobot
REPORTS=$OUTPUT_ROOT/reports/$JOB

export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1   # 학습 중에 아무것도 받지 않는다. 필요한 파일은 미리 받아 둔다
export IMAGINAIRE_OUTPUT_ROOT=$OUTPUT_ROOT

echo "== 0) 준비물 $(date '+%F %T')"
[ -x "$PY" ] || { echo "Cosmos Policy 환경이 없다: $PY (docs/TUTORIAL.md 2절)"; exit 1; }
[ -f "$INIT" ] || { echo "출발 가중치가 없다: $INIT"; exit 1; }
n=$(find -L "$DATA/mirobot_real" -name '*.hdf5' 2>/dev/null | wc -l)
[ "$n" -gt 0 ] || { echo "HDF5 가 없다: $DATA/mirobot_real/*.hdf5 (docs/TUTORIAL.md 3절)"; exit 1; }
for f in dataset_statistics.json t5_embeddings.pkl; do
  [ -f "$DATA/$f" ] || { echo "데이터 폴더에 $f 가 없다: $DATA"; exit 1; }
done
"$PY" -c "
import sys
from huggingface_hub import try_to_load_from_cache
p = try_to_load_from_cache('nvidia/Cosmos-Predict2-2B-Video2World', 'tokenizer/tokenizer.pth')
sys.exit(0 if isinstance(p, str) else 1)" 2>/dev/null \
  || { echo "영상 토크나이저가 Hugging Face 캐시에 없다: nvidia/Cosmos-Predict2-2B-Video2World tokenizer/tokenizer.pth (docs/TUTORIAL.md 2절)"; exit 1; }
if [ -e "$OUT/$JOB" ]; then
  echo "이미 $OUT/$JOB 가 있다. 처음부터 하려면 그 폴더와 $OUT/$JOB.log 를 지우거나 JOB 을 바꾼다"; exit 1
fi
echo "데이터 $DATA (HDF5 $n 개) | 출발 $INIT | job $JOB | GPU $GPUS"

echo "== 1) 학습 로더 검사 $(date '+%F %T')"
mkdir -p "$REPORTS"
CUDA_VISIBLE_DEVICES='' "$PY" -m tools.check_cosmos_dataset --data-dir "$DATA" --statistics "$DATA/dataset_statistics.json" \
  --t5 "$DATA/t5_embeddings.pkl" --report "$REPORTS/loader_validation.json" 2>&1 | tail -5
[ -f "$REPORTS/loader_validation.json" ] || { echo "로더 검사가 보고서를 쓰지 못하고 끝났다 (위 오류를 본다)"; exit 1; }
"$PY" - "$REPORTS/loader_validation.json" <<'PY' || { echo "로더 검사 실패: $REPORTS/loader_validation.json"; exit 1; }
import json, sys
r = json.load(open(sys.argv[1]))
print("로더 검사:", r.get("status"), "| training_ready", r.get("training_ready"), "|", r.get("observation_mode"),
      "|", r.get("episodes"), "개", r.get("steps"), "칸")
sys.exit(0 if r.get("status") == "passed" and r.get("training_ready") else 1)
PY

echo "== 2) 학습 설정 풀어 보기 $(date '+%F %T')"
CUDA_VISIBLE_DEVICES=$GPUS "$PY" -m docs.W9.d405.train --cosmos-repo "$COSMOS_REPO" --data-dir "$DATA" --checkpoint "$INIT" \
  --gpus "$NGPU" --batch-size 1 --accum "$ACCUM" --steps "$STEPS" --master-port "$PORT" --job-name "$JOB" \
  --dryrun --config-report "$REPORTS/training_config_validation.json" 2>&1 | tail -5
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "설정 풀기 실패"; exit 1; }
[ -n "${PREP_ONLY:-}" ] && { echo "PREP_ONLY — 학습은 시작하지 않는다. 검사 결과: $REPORTS"; exit 0; }

echo "== 3) 디스크 여유 $(date '+%F %T')"
mkdir -p "$OUT"
free_gb=$(df -BG --output=avail "$OUT" | tail -1 | tr -dc 0-9)
echo "여유 ${free_gb} GB, 필요 약 ${NEED_GB} GB"
[ "$free_gb" -ge "$NEED_GB" ] || { echo "디스크가 모자라다. 저장 도중 멈출 수 있어 시작하지 않는다"; exit 1; }

echo "== 4) 학습 시작 $(date '+%F %T') | job $JOB | GPU $GPUS | 유효 batch $((NGPU * ACCUM)) ($NGPU x 1 x $ACCUM) | update $STEPS"
CUDA_VISIBLE_DEVICES=$GPUS "$PY" -m docs.W9.d405.train --cosmos-repo "$COSMOS_REPO" --data-dir "$DATA" --checkpoint "$INIT" \
  --gpus "$NGPU" --batch-size 1 --accum "$ACCUM" --steps "$STEPS" --master-port "$PORT" \
  --job-name "$JOB" --run 2>&1 | tee "$OUT/$JOB.log"
code=${PIPESTATUS[0]}
echo "끝 $(date '+%F %T') | 종료 코드 $code | 로그 $OUT/$JOB.log | 체크포인트 $OUT/$JOB/checkpoints/"
exit "$code"
