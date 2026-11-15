"""최적화 시행 감시: 첫 잡기가 끝난 시점에 정책을 멈춘다 (600초를 헛돌지 않게). 공용 코드는 바꾸지 않는다.

usage: watch_grasp.py <W11_tune 폴더>   — trial.sh 가 시행과 함께 띄운다.
- 새로 생긴 시행 폴더의 policy/events.jsonl 을 0.5초마다 읽는다
- 그리퍼 닫기 명령(target gripper_s 60)이 처음 나온 칸의 Z 를 닫은 높이로 본다
- 집기 확인(pickup_confirmed / wrong_color_pickup) 전에
  ① 다시 열기(gripper_s 40) → 첫 잡기 실패 (쥔 것을 놓았다)
  ② 닫은 채 닫은 높이 + 40 mm 넘게 올라감 → 시행만 멈춘다. 쥐었는지는 place_back.py 의 held check 가 정한다
     (자동 판정은 깊게 쥔 블록을 놓친다 — 11/13 I6red)
  SIGINT 로 정책을 멈추고 <시행>/missed_grasp.json 에 이유를 남긴다 (Ctrl+C 와 같아서 명령은 더 나가지 않는다)
"""
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

LIFT_MM = 40.0
root = Path(sys.argv[1])
before = {p.name for p in root.glob("I*")} if root.exists() else set()
trial = None
while trial is None:
    time.sleep(0.5)
    if root.exists():
        new = [p for p in root.glob("I*") if p.name not in before and (p / "policy/events.jsonl").exists()]
        trial = new[0] if new else None
events = trial / "policy/events.jsonl"
grasp_z, seen = None, 0
while True:
    time.sleep(0.5)
    if (trial / "policy/summary.json").exists():
        break  # run finished on its own
    try:
        lines = events.read_text(encoding="utf-8").splitlines()
    except OSError:  # WSL /mnt/c read can fail while the file is being written (Errno 61); try again
        continue
    for line in lines[seen:]:
        try:
            e = json.loads(line)
        except ValueError:
            break
        seen += 1
        if e.get("kind") in ("pickup_confirmed", "wrong_color_pickup"):
            sys.exit(0)
        if e.get("kind") != "target":
            continue
        z, s = float(e["cart6"][2]), e.get("gripper_s")
        if grasp_z is None:
            if s == 60:
                grasp_z = z
            continue
        reason = "gripper_reopened" if s == 40 else "lifted_closed" if z > grasp_z + LIFT_MM else None
        if reason:
            info = dict(reason=reason, grasp_z_mm=grasp_z, z_mm=z, step=e.get("step"), lift_limit_mm=LIFT_MM,
                        rollout_t_s=e.get("rollout_t_s"))
            (trial / "missed_grasp.json").write_text(json.dumps(info), encoding="utf-8")
            print(f"WATCH missed grasp: {info}", flush=True)
            subprocess.run(["pkill", "-INT", "-f", "server.run_policy"])
            sys.exit(0)
