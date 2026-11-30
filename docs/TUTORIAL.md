# 학습 · 평가 튜토리얼

> **절차** · 확인 2026-11-25 · 기준 `scripts/train.sh`, `scripts/eval.sh`, Hugging Face `MinsuKim-AI/mirobot-vla-training-data` · `MinsuKim-AI/mirobot-vla-models`
> GPU 서버에서 Hugging Face 의 학습 데이터를 받아 Cosmos Policy 를 파인튜닝하고, 로봇 없이 확인한 뒤 실물 Mirobot 에서 한 회씩 평가하는 순서.

1. [전체 흐름](#1-전체-흐름)
2. [설치](#2-설치)
3. [데이터 받기](#3-데이터-받기)
4. [학습](#4-학습)
5. [평가](#5-평가)
6. [막히면](#6-막히면)

## 1. 전체 흐름

| 단계 | 어디서 | 명령 | 걸리는 시간 |
| --- | --- | --- | --- |
| 설치 | GPU 서버 | 2절 | 처음 한 번 |
| 데이터 받기 | GPU 서버 | `hf download` 와 `tar` | 과제마다 한 번, 6–12 GB |
| 학습 | GPU 서버 | `bash scripts/train.sh <데이터 폴더>` | RTX 4090 두 장에서 약 10시간 |
| 로봇 없이 확인 | GPU 서버 | `bash scripts/eval.sh offline ...` | 모델을 올리는 시간을 합쳐 몇 분 |
| 실물 평가 | GPU 서버 + 로봇 노트북 | `bash scripts/eval.sh robot ...` | 한 회에 집기는 4분 안팎, 놓기는 중앙값 6.5분 (가장 길게 20분) |

명령은 모두 이 저장소의 맨 위 폴더에서 친다. 학습과 추론은 GPU 서버(Linux)가 하고, 로봇과 카메라는 Windows 로봇 노트북에 꽂혀 있다. 실물 평가 때는 서버가 SSH 역터널로 노트북의 브리지(`127.0.0.1:8891`)에 붙어서 관측을 받고 명령을 보낸다.

## 2. 설치

GPU 서버에서 한 번만 한다. Python 3.10, `uv`, NVIDIA 드라이버가 있어야 한다.

### 2-1. 저장소

문서에 딸린 사진 · 영상(Git LFS, 약 2 GB)은 학습과 평가에 쓰지 않으므로 받지 않아도 된다. 학습에 쓰는 통계 · T5 임베딩(`data/**/*.json`, `*.pkl`)은 일반 파일이라 그대로 받아진다.

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/williamjeon7/urop-mirobot-vla.git
cd mirobot-vla
```

### 2-2. Cosmos Policy 환경

학습과 추론은 NVIDIA Cosmos Policy 코드를 쓴다. 저장소 맨 위에 `cosmos-policy/` 로 받고, 이 프로젝트에서 검증한 커밋으로 맞춘다([외부 저장소](VENDORED.md)).

```bash
git clone https://github.com/NVlabs/cosmos-policy.git
git -C cosmos-policy checkout 18a2acc
(cd cosmos-policy && uv sync --extra cu128 --group libero --python 3.10)
```

### 2-3. 실행 환경 `urop/`

로봇 브리지와 통신하고 명령을 검증하는 가벼운 환경이다. 위에서 만든 Python 3.10 으로 만든다.

```bash
bash tools/setup_mirobot_local.sh
```

### 2-4. 출발 가중치와 영상 토크나이저

학습은 LIBERO 로 사전학습된 Cosmos Policy 가중치에서 시작하고, 학습과 추론 모두 Cosmos Predict2 의 영상 토크나이저를 쓴다. 토크나이저가 있는 `nvidia/Cosmos-Predict2-2B-Video2World` 는 잠긴 저장소라서, Hugging Face 웹에서 라이선스에 동의하고 로그인해야 받을 수 있다.

```bash
HF=cosmos-policy/.venv/bin/hf
$HF auth login
$HF download nvidia/Cosmos-Policy-LIBERO-Predict2-2B --local-dir cosmos-policy/models/Cosmos-Policy-LIBERO-Predict2-2B
$HF download nvidia/Cosmos-Predict2-2B-Video2World tokenizer/tokenizer.pth
```

LIBERO 가중치는 `cosmos-policy/models/` 아래에, 토크나이저는 Hugging Face 캐시(`~/.cache/huggingface/hub/`)에 들어간다. 스크립트는 실행 중에 아무것도 받지 않도록 `HF_HUB_OFFLINE=1` 로 돌기 때문에 여기서 미리 받아 둬야 한다.

## 3. 데이터 받기

학습 데이터는 Hugging Face 데이터 저장소에 tar 로 있다. 풀면 `data/<폴더>/mirobot_real/*.hdf5` 와 통계 · T5 임베딩 같은 작은 파일이 생긴다.

| 과제 | 시연 | 받을 파일 | 풀면 생기는 폴더 | 크기 |
| --- | --- | --- | --- | --- |
| 집기 | W11 배치 T1–T30 × 3색, 90개, 손목 + 외부 카메라 | `W11/hdf5_w11_full.tar` | `data/hdf5_w11/` | 8.5 GB |
| 집기 | W12 배치 T31–T51 × 3색, 63개 | `W12/hdf5_w12_full.tar` | `data/hdf5_w12/` | 6.4 GB |
| 놓기 | W12 배치 P1–P20 × 3색, 60개 | `W12/hdf5_w12_place_part1.tar`, `W12/hdf5_w12_place_part2.tar` | `data/hdf5_w12_place/` | 11.9 GB |

놓기 데이터를 예로 들면 이렇게 받는다. `--skip-old-files` 는 저장소에 이미 들어 있는 작은 파일을 tar 의 것으로 덮어쓰지 않게 한다.

```bash
$HF download MinsuKim-AI/mirobot-vla-training-data \
  W12/hdf5_w12_place_part1.tar W12/hdf5_w12_place_part2.tar --repo-type dataset --local-dir downloads
tar -xf downloads/W12/hdf5_w12_place_part1.tar -C data --skip-old-files
tar -xf downloads/W12/hdf5_w12_place_part2.tar -C data --skip-old-files
ls data/hdf5_w12_place/mirobot_real | wc -l    # 60
```

다 풀었으면 `downloads/` 는 지워도 된다. 시연 범위와 폴더 구성은 [데이터 카드](https://huggingface.co/datasets/MinsuKim-AI/mirobot-vla-training-data)에 있다.

지시문은 "pick up the {색} block on the table" 과 "put the {색} block in the center of the table" (빨강 · 초록 · 파랑) 이고, 그 T5 임베딩이 각 폴더의 `t5_embeddings.pkl` 에 이미 들어 있다. 다른 문장으로 학습하려면 T5-11B(약 45 GB)로 임베딩을 새로 만들어야 한다(`python -m docs.W9.d405.make_t5`).

## 4. 학습

오래 걸리므로 tmux 안에서 돌린다. 먼저 `PREP_ONLY=1` 로 준비만 확인한다. 데이터 로더 검사(GPU 를 쓰지 않음)와 학습 설정 풀어 보기까지 하고 멈춘다.

```bash
PREP_ONLY=1 GPUS=0,1 bash scripts/train.sh data/hdf5_w12_place
GPUS=0,1 bash scripts/train.sh data/hdf5_w12_place
```

기본 설정은 이 프로젝트의 W11 · W12 학습과 같다: GPU 두 장, GPU 당 batch 1, gradient accumulation 16(유효 batch 32), 학습률 1e-5, update 3,000. RTX 4090 두 장에서 약 10시간 걸렸다. GPU 번호, update 수, 출력 이름은 환경 변수로 바꾼다(`GPUS`, `STEPS`, `JOB` 등, `scripts/train.sh` 머리말).

이미 학습한 체크포인트에서 이어 배우려면 두 번째 인자로 그 `model_consolidated.pt` 를 준다. 가중치만 읽고 optimizer 와 학습 단계 수는 새로 시작한다. 예를 들어 집기를 먼저 배운 W11 모델에서 놓기를 배우려면:

```bash
$HF download MinsuKim-AI/mirobot-vla-models \
  W11/w11_t01_t30_two_view_b32_3000/iter_000003000/model_consolidated.pt --local-dir checkpoints
GPUS=0,1 JOB=place_from_w11 bash scripts/train.sh data/hdf5_w12_place \
  checkpoints/W11/w11_t01_t30_two_view_b32_3000/iter_000003000/model_consolidated.pt
```

### 학습 결과

1,000 update 마다 `outputs/cosmos_policy/w9_mirobot/<JOB>/checkpoints/iter_000001000/` 처럼 저장한다. 저장 한 번에 약 11 GB 이고, 그중 `model/`(가중치, 3.9 GB)만 추론에 쓴다. `optim/`(7.8 GB)은 학습을 이어서 돌릴 때만 필요하다. 학습 로그는 `outputs/cosmos_policy/w9_mirobot/<JOB>.log`, 검사 결과는 `outputs/reports/<JOB>/` 에 있다.

## 5. 평가

평가에는 체크포인트와 함께 그 체크포인트를 학습한 데이터 폴더가 필요하다. 정책은 그 폴더의 통계로 동작 값을 되돌리고, 그 폴더의 T5 임베딩으로 지시문을 읽는다. Hugging Face 모델 저장소의 체크포인트 가운데 실물에서 돌려 본 것과 그때 쓴 폴더는 다음과 같다.

| 체크포인트 (`MinsuKim-AI/mirobot-vla-models`) | `TASK` | 실물 평가 때 데이터 폴더 |
| --- | --- | --- |
| `W11/w11_t01_t30_two_view_b16_3000`, `W11/w11_t01_t30_two_view_b32_3000` | `pick` | `data/hdf5_w11` |
| `W12/place_t01_t20_b32_lr3e-5_3000` (1,000 · 2,000 · 3,000) | `place` | `data/place_opt_runtime` |
| `W12/w12_place_t01_t20_two_view_b32_3000` (2,000 · 3,000) | `place` | `data/hdf5_w12_place_seokhwan` |
| `W12/w12_from_w11b32_place60_b32_3000` (2,000 · 3,000) | `place` | `data/hdf5_w12_place_from_w11_seokhwan` |

놓기용 폴더 세 개는 저장소에 들어 있고 통계와 T5 임베딩이 같은 파일이다. 녹화 HDF5 는 `data/place_opt_runtime/mirobot_real` 이 `data/hdf5_w12_place` 를 가리키므로, 놓기 데이터를 받은 뒤에는 로봇 없이 확인할 때 이 폴더를 쓴다. W12 집기 체크포인트(`w12_from_w11b32_t01_t51_b32_3000` 등)는 실물에서 돌려 본 적이 없다.

### 5-1. 로봇 없이 확인

녹화된 장면 하나를 모델에 넣고, 예측한 동작이 G-code 로 어떻게 바뀌는지 본다. 로봇을 움직이지 않는다. GPU 하나를 쓴다.

```bash
GPU=0 TASK=place bash scripts/eval.sh offline \
  outputs/cosmos_policy/w9_mirobot/<JOB>/checkpoints/iter_000003000 data/place_opt_runtime red
```

체크포인트 자리에는 `model_consolidated.pt` 파일이나 학습 출력의 `iter_*` 폴더를 준다. 폴더를 주면 처음 한 번 `model_consolidated.pt` 로 바꿔 그 폴더에 둔다. 다섯 번째 인자로 장면을 고를 수 있다(예: `T5`, 기본은 `T1`).

### 5-2. 실물 평가

로봇이 움직인다. 시작하기 전에 로봇 노트북에서 브리지를 켜고 서버로 역터널을 연다. 창마다 무엇을 켜는지는 [Linux 실행 환경](SETUP_LINUX.md)에 있다. 블록은 사람이 매트에 놓는다. 놓기 과제의 놓을 자리는 매트 좌표 세로 25 cm, 가로 0 cm 다.

```bash
GPU=0 TASK=place bash scripts/eval.sh robot \
  outputs/cosmos_policy/w9_mirobot/<JOB>/checkpoints/iter_000003000 data/hdf5_w12_place_seokhwan red A1
```

마지막 인자(`A1`)는 기록용 이름표로, 실행에는 영향이 없다. 실행 설정은 W11 b32 집기와 W12 놓기 실물 평가 때와 같다: 추론 한 번에 16동작, denoising 3, 위치 배율 2, 한 동작 최대 24 mm. 시작 전에 브리지가 응답하는지, 관측을 주고받는 데 3초보다 오래 걸리지 않는지 확인하고, 아니면 로봇을 움직이지 않고 멈춘다.

한 회가 끝나면 로봇은 위로 올라간 뒤 초기 자세로 돌아간다. 시행 기록은 `outputs/eval/<TASK>/I<번호><색>/` 에, 한 줄 요약은 `outputs/eval/<TASK>/runs.tsv` 에 쌓인다. 손목 · 외부 영상은 노트북에 남는다(`VIDEO_DOWNLOAD=1` 이면 시행 폴더로 받아 온다).

#### 성공 판정

집기는 지시한 색의 블록을 한 번에 쥐고 들어 올리면 성공이다. 놓기는 그 블록을 놓을 자리에서 3 cm 안에 내려놓으면 성공이고, 사람이 매트 눈금으로 본다. 이 프로젝트의 집기 평가는 블록 배치 15개 × 3색, 45회였다([W11 집기 평가](../Mirobot_data/W11/EVAL_BASELINE.md)).

#### 도중에 멈출 때

`Ctrl-c` 로 끊으면 로봇이 그 자리에 선다. 다음 회 전에 초기 자세로 되돌리고 그리퍼를 연다.

```bash
bash docs/W12/place_return.sh
```

## 6. 막히면

| 증상 | 원인과 할 일 |
| --- | --- |
| `영상 토크나이저가 Hugging Face 캐시에 없다` | 2절의 `tokenizer/tokenizer.pth` 를 받지 않았다. Predict2 저장소의 라이선스 동의와 `hf auth login` 이 먼저다 |
| `HDF5 가 없다` | 3절의 tar 를 `data/` 아래에 풀지 않았거나 다른 폴더에 풀었다 |
| 로더 검사 실패 | `outputs/reports/<JOB>/loader_validation.json` 에 이유가 있다. 통계 · T5 파일이 데이터 폴더에 있는지 본다 |
| 학습이 시작하자마자 포트 오류 | 다른 학습이 같은 포트를 쓰고 있다. `PORT=12342` 처럼 바꾼다 |
| `브리지 응답이 없거나 fault 상태다` | 노트북 브리지가 꺼졌거나 역터널이 끊겼다. 비상 정지 뒤라면 노트북에서 브리지를 다시 켠다 |
| 실물 평가가 첫 동작 전에 `stale` 로 멈춤 | 서버와 노트북 사이 전송이 느리다. `MAX_RTT_S`, `RETRY_BUDGET_S` 를 늘리거나 망이 나아진 뒤 다시 한다 |
