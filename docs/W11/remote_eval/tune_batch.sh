# usage (WSL): tune_batch.sh <설정 이름> [모델 b32]
# 2차 최적화(11/15): 최적화 배치 G1–G6 × 빨·초·파 = 18회를 한 설정으로 돌린다. 영상은 찍지 않는다.
# 기록: Mirobot_data/W11/tune2/<설정>/<모델>_<색>_<번호>/, 결과 목록 Mirobot_data/W11/tune2/episodes.jsonl (config 칸).
# 이미 결과 줄이 있는 (설정, 배치, 색) 은 건너뛴다. 설정 내용은 tune_configs.sh 에 있다.
set -u
D="$(cd "$(dirname "$0")" && pwd)"
NAME=$1; M=${2:-b32}
source "$D/tune_configs.sh"
config "$NAME" || { echo "TUNE_STOP 모르는 설정: $NAME"; exit 1; }
export CONFIG="$NAME"
R="$(cd "$D/../../.." && pwd)"; TOP="$R/Mirobot_data/W11/tune2"; ROOT="$TOP/$NAME"
mkdir -p "$ROOT"
done_already() { [ -f "$TOP/episodes.jsonl" ] && grep -q "\"config\": \"$NAME\", \"layout\": \"$1\", \"color\": \"$2\"" "$TOP/episodes.jsonl"; }
for L in ${LAYOUTS:-G1 G2 G3 G4 G5 G6}; do
  for C in red green blue; do
    done_already "$L" "$C" && continue
    for attempt in 1 2; do
      for i in $(seq 1 120); do curl -s -m 5 http://127.0.0.1:8891/health | grep -q protocol && break; sleep 5; done
      echo "$(date +%T) === tune $NAME $M $L $C (시도 $attempt) ==="
      bash "$D/eval_episode.sh" "$M" "$L" "$C" "$ROOT" --no-record
      code=$?
      if [ $code -eq 0 ]; then
        tail -1 "$ROOT/episodes.jsonl" >> "$TOP/episodes.jsonl"
        break
      fi
      [ $attempt -eq 2 ] && { echo "TUNE_STOP $NAME $L $C 중단 (코드 $code)"; exit $code; }
    done
  done
done
echo "TUNE_DONE $NAME"
