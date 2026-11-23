# PLACE 명령 모음 (로봇 노트북 PowerShell)

> 로봇 노트북 PowerShell 에 그대로 붙여 넣는 명령만 모았다. 추론은 서버 GPU 에서 돌기 때문에 `ssh OASYS "..."` 로 부른다. 자세한 설명은 [PLACE_HOWTO.md](PLACE_HOWTO.md).

## 1. 준비 (처음 한 번)

```powershell
cd C:\mirobot-vla

# 펌웨어 리밋 확인 (브리지를 끈 상태에서) — 마지막 줄에 $20=1, $21=1
Stop-ScheduledTask MirobotBridge
docs\W9\.venv\Scripts\python.exe docs\W11\remote_eval\restore_limits.py

# 브리지 켜기 → "fault": "" 확인
Start-ScheduledTask MirobotBridge
Start-Sleep 30
curl.exe -s http://127.0.0.1:8891/health

# 서버에서 브리지가 보이는지 (터널 확인)
ssh OASYS "curl -s --noproxy '*' http://127.0.0.1:8891/health | head -c 120"
```

카메라 밝기가 T1–T30 기준과 많이 다르면 보정한다 (커튼 친 뒤):

```powershell
Stop-ScheduledTask MirobotBridge
docs\W9\.venv\Scripts\python.exe docs\W11\remote_eval\calib_exposure.py C:\mirobot-vla C:\Users\user\mirobot-vla
Start-ScheduledTask MirobotBridge
```

## 2. 한 회 돌리기 (로봇이 움직인다)

블록을 놓은 뒤:

```powershell
# 모델 1, 초록, 이름표 A-nored
ssh OASYS "cd ~/UROP && bash docs/W12/place_infer.sh 1 green A-nored"

# 모델 2, 같은 배치
ssh OASYS "cd ~/UROP && bash docs/W12/place_infer.sh 2 green A-nored"
```

- 첫 번째 숫자: 모델 `1` 또는 `2`. 두 번째: `red` · `green` · `blue`. 세 번째: 기록용 이름표.
- 너무 오래 걸리면 Ctrl-c 로 끊는다.

## 3. 끊은 뒤 초기 자세로

```powershell
ssh OASYS "cd ~/UROP && bash docs/W12/place_return.sh"
```

블록을 쥐고 있으면 그리퍼가 열릴 때 손으로 받친다.

## 4. 결과 보기

```powershell
# 회마다 한 줄 (시각, 모델, 색, 이름표, 폴더, status, 걸린 초)
ssh OASYS "tail -5 ~/UROP/Mirobot_data/W12/place_infer_seokhwan/runs.tsv"

# 가장 최근 녹화 폴더 (손목 · 외부 MP4)
Get-ChildItem C:\Users\user\mirobot-vla\policy_recordings -Directory | Sort-Object CreationTime | Select-Object -Last 3
```

## 5. 문제가 생기면

```powershell
# 브리지 다시 켜기
Stop-ScheduledTask MirobotBridge; Start-ScheduledTask MirobotBridge

# 브리지 기록 마지막 줄 (No Cartesian status response 면 로봇 전원을 껐다 켜고 1번부터)
Get-Content C:\Users\user\mirobot-vla\bridge.log -Tail 5

# 서버 GPU 사용 확인
ssh OASYS "nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv"
```

펌웨어 리밋(`$20`, `$21`)은 끄지 않는다. 팔이 닿지 않는 곳으로 밀린 블록은 손으로 옮긴다.
