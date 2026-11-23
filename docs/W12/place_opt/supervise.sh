#!/usr/bin/env bash
# 최적화가 어떤 이유로든 끝나면(파이썬 오류, 복구 실패로 멈춤 등) 1분 안에 run_all.sh 를 다시 띄운다 (사용자 11/22: 절대 멈추지 않게).
# 끝난 시행은 건너뛰고 이어서 한다. FINAL_DONE 이 찍혔거나 11/23 06:28 이 지나면 그만둔다. tmux place_sup 에서 돈다.
cd "$(dirname "$0")/../../.."
L=Mirobot_data/W12/place_opt
while true; do
  [ "$(date +%s)" -ge "$(date -d '2026-11-23 06:28' +%s)" ] && { echo "$(date +%T) SUPERVISE_END time" >> $L/supervise.log; exit 0; }
  grep -q "^FINAL_DONE" $L/console.log 2>/dev/null && { echo "$(date +%T) SUPERVISE_END final done" >> $L/supervise.log; exit 0; }
  tmux has-session -t place_tunnel 2>/dev/null || { tmux new -d -s place_tunnel 'while true; do ssh -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 -o ServerAliveCountMax=3 -N -L 8891:127.0.0.1:8891 robot; sleep 5; done'; echo "$(date +%T) tunnel restarted" >> $L/supervise.log; }
  if ! tmux has-session -t place_opt 2>/dev/null; then
    sleep 20
    tmux has-session -t place_opt 2>/dev/null || { tmux new -d -s place_opt "bash docs/W12/place_opt/run_all.sh"; echo "$(date +%T) place_opt restarted" >> $L/supervise.log; }
  fi
  sleep 40
done
