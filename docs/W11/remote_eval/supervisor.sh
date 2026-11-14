# 평가가 멈추면 사람 없이 다시 시작하고, 통신 문제로 끝난 회는 빼서 다시 돌린다 (WSL, setsid).
# 사용자 11/15: 멈추거나 쉬면 알아서 다시 시작 / 브리지·통신이 끊겨 실패한 회는 집계에서 빼고 개수를 맞춘다.
# 1분마다:
#  1) episodes.jsonl 에서 통신 문제(브리지에 못 닿음, 연결 끊김, 409 등)로 끝난 줄을 episodes_excluded.jsonl 로 옮긴다
#     (지우지 않고 excluded 사유를 붙인다). 그 칸은 결과 줄이 없어지므로 다음 바퀴에서 다시 돈다.
#  2) run_all.sh 가 죽어 있고 b16 · b32 가 아직 45회씩이 아니면 run_all.sh 를 다시 띄운다
#     (resume.sh 로 브리지 재시작 → 위로 → 호밍 → 결과 줄이 있는 칸은 건너뛰고 이어서).
#  같은 문제로 계속 멈추면 한 시간에 6번까지만 다시 시작한다.
R="$(cd "$(dirname "$0")/../../.." && pwd)"; D="$R/docs/W11/remote_eval"
I="$R/Mirobot_data/W11/inference"; LOG="$I/batch.log"; N=${N:-45}
count() { grep -c "\"model\": \"$1\"" "$I/episodes.jsonl" 2>/dev/null || echo 0; }
starts=()
while true; do
  sleep 60
  python3 - "$I" <<'PY' >> "$LOG"
import json, sys, time
d = sys.argv[1]; p = f"{d}/episodes.jsonl"
keys = ("reach bridge", "Remote end closed", "Connection reset", "Connection refused", "CONFLICT", "409", "BrokenPipe")
try:
    rows = [l for l in open(p, encoding="utf-8") if l.strip()]
except FileNotFoundError:
    sys.exit()
keep, out = [], []
for l in rows:
    r = json.loads(l)
    err = r.get("error") or ""
    (out if any(k in err for k in keys) else keep).append((l, r, err))
if out:
    with open(f"{d}/episodes_excluded.jsonl", "a", encoding="utf-8") as f:
        for _, r, err in out:
            r["excluded"] = "통신 문제로 끝남 (다시 돌림): " + err[:120]
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(p, "w", encoding="utf-8") as f:
        f.writelines(l for l, _, _ in keep)
    for _, r, _ in out:
        print(time.strftime("%H:%M:%S"), "EXCLUDED", r["trial"], r["model"], r["layout"], r["color"], "통신 문제")
PY
  [ "$(count b16)" -ge "$N" ] && [ "$(count b32)" -ge "$N" ] && { echo "$(date +%T) SUPERVISOR b16 $(count b16) · b32 $(count b32) 완료, 감시 종료" >> "$LOG"; exit 0; }
  pgrep -f "remote_eval/run_all.sh" >/dev/null && continue
  now=$(date +%s); keep=(); for s in "${starts[@]}"; do [ $((now - s)) -lt 3600 ] && keep+=("$s"); done; starts=("${keep[@]}")
  if [ ${#starts[@]} -ge 6 ]; then echo "$(date +%T) SUPERVISOR 한 시간에 6번 다시 시작해도 계속 멈춤, 30분 뒤 다시 시도" >> "$LOG"; sleep 1800; continue; fi
  starts+=("$now")
  echo "$(date +%T) SUPERVISOR run_all 이 멈춰 있어 다시 시작 (${#starts[@]}/6), b16 $(count b16) · b32 $(count b32)" >> "$LOG"
  setsid nohup bash "$D/run_all.sh" </dev/null >/dev/null 2>&1 &
done
