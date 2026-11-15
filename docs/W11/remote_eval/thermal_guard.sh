# 노트북 온도 지키기 (WSL, setsid 로 띄운다). 사용자 11/15: 너무 뜨거우면 중간중간 식혀 가며.
# GPU 온도(nvidia-smi)와 CPU 쪽 열 영역 온도(Windows 성능 카운터 Thermal Zone, 관리자 권한 없이 읽힌다)를
# 10초마다 잰다. 한 회가 끝났을 때(episodes.jsonl 에 새 줄) 그 회 동안 최고나 지금 온도가 기준을 넘으면,
# 다음 회를 시작하기 전에 평가 반복(eval_batch.sh)을 멈추고(SIGSTOP) 식으면 다시 돌린다(SIGCONT).
# 회 도중에는 멈추지 않는다 (로봇은 원위치를 마치고 초기 자세에서 기다린다).
GPU_MAX=${GPU_MAX:-85}; GPU_NOW=${GPU_NOW:-80}; GPU_COOL=${GPU_COOL:-60}
CPU_MAX=${CPU_MAX:-95}; CPU_NOW=${CPU_NOW:-90}; CPU_COOL=${CPU_COOL:-75}
MAX_WAIT=${MAX_WAIT:-1200}
R="$(cd "$(dirname "$0")/../../.." && pwd)"
E="${E:-$R/Mirobot_data/W11/inference/episodes.jsonl}"; LOG="${LOG:-$R/Mirobot_data/W11/inference/batch.log}"
PAT="${PAT:-remote_eval/eval_batch.sh}"   # 멈출 반복 스크립트 (최적화 때는 tune_batch.sh)
PS=/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe
gpu() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits 2>/dev/null | head -1; }
cpu() { "$PS" -NoProfile -Command '[int](((Get-CimInstance Win32_PerfFormattedData_Counters_ThermalZoneInformation | Measure-Object Temperature -Maximum).Maximum) - 273)' 2>/dev/null | tr -dc '0-9'; }
rows() { grep -c . "$E" 2>/dev/null || echo 0; }
n=$(rows); gpeak=0; cpeak=0
while true; do
  g=$(gpu); c=$(cpu); g=${g:-0}; c=${c:-0}
  [ "$g" -gt "$gpeak" ] && gpeak=$g; [ "$c" -gt "$cpeak" ] && cpeak=$c
  if [ "$(rows)" != "$n" ]; then
    n=$(rows)
    if [ "$gpeak" -ge "$GPU_MAX" ] || [ "$g" -ge "$GPU_NOW" ] || [ "$cpeak" -ge "$CPU_MAX" ] || [ "$c" -ge "$CPU_NOW" ]; then
      pids=$(pgrep -f "$PAT")
      kill -STOP $pids 2>/dev/null
      echo "$(date +%T) THERMAL 식히는 중: 이번 회 최고 GPU ${gpeak}°C · CPU ${cpeak}°C, 지금 GPU ${g} · CPU ${c} → GPU ${GPU_COOL} · CPU ${CPU_COOL} 까지 대기" >> "$LOG"
      waited=0
      while { [ "$(gpu)" -gt "$GPU_COOL" ] || [ "$(cpu)" -gt "$CPU_COOL" ]; } && [ $waited -lt $MAX_WAIT ]; do sleep 10; waited=$((waited+10)); done
      kill -CONT $pids 2>/dev/null
      echo "$(date +%T) THERMAL 다시 시작: GPU $(gpu)°C · CPU $(cpu)°C (${waited}s 쉼)" >> "$LOG"
    else
      echo "$(date +%T) temp ok: 이번 회 최고 GPU ${gpeak}°C · CPU ${cpeak}°C" >> "$LOG"
    fi
    gpeak=0; cpeak=0
  fi
  sleep 10
done
