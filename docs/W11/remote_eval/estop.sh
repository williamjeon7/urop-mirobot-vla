# 비상 정지 (WSL, GPU 노트북). PowerShell 에서: wsl -d Ubuntu -- bash docs/W11/remote_eval/estop.sh
# 1) 이 노트북에서 로봇에 명령을 보내는 것을 전부 멈춘다 (45회 실행 · 한 회 · 정책 · 재배치 · 원위치 · 호밍)
# 2) 브리지를 비상 정지 상태로 잠근다 (POST /stop) → 그 뒤 이동 명령은 모두 거부. 터널로 안 되면 SSH 로 로봇 노트북에서 직접
# 3) 그것도 안 되면 브리지 예약 작업을 끈다 (시리얼이 닫혀 더 이상 명령이 못 간다)
# 이미 보낸 이동 하나(최대 24 mm, 1초 안쪽)는 끝까지 간다. 풀기: 로봇 확인 → 브리지 다시 켜기 → 호밍.
for p in eval_batch.sh eval_episode.sh server.run_policy run_mirobot_local rearrange.py place_back.py watch_grasp.py home.sh; do
  pkill -INT -f "$p" 2>/dev/null
done
pkill -KILL -f "rearrange.py|place_back.py" 2>/dev/null   # these send moves in a loop; do not wait for SIGINT handling
echo "$(date +%T) 이 노트북의 로봇 명령 프로그램을 멈춤"
if curl -s -m 5 -X POST -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:8891/stop | grep -q '"stopped": *true'; then
  echo "$(date +%T) 브리지 비상 정지 잠금 (터널)"
elif ssh -o ConnectTimeout=8 -o BatchMode=yes robot "Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8891/stop -Body '{}' -ContentType application/json -TimeoutSec 5 | ConvertTo-Json -Compress" 2>/dev/null | grep -q '"stopped":true'; then
  echo "$(date +%T) 브리지 비상 정지 잠금 (SSH)"
elif ssh -o ConnectTimeout=8 -o BatchMode=yes robot "Stop-ScheduledTask -TaskName MirobotBridge; Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { \$_.CommandLine -match 'robot.policy_bridge' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }" 2>/dev/null; then
  echo "$(date +%T) 브리지 잠금 실패 → 브리지를 껐음 (SSH)"
else
  echo "$(date +%T) !!! 로봇 노트북에 닿지 않음 — 이 노트북에서 보내는 명령은 멈췄지만, 연구실에 연락해 전원을 끄세요"
  exit 1
fi
