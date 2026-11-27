#!/usr/bin/env bash
# W13 사본 (11/26 석환): docs/W12/place_return.sh 와 같고, 팔이 베이스 가까이 높이 떠 있을 때만 순서를 바꾼다. **로봇이 움직인다.**
#   bash docs/W13/place_human/place_return.sh             # 계획을 보여 준 뒤 움직인다
#   PREVIEW=1 bash docs/W13/place_human/place_return.sh   # 계획만 보여 주고 움직이지 않는다 (로봇 위치만 읽는다)
# 이유: 11/26 8회(모델 2, 파랑)를 끊었을 때 파랑을 쥔 채 로봇 X 137.5, Z 163.6 (베이스 가까이)에 멈췄다.
#   W12 판은 그 자리에서 초기 자세 높이(Z 230.7)로 곧게 올리려 했고, 로봇이 닿지 못하는 자세라 거부했다(A102 Soft limit:Y).
#   그 뒤 브리지가 오류를 잡고 있어 다시 켜야 했다.
# 순서:
#   - 로봇 X < 165 mm 이고 Z >= 120 mm (베이스 가까이, 블록보다 충분히 위): 지금 높이 그대로 초기 자세의 X · Y 로 밖으로 옮긴 뒤 초기 자세로 올린다.
#   - 그 밖 (낮게 있거나 베이스에서 멀다): W12 판과 같이 먼저 위로 곧게 올린 뒤 초기 자세로. 낮은 높이에서 옆으로 움직이면 블록을 쓸 수 있다.
# 한계: 11/26 8회 뒤에는 2번 관절이 한계(−35°) 바로 앞(−34.7°)이라 밖으로 옮기기도 거부됐다(A102 Soft limit:Y).
#   관절이 한계에 붙어 있으면 직교 좌표 이동으로는 못 빠져나오니 브리지를 끄고 호밍한다
#   (docs/W11/remote_eval/restore_limits.py).
# 그 뒤 그리퍼를 연다. W12 판과 달리 닫힘 값과 관계없이 늘 3초 센 뒤 연다(브리지를 다시 켜면 닫힘 추정값이 0 이 된다).
# 블록을 쥐고 있으면 그사이 손으로 받친다.
# 로봇이 Idle 이 아니면 움직이지 않고 멈춘다. 느린 망 설정은 place_infer.sh 와 같다.
cd "$HOME/UROP" || exit 1
export MIROBOT_MAX_RTT_S=${MAX_RTT_S:-10} MIROBOT_RETRY_BUDGET_S=${RETRY_BUDGET_S:-60}
PREVIEW=${PREVIEW:-0} urop/bin/python - <<'PY'
import os
import time
from server.policy_client import PolicyClient
from server.start_pose import DIRECT_SEGMENT_MM, INITIAL_POSE, OPEN_S, _check_arrival, move

NEAR_X_MM, HIGH_Z_MM = 165.0, 120.0
client = PolicyClient("http://127.0.0.1:8891", timeout_s=120)
before = client.observation()
current = list(before["cart6"])
print("지금", before.get("state"), [round(v, 1) for v in current], "| 그리퍼 닫힘", before["closure"])
if str(before.get("state", "")).lower() != "idle":
    raise SystemExit(f"로봇이 Idle 이 아니라 움직이지 않는다 ({before.get('state')})")
if current[0] < NEAR_X_MM and current[2] >= HIGH_Z_MM:
    plan = [("지금 높이로 밖으로", (INITIAL_POSE[0], INITIAL_POSE[1], current[2]) + tuple(INITIAL_POSE[3:])),
            ("초기 자세로 올림", INITIAL_POSE)]
else:
    lift_x = max(current[0], 134.0)  # W12 판(server/start_pose.return_to_initial)과 같은 X 하한 처리
    plan = [("위로 곧게", (lift_x, current[1], max(current[2], INITIAL_POSE[2])) + tuple(current[3:])),
            ("초기 자세로", INITIAL_POSE)]
for name, goal in plan:
    print(f"계획: {name} -> {[round(v, 1) for v in goal]}")
if os.environ.get("PREVIEW") == "1":
    print("PREVIEW=1: 움직이지 않았다")
    raise SystemExit(0)
for name, goal in plan:
    settled = move(client, current, goal, DIRECT_SEGMENT_MM, settle=False, log=lambda c, n=name: print(f"복귀({n}): {c}"))
    _check_arrival(settled["cart6"], goal, "복귀 중")
    current = list(settled["cart6"])
after = client.observation()
print("초기 자세", after.get("state"), [round(v, 1) for v in after["cart6"]], "| 그리퍼 닫힘", after["closure"])
# 그리퍼 닫힘 값은 브리지가 보낸 명령으로 추정한 값이라, 브리지를 다시 켜면 실제로 쥐고 있어도 0 으로 읽힌다(11/26 8회 뒤).
# 그래서 값과 관계없이 늘 3초 센 뒤 연다.
for left in (3, 2, 1):
    print(f"그리퍼를 연다 — 블록을 쥐고 있으면 손으로 받친다 ({left})", flush=True)
    time.sleep(1.0)
for setup in ("G90", "M20", f"M4 S{OPEN_S}"):
    client.command(setup)
time.sleep(1.0)  # 그리퍼가 열리는 시간 (prepare_without_homing 과 같다)
final = client.observation()
print("그리퍼 연 뒤", final.get("state"), [round(v, 1) for v in final["cart6"]], "| 그리퍼 닫힘", final["closure"])
PY
