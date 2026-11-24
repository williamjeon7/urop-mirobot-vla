# Cosmos Policy LIBERO 모델의 GPU 학습 — 환경과 데이터셋

> **기록** · 확인 2026-11-09 · 기준 `nvidia/Cosmos-Policy-LIBERO-Predict2-2B`, `w10_mirobot_l01_l30_follow_4000` 학습 설정·로그
> 실물 실험([ExperimentResult.md](ExperimentResult.md))에 쓴 모델이 어떤 GPU 환경에서, 어떤 데이터셋으로 학습됐는지 정리한다.

## 1. 요약

실험에 쓴 모델은 두 단계로 학습됐다.

| 단계 | 누가 | 출발 가중치 | 데이터 | GPU | 학습량 |
| --- | --- | --- | --- | --- | --- |
| 1. LIBERO 사전학습 | NVIDIA (공개 체크포인트) | Cosmos-Predict2-2B 영상 모델 | LIBERO 시뮬레이션 4개 스위트, 시연 약 2,000개 (Franka Panda) | H100 80GB × 64 (8노드) | 40K gradient step, 약 48시간 |
| 2. Mirobot 파인튜닝 (W10) | 우리 (<SERVER_HOST> 서버) | 1단계 체크포인트 `Cosmos-Policy-LIBERO-Predict2-2B.pt` | Mirobot 실물 시연 90개, 27,820 step | RTX 4090 24GB × 2 | 4,000 update, 6시간 38분 |

1단계는 직접 학습하지 않고 공개 체크포인트를 받아 썼다. 1단계 내용은 Cosmos Policy 공식 문서(`cosmos-policy/docs/upstream/README.md`, `LIBERO.md`)에 적힌 값이다.

## 2. 1단계 — NVIDIA 의 LIBERO 사전학습

### 2.1. 모델

| 항목 | 내용 |
| --- | --- |
| 체크포인트 | [nvidia/Cosmos-Policy-LIBERO-Predict2-2B](https://huggingface.co/nvidia/Cosmos-Policy-LIBERO-Predict2-2B), 3.7 GB |
| 구조 | Cosmos-Predict2 2B 영상 생성 모델을 정책으로 파인튜닝한 것 ("Fine-Tuning Video Models for Visuomotor Control and Planning") |
| 함께 받는 파일 | `libero_t5_embeddings.pkl`(지시문 T5 임베딩), `libero_dataset_statistics.json`(action 정규화 통계) |
| 추론 설정 이름 | `cosmos_predict2_2b_480p_libero__inference_only` |

### 2.2. 데이터셋

| 항목 | 내용 |
| --- | --- |
| 이름 | `nvidia/LIBERO-Cosmos-Policy` (Hugging Face dataset, NVIDIA 가 수정한 LIBERO) |
| 구성 | LIBERO-Spatial, LIBERO-Object, LIBERO-Goal, LIBERO-10(Long) 네 스위트를 **한 번에 함께** 학습 |
| 규모 | 시연 약 2,000개 (공식 문서의 "LIBERO training (2000 demos)") |
| 환경 | LIBERO 시뮬레이션, Franka Panda 팔 |

이 서버에는 1단계 데이터셋을 받지 않았다(체크포인트만 있음).

### 2.3. GPU 환경과 학습 설정

| 항목 | 내용 |
| --- | --- |
| GPU | **H100 80GB × 64** (8노드 × 8개), gradient accumulation 없음 |
| 학습량·시간 | **40K gradient step, 약 48시간** |
| 마지막 action L1 loss | 약 0.012 (공식 권장: 약 0.010 까지) |
| 1노드 재현 방법 | H100 80GB × 8, 로컬 batch 30 × GPU 8 × gradient accumulation 8 = 유효 batch **1,920**, 30K step 이후 학습률 급감 |
| 논문 평가 환경 | Python 3.12.3(·3.10.18), PyTorch 2.7.0, H100 1개, seed 3개 평균 |

공식 문서는 학습한 GPU와 같은 종류로 추론해야 성능이 유지된다고 안내한다. 우리는 RTX 4090에서 2단계 학습과 추론을 모두 했다.

## 3. 2단계 — W10 Mirobot 파인튜닝

### 3.1. GPU 환경 (<SERVER_HOST> 서버)

| 항목 | 내용 |
| --- | --- |
| OS | Ubuntu 24.04.4 LTS, Linux 6.8.0-139 |
| CPU·메모리 | 32 스레드, 125 GB RAM |
| GPU | NVIDIA GeForce **RTX 4090 24GB × 4** 중 **2개 사용** (물리 2·3번) |
| 드라이버 | 580.173.02 |
| Python 가상환경 | `cosmos-policy/.venv`, Python 3.10.21 |
| PyTorch | 2.7.0+cu128 (CUDA 12.8, cuDNN 9.7.1) |
| transformers | 4.57.1 |
| Cosmos Policy 코드 | `cosmos-policy` 저장소 `18a2acc` (2026-01-22) |
| 분산 방식 | FSDP (shard 2), bfloat16 |

### 3.2. 데이터셋

| 항목 | 내용 |
| --- | --- |
| 원본 | 노트북 D405 손목 카메라로 녹화한 Mirobot 실물 시연, 11/04–11/05 ([HDF5_ALIGNMENT.md](HDF5_ALIGNMENT.md)) |
| 배치 | L01–L30 (30개 배치) × 빨강·초록·파랑 |
| 에피소드 | **90개** (색마다 30개) |
| timestep | **27,820** — red 9,244, green 9,323, blue 9,253 |
| 시간 간격 | 0.05초 (20 Hz)로 정렬 |
| 지시문 | `pick up the red/green/blue block on the table` 세 문장 |
| 형식 | LIBERO 형식 HDF5 90개 (`mirobot_real` 스위트), 4.2 GB |
| 입력 | 손목 RGB 224×224 (색 보정), proprio, 지시문 T5-XXL 임베딩 |
| action 라벨 | `follow` 방식 — 실물 자세를 가상 Panda 로 따라가게 하는 OSC_POSE action. 따라가기 오차 평균 3.1 mm, 최대 6.7 mm |
| 정규화 | action·proprio 정규화, 통계는 `dataset_statistics.json` |
| 증강 | 이미지 증강(강하게) 사용 |
| 위치 | `cosmos-policy/W10/datasets/real/mirobot_l01_l30/processed/` |

### 3.3. 학습 설정

| 항목 | 값 |
| --- | --- |
| job | `w10_mirobot_l01_l30_follow_4000` |
| 초기 가중치 | `Cosmos-Policy-LIBERO-Predict2-2B.pt` (빠진 키·남는 키·모양 불일치 없음) |
| batch | GPU당 1, gradient accumulation 8, **유효 batch 16** |
| 학습률 | 1e-5 |
| update 수 | **4,000** (1,000마다 저장) |
| 관측 설정 | `wrist_only`, `state_t=7`, 조건 프레임 3, `chunk_duration=25` |
| action chunk | 16 |
| 시작 / 끝 | 2026-11-05 13:58:39 / 20:36:58 KST (**6시간 38분**) |
| 마지막 배치 loss | 0.0549 |
| 체크포인트 | `iter_000001000`–`iter_000004000`, 각 약 10.9 GiB |

**update 란:** 모델 가중치를 한 번 고치는 것(optimizer update, NVIDIA 문서의 "gradient step")이다. GPU 2개가 샘플을 1개씩 보고 계산한 기울기를 8번 모은 뒤 가중치를 한 번 고치므로, update 1번에 샘플 16개를 본다. 4,000 update 면 샘플을 약 64,000번 본 것으로, 학습 데이터 27,820 step 을 평균 약 2.3바퀴 돈 셈이다. NVIDIA 1단계는 update 1번에 샘플 1,920개(1노드 재현 기준)를 보고 40,000번 고쳤다.

자세한 완료 근거와 로그는 [TRAINING_RESULT.md](TRAINING_RESULT.md), 학습 명령과 데이터 준비 순서는 [TRAINING.md](TRAINING.md)에 있다.

### 3.4. update 수에 따른 학습 loss

학습 로그(`w10_mirobot_l01_l30_follow_4000.log`)의 배치 loss 798개를 구간별로 묶었다. 배치마다 loss 가 크게 흔들리므로 구간 평균과 중앙값으로 본다.

| update 구간 | 본 샘플 수 (구간 끝 기준) | 평균 loss | 중앙값 |
| --- | --- | --- | --- |
| 1–249 | 4,000 | 2.09 | 1.59 |
| 250–499 | 8,000 | 0.215 | 0.192 |
| 500–999 | 16,000 | 0.157 | 0.142 |
| 1,000–1,499 | 24,000 | 0.150 | 0.123 |
| 1,500–1,999 | 32,000 | 0.113 | 0.106 |
| **2,000–2,499** | 40,000 | **0.114** | **0.102** |
| 2,500–2,999 | 48,000 | 0.092 | 0.082 |
| 3,000–3,499 | 56,000 | 0.090 | 0.077 |
| **3,500–4,000** | 64,000 | **0.092** | **0.082** |

- 처음 500 update 에서 loss 가 크게 줄고(2.09 → 약 0.2), 그 뒤로 천천히 줄다가 **약 2,500–3,000 update 부터는 거의 그대로**다.
- **2,000 update 로 끝내면** 샘플 32,000개(16 × 2,000, 학습 데이터 약 1.15바퀴)를 보고, loss 약 0.11 에서 멈춘다. 4,000 update 의 약 0.09 보다 덜 맞춘 상태다. 같은 설정이라면 2,000 update 가 학습 성능이 더 좋을 이유는 없다.
- **update 를 늘린다고 계속 좋아지지도 않는다.** 3,000 이후로는 loss 가 거의 줄지 않았다.
- **학습 loss 와 실물 성공률은 다르다.** 시연이 90개뿐이라 오래 학습하면 학습 데이터를 외워(과적합) 처음 보는 배치에서 오히려 나빠질 수 있다. 실물 성공률([ExperimentResult.md](ExperimentResult.md))은 지금까지 4,000 update 체크포인트로만 쟀다.
- 1,000·2,000·3,000 update 체크포인트도 저장돼 있다(`checkpoints/iter_000001000`–`iter_000003000`). 같은 배치로 체크포인트를 바꿔 가며 실물에서 돌리면(`--checkpoint`) update 수에 따른 실제 성능을 비교할 수 있다.

## 4. 두 단계 비교

| 항목 | 1단계 LIBERO (NVIDIA) | 2단계 Mirobot (우리) |
| --- | --- | --- |
| 로봇 | Franka Panda (시뮬레이션) | WLKATA Mirobot (실물) |
| 카메라 | 시뮬 카메라 | D405 손목 카메라만 |
| 시연 수 | 약 2,000 | 90 |
| 과제 | LIBERO 4개 스위트의 다양한 조작 | 지시한 색 블록 집기 1종 (3문장) |
| GPU | H100 80GB × 64 | RTX 4090 24GB × 2 |
| 유효 batch | 1,920 (1노드 재현 기준) | 16 |
| 학습량 | 40K step, 약 48시간 | 4,000 update, 6.6시간 |
| 출발점 | Cosmos-Predict2 2B 영상 모델 | 1단계 체크포인트 |

2단계의 시연 수는 1단계의 약 22분의 1, 유효 batch는 약 120분의 1이다. 2단계는 LIBERO 에서 배운 표현 위에 Mirobot 손목 영상과 동작을 짧게 맞춘 파인튜닝이다.
