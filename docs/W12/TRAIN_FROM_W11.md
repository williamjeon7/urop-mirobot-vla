# W11 체크포인트에서 T31부터 이어 학습

> **실행법** · 확인 2026-11-18 · 기준 `docs/W9/d405/train.py`, `docs/W11/train_batch.sh`, `tools/build_real_dataset.py`, `tools/check_cosmos_dataset.py`, `tools/w9_training_smoke.py`, `cosmos-policy` `checkpointer/dcp.py` `keys_to_resume_during_load` · `utils/model_loader.py` `load_model_state_dict_from_checkpoint` · `datasets/libero_dataset.py` `_build_step_index_mapping`
> T1–T30 으로 학습한 W11 b32 가중치에서 시작해 W12 녹화로 더 학습한다. 데이터를 다르게 준 두 학습 A(T31–T51 만)와 B(T1–T51 섞기)를 11/18 저녁부터 동시에 돌린다.

1. [무엇을 하나](#1-무엇을-하나)
2. [A 와 B](#2-a-와-b)
3. [준비물](#3-준비물)
4. [이어 학습이 실제로 하는 일](#4-이어-학습이-실제로-하는-일)
5. [실행 순서](#5-실행-순서)
6. [update 수와 시간](#6-update-수와-시간)
7. [B 의 섞기 폴더 만들기](#7-b-의-섞기-폴더-만들기)
8. [정한 것과 확인 없이 정한 것](#8-정한-것과-확인-없이-정한-것)

## 1. 무엇을 하나

W11 모델은 T1–T30, 곧 손목 화면 안쪽 배치만 봤다. W12 에서는 케이블 경계선 왼쪽까지 넓힌 배치를 T31–T51 까지 모으고 수집을 끝냈다. LIBERO 가중치부터 다시 학습하지 않고, 집기를 이미 배운 W11 가중치에 새 배치를 더 가르친다 (사용자, 11/18).

출발 가중치는 `outputs/cosmos_policy/w9_mirobot/w11_t01_t30_two_view_b32_3000/checkpoints/iter_000003000/model_consolidated.pt` 이다. W11 b32 이고, 11/13 부터 평가에 써 온 모델이다.

새 데이터는 `data/hdf5_w12` 의 T31–T51 세 색 63개, 19,111칸이다(11/18 16:45 변환). 로봇 노트북 `C:\mirobot-vla\Mirobot_data\W12` 의 녹화 63개와 같다(11/18 18:14 확인). T38 부터는 녹화 폴더 번호와 계획 배치 번호가 다르다(3-1). 더 모으지 않으므로 이 63개가 W12 데이터 전부다.

## 2. A 와 B

이 문서에서 칸은 녹화를 0.05초 간격으로 자른 장면 한 장, 곧 HDF5 의 한 줄(timestep)이다. 칸 하나에는 그 순간의 손목 사진, 외부 사진, 로봇 상태(9개 값), 정답 동작(7개 값)이 들어 있다. 녹화 하나는 집기 한 번을 처음부터 끝까지 담아서 보통 14–16초, 280–300칸쯤 된다(T10 빨강은 315칸). 학습은 칸 단위로 뽑는다. 칸 하나를 뽑으면 그 순간의 사진과 상태를 보고 다음 16칸(0.8초)의 동작을 맞히는 샘플 하나가 된다.

| 데이터 | 녹화 수 | 칸 수 | 녹화당 평균 |
| --- | --- | --- | --- |
| T1–T30 | 90 | 25,511 | 283 |
| T31–T51 | 63 | 19,111 | 303 |

"한 칸을 약 5번 본다"도 같은 단위다. 3,000 update × batch 32 = 96,000샘플을 A 의 19,111칸으로 나누면 약 5.0 이다.

두 학습은 출발 가중치와 학습 설정이 같고, 학습 중에 보는 데이터만 다르다.

| | A | B |
| --- | --- | --- |
| 학습 중에 보는 데이터 | T31–T51 63개 (`data/hdf5_w12`) | T1–T51 153개 (`data/hdf5_w12_mix`) |
| 칸 수 | 19,111 | 44,622 (T1–T30 25,511 + T31–T51 19,111) |
| 3,000 update 동안 한 칸을 보는 횟수 | 약 5.0 | 약 2.2 |
| 출발 · batch · 학습률 · update | W11 b32 · 32 · 1e-5 · 3,000 | 같음 |
| GPU · tmux 세션 | 0,1 · `w12_A` | 2,3 · `w12_B` |
| job 이름 | `w12_from_w11b32_t31_t51_b32_3000` | `w12_from_w11b32_t01_t51_b32_3000` |

A 는 새 배치만 더 가르친다. W11 에서 배운 T1–T30 은 가중치에 남아 있지만, 이번 3,000 update 동안에는 한 번도 나오지 않는다. 새 데이터에 맞추는 사이 안쪽 배치 실력이 떨어질 수 있다(앞에서 배운 것을 잊는 현상).

B 는 T1–T30 을 다시 넣어 같이 가르친다. 안쪽 배치를 계속 보니 잊을 위험이 작다. 대신 칸이 많아져서 같은 3,000 update 에서 T31–T51 한 칸을 보는 횟수가 A 의 절반쯤이다.

### 2-1. B 는 어떻게 섞이나

두 데이터의 HDF5 를 한 폴더(`data/hdf5_w12_mix/mirobot_real/`, 링크만 걸었다)에 넣었을 뿐이다. 그러면 로더가 전체 44,622칸 중 아무 칸이나 같은 확률로 뽑기 때문에, 칸 수 비율대로 섞인다. 샘플의 약 57% 가 T1–T30 에서, 약 43% 가 T31–T51 에서 나온다.

| | 녹화 | 칸 | 뽑힐 비율 |
| --- | --- | --- | --- |
| T1–T30 (W11) | 90 | 25,511 | 약 57% |
| T31–T51 (W12) | 63 | 19,111 | 약 43% |

코드로 보면 이렇다.

- 로더(`LIBERODataset._build_step_index_mapping`)는 녹화마다 칸 하나에 번호 하나를 붙여 전체 44,622개의 번호를 만든다. 폴더 이름(`mirobot_real`)이 하나라서 묶음별로 맞추는 균형 뽑기는 걸리지 않는다
- 실패 · 성공 롤아웃 데이터가 없어서(`demonstration_sampling_prob 1.0`) 한 epoch 은 이 44,622개 번호 전부다(`calculate_epoch_structure`)
- 학습 설정의 `DistributedSampler(shuffle=True)` 가 번호를 무작위로 섞어 GPU 두 장에 나눠 준다. 그래서 한 batch 32 안의 T1–T30 · T31–T51 비율은 평균 57 : 43 이고, batch 마다 조금씩 다르다

세 색은 두 데이터 모두 같은 수다(W11 30개씩, W12 21개씩). 정규화 통계와 T5 임베딩도 W11 파일과 같다(7절 검사).

## 3. 준비물

11/18 18:00 에 확인했다.

| 필요한 것 | 위치 | 상태 |
| --- | --- | --- |
| A 데이터 | `data/hdf5_w12/mirobot_real/` | T31–T51 63개 (`build_summary.json` 의 `recordings` 와 `ready` 가 모두 63). 로더 검사 `passed`, `training_ready: True` |
| B 데이터 | `data/hdf5_w12_mix/mirobot_real/` | 153개 링크. 로더 검사 `passed`, `training_ready: True`, 44,622칸 (11/18 19:20, 7절) |
| 정규화 통계 | 각 폴더의 `dataset_statistics.json` | `data/hdf5_w11/` 것과 바이트까지 같다. 같아야 W11 모델과 실행 코드(`server/run_policy.py`)가 같은 범위로 동작을 풀어 쓴다 |
| T5 임베딩 | 각 폴더의 `t5_embeddings.pkl` | W11 과 같은 파일 (지시문 세 문장 그대로) |
| 출발 가중치 | 1절 경로 | 3.9 GB. DCP `model/` 을 `.pt` 하나로 합친 파일 |
| GPU | 4090 네 장 | 학습 하나에 두 장씩 |

### 3-1. 들어 있는 녹화 (노트북 `collect_wide_log.jsonl`)

| 녹화 폴더 (= HDF5 이름) | 계획 배치 (`collect_wide_layouts_rearrange.json`) | 놓은 방법 |
| --- | --- | --- |
| T31–T37 | T31–T37 | 자동 재배치 (T37 은 11/17 낮에 실패, 밤에 다시 함) |
| T38–T45 | T39–T46 | 자동 재배치 |
| T46–T49 | T48–T51 | 자동 재배치 |
| T50 | T38 | 사람이 놓음 (11/18 10:50, `-ManualPlace`) |
| T51 | T47 | 사람이 놓음 (11/18 10:54) |

- 계획 배치 T31–T51 21개가 모두 들어 있다. 폴더 번호는 녹화한 순서대로 붙어서, 건너뛴 배치 T38 · T47 을 나중에 찍으면서 번호가 밀렸다. `layout.json` 의 `layout_id` 도 폴더 번호를 따른다. 블록 위치는 녹화마다 손목 사진으로 잰 값이 `layout.json` 에 있어서 학습에는 상관없다
- 63개 모두 자동 검사 `GRASP HELD` 와 `LIGHTING OK` 를 통과했다(`layout.json` 의 `real_success_source`). 외부 카메라가 움직인 상태로 찍은 T31 빨강 · 초록과 놓친 T31 파랑 두 번은 `trash\W12` 로 빠져 있다
- W12 수집은 계획 배치 T51 까지로 끝낸다 (사용자, 11/18). 자동 수집은 11/18 01:06–01:13 에 T52 · T53 재배치가 로봇 도달 범위(X 133.7 mm 미만)에 걸려 3번씩 실패하고 멈췄다. 10:48 에 사람이 놓는 방식(`-ManualPlace`)으로 T38 · T47 을 찍었고, 마지막 기록은 10:58 "T52 를 사람이 놓기를 기다린다"이다. 18:14 에 예약 작업 `MirobotCollectW12` 는 `Ready` 로 돌고 있지 않았다

## 4. 이어 학습이 실제로 하는 일

`train.py --checkpoint <파일>.pt` 는 Cosmos 설정의 `checkpoint.load_path` 가 된다. `load_training_state=False` 라서 모델 가중치만 읽는다. LIBERO 가중치로 W11 을 학습할 때와 같은 경로다.

| | 이어 오는 것 | 새로 시작하는 것 |
| --- | --- | --- |
| 가중치 | W11 b32 의 `net.*` 전부 (EMA 는 이 실험 설정에서 꺼져 있다) | |
| optimizer (Adam 기억) | | 0 부터 |
| 학습률 | | 처음부터 다시. 1,000 update 동안 거의 0 에서 1e-5 로 올리고(warm-up), 그 뒤 아주 천천히 내린다. W11 과 같은 모양 |
| iteration 번호 | | 0 부터. 저장은 1,000 마다 (`iter_000001000` …) |

로그에 "Training from scratch" 가 찍히는데, optimizer 와 iteration 번호를 0 부터 시작한다는 뜻이다. 가중치는 W11 것을 쓴다.

주의할 점이 두 가지 있다.

- job 이름은 새로 짓는다. 같은 이름의 출력 폴더에 `checkpoints/latest_checkpoint.txt` 가 있으면 Cosmos 는 `--checkpoint` 를 무시하고 그 폴더에서 이어 간다(`keys_to_resume_during_load` 1번 분기). W11 job 이름(`w11_t01_t30_…`)을 다시 쓰면 안 된다
- 가중치가 정말 들어갔는지 확인한다. 로더가 `strict=False` 로 읽어서, 이름이나 모양이 안 맞는 가중치는 경고만 남기고 건너뛴다. 학습 로그에 `_IncompatibleKeys(missing_keys=[], unexpected_keys=[], incorrect_shapes=[])` 가 나오면 빠진 것이 없다(11/18 A 첫 실행에서 확인). 5-2 의 smoke 는 모델 가중치를 파일과 `torch.equal` 로 하나씩 맞대 본다

## 5. 실행 순서

모두 <SERVER_HOST> 의 저장소 맨 위(`<USER_PATH>/UROP`)에서 친다. 5-1, 5-2 에서 쓰는 공통 변수:

```bash
cd <USER_PATH>/UROP
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1          # 아무것도 받지 않는다
PY=cosmos-policy/.venv/bin/python
INIT=$PWD/outputs/cosmos_policy/w9_mirobot/w11_t01_t30_two_view_b32_3000/checkpoints/iter_000003000/model_consolidated.pt
DATA=data/hdf5_w12
JOB=w12_from_w11b32_t31_t51_b32_3000                    # T31–T51 · b32 · 3,000 update
```

### 5-1. 설정만 풀어 보기 (dryrun, 1분 안쪽)

```bash
CUDA_VISIBLE_DEVICES=2,3 $PY -m docs.W9.d405.train --cosmos-repo cosmos-policy \
    --data-dir $DATA --checkpoint "$INIT" --gpus 2 --batch-size 1 --accum 16 \
    --steps 3000 --job-name $JOB --dryrun
```

`$DATA/training_config_validation.json` 에서 `status: passed`, `observation_mode: two_view` 이고 `model_checkpoint` 가 `$INIT` 인지 본다.

11/18 A 의 결과는 `passed` 였다. `two_view`, `state_t 9`, `chunk_duration 33`, `fsdp_shard_size 2`, `max_iter 3000`, 데이터 63개 · 19,111칸 · 지시문 3개, `model_checkpoint` 는 W11 b32 `model_consolidated.pt` 였다. 실행 줄을 W11 b32 로그와 맞대 보면 다른 곳은 출발 가중치, 데이터 경로, job 이름, 포트뿐이다.

### 5-2. update 한 번 돌려 가중치 확인 (smoke, 수 분)

```bash
CUDA_VISIBLE_DEVICES=2,3 $PY -m docs.W9.d405.train --cosmos-repo cosmos-policy \
    --data-dir $DATA --checkpoint "$INIT" --gpus 2 --run --smoke
```

- `--smoke` 는 update 1 번, accum 1 로 바꾸고 job 이름도 `d405_libero_smoke_<무작위>` 로 따로 짓는다
- `$DATA/training_smoke.json` 이 `status: passed`, `pretrained_checkpoint_loaded: true` 이면 W11 가중치가 빠짐없이 들어간 것이다
- 11/18 에는 돌리지 않았다. 대신 4절의 로그 줄로 확인했다

### 5-3. 학습 (tmux, A · B 동시에)

| | 데이터 | GPU | 포트 | tmux 세션 | job 이름 |
| --- | --- | --- | --- | --- | --- |
| A | T31–T51 (`data/hdf5_w12`) | 0,1 | 12341 | `w12_A` | `w12_from_w11b32_t31_t51_b32_3000` |
| B | T1–T51 (`data/hdf5_w12_mix`, 7절) | 2,3 | 12342 | `w12_B` | `w12_from_w11b32_t01_t51_b32_3000` |

둘 다 출발은 W11 b32 이고 유효 batch 32 (GPU 2 × 1 × accum 16), 학습률 1e-5, 3,000 update 다. 같은 이름의 출력 폴더가 있으면 지우고 시작한다.

A 는 터미널에서 `tmux new -s w12_A` 로 세션을 열고, 그 안에 붙여 넣는다.

```bash
cd <USER_PATH>/UROP
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
JOB=w12_from_w11b32_t31_t51_b32_3000
OUT=outputs/cosmos_policy/w9_mirobot
INIT=$PWD/$OUT/w11_t01_t30_two_view_b32_3000/checkpoints/iter_000003000/model_consolidated.pt
mkdir -p $OUT
CUDA_VISIBLE_DEVICES=0,1 cosmos-policy/.venv/bin/python -m docs.W9.d405.train --cosmos-repo cosmos-policy \
    --data-dir data/hdf5_w12 --checkpoint "$INIT" --gpus 2 --batch-size 1 --accum 16 \
    --steps 3000 --master-port 12341 --job-name $JOB --run \
    2>&1 | tee $OUT/$JOB.log
```

B 는 7절로 `data/hdf5_w12_mix` 를 먼저 만든다. 그 뒤 `tmux new -s w12_B` 로 세션을 열고, 그 안에 붙여 넣는다. 섞기 폴더 없이 돌리면 `ValueError: No HDF5 found.` 로 바로 멈춘다(11/18 첫 시도).

```bash
cd <USER_PATH>/UROP
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
JOB=w12_from_w11b32_t01_t51_b32_3000
OUT=outputs/cosmos_policy/w9_mirobot
INIT=$PWD/$OUT/w11_t01_t30_two_view_b32_3000/checkpoints/iter_000003000/model_consolidated.pt
mkdir -p $OUT
CUDA_VISIBLE_DEVICES=2,3 cosmos-policy/.venv/bin/python -m docs.W9.d405.train --cosmos-repo cosmos-policy \
    --data-dir data/hdf5_w12_mix --checkpoint "$INIT" --gpus 2 --batch-size 1 --accum 16 \
    --steps 3000 --master-port 12342 --job-name $JOB --run \
    2>&1 | tee $OUT/$JOB.log
```

- 세션에서 나올 때는 `Ctrl-b d`. 학습은 서버에서 계속 돌아서 노트북을 꺼도 된다
- 다시 볼 때는 `tmux attach -t w12_A` (또는 `w12_B`). 진행은 로그의 `Iteration` 줄로 본다

#### 진행 보기

tmux 에 들어가지 않고 서버 아무 터미널에서 본다. 모두 읽기만 한다.

```bash
cd <USER_PATH>/UROP
O=outputs/cosmos_policy/w9_mirobot
A=w12_from_w11b32_t31_t51_b32_3000
B=w12_from_w11b32_t01_t51_b32_3000

# 지금 몇 번째 update 인지, 한 번에 몇 초인지, loss (5 update 마다 한 줄)
for j in $A $B; do echo "== $j"; tr '\r' '\n' < $O/$j.log | grep iter_speed | tail -1; done

# 로그를 계속 따라 보기 (Ctrl-c 로 나온다. 학습은 안 멈춘다)
tail -f $O/$A.log | grep --line-buffered -E "iter_speed|Traceback|Error"

# 아직 도는지
for j in $A $B; do pgrep -f "job-name $j" >/dev/null && echo "$j 실행 중" || echo "$j 멈춤"; done

# GPU (A 는 0,1, B 는 2,3)
nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader

# 저장된 체크포인트 (1,000 마다 하나)
ls $O/$A/checkpoints $O/$B/checkpoints
```

- `iter_speed` 줄의 맨 앞 숫자가 update 번호다. 3,000 이 되면 끝난다
- 끝난 뒤 `checkpoints` 에 `iter_000003000` 이 있으면 끝까지 간 것이다. 없는데 멈춤이면 로그 끝의 `Traceback` 을 본다

### 5-4. 결과

| 무엇 | 위치 |
| --- | --- |
| 체크포인트 | `outputs/cosmos_policy/w9_mirobot/$JOB/checkpoints/iter_000001000`, `…2000`, `…3000` |
| 로그 | `outputs/cosmos_policy/w9_mirobot/$JOB.log` |
| 실행용 파일 | 실행 때 `--checkpoint …/iter_000003000` 처럼 폴더를 주면 `server/policy_runtime.py` 가 처음 한 번 `model_consolidated.pt` 를 만든다 |

저장 하나가 약 11 GB(가중치 + optimizer, W11 b32 실측)라서 학습 하나에 약 33 GB, A · B 합해 약 66 GB 다. 11/18 디스크 여유는 310 GB 였다.

## 6. update 수와 시간

A · B 모두 W11 b32 와 똑같이 3,000 update 로 둔다. 1,000 · 2,000 · 3,000 체크포인트가 다 남으니, 오래 학습할수록 나빠지는지 평가로 고를 수 있다.

| 데이터 | 칸 수 | 3,000 update (b32) 에서 한 칸을 본 횟수 |
| --- | --- | --- |
| W11: T1–T30 | 25,511 | 약 3.8 |
| A: T31–T51 | 19,111 | 약 5.0 |
| B: T1–T51 | 44,622 | 약 2.2 |

시간은 칸 수와 상관없이 update 수로 정해진다. W11 b32 를 혼자 돌린 속도(update 한 번 12.3초, [../W11/BATCH_SIZE.md](../W11/BATCH_SIZE.md) 3절)로 어림하면 약 10시간이다. 11/18 A 는 update 한 번에 약 13.4초였다. W11 때 b16 과 b32 를 동시에 돌리자 b32 가 약 14시간(11/11 17:53 ~ 11/12 07:42) 걸렸으니, A · B 를 같이 돌리면 둘 다 13–14시간쯤으로 본다. GPU 네 장(`--gpus 4 --accum 8`, 유효 batch 32 그대로)으로 줄일 수 있는지는 재 본 적이 없다.

## 7. B 의 섞기 폴더 만들기

파일은 복사하지 않고 링크만 건다. 11/18 19:20 에 만들었다.

```bash
cd <USER_PATH>/UROP
MIX=data/hdf5_w12_mix
mkdir -p $MIX/mirobot_real
ln -s $PWD/data/hdf5_w11/mirobot_real/*.hdf5 $MIX/mirobot_real/
ln -s $PWD/data/hdf5_w12/mirobot_real/*.hdf5 $MIX/mirobot_real/
cp data/hdf5_w12/t5_embeddings.pkl $MIX/
CUDA_VISIBLE_DEVICES='' cosmos-policy/.venv/bin/python -m tools.check_cosmos_dataset --data-dir $MIX \
    --statistics data/hdf5_w11/dataset_statistics.json --t5 $MIX/t5_embeddings.pkl \
    --report $MIX/loader_validation.json
```

결과는 링크 153개, 로더 검사 `passed`, `training_ready: True`, 153개 · 44,622칸, 정규화 값 이상 없음이었다. `dataset_statistics.json` 은 W11 것과 같다. 검사 한 번에 몇 분 걸리고 RAM 을 약 6 GB 쓴다.

## 8. 정한 것과 확인 없이 정한 것

| 항목 | 값 | 누가 |
| --- | --- | --- |
| W11 체크포인트에서 이어 학습 | | 사용자 (11/18) |
| W12 수집 범위 | 계획 배치 T31–T51 에서 끝냄, T52–T72 는 모으지 않음 | 사용자 (11/18) |
| A · B 둘 다 돌림 | A 는 T31–T51 만, B 는 T1–T51 섞기 | 사용자 (11/18) |
| B 의 섞는 비율 | 따로 정하지 않음. 칸 수대로 약 57 : 43 (2-1) | 확인 없이 정함 |
| GPU | A 는 0,1, B 는 2,3, 동시에 | 사용자 (11/18) |
| batch | 유효 batch 32 만 (b16 은 돌리지 않음) | 사용자 (11/18) |
| 출발 가중치 b16 · b32 중 b32 | 평가에 써 온 모델이라 | 확인 없이 정함 |
| 학습률 · update 수 | 1e-5 · 3,000 (W11 과 같게) | 확인 없이 정함 |
| 학습 시작 | 사용자가 tmux 로 직접 시작 (11/18 저녁) | 사용자 (11/18) |
