# PLACE 명령 (로봇 노트북 PowerShell)

```powershell
# 1. 준비
cd C:\mirobot-vla
Stop-ScheduledTask MirobotBridge
docs\W9\.venv\Scripts\python.exe docs\W11\remote_eval\restore_limits.py
Start-ScheduledTask MirobotBridge
curl.exe -s http://127.0.0.1:8891/health

# 2. 한 회 (모델 1|2, red|green|blue, 이름표)
ssh OASYS "cd ~/UROP && bash docs/W12/place_infer.sh 1 green A-nored"

# 3. Ctrl-c 로 끊은 뒤 초기 자세로
ssh OASYS "cd ~/UROP && bash docs/W12/place_return.sh"

# 4. 결과
ssh OASYS "tail -5 ~/UROP/Mirobot_data/W12/place_infer_seokhwan/runs.tsv"

# 5. 브리지 다시 켜기
Stop-ScheduledTask MirobotBridge; Start-ScheduledTask MirobotBridge
```
