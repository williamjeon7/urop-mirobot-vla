# <SERVER_HOST> → 이 노트북(WSL)으로 W11 모델 실행 환경을 옮긴 기록

> 기록 · 2026-11-13 · 실행 방법은 [LOCAL_RUN.md](LOCAL_RUN.md)
> <SERVER_HOST>(`<USER_PATH>/UROP`, RTX 4090)에서 돌던 W11 두 카메라 실물 실행을 노트북(RTX 5070 Laptop 8 GB, Windows 11 + WSL2 Ubuntu)에서 돌리려고 옮긴 것, 바꾼 것, 막혔던 것.

## 요약

| 항목 | 위치 (WSL) | 출처 | 크기 | 검증 |
| --- | --- | --- | --- | --- |
| 코드 | `<USER_PATH>/UROP` | <SERVER_HOST> `UROP/` (git `9d2623e5` 작업 트리) | 약 3.5 GB (docs 그림 포함) | import · `--check` · 실물 실행 |
| b16 체크포인트 | `<USER_PATH>/UROP/outputs/cosmos_policy/w9_mirobot/w11_t01_t30_two_view_b16_3000/checkpoints/iter_000003000/model_consolidated.pt` | <SERVER_HOST> 에서 DCP → `.pt` 로 합친 것 | 3,913,061,242 B | sha256 `933d5994…afe487` 양쪽 같음 |
| b32 체크포인트 | 같은 꼴 `..._b32_3000/...` | 같음 | 3,913,061,242 B | sha256 `4db65176…715804` 양쪽 같음 |
| Python 환경 | `/root/cosmos-venv` (Python 3.10) | <SERVER_HOST> `cosmos-policy/uv.lock`, `--extra cu128` | | torch · flash-attn · TE 버전 <SERVER_HOST> 와 같음, GPU 에서 flash-attn 실행 |
| HF 캐시 | `/root/hf/hub` | <SERVER_HOST> `cosmos-policy/models/hub` 중 필요한 것 | 약 0.5 GB | 토크나이저 실제 파일, 쓰지 않는 DiT 는 빈 자리표시 |
| LIBERO 장면 | `/root/LIBERO/libero/libero` + `/root/.libero/config.yaml` | <SERVER_HOST> `~/LIBERO/openpi/third_party/libero/libero/libero` | 419 MB | 시뮬 Panda 변환기 시작 |
| 좌표 기준 | `<USER_PATH>/UROP/Mirobot_data/W10/L01_red` (review.mp4 제외) | <SERVER_HOST> 같은 경로 | 109 MB | `reference.jsonl` sha256 `c6e1b9f3…`, `color_profile.json` `9b6f0dc9…` 양쪽 같음 |
| W11 데이터 설정 | `<USER_PATH>/UROP/data/hdf5_w11/` (통계 · T5 · 외부 색 보정 · build_summary) + `MIROBOT_T1_red_*.hdf5` 하나 | <SERVER_HOST> 같은 경로 | T1 약 100 MB | 오프라인 확인에 T1 사용 |
| Windows 브리지 | 이 저장소 + `docs/W9/.venv` (Python 3.12) | 이미 있던 것 | | 두 카메라 · COM 확인 |

옮긴 방법은 모두 `ssh <SERVER_HOST> 'tar cf - …' | wsl -d Ubuntu -- tar xf - -C …` (노트북 `~/.ssh/config` 의 `<SERVER_HOST>`). 속도 약 6 MB/s.

## 1. 체크포인트

- W11 학습 출력: <SERVER_HOST> `outputs/cosmos_policy/w9_mirobot/w11_t01_t30_two_view_{b16,b32}_3000/checkpoints/iter_00000{1,2,3}000`. 쓰는 것은 `iter_000003000`. 폴더(DCP, optim 포함)는 b16 15 GB, b32 11 GB 라 그대로 옮기지 않았다.
- <SERVER_HOST> 에서 CPU 로 모델 가중치만 합쳤다: `server.policy_runtime.consolidate_checkpoint` (실행 코드가 쓰는 것과 같은 함수, `CUDA_VISIBLE_DEVICES=""`). b16 33.6 s, b32 98.2 s. 결과 `iter_000003000/model_consolidated.pt` 는 <SERVER_HOST> 에도 남아 있다 (다음에 <SERVER_HOST> 실행이 다시 합치지 않는다).
- b16 폴더에 이전에 누가 하다 만 `.model_consolidated_8ulu_jo0.pt` (11/13 15:32, 같은 크기) 가 있었다. 돌던 프로세스는 없었다. 지우지 않고 그대로 뒀다.
- 옮긴 뒤 양쪽 sha256 이 같다 (위 표).

## 2. Python 환경 (`/root/cosmos-venv`)

<SERVER_HOST> `.venv` 와 같게: Python 3.10, `uv sync --frozen --extra cu128 --no-install-project` (<SERVER_HOST> 의 `pyproject.toml` · `uv.lock` 를 `/root/envbuild` 에 받아서). 그 뒤 `uv pip install --no-deps -e <USER_PATH>/UROP/cosmos-policy`.

| 패키지 | <SERVER_HOST> | 노트북 |
| --- | --- | --- |
| torch | 2.7.0+cu128 | 2.7.0+cu128, `cuda.is_available()` True, capability (12, 0) |
| flash-attn | 2.7.3 | 2.7.3 (`cosmos-dependencies` cu128_torch27 휠). RTX 50 계열(sm_120)에서 `flash_attn_func` 실행 확인 |
| transformer-engine | 2.2+cu128.torch27 | 같음 |

잠금 파일에 없는데 <SERVER_HOST> `.venv` 에 따로 들어 있던 패키지는 <SERVER_HOST> site-packages 폴더를 그대로 복사했다 (같은 Python 3.10 x86_64). <SERVER_HOST> 의 `libero` · `robosuite` 폴더는 9/15 에 수정된 흔적이 있어 pip 로 새로 받지 않았다.

- 시뮬: `libero` 0.1.1, `robosuite` 1.4.0, `mujoco` 3.3.2 (+ `mujoco.libs`), `bddl` 1.0.1, `robomimic` 0.2.0, `gym` 0.26.2, `gymnasium` 1.2.2, `egl_probe`, `easydict`, `OpenGL`, `numba` 0.63.1, `llvmlite` 0.46.0
- 나머지 (두 site-packages 를 `comm` 으로 비교해 빠진 것 전부): absl, cloudpickle, draccus, etils, farama_notifications, fastjsonschema, future/past/libfuturize/libpasteurize, glfw, grpc, importlib_resources, jupyter_core, jupytext, markdown, mdit_py_plugins, mergedeep, mypy_extensions, nbformat, pyyaml_include(yamlinclude), tensorboard(+data_server), tensorboardX, thop, toml, typing_inspect, werkzeug

실행 스크립트가 찾는 경로에 맞춰 링크: `<USER_PATH>/UROP/cosmos-policy/.venv → /root/cosmos-venv`, `<USER_PATH>/UROP/urop → /root/cosmos-venv` (<SERVER_HOST> 의 `urop/` 가벼운 환경 대신 같은 환경을 쓴다).

`CUDA_HOME` 문제: transformer-engine 가 import 때 `libnvrtc` 를 `CUDA_HOME` → `ldconfig` 순으로 찾는다. WSL 에 시스템 CUDA 가 없어 실패해서 `CUDA_HOME=/root/cosmos-venv/lib/python3.10/site-packages/nvidia/cuda_nvrtc` (pip 의 nvrtc)로 정하고 `local_run/env.sh` 에 넣었다.

## 3. HF 캐시 (`/root/hf/hub`, `HF_HUB_CACHE`)

<SERVER_HOST> `cosmos-policy/models/hub` (74 GB) 중:

| 모델 | 옮긴 것 | 이유 |
| --- | --- | --- |
| `nvidia/Cosmos-Predict2-2B-Video2World` | `tokenizer/tokenizer.pth` (508 MB) 실제 파일. `model-480p-16fps.pt` (3.9 GB) 는 0바이트 자리표시 | 토크나이저(VAE)는 실행에 쓴다. DiT 가중치는 쓰지 않는다 (아래) |
| `nvidia/Cosmos-Policy-ALOHA-Predict2-2B` | `.pt` (3.9 GB) 0바이트 자리표시, 나머지 작은 파일 | 쓰지 않는다 |
| `nvidia/Cosmos-Policy-LIBERO-Predict2-2B` | 작은 파일 (통계 · T5 · config). `.pt` 는 안 옮김 | 쓰지 않는다 (W11 은 `data/hdf5_w11` 의 통계 · T5) |
| t5-11b (43 GB), Phi 계열 | 안 옮김 | T5 임베딩은 미리 계산된 `t5_embeddings.pkl` |

자리표시가 필요한 이유: `cosmos_policy/config/experiment/cosmos_policy_experiment_configs.py:148` 등이 설정을 불러오는 순간 `hf://…/model-480p-16fps.pt`, `hf://…/Cosmos-Policy-ALOHA-Predict2-2B.pt` 의 경로를 HF 캐시에서 찾는다 (오프라인이면 파일이 없을 때 실패). 실제 가중치는 `skip_load_model` 로 건너뛰고 학습한 `.pt` 를 strict 키 검사로 넣는다 (`Loaded trained policy: 687 keys, no missing net.* or unexpected keys`). 어디선가 자리표시 파일을 실제로 읽으면 빈 파일이라 바로 오류가 난다. 틀린 가중치로 조용히 돌 일은 없다.

## 4. LIBERO 장면과 설정

실물 실행은 시뮬 Panda 를 루프 안에서 같이 돌려 action 을 로봇 자세로 바꾼다 (`server/follow_translator.py` → `docs/W9/d405/action_labels.py`). 그래서 robosuite · LIBERO 가 필요하다.

- <SERVER_HOST> `~/.libero/config.yaml` 이 가리키는 `~/LIBERO/openpi/third_party/libero/libero/libero` 중 assets · bddl_files · init_files 를 포함한 폴더(419 MB)를 `/root/LIBERO/libero/libero` 로. `datasets` (12 GB) 는 안 옮김
- `/root/.libero/config.yaml` 를 새 경로로 썼다 (없으면 LIBERO 가 import 때 `input()` 으로 물어 멈춘다)

## 5. 코드에서 바꾼 것

| 파일 | 바꾼 것 | 반영 |
| --- | --- | --- |
| `server/live_view.py` | 관측에 `external_rgb` 가 있으면 손목(왼쪽) · 외부 D405(오른쪽)를 같은 높이로 붙여 보여 준다 (1280×480), 아래에 `wrist` / `external` 표시. 없으면 예전과 같다 | 이 저장소(11/14 커밋)와 WSL `<USER_PATH>/UROP` 둘 다. <SERVER_HOST> 에는 안 넣었다 |

그 밖의 코드는 <SERVER_HOST> 그대로다. 실행 방식 차이는 스크립트(`local_run/`)로만 맞췄다:

- WSL 은 USB 를 못 보므로 기존 `--remote` 경로(Windows 브리지 + `PolicyClient("http://127.0.0.1:8891")`)를 쓴다. <SERVER_HOST> 는 SSH 역터널로 `127.0.0.1:8891` 을 만들었고, 노트북에서는 `fwd.py` 가 WSL `127.0.0.1:8891` → Windows `<WSL_IP>:8891` 로 넘긴다
- Windows 브리지는 `start_mirobot_windows.ps1` 대신 `local_run/start_bridge.ps1` (SSH 터널 · 꾸러미 설치 없이 브리지만, 영상 저장 없음, WSL 가상 랜 주소에만 열기)

## 6. 확인한 것

| 확인 | 결과 |
| --- | --- |
| Windows 브리지 | 손목 `262422272124` · 외부 `262422270733` 둘 다 열림, 센서 설정 학습 때와 같음 (노출 33000, WB 5200, …), 로봇 COM10 Idle |
| `run.sh b16 --check` | `Bridge, latest RGB, Cartesian state and preprocessing: OK`. 외부 사진 나이 0.078 s, HTTP 왕복 0.066 s |
| 오프라인 (`smoke.sh`) | b16 · b32 모두 키 687개 일치, 첫 추론 7.9–8.4 s, GPU 최고 7,794 MiB |
| 실시간 미리보기 b16 | 지금 사진으로 추론 · G-code 미리보기 정상 |
| 실물 b16 · b32 | [LOCAL_RUN.md](LOCAL_RUN.md) 6절. b32 자동 판정 성공 |
| 추론 시간 (실물, 첫 회 제외) | b16 평균 1.90 s, b32 평균 1.82 s. <SERVER_HOST> RTX 4090 기록 0.35 s 는 W10 손목 전용(25장)이라 W11(33장)과 바로 비교할 수 없다 |

## 7. 막혔던 것 (다시 할 때 참고)

| 증상 | 원인 | 처리 |
| --- | --- | --- |
| `uv sync` 뒤 TE import 실패 `ldconfig -p \| grep libnvrtc` | 시스템 CUDA 없음 | `CUDA_HOME` (2절) |
| Git Bash 에서 `wsl -- bash -c '… $PATH …'` 가 깨짐 | Git Bash 가 `$` 변수와 `/mnt/...` 경로를 먼저 바꿈 | 스크립트 파일로 만들고 PowerShell 에서 `wsl -d Ubuntu -- bash <파일>` 또는 `MSYS_NO_PATHCONV=1` |
| `Mirobot_data/W10/L01_red/reference.jsonl` 없음 | 실행 기준 좌표가 이 폴더를 읽음 (git 제외 폴더) | <SERVER_HOST> 에서 복사. 이 저장소 Windows 사본은 해시가 달라(줄바꿈 추정) 쓰지 않음 |
| `cannot find the requested files in the local cache` | 설정이 쓰지 않는 HF 가중치 경로를 확인 | 자리표시 (3절) |
| `No module named 'robosuite'` → `OpenGL` → `future` … | 잠금 파일에 없는 <SERVER_HOST> 수동 설치 패키지 | site-packages 비교 후 일괄 복사 (2절) |
| LIBERO `EOFError` (`input()`) | `~/.libero/config.yaml` 없음 | 4절 |
| tar 스트림 깨짐 (`This does not look like a tar archive`) | 원격 명령의 `du`/`ls` 출력이 tar 와 같은 stdout 에 섞임 | tar 앞뒤 출력은 stderr 로 |
| 브리지가 COM9 를 못 찾음 | 사용자가 USB 포트를 바꿔 COM10 이 됨 | `start_bridge.ps1` 이 CH340 을 자동으로 찾음 |

## 8. 남은 것

- W11 `--motion-scale` 오프라인 측정은 아직 안 했다. [실물 실행의 위치 배율 2배 대신 데이터로 재기](../../docs/W11/README.md#doc-motion-scale) 4절 `eval_offline` 은 W11 HDF5 90개가 필요한데 노트북에는 T1 하나뿐이다 (전부 약 8 GB). 실물로는 11/13에 정했다 ([TUNING.md](TUNING.md))
- `server/live_view.py` 변경은 11/14 커밋 `ad57c85d` 로 이 저장소에 넣었다. <SERVER_HOST> 저장소에 넣을지는 정하지 않았다
- 시행 기록 `W11_local/I1red`, `I2red` 는 WSL 안에만 있다. <SERVER_HOST> `Mirobot_data/W11` 로 옮길지, 번호를 어떻게 할지 정하지 않았다
- WSL 디스크는 약 26 GB 를 쓴다. `<USER_PATH>/UROP` 12 GB (코드 · 체크포인트 7.8 · 좌표 기준 · T1), `/root/cosmos-venv` 13 GB, LIBERO 0.4 GB, HF 0.5 GB. WSL 여유 955 GB 기준
