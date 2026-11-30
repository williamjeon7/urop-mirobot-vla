#!/usr/bin/env bash
# W13 사본 (11/23 석환): docs/W12/place_infer.sh 와 같고, 실행만 공용 코드 대신 이 폴더의 사본으로 한다. **로봇이 움직인다.**
#   bash docs/W13/place_human/place_infer.sh <모델 1|2> <red|green|blue> [기록용 이름표]
# 바뀐 점: 놓기에서 집기를 자동으로 판정해 끝내던 세 규칙(닫고 40 mm 들었는데 비어 보임, 집기 확인 전에 다시 엶,
# 다른 색을 듦)을 끄고 events.jsonl 에 적기만 한다. 사람이 옆에서 보고 판단해 Ctrl-c 로 끊는다 (사용자 11/23).
# 이유: 11/23 22회에서 빨강을 기울여 쥐었는데 손목 사진 검사가 "비어 있음"으로 보고 놓기 전에 끊었다.
# 공용 코드(server/run_policy.py, tools/)는 동료도 쓰므로 고치지 않았다. 사본: run_policy.py, run_policy.sh, run_remote.py.
# 나머지(모델 · 체크포인트 · 실행 설정 · 느린 망 설정 · 시행 폴더 · runs.tsv · 뒷정리 확인)는 W12 와 같다.
# runs.tsv 줄 끝에 이 사본으로 돌렸다는 표시(W13_place_human)를 붙인다.
# AFTER_PICK_SCALE=1 을 앞에 붙이면 집기가 확인된 다음 동작부터 위치 배율을 2 → 1 로 낮춘다 (사용자 11/23 (가)).
#   집은 뒤 가로 이동이 한 번에 약 5 cm 씩 가서 가로 0 을 넘었다 돌아오기만 되풀이한 것을 시험한다 (explain/학습과_추론.md 9절).
#   AFTER_PICK_SCALE=1 bash docs/W13/place_human/place_infer.sh 2 blue 25
#   runs.tsv 표시는 W13_place_human_after_pick_s1. 주지 않으면 배율은 처음부터 끝까지 2 다.
# 끊은 뒤에는 bash docs/W13/place_human/place_return.sh 로 초기 자세로 되돌린다 (11/26 W13 사본: 베이스 가까이 높이 떠 있으면 밖으로 먼저 옮긴다).
# 11/26 바뀜: 3000 스텝은 서버 정리(11/25)로 지워서 2000 스텝(iter_000002000)을 쓴다. ITER=3000 처럼 바꿀 수 있다
#   (그 체크포인트가 서버에 있어야 한다). 시행 기록은 11/23 3000 기록과 섞이지 않게 Mirobot_data/W13/place_infer_ck<스텝>/
#   (model<번호>/I<n><색>/, runs.tsv) 로 간다. 결과 표는 docs/W13/PLACE_EVAL_2026-11-26.md.
#
# 아래는 W12 원본 설명 (체크포인트 3000 과 기록 위치는 11/23 기준):
# 석환 놓기 모델 실물 추론 한 번 (사람이 블록을 놓고 부른다). **로봇이 움직인다.** 서버 OASYS 에서, 노트북 브리지가 켜져 있어야 한다.
# bash docs/W12/place_infer.sh <모델 1|2> <red|green|blue> [기록용 이름표, 예: 회 번호 1 — 실행에는 영향 없음]
# 모델 1 = 학습 1: LIBERO → 놓기 60개 (w12_place_t01_t20_two_view_b32_3000)
# 모델 2 = 학습 2: W11 b32(집기 90개) → 놓기 60개 (w12_from_w11b32_place60_b32_3000)
# 두 모델은 체크포인트(3000)와 데이터 폴더만 다르고 실행 설정은 같다 (W11 b32 실물 평가 설정, docs/W11/remote_eval/eval_episode.sh).
# GPU 는 3번 (사용자 11/23), GPU=<번호> 로 바꿀 수 있다.
# 끝 한도 (사용자 11/23: 길게 두고, 옆에서 보다가 너무 길면 Ctrl-c 로 끊는다): 동작 2000, 집기 3600 s, 전체 7200 s.
# 동작이 놓기 녹화 가장 긴 것(배율 2 에서 359 동작)의 5배 넘게 남는다. MAX_STEPS, PICK_S, TOTAL_S 로 바꿀 수 있다.
# 끊은 뒤에는 bash docs/W12/place_return.sh 로 초기 자세로 되돌린다.
# 시간과 따로 도는 규칙: 그리퍼를 닫았다가 집은 것이 보이기 전에 다시 열거나, 닫은 채 40 mm 들었는데 손가락 사이가
# 비어 있으면 그 자리에서 실패로 끝낸다 (server/run_policy.py --task place, 11/22 주말 평가 세션이 넣음, 옵션 없음).
# 같은 배치에서 두 모델을 이어서 돌린다 (사용자 11/23 비교). 늘 모델 1 → 모델 2. 사이에 블록을 원래 자리로 다시 놓는다.
# 시행 기록: Mirobot_data/W12/place_infer_seokhwan/model<번호>/I<n><색>/ (policy/summary.json, 손목 · 외부 MP4)
# 한 줄 기록: Mirobot_data/W12/place_infer_seokhwan/runs.tsv (시각, 모델, 색, 배치, 시행 폴더, status, 걸린 초)
# 놓을 자리에서 3 cm 안인지는 사람이 매트 눈금으로 보고 docs/W12/README.md 의 '석환 놓기 모델 1, 2 노랑 섞기 평가' 3번(실행 순서와 결과)에 적는다.
set -uo pipefail
M=${1:-}; C=${2:-}; LAYOUT=${3:--}
case "$M" in
  1) J=w12_place_t01_t20_two_view_b32_3000; D=data/hdf5_w12_place_seokhwan;;
  2) J=w12_from_w11b32_place60_b32_3000;    D=data/hdf5_w12_place_from_w11_seokhwan;;
  *) echo "사용법: [ITER=2000] bash docs/W13/place_human/place_infer.sh <1|2> <red|green|blue> [이름표]"; exit 1;;
esac
case "$C" in red|green|blue) ;; *) echo "색은 red, green, blue 중 하나"; exit 1;; esac
cd "$HOME/UROP" || exit 1
ITER=${ITER:-2000}
case "$ITER" in ''|*[!0-9]*) echo "ITER 는 스텝 수 (예: 2000)"; exit 1;; esac
CKPT=outputs/seokhwan/cosmos_policy/w9_mirobot/$J/checkpoints/iter_$(printf '%09d' "$ITER")/model_consolidated.pt
ROOT=Mirobot_data/W13/place_infer_ck$ITER
[ -f "$CKPT" ] || { echo "체크포인트가 없다: $CKPT"; exit 1; }
for f in build_summary.json external_color_profile.json dataset_statistics.json t5_embeddings.pkl; do
  [ -e "$D/$f" ] || { echo "실행용 파일이 없다: $D/$f"; exit 1; }
done
curl -s -m 5 --noproxy '*' http://127.0.0.1:8891/health | grep -q '"fault": *""' \
  || { echo "브리지 응답이 없거나 fault 상태다 — ssh robot \"Start-ScheduledTask -TaskName MirobotBridge\" 뒤 다시"; exit 1; }
# 느린 망 (11/23, OASYS 는 다른 곳에 있다. 사용자: 로봇이 느려지는 것은 괜찮다).
# 관측(사진 두 장, 약 1.15 MB) 왕복이 원래는 사진 나이와 합쳐 0.5 s 안이어야 해서 11/23 10:00 두 회가 'stale' 로 멈췄다
# (주말 새벽 중앙값 0.16 s, 그때 1.4–2.5 s). MIROBOT_MAX_RTT_S 를 주면 server/policy_client.py 가 전송 시간을 따로 본다.
# 사진 나이 0.5 s · 사진-상태 시각 차 0.15 s 검사는 그대로이고, 관측은 로봇이 멈춘(Idle) 뒤에 받는다.
export MIROBOT_MAX_RTT_S=${MAX_RTT_S:-10}
# 11/23 4회: 왕복이 1.4 → 2.7 → 3.4 s 로 늘다가 4 s 를 넘어, 15 s 동안 세 번 다시 받고도 첫 동작에서 멈췄다.
# 몇 분씩 느려지는 구간을 버티게 전송 한도 10 s, 다시 받는 시간 60 s.
export MIROBOT_RETRY_BUDGET_S=${RETRY_BUDGET_S:-60}
# 영상은 노트북 policy_recordings/<노트북 이름>/ 에만 둔다 (사용자 11/23: 회마다 약 250 MB 를 받지 않는다).
# 받으려면 VIDEO_DOWNLOAD=1. 서버 시행 폴더의 관측 사진(policy/*.png)은 실행 중에 어차피 받는 것이라 그대로 남는다.
export MIROBOT_VIDEO_DOWNLOAD=${VIDEO_DOWNLOAD:-0}
# 시작 전 확인: 관측 3번의 왕복 가운데 값이 MAX_OBS_S(기본 3 s)를 넘으면 로봇을 움직이지 않고 멈춘다. 읽기만 하는 요청이다.
times=$(for i in 1 2 3; do curl -s -m 10 --noproxy '*' -o /dev/null -w '%{time_total}\n' http://127.0.0.1:8891/observation; done | sort -n)
med=$(echo "$times" | sed -n 2p)
echo "관측 왕복 $(echo $times | tr ' ' '/') s (가운데 값 $med s, 기준 ${MAX_OBS_S:-3} s)"
awk -v m="$med" -v t="${MAX_OBS_S:-3}" 'BEGIN { exit !(m != "" && m <= t) }' \
  || { echo "서버 ↔ 노트북 전송이 MAX_OBS_S 보다 느리다 — 망이 나아진 뒤 다시 (또는 MAX_OBS_S · MAX_RTT_S 를 올린다)"; exit 1; }
mkdir -p "$ROOT/model$M"
echo "== [W13 사본: 집기 자동 판정 끔, 사람이 판단${AFTER_PICK_SCALE:+, 집은 뒤 배율 $AFTER_PICK_SCALE}] 모델 $M ($J, 스텝 $ITER) | 목표 $C | 배치 $LAYOUT | $(date '+%F %T')"
start=$(date +%s)
CUDA_VISIBLE_DEVICES=${GPU:-3} NO_BROWSER=1 PYTHONPATH="$PWD" urop/bin/python docs/W13/place_human/run_remote.py --remote --execute \
  --task place --color "$C" --checkpoint "$CKPT" --data-dir "$D" \
  --open-loop-steps 16 --denoising-steps 3 --motion-scale 2 \
  --max-step-mm 24 --reach-by-height --max-radius 301 \
  --max-steps ${MAX_STEPS:-2000} --place-pick-timeout ${PICK_S:-3600} --place-total-timeout ${TOTAL_S:-7200} \
  ${AFTER_PICK_SCALE:+--motion-scale-after-pickup "$AFTER_PICK_SCALE"} \
  --live-view-port 0 --output-root "$ROOT/model$M"
code=$?
trial=$(ls -dt "$ROOT/model$M"/I*"$C" 2>/dev/null | head -1)
status=$( [ -n "$trial" ] && python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('status','?'))" "$trial/policy/summary.json" 2>/dev/null || echo "?")
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\tW13_place_human%s\n' "$(date '+%F %T')" "$M" "$C" "$LAYOUT" "${trial:-없음}" "$status" "$(( $(date +%s) - start ))" "${AFTER_PICK_SCALE:+_after_pick_s$AFTER_PICK_SCALE}" >> "$ROOT/runs.tsv"

# 뒷정리 확인 (11/23 2회: 모델이 끝난 뒤 영상 받는 중 Ctrl-c 로 손목 MP4 만 받아지고 외부 영상 등과 초기 자세 복귀가 빠졌다).
# 1) 빠진 영상 파일은 노트북 원본(policy_recordings/<노트북 이름>/)에서 가져온다. 노트북 이름은 summary.json 의 video.path.
if [ "$MIROBOT_VIDEO_DOWNLOAD" = 1 ] && [ -n "$trial" ] && [ -f "$trial/policy/summary.json" ]; then
  src=$(python3 -c "import json,sys,ntpath; v=json.load(open(sys.argv[1])).get('video') or {}; print(ntpath.basename(ntpath.dirname(v.get('path') or '')))" "$trial/policy/summary.json" 2>/dev/null)
  name=$(basename "$trial")
  if [ -n "$src" ]; then
    for suf in .mp4 _frames.jsonl _video.json _external.mp4 _external_frames.jsonl _external_video.json; do
      [ -e "$trial/$name$suf" ] && continue
      if timeout 900 scp -q "robot:mirobot-vla/policy_recordings/$src/$src$suf" "$trial/$name$suf.partial" 2>/dev/null; then
        mv "$trial/$name$suf.partial" "$trial/$name$suf" && echo "빠진 파일을 노트북 원본 $src 에서 가져옴: $name$suf"
      else
        rm -f "$trial/$name$suf.partial"; echo "노트북 원본에도 없거나 못 가져옴: $src$suf"
      fi
    done
  fi
fi
# 2) 로봇이 초기 자세가 아니면 알린다 (움직이지 않는다).
urop/bin/python - <<'PY' 2>/dev/null || echo "로봇 위치를 읽지 못했다 — 다음 회 전에 bash docs/W12/place_return.sh"
import math
from server.policy_client import PolicyClient
from server.start_pose import INITIAL_POSE
obs = PolicyClient("http://127.0.0.1:8891", timeout_s=30).observation()
d = math.dist(obs["cart6"][:3], INITIAL_POSE[:3])
if d > 5:
    print(f"로봇이 초기 자세에서 {d:.0f} mm 떨어져 있다 ({obs.get('state')}, 그리퍼 닫힘 {obs['closure']}) — 다음 회 전에 bash docs/W12/place_return.sh")
else:
    print("로봇은 초기 자세에 있다")
PY
laptop=$( [ -n "$trial" ] && python3 -c "import json,sys,ntpath; v=json.load(open(sys.argv[1])).get('video') or {}; print(ntpath.basename(ntpath.dirname(v.get('path') or '')))" "$trial/policy/summary.json" 2>/dev/null)
[ -n "$laptop" ] && echo "영상: 노트북 mirobot-vla/policy_recordings\$laptop"
echo "== 끝 | 종료 코드 $code | status $status | 시행 ${trial:-없음} | 놓을 자리(세로 25, 가로 0)에서 몇 cm 인지 눈으로 보고 적는다"
