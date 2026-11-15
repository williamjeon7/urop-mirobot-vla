# 로봇 노트북 브리지만 다시 켠다 (fault 잠금 풀기). 로봇은 움직이지 않는다. resume.sh 의 1단계와 같다.
set -u
D="$(cd "$(dirname "$0")" && pwd)"
ssh -o ConnectTimeout=10 robot "Stop-ScheduledTask -TaskName MirobotBridge; Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { \$_.CommandLine -match 'robot.policy_bridge' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }; Start-Sleep 2; Start-ScheduledTask -TaskName MirobotBridge" \
  || { echo "RESUME_FAIL 로봇 노트북 SSH 안 됨"; exit 1; }
for i in $(seq 1 30); do
  curl -s -m 5 http://127.0.0.1:8891/health | grep -q '"fault": *""' && break
  sleep 2
done
curl -s -m 5 http://127.0.0.1:8891/health | grep -q '"fault": *""' || { echo "RESUME_FAIL 브리지가 안 켜짐 (터널 확인: remote_run/tunnel.sh)"; exit 2; }
echo "$(date +%T) 브리지 다시 켬"
