# W11 학습 — 유효 batch 16 · 32 비교, 각각 3,000 update, GPU 2개씩 동시에

> **절차** · 확인 2026-11-12 · 기준 `data/hdf5_w11` (T1–T30 90개, 두 카메라), `docs/W9/d405/train.py` `--master-port` 추가 이후
> 같은 데이터·같은 초기 가중치로 유효 batch 16 과 32 를 GPU 0·1번, 2·3번에서 동시에 학습하고, 같은 update 수(step)에서 비교하는 순서. 3 update 동시 시험은 통과(1-2), 3,000 update 학습은 11/11 17:53 에 시작해 둘 다 정상 종료했다(batch 16 11/12 02:43, batch 32 07:42). 결과: [training_batch16_32.md](training_batch16_32.md).

데이터 준비: [HDF5_CONVERT.md](HDF5_CONVERT.md). W10 학습 기록: [../W10/TRAINING_RESULT.md](../W10/TRAINING_RESULT.md).

## 0. 한눈에

| | batch 16 | batch 32 |
| --- | --- | --- |
| GPU | 0·1번 | 2·3번 |
| 명령 옵션 | `--gpus 2 --batch-size 1 --accum 8` | `--gpus 2 --batch-size 1 --accum 16` |
| 유효 batch | 2 × 1 × 8 = 16 | 2 × 1 × 16 = 32 |
| 통신 포트 | `--master-port 12341` | `--master-port 12342` |
| job 이름 | `w11_t01_t30_two_view_b16_3000` | `w11_t01_t30_two_view_b32_3000` |
| update 수 | 3,000 | 3,000 |
| 학습률 · warmup | 1e-5 · 처음 1,000 update | 같음 |
| 체크포인트 | 1,000 · 2,000 · 3,000 | 같음 |
| 데이터를 보는 횟수 (25,511칸) | 48,000 샘플, 약 1.9번 | 96,000 샘플, 약 3.8번 |

- **같은 것**: 데이터(`data/hdf5_w11`), 초기 가중치(NVIDIA `Cosmos-Policy-LIBERO-Predict2-2B.pt`), GPU 수(2개), 학습률·warmup, update 수, 체크포인트 간격. **다른 것은 `--accum` 하나뿐이다**
- 유효 batch = GPU 수 × GPU당 batch × accum. GPU당 batch 는 1 로 둔다
- 두 학습은 L 데이터(W10)와 관계없다 — 시작 가중치는 원본, 데이터는 T1–T30 뿐
- **GPU 네 장을 모두 쓴다** — 계획서 원칙은 "평소 2장, 4장은 협의"다. 협의가 안 되면 3-2 처럼 차례로 돌린다

## 1. 실행 전에 알아 둘 것

### 1-1. GPU 하나로는 안 된다 (11/11 시험)

처음 계획은 GPU 2번에 batch 16, 3번에 batch 32 를 하나씩 올리는 것이었다. 11/11 17:24–17:27 에 3 update 시험(`--gpus 1`, accum 16·32)을 동시에 돌렸더니 **둘 다 첫 update 의 optimizer 단계(`torch/optim/optimizer.py`)에서 `CUDA out of memory`** 로 멈췄다 — PyTorch 할당 22.5 GB, GPU 24 GB 중 남은 것 약 25 MB. 모델 불러오기·데이터 로더·`two_view` 설정은 통과했다. 체크포인트는 만들어지지 않았고 시험 출력은 지웠다.

GPU 하나에 모델 전체와 optimizer 상태가 올라가기 때문이다. GPU 2개면 둘로 나눠 든다(`model.config.fsdp_shard_size = --gpus`). accum 은 메모리와 관계없다 — 둘 다 같은 곳에서 멈췄다.

### 1-2. GPU 2개씩은 된다 (11/11 시험)

11/11 17:33–17:38 에 3절 명령을 `--steps 3`, 시험용 job 이름으로 **두 학습 동시에** 돌렸다. 둘 다 `Done with training.`, 체크포인트 저장(각 11 GB), 오류 없음. 시험 출력은 지웠다.

| | batch 16 (GPU 0·1, accum 8) | batch 32 (GPU 2·3, accum 16) |
| --- | --- | --- |
| GPU 최대 메모리 (0.5초마다 `nvidia-smi`) | 21.3 / 21.2 GB | 21.3 / 21.2 GB |
| GPU 최대 전력 (한도 450 W) | 222 / 252 W | 255 / 248 W |
| 준비 (모델·데이터 로더, 학습 시작까지) | 약 1분 40초 | 같음 |
| update 1 (처음, 준비 포함) | 137 초 | 148 초 |
| update 2 · 3 | 10.9 · 10.4 초 | 17.0 · 12.3 초 |
| 끝 체크포인트 저장 | 약 2분 | 약 2분 20초 |
| loss (update 1–3, 한 배치 값) | 0.45 · 0.75 · 0.50 | 0.75 · 0.58 · 0.48 |

- 메모리 여유는 GPU당 약 3 GB 다 (24 GB 중 21.3 GB). 다른 사람이 같은 GPU 에 무엇을 올리면 넘칠 수 있다
- 서버 RAM 최대 사용 85.6 GB / 125 GB (두 학습 합)
- 두 학습 모두 `Observation mode: two_view`

### 1-3. 시간 (시험 update 2·3 으로 어림)

update 두 개뿐이라 거칠다. 첫 몇 백 update 의 `iter_speed` 로 다시 계산한다.

| | update 당 | 3,000 update (+ 저장 3번 약 7분) |
| --- | --- | --- |
| batch 16 | 약 10.5 초 | 약 9시간 |
| batch 32 | 약 12–17 초 | 약 10–14시간 |

### 1-4. 디스크

체크포인트 하나 약 11 GB (W10 실측) × 3개 × 2 = **약 66 GB**. 11/11 남은 공간 419 GB (`/mnt/hdd`, 88% 사용).

### 1-5. 동시에 돌리기

통신 포트가 달라야 한다. 11/11 `train.py` 에 `--master-port` (기본 12341)를 더했다 — 예전에는 12341 로 고정이라 하나만 돌릴 수 있었다. 포트 두 개로 동시에 띄우는 것은 1-1 시험에서 확인했다(둘 다 학습 시작까지 감).

## 2. 실행 전 확인 (1분)

```bash
nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv   # 0–3 모두 비었는지
ls outputs/cosmos_policy/w9_mirobot/ | grep w11_t01_t30                  # 같은 job 이름 폴더가 없어야 한다
df -h /mnt/hdd | tail -1                                                 # 70 GB 이상 남았는지
```

## 3. 본 학습 — 3,000 update 씩 동시에 (tmux)

**tmux 안에서 돌려야 노트북을 꺼도 학습이 계속된다.** VS Code 터미널이나 일반 SSH 터미널에서 바로 돌리면 연결이 끊길 때 학습도 멈출 수 있다 (11/11 첫 시작이 VS Code 터미널이라 멈추고 tmux 로 다시 시작함).

설정(경로·GPU·accum·포트·job 이름)은 [train_batch.sh](train_batch.sh) 한 곳에 있다 — 창마다 변수를 다시 칠 필요가 없다 (11/11 첫 시도에서 `CKPT` 가 비어 `checkpoint is missing` 으로 멈춘 일이 있었다). 스크립트는 초기 가중치가 없거나 같은 job 폴더가 이미 있으면 시작하지 않는다.

```bash
cd <USER_PATH>/UROP
tmux new -d -s w11_b16 'bash docs/W11/train_batch.sh 16; exec bash'   # GPU 0,1 · accum 8  · 포트 12341
tmux new -d -s w11_b32 'bash docs/W11/train_batch.sh 32; exec bash'   # GPU 2,3 · accum 16 · 포트 12342
tmux ls                                                                 # w11_b16, w11_b32 가 보여야 한다
```

- `-d` 라 바로 뒤로 돌아간다. 화면을 보려면 `tmux attach -t w11_b16`, 나올 때는 **`Ctrl-b` 다음 `d`** (`Ctrl-C` 나 `exit` 는 학습을 멈춘다)
- 학습이 끝나도(또는 멈춰도) `exec bash` 때문에 tmux 세션이 남아 마지막 화면을 볼 수 있다. 다 보면 `tmux kill-session -t w11_b16`
- 노트북을 꺼도 되는 때: `tmux ls` 에 두 세션이 있고, 3-1 의 `Iteration 1:` 줄이 두 로그에 나온 뒤
- 출력: `outputs/cosmos_policy/w9_mirobot/<JOB>/checkpoints/iter_000001000`, `iter_000002000`, `iter_000003000`, `latest_checkpoint.txt`
- 로그: `outputs/cosmos_policy/w9_mirobot/<JOB>.log` (`<JOB>` = `w11_t01_t30_two_view_b16_3000`, `…_b32_3000`)
- 시험은 `STEPS=3` 을 앞에 붙인다: `tmux new -d -s w11_t16 'STEPS=3 bash docs/W11/train_batch.sh 16; exec bash'` (job 이름이 `…_b16_3` 이 되어 본 학습과 섞이지 않는다)
- **한쪽이 먼저 끝나거나 멈춰도 다른 쪽에 영향 없다.** 중간에 멈춘 job 을 같은 이름으로 이어 가는지는 확인하지 않았다 — 처음부터 하려면 그 job 폴더와 로그를 지우고 다시 시작한다

**멈추기** (둘 다):

```bash
tmux send-keys -t w11_b16 C-c; tmux send-keys -t w11_b32 C-c
```

### 3-1. 시작 직후 확인 (첫 5분)

```bash
# GPU 메모리·사용률·전력 (2초마다)
watch -n 2 nvidia-smi --query-gpu=index,memory.used,memory.total,utilization.gpu,power.draw --format=csv
# 두 로그에서 진행·오류
grep -a -E "Observation mode|Iteration [0-9]+:|iter_speed|out of memory|ChildFailedError" outputs/cosmos_policy/w9_mirobot/w11_t01_t30_two_view_b{16,32}_3000.log | tail
```

- 두 로그 모두 `Observation mode: two_view`
- `Iteration 1: … | Loss: …` 줄이 나오면 첫 optimizer 단계(1-1 에서 멈춘 곳)를 넘긴 것이다 — 시작 후 약 4분 (1-2 시험)
- `out of memory` 가 나오면 그 학습은 멈춘다 — 다른 쪽은 계속된다. 3-2 로 간다

### 3-2. 네 장을 못 쓰거나 GPU 2개에서도 메모리가 넘칠 때

- **네 장을 못 쓰면**: 같은 GPU 두 장(예: 2·3)으로 batch 16 을 먼저, 끝나면 batch 32 를 돌린다. 포트는 같아도 된다
- **GPU 2개에서도 넘치면**: 학습 설정(GPU 수·메모리 절약 옵션)을 다시 정해야 한다 — 그때 기록을 남기고 정한다

### 3-3. 끝나거나 멈추면 휴대폰 알림 받기 (Claude 모바일 앱)

[watch_training.sh](watch_training.sh) 가 두 학습을 1분마다 확인하다가, **하나라도 끝나거나(완료) 멈추면(kill·오류)** 한 줄을 출력하고 종료한다. 기다리는 동안은 아무것도 출력하지 않으므로, Claude 가 백그라운드로 돌리면 끝날 때만 깨어나 토큰을 쓴다 (정상이면 2–3번).

| 출력 | 뜻 |
| --- | --- |
| `DONE <job> \| … 마지막 체크포인트 iter_000003000 …` | `Done with training.` 이 있고 마지막 체크포인트가 3,000 |
| `FAILED <job> \| … 오류: …` | 프로세스가 없는데 완료 표시가 없다 — 메모리 부족·오류·외부 kill. 로그의 첫 오류와 마지막 체크포인트를 같이 적는다 |
| 마지막 줄 `STILL_RUNNING 32` / `ALL_FINISHED` | 아직 도는 batch / 모두 끝남 |

**Claude 를 서버 tmux 에서 띄워야 한다** — VS Code 터미널의 Claude 는 노트북을 끄면 같이 끊길 수 있다. Remote Control 은 알림·대화를 휴대폰으로 보내 줄 뿐, Claude 가 도는 곳을 바꾸지 않는다.

순서 (노트북을 끄기 전):

1. 서버 터미널에서 tmux 세션을 만들고 Claude 를 띄운다. 이 서버의 `claude` 는 계정을 고르라는 안내만 찍는 함수다 — **`claude-minsu`** 로 띄운다

   ```bash
   tmux new -s claude_watch            # 이미 있으면: tmux attach -t claude_watch
   cd <USER_PATH>/UROP && claude-minsu
   ```

2. Claude 화면(`❯` 입력칸)에서 `/remote-control` 을 입력해 모바일 앱과 연결한다
3. 같은 입력칸에 아래 문장을 붙여 넣는다. **bash 프롬프트(`$`)에 붙여 넣으면 안 된다** — 문장 안의 백틱이 명령으로 실행된다 (11/11 한 번 그렇게 되어 감시 스크립트가 bash 를 붙잡고 있었다)

   > `bash docs/W11/watch_training.sh` 를 백그라운드로 돌려. 끝나면 출력 줄마다 모바일 알림을 보내고, 마지막 줄이 `STILL_RUNNING <batch>` 면 `bash docs/W11/watch_training.sh <batch>` 로 다시 돌려. `ALL_FINISHED` 면 멈춰. 주기적으로 깨우지는 마.

4. Claude 가 감시를 시작했다고 답하면 `Ctrl-b` → `d` 로 나온다
5. 확인: `tmux ls` 에 `claude_watch`, `w11_b16`, `w11_b32` 가 있고, `pgrep -af watch_training` 에 감시 스크립트가 보이면 노트북을 꺼도 된다
6. VS Code 터미널의 Claude 에서도 같은 감시를 돌렸다면 그쪽은 멈춘다 (알림이 두 번 오지 않게)

시험: `STEPS=7 bash docs/W11/watch_training.sh 16` 은 없는 job 이라 바로 `FAILED … 로그가 없다` 를 출력한다 (11/11 확인). 실행 중일 때는 출력 없이 기다린다 (11/11 확인).

## 4. 스텝별 비교

비교는 **같은 update 수(step)** 에서 한다. 두 학습은 step 하나에서 보는 샘플 수가 2배 다르므로, 표에 샘플 수도 같이 적어 "같은 샘플 수" 비교도 할 수 있게 한다 — batch 16 의 2,000 step(32,000 샘플)과 batch 32 의 1,000 step(32,000 샘플)이 같은 샘플 수다.

| step | batch 16 샘플 (데이터 몇 번) | batch 32 샘플 (데이터 몇 번) | 학습률 |
| --- | --- | --- | --- |
| 1,000 | 16,000 (0.6) | 32,000 (1.3) | warmup 막 끝남, 1e-5 |
| 2,000 | 32,000 (1.3) | 64,000 (2.5) | 1e-5 |
| 3,000 | 48,000 (1.9) | 96,000 (3.8) | 1e-5 |

### 4-1. loss — 학습 중에도 볼 수 있다

5 update 마다 한 배치의 loss 가 찍힌다. 한 배치 값이라 들쭉날쭉하므로 **100 update 평균**으로 두 학습을 나란히 본다.

```bash
cd <USER_PATH>/UROP
python3 - <<'EOF'
import re, collections
L = 'outputs/cosmos_policy/w9_mirobot/w11_t01_t30_two_view_b{}_3000.log'
pat = re.compile(r'(\d+) : iter_speed ([0-9.]+) seconds per iteration \| Loss: ([0-9.]+)')
avg = {}
for b in (16, 32):
    g = collections.defaultdict(list)
    try:
        for it, sp, loss in pat.findall(open(L.format(b), errors='ignore').read()):
            g[(int(it) - 1) // 100 * 100 + 100].append(float(loss))
    except FileNotFoundError:
        pass
    avg[b] = {k: sum(v) / len(v) for k, v in g.items()}
print('step   b16 loss   b32 loss')
for s in sorted(set(avg[16]) | set(avg[32])):
    f = lambda b: f"{avg[b][s]:.4f}" if s in avg[b] else '   -  '
    print(f'{s:5d}   {f(16):>8}   {f(32):>8}')
EOF
```

- loss 는 성능이 아니다. 두 학습이 정상으로 내려가는지, 한쪽이 튀는지 보는 용도다
- 결과는 [data/](data/) 에 `loss_b16_b32.txt` 로 저장해 둔다 (명령 끝에 `> docs/W11/data/loss_b16_b32.txt`)

### 4-2. 체크포인트별 성능 — 아직 도구가 없다

체크포인트(1,000·2,000·3,000) 6개를 같은 조건으로 평가해야 batch 비교가 된다. 지금은 둘 다 막혀 있다 ([HDF5_CONVERT.md](HDF5_CONVERT.md) 7절):

- **오프라인 평가**(`tools/eval_offline.py`) — 손목 전용 설정이라 두 카메라 체크포인트를 못 읽는다. 또 90개를 모두 학습에 넣어 따로 떼어 둔 녹화가 없다 — 평가하면 "학습 데이터를 따라 하는가"만 본다
- **실물 성공률** — 실행 도구가 외부 카메라를 받지 않는다

도구가 생기면 아래 표를 채운다. 체크포인트는 지우지 않고 둔다.

| job | batch | step | 샘플 | 색 | 오프라인 지표 | 실물 성공 | 언어 준수 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `w11_t01_t30_two_view_b16_3000` | 16 | 1,000 | 16,000 | red / green / blue | | | |
| 〃 | 16 | 2,000 | 32,000 | 〃 | | | |
| 〃 | 16 | 3,000 | 48,000 | 〃 | | | |
| `w11_t01_t30_two_view_b32_3000` | 32 | 1,000 | 32,000 | 〃 | | | |
| 〃 | 32 | 2,000 | 64,000 | 〃 | | | |
| 〃 | 32 | 3,000 | 96,000 | 〃 | | | |

## 5. 끝났는지 확인

W10 과 같은 기준 ([../W10/TRAINING_RESULT.md](../W10/TRAINING_RESULT.md) 1절):

```bash
for b in 16 32; do J=w11_t01_t30_two_view_b${b}_3000; L=outputs/cosmos_policy/w9_mirobot/$J.log
  echo "== $J"; grep -a -c "Done with training." $L
  grep -a -cE "out of memory|Traceback|ChildFailedError" $L
  cat outputs/cosmos_policy/w9_mirobot/$J/checkpoints/latest_checkpoint.txt; echo
  ls outputs/cosmos_policy/w9_mirobot/$J/checkpoints; done
```

`Done with training.` 1, 오류 0, `latest_checkpoint.txt` = `iter_000003000`, 체크포인트 폴더 3개면 끝난 것이다.

## 6. 정한 것

| 항목 | 정한 것 | 누가·언제 |
| --- | --- | --- |
| 비교 | 유효 batch 16 과 32, 각각 3,000 update | 사용자, 11/11 |
| GPU | 처음: batch 16 → GPU 2, batch 32 → GPU 3 (사용자). 11/11 시험에서 GPU 하나는 메모리 부족 → GPU 0·1 과 2·3 으로 바꿈 (Claude 제안, 네 장 사용은 협의 필요) | 11/11 |
| 비교 방법 | 같은 step(1,000·2,000·3,000)에서 비교 | 사용자, 11/11 |
| 학습률·warmup | 둘 다 1e-5 · 1,000 update (batch 에 맞춰 바꾸지 않음) | Claude 임의 판단 (기존 설정 유지), 11/11 |
| job 이름 · 포트 | `…_b16_3000`·12341, `…_b32_3000`·12342 | Claude 임의 판단, 11/11 |
