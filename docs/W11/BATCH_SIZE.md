# W11 batch 크기와 학습 시간

> **참조** · 확인 2026-11-12 · 기준 `w11_t01_t30_two_view_b{16,32}_3000` 로그 · `config.yaml`, `cosmos-policy/cosmos_policy/scripts/train.py`
> batch 를 키우면 학습이 빨라지는가. 이번 학습에서 GPU당 batch 가 1 인 근거, batch 와 시간의 관계, GPU 가 샘플 하나 안에서 이미 병렬로 계산한다는 것, 큰 batch 로 얻는 것, 보류한 시험.

batch 16 · 32 학습의 결과(시간 · loss · GPU)는 [training_batch16_32.md](training_batch16_32.md), 실행 순서는 [Trainingbatch.md](Trainingbatch.md) 에 있다. 여기에는 그 숫자를 어떻게 읽는지만 적는다.

## 1. 질문과 답

**질문 (11/12 사용자):** batch 가 커지면 한 번에 여러 케이스를 학습하니까 학습 시간이 줄어드는가.

**답:** 이번 설정에서는 아니다. 유효 batch 를 2배로 하면 update 한 번 시간도 거의 2배다. 같은 수의 샘플을 보는 데 드는 시간은 batch 와 상관없이 같다. 이번 학습은 GPU당 batch 가 1 이라서, 유효 batch 를 키우면 샘플을 동시에 계산하는 게 아니라 차례로 더 많이 계산한다 (2 · 3절).

## 2. GPU당 batch 는 1 이다

| 확인한 것 | 결과 | 근거 |
| --- | --- | --- |
| 우리 `train.py` 가 넘기는 값 | `dataloader_train.batch_size=1`, `trainer.grad_accum_iter=<accum>` | [../W9/d405/train.py](../W9/d405/train.py) 63–64줄 |
| Cosmos 가 DataLoader 를 만드는 곳 | GPU(프로세스)마다 DataLoader 를 하나씩 만들고 `dataloader_train.batch_size` 만 읽는다 | `cosmos-policy/cosmos_policy/scripts/train.py` 63–81줄 |
| `config.yaml` 의 `batch_size: '12'` | 기본 설정(`data_train: mock`)에서 넘어온 `dataloaders.image_data` 항목이다. 위 코드가 읽지 않는다 | 같은 곳 |
| GPU 2장이 서로 다른 샘플을 보는가 | 본다. `context_parallel_size: 1`, `tensor_model_parallel_size: 1` 이고 샘플은 `DistributedSampler` 가 나눠 준다. FSDP(`fsdp_shard_size: 2`)는 가중치와 optimizer 상태만 나눠 든다 | `config.yaml` |
| 원본 LIBERO 학습 | GPU당 batch 30 | `cosmos_policy_experiment_configs.py` 172줄 |

그래서 유효 batch = GPU 수 × GPU당 batch × accum 이다. batch 16 = 2 × 1 × 8, batch 32 = 2 × 1 × 16.

## 3. batch 와 학습 시간

accum 은 샘플을 하나씩 계산해 gradient 를 더해 두었다가, accum 번이 차면 가중치를 한 번 고친다(update 1). 샘플을 동시에 계산하지 않는다. 그래서 accum 이 2배면 update 한 번 시간도 2배다.

로그의 `iter_speed`([training_batch16_32.md](training_batch16_32.md) 2절)를 accum 으로 나누면, accum 한 번(GPU 2장이 샘플 하나씩)의 시간은 batch 와 상관없이 같다.

| | update 한 번 | ÷ accum | accum 한 번 |
| --- | --- | --- | --- |
| batch 16 (두 학습이 같이 돌 때) | 10.50 초 | ÷ 8 | 1.31 초 |
| batch 32 (두 학습이 같이 돌 때) | 20.39 초 | ÷ 16 | 1.27 초 |
| batch 32 (batch 16 이 끝난 뒤 혼자) | 12.30 초 | ÷ 16 | 0.77 초 |

- 같이 돌 때 둘 다 느렸던 것은 두 학습이 GPU 밖의 무엇(CPU, 데이터 로더, 디스크 중 하나)을 나눠 썼기 때문으로 보인다 (추측)
- 3,000 update 로 맞추면 batch 32 는 샘플을 2배 (96,000 대 48,000) 보므로 시간도 2배다. 같은 샘플 수로 맞추면 시간이 같다
- 처음부터 하나씩 혼자 돌렸다면 batch 32 는 약 10시간 15분 (12.30 초 × 3,000), batch 16 은 약 5시간 (0.77 초 × 8 × 3,000) 이다. batch 16 은 혼자 돈 적이 없어서 batch 32 의 혼자 속도를 그대로 썼다 (계산값, 저장 시간 빼고)

## 4. GPU 병렬은 샘플 하나 안에서 이미 일어난다

GPU 를 쓰는 이유는 병렬 계산이 맞다 (11/12 사용자 질문). 다만 batch 1 이어도 GPU 는 병렬로 계산한다. 샘플 하나가 이미 큰 계산이기 때문이다.

- 샘플 하나: 사진 33장(`chunk_duration: 33`)을 영상 압축기(Wan2.1 VAE, 시간 4배 · 공간 8배 압축)가 9칸(`state_t: 9`)으로 줄인다. 칸 하나는 224 / 8 = 28 을 2 × 2 조각(`patch_spatial: 2`)으로 묶어 14 × 14 = 196 조각이다. 합해서 **1,764 토큰**
- 토큰마다 숫자 2,048 개(`model_channels`), 28층(`num_blocks`)
- GPU 는 1,764 × 2,048 행렬곱을 수천 개 코어로 한꺼번에 계산한다

비유하면 batch 1 은 문제 하나를 수천 명이 나눠 푸는 것이고, batch 를 키우는 것은 문제 여러 개를 동시에 푸는 것이다. 문제 하나로 일꾼이 거의 다 바쁘면 batch 를 키워도 샘플당 시간은 별로 줄지 않는다. 일꾼이 남을 때만 준다.

이번 학습에 남은 일꾼이 있었는가.

| | 여유 | 근거 |
| --- | --- | --- |
| 계산 | 조금 있었을 수 있다 (추측) | 사용률 89–98 % 는 GPU 가 일한 시간의 비율이지 코어를 다 썼다는 뜻이 아니다. 전력은 한도 450 W 중 평균 약 240 W ([training_batch16_32.md](training_batch16_32.md) 4절) |
| 메모리 | 없었다 | 24 GB 중 21.3 GB (nvidia-smi). PyTorch 가 실제로 쓴 최대값은 17.4 GiB (로그 `peak_gpu_mem_gb`) |

메모리 대부분은 샘플 계산이 아니라 모델 자체다.

- 파라미터 1,956,413,440 개 × 16 byte ≈ **29.1 GiB** (어림). 16 byte 는 bf16 가중치 2 + gradient 2 + fp32 master 가중치 4 + Adam 두 값 8 (`FusedAdam master_weights: True`)
- FSDP 로 GPU 2장에 나눠 장마다 약 14.6 GiB. 최대 17.4 GiB 에서 빼면 샘플 계산 몫은 3 GiB 안팎이다 (계산값)
- GPU 1장 시험([Trainingbatch.md](Trainingbatch.md) 1-1)이 첫 optimizer 단계에서 메모리 부족으로 멈춘 것도 이 29 GiB 가 24 GB 에 안 들어가서다. optimizer 상태(master 가중치 · Adam 값)는 첫 update 때 만들어진다

## 5. 큰 batch 로 얻는 것

시간이 아니라 **gradient 가 덜 흔들린다**는 것이다. update 한 번이 더 정확한 방향으로 간다. W11 결과([training_batch16_32.md](training_batch16_32.md) 3절)도 그렇다.

- 같은 update 수로 보면 batch 32 의 loss 가 낮다 (500–2,500 step). 데이터를 2배 더 봤기 때문이다
- 같은 샘플 수로 보면 거의 같다 — 32,000 샘플에서 0.0997 (batch 16, 2,000 step) 대 0.0958 (batch 32, 1,000 step)

loss 로 보면 이번에는 batch 32 가 시간 대비 이득이 없었다. 학습률을 batch 에 맞춰 키우지 않고 둘 다 1e-5 로 둔 것도 이유일 수 있다 (추측). 보통 batch 를 키우면 학습률도 같이 키운다. 어느 쪽이 실제로 잘 집는지는 평가를 해야 안다 ([training_batch16_32.md](training_batch16_32.md) 6절).

## 6. 보류한 것

| 항목 | 내용 | 정한 것 |
| --- | --- | --- |
| GPU당 batch 2 · accum 4 (유효 batch 16 그대로) | GPU 안의 병렬을 더 써서 샘플당 시간이 줄 수 있다. GPU 2장이 가중치를 주고받는 통신도 샘플 2개가 나눠 쓴다 (둘 다 추측). 메모리는 어림 23 GiB 안팎이라 들어갈지 아슬아슬하다 | **하지 않는다 — 지금 연구 범위 밖** (사용자, 11/12). 다시 하려면 3 update 시험부터 |
