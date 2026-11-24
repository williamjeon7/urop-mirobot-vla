#!/usr/bin/env bash
# 학습한 체크포인트 평가. GPU 서버의 저장소 맨 위에서 부른다. 준비와 순서는 docs/TUTORIAL.md 5절.
#   bash scripts/eval.sh offline <체크포인트> <데이터 폴더> <red|green|blue> [에피소드, 예: T1]
#       로봇 없이 확인한다. 데이터 폴더의 녹화 한 장면을 모델에 넣고 예측한 동작을 보여 준다. GPU 를 쓴다
#   bash scripts/eval.sh robot <체크포인트> <데이터 폴더> <red|green|blue> [기록용 이름표, 예: 배치 번호]
#       실물 한 회. **로봇이 움직인다.** 로봇 노트북 브리지가 켜져 있고 역터널(127.0.0.1:8891)이 붙어 있어야 한다
#
# 체크포인트: model_consolidated.pt, 또는 학습 출력의 checkpoints/iter_*/ 폴더 (처음 한 번 .pt 로 바꿔 쓴다).
# 데이터 폴더: 그 체크포인트를 학습한 데이터의 폴더. 통계와 T5 임베딩이 학습 때와 같아야 한다.
#   build_summary.json, dataset_statistics.json, t5_embeddings.pkl 이 있어야 하고, 두 카메라 모델이면
#   external_color_profile.json 도 있어야 한다. offline 은 mirobot_real/*.hdf5 도 필요하다.
#
# 환경 변수 (괄호 안이 기본값):
#   TASK (pick)    pick: "pick up the <색> block on the table", place: "put the <색> block in the center of the table"
#   GPU (0)        추론에 쓸 GPU 하나
#   OUTPUT_ROOT (outputs/eval/<TASK>)   실물 시행 기록. 시행마다 I<n><색>/ 폴더, 한 줄 기록은 runs.tsv
#   실물 실행 설정은 W11 b32 집기 · W12 놓기 실물 평가와 같다: 추론 한 번에 16동작(OPEN_LOOP), denoising 3(DENOISING),
#   위치 배율 2(MOTION_SCALE), 한 동작 최대 24 mm, 높이별 도달 범위, 반경 301 mm.
#   끝 한도: pick 은 집을 때까지 PICKUP_S (250) 초. place 는 MAX_STEPS (2000) 동작, 집기까지 PICK_S (3600) 초, 전체 TOTAL_S (7200) 초
#   MAX_RTT_S (10), RETRY_BUDGET_S (60): 서버와 노트북 사이가 느릴 때 관측을 기다리는 한도 (W12 놓기 평가 값)
#   VIDEO_DOWNLOAD (0): 1 이면 노트북이 찍은 손목 · 외부 영상을 시행 폴더로 받아 온다 (한 회 약 250 MB)
# 끝나면 로봇은 위로 올린 뒤 초기 자세로 돌아간다. Ctrl-c 로 끊었으면 bash docs/W12/place_return.sh 로 되돌린다.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1   # 아래 경로는 모두 저장소 맨 위 기준이다

MODE=${1:-}; CKPT=${2:-}; DATA=${3:-}; C=${4:-}; EXTRA=${5:-}
usage() { echo "사용법: bash scripts/eval.sh <offline|robot> <체크포인트> <데이터 폴더> <red|green|blue> [에피소드 또는 이름표]"; exit 1; }
case "$MODE" in offline|robot) ;; *) usage;; esac
[ -n "$CKPT" ] && [ -n "$DATA" ] || usage
case "$C" in red|green|blue) ;; *) echo "색은 red, green, blue 중 하나"; exit 1;; esac
TASK=${TASK:-pick}
case "$TASK" in pick|place) ;; *) echo "TASK 는 pick 또는 place"; exit 1;; esac
DATA=${DATA%/}
[ -e "$CKPT" ] || { echo "체크포인트가 없다: $CKPT"; exit 1; }
[ -x urop/bin/python ] || { echo "실행 환경이 없다: urop/ (docs/TUTORIAL.md 2절, bash tools/setup_mirobot_local.sh)"; exit 1; }
for f in build_summary.json dataset_statistics.json t5_embeddings.pkl; do
  [ -e "$DATA/$f" ] || { echo "데이터 폴더에 $f 가 없다: $DATA"; exit 1; }
done
views=$(urop/bin/python -c "import json,sys; print(json.load(open(sys.argv[1])).get('views', 'wrist_only'))" "$DATA/build_summary.json" 2>/dev/null)
if [ "$views" = two_view ] && [ ! -e "$DATA/external_color_profile.json" ]; then
  echo "두 카메라 데이터인데 external_color_profile.json 이 없다: $DATA"; exit 1
fi
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1   # 추론 중에 아무것도 받지 않는다

if [ "$MODE" = offline ]; then
  n=$(find -L "$DATA/mirobot_real" -name '*.hdf5' 2>/dev/null | wc -l)
  [ "$n" -gt 0 ] || { echo "offline 에는 녹화 HDF5 가 필요하다: $DATA/mirobot_real/*.hdf5 (docs/TUTORIAL.md 3절)"; exit 1; }
  echo "== offline | $TASK $C | $CKPT | $DATA ($views) | 에피소드 ${EXTRA:-기본}"
  CUDA_VISIBLE_DEVICES=${GPU:-0} exec bash tools/run_mirobot_local.sh --offline-smoke \
    --task "$TASK" --color "$C" --checkpoint "$CKPT" --data-dir "$DATA" ${EXTRA:+--offline-episode "$EXTRA"}
fi

# robot: 시작 전 확인 (읽기만 한다). 브리지가 응답하고 fault 가 없어야 하고, 관측 왕복이 너무 느리면 시작하지 않는다.
curl -s -m 5 --noproxy '*' http://127.0.0.1:8891/health | grep -q '"fault": *""' \
  || { echo "브리지 응답이 없거나 fault 상태다. 로봇 노트북 브리지와 역터널을 확인한다 (docs/SETUP_LINUX.md)"; exit 1; }
times=$(for i in 1 2 3; do curl -s -m 10 --noproxy '*' -o /dev/null -w '%{time_total}\n' http://127.0.0.1:8891/observation; done | sort -n)
med=$(echo "$times" | sed -n 2p)
echo "관측 왕복 $(echo $times | tr ' ' '/') s (가운데 값 $med s, 기준 ${MAX_OBS_S:-3} s)"
awk -v m="$med" -v t="${MAX_OBS_S:-3}" 'BEGIN { exit !(m != "" && m <= t) }' \
  || { echo "서버와 노트북 사이 전송이 MAX_OBS_S 보다 느리다. 망이 나아진 뒤 다시 하거나 MAX_OBS_S · MAX_RTT_S 를 올린다"; exit 1; }
export MIROBOT_MAX_RTT_S=${MAX_RTT_S:-10} MIROBOT_RETRY_BUDGET_S=${RETRY_BUDGET_S:-60}
export MIROBOT_VIDEO_DOWNLOAD=${VIDEO_DOWNLOAD:-0}

if [ "$TASK" = pick ]; then
  STOP=(--until-pickup --pickup-timeout "${PICKUP_S:-250}")
else
  STOP=(--max-steps "${MAX_STEPS:-2000}" --place-pick-timeout "${PICK_S:-3600}" --place-total-timeout "${TOTAL_S:-7200}")
fi
ROOT=${OUTPUT_ROOT:-outputs/eval/$TASK}
mkdir -p "$ROOT"
echo "== robot | $TASK $C | $CKPT | $DATA ($views) | 이름표 ${EXTRA:--} | $(date '+%F %T')"
start=$(date +%s)
CUDA_VISIBLE_DEVICES=${GPU:-0} NO_BROWSER=1 bash tools/run_mirobot_local.sh --remote --execute \
  --task "$TASK" --color "$C" --checkpoint "$CKPT" --data-dir "$DATA" \
  --open-loop-steps "${OPEN_LOOP:-16}" --denoising-steps "${DENOISING:-3}" --motion-scale "${MOTION_SCALE:-2}" \
  --max-step-mm 24 --reach-by-height --max-radius 301 "${STOP[@]}" \
  --live-view-port 0 --output-root "$ROOT"
code=$?
trial=$(ls -dt "$ROOT"/I*"$C" 2>/dev/null | head -1)
status=$( [ -n "$trial" ] && urop/bin/python -c "import json,sys; print(json.load(open(sys.argv[1])).get('status','?'))" "$trial/policy/summary.json" 2>/dev/null || echo "?")
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$(date '+%F %T')" "$TASK" "$C" "${EXTRA:--}" "$CKPT" "${trial:-없음}" "$status" "$(( $(date +%s) - start ))" >> "$ROOT/runs.tsv"
echo "== 끝 | 종료 코드 $code | status $status | 시행 ${trial:-없음} | 한 줄 기록 $ROOT/runs.tsv"
[ "$TASK" = place ] && echo "놓을 자리(세로 25 cm, 가로 0 cm)에서 몇 cm 인지 매트 눈금으로 보고 적는다"
exit "$code"
