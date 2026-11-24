# 팀원 B의 놓기(place) 학습 1 — 설정과 결과

> **기록** · 확인 2026-11-20 · 기준 `docs/W12/train_place.sh` (`5a76cfb3`), `docs/W9/d405/train.py` (`52dededb`), `cosmos-policy@18a2acc` `cosmos_policy/config/experiment/cosmos_policy_experiment_configs.py` `cosmos_predict2_2b_480p_libero`, 설정 검사 `data/hdf5_w12_place_team_b/training_config_validation.json`
> 팀원 B이 처음 돌린 학습이다. 놓기 녹화 60개로 LIBERO 가중치에서 W11 b32 와 같은 설정으로 학습했다. 무엇을 어떤 설정으로 돌렸는지, 학습이 어떻게 끝났는지, 실물 추론 결과를 이 문서에 모은다.

1. [한눈에](#1-한눈에)
2. [데이터](#2-데이터)
3. [학습 설정](#3-학습-설정)
4. [저장 위치](#4-저장-위치)
5. [실행 기록](#5-실행-기록)
6. [추론 결과](#6-추론-결과)

## 1. 한눈에

| 항목 | 값 |
| --- | --- |
| 과제 | 지시한 색 블록을 집어 매트 가운데(가로 0, 세로 25)에 놓기 |
| 데이터 | 놓기 녹화 60개 (배치 P1–P20 × 빨 · 초 · 파), 35,264칸, 손목 + 외부 카메라 |
| 시작 가중치 | Hugging Face `nvidia/Cosmos-Policy-LIBERO-Predict2-2B` |
| batch | 유효 32 (GPU 2장 × GPU당 1 × accum 16) |
| update | 3,000, 학습률 최대 1e-5 |
| GPU | <SERVER_HOST> 2, 3 (포트 12342) |
| job 이름 | `w12_place_t01_t20_two_view_b32_3000` |
| 시작 | 11/20 21:55 (`bash docs/W12/train_place.sh`, 사용자가 tmux 로) |

11/19 미팅에서 팀원 B과 팀원 A가 같은 60개로 각자 학습하고 추론하기로 했다([../meetings/2026-11-19.md](../meetings/2026-11-19.md)). 이 문서는 팀원 B 쪽이다. 팀원 A 학습은 따로 돌고(GPU 0, 1, `~/wac_cosmos/place_hp`) 결과도 따로 둔다.

시작 가중치는 사용자가 정했다(11/20). W11 b32 체크포인트와 W12 B 도 후보였는데 LIBERO 를 골랐다. 그래서 집기도 이 60개로 처음부터 배운다.

## 2. 데이터

| 항목 | 값 |
| --- | --- |
| 녹화 | 배치 P1–P20 을 색마다 한 번씩. 녹화 이름 T1–T20 은 배치 번호와 같다. 수집 분담과 다시 찍은 것은 [WORKLOG.md](WORKLOG.md) 13 |
| 색별 | 빨강 20개 11,691칸, 초록 20개 11,688칸, 파랑 20개 11,885칸 |
| 지시문 | "put the {red, green, blue} block in the center of the table" |
| 놓을 자리 | 매트 가로 0, 세로 25 (로봇 X 253.67, Y −5) |
| 카메라 | two_view (손목 + 외부), 256 × 256 |
| 변환 | 11/20 노트북에서 HDF5 로. 따라가기 오차 평균 3.37 mm, 최대 6.01 mm (`data/hdf5_w12_place/build_summary.json`) |
| 배치 표 | [../../Mirobot_data/W12/COLLECT_PLACE.md](../../Mirobot_data/W12/COLLECT_PLACE.md). P21–P30 은 찍지 않아 학습에 없다 |

녹화 한 개는 평균 588칸(29초)이다. HDF5 의 그리퍼 값으로 보면 60개 모두 한 번 닫고 한 번 연다. 닫기는 평균 228칸째, 열기는 511칸째이고, 연 뒤 76칸(3.8초)을 올라간 다음 녹화가 끝난다(로봇 없이 계산).

학습은 공용 데이터 폴더를 직접 쓰지 않고 팀원 B 폴더 `data/hdf5_w12_place_team_b/` 를 쓴다. 로더와 학습이 `--data-dir` 에 통계와 검사 결과를 쓰기 때문이다.

| 파일 | 어디서 | md5 |
| --- | --- | --- |
| `mirobot_real/*.hdf5` 60개 | 공용 `data/hdf5_w12_place/mirobot_real/` 로 링크 | |
| `t5_embeddings.pkl` | 공용 폴더에서 복사. 팀원 A가 11/20 18:24 CPU 로 원본 `CosmosT5TextEncoder` 를 돌려 만든 것 ([../../explain/학습과_추론.md](../../explain/학습과_추론.md) 6-2) | `1aa130b1…` |
| `dataset_statistics.json` | `data/hdf5_mix` 에서 복사. 공식 LIBERO 통계로 W11 과 같다 | `ffbd9e8e…` |
| `dataset_statistics_post_norm.json` | 로더 검사가 60개로 새로 계산 | 공용 폴더 것과 같다 (21:52 확인) |

로더 검사는 통과했다: two_view, `training_ready`, 60개, 35,264칸 (`loader_validation.json`).

## 3. 학습 설정

W11 b32(`docs/W11/train_batch.sh 32`)와 데이터, job 이름, 저장 위치만 다르다. 값 하나하나의 뜻은 [../../explain/학습과_추론.md](../../explain/학습과_추론.md) 8절에 풀어 두었다.

| 설정 | 값 | 어디서 정해지나 |
| --- | --- | --- |
| 시작 가중치 | `cosmos-policy/models/Cosmos-Policy-LIBERO-Predict2-2B/Cosmos-Policy-LIBERO-Predict2-2B.pt` (snapshot `cb689ec`, 3.9 GB) | `train_place.sh` |
| 이어 받는 것 | 가중치만. optimizer 상태와 학습 단계 수는 새로 (`load_training_state=False`, `load_ema_to_reg=False`) | `train.py` |
| 실험 틀 | `experiment=cosmos_predict2_2b_480p_libero` | `train.py` |
| GPU당 batch | 1 (`dataloader_train.batch_size=1`) | `train.py` |
| GPU | 2장, FSDP shard 2 | `train_place.sh` |
| accum | 16 (`trainer.grad_accum_iter=16`) | `train_place.sh` |
| 유효 batch | 32 | 2 × 1 × 16 |
| update | 3,000 (`trainer.max_iter=3000`). 96,000샘플이라 한 칸을 약 2.7번 본다 | `train_place.sh` |
| 학습률 | 최대 1e-5 (`optimizer.lr=1e-5`) | `train.py` |
| 학습률 스케줄 | 처음 1,000 update 동안 직선으로 올리고, 30,000 update 에 걸쳐 0.3배까지 직선으로 내린다. 3,000 에서 약 0.95배 | 원본 실험 설정 |
| 입력 | 손목 사진, 외부 사진, 로봇 상태. `state_t 9`, 조건 4칸, 영상 33장 | `train.py` two_view, 설정 검사로 확인 |
| 동작 묶음 | 한 번에 16칸 (`chunk_size=16`) | 원본 실험 설정 |
| 지시문 빼기 | 없음 (`dropout_rate=0.0`) | 원본 실험 설정 |
| 데이터 뽑기 | 시연만 (`demonstration_sampling_prob=1.0`, rollout 없음), 칸마다 같은 확률 | `train.py` |
| 정규화 | action · 로봇 상태를 2절의 통계로 | 원본 실험 설정 |
| 이미지 증강 | 원본 그대로 | 원본 실험 설정 |
| EMA | 끔 | 원본 실험 설정 |
| 저장 | 1,000 update 마다 | 원본 실험 설정 (`save_iter=1000`) |
| 그 밖 | 데이터 읽는 일꾼 2개, wandb 끔, 섞기 seed 0, 포트 12342 | `train.py`, `train_place.sh` |

실행한 명령:

```bash
tmux new -s place_train
cd <USER_PATH>/UROP
bash docs/W12/train_place.sh
```

스크립트는 0) 팀원 B 데이터 폴더, 1) T5(있으면 건너뜀), 2) 로더 검사, 3) 설정 풀기를 거친 뒤 4) 학습을 한다. 학습 단계가 실제로 부르는 것은 `docs/W9/d405/train.py --gpus 2 --batch-size 1 --accum 16 --steps 3000 --master-port 12342 --run` 이다.

## 4. 저장 위치

| 무엇 | 경로 |
| --- | --- |
| 데이터 (팀원 B) | `data/hdf5_w12_place_team_b/` |
| 학습 출력 | `outputs/팀원 B/cosmos_policy/w9_mirobot/w12_place_t01_t20_two_view_b32_3000/` |
| 학습 로그 | `outputs/팀원 B/cosmos_policy/w9_mirobot/w12_place_t01_t20_two_view_b32_3000.log` |
| 체크포인트 | 위 학습 출력의 `checkpoints/iter_000001000`, `iter_000002000`, `iter_000003000` |

`outputs/` 는 git 에 올리지 않는다.

## 5. 실행 기록

11/21 22:30 에 로그로 확인했다.

| 항목 | 값 |
| --- | --- |
| 학습 시작 (4단계) | 11/20 21:58:53 (로그 파일이 생긴 시각) |
| 끝 | 11/21 15:57:42 (3,000 체크포인트 저장). 3,000 update 를 모두 마쳤다 |
| 걸린 시간 | 약 18시간 (17시간 59분) |
| update 한 번 | 처음 몇 번은 약 14초였다. 전체로는 500 update 묶음 평균이 21.4–21.7초다. 저장하는 update 는 약 44초 |
| 같이 돈 학습 | GPU 0, 1 에서 팀원 A 학습이 거의 내내 돌았다 (`~/wac_cosmos/place_hp/hp.log`): `hp_b32_lr1e-5` 11/20 22:03–11/21 00:13, `hp_b16_lr3e-5` 00:19–01:03 (중단), `place_t01_t20_b32_lr3e-5_3000` 01:03–16:54. 21초대로 느려진 것은 이 때문으로 본다 |
| 가중치 읽기 | `_IncompatibleKeys(missing_keys=[], unexpected_keys=[], incorrect_shapes=[])`, 빠진 가중치 없음 |
| loss 흐름 | 500 update 묶음 평균 0.263 → 0.123 → 0.100 → 0.094 → 0.081 → 0.077. 3,000 번째 0.063 |
| 남은 체크포인트 | `iter_000001000`, `iter_000002000`, `iter_000003000`. 하나에 약 11 GB (가중치 3.7 + optimizer 7.3), 합 33 GB |
| 문제 | 없음 |

loss 는 학습 데이터에서 잰 값이라 실물 성공률을 말해 주지 않는다. 체크포인트는 6절의 실물 추론으로 고른다.

## 6. 추론 결과

실물 추론은 [PLACE_EVAL_2026-11-23.md](PLACE_EVAL_2026-11-23.md) 에 모은다. 이 모델(모델 1)과 W11 가중치에서 출발한 학습 2(모델 2)를 같은 조건 12가지에서 번갈아 돌린다. 노랑을 섞고 처음 배치는 2개다(사용자, 11/23). 실행은 `bash docs/W12/place_infer.sh 1 <색> <배치>` 이다.

성공 / 12회: (PLACE_EVAL_2026-11-23.md 4절)
