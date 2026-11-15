# usage (WSL, setsid): tune_all.sh <설정...>   예: tune_all.sh C0 C1
# 설정을 차례로 돌린다. 설정 사이마다 그대로 이어서 하고, 한 설정이 멈추면 resume.sh 로 브리지 재시작 · 호밍한 뒤 한 번 더 시도한다.
D="$(cd "$(dirname "$0")" && pwd)"; R="$(cd "$D/../../.." && pwd)"
LOG="$R/Mirobot_data/W11/tune2/tune.log"; mkdir -p "$(dirname "$LOG")"
exec >>"$LOG" 2>&1
echo "$(date '+%F %T') tune_all 시작: $*"
pgrep -f "ssh -N .*8891" >/dev/null || { bash "$R/Mirobot_data/W11/remote_run/tunnel.sh" >/dev/null 2>&1 & sleep 5; }
for NAME in "$@"; do
  bash "$D/tune_batch.sh" "$NAME" || { bash "$D/resume.sh"; bash "$D/tune_batch.sh" "$NAME"; } || echo "TUNE_ALL_STOP $NAME"
done
echo "$(date '+%F %T') TUNE_ALL_DONE $*"
