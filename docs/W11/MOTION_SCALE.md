# 실물 실행의 위치 배율 — 2배 대신 데이터로 재기

> **계획** · 확인 2026-11-10 · 기준 `w10_mirobot_l01_l30_follow_4000/iter_000004000`
> 실물 실행에서 위치 action 을 키우는 배율(`--motion-scale`)을 데이터로 정한다. 측정 결과 칸은 아직 비어 있다.

## 1. 왜 바꾸나

- 11/08–11/09 실물 시행 15번은 `--motion-scale 2` 로 돌았다 ([../W10/DEPLOY_MIROBOT.md](../W10/DEPLOY_MIROBOT.md) 3-3절). 위치 action 3개를 2배로 키우고 ±1 로 자른다.
- **2는 근거를 재지 않고 정한 값이다.** 문서에 남은 것은 "이번 실물 실행에서는 한 동작에 약 2–3 mm 움직였다"는 관찰뿐이다.
- 배율이 맞지 않으면 블록 근처에서 너무 크게 움직인다. 11/08 I1 세 번은 블록 바로 앞에서 목표 Z 가 바닥 한계 아래로 내려가 멈췄다(`Target Z 55.5 mm below floor 66`). 이것이 배율 때문인지는 확인하지 않았다.
- 바로잡기 (11/10): 실물 실행은 이미 라벨 어긋남을 다루는 방법 B(시뮬 Panda 를 루프 안에서 같이 돌림, [../W10/POLICY_RUN.md](../W10/POLICY_RUN.md) 3절)로 돈다. 2배는 B 와 별개로 얹은 옵션이다. 이론상 B 에서는 모델이 라벨 크기대로 예측하면 배율 1 이 맞다.

## 2. 후보와 결정

| | 장점 | 단점 |
| --- | --- | --- |
| ① 지금처럼 2배 | 이미 돌고, 영상 확인 4/12 성공 | 근거 없음. 크게 움직이거나 한계에 걸릴 수 있음 |
| ② 배율을 데이터로 재서 정하기 | 재학습 없음. 로봇 없이 서버에서 잼 | 원인을 고치지 않고 크기만 맞춤. GPU 오프라인 평가 한 번 필요 |
| ③ 라벨을 실물 자세 차이로 다시 만들어 재학습 (POLICY_RUN 방법 C) | 16개를 이어도 어긋남 0, 실행 때 시뮬 불필요 | 라벨이 약 4배 작아져 학습이 될지 모름. 재학습 약 6시간 40분 |
| ④ 더 자주 다시 보기 (`--open-loop-steps` 16 → 4 등) | 잘못 가도 빨리 고침 | 추론이 늘어 시행이 더 길어짐 (지금 2–7분) |

**결정: ② (11/10 사용자).** ②의 결과로 모델이 왜 작게 움직이는지 알면 ③을 할 가치가 있는지 판단할 수 있다. ④는 ②와 함께 실물에서 비교할 수 있다.

## 3. 재는 방법

생각: 방법 B 에서는 라벨 action 을 변환기에 넣으면 실물 다음 자세가 나온다(라벨을 만든 계산을 거꾸로 하므로). 그래서 **예측 action 이 라벨보다 얼마나 작은지**가 곧 실물에서 필요한 배율이다.

1. 학습 HDF5 90개에서 16칸마다 관측(손목 영상·proprio·지시문)을 정책에 넣어 action 16개를 예측한다 (`tools/eval_offline.py`, 지금 있는 도구).
2. 같은 칸의 라벨 16개와 위치 3칸을 비교한다.
   - 묶음마다: 예측 이동 합 `p`, 라벨 이동 합 `l` (각 3차원)
   - 배율 `k = Σ(p·l) / Σ(p·p)` (라벨 ≈ k × 예측 이 되는 최소제곱 값), 축별 `k_x`·`k_y`·`k_z` 도 따로
   - 크기 비 `|l| / |p|` 의 중앙값, 방향 일치 `cos(p, l)` 의 중앙값
3. 구간별로 나눈다: 접근(닫기 전), 내리기, 들어 올리기. 구간마다 배율이 다르면 배율 하나로는 맞출 수 없다는 뜻이다.
4. 1,000·2,000·3,000·4,000 update 체크포인트를 비교한다 (선택).

해야 할 것 (다음 묶음):
- `eval_offline.py` 에 위 배율 계산과 구간 나누기를 넣는다. 지금은 예측과 라벨의 차이(mm)만 낸다.
- 기본 데이터 경로가 W9 (`data/hdf5_mix`) 라 W10 데이터 경로를 넘겨야 한다: `cosmos-policy/W10/datasets/real/mirobot_l01_l30/processed/` (정확한 HDF5·통계·T5 파일 이름은 도구를 고칠 때 확인).

해석할 때 주의: 90개를 모두 학습에 썼으므로 이것은 **학습 데이터에서 예측이 라벨 크기를 얼마나 재현하는지**다. 새 배치에서도 같은 배율이 맞는지는 실물 시행으로 확인한다.

## 4. 결과

| 체크포인트 | 묶음 수 | 배율 k | k_x / k_y / k_z | 크기 비 중앙값 | 방향 일치 중앙값 |
| --- | --- | --- | --- | --- | --- |
| iter 4000 | — | — | — | — | — |

—: 미측정.

## 5. 다음

- 배율이 2 근처면: 2를 근거와 함께 유지하고, 이 문서에 숫자를 남긴다.
- 배율이 2와 많이 다르면: 새 배율로 실물 시행 한 배치(세 색)를 해서 2배 결과와 비교한다. 결과에 따라 `DEPLOY_MIROBOT.md` 3-3절 실행 명령의 숫자를 바꾼다.
- 구간마다 배율이 크게 다르거나 방향이 안 맞으면: 배율로는 해결되지 않으므로 ③(라벨 다시 만들기) 또는 ④를 다시 본다.

## 4. 도구 준비 (11/12) — 두 카메라 체크포인트로 재기

1주차 독립 평가는 W11 두 카메라 체크포인트(`w11_t01_t30_two_view_b16_3000/iter_000003000`)로 하므로, 배율도 이 체크포인트로 잰다 (사용자 D3, 11/12).

- `tools/eval_offline.py`: HDF5 의 `observation_mode` 를 읽어 two_view 면 외부 영상(`agentview_rgb`)을 넣고 모델을 두 카메라 설정(`state_t=9`, 조건 4칸, 33장)으로 만든다. 3절의 배율 계산을 넣었다 — 전체 · 축별 `k`, `|l|/|p|` 중앙값, `cos(p, l)` 중앙값을 구간 approach · lowering · after_close 별로도 낸다
  - 구간 나누기 (Claude 임의 판단): 묶음 첫 칸 라벨의 집게가 닫힘(+1)이면 after_close, 열림이면 라벨 이동 합이 아래쪽(−z)이고 수평보다 크면 lowering, 아니면 approach. W11 HDF5 10개에서 approach 59 · lowering 78 · after_close 47 묶음
- `server/policy_runtime.py`: 두 카메라 설정을 한곳에 둔다(`VIEW_OPTS`, `detect_views`). `CosmosPolicy` 는 `views="two_view"` 면 외부 사진(`external_rgb`)을 받아 공식 `get_action` 으로 추론한다 (손목 전용 때의 우회 코드 없이). 실물 실행 쪽 연결(외부 사진 전처리, 노트북 연결 프로그램)은 아직이다
- 확인 (GPU 없이): 관측 모드 읽기(W11 two_view, W10 wrist_only), 구간 나누기, 배율 계산(예측의 2배를 라벨로 주면 k 2.0, cos 1.0), 테스트 244개 통과. 실패 1개(`test_run_mirobot_local.py` 미리보기 영상 옵션)는 이번에 건드리지 않은 실행기 검사로 원래 있던 실패다 (고치기 전 상태로 다시 돌려 확인하지는 않음)

재는 명령 (GPU — 사용자가 tmux 에서, GPU 번호는 `nvidia-smi` 로 고른다). 처음에 체크포인트를 한 파일(`model_consolidated.pt`, 약 4 GB)로 합친다:

```bash
cd ~/UROP
tmux new -s w11_scale
CUDA_VISIBLE_DEVICES=2 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 cosmos-policy/.venv/bin/python -m tools.eval_offline \
  --ckpt outputs/cosmos_policy/w9_mirobot/w11_t01_t30_two_view_b16_3000/checkpoints/iter_000003000 \
  --hdf5 'data/hdf5_w11/mirobot_real/*.hdf5' --stats data/hdf5_w11/dataset_statistics.json \
  --t5 data/hdf5_w11/t5_embeddings.pkl --report docs/W11/data/eval_offline_w11_b16_3000.json \
  2>&1 | tee docs/W11/data/eval_offline_w11_b16_3000.log
```

끝에 `배율 [all] … k …` 줄과 구간별 줄이 나온다. 결과 파일 `docs/W11/data/eval_offline_w11_b16_3000.json` 의 `motion_scale` 을 읽어 정한다.
