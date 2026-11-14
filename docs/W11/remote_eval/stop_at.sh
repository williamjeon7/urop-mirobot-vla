# usage (WSL): stop_at.sh <모델마다 회수, 예: 30>
# episodes.jsonl 에서 b16 · b32 가 둘 다 그 회수가 되는 순간 평가를 멈춘다 (회가 끝난 직후, 다음 회 재배치 전에).
# 예약 작업 MirobotEval 도 꺼서 다시 이어지지 않게 한다. 사용자 11/15: 45+45 → 30+30.
N=$1
R="$(cd "$(dirname "$0")/../../.." && pwd)"
E="$R/Mirobot_data/W11/inference/episodes.jsonl"
count() { grep -c "\"model\": \"$1\"" "$E" 2>/dev/null || echo 0; }
while [ "$(count b16)" -lt "$N" ] || [ "$(count b32)" -lt "$N" ]; do sleep 0.5; done
for p in remote_eval/run_all.sh remote_eval/eval_interleave.sh remote_eval/eval_batch.sh remote_eval/eval_episode.sh rearrange.py watch_grasp.py; do
  pkill -KILL -f "$p"
done
pkill -INT -f server.run_policy; pkill -INT -f run_mirobot_local
/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -Command "Disable-ScheduledTask -TaskName MirobotEval" >/dev/null 2>&1
echo "$(date '+%F %T') STOP_AT $N 회 도달: b16 $(count b16) · b32 $(count b32) — 평가 멈춤" >> "$R/Mirobot_data/W11/inference/batch.log"
