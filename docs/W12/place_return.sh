#!/usr/bin/env bash
# 놓기 추론(place_infer.sh)을 Ctrl-c 로 끊은 뒤 로봇을 초기 자세로 되돌리고 그리퍼를 연다. **로봇이 움직인다.**
#   bash docs/W12/place_return.sh
# 끊으면 로봇은 그 자리에 멈추고 초기 자세로 가지 않는다 (tools/run_mirobot_remote.py: interrupted 면 return 안 함).
# 1) 정상 실행이 끝날 때와 같은 server/start_pose.return_to_initial: 지금 자리에서 위로 곧게 올린 뒤 초기 자세로.
# 2) 그리퍼를 연다 (사용자 11/23). 실행 시작과 같은 명령 G90, M20, M4 S40 (server/start_pose.prepare_without_homing).
#    그리퍼가 닫혀 있으면 초기 자세(높이 약 23 cm)에서 3초 센 뒤 연다. 블록을 쥐고 있으면 그사이 손으로 받친다.
# 로봇이 Idle 이 아니면 움직이지 않고 멈춘다. 느린 망 설정은 place_infer.sh 와 같다.
cd "$HOME/UROP" || exit 1
export MIROBOT_MAX_RTT_S=${MAX_RTT_S:-10} MIROBOT_RETRY_BUDGET_S=${RETRY_BUDGET_S:-60}
urop/bin/python - <<'PY'
import time
from server.policy_client import PolicyClient
from server.start_pose import OPEN_S, return_to_initial

client = PolicyClient("http://127.0.0.1:8891", timeout_s=120)
before = client.observation()
print("지금", before.get("state"), [round(v, 1) for v in before["cart6"]], "| 그리퍼 닫힘", before["closure"])
return_to_initial(client)
after = client.observation()
print("초기 자세", after.get("state"), [round(v, 1) for v in after["cart6"]], "| 그리퍼 닫힘", after["closure"])
if after["closure"] > 0.5:
    for left in (3, 2, 1):
        print(f"그리퍼를 연다 — 블록을 쥐고 있으면 손으로 받친다 ({left})", flush=True)
        time.sleep(1.0)
for setup in ("G90", "M20", f"M4 S{OPEN_S}"):
    client.command(setup)
time.sleep(1.0)  # 그리퍼가 열리는 시간 (prepare_without_homing 과 같다)
final = client.observation()
print("그리퍼 연 뒤", final.get("state"), [round(v, 1) for v in final["cart6"]], "| 그리퍼 닫힘", final["closure"])
PY
