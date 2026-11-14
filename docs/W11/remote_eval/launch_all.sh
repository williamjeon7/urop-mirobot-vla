# 예약 작업 MirobotEval 이 돌린다. 평가(run_all.sh)와 감시 창(watch_loop.sh)을 setsid 로 떼어 띄워서,
# 이 WSL 창(wsl.exe)이 Ctrl+C · 창 닫힘으로 끝나도 리눅스 쪽 실행은 계속되게 한다 (11/15 01:00 · 01:03 · 01:06 세 번 끊김).
# 이 셸은 sleep 으로 남아 WSL 을 켜 둔다.
D="$(cd "$(dirname "$0")" && pwd)"
pgrep -f "remote_eval/run_all.sh" >/dev/null || setsid nohup bash "$D/run_all.sh" </dev/null >/dev/null 2>&1 &
pgrep -f "remote_eval/watch_loop.sh" >/dev/null || setsid nohup bash "$D/watch_loop.sh" </dev/null >/dev/null 2>&1 &
exec sleep infinity
