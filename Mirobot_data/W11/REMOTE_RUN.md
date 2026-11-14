# W11 두 카메라 모델을 원격으로 실행하기 — 로봇 노트북 + 이 노트북 GPU

> **절차** · 확인 2026-11-14 · GPU 노트북 RTX 5070 Laptop (WSL Ubuntu) · 로봇 노트북 `<로봇 노트북>` (Windows 11) · Tailscale
> 카메라 두 대와 Mirobot 은 연구실 **로봇 노트북**에 연결해 켜 두고, 모델은 **이 노트북 GPU**(WSL)에서 돌린다. 이 노트북은 어느 와이파이에서든 (집 포함) Tailscale 로 로봇 노트북에 붙는다.
> 모델 · 실행 값 · 옵션은 [LOCAL_RUN.md](LOCAL_RUN.md) 와 같다. 바뀌는 것은 **브리지가 다른 노트북에서 돈다**는 것과, 그래서 `fwd.py` 대신 **SSH 터널**을 쓴다는 것뿐이다.

## 구조

```
로봇 노트북 <로봇 노트북> (연구실, 항상 켜 둠)            이 노트북 (어디서든)
 손목 D405 262422272124 ─┐                               WSL: tunnel.sh
 외부 D405 262422270733 ─┼─ robot.policy_bridge  ◀── SSH ──  127.0.0.1:8891 ──┐
 Mirobot  CH340 (COM6)  ─┘   127.0.0.1:8891      Tailscale                    │
   C:\Users\user\mirobot-vla                    <로봇 Tailscale IP>   WSL: run.sh → server/run_policy.py (Cosmos, RTX 5070)
   영상 원본 policy_recordings\                                    실시간 화면 http://127.0.0.1:8893 (이 노트북 브라우저)
```

- **추론은 이 노트북 GPU 에서만 한다.** 로봇 노트북에는 모델이 없다 (Python 패키지는 numpy · opencv · pyrealsense2 · pyserial 뿐).
- 브리지는 로봇 노트북 `127.0.0.1` 에만 연다. 밖에서는 SSH 터널로만 닿는다.
- `run.sh` · `home.sh` · `smoke.sh` 는 브리지를 WSL `127.0.0.1:8891` 에서 찾는다. 로컬 실행에서는 `fwd.py` 가, 원격 실행에서는 `tunnel.sh` 가 그 자리를 채운다 → **스크립트는 하나도 안 바꾼다.**

## 0. 설정 기록 (한 번 해 둔 것, 11/14)

| 항목 | 값 | 비고 |
| --- | --- | --- |
| Tailscale | 이 노트북 `<GPU Tailscale IP>` (node) · 로봇 노트북 `<로봇 Tailscale IP>` (<로봇 노트북>), 계정 같음. 두 기기 key expiry 끔, 로봇 노트북은 unattended (`ForceDaemon=true`) | 와이파이가 바뀌어도 주소 그대로. 같은 공유기면 직접 연결 (12 ms). 로봇 노트북은 Windows 로그인 없이도 재부팅 뒤 연결된다 |
| 로봇 노트북 와이파이 | `<연구실 와이파이>` 자동 연결 | 충전기 연결 유지, 로그아웃하지 않기 |
| 로봇 노트북 SSH | OpenSSH 10.4 (winget `Microsoft.OpenSSH.Preview`), sshd 자동 시작, 기본 셸 PowerShell | 사용자 `user` |
| 방화벽 | SSH 허용 규칙이 **개인(Private)** 프로필에만 → Tailscale(개인)로는 열리고 연구실 와이파이(공용)로는 닫힘 | 일부러 그대로 둠 |
| SSH 키 | WSL `/root/.ssh/id_robot` (터널용), Windows `~\.ssh\id_robot` (VS Code 용). 로봇 노트북 `C:\ProgramData\ssh\administrators_authorized_keys` 에 공개키 2개 | `user` 는 관리자라 이 파일을 쓴다 (`~\.ssh\authorized_keys` 는 무시됨) |
| SSH 이름 | 양쪽 `~/.ssh/config` 에 `Host robot` | `ssh robot`, VS Code Remote-SSH 에서 `robot` |
| 로봇 노트북 절전 | AC 절전 · 최대 절전 · 화면 끄기 0, 덮개 닫아도 아무 것도 안 함, USB 선택적 절전 끔, 업데이트 자동 재시작 막음 (사용 시간 06–24) | |
| **스마트 앱 컨트롤** | **끔** | 켜져 있으면 `pyrealsense2` DLL 을 막는다 (`ImportError: DLL load failed … 애플리케이션 제어 정책`). 끈 뒤 재부팅해야 적용됐다. 다시 켤 수 없다 |
| 브리지 코드 | `C:\Users\user\mirobot-vla` — 이 저장소의 `robot/ common/ tools/ docs/W9/d405/ requirements/ trajectories/` + 색 보정 2개 (`Mirobot_data/W10/L01_red/color_profile.json`, `data/hdf5_w11/external_color_profile.json`) | git clone 이 아니라 복사 — 커밋 안 된 수정과 git 에 없는 외부 색 보정이 필요해서 |
| 브리지 환경 | `C:\Users\user\mirobot-vla\.venv` (Python 3.12) — numpy 1.26.4 · opencv-python 4.10.0.84 · pyrealsense2 2.59.1.11053 · pyserial 3.5 | 이 노트북 `docs/W9/.venv` 와 같은 버전 |

브리지 코드를 고치면 로봇 노트북에 다시 복사한다 (이 노트북 PowerShell, 저장소 폴더에서):

```powershell
tar -cf $env:TEMP\bridge.tar robot common tools docs/W9/d405 requirements trajectories Mirobot_data/W10/L01_red/color_profile.json data/hdf5_w11/external_color_profile.json
scp $env:TEMP\bridge.tar robot:C:/Users/user/mirobot-vla/bridge.tar
ssh robot "cd C:\Users\user\mirobot-vla; tar -xf bridge.tar; Remove-Item bridge.tar"
```

## 1. 실행 준비 (매번, 창 두 개)

로봇 노트북은 켜져 있고 인터넷 · Tailscale 에 연결돼 있어야 한다 (로그인 안 해도 sshd · Tailscale 은 뜬다). 이 노트북 Tailscale 도 켠다.

> **어느 노트북에서 치는지 확인한다.** `robot` 은 GPU 노트북 `~/.ssh/config` 에만 있는 이름이다. 로봇 노트북에서 `ssh robot …` 을 치면 `Could not resolve hostname robot` 이 난다. 창 2 · 창 3 의 `remote_run/` · `local_run/` 스크립트는 git 에 없어 GPU 노트북에만 있다.

**창 1 — 로봇 노트북 브리지.** 둘 중 하나로 켠다.

GPU 노트북 PowerShell 에서 (원격, 보통 이쪽):

```powershell
ssh robot "powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\user\mirobot-vla\start_bridge_remote.ps1"
```

로봇 노트북 앞에 있을 때 (로봇 노트북 PowerShell 에서, `ssh robot` 없이):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\user\mirobot-vla\start_bridge_remote.ps1
```

```
# 출력: Mirobot: COM6 | bridge: http://127.0.0.1:8891
#       Policy bridge http://127.0.0.1:8891 | Idle [...]   /   Commands enabled; no homing or startup movement.
```

켜질 때 로봇은 움직이지 않는다. `SyntaxWarning: invalid escape sequence '\S'` 는 무시해도 된다.
**이 창(SSH)이 끊기면 브리지도 꺼진다** → 로봇은 그 자리에 멈춘다. 다시 켜고 호밍부터 한다.

**창 2 — WSL 터널** (GPU 노트북. 켜 둔다. 끊기면 5초 뒤 다시 붙는다):

창 2 · 창 3 은 **GPU 노트북의 저장소 폴더에서 연 PowerShell** 에서 친다 (VS Code 터미널은 처음부터 저장소 폴더다). `wsl` 은 지금 폴더에서 시작하므로 아래 상대 경로가 그대로 맞는다.

```powershell
wsl -d Ubuntu -- bash Mirobot_data/W11/remote_run/tunnel.sh
```

`fwd.py` (LOCAL_RUN 창 2) 와 **같이 켜지 않는다** — 같은 포트다.

아래는 모두 **창 3 (새 PowerShell)**. 명령은 LOCAL_RUN.md 와 글자 하나 다르지 않다.

```powershell
# 연결 확인 (모델 안 불러옴, 로봇 안 움직임)
wsl -d Ubuntu -- bash Mirobot_data/W11/local_run/run.sh b32 --check
# 끝 줄: Bridge, latest RGB, Cartesian state and preprocessing: OK (no commands sent)

# 호밍 — 로봇이 움직인다. 전원을 켠 뒤 · 브리지를 다시 켠 뒤 · Alarm/잠김 · 손으로 움직인 뒤
wsl -d Ubuntu -- bash Mirobot_data/W11/local_run/home.sh
# 초기화 완료: Idle [198.668, 0.0, 230.449, 0.0, 0.0, 0.0]
```

`--check` 가 `Robot must be Idle, got 'Alarm'` 이면 호밍을 먼저 한다 (11/14: 로봇 노트북 재부팅 뒤 Alarm).

## 2. 녹화하면서 실행 (화면 보면서)

LOCAL_RUN 3절 b32 명령에서 **`--no-record-video` 만 뺀다.** 실행하면 20초쯤 뒤 이 노트북 브라우저에 두 카메라 실시간 화면 (`http://127.0.0.1:8893`, 손목 | 외부) 이 뜬다. **로봇이 움직인다.**

```powershell
# 색만 red | green | blue 로 바꾼다
wsl -d Ubuntu -- bash Mirobot_data/W11/local_run/run.sh b32 --color red --execute --until-pickup --open-loop-steps 16 `
  --motion-scale 2 --denoising-steps 3 --max-step-mm 24 --pickup-timeout 250 --reach-by-height --max-radius 301 `
  --output-root Mirobot_data/W11_local
```

- 녹화는 **손목 카메라** MP4 다 (첫 동작부터 끝까지). 외부 카메라는 영상으로 남지 않고, 추론마다 넣은 손목 · 외부 사진이 `policy/` 에 남는다
- 시행 폴더: WSL `/root/UROP/Mirobot_data/W11_local/I<n><색>/` — 색마다 번호가 따로 오른다 (`I1red`, `I2red`, …, `I1green`, …). 탐색기에서는 `\\wsl$\Ubuntu\root\UROP\Mirobot_data\W11_local`
- 영상: 시행이 끝나면 로봇 노트북에서 받아 와 시행 폴더에 `I<n><색>.mp4` (+ `_frames.jsonl`, `_video.json`) 로 둔다. 출력 `OASYS 영상 저장 완료: …` 는 이 노트북에 저장됐다는 뜻이다 (예전 OASYS 문구 그대로). 원본은 로봇 노트북 `C:\Users\user\mirobot-vla\policy_recordings\I<n><색>\` 에 남는다
- 받기에 실패하면 `영상 가져오기 실패` 가 나오고 원본은 로봇 노트북에 그대로 있다
- 시행 폴더의 `layout.json` 은 `--layout-json <파일>` 을 주지 않으면 "측정 안 됨" 으로 남는다. 15개 배치를 파일로 만들어 두면 시행마다 `--layout-json` 으로 넘긴다
- 끝나면 (집기 확인 · 시간 초과 · 안전 정지) 초기 위치로 돌아간다. Ctrl+C 로 멈추면 돌아가지 않는다

### 여러 번 연속 (예: 초기 배치 15개 × 색 3개 = 45회)

한 배치에서 빨강 → 초록 → 파랑 순서로 돌리고 다음 배치로 넘어가면, 배치 *n* 의 세 시행이 `I<n>red` · `I<n>green` · `I<n>blue` 로 번호가 맞는다 (중간에 시행을 지우거나 `--no-save` 아닌 실패 실행이 끼면 번호가 밀리니 배치 번호는 따로 적어 둔다).

시행마다:
1. 블록 세 개를 그 배치 자리에 놓는다 (사람). 로봇이 집어 든 블록은 원래 자리에 되돌린다
2. 위 명령을 색만 바꿔 실행하고 실시간 화면으로 지켜본다
3. 이상하면 창 3 에서 Ctrl+C (로봇은 그 자리에 멈춤) → 호밍 → 다시
4. 판정은 시행 폴더 `result.md` (자동 판정) 를 보고, 사람 판정은 `docs/W10/DEPLOY_MIROBOT.md` 4-1절 `tools.annotate_mirobot_result`

시행 사이 호밍은 LOCAL_RUN 처럼 필요할 때만 (잠김 · 손으로 움직임 · Ctrl+C 뒤). 실행 자체가 시작할 때 그리퍼를 열고 초기 자세로 간다 (호밍 없이).

## 3. 멈추기 · 끝내기

- 실행 멈추기: 창 3 Ctrl+C. 창이 없으면 `wsl -d Ubuntu -- pkill -INT -f server.run_policy`
- 끝내기: 창 2 (터널) Ctrl+C → 창 1 (브리지) Ctrl+C
- 창 1 을 닫았는데 브리지가 남아 있으면 (`8891` 사용 중 오류) 로봇 노트북에서 끈다 (GPU 노트북에서. 로봇 노트북 앞이면 `ssh robot "…"` 을 빼고 따옴표 안만 친다):
  ```powershell
  ssh robot "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { `$_.CommandLine -match 'robot.policy_bridge' } | ForEach-Object { Stop-Process -Id `$_.ProcessId -Force }"
  ```

## 4. 원격 실행에서 다른 점 · 주의

| | 로컬 (LOCAL_RUN) | 원격 (이 문서) |
| --- | --- | --- |
| 브리지 | 이 노트북 Windows, WSL 주소(172.31.96.1) | 로봇 노트북, 127.0.0.1 |
| WSL 8891 | `fwd.py` | `tunnel.sh` (SSH) |
| 관측 한 번 (두 카메라 PNG 약 1.2 MB) | — | 0.12 s (같은 공유기, 11/14). 집에서는 연구실 업로드 속도만큼 느려진다 |
| `--check` 왕복 | — | 0.17 s (11/14) |
| 영상 | 이 노트북 | 로봇 노트북에서 녹화 → 시행 끝에 받아 옴 |

- **로봇 옆에 사람이 있어야 한다.** 원격에서는 비상 정지를 못 하고, 블록도 사람이 놓는다. Ctrl+C · 터널 끊김은 로봇을 그 자리에 멈추게 할 뿐이다
- 집에서 처음 할 때는 `--check` → 호밍 → 짧은 실행(`--max-steps 4`, 녹화 없이) 으로 지연부터 본다
- 로봇 노트북의 COM 번호는 USB 포트를 바꾸면 바뀐다 (11/14: COM6). `start_bridge_remote.ps1` 이 CH340 을 자동으로 찾는다
- `--video-dir` 없이 켠 브리지에서 녹화 실행을 하면 `Bridge recording is not configured` 로 멈춘다 → `start_bridge_remote.ps1` (끝에 `--video-dir policy_recordings`) 로 켠다

## 5. 11/14 확인 결과

| 확인 | 결과 |
| --- | --- |
| `ssh robot` (WSL · Windows, 키) | `<로봇 노트북>\user` |
| 로봇 노트북 카메라 (pyrealsense2) | `262422272124` · `262422270733`, 둘 다 USB 3.2, 펌웨어 5.17.0.10 — 학습 때 그 카메라 |
| 브리지 `/health` | `execute_enabled: true`, 손목 · 외부 카메라 정상, `recording_name_format: color-v1` |
| 호밍 | `초기화 완료: Idle [198.668, 0.0, 230.449, 0.0, 0.0, 0.0]` |
| `run.sh b16 --check` | `OK (no commands sent)`, 왕복 0.17 s |
| 녹화 설정 | `/recording/names` → `[]` (켜짐, 아직 녹화 없음) |
| 실제 정책 실행 · 녹화 | **아직 안 함** |

처음 호밍 때 브리지가 `trajectories/policy_start.gcode` 가 없어서 (복사 꾸러미에 빠짐) 호밍만 하고 실패했다. 브리지는 실패를 기억해 `Restart bridge after checking the arm` 으로 다음 요청을 거부한다 → 파일을 복사하고 브리지를 다시 켠 뒤 성공했다.

## 6. 스크립트 내용

[remote_run/](remote_run/) 은 git 에 안 올라가서 그대로 적는다. 로봇 노트북에는 `C:\Users\user\mirobot-vla\start_bridge_remote.ps1` 로 복사해 두었다 (UTF-8 BOM — Windows PowerShell 5.1 이 한글 주석을 읽게).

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
