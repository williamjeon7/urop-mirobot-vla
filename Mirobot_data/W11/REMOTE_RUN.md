# W11 두 카메라 모델 원격 실행 (로봇 노트북 + 이 노트북 GPU)

> 절차 · 확인 2026-11-14, 11/15 갱신 · GPU 노트북 RTX 5070 Laptop (WSL Ubuntu) · 로봇 노트북 `<로봇 노트북>` (Windows 11) · Tailscale

카메라 두 대와 Mirobot은 연구실의 로봇 노트북에 꽂아 두고, 모델은 이 노트북 GPU에서 돌린다. 두 노트북은 Tailscale로 이어져 있어서 이 노트북이 집 와이파이에 있어도 된다.

모델, 실행 값, 옵션은 [LOCAL_RUN.md](LOCAL_RUN.md)와 같다. 달라지는 건 두 가지다. 브리지(카메라와 로봇을 잡는 프로그램)가 로봇 노트북에서 돌고, 그래서 이 노트북은 `fwd.py` 대신 SSH 터널로 브리지에 붙는다. 45회처럼 여러 번 돌리는 평가는 [docs/W11/remote_eval/](../../docs/W11/remote_eval/)의 스크립트가 블록 재배치까지 알아서 한다 (2절).

## 구조

```
로봇 노트북 <로봇 노트북> (연구실, 항상 켜 둠)            이 노트북 (어디서든)
 손목 D405 262422272124 ─┐                               WSL: tunnel.sh
 외부 D405 262422270733 ─┼─ robot.policy_bridge  ◀── SSH ──  127.0.0.1:8891 ──┐
 Mirobot  CH340 (COM6)  ─┘   127.0.0.1:8891      Tailscale                    │
   C:\Users\user\mirobot-vla                    <로봇 Tailscale IP>   WSL: run.sh → server/run_policy.py (Cosmos, RTX 5070)
   영상 원본 policy_recordings\                                    실시간 화면 http://127.0.0.1:8893, 감시 창 :8894
```

추론은 이 노트북 GPU에서만 한다. 로봇 노트북에는 모델이 없고, Python 패키지도 numpy, opencv, pyrealsense2, pyserial 네 개뿐이다.

브리지는 로봇 노트북의 `127.0.0.1`에만 열려 있어서 SSH 터널로만 닿는다. `run.sh`, `home.sh`, `smoke.sh`는 브리지를 WSL `127.0.0.1:8891`에서 찾는데, 로컬 실행에서는 `fwd.py`가, 원격 실행에서는 `tunnel.sh`가 그 주소를 채운다. 그래서 스크립트는 고칠 게 없다.

## 0. 한 번 해 둔 설정 (11/14)

| 항목 | 값 | 비고 |
| --- | --- | --- |
| Tailscale | 이 노트북 `<GPU Tailscale IP>` (node), 로봇 노트북 `<로봇 Tailscale IP>` (<로봇 노트북>). 같은 계정, 두 기기 모두 key expiry 끔, 로봇 노트북은 unattended (`ForceDaemon=true`) | 와이파이가 바뀌어도 주소는 그대로다. 같은 공유기면 직접 연결된다 (12 ms). 로봇 노트북은 Windows에 로그인하지 않아도 재부팅 뒤 연결된다 |
| 로봇 노트북 와이파이 | `<연구실 와이파이>` 자동 연결 | 충전기를 꽂아 두고 로그아웃하지 않는다 |
| 로봇 노트북 SSH | OpenSSH 10.4 (winget `Microsoft.OpenSSH.Preview`), sshd 자동 시작, 기본 셸 PowerShell | 사용자 `user` |
| 방화벽 | SSH 허용 규칙이 개인(Private) 프로필에만 걸려 있다 | Tailscale(개인)로는 열리고 연구실 와이파이(공용)로는 막힌다. 일부러 그대로 뒀다 |
| SSH 키 | WSL `/root/.ssh/id_robot` (터널용), Windows `~\.ssh\id_robot` (VS Code용). 로봇 노트북 `C:\ProgramData\ssh\administrators_authorized_keys`에 공개키 2개 | `user`가 관리자라서 이 파일을 쓴다. `~\.ssh\authorized_keys`는 무시된다 |
| SSH 이름 | 양쪽 `~/.ssh/config`에 `Host robot` | `ssh robot`, VS Code Remote-SSH에서도 `robot` |
| 로봇 노트북 절전 | AC 절전, 최대 절전, 화면 끄기 모두 0. 덮개를 닫아도 아무 일 없음, USB 선택적 절전 끔, 업데이트 자동 재시작 막음 (사용 시간 06–24) | |
| 스마트 앱 컨트롤 | 끔 | 켜져 있으면 `pyrealsense2` DLL이 막힌다 (`ImportError: DLL load failed … 애플리케이션 제어 정책`). 끄고 재부팅해야 적용됐고, 다시 켤 수 없다 |
| 브리지 코드 | `C:\Users\user\mirobot-vla`. 이 저장소의 `robot/ common/ tools/ docs/W9/d405/ requirements/ trajectories/`와 색 보정 2개 (`Mirobot_data/W10/L01_red/color_profile.json`, `data/hdf5_w11/external_color_profile.json`) | git clone 대신 복사했다. 외부 색 보정 파일이 git에 없어서다 |
| 브리지 환경 | `C:\Users\user\mirobot-vla\.venv` (Python 3.12): numpy 1.26.4, opencv-python 4.10.0.84, pyrealsense2 2.59.1.11053, pyserial 3.5 | 이 노트북 `docs/W9/.venv`와 같은 버전 |
| 브리지 실행 | 로봇 노트북 예약 작업 `MirobotBridge` (숨김 창, 로그 `C:\Users\user\mirobot-vla\bridge.log`) | SSH가 끊겨도 브리지는 계속 돈다 (11/14 밤에 바꿈) |

브리지 코드를 고치면 로봇 노트북에 다시 복사한다. 이 노트북 PowerShell에서, 저장소 폴더에서 친다.

```powershell
tar -cf $env:TEMP\bridge.tar robot common tools docs/W9/d405 requirements trajectories Mirobot_data/W10/L01_red/color_profile.json data/hdf5_w11/external_color_profile.json
scp $env:TEMP\bridge.tar robot:C:/Users/user/mirobot-vla/bridge.tar
ssh robot "cd C:\Users\user\mirobot-vla; tar -xf bridge.tar; Remove-Item bridge.tar"
```

복사한 뒤에는 브리지를 다시 켜야 새 코드가 적용된다 (1절 창 1).

## 1. 한 번씩 실행할 때 (창 세 개)

로봇 노트북이 켜져 있고 인터넷과 Tailscale에 붙어 있어야 한다. 로그인은 안 해도 sshd와 Tailscale은 뜬다. 이 노트북도 Tailscale을 켠다.

어느 노트북에서 치는지 주의한다. `robot`은 GPU 노트북 `~/.ssh/config`에만 있는 이름이라서, 로봇 노트북에서 `ssh robot …`을 치면 `Could not resolve hostname robot`이 난다. 창 2와 창 3의 `remote_run/`, `local_run/` 스크립트도 git에 없어서 GPU 노트북에만 있다.

창 1은 로봇 노트북 브리지다. 보통은 예약 작업으로 켠다. GPU 노트북 PowerShell에서:

```powershell
ssh robot "Start-ScheduledTask -TaskName MirobotBridge"
ssh robot "Get-Content C:\Users\user\mirobot-vla\bridge.log -Tail 3"
# Policy bridge http://127.0.0.1:8891 | Idle [...]   /   Commands enabled; no homing or startup movement.
```

예약 작업 없이 창에서 직접 켤 수도 있다. 이렇게 켜면 그 창(SSH)이 끊길 때 브리지도 꺼진다.

```powershell
# GPU 노트북에서
ssh robot "powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\user\mirobot-vla\start_bridge_remote.ps1"
# 로봇 노트북 앞에서 (ssh robot 없이)
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\user\mirobot-vla\start_bridge_remote.ps1
```

브리지는 켜질 때 로봇을 움직이지 않는다. `SyntaxWarning: invalid escape sequence '\S'`는 무시해도 된다.

창 2는 WSL 터널이다. 켜 두면 끊겨도 5초 뒤 다시 붙는다. 창 2와 창 3은 GPU 노트북의 저장소 폴더에서 연 PowerShell에서 친다. VS Code 터미널은 처음부터 저장소 폴더라서 아래 상대 경로가 그대로 맞는다.

```powershell
wsl -d Ubuntu -- bash Mirobot_data/W11/remote_run/tunnel.sh
```

`fwd.py`(LOCAL_RUN 창 2)와는 같은 포트를 쓰므로 같이 켜지 않는다.

창 3에서 치는 명령은 LOCAL_RUN.md와 똑같다.

```powershell
# 연결 확인 (모델 안 불러옴, 로봇 안 움직임)
wsl -d Ubuntu -- bash Mirobot_data/W11/local_run/run.sh b32 --check
# 끝 줄: Bridge, latest RGB, Cartesian state and preprocessing: OK (no commands sent)

# 호밍. 로봇이 움직인다. 전원을 켠 뒤, 브리지를 다시 켠 뒤, Alarm/잠김, 손으로 움직인 뒤에 한다
wsl -d Ubuntu -- bash Mirobot_data/W11/local_run/home.sh
# 초기화 완료: Idle [198.668, 0.0, 230.449, 0.0, 0.0, 0.0]
```

`--check`가 `Robot must be Idle, got 'Alarm'`으로 끝나면 호밍부터 한다. 11/14에 로봇 노트북을 재부팅한 뒤 이 상태였다.

한 번만 녹화하며 돌리려면 LOCAL_RUN 3절의 b32 명령에서 `--no-record-video`만 뺀다. 20초쯤 뒤 이 노트북 브라우저에 두 카메라 실시간 화면(`http://127.0.0.1:8893`, 손목 | 외부)이 뜬다. 로봇이 움직인다.

```powershell
# 색만 red | green | blue 로 바꾼다
wsl -d Ubuntu -- bash Mirobot_data/W11/local_run/run.sh b32 --color red --execute --until-pickup --open-loop-steps 16 `
  --motion-scale 2 --denoising-steps 3 --max-step-mm 24 --pickup-timeout 250 --reach-by-height --max-radius 301 `
  --output-root Mirobot_data/W11_local
```

## 2. 평가를 여러 번 자동으로 돌리기 (15 배치 × 3색)

[docs/W11/remote_eval/](../../docs/W11/remote_eval/)이 한 회를 이렇게 돌린다.

1. 손목 사진으로 블록 위치를 재고, 목표 배치에서 1.5 cm 넘게 벗어나거나 10° 넘게 돌아간 블록을 로봇이 규칙대로 옮긴다. 다시 재서 맞을 때까지 최대 3번 반복하고, 끝내 못 맞추면 그 회는 돌리지 않고 멈춘다.
2. 정책을 돌린다. 녹화는 정책이 첫 동작을 보낼 때 시작해서 정책이 끝날 때 멈춘다. 재배치와 원위치는 영상에 들어가지 않는다.
3. 그리퍼가 블록을 쥐고 있는지 로봇을 살짝 움직여서 확인하고, 쥐고 있으면 집었던 자리에 내려놓은 뒤 초기 위치로 돌아간다.
4. 시행 폴더 이름을 `<모델>_<색>_<번호>`(예: `b32_red_1`)로 바꾸고 `episodes.jsonl`에 결과를 한 줄 적는다. 성공은 "원위치 때 지시한 색을 쥐고 있었다"로 정한다.

배치 15개는 [docs/W11/data/eval_layouts_15.json](../../docs/W11/data/eval_layouts_15.json)에 있다. 확정 평가 배치 E1–E5를 그대로 두고, 같은 규칙으로 F1–F10을 더 골랐다 (`docs/W11/plan_eval15.py`, 시드 3). 학습 배치 T1–T30과 11/13 최적화 배치 O1–O4와는 모두 4 cm 넘게 떨어져 있다.

전체를 한 번에 돌리는 방법은 이 노트북 예약 작업 `MirobotEval`이다. 터널을 켜고, `resume.sh`로 브리지를 다시 켠 뒤 로봇을 위로 올려 호밍하고, 배치마다 b16 빨·초·파 → b32 빨·초·파 순서로 돈다. 이미 `episodes.jsonl`에 있는 (모델, 배치, 색)은 건너뛰니까, 멈췄다가 다시 켜면 이어서 한다.

```powershell
Start-ScheduledTask MirobotEval        # 시작 (또는 멈춘 뒤 이어서)
Get-Content -Encoding UTF8 Mirobot_data\W11\inference\batch.log -Tail 5
```

- 기록 위치: `Mirobot_data\W11\inference\<모델>_<색>_<번호>\`. 손목 `…mp4`, 외부 `…_external.mp4`, 카메라마다 `_frames.jsonl`(프레임 시각)과 `_video.json`(카메라 종류와 시리얼), 그리고 `result.json`, `layout.json`, `policy/` 같은 W10과 같은 시행 기록이 들어 있다.
- MP4는 초당 30장으로 적혀 있지만 카메라가 실제로는 초당 15장쯤 찍어서 2배속으로 재생된다. 실제 시각은 `_frames.jsonl`에 있다.
- 로봇 노트북 원본은 브리지 규칙대로 `policy_recordings\I<n><색>\`이라는 이름으로 남는다. 어느 시행인지는 `episodes.jsonl`의 `robot_recording`에 적혀 있다.

### 감시 창

두 카메라 사진과 로봇 상태, 최근 결과를 3초마다 새로 보여 준다. 정책이 돌지 않는 재배치·원위치·대기 중에도 보인다.

- 이 노트북: `http://127.0.0.1:8894`
- 휴대폰: Tailscale 앱을 같은 계정으로 켜고 `http://<GPU Tailscale IP>:8894`. 이 노트북에서 `tailscale serve --bg --tcp 8894 tcp://127.0.0.1:8894`로 열어 두었다 (Tailscale 기기에서만 보인다)

`MirobotEval`이 평가와 감시 창을 같이 띄운다. 감시 창만 따로 띄우려면 `wsl -d Ubuntu -- python3 docs/W11/remote_eval/watch_view.py 8894 Mirobot_data/W11/inference/episodes.jsonl`.

### 비상 정지와 다시 시작

이 노트북의 `docs\W11\remote_eval\ESTOP.cmd`를 더블클릭하거나, `wsl -d Ubuntu -- bash docs/W11/remote_eval/estop.sh`를 친다. 이 노트북에서 로봇에 명령을 보내는 프로그램을 모두 멈추고, 브리지를 비상 정지 상태로 잠근다. 잠긴 브리지는 이후 이동 명령을 모두 거부한다. 터널로 안 되면 SSH로 직접 잠그고, 그것도 안 되면 브리지를 끈다. 이미 보낸 이동 하나(최대 24 mm, 1초 안쪽)는 끝까지 간다.

다시 시작할 때는 로봇과 블록을 확인한 다음 `wsl -d Ubuntu -- bash docs/W11/remote_eval/resume.sh`를 친다. 브리지를 다시 켜서 잠금을 풀고, 로봇을 위로 올려 초기 위치로 옮긴 뒤 호밍한다. 그다음 `Start-ScheduledTask MirobotEval`로 이어서 돌린다.

## 3. 멈추기와 끝내기

- 한 번 실행을 멈출 때: 창 3에서 Ctrl+C. 창이 없으면 `wsl -d Ubuntu -- pkill -INT -f server.run_policy`. 로봇은 그 자리에 서고, Ctrl+C로 멈춘 경우에는 초기 위치로 돌아가지 않는다.
- 끝낼 때: 창 2(터널) Ctrl+C, 그다음 브리지. 예약 작업이면 `ssh robot "Stop-ScheduledTask -TaskName MirobotBridge"`.
- `8891` 사용 중 오류나 `RuntimeError: Device or resource busy`가 나면 다른 브리지가 D405를 잡고 있는 것이다. 남은 브리지를 끈다. 로봇 노트북 앞이면 `ssh robot "…"`을 빼고 따옴표 안만 친다.

  ```powershell
  ssh robot "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { `$_.CommandLine -match 'robot.policy_bridge' } | ForEach-Object { Stop-Process -Id `$_.ProcessId -Force }"
  ```

## 4. 로컬 실행과 다른 점, 주의할 것

| | 로컬 (LOCAL_RUN) | 원격 (이 문서) |
| --- | --- | --- |
| 브리지 | 이 노트북 Windows, WSL 주소(172.31.96.1) | 로봇 노트북, 127.0.0.1 |
| WSL 8891 | `fwd.py` | `tunnel.sh` (SSH) |
| 관측 한 번 (두 카메라 PNG 약 1.2 MB) | | 0.12 s (연구실 같은 공유기, 11/14), 0.10 s (집, 11/14 밤) |
| `--check` 왕복 | | 0.17 s (11/14) |
| 영상 | 이 노트북 | 로봇 노트북에서 녹화하고 시행이 끝나면 받아 온다 |

- 로봇 옆에 사람이 있는 게 좋다. 원격 비상 정지는 명령을 끊고 브리지를 잠그는 방식이라, 로봇이 이미 무언가에 걸렸을 때 전원을 내리지는 못한다.
- 집에서 처음 돌릴 때는 `--check`, 호밍, 짧은 실행(`--max-steps 4`, 녹화 없이) 순서로 지연부터 본다.
- 로봇 노트북의 COM 번호는 USB 포트를 바꾸면 바뀐다 (11/14: COM6). `start_bridge_remote.ps1`이 CH340을 알아서 찾는다.
- `--video-dir` 없이 켠 브리지로 녹화를 시도하면 `Bridge recording is not configured`로 멈춘다. `start_bridge_remote.ps1`은 끝에 `--video-dir policy_recordings`를 붙여서 켠다.
- 이 노트북은 충전 중에 덮개를 닫아도 절전에 들어가지 않게 해 두었다. 평가 중에는 충전기를 빼지 않는다.

## 5. 11/14 확인 결과

| 확인 | 결과 |
| --- | --- |
| `ssh robot` (WSL, Windows, 키) | `<로봇 노트북>\user` |
| 로봇 노트북 카메라 (pyrealsense2) | `262422272124`, `262422270733`, 둘 다 USB 3.2, 펌웨어 5.17.0.10. 학습 때 쓴 카메라 그대로다 |
| 브리지 `/health` | `execute_enabled: true`, 손목·외부 카메라 정상, `recording_name_format: color-v1`, `external_recording: true` |
| 호밍 | `초기화 완료: Idle [198.668, 0.0, 230.449, 0.0, 0.0, 0.0]` |
| `run.sh b16 --check` | `OK (no commands sent)`, 왕복 0.17 s |
| 녹화 검증 (b32, E1 빨강, 기록은 지움) | 손목·외부 MP4 3,638프레임씩, 242초 동안. 정책 실행 시간과 맞았다 |

처음 호밍할 때는 복사 꾸러미에 `trajectories/policy_start.gcode`가 빠져 있어서, 호밍만 하고 실패했다. 브리지는 실패를 기억해 다음 요청을 `Restart bridge after checking the arm`으로 거부한다. 파일을 복사하고 브리지를 다시 켠 뒤에 성공했다.

## 6. 스크립트 내용

[remote_run/](remote_run/)은 git에 올라가지 않아서 내용을 여기에 적는다. 로봇 노트북에는 `C:\Users\user\mirobot-vla\start_bridge_remote.ps1`로 복사해 두었다. Windows PowerShell 5.1이 한글 주석을 읽도록 UTF-8 BOM으로 저장했다.

`remote_run/start_bridge_remote.ps1` (로봇 노트북):

```powershell
param([string]$SerialPort = "")
$repo = $PSScriptRoot
Set-Location $repo
$python = Join-Path $repo ".venv\Scripts\python.exe"
if (-not $SerialPort) {
    # CH340 (1A86:7523) 이 Mirobot. USB 포트를 바꾸면 COM 번호가 바뀐다.
    $SerialPort = & $python -c "import serial.tools.list_ports as l; print(next(p.device for p in l.comports() if '1A86:7523' in p.hwid))"
}
Write-Host "Mirobot: $SerialPort | bridge: http://127.0.0.1:8891"
& $python -u -m robot.policy_bridge --serial-port $SerialPort `
    --external-color-profile data\hdf5_w11\external_color_profile.json `
    --listen-host 127.0.0.1 --http-port 8891 --execute --full-reach --video-dir policy_recordings
```

`remote_run/tunnel.sh` (이 노트북 WSL):

```bash
while true; do
  echo "$(date +%T) tunnel 127.0.0.1:8891 -> robot:127.0.0.1:8891"
  ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 -o ServerAliveCountMax=3 \
      -L 127.0.0.1:8891:127.0.0.1:8891 robot
  echo "$(date +%T) tunnel closed (exit $?), retry in 5 s"
  sleep 5
done
```

WSL `/root/.ssh/config`:

```
Host robot
  HostName <로봇 Tailscale IP>
  User user
  IdentityFile /root/.ssh/id_robot
  ServerAliveInterval 15
  ServerAliveCountMax 3
  ExitOnForwardFailure yes
```
