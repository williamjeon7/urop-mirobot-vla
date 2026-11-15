# usage (WSL): eval_episode.sh <b16|b32> <배치 E1..E5|F1..F10> <red|green|blue> <기록 폴더> [--no-record] [--test]
# 평가 1회 = 블록 재배치(규칙 기반) → 정책 실행 → 블록 원위치. 브리지는 WSL 127.0.0.1:8891 (터널) 에 있어야 한다.
# 1) rearrange.py: 블록을 재고, 목표 배치에서 1.5 cm · 10° 넘게 벗어난 블록을 옮긴다. 다시 재서 맞을 때까지 (최대 3번).
#    끝내 못 맞추면 정책을 돌리지 않고 중단한다 — 블록이 목표 배치와 다르면 절대 시행하지 않는다
# 2) 정책 실행 + watch_grasp.py: 잡기를 다시 열거나 닫은 채 40 mm 넘게 들면 멈춤 (11/13 최적화와 같은 방식)
# 3) place_back.py: 쥐었는지 움직여서 확인(held check), 쥐었으면 닫았던 자리에 내려놓고 초기 위치로
# 4) 시행 폴더 이름을 <모델>_<색>_<번호> 로 바꾸고 (예: b32_red_1, 번호는 모델·색마다 1부터),
#    <기록 폴더>/episodes.jsonl 에 한 줄 (성공 = 지시 색을 쥐고 있음)
# 녹화: 기본으로 손목 · 외부 두 카메라 MP4 + 프레임 jsonl + 영상 json. --no-record 면 안 찍는다.
# --test: 기록 폴더를 끝나고 지운다 (시험용 — 기록 · 녹화를 남기지 않음, --no-record 포함)
set -u
D="$(cd "$(dirname "$0")" && pwd)"
M=$1; L=$2; C=$3; ROOT=$4; shift 4
REC=""; TEST=""
for a in "$@"; do case "$a" in --no-record) REC="--no-record-video";; --test) TEST=1; REC="--no-record-video";; esac; done
case "$C" in red|green|blue) ;; *) echo "EPISODE_ABORT color must be red/green/blue: $C"; exit 1;; esac
case "$M" in
  b32) OPTS="--motion-scale 2 --denoising-steps 3 --pickup-timeout 250";;      # LOCAL_RUN.md 3절 (TUNING.md)
  b16) OPTS="--motion-scale 1.5 --pickup-timeout 280";;                         # LOCAL_RUN.md 2-3절
  *) echo "EPISODE_ABORT model must be b16/b32: $M"; exit 1;;
esac
# 최적화용 (11/15): EXTRA_OPTS 는 정책 옵션 뒤에 붙인다 (뒤에 준 값이 이긴다). MIROBOT_EXTERNAL_ALIGN 은 외부 사진 보정
# (tools/policy_obs.py), NO_WATCH=1 이면 첫 잡기가 빗나가도 멈추지 않고 시간 제한까지 다시 잡게 둔다. CONFIG 는 결과 줄에 적힌다.
OPTS="$OPTS ${EXTRA_OPTS:-}"
export MIROBOT_EXTERNAL_ALIGN="${MIROBOT_EXTERNAL_ALIGN:-}"
source "$D/env.sh"
cd /root/UROP
CKPT=outputs/cosmos_policy/w9_mirobot/w11_t01_t30_two_view_${M}_3000/checkpoints/iter_000003000/model_consolidated.pt

H="$(curl -s -m 10 http://127.0.0.1:8891/health)"
echo "$H" | grep -q '"protocol"' || { echo "EPISODE_ABORT bridge unreachable (tunnel?)"; exit 2; }
echo "$H" | grep -q '"fault": *""' || { echo "EPISODE_ABORT bridge fault (비상 정지 등) — resume.sh 로 풀기"; exit 5; }

set -o pipefail
urop/bin/python "$D/rearrange.py" "$D/layouts_rearrange.json" "$L" 2>&1 | grep -E "^(배치|측정|최종|  |REARRANGED)|rror|못|Idle" \
  || { echo "EPISODE_ABORT rearrange failed — 블록을 목표 배치로 맞추지 못함, 시행 안 함"; exit 3; }
set +o pipefail

mkdir -p "$ROOT"
WATCH=""
[ -n "${NO_WATCH:-}" ] || { /root/cosmos-venv/bin/python "$D/watch_grasp.py" "$ROOT" & WATCH=$!; }
NO_BROWSER=1 bash tools/run_mirobot_local.sh --remote --color "$C" --execute --until-pickup --open-loop-steps 16 \
  $OPTS --max-step-mm 24 --reach-by-height --max-radius 301 \
  $REC --no-return --output-root "$ROOT" --checkpoint "$CKPT" --data-dir data/hdf5_w11 2>&1 \
  | grep --line-buffered -E "^(Query 0|Pickup|Wrong|Completed|Policy stopped|중단|실행 기록|WATCH|Recording|OASYS 영상|영상 가져오기)|rror"
[ -n "$WATCH" ] && kill $WATCH 2>/dev/null
src="$(cd "$ROOT" && ls -dt I*"$C" 2>/dev/null | head -1)"
[ -n "$src" ] && [ -f "$ROOT/$src/policy/events.jsonl" ] || { echo "EPISODE_ABORT no trial record in $ROOT"; exit 4; }
last="$ROOT/$src"
urop/bin/python "$D/place_back.py" "$last" 2>&1 | grep -E "^place_back|복귀 완료|rror"

# 이름 바꾸기: I<n><색> → <모델>_<색>_<k> (폴더와 안의 영상 · jsonl · json 파일 이름)
k=1; while [ -e "$ROOT/${M}_${C}_$k" ]; do k=$((k+1)); done
name="${M}_${C}_$k"
mv "$last" "$ROOT/$name"
for f in "$ROOT/$name/$src".* "$ROOT/$name/${src}"_*; do
  [ -e "$f" ] && mv "$f" "$ROOT/$name/${name}${f#$ROOT/$name/$src}"
done
last="$ROOT/$name"

urop/bin/python - "$last" "$L" "$C" "$ROOT" "$M" "$src" <<'PY'
import json, os, sys
d, l, c, root, model, src = sys.argv[1:]
m = json.load(open(f"{d}/policy/summary.json"))
ev = [json.loads(x) for x in open(f"{d}/policy/events.jsonl")]
miss = json.load(open(f"{d}/missed_grasp.json")) if os.path.exists(f"{d}/missed_grasp.json") else None
held = json.load(open(f"{d}/held.json")) if os.path.exists(f"{d}/held.json") else {}
launch = json.load(open(f"{d}/launch.json")) if os.path.exists(f"{d}/launch.json") else {}
reopened = bool(miss and miss["reason"] == "gripper_reopened")
outcome = ("success" if held.get("held") == c and not reopened else
           "wrong_color" if held.get("held") else
           "missed_grasp" if any(e["kind"] == "target" and e.get("gripper_s") == 60 for e in ev) else "no_grasp")
targets = [e for e in ev if e["kind"] == "target"]
close = next((e for e in targets if e.get("gripper_s") == 60), None)
lifted = close and next((e for e in targets if e["step"] > close["step"] and e["cart6"][2] > close["cart6"][2] + 15), None)
name = os.path.basename(d)
videos = {k: f"{name}{s}" for k, s in (("wrist", ".mp4"), ("external", "_external.mp4")) if os.path.exists(f"{d}/{name}{s}")}
row = dict(trial=name, model=model, config=os.environ.get("CONFIG") or None, layout=l, color=c, outcome=outcome, detector=m.get("status"),
           stop=miss and miss["reason"], held=held.get("held"), steps=m.get("steps"), queries=m.get("queries"),
           rollout_s=round(m.get("rollout_duration_s") or 0),
           pickup_at_s=round(lifted["rollout_t_s"]) if (outcome == "success" and lifted) else None,
           close_xyz=close and [round(v) for v in close["cart6"][:3]], videos=videos,
           source_trial=src, robot_recording=launch.get("bridge_recording_name"),
           extra_opts=os.environ.get("EXTRA_OPTS") or None, external_align=os.environ.get("MIROBOT_EXTERNAL_ALIGN") or None,
           no_watch=bool(os.environ.get("NO_WATCH")),
           error=None if miss else m.get("error"))
print("EPISODE " + json.dumps(row, ensure_ascii=False))
with open(f"{root}/episodes.jsonl", "a") as f:
    f.write(json.dumps(row, ensure_ascii=False) + "\n")
PY
[ -n "$TEST" ] && { rm -rf "$ROOT"; echo "test: 기록 폴더 지움 ($ROOT)"; }
exit 0
