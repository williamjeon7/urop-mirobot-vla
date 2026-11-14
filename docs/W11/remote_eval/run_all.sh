# 평가 전체를 한 번에 (WSL). 이 노트북 예약 작업 MirobotEval 이 돌린다 — Claude Code 와 상관없이 계속 돈다.
# 1) 터널 (remote_run/tunnel.sh, 끊기면 다시 붙음)  2) resume.sh (브리지 다시 켜고 위로 → 초기 위치 → 호밍)
# 3) eval_interleave.sh (배치마다 b16 RGB → b32 RGB, 끝난 회 건너뜀). 로그: Mirobot_data/W11/inference/batch.log
D="$(cd "$(dirname "$0")" && pwd)"
R="$(cd "$D/../../.." && pwd)"
LOG="$R/Mirobot_data/W11/inference/batch.log"
exec >>"$LOG" 2>&1
echo "$(date '+%F %T') run_all 시작"
pkill -f "remote_run/tunnel.sh"; pkill -f "ssh -N .*8891"
bash "$R/Mirobot_data/W11/remote_run/tunnel.sh" >/dev/null 2>&1 &
for i in $(seq 1 30); do curl -s -m 3 http://127.0.0.1:8891/health | grep -q protocol && break; sleep 2; done
rm -rf "$R"/Mirobot_data/W11/inference/I[0-9]*   # 끝나지 않은 회의 임시 폴더 (결과 줄이 없어 다시 돈다)
bash "$D/resume.sh" || { echo "RUN_ALL_STOP resume 실패"; exit 1; }
bash "$D/eval_interleave.sh"
echo "$(date '+%F %T') run_all 끝 (코드 $?)"
