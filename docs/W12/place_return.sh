#!/usr/bin/env bash
# 놓기 추론(place_infer.sh)을 Ctrl-c 로 끊은 뒤 로봇을 초기 자세로 되돌린다. **로봇이 움직인다.**
#   bash docs/W12/place_return.sh
# 끊으면 로봇은 그 자리에 멈추고 초기 자세로 가지 않는다 (tools/run_mirobot_remote.py: interrupted 면 return 안 함).
# 이 스크립트는 정상 실행이 끝날 때와 같은 server/start_pose.return_to_initial 을 부른다: 지금 자리에서 위로 곧게 올린 뒤 초기 자세로.
# 그리퍼는 건드리지 않는다. 블록을 쥐고 있으면 쥔 채로 간다. 블록을 손으로 받은 뒤, 다음 place_infer.sh 가 시작할 때 그리퍼를 연다.
# 로봇이 Idle 이 아니면 움직이지 않고 멈춘다. 느린 망 설정은 place_infer.sh 와 같다 (MIROBOT_MAX_RTT_S).
cd ~/UROP || exit 1
export MIROBOT_MAX_RTT_S=${MAX_RTT_S:-4}
urop/bin/python - <<'PY'
from server.policy_client import PolicyClient
from server.start_pose import return_to_initial

client = PolicyClient("http://127.0.0.1:8891", timeout_s=120)
before = client.observation()
print("지금", before.get("state"), [round(v, 1) for v in before["cart6"]], "| 그리퍼 닫힘", before["closure"])
return_to_initial(client)
after = client.observation()
print("초기 자세", after.get("state"), [round(v, 1) for v in after["cart6"]], "| 그리퍼 닫힘", after["closure"])
PY
