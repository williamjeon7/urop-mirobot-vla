# usage (WSL): eval_batch.sh <b16|b32> [--no-record] [배치...]
# 15 배치 × 빨강 · 초록 · 파랑 = 45회를 차례로 돌린다. 기록: Mirobot_data/W11/inference/<모델>_<색>_<번호>/
# (두 카메라 MP4 · 프레임 jsonl · 영상 json + 시행 기록), 목록: Mirobot_data/W11/inference/episodes.jsonl.
# episodes.jsonl 에 이미 있는 (모델, 배치, 색) 은 건너뛰므로, 멈췄다가 같은 명령을 다시 치면 이어서 한다.
# 배치를 주면 그 배치만 (예: E1 F3).
# - 블록을 목표 배치로 못 맞추면(rearrange 실패) 그 회를 시행하지 않고 멈춘다 → 사람이 블록을 보고 다시 친다
# - 브리지가 안 닿으면 (와이파이 끊김 등) 터널이 다시 붙기를 최대 10분 기다렸다가 그 회를 처음부터 다시 한다
# - 비상 정지(estop.sh) 뒤에는 resume.sh 로 풀고 같은 명령을 다시 친다
set -u
D="$(cd "$(dirname "$0")" && pwd)"
M=$1; shift
REC=""; [ "${1:-}" = "--no-record" ] && { REC="--no-record"; shift; }
LAYOUTS=("$@"); [ ${#LAYOUTS[@]} -eq 0 ] && LAYOUTS=(E1 E2 E3 E4 E5 F1 F2 F3 F4 F5 F6 F7 F8 F9 F10)
ROOT="$(cd "$D/../../.." && pwd)/Mirobot_data/W11/inference"
mkdir -p "$ROOT"
done_already() { [ -f "$ROOT/episodes.jsonl" ] && grep -q "\"model\": \"$M\", \"layout\": \"$1\", \"color\": \"$2\"" "$ROOT/episodes.jsonl"; }
wait_bridge() {
  for i in $(seq 1 120); do
    curl -s -m 5 http://127.0.0.1:8891/health | grep -q '"protocol"' && return 0
    [ $i -eq 1 ] && echo "$(date +%T) 브리지가 안 닿음 — 터널 재연결 대기 (최대 10분)"
    sleep 5
  done
  return 1
}
echo "$(date +%T) 시작: $M ${LAYOUTS[*]} → $ROOT"
for L in "${LAYOUTS[@]}"; do
  for C in red green blue; do
    done_already "$L" "$C" && { echo "skip $M $L $C (이미 있음)"; continue; }
    for attempt in 1 2; do
      wait_bridge || { echo "BATCH_STOP 브리지가 10분 동안 안 닿음"; exit 2; }
      echo "$(date +%T) === $M $L $C (시도 $attempt) ==="
      bash "$D/eval_episode.sh" "$M" "$L" "$C" "$ROOT" $REC
      code=$?
      [ $code -eq 0 ] && break
      if [ $code -eq 2 ] && [ $attempt -eq 1 ]; then continue; fi  # 브리지 끊김: 기다렸다 한 번 더
      echo "BATCH_STOP $M $L $C 중단 (코드 $code) — 로봇 · 블록을 확인하고 같은 명령으로 다시 시작"; exit $code
    done
  done
done
n=$(grep -c "\"model\": \"$M\"" "$ROOT/episodes.jsonl"); s=$(grep "\"model\": \"$M\"" "$ROOT/episodes.jsonl" | grep -c '"outcome": "success"')
echo "BATCH_DONE $M $n 회, 성공 $s"
