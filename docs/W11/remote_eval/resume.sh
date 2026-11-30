# 다시 시작 (WSL, GPU 노트북). 비상 정지 · 브리지 꺼짐 · 로봇 Alarm 뒤에 쓴다. **로봇이 움직인다.**
#   wsl -d Ubuntu -- bash docs/W11/remote_eval/resume.sh
# 1) 로봇 노트북 브리지(예약 작업 MirobotBridge)를 다시 켠다 — 비상 정지 잠금이 풀린다
# 2) 로봇을 위로 올려(블록에서 멀리) 초기 위치로 옮긴 뒤 호밍한다. 그리퍼에 블록이 있으면 호밍 중 열려서 떨어진다
# 3) 그다음 eval_batch.sh 를 같은 명령으로 다시 치면 끝난 회는 건너뛰고 이어서 한다.
#    다음 회 시작 때 rearrange 가 블록을 목표 배치로 다시 맞춘다 (못 맞추면 시행 안 함)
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
source "$D/env.sh"
cd "$HOME/UROP"
urop/bin/python - <<'PY' || { echo "RESUME_FAIL 초기 위치로 못 감 — 로봇을 확인"; exit 3; }
import math
from server.policy_client import PolicyClient
from server.start_pose import DIRECT_SEGMENT_MM, INITIAL_POSE, move
c = PolicyClient("http://127.0.0.1:8891", timeout_s=120)
obs = c.observation()
if str(obs.get("state", "")).lower() != "idle":
    print(f"로봇이 Idle 이 아님 ({obs.get('state')}) — 옮기지 않고 호밍만 한다")
    raise SystemExit(0)
c.command("M20")
c.command("G90")
pose = list(obs["cart6"])
far = math.hypot(pose[0], pose[1]) > 270  # 11/15 WIDE: 먼 자리에서 곧장 Z 230.72 로 올리면 거부된다
for goal in ([pose[0], pose[1], max(pose[2], 150.72), 0, 0, 0],      # 블록 위 Z 150.72 까지 (반경 301)
             [INITIAL_POSE[0] if far else pose[0], pose[1], max(pose[2], 150.72), 0, 0, 0],
             [INITIAL_POSE[0] if far else pose[0], pose[1], INITIAL_POSE[2], 0, 0, 0],  # 위로 (블록에서 멀리)
             [INITIAL_POSE[0], pose[1], INITIAL_POSE[2], 0, 0, 0],
             list(INITIAL_POSE)):
    if math.dist(pose[:3], goal[:3]) > 1:
        pose = list(move(c, pose, goal, DIRECT_SEGMENT_MM, settle=False)["cart6"])
print("초기 위치", [round(v, 1) for v in pose])
PY
urop/bin/python - <<'PY'
from server.policy_client import PolicyClient
r = PolicyClient("http://127.0.0.1:8891", timeout_s=120).prepare()
print("호밍 완료:", r["state"], r["cart6"])
PY
