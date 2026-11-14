@echo off
rem 비상 정지 — 더블클릭. 로봇 명령을 모두 멈추고 브리지를 잠근다 (docs/W11/remote_eval/estop.sh).
chcp 65001 >nul
wsl -d Ubuntu -- bash -c "bash \"$(wslpath '%~dp0estop.sh')\""
pause
