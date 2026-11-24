#!/usr/bin/env bash
# W12 PLACE 최적화 자동 복구 (place_opt.py 가 부른다). docs/W11/remote_eval/resume.sh 를 training-server 경로로 옮긴 것. **로봇이 움직인다.**
# 1) 로봇 노트북 브리지(예약 작업 MirobotBridge)를 다시 켠다 — fault 잠금이 풀린다
# 2) 로봇이 Idle 이면 위로 올려(블록에서 멀리) 초기 위치로 옮긴 뒤 호밍한다. 그리퍼에 블록이 있으면 호밍 중 열려서 떨어진다
#    (떨어진 블록은 다음 재배치가 다시 잰다. 손목 화면 밖으로 가면 재배치가 실패해 사람 확인으로 멈춘다)
set -u
R="$(cd "$(dirname "$0")/../../.." && pwd)"
cd "$R"
ssh -o ConnectTimeout=10 robot "Stop-ScheduledTask -TaskName MirobotBridge; Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { \$_.CommandLine -match 'robot.policy_bridge' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }; Start-Sleep 3; Start-ScheduledTask -TaskName MirobotBridge" \
  || { echo "RECOVER_FAIL 로봇 노트북 SSH 안 됨"; exit 1; }
for i in $(seq 1 45); do
  curl -s -m 5 http://127.0.0.1:8891/health | grep -q '"fault": *""' && break
  sleep 2
done
curl -s -m 5 http://127.0.0.1:8891/health | grep -q '"fault": *""' || { echo "RECOVER_FAIL 브리지가 안 켜짐 (터널 tmux place_tunnel 확인)"; exit 2; }
echo "$(date +%T) 브리지 다시 켬"
# 11/23 01:20: 호밍은 그리퍼를 열어 쥔 블록을 아무 데나 떨어뜨린다(파랑을 잃음). 초기 위치로 갈 수 있으면 호밍하지 않는다.
# 쥔 블록은 다음 재배치가 시작할 때 빈 자리에 내려놓는다 (place_rearrange.py).
if urop/bin/python - <<'PY'; then echo "초기 위치 도착 — 호밍 생략"; echo "RECOVER_OK"; exit 0; fi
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
far = math.hypot(pose[0], pose[1]) > 270
near = pose[0] < 170   # 11/23 00:45: X 133.8 에서 곧장 Z 230.72 로 올리면 펌웨어 A102 Soft limit — 먼저 지금 높이에서 X 를 바깥으로
if near and pose[2] < 150.72:
    pose = list(move(c, pose, [pose[0], pose[1], 150.72, 0, 0, 0], DIRECT_SEGMENT_MM, settle=False)["cart6"])
if near:
    pose = list(move(c, pose, [INITIAL_POSE[0], pose[1], pose[2], 0, 0, 0], DIRECT_SEGMENT_MM, settle=False)["cart6"])
for goal in ([pose[0], pose[1], max(pose[2], 150.72), 0, 0, 0],
             [INITIAL_POSE[0] if far else pose[0], pose[1], max(pose[2], 150.72), 0, 0, 0],
             [INITIAL_POSE[0] if far else pose[0], pose[1], INITIAL_POSE[2], 0, 0, 0],
             [INITIAL_POSE[0], pose[1], INITIAL_POSE[2], 0, 0, 0],
             list(INITIAL_POSE)):
    if math.dist(pose[:3], goal[:3]) > 1:
        pose = list(move(c, pose, goal, DIRECT_SEGMENT_MM, settle=False)["cart6"])
print("초기 위치", [round(v, 1) for v in pose])
PY
echo "초기 위치로 못 감 — 호밍한다"
urop/bin/python - <<'PY' || { echo "RECOVER_FAIL 호밍 실패"; exit 4; }
from server.policy_client import PolicyClient
r = PolicyClient("http://127.0.0.1:8891", timeout_s=180).prepare()
print("호밍 완료:", r["state"], r["cart6"])
PY
echo "RECOVER_OK"
