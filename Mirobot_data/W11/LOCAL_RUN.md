# W11 두 카메라 모델을 이 노트북 GPU로 실물 실행하기 (b16 · b32)

> **절차** · 확인 2026-11-13 · 노트북 RTX 5070 Laptop (8 GB) · Windows 11 + WSL2 Ubuntu
> OASYS 없이 이 노트북 하나로 W11 체크포인트(`w11_t01_t30_two_view_b16_3000`, `..._b32_3000`, 둘 다 `iter_000003000`)를 돌려 Mirobot 을 움직이는 순서. 환경을 어떻게 옮겼는지는 [LOCAL_SETUP.md](LOCAL_SETUP.md).
> 원래 OASYS 절차는 `docs/W11/RUN_TWO_VIEW.md`(OASYS 저장소), `docs/W10/DEPLOY_MIROBOT.md`.
> 실행 값은 11/13 최적화 결과 ([TUNING.md](TUNING.md)). `local_run/` 의 최적화 도구(`trial.sh`, `sweep2.sh`, `rearrange.py` 규칙 기반 재배치, `place_back.py`, `watch_grasp.py` 등)는 최적화 때만 쓴 것이라 이 절차에서는 쓰지 않는다 — 블록은 사람이 놓는다.

## 구조

```
Windows (USB)                                   WSL Ubuntu (GPU)
 손목 D405 262422272124 ─┐                        fwd.py  127.0.0.1:8891 ──┐
 외부 D405 262422270733 ─┼─ robot.policy_bridge ◀──────────────────────────┘
 Mirobot  CH340 (COM10) ─┘   http://172.31.96.1:8891     run.sh → tools/run_mirobot_local.sh --remote
                                                                  → server/run_policy.py (Cosmos, GPU)
                                                           실시간 화면 http://127.0.0.1:8893 (손목 | 외부)
```

- WSL 에서는 USB 장치가 보이지 않으므로 장치는 Windows 브리지가 잡고, 모델은 WSL 에서 `--remote` 모드로 브리지에 붙는다 (OASYS 가 SSH 터널로 노트북 브리지에 붙던 것과 같은 코드 경로).
- WSL 의 `127.0.0.1` 은 Windows 를 가리키지 않아서 `fwd.py` 가 WSL `127.0.0.1:8891` → Windows `172.31.96.1:8891` 로 넘긴다.
- 브리지는 WSL 가상 랜 주소(`172.31.96.1`)에만 연다. 같은 와이파이의 다른 기기에서는 접근할 수 없다.
- 스크립트는 모두 [local_run/](local_run/) 에 있다 (git 에는 안 올라간다. 내용은 7절에 그대로 적었다).

## 0. 연결

| 장치 | 확인 |
| --- | --- |
| Mirobot | USB 직결. CH340 (`1A86:7523`). **USB 포트를 바꾸면 COM 번호가 바뀐다** (11/13: COM9 → COM10). `start_bridge.ps1` 이 자동으로 찾는다 |
| 손목 D405 `262422272124` | USB 3.2 |
| 외부 D405 `262422270733` | USB 3.2. W11 학습 때 자리 그대로 (`docs/W11/RUN_TWO_VIEW.md` 2-2 카메라 맞추기) |

```powershell
# Windows PowerShell — 장치 확인 (로봇 안 움직임)
cd <저장소>
docs\W9\.venv\Scripts\python.exe -m serial.tools.list_ports -v
docs\W9\.venv\Scripts\python.exe -c "import pyrealsense2 as rs; [print(d.get_info(rs.camera_info.serial_number), d.get_info(rs.camera_info.usb_type_descriptor)) for d in rs.context().devices]"
```

GPU 메모리가 빠듯하다 (최고 7,794 / 8,151 MiB). 실행 전에 GPU 를 쓰는 다른 프로그램(게임, 영상 편집 등)을 끈다.

## 1. 공통 준비 (b16 · b32 같음, 창 두 개)

**창 1 — Windows PowerShell: USB 브리지** (켜 둔다. Ctrl+C 로 끔)

```powershell
cd <저장소>
powershell -ExecutionPolicy Bypass -File Mirobot_data\W11\local_run\start_bridge.ps1
# 출력: Policy bridge http://172.31.96.1:8891 | Idle [...]  /  Commands enabled; no homing or startup movement.
```

브리지는 켜질 때 로봇을 움직이지 않는다. `--execute` 는 이후 모델 명령을 받을 수 있게 할 뿐이다.

**창 2 — WSL: 포트 넘기기** (켜 둔다)

```powershell
wsl -d Ubuntu -- /root/cosmos-venv/bin/python /mnt/c/<저장소>/Mirobot_data/W11/local_run/fwd.py
# 출력: forward 127.0.0.1:8891 -> 172.31.96.1:8891
```

아래 명령은 모두 **창 3 (새 PowerShell)** 에서 실행한다. 창 1 · 창 2 가 켜져 있어야 한다 (오프라인 확인 `smoke.sh` 만 예외).
`Windows USB 연결 프로그램/역터널이 아직 연결되지 않았습니다` 가 나오면 창 1 또는 창 2 가 꺼진 것이다.

**호밍** — 그날 처음, 전원을 켠 뒤, 잠겼을 때, 손으로 움직였을 때, 시행 사이. **로봇이 움직인다.** 집은 블록이 있으면 그리퍼를 열 때 떨어진다.

```powershell
wsl -d Ubuntu -- bash /mnt/c/<저장소>/Mirobot_data/W11/local_run/home.sh
# 초기화 완료: Idle [198.668, 0.0, 230.449, 0.0, 0.0, 0.0]
```

**두 카메라 연결 확인** (모델 안 불러옴, 로봇 안 움직임)

```powershell
wsl -d Ubuntu -- bash /mnt/c/<저장소>/Mirobot_data/W11/local_run/run.sh b16 --check
# 끝 줄: Bridge, latest RGB, Cartesian state and preprocessing: OK (no commands sent)
```

## 2. b16 (`w11_t01_t30_two_view_b16_3000/iter_000003000`)

**2-1. 오프라인 확인** (로봇 없음, 브리지 불필요) — T1 빨강 HDF5 첫 장면으로 한 번 추론

```powershell
wsl -d Ubuntu -- bash /mnt/c/<저장소>/Mirobot_data/W11/local_run/smoke.sh b16
# Loaded trained policy: 687 keys, no missing net.* or unexpected keys
# Query 0: 8.38 s, actions (16, 7)  →  preview: G0 ...  →  Completed 4 steps (completed)
```

**2-2. 실시간 미리보기** (지금 카메라 사진으로 추론, 명령 안 보냄, 저장 안 함)

```powershell
wsl -d Ubuntu -- bash /mnt/c/<저장소>/Mirobot_data/W11/local_run/run.sh b16 --color red --max-steps 32 --motion-scale 1.5 --no-save --no-record-video
```

**2-3. 실물 실행** — 호밍 뒤. **로봇이 움직인다.** 20초쯤 뒤 브라우저에 두 카메라 화면이 뜬다.

```powershell
# 11/13 최적화 값 (TUNING.md): 배율 1.5, 칸 16, 시간 제한 280 s, 실측 극한 범위
wsl -d Ubuntu -- bash /mnt/c/<저장소>/Mirobot_data/W11/local_run/run.sh b16 --color red --execute --until-pickup --open-loop-steps 16 `
  --motion-scale 1.5 --max-step-mm 24 --pickup-timeout 280 --reach-by-height --max-radius 301 `
  --no-record-video --output-root Mirobot_data/W11_local
```

b16 은 최적화에서 고루 돌린 시행 1/18 만 집었다 — 어떤 값으로도 잘 집지 못한다 ([TUNING.md](TUNING.md)). 평가는 b32 로.

## 3. b32 (`w11_t01_t30_two_view_b32_3000/iter_000003000`)

2절과 같은 순서이고 모델과 최적화 값만 다르다.

```powershell
wsl -d Ubuntu -- bash /mnt/c/<저장소>/Mirobot_data/W11/local_run/smoke.sh b32
wsl -d Ubuntu -- bash /mnt/c/<저장소>/Mirobot_data/W11/local_run/run.sh b32 --color red --max-steps 32 --motion-scale 2 --denoising-steps 3 --no-save --no-record-video
wsl -d Ubuntu -- bash /mnt/c/<저장소>/Mirobot_data/W11/local_run/home.sh
# 11/13 최적화 값 (TUNING.md): 배율 2, 칸 16, denoising 3, 시간 제한 250 s, 실측 극한 범위
wsl -d Ubuntu -- bash /mnt/c/<저장소>/Mirobot_data/W11/local_run/run.sh b32 --color red --execute --until-pickup --open-loop-steps 16 `
  --motion-scale 2 --denoising-steps 3 --max-step-mm 24 --pickup-timeout 250 --reach-by-height --max-radius 301 `
  --no-record-video --output-root Mirobot_data/W11_local
```

b32 는 고루 돌린 시행 18/20 (90%), 이 설정은 5/5 · 집기 중앙 174 s. 15 s 더 빠른 대안 `--motion-scale-xyz 2 2 2.5` (denoising 5, `--pickup-timeout 240`) 은 5/6 — 가장 먼 O4 파랑에서 한 번 실패 ([TUNING.md](TUNING.md) 6절).

색은 `--color red|green|blue` 하나만 바꾼다 — 지시문이 학습과 같은 `pick up the <색> block on the table` 로 바뀐다 (T5 임베딩 `data/hdf5_w11/t5_embeddings.pkl`). 나머지 값은 세 색이 같다 (최적화를 세 색을 섞어서 했다). b32 색별 명령 (매번 호밍 뒤):

```powershell
# 빨강
wsl -d Ubuntu -- bash /mnt/c/<저장소>/Mirobot_data/W11/local_run/run.sh b32 --color red --execute --until-pickup --open-loop-steps 16 `
  --motion-scale 2 --denoising-steps 3 --max-step-mm 24 --pickup-timeout 250 --reach-by-height --max-radius 301 `
  --no-record-video --output-root Mirobot_data/W11_local
# 초록
wsl -d Ubuntu -- bash /mnt/c/<저장소>/Mirobot_data/W11/local_run/run.sh b32 --color green --execute --until-pickup --open-loop-steps 16 `
  --motion-scale 2 --denoising-steps 3 --max-step-mm 24 --pickup-timeout 250 --reach-by-height --max-radius 301 `
  --no-record-video --output-root Mirobot_data/W11_local
# 파랑
wsl -d Ubuntu -- bash /mnt/c/<저장소>/Mirobot_data/W11/local_run/run.sh b32 --color blue --execute --until-pickup --open-loop-steps 16 `
  --motion-scale 2 --denoising-steps 3 --max-step-mm 24 --pickup-timeout 250 --reach-by-height --max-radius 301 `
  --no-record-video --output-root Mirobot_data/W11_local
```

시행 기록은 색마다 따로 번호가 붙는다 (`W11_local/I1red`, `I1green`, `I1blue`, …).

## 4. 옵션 설명

| 옵션 | 값 | 이유 |
| --- | --- | --- |
| `--motion-scale 2` (b32) · `--motion-scale 1.5` (b16) | 모델이 낸 위치 이동량을 키우는 배율 | 11/13 실물 최적화 ([TUNING.md](TUNING.md)) |
| `--open-loop-steps 16` | 추론 한 번에 나온 16칸을 다 실행한 뒤 다시 사진을 본다 | 8 도 집었지만 추론이 두 배라 느렸다 |
| `--max-step-mm 24` | 한 칸 최대 이동 | 브리지 한계 25 mm 아래 |
| `--pickup-timeout 250` (b32) · `280` (b16) | 이 시간 안에 못 집으면 끝 | 최적화에서 그 설정이 집은 가장 긴 시간 × 1.3 (b32 191 s, b16 215 s) |
| `--reach-by-height --max-radius 301` | 목표를 실측 도달 한계(높이별 반경, 3 mm 안쪽)까지 그대로 보내고 그 너머만 끝에 맞춘다 | 범위 밖 목표로 로봇이 멈추지 않게, 범위를 좁히지 않게 (TUNING.md 5절). 브리지는 `start_bridge.ps1` 이 `--full-reach` 로 켠다 |
| `--denoising-steps 3` (b32) · 기본 5 (b16) | 확산 모델이 action 을 다듬는 횟수 | b32 에서 3 이 5/5 로 실패가 없었고 추론이 약 20% 빠르다 |
| `--no-record-video` | 영상(MP4) 저장 안 함 | 사용자 요청 (11/13) |
| `--output-root Mirobot_data/W11_local` | 시행 기록 위치 (WSL `/root/UROP` 아래) | OASYS `Mirobot_data/W11` 의 `I<n><색>` 번호와 섞이지 않게 따로 둔다 |
| `--no-save` | 시행 기록도 안 남김 | 확인용 실행에만 |

끝나면 (집기 확인 · 시간 초과 · 안전 정지) 초기 위치로 돌아간다. 그리퍼는 닫힌 그대로다. **Ctrl+C 로 멈추면 돌아가지 않는다** (사람이 멈춘 것으로 보고 다시 움직이지 않는다).

## 5. 멈추기 · 끝내기

- 실행 중 멈추기: 실행한 창에서 Ctrl+C. 창이 없으면 `wsl -d Ubuntu -- pkill -INT -f server.run_policy`
- 끝내기: 창 2(`fwd.py`) Ctrl+C → 창 1(브리지) Ctrl+C
- 시행 기록: WSL `/root/UROP/Mirobot_data/W11_local/I<n>red/` (`result.md`, `predictions.csv`, `commands.csv`, `robot_trajectory.csv`, `policy/` 의 추론별 손목·외부 사진). Windows 탐색기에서는 `\\wsl$\Ubuntu\root\UROP\Mirobot_data\W11_local`
- 판정 적기: `docs/W10/DEPLOY_MIROBOT.md` 4-1절 `tools.annotate_mirobot_result` (WSL `/root/UROP` 에서 `urop/bin/python -m ...`)

## 6. 11/13 실행 결과 (빨강, 배율 2)

블록 배치 (자동 측정, 종이 좌표 cm): 빨강 (20.9, −9.9), 파랑 (20.1, −3.9), 초록은 측정 안 됨.

| | b16 (`I1red`) | b32 (`I2red`) |
| --- | --- | --- |
| 결과 | 사용자 요청으로 중단 (Ctrl+C) | **자동 판정 성공** — 그리퍼 닫힘, 21.5 mm 상승, 빨강 영역 3회 연속 |
| 간 곳 | Y **+159** mm 쪽으로 가서 Z 86 에서 닫음. 빨강(Y ≈ −99)·파랑(Y ≈ −39) 과 반대쪽 | Y **−97** mm, Z 65 에서 닫음 → 빨강 자리 |
| 보낸 칸 · 추론 | 237칸 · 15회 | 169칸 · 11회 |
| 추론 시간 | 첫 8.05 s, 이후 평균 1.90 s (1.78–2.02) | 첫 8.20 s, 이후 평균 1.82 s (1.69–1.95) |
| 사람 판정 | 미입력 | 미입력 |

b16 이 빈 쪽으로 간 이유는 확인하지 않았다 (한 번뿐). b16 실행 앞에는 호밍을 안 했고 (`prepare_without_homing` 만), b32 앞에는 호밍했다.

## 7. 스크립트 전문 (`local_run/`)

`env.sh` — 공통 환경

```bash
export PATH=/root/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/lib/wsl/lib
export CUDA_HOME=/root/cosmos-venv/lib/python3.10/site-packages/nvidia/cuda_nvrtc   # transformer-engine 의 libnvrtc
export HF_HUB_CACHE=/root/hf/hub HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export CUDA_VISIBLE_DEVICES=0
export NO_PROXY=127.0.0.1,localhost
```

`run.sh <b16|b32> <옵션...>`

```bash
source "$(dirname "$0")/env.sh"
cd /root/UROP
B=${1:?b16 or b32}; shift
case " $* " in
  *" --check "*|*" --devices "*) ;;
  *) ( sleep 20; /mnt/c/Windows/System32/cmd.exe /c start "" http://127.0.0.1:8893 >/dev/null 2>&1 ) & ;;
esac
exec bash tools/run_mirobot_local.sh --remote "$@" \
  --checkpoint outputs/cosmos_policy/w9_mirobot/w11_t01_t30_two_view_${B}_3000/checkpoints/iter_000003000/model_consolidated.pt \
  --data-dir data/hdf5_w11
```

`smoke.sh <b16|b32>` — `tools/run_mirobot_policy.sh --offline-smoke --color red --checkpoint <위와 같음> --data-dir data/hdf5_w11 --no-save` 를 돌리며 `nvidia-smi` 로 GPU 최고 메모리를 찍는다.

`home.sh` — `PolicyClient("http://127.0.0.1:8891", timeout_s=120).prepare()` (호밍 → 그리퍼 열기 → 초기 위치).

`fwd.py` — WSL `127.0.0.1:8891` 로 들어온 TCP 를 WSL default gateway(= Windows, `172.31.96.1`)`:8891` 로 그대로 넘기는 30줄짜리 중계.

`start_bridge.ps1` — CH340 COM 자동 찾기 → WSL gateway 주소 찾기 → `docs\W9\.venv\Scripts\python.exe -m robot.policy_bridge --serial-port <COM> --external-color-profile data\hdf5_w11\external_color_profile.json --listen-host <gateway> --http-port 8891 --execute`.

## 8. 문제가 생기면

| 증상 | 할 것 |
| --- | --- |
| `Windows USB 연결 프로그램/역터널이 아직 연결되지 않았습니다` | 창 1 브리지, 창 2 `fwd.py` 가 켜져 있는지. `wsl -d Ubuntu -- curl -s http://127.0.0.1:8891/health` |
| 브리지 시작 때 `RuntimeError: Device or resource busy` | D405 를 다른 프로그램이 잡고 있다 — 이미 켜진 브리지, `live.py`, RealSense Viewer 등. 그 창을 끈다. 못 찾으면 `Get-CimInstance Win32_Process -Filter "Name='python.exe'" \| ? CommandLine -match 'policy_bridge\|live.py'` 로 찾아 끈다 |
| 브리지가 COM 을 못 엶 | 다른 프로그램(이전 브리지, 시리얼 모니터)이 COM 을 잡고 있다. USB 를 옮겼으면 COM 번호 다시 확인 |
| `two_view policy needs an external camera frame` | 외부 D405 가 안 잡혔다. 0절 카메라 확인 후 브리지 다시 켬 |
| CUDA out of memory | GPU 쓰는 다른 프로그램을 끈다 (`nvidia-smi`). 8 GB 중 7.8 GB 를 쓴다 |
| `ldconfig -p \| grep libnvrtc` 오류 | `env.sh` 의 `CUDA_HOME` 이 빠졌다. 스크립트를 거치지 않고 직접 실행할 때 `source $L/env.sh` |
| `An error happened while trying to locate the file on the Hub` | HF 캐시 자리표시 파일이 없다 ([LOCAL_SETUP.md](LOCAL_SETUP.md) 4절) |
| WSL IP 가 바뀜 (재부팅 뒤) | `start_bridge.ps1` · `fwd.py` 가 매번 gateway 를 다시 읽으므로 둘 다 다시 켜면 된다 |
