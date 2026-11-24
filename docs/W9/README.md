# W9 실물 수집, HDF5 변환과 첫 파인튜닝

[주차별 문서](../README.md#주차별-문서), [프로젝트 요약](../PROJECT_SUMMARY.md)

실물 영상과 로봇 상태를 정렬해 HDF5로 변환하고, 첫 혼합 학습을 준비했다.

## 목차

- [W9 작업 목록 (3, 4번: 시간 동기화, LIBERO 호환 HDF5)](#doc-checklist)
- [W9 작업 기록](#doc-worklog)
- [Calibrite ColorChecker Classic Mini로 D405 색 보정하기](#doc-colorchecker-mini)
- [D405 설치 → 녹화 → 0.05초 타임스텝 → Cosmos Policy 학습 데이터 준비](#doc-d405-guide)
- [W9 설치, 검증 기록](#doc-d405-installation)
- [D405 HDF5를 Cosmos Policy LIBERO에 파인튜닝하기](#doc-d405-training)
- [Cosmos LIBERO 형식 HDF5 형식, 만드는 법, 확인](#doc-dataset-hdf5)
- [1차 파인튜닝 Panda 90 + Mirobot 10](#doc-finetune)
- [시뮬 Panda 따라가기 Mirobot 에피소드의 외부 영상, action, proprio](#doc-follow)
- [그리퍼 이동 시간 측정](#doc-gripper-calibration)
- [걸리는 점 Panda 시뮬 + Mirobot 실물 학습 데이터](#doc-issues)
- [layout1 layout10 초기 블록 배치 복원](#doc-layout-reconstruction)
- [Mirobot 좌표 규약과 실측 항목](#doc-mirobot-coordinates)
- [Mirobot 촬영 → Cosmos Policy LIBERO 학습 데이터](#doc-mirobot-data-collection)
- [Mirobot Tabletop 환경 세팅](#doc-mirobottabletop)
- [왜 VLA 인가 직접 짠 코드로 풀면 안 되나](#doc-why-vla)

---

<a name="doc-checklist"></a>

## W9 작업 목록 (3, 4번: 시간 동기화, LIBERO 호환 HDF5)


> **절차** · 확인 2026-10-28 · **갱신 2026-11-02** · 기준 10/28 action plan, `5ab0ded`, `cosmos-policy@18a2acc`
> 10/28 action plan 중 3번(Timestamp 기반 데이터 동기화)과 4번(LIBERO 호환 HDF5 데이터셋 생성)을 할 일로 쪼갠 것.
> `→` 뒤 빈칸은 **미리 채우지 않는다**.

계획 원문: [../meetings/2026-10-28.md](../meetings/2026-10-28.md).
1·2·5번(동료·공동)은 여기서 다루지 않는다. 3·4번과 맞닿는 곳 — 넘겨받는 것, 넘겨주는 것 — 만 적는다.
W5에서 넘어온 것: [../W5/CHECKLIST.md](../W5/README.md#doc-checklist) 7-2절(시간 맞추기), 2-4절의 `libero_follow` 시간 기준 모드.
작업 기록(시간 순서 목차): [WORKLOG.md](#doc-worklog). 자세한 설명: [DATASET_HDF5.md](#doc-dataset-hdf5)(HDF5 형식·도구), [FOLLOW.md](#doc-follow)(따라가기·proprio), [ISSUES.md](#doc-issues)(걸리는 점), [FINETUNE.md](#doc-finetune)(1차 파인튜닝).


<a name="doc-checklist--0-이번-주-목표"></a>

### 0. 이번 주 목표

**Mirobot 실물 기록과 Panda 시뮬 기록을 Cosmos Policy 의 LIBERO 로더가 그대로 읽는 HDF5 로 만든다.**

- **3번** — 녹화가 끝난 뒤 서버에서, 0.05초 격자 한 칸 = `Image(t) + Proprio(t) + Action(t)` 로 묶는다. **실시간이 아니다**
- **4번** — 그 칸들을 LIBERO 형식 HDF5 로 쓰고, Cosmos 로더로 읽어 확인한다


<a name="doc-checklist--정한-것-10281029"></a>

#### 정한 것 (10/28–10/29)

| 항목 | 결정 | 자세히 |
| --- | --- | --- |
| 카메라 | Mirobot 쪽은 **손목 D405 하나**. ~~외부 영상(agentview)은 시뮬 Panda 렌더링~~ → **11/01: 학습은 손목만** (아래) | 2절 |
| 맞추는 방법 | **(나)** — 녹화 뒤 서버에서, 시뮬 Panda 가 실물 자세를 0.05초 격자로 따라가며 ~~외부 영상과~~ action 을 다시 만든다. 11/01 부터 Mirobot 10개는 동료 파이프라인(같은 생각, [MIROBOT_DATA_COLLECTION.md](#doc-mirobot-data-collection))으로 만든 것을 쓴다 | 아래 그림, 3-2 |
| proprio 위치·자세 | **실물 Mirobot 기록**을 Panda 형식으로 변환한다. 실행할 때와 같은 출처 | 3-2 |
| proprio 손가락 2칸 | **B'** — Mirobot `M4` 명령 기준, 값은 Panda 뜻(열림 0.04, 블록 잡음 ~~0.019~~ **0.0140** — 11/01 블록 30.2 mm) | 3-2 |
| 시뮬·실물 결과가 다른 에피소드 | **둘 다 성공한 것만 학습.** 나머지는 표시해서 보관(실패 감지용) | 3-3 |
| 따라가기 오차 기준 | **10/5 실물 기록으로 먼저 재고 정한다.** 그동안 잠정 기준 실물 5 mm · 2° | 3-3 |
| 녹화 방식 | 2번 담당이 먼저 찍고, 받은 뒤 확인해 부족하면 다시 요청한다 | 2절 |
| 시뮬 성공 판정 (10/29) | **대상 블록을 집어 들었는가만.** 다른 블록 1 cm 조건은 뺐다 (이동 거리는 기록만). W6 `pickup.py` 는 그대로 | [DATASET_HDF5.md](#doc-dataset-hdf5) 4절 |
| 지시문 (10/29) | **`pick up the <색> block on the table`** — 소문자·마침표 없음 (LIBERO 지시문 모양). 실행 스크립트도 이 문장을 넘긴다 | [DATASET_HDF5.md](#doc-dataset-hdf5) 3절 |
| Panda 90개 배분 (10/29) | **색마다 30개, 세 색이 seed 0–29 공유** — 같은 배치를 지시문만 바꿔 세 번 | [DATASET_HDF5.md](#doc-dataset-hdf5) 4·6-2절 |
| no-op (10/29) | 지금은 거르지 않는다. **Mirobot 데이터를 만든 뒤 비율을 보고 정한다** | [DATASET_HDF5.md](#doc-dataset-hdf5) 4절 |
| 따라가기 방식 (10/29) | **간단한 버전**(servo_action, 한 칸 앞 목표)으로 가고 10/5 실물 기록으로 확인, 부족하면 스텝마다 정확한 action 찾기 | [FOLLOW.md](#doc-follow) 5-1 |
| 따라가기 도구 (10/29) | `libero_follow` 확장이 아니라 **새 파일** | [FOLLOW.md](#doc-follow) 5-2 |
| **학습 카메라 (11/01)** | **Panda 90 · Mirobot 10 모두 손목만.** Mirobot 녹화는 블록 배치를 기록하지 않아 시뮬 외부 영상을 실물 장면과 맞출 수 없다 (11/02 보충: 숫자 기록은 없지만 손목 첫 프레임에 세 블록이 보인다). 카메라 구성이 다르면 입력 순서(action·value 칸)가 달라 한 학습에서 섞을 수 없으므로 Panda 도 학습 설정에서 외부 영상을 끈다 — 손목 전용으로 Panda 90개가 읽히는 것을 확인 | [DATASET_HDF5.md](#doc-dataset-hdf5) 0절 |
| 블록 크기 (11/01) | 시뮬 **30.17 mm** = 실물 20 mm ÷ 0.663. B' 잡음 값 0.0191 → **0.0140** | [DATASET_HDF5.md](#doc-dataset-hdf5) 4·6-4절 |
| 실물 데이터 (11/01) | **빨강·초록 10개씩 추가 녹화와 블록 위치 기록을 2번에 요청** (메일). 실물이 파랑뿐이면 "실물 = 파랑" 지름길로 언어 준수율이 무너진다 | 2절 |
| pick up 정교화 (11/02) | **지금 90개를 먼저 쓴다.** 실물은 비뚤어지거나 붙은 블록도 집는데 Panda 는 반듯하고 떨어진 배치뿐 — 블록 회전·붙은 배치와 그때 집는 방법은 장면 맞추기와 함께 다음 생성에 넣는다 | [ISSUES.md](#doc-issues) 2절 |
| 블록 좌표 기록 (11/02) | **실물 녹화마다 세 블록 좌표를 계속 기록한다** (요청 2 그대로). 기존 영상1–10은 첫 원본 RGB와 모눈으로 **종이 기준 좌표를 복원했다**. 각 폴더에 `layout.json`·`layout.jpg`를 추가했다. 영상 추정값은 독립 실측 정답과 구분하며, 새 녹화의 실측 기록은 계속 필요하다 | [ISSUES.md](#doc-issues) 3절, [복원 보고서](#doc-layout-reconstruction) |
| 진행 순서 (11/02) | **합쳐서 1차 파인튜닝까지 먼저.** 결과가 너무 나쁘면 그때 pick up 정교화나 Mirobot 이미지 재가공 | [ISSUES.md](#doc-issues) 0절 |
| 1차 파인튜닝 설정 (11/02) | **GPU 2개 · 2000 step** (1000 · 2000 체크포인트). 4개는 통신 때문에 더 느렸다 (초당 2.0 vs 2.7 샘플). GPU 작업은 사용자가 tmux 에서 직접 | [FINETUNE.md](#doc-finetune) 4·5절 |
| 동료 보충 전달 (11/02) | 좌표 기준·배치·손가락 0.0140 알림·`--color` 는 **대면**, `?` 응답 원문 저장은 **답장 메일** | [ISSUES.md](#doc-issues) 3·4절 |
| 실행 환경 (10/29) | Panda 데이터와 따라가기 모두 **`.venv`**. Panda 90개는 1번 환경 수정 뒤 `.venv` 에서 다시 만든다 | [FOLLOW.md](#doc-follow) 5-3 |

```
[녹화 — 로봇 노트북, 실시간 (2번)]       [녹화 뒤 — 서버, 언제든 (3·4번)]
Mirobot 이 G-code 실행                     ① 상태 기록을 0.05초 격자 t_k 에 맞춘다
 ├ 손목 D405 프레임 + 시각         ──▶     ② 시뮬 Panda 가 "t_(k+1) 의 실물 자세"로 가도록 action k 를 낸다
 ├ 로봇 상태(`?`) + 시각                      → action 라벨, 스텝 k 의 외부 영상 (실물과 같은 장면·seed)
 └ 그리퍼 명령(`M4`) + 시각                 ③ 칸 k 묶기 (아래)
                                            ④ 시뮬·실물 둘 다 성공한 에피소드만 HDF5 로

칸 k = ( 외부: 시뮬 스텝 k 렌더링 | 손목: t_k 에 가장 가까운 실물 프레임 |
         proprio: 실물 t_k 자세 → Panda 형식, 손가락은 B' | action k: 시뮬이 t_(k+1) 로 가도록 낸 것 )
```

왜 이렇게 묶는지 — 시계 대신 자세로 맞추는 이유, 한 칸 앞 목표, 0.05초 고정, 시뮬 원본 action 을 안 쓰는 이유 — 는 [FOLLOW.md](#doc-follow) 1·2절.


<a name="doc-checklist--목표-형식"></a>

#### 목표 형식

Cosmos LIBERO 로더가 읽는 형식(키·모양, 짝, 파일 이름 = 지시문, 묶음·비율)은 [DATASET_HDF5.md](#doc-dataset-hdf5) 1–3절.


<a name="doc-checklist--1101-현황"></a>

#### 11/01 현황

- **Mirobot 10개(파랑)는 동료 파이프라인으로 3·4번이 끝났다** — 녹화 → 0.05 s 정렬 → HDF5(손목만) → 실제 T5 → 공식 LIBERO 통계 → 4 GPU 학습 1 step 확인 (10/29–30, [MIROBOT_DATA_COLLECTION.md](#doc-mirobot-data-collection)).
  받은 기록 확인 결과는 2절, 다른 점은 WORKLOG 11/01 13
- **학습은 손목만** (Panda 90 · Mirobot 10 모두) — 카메라 구성이 다르면 한 학습에서 섞을 수 없다 ([DATASET_HDF5.md](#doc-dataset-hdf5) 0절)
- **Panda 90개는 블록 30.2 mm 로 다시 만들었고**, B' 잡음 값을 0.0140 으로 고쳐 Mirobot 10개는 손가락만 다시 계산한 사본을 만들었다 (`data/hdf5_mix/mirobot_real/`)
- **실물이 파랑뿐이라 "모눈 종이 = 파랑" 지름길이 생길 수 있어** 빨강·초록 녹화와 블록 위치 기록을 2번에 요청했다 (2절)
- **11/02** — 실물 녹화 확인: 그리퍼는 명령만(연속 값 없음), 관절 각도·`Pump PWM` 은 저장 안 됨, 보고 손 방향(A·B·C)은 10개 모두 0°, 첫 프레임에 세 블록이 보인다. pick up 정교화와 블록 좌표 기록을 정했다 (결정 표, [ISSUES.md](#doc-issues) 2–4절).
  **손목 카메라 화면이 움직이면 돌고 기운다** — Panda 와 달라 섞을 때 걸린다. 1차 파인튜닝 결과를 보고 정한다 ([ISSUES.md](#doc-issues) 1절)
- **11/02 1차 파인튜닝** — 합친 데이터 `data/hdf5_mix/`(에피소드 100, step 75:25, T5 세 문장, 로더 검사 통과), GPU 시간 측정(2개가 4개보다 빠름) 뒤 **GPU 2개 · 2000 step 본학습 진행 중** (10:47 시작). D405 는 팔뚝 브래킷에 고정임을 사진으로 확인 ([FINETUNE.md](#doc-finetune), [ISSUES.md](#doc-issues) 1절)
- **남은 것** — 1차 파인튜닝 끝내기와 **평가 도구**(Panda 시뮬·Mirobot 실물 — 아직 없음, W10), 실물 빨강·초록 받기, 결과를 보고 장면 맞추기(바닥·블록 색·손목 카메라)·pick up 정교화·Mirobot 이미지 재가공, 시계 오차 실측, no-op


<a name="doc-checklist--지금-상태-1028"></a>

#### 지금 상태 (10/28)

| 단계 | 상태 | 어디 |
| --- | --- | --- |
| 실물 기록 (2번, 동료) | 아직. 2번 담당이 먼저 찍고 받은 뒤 확인한다 (10/28). 지금은 D405 Viewer 로 MP4 시험 녹화 단계 | [../W7/CHECKLIST.md](../W7/README.md#doc-checklist) |
| 카메라 | **손목 D405 하나 (10/28).** 외부(agentview) 영상은 시뮬 Panda 렌더링으로 채운다 | 2절 |
| 로봇 상태 기록 | **있다** — `run_gcode --stream` 이 보낸 줄 시각과 `?` 응답(Cartesian·Angle)을 남긴다. **11.3 Hz** (10/5, 목표 20 Hz 이상) | `tools/run_gcode.py:163`, W5 7-2 |
| 10/5 실물 상태 기록 | 로봇 노트북 `data/gcode_run/` 에만 있다. 서버로 옮기면 따라가기 오차를 지금 잴 수 있다 | 3-3 |
| 카메라 프레임 시각 | **없다** — Viewer MP4 에는 프레임별 시각이 없다. `robot/camera_bridge.py` 는 최신 프레임 하나만 보낸다 | 3-1 |
| 두 기록의 시계 | **다르다** — 로봇은 `perf_counter`(프로세스 안 상대 시각), 카메라 브리지는 `time.time()` | W5 7-2 |
| 라벨(시뮬 Panda 따라가기) | 시험 코드만 있다 (scratchpad). **새 도구로 만든다** (10/29) | [FOLLOW.md](#doc-follow) 4·5절 |
| 시뮬 Panda 기록 | step 마다 action·손·관절·그리퍼 JSONL (`pickup.py --log`). **영상은 없다** | [../W6/CHECKLIST.md](../W6/README.md#doc-checklist) 3절 |
| 두 카메라 256 px 렌더링 | 있다 — pick up 하며 두 시점을 step 마다 찍는다 | [panda_cameras/two_view_video.py](panda_cameras/two_view_video.py) |
| HDF5 | **Panda 시뮬 90개 — 블록 30.2 mm 로 다시 만듦, 손목 전용으로 로더 확인** (11/01). 테이블·블록 색·손목 카메라를 맞춘 뒤 다시 만든다 | `tools/pickup_to_hdf5.py`, `tools/check_cosmos_dataset.py`, [DATASET_HDF5.md](#doc-dataset-hdf5) |
| 좌표·회전 변환 | 있다 — Mirobot ↔ LIBERO 위치 왕복 최대 0.013 mm (W6). proprio 로 쓰려면 조립이 남았다 | 3-2, `common/workspace.py`, `common/rotation.py` |


<a name="doc-checklist--1-순서"></a>

### 1. 순서

```
2. 먼저 맞출 것 ── 받은 기록 확인 기준, 시뮬 배치, 누가 무엇을
        ▼
3. 시간 맞추기 ─── (녹화 뒤, 서버) 0.05초 격자 → 시뮬 따라가기 → 칸 묶기 → 오차·누락 검증
        ▼
4. HDF5 ────────── Panda 시뮬 (실물 없이 먼저) → Mirobot 실물 → 로더로 읽기
```

실물 녹화 없이 지금 할 수 있는 것:

1. **따라가기 오차 재기** (3-3) — 10/5 실물 기록을 서버로 옮기면 된다
2. **proprio 변환 조립과 왕복 확인** (3-2)
3. **Panda 시뮬 HDF5** (4-1) — 다만 1번(환경 수정, 동료)이 끝난 장면에서 다시 뽑아야 한다


<a name="doc-checklist--2-먼저-맞출-것"></a>

### 2. 먼저 맞출 것

- [x] **카메라 몇 대인가** — 로더는 `agentview_rgb` 와 `eye_in_hand_rgb` 를 둘 다 요구한다(없으면 KeyError).
  출발 체크포인트도 3인칭 + 손목 두 장으로 배웠다 ([../W5/CHECKPOINT.md](../W5/README.md#doc-checkpoint) 0절).
  action plan 2번에는 D405 하나만 적혀 있다. 고정 카메라와 손목 카메라를 둘 다 찍는지 확인한다
  → **손목 D405 하나 (10/28).** 외부 영상은 시뮬 Panda 것을 쓴다. `eye_in_hand_rgb` = 실물, `agentview_rgb` = 시뮬 렌더링으로 채운다
- [x] **외부 영상을 어디서 찍나** — (가) G-code 를 만든 시뮬 원본에서 실물과 손 자리가 같은 스텝을 골라 붙이기 /
  (나) 시뮬 Panda 가 실물 자세를 따라가게 하며 다시 찍기
  → **(나) (10/28).** 라벨을 만드는 시뮬과 같은 시뮬이라 외부 영상·action 이 한 번에 나온다. 녹화가 끝난 뒤 서버에서 한다(실시간 아님).
  실행할 때는 번역기의 시뮬 Panda(서버, ACTION_MEANING 1-9)에서 찍는다 — 그때는 시뮬이 명령을 직접 내므로 같은 순간이다
- [x] **시뮬 블록 배치 = 실물 배치** — 외부 영상에 보이는 블록은 시뮬 블록이다. 에피소드마다 실물 블록을 놓은 자리
  (seed → 종이 표시, [../W6/MIROBOT_PICKUP.md](../W6/README.md#doc-mirobot-pickup))와 시뮬 배치가 같아야 한다
  → **해당 없음 (11/01)** — 학습은 손목만. 블록 위치는 평가·점검용으로 앞으로 기록하도록 요청했다 (아래 녹화 요청). 변환 코드 검사의 정답으로도 쓴다 (11/02)
- [x] **받은 기록 확인** — 2번 담당이 먼저 찍고, 받은 뒤 아래를 확인해 부족하면 다시 요청한다 (10/28).
  **1·2가 없으면 나중에 만들 수 없다** — 다시 찍어야 한다
  1. 손목 프레임마다 시각, 로봇 기록과 같은 시계 (3-1)
  2. 로봇 상태 기록 — 시각 포함, 20 Hz 이상 (3-1)
  3. 카메라 조건 — 노출·화이트밸런스 고정, 에피소드 사이 카메라 위치 그대로
  4. 화면 — 손가락이 보이고, 방향이 Panda 손목 영상과 같다 ([panda_cameras/both_flipud.png](panda_cameras/both_flipud.png) 오른쪽)
  5. 빠진 프레임, 에피소드마다 seed·색·실물 성공 여부, 그리퍼 명령(`M4 S` 값과 보낸 시각)
  → **확인 (11/01)** — 영상1–10: 같은 시계(한 프로세스), 프레임마다 시각, 노출·화이트밸런스 고정, 손가락이 보이고 방향이 Panda 와 같다, 그리퍼 명령 시각 ✓.
  상태 16–17 Hz(20 Hz 미달), 프레임 10–11 fps(칸 절반이 같은 사진), 블록 위치 기록 없음, metadata 색이 `red`(실제 파랑) — WORKLOG 11/01 13
  → 화면 방향은 정지 화면으로만 봤다 — 움직이면 돌고 기운다 (11/02) — [ISSUES.md](#doc-issues) 1절
- [x] **라벨 만들기는 누가** — 시간 기준 따라가기 새 도구를 만드는 일(W5 2-4에서 넘어옴, 3-2). 4번 `actions` 에 필요하고,
  5번 "Action Space 및 Proprioception 형식 통일"과 겹친다
  → **동료 파이프라인이 만들었다 (10/29–30)** — 빈 탁상 Panda 가 다음 실물 자세를 따라가며 OSC action. 우리 `follow_record` 는 보관 — [MIROBOT_DATA_COLLECTION.md](#doc-mirobot-data-collection) 6절
- [x] **4번 범위에 Panda 시뮬 90 에피소드가 들어가나** — action plan 4번은 실물 영상 변환 위주이고, 5번이 Panda 90 + Mirobot 10 혼합이다
  → 우리가 만든다 (3·4번). 11/01 블록 30.2 mm 로 다시 만들었다 — [DATASET_HDF5.md](#doc-dataset-hdf5) 6-4절
- [ ] **실물 추가 녹화 요청 (11/01 메일)** — 지금 Mirobot 10개는 모두 파랑이라, Panda 와 합쳐도 "모눈 종이(실물)면 파랑" 을 배울 수 있다
  1. 빨강·초록 10개씩 (파랑은 기존 10개 → 실물 30개). 같은 절차·카메라 설정·색 보정, 매번 세 블록, `--color` 를 실제 색으로, 녹화마다 배치를 바꾸고 성공 기록
  2. 모든 녹화에 블록 위치 — 녹화 폴더의 `layout.json`(집을 색, 세 블록 모눈 좌표 cm) + 위에서 찍은 사진. 평가·배치 점검·나중의 시뮬 맞추기·**변환 코드 검사**용 (11/02 유지 결정, [ISSUES.md](#doc-issues) 3절). 기존 영상1–10에는 녹화 당시 숫자 기록이 없다. 첫 원본 RGB와 모눈에서 종이 기준 좌표를 추정해 `layout.json`·`layout.jpg`로 보완했다([복원 보고서](#doc-layout-reconstruction)). 이 추정값은 실측 정답이나 새로 찍은 위쪽 사진으로 취급하지 않는다
  3. (선택) 같은 배치에서 색만 바꿔 찍기 — 실물에도 "같은 장면, 다른 지시문 → 다른 블록" 짝이 생긴다 (Panda 90개처럼)
  →


<a name="doc-checklist--3-시간-맞추기-3번--녹화-뒤-서버"></a>

### 3. 시간 맞추기 (3번) — 녹화 뒤, 서버

실시간이 아니다. 녹화된 기록을 놓고 서버에서 몇 번이든 다시 돌릴 수 있다.


<a name="doc-checklist--3-1-받은-기록-확인--같은-시계-충분히-촘촘하게"></a>

#### 3-1. 받은 기록 확인 — 같은 시계, 충분히 촘촘하게

W5 7-2에서 넘어온 두 조건이다. **(1) 기록마다 시각, (2) 20 Hz 보다 촘촘하게** (ACTION_MEANING 1-4).

- [x] **같은 시계** — 로봇과 카메라 기록에 같은 시스템 시각(`time.time()`)이 남았는지.
  `perf_counter` 는 프로세스마다 기준점이 달라 다른 프로그램의 시각과 바로 비교할 수 없다. 지금 `run_gcode` 는 `t0` 기준 상대 시각만 남긴다(`run_gcode.py:185, 221`)
  → 동료 녹화: 카메라·로봇이 한 프로세스의 `perf_counter_ns` (11/01 확인)
- [x] **D405 프레임 시각** — Viewer MP4 에는 없다. `.bag` 녹화나 `pyrealsense2` 기록이어야 한다.
  D405 가 주는 프레임 시각(`get_timestamp()`, ms)의 기준(`get_frame_timestamp_domain()`)이 하드웨어 시계인지 호스트 시계인지 확인한다
  → 동료 녹화: `frames.jsonl` 에 프레임마다 시각(`t_s`, 장치 시각 `system_time`)·번호 (11/01 확인)
- [ ] **상태 기록 20 Hz 이상** — 10/5 실측 11.3 Hz (간격 43–150 ms, 10/29 기록 파일로 다시 확인). 보내기와 묻기가 한 루프에 묶인 탓으로 추정한다(확인 안 함).
  모자라면 둘을 떼 달라고 요청한다. 9/13 `?` 만 묻던 `move_and_poll` 은 77 Hz 였다
  → 동료 녹화 **16–17 Hz** (간격 최대 약 110 ms, 11/01). 20 Hz 미달 — 정렬은 상태 공백 150 ms 까지 허용했다
- [x] **상태 시각의 폭** — `?` 를 보낸 시각과 응답을 받은 시각이 둘 다 있으면 가운데를 상태 시각으로 쓰고, 폭을 불확실성으로 본다.
  지금은 받은 뒤 시각만 남는다(`run_gcode.py:221`)
  → 동료 녹화: `query_start_s` 와 왕복 `rtt_s` 를 남긴다 (11/01 확인)
- [ ] **그리퍼** — `?` 응답에 그리퍼 값이 있는지. 손가락 2칸은 `M4` 명령으로 만들지만(B'), 값이 있으면 검증에 쓴다
  → **지금 `run_gcode` 로는 `M4` 가 든 pick up 을 상태 기록하며 연속으로 보낼 수 없다** — `--stream` 은 `M4` 를 거부하고, `--auto` 는 waypoint 도착만 남긴다 (10/29). 녹화(2번)와 맞출 일 — [FOLLOW.md](#doc-follow) 4-4절
  → 동료 녹화: `M4` 명령과 시각 ✓ (11/01). `?` 응답의 `Pump PWM` 이 집게 값을 보이는지는 아직 확인하지 않았다
  → **녹화에 그리퍼 연속 값이 없다 (11/02)** — 응답에는 `Pump PWM`·관절 각도가 있지만 `teleop.py:103` 이 `Cartesian` 만 저장한다. 손가락 2칸은 명령 시각부터 1 s 선형 추정 — [ISSUES.md](#doc-issues) 4절
  → 다음 녹화부터 `?` 응답 원문을 함께 저장해 달라고 답장 메일로 부탁하기로 (11/02 사용자) — [ISSUES.md](#doc-issues) 4절
- [x] **에피소드 경계** — 시작은 첫 줄을 보낸 시각(홈에서 정지), 끝은 마지막 이동 뒤 Idle 로 멈춘 시각(`run_gcode` 의 정지 판정)으로 할지
  → 동료: 녹화 키 F8~F9 구간, 시작 자세를 맞추는 10 step 은 뺀다 (11/01 확인)


<a name="doc-checklist--3-2-005초-격자에-묶기"></a>

#### 3-2. 0.05초 격자에 묶기

격자 `t_k = t_start + k × 0.05 s`.

- [x] **시뮬 따라가기 — action 라벨과 외부 영상** — 실물과 같은 장면·seed 에서 시뮬 Panda 를 실물 시작 자세에 둔다.
  스텝 k 마다 **`t_(k+1)` 의 실물 자세**를 목표로 action k 를 낸다(시간 기준, 도착을 기다리지 않는다). action k 를 내기 **전에** agentview 를 찍는다.
  ~~`libero_follow` 에 시간 기준 모드로 넣는다 (W5 2-4)~~ → **새 도구로 만든다, `.venv` 에서** (10/29 결정)
  → **`tools/follow_record.py` (10/29).** 가짜 기록·10/5 실물 `--stream` 기록으로 끝까지 돈다 — [FOLLOW.md](#doc-follow) 4-2·4-3절
  → **11/01: 외부 영상은 쓰지 않고(손목만), action 은 동료 파이프라인의 빈 탁상 따라가기** — [MIROBOT_DATA_COLLECTION.md](#doc-mirobot-data-collection) 6절. 우리 `follow_record` 는 보관
- [x] **시뮬 그리퍼** — 실물 `M4` 명령 시각에 시뮬 그리퍼 action 부호를 바꾼다. 실물 서보가 늦게 닫히면(손목 영상으로 확인) 그만큼 옮긴다.
  시뮬 블록을 실제로 집어야 외부 영상이 맞는다
  → **해당 없음 (11/01)** — 학습은 손목만 (외부 영상을 만들지 않는다)
- [x] **Image(t_k)** — 손목은 `t_k` 에 가장 가까운 실물 프레임 (30 FPS 면 최대 16.7 ms 차이, 두 프레임을 섞지 않는다).
  외부는 시뮬 스텝 k 렌더링 (`np.flipud`)
  → 동료: 칸마다 가장 가까운 PNG — 허용 70 ms, 실제 최대 67 ms, 40 ms 넘는 칸 12.4% (11/01 확인)
- [x] **Proprio 위치·자세 — 실물 (10/28)** — 앞뒤 상태 기록 사이를 보간하고(위치는 선형, 자세는 slerp) Panda 형식으로 바꾼다.
  부품은 있다 — 위치 `common/workspace.py` `mirobot_to_libero_flange_m`, 자세 `common/rotation.py` `euler_xyz_deg_to_quat`·`mirobot_to_libero_quat`·`quat_wxyz_to_xyzw`. 남은 조립:
  - 입력 — G-code 대신 `?` 응답의 Cartesian 을 읽는다
  - 위치 — 플랜지가 아니라 **파지점**으로 낸다 (`robot0_eef_pos` 는 파지점)
  - 쿼터니언 — **`xyzw`** 로 낸다. `common/schema.py` STATE 는 `wxyz` 다 ([../W3/ROTATION.md](../W3/README.md#doc-rotation) 5절)
  - 설정 — 그 에피소드 G-code 를 만든 짝·배율·공구·자세 모드로 읽는다. 머리말 `; pair`·`; tool`·`; point` 에서 가져온다(`libero_follow.targets_from_gcode` 와 같은 방식).
    다르게 읽으면 궤적 전체가 밀리거나 기운다
  → 변환은 **`common/proprio.py` (10/29)** — 파지점 위치, `xyzw`, 머리말 설정 읽기, 쿼터니언 부호 맞추기까지. `?` 응답을 읽어 넣는 부분은 아직 — [FOLLOW.md](#doc-follow) 3절
  → 동료가 `common/proprio.py` 로 변환한다 (11/01 확인)
- [x] **proprio 9칸 왕복 확인** — 시뮬 Panda proprio → G-code → 다시 proprio 가 같은지. 위치는 W6 에서 확인했고(최대 0.013 mm), 자세(쿼터니언)는 아직이다
  → **위치 최대 0.0112 mm, 자세 최대 0.0070°, 부호 모두 같음** (W6 실제 파일 쌍 G0 31줄, 10/29). G-code 반올림만큼이다 — [FOLLOW.md](#doc-follow) 3-3절
- [x] **손가락 2칸 — B' (10/28)** — Mirobot `M4` 명령을 기준으로 하되, 값은 Panda 가 쓰는 뜻에 맞춘다.
  단순히 S30 → 0.04, S70 → 0 으로 바꾸면 블록을 잡은 장면이 "빈손으로 닫음"(0 근처)처럼 보여 Panda 데이터와 뜻이 반대가 된다
  → **잡음 0.0140 (11/01, 블록 30.2 mm)**. 동료 데이터(0.0191)는 손가락만 다시 계산한 사본 `data/hdf5_mix/mirobot_real/` — [FOLLOW.md](#doc-follow) 3-4절

  | Mirobot 명령 | 손가락 값 (왼쪽. 오른쪽은 부호 반대) | 근거 |
  | --- | --- | --- |
  | 열기 | 0.0396–0.0399 (Panda 열림) | 시뮬 pick up red seed 0 (10/7), approach·lower |
  | 닫기 | ~~0.019 — Panda 가 40 mm 블록을 잡았을 때~~ → **0.0140** — 30.2 mm 블록 (11/01) | W9 Panda 90개 lift·verify |
  | 그 사이 | 닫히는 시간 동안 두 값을 잇는다. 닫히는 시간은 손목 영상(손가락이 보임)으로 잰다 | |

  시뮬 블록 크기가 바뀌면 "닫기" 값을 다시 잰다. 실물이 블록을 놓쳐도 "잡음" 값이 나오지만, 그런 에피소드는 3-3 에서 빠진다
  → 값 변환은 `common/proprio.py` `fingers` (10/29). 닫히는 동안은 직선으로 잇는다(임의 판단). 닫히는 시간은 손목 영상이 와야 잰다
- [x] **Action(k)** — 시뮬 따라가기의 action k
  → 동료: 빈 탁상 Panda, 목표 pose[k+1] (11/01 확인)
- [x] **짝 규칙** — `Image(t_k)`·`Proprio(t_k)` 는 action k 를 내기 **전** 상태다. LIBERO 재생성 데이터와 같은 순서로 맞춘다 ([DATASET_HDF5.md](#doc-dataset-hdf5) 2절)
  → 동료: obs[k] ↔ action[k] (목표 pose[k+1]) (11/01 확인)


<a name="doc-checklist--3-3-검증"></a>

#### 3-3. 검증

- [x] **따라가기 오차 — 먼저 재고 기준을 정한다 (10/28)** — 칸마다 시뮬 손과 실물 손(Panda 좌표로 바꾼 것)의 위치·자세 차이.
  잠정 기준은 에피소드 안 최대값이 **실물 5 mm**(시뮬 약 7.5 mm, 외부 영상에서 약 2 px) · **2°** 이하
  - 먼저 10/5 실물 `run_gcode --stream` 기록(로봇 노트북 `data/gcode_run/`)으로 잰다. 넘는 구간이 접근인지 집기인지도 본다
  - 넘으면 (1) 스텝마다 시뮬을 저장해 두고 다음 스텝에 목표에 도착하는 action 을 찾는다 — 저장했다 되돌렸을 때 같은 결과가 나오는지 먼저 확인한다
    (2) 그래도 넘는 에피소드는 표시하고 뺀다
  → 가짜 기록: 위치 최대 8.2 mm, 자세 0.68°. **10/5 실물 기록(서랍 궤적): 평균 3.4 · p95 7.8 · 최대 15.9 mm, 자세 최대 7.2°.
  오차는 늦음 — 약 0.14 s (오차 ≈ 속도 × 0.14 s)** (10/29). 간단한 버전으로 가고 실물 기록으로 확인, 부족하면 스텝마다 정확한 action 찾기 (10/29 결정) — [FOLLOW.md](#doc-follow) 4·5-1절
  → 동료 데이터(키보드 조종 10개): 평균 2.9 · p95 4.9 · 최대 8.2 mm, 자세 최대 0.5° — 잠정 기준 안쪽이 대부분 (11/01). 손목만 쓰므로 영상 어긋남 문제는 없고 action 라벨 품질만 남는다
- [x] **속도** — Mirobot 속도를 시뮬 크기(÷ 0.663)로 키워도 Panda action 한계(±1) 안에서 따라가는지
  → 가짜 기록(2.34배 느림)에서는 시뮬이 블록을 집어 들었다. 10/5 실물 기록(최대 147 mm/s)도 따라간다 — 다만 늦음이 속도에 비례한다 (10/29) — [FOLLOW.md](#doc-follow) 4-3절
  → 동료 데이터를 따라간다 (11/01)
- [x] **시뮬·실물 결과 — 둘 다 성공한 것만 학습 (10/28)** — 시뮬 성공은 대상 블록을 집어 들었는가(블록이 들림, 손가락이 잡고 있음). 다른 블록 1 cm 조건은 뺐다 (10/29, [DATASET_HDF5.md](#doc-dataset-hdf5) 4절),
  실물 성공은 2번 기록. 결과가 다른 에피소드는 표시해서 보관한다 — 4단계 실패 감지 데이터로 쓴다 ([계획 7절](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md#7-failure-detection-설계))
  → **해당 없음 (11/01)** — 학습은 손목만. 블록 배치가 없어 시뮬 판정을 못 한다 — 실물 성공(사람 확인)만 쓴다 (11/02 보충: 숫자 기록이 없을 뿐, 첫 프레임에 세 블록은 보인다)
- [x] **누락** — 에피소드마다 프레임 간격이 1.5 프레임(50 ms)을 넘는 곳, 상태 무응답, 격자 칸 중 앞뒤 상태 기록이 0.1초 넘게 떨어진 칸을 센다
  → 동료 정렬: 상태 공백 150 ms 이하로 검사, 프레임 차이 최대 67 ms (11/01)
- [ ] **손목 영상 ↔ 로봇 기록 시계 오차** — 영상과 기록 양쪽에 보이는 사건으로 잰다. 기준은 LIBERO 한 스텝(50 ms)보다 작게 (제안)
  - 출발 — 상태가 처음 바뀐 시각 vs 영상에서 팔이 처음 움직인 프레임
  - 그리퍼 닫기 — `M4` 보낸 시각 vs 영상에서 손가락이 움직이기 시작한 프레임
  → 아직 — 동료 집게 측정은 MP4 재생 시각 기준이라 명령 지연을 재지 못했다 ([GRIPPER_CALIBRATION.md](#doc-gripper-calibration))
- [x] **눈으로 확인** — 한 에피소드를 외부(시뮬)·손목(실물) 두 그림을 나란히 놓고 Proprio 숫자(손 위치·그리퍼)를 붙인 영상으로 만든다.
  시뮬 손과 실물 손목 영상이 같은 순간에 출발·정지·집기를 하는지 본다
  → 동료 미리보기 영상 (`images/data_collection_report/video1_review.mp4`). 외부(시뮬) 영상은 쓰지 않는다 (11/01)


<a name="doc-checklist--4-libero-호환-hdf5-4번"></a>

### 4. LIBERO 호환 HDF5 (4번)


<a name="doc-checklist--4-1-panda-시뮬--실물-없이-지금"></a>

#### 4-1. Panda 시뮬 — 실물 없이 지금

- [x] **기록 스크립트** — `pickup.py` 를 돌리며 step 마다 두 카메라(256×256, `np.flipud`), `robot_states`, `actions` 를 모은다.
  `on_step` 은 action **뒤** 관측을 넘기므로 앞 관측과 짝짓는다 ([DATASET_HDF5.md](#doc-dataset-hdf5) 2절). 두 카메라 렌더링은 `panda_cameras/two_view_video.py` 와 같다
  → **`tools/pickup_to_hdf5.py` (10/29).** 시험판 3색 × seed 0–1 = 6/6 성공, 짝 순서 확인 — [DATASET_HDF5.md](#doc-dataset-hdf5) 4·6절
- [x] **`robot_states`** — `robot0_gripper_qpos`(2) + `robot0_eef_pos`(3) + `robot0_eef_quat`(4, `xyzw`) 를 그대로 이어 붙인다 (`regenerate_libero_dataset.py:222`)
  → 그대로 이어 붙였다. 쿼터니언 norm 1, 시작 자세가 `xyzw` top-down 으로 읽힌다 (10/29) — [DATASET_HDF5.md](#doc-dataset-hdf5) 6절
- [x] **성공한 에피소드만** — LIBERO 재생성 데이터도 성공한 것만 남겼다 (`regenerate_libero_dataset.py:299-300`)
  → 대상 블록을 집어 들었는가만 본다 — W6 의 "다른 블록 1 cm" 조건은 뺐다 (10/29 사용자 결정). 90개 모두 성공 — [DATASET_HDF5.md](#doc-dataset-hdf5) 4·6절
- [x] **배치** — seed 마다 무작위 위치·색 순서 (W6 `work_region`). 90개를 세 색에 어떻게 나눌지 (예: 색마다 30 seed)
  → **색마다 30개, 세 색이 seed 0–29 를 같이 쓴다** (10/29 사용자 결정). 같은 seed = 같은 배치를 확인했다 — [DATASET_HDF5.md](#doc-dataset-hdf5) 6-2절
- [ ] **1번 환경 수정 뒤 다시 뽑기** — 카메라 위치·색·테이블이 바뀌면 이전 영상은 쓸 수 없다
  → 블록 크기는 맞췄다 (30.2 mm, 11/01). 바닥(모눈 종이)·블록 색·손목 카메라가 남았다 — 장면 맞추기
  → 다시 뽑을 때 **블록 회전·붙은 배치와 그때 집는 방법**도 넣는다. 지금 90개는 먼저 쓴다 (11/02 결정) — [ISSUES.md](#doc-issues) 2절
  → 손목 카메라는 시야각만이 아니라 **장착 부위**까지 맞춰야 한다 — 실물 화면이 돌고 기운다 (11/02) — [ISSUES.md](#doc-issues) 1절


<a name="doc-checklist--4-2-mirobot-실물"></a>

#### 4-2. Mirobot 실물

- [x] **손목 영상 256×256 으로** — D405 848×480 을 어떻게 줄일지(가운데 정사각형 자르기 → 줄이기 등)는 1번 카메라 맞추기 결과를 따른다.
  Panda 손목 카메라 기준은 fovy 75°, 파지점에서 접근축 뒤로 9.7 cm · 옆으로 5 cm ([panda_cameras/cameras.json](panda_cameras/cameras.json))
  → 동료: 색 보정 → 가운데 정사각형 → 256 (11/01 확인)
- [x] **외부 영상** — `agentview_rgb` 는 3-2 시뮬 따라가기의 렌더링이다. 4-1 과 같은 장면·카메라라 Panda 시뮬 데이터와 외부 영상의 분포가 같다
  → **해당 없음 (11/01)** — 학습은 손목만. 동료 HDF5 는 `agentview_rgb` 를 손목 영상과 같은 데이터로 둔다
- [x] **RGB 순서** — OpenCV 로 읽은 프레임은 BGR 이라 바꾼다 ([../W5/D405_LIBERO_CAMERA.md](../W5/README.md#doc-d405-libero-camera) 2.3절)
  → 동료: RGB (11/01 확인)
- [x] **원본 uint8 vs JPEG** — 로더는 둘 다 읽는다. 원본은 두 카메라 × 256×256×3 = 한 칸 384 KB, 300 칸이면 약 118 MB. LIBERO 재생성은 JPEG 95. action plan 은 uint8
  → 원본 uint8 (동료, 11/01)
- [x] **`actions`·`robot_states`** — 3-2 의 결과. `robot_states` = [손가락 B' 2, 실물 위치 3, 실물 쿼터니언 `xyzw` 4], `actions` = 시뮬 따라가기의 action
  → 동료 파이프라인. 손가락만 0.0140 으로 고친 사본 `data/hdf5_mix/mirobot_real/` (11/01)


<a name="doc-checklist--4-3-공통--파일폴더남길-것"></a>

#### 4-3. 공통 — 파일·폴더·남길 것

- [x] **파일 이름 = 지시문** — 지시문 하나에 파일 하나, 그 안에 `demo_0`, `demo_1`, …
  예: `MIROBOT_SCENE1_pick_up_the_red_block_on_the_table_demo.hdf5` → "pick up the red block on the table".
  **실행할 때 넣는 문장과 글자 하나까지 같아야 한다** — T5 임베딩을 문장으로 찾는다. 지금 W6 문장은 `tasks.py` "Pick up the red block on the table." (대문자·마침표),
  BDDL `:language` 는 마침표 없음이라 이미 둘이 다르다. 하나로 정한다
  → **`pick up the <색> block on the table` 로 확정** (10/29 사용자 결정). 로더가 파일 이름에서 그대로 되살린다.
  W6 `tasks.py`·BDDL 은 고치지 않고, 정책 실행 스크립트가 이 문장을 넘긴다 — [DATASET_HDF5.md](#doc-dataset-hdf5) 3절
- [ ] **폴더와 비율** — Panda 시뮬과 Mirobot 실물을 다른 폴더에 둔다. 로더는 step 단위로 고르게 뽑으므로 **90/10 은 에피소드 수가 아니라 step 수 비율**로 나온다.
  실물 에피소드가 더 길면(Mirobot 이 느리면) 실물 비중이 커진다. 5번과 맞춘다
  → 지금 데이터로 step 비율 Panda 13,141 : Mirobot 4,383 ≈ **75 : 25** (11/01). 5번과 맞춘다
  → `data/hdf5_mix/{panda_sim, mirobot_real}` 로 합쳤다. 1차는 75:25 그대로 (11/02, 임의 판단) — [FINETUNE.md](#doc-finetune) 2절
- [ ] **no-op 거르기** — LIBERO 재생성 데이터는 위치·회전 칸이 모두 0 에 가깝고(문턱 1e-4) 그리퍼가 앞 step 과 같은 action 을 뺐다 (`regenerate_libero_dataset.py:89, 209`).
  우리도 같은 규칙을 쓸지. 시뮬 pick up 의 grasp 단계, 실물에서 멈춰 있는 칸이 영향을 받는다
  → Panda 90개는 이 규칙으로 0개 (10/29). **지금은 거르지 않고, Mirobot 데이터를 만든 뒤 비율을 보고 정한다** (10/29 사용자 결정)
- [ ] **더 남길 것** — 로더는 안 읽지만 상위집합 기록 원칙([계획 6절](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md#로깅-스키마-상위집합-기록-원칙))대로
  `obs/joint_states`, `obs/ee_states`, Mirobot 원본 값(Cartesian mm·deg, 관절각, `M4 S`, 시각), seed, 시뮬·실물 성공 여부, 따라가기 오차를 같이 남길지
  → Panda 시뮬은 `obs/joint_states`·`gripper_states`·`ee_states`, `phases`, seed 를 남긴다 (10/29, 임의 판단). Mirobot 쪽은 실물 때
- [ ] **저장 위치** — `data/` 아래 (git 제외, `*.hdf5` 도 제외). HDF5 는 커밋하지 않고 만드는 스크립트를 남긴다 (`tools/demos_to_hdf5.py` 와 같은 원칙)
  → 10/29 `.gitignore` 에서 `data/` 제외 줄이 빠져 `data/` 가 git 에 올라간다(`*.hdf5`·`*.mp4` 는 그대로 제외) (11/01 확인)
  → `data/hdf5_mix/` 의 json·pkl·log(약 3.2 MB)도 git 에 잡힌다 — 커밋하지 않았다, 미정 (11/02) — [FINETUNE.md](#doc-finetune) 2-4절


<a name="doc-checklist--4-4-로딩-검증"></a>

#### 4-4. 로딩 검증

- [x] **Cosmos 로더로 읽기** — `LIBERODataset(data_dir=…)` 로 에피소드 수, step 수, 지시문 목록(`unique_commands`), 한 칸의 모양을 확인한다.
  `t5_text_embeddings_path=""` 면 만드는 데까지는 T5 없이 된다
  → **`tools/check_cosmos_dataset.py` (10/29).** 에피소드 6, step 880, 지시문 3개, 샘플 모양 정상 (T5 는 가짜) — [DATASET_HDF5.md](#doc-dataset-hdf5) 5·6절
  → 손목 전용 설정으로 Panda 90개(30.2 mm) 읽힘, 공식 LIBERO 통계 (11/01) — [DATASET_HDF5.md](#doc-dataset-hdf5) 6-4절
- [x] **T5 임베딩** — 우리 지시문은 기존 `libero_t5_embeddings.pkl` 에 없다. 새로 만들려면 `google-t5/t5-11b` 인코더가 필요하다 (`get_t5_emb.py:25`).
  **크기가 커서 받기 전에 확인한다**
  → 동료가 T5-11B 로 파랑 문장 임베딩을 만들었다 (서버 HF 캐시 43 GB, 10/30). 빨강·초록 문장은 아직
  → **세 문장 `data/hdf5_mix/t5_embeddings.pkl`** (11/02, 받은 것 없음, 파랑은 동료 것과 같음) — [FINETUNE.md](#doc-finetune) 2-2절
- [x] **`dataset_statistics.json`** — `data_dir` 에 처음 한 번 계산해 저장하고 다음부터는 읽기만 한다. **데이터를 바꾸면 지워야 다시 계산된다.**
  Panda·Mirobot 이 한 통계로 정규화된다 — 5번과 공유
  → **우리 데이터로 계산하면 회전 action 이 x·z 약 29–32배, y 약 5배 크게 펴지고, 쿼터니언 칸은 작은 흔들림이 부풀려진다** (10/29, 90개 기준).
  우리 값은 LIBERO 통계 범위 안이라 LIBERO 통계를 그대로 쓸 수 있다. 5번과 정한다 — [DATASET_HDF5.md](#doc-dataset-hdf5) 7절
  → **공식 LIBERO 통계로** (동료 파이프라인, 11/01 확인) — 체크포인트와 같은 뜻을 유지하고 상수 칸의 0 나누기도 피한다 — [DATASET_HDF5.md](#doc-dataset-hdf5) 7절
- [x] **되돌려 보기** — HDF5 에서 에피소드 하나를 꺼내 두 카메라 그림 + Proprio 숫자 + action 을 영상으로 만든다 (3-3 과 같은 영상을 HDF5 에서)
  → **`tools/hdf5_to_mp4.py` (10/29).** 색마다 무작위 2개를 서버 `docs/W9/hdf5_check/` 에 (git 제외) — [DATASET_HDF5.md](#doc-dataset-hdf5) 6-3절


<a name="doc-checklist--5-미팅에-가져갈-질문"></a>

### 5. 미팅에 가져갈 질문

- ~~외부 영상을 시뮬로 채우는 것~~ → 11/01 학습은 손목만으로 정해 해당 없음. 대신 **손목만 쓰면 출발 체크포인트(두 시점)와 입력 순서가 달라진다** — 보고서에 적을지
- 90/10 은 에피소드 비율인가 step 비율인가 — 지금 데이터로는 step **75 : 25** (4-3). 1차 파인튜닝은 그대로 돌렸다 (11/02)
- ~~정규화 통계~~ → 공식 LIBERO 통계로 (동료 파이프라인, 11/01)
- ~~Panda 시뮬 HDF5 와 라벨 만들기는 누가~~ → Panda 는 우리, Mirobot 라벨은 동료 파이프라인 (11/01)
- **학습 단계** — 실물 빨강·초록이 오기 전에 1단계(파랑만: Panda 파랑 90 + Mirobot 10, 파이프라인·집기 확인)를 먼저 돌릴지, 세 색이 모이면 2단계(언어 준수율)로 갈지
  → 1차는 **Panda 세 색 90 + Mirobot 파랑 10** 으로 돌렸다 (11/02 사용자 방향) — [FINETUNE.md](#doc-finetune). 빨강·초록 실물이 오면 2차

---

<a name="doc-worklog"></a>

## W9 작업 기록


> **기록** · 확인 2026-10-29
> W9 에 한 작업의 시간 순서 목차. 항목마다 왜 · 한 것 · 대표 결과 · 자세한 문서 링크. 할 일과 상태는 [CHECKLIST.md](#doc-checklist).

**적는 기준** — "나중에 이 결과를 다시 만들거나, 왜 이렇게 됐는지 설명해야 할 때 필요한가" (10/29 정함).

- 항목 하나 = 작업 단계 하나, 3–5줄. 차례대로 **왜**(이 작업이 필요했던 이유·배경) · **한 것**(1–2줄) · **대표 결과** · **자세한 문서** 링크
- 자세한 설명 — 무엇을 하는지, 왜 이렇게 설계했는지, 선택지와 결정(임의 판단 표시), 실행법, 결과 표 — 은 **주제 문서**에 둔다.
  주제 문서는 작업 단계마다가 아니라 **주제마다** 만든다. 이 목차 한 항목(약 10줄)에 안 들어가거나, 선택지 비교·결정이 있거나,
  다른 주차·담당이 다시 찾아볼 내용일 때
- 찾아본 과정, 바로 고친 사소한 실수, 다른 문서가 주인인 사실은 적지 않는다

| 주제 문서 | 다루는 것 |
| --- | --- |
| [DATASET_HDF5.md](#doc-dataset-hdf5) | Cosmos LIBERO 형식, 짝 맞추기, 파일 이름 = 지시문, HDF5 도구 두 개, 시험판 결과, 정규화 통계 |
| [FOLLOW.md](#doc-follow) | (나) 방식을 고른 이유, 한 칸 앞 목표, proprio 변환(B'), 따라가기 오차와 남은 결정 |
| [MIROBOT_DATA_COLLECTION.md](#doc-mirobot-data-collection) | 실물 D405 색 보정·촬영·시간 정렬·학습용 데이터 변환과 실측 검증 |

---


<a name="doc-worklog--1029-1-panda-시뮬-pick-up--libero-형식-hdf5-도구"></a>

### 10/29 1. Panda 시뮬 pick up → LIBERO 형식 HDF5 도구

- **왜** — W6 pick up 은 화면 표시와 손 좌표 JSONL 만 남겼고, Cosmos 가 학습할 때 읽는 형식으로 저장하는 기능이 없어서 만들었다
- **한 것** — `tools/pickup_to_hdf5.py`. pick up 을 돌리며 칸마다 두 카메라·`robot_states`·action 을 모아 HDF5 로 쓴다. 성공한 에피소드만
- **결과** — 관측은 action 을 넣기 전 것과 짝짓는다 (W6 `on_step` 을 한 칸 밀어서)
- **문서** — [DATASET_HDF5.md](#doc-dataset-hdf5) 2·4절


<a name="doc-worklog--1029-2-시험판-6개-만들고-확인"></a>

### 10/29 2. 시험판 6개 만들고 확인

- **왜** — 90개를 뽑기 전에 형식·짝·영상 방향이 맞는지 작은 묶음으로 먼저 보려고
- **한 것** — 3색 × seed 0–1
- **결과** — 6/6 성공, 에피소드 하나에 약 57 MB. 짝 상관 0.95–0.98 (한 칸 밀면 0.77–0.94)
- **문서** — [DATASET_HDF5.md](#doc-dataset-hdf5) 6절


<a name="doc-worklog--1029-3-cosmos-로더로-시험판-읽기"></a>

### 10/29 3. Cosmos 로더로 시험판 읽기

- **왜** — 형식 표대로 썼어도 실제 학습 코드가 읽는지는 로더로 읽어 봐야 알고, 파일 이름 규칙·정규화처럼 표에 안 보이는 것이 있어서
- **한 것** — `tools/check_cosmos_dataset.py`. 학습 설정과 같은 인자로 `LIBERODataset` 을 만든다 (T5 는 가짜)
- **결과** — 6 에피소드 · 880 step · 지시문 3개 정상. **정규화 통계 문제 발견** — 우리 통계로는 회전 action 이 x·z 약 36–39배 크게 펴진다 (5번과 정할 일)
- **문서** — [DATASET_HDF5.md](#doc-dataset-hdf5) 5·7절


<a name="doc-worklog--1029-4-실물-자세--proprio-9칸-변환-묶음-a"></a>

### 10/29 4. 실물 자세 → proprio 9칸 변환 (묶음 A)

- **왜** — Mirobot 에피소드 proprio 를 실물 기록에서 만들기로 했는데(10/28), 변환 계산이 `poses_to_gcode` 안에 묶여 있었고 자세(쿼터니언) 왕복은 확인한 적이 없어서
- **한 것** — `common/proprio.py` (B' 손가락 포함), `tests/test_proprio.py`
- **결과** — W6 실제 파일 쌍 왕복 위치 최대 0.0112 mm · 자세 0.0070° · 부호 모두 같음. 테스트 6개 통과
- **문서** — [FOLLOW.md](#doc-follow) 3절


<a name="doc-worklog--1029-5-시간-기준-따라가기--간단한-버전-시험-묶음-b"></a>

### 10/29 5. 시간 기준 따라가기 — 간단한 버전 시험 (묶음 B)

- **왜** — (나) 방식은 시뮬이 실물을 늦게 따라가면 외부 영상과 손목 영상이 어긋나는데, 그 크기를 모르면 방식을 확정할 수 없어서
- **한 것** — scratchpad 시험 코드. 가짜 실물 기록(10/5 실측대로 2.34배 느림, 약 10 Hz)을 시뮬 Panda 가 한 칸 앞 목표로 따라간다
- **결과** — 위치 최대 8.2 mm(움직일 때), 집는 순간 2.2 mm, 자세 0.68°. 남은 결정 세 가지 (충분한가 · 도구 자리 · 실행 환경)
- **문서** — [FOLLOW.md](#doc-follow) 4·5절


<a name="doc-worklog--1029-6-panda-시뮬-90개-생성-성공-판정에서-다른-블록-1-cm-조건-빼기"></a>

### 10/29 6. Panda 시뮬 90개 생성, 성공 판정에서 "다른 블록 1 cm" 조건 빼기

- **왜** — 파인튜닝에 Panda 90개가 필요하고, 도구가 몇 분이면 만들어서 미리 만들어 두기로 했다 (1번 환경 수정 뒤 같은 명령으로 다시 만든다).
  성공은 "원하는 블록을 집어 들었는가" 면 충분하고, 다른 블록 조건은 근거가 약했다 (사용자 결정)
- **한 것** — `pickup_to_hdf5` 에 `--count`(색마다 성공 N 개까지 seed 를 이어 감)와 `target_picked`(다른 블록 조건을 뺀 성공 판정) 추가. `--count 30` 실행
- **결과** — 90/90 성공(seed 0–29), 4.9 GB. 같은 seed 의 세 색은 첫 화면이 같다(30/30). 다른 블록 최대 4.3 mm. 로더로 13,140칸 읽힘
- **문서** — [DATASET_HDF5.md](#doc-dataset-hdf5) 4절(성공 판정)·6-2절·7절


<a name="doc-worklog--1029-7-hdf5-에피소드를-mp4-로-꺼내-확인"></a>

### 10/29 7. HDF5 에피소드를 mp4 로 꺼내 확인

- **왜** — 만든 에피소드가 정상인지 사람이 눈으로 보고 싶었는데, `pickup_to_hdf5` 는 프레임을 HDF5 에 바로 넣어 볼 영상이 없어서
- **한 것** — `tools/hdf5_to_mp4.py`. 색마다 무작위 2개(난수 seed 20261029)를 외부·손목 나란히 20 fps mp4 로
- **결과** — `docs/W9/hdf5_check/` 6개 (red 14·17, green 7·20, blue 11·14). red 14 와 blue 14 는 같은 배치에서 각자 지시한 색을 잡는다
- **문서** — [DATASET_HDF5.md](#doc-dataset-hdf5) 6-3절


<a name="doc-worklog--1029-8-따라가기-결정-세-가지-venv-에서-panda-도구-확인"></a>

### 10/29 8. 따라가기 결정 세 가지, `.venv` 에서 Panda 도구 확인

- **왜** — 정식 따라가기 도구를 만들기 전에 방식·자리·실행 환경을 정해야 했다 (묶음 B 의 판단 지점)
- **한 것** — 사용자 결정: 간단한 버전으로 가고 10/5 실물 기록으로 확인(부족하면 스텝마다 정확한 action), 새 도구 파일, 실행 환경 `.venv`.
  `pickup_to_hdf5` 를 `.venv` 에서 돌려 conda `libero` 결과와 비교
- **결과** — `.venv` 에서 정상(145칸 성공). 두 환경 차이: 손 위치 최대 0.016 mm, 외부 영상 픽셀 0.037% · 손목 0.247% 가 다르다 — 한 환경으로 맞추는 근거
- **문서** — [FOLLOW.md](#doc-follow) 5절, CHECKLIST 0절 결정 표


<a name="doc-worklog--1029-9-데이터-결정-네-가지"></a>

### 10/29 9. 데이터 결정 네 가지

- **왜** — Panda 90개를 최종 형태로 굳히려면 잠정으로 둔 값(지시문·배분·no-op)과 W6 판정 처리를 정해야 했다
- **한 것** — 사용자 결정: W6 `pickup.py` 판정은 그대로, 지시문 `pick up the <색> block on the table`, 색마다 30개·seed 0–29 공유, no-op 은 Mirobot 데이터를 보고
- **결과** — 지금 90개가 그대로 맞다 (다시 만들 것은 1번 환경 수정 뒤 `.venv` 로 한 번)
- **문서** — [DATASET_HDF5.md](#doc-dataset-hdf5) 3·4절, CHECKLIST 0절 결정 표


<a name="doc-worklog--1029-10-따라가기-도구-follow_record-묶음-c"></a>

### 10/29 10. 따라가기 도구 `follow_record` (묶음 C)

- **왜** — Mirobot 에피소드의 외부 영상·action·proprio 를 만드는 정식 도구가 필요했다 (결정: 새 파일, `.venv`). 손목 영상 없이 만들 수 있다
- **한 것** — `tools/follow_record.py`. 가짜 기록과 `run_gcode` 기록을 같은 모양으로 읽어 시뮬 Panda 가 한 칸 앞 목표로 따라가고, 칸마다 외부 영상·action·proprio·오차를 HDF5 로
- **결과** — 가짜 기록으로 시험 코드와 같은 결과 (위치 최대 8.17 mm, 자세 0.68°, 시뮬 집기 성공)
- **문서** — [FOLLOW.md](#doc-follow) 4-2절


<a name="doc-worklog--1029-11-105-실물-기록으로-따라가기-오차-측정"></a>

### 10/29 11. 10/5 실물 기록으로 따라가기 오차 측정

- **왜** — 가짜 기록은 시뮬 궤적을 늘린 것이라 실물의 가속·멈춤이 없다. 결정 1(간단한 버전이면 충분한가)과 7(no-op)을 실물로 확인하기로 했다
- **한 것** — 사용자가 노트북의 `gcode_run.zip` 을 서버로 옮겼고(41개), 10/5 `--stream` 기록(서랍 궤적, 135 s, 11.3 Hz)을 따라가게 했다
- **결과** — 위치 평균 3.4 · 최대 15.9 mm, 자세 최대 7.2°, no-op 0. **오차는 늦음 약 0.14 s 로 속도에 비례**. 그리고 `run_gcode` 로는 pick up 을 상태 기록하며 연속으로 보낼 방법이 없다
- **문서** — [FOLLOW.md](#doc-follow) 4-3·4-4절


<a name="doc-worklog--1029-12-d405-실촬영-색-보정-추가-개선"></a>

### 10/29 12. D405 실촬영 색 보정 추가 개선

- **왜** — 색상표 원본의 암부 클리핑을 해결한 뒤, 재촬영 평균 4.64·최대 9.56의 색 오차를 더 줄이기 위해.
- **한 것** — 16개 카메라 설정 추가 비교, 선형·affine·root-polynomial 모델 비교, 지각 오차와 출력 여유 제약을 넣은 affine v2 지원. 24회 패치 교차검증과 별도 재촬영으로 확인.
- **결과** — 기본 프로필을 교체하고 직전 버전을 보관. 센서 원본 클리핑 기준은 유지. 현재 수치·색역 한계·검증 범위·파일 위치는 아래 주제 문서에 기록.
- **문서** — [MIROBOT_DATA_COLLECTION.md](#doc-mirobot-data-collection) 3절.


<a name="doc-worklog--1101-13-동료-작업-확인--녹화-10개와-hdf5학습-검증"></a>

### 11/01 13. 동료 작업 확인 — 녹화 10개와 HDF5·학습 검증

- **왜** — 동료가 맡은 부분(1·2번)을 끝냈다고 해서, 받은 기록 확인 기준(CHECKLIST 2절)과 우리 결정(0절)에 맞는지 봤다
- **한 것** — 10/29–11/01 커밋(파일 586개)과 [Mirobot 촬영 → Cosmos Policy LIBERO 학습 데이터](#doc-mirobot-data-collection), 녹화 10개, HDF5 10개를 확인. 1·2번을 넘어 3·4번(정렬·HDF5)과 5번 준비(T5, 학습 1회)까지 되어 있다
- **결과** — 기록 형식은 대체로 충족(같은 시계, 노출 고정, 그리퍼 시각; 상태 16–17 Hz, 프레임 10–11 fps). **우리 결정과 다른 점 셋**: 외부 영상 없이 손목만 학습, Mirobot 파란 블록 10개만, 블록 배치 미기록이라 시뮬 성공 판정 없음.
  저장소: `docs/meetings/2026-10-28.md` 에 충돌 표시가 커밋됨(9021745), `gcode_run.zip` 이 맨 위에 커밋됨
- **문서** — [MIROBOT_DATA_COLLECTION.md](#doc-mirobot-data-collection), CHECKLIST 0·2절


<a name="doc-worklog--1101-14-학습-카메라를-손목만으로--panda-90--mirobot-10"></a>

### 11/01 14. 학습 카메라를 손목만으로 — Panda 90 + Mirobot 10

- **왜** — Mirobot 녹화 10개가 블록 배치를 기록하지 않아 시뮬 외부 영상을 실물 장면과 맞출 수 없다. 카메라 구성이 다르면 한 학습에서 섞을 수 없다
- **한 것** — 사용자 결정: 둘 다 손목만 (10/28 "외부 영상 = 시뮬" 대신). Panda 90개를 손목 전용 설정으로 로더에 읽혀 확인
- **결과** — 손목만: video 25프레임(손목 2 · action 3 · value 6칸), 두 시점: 33프레임(외부 3 · action 4 · value 8칸). Panda 90개는 다시 만들지 않아도 된다
- **문서** — [DATASET_HDF5.md](#doc-dataset-hdf5) 0절, CHECKLIST 0절 결정 표, [FOLLOW.md](#doc-follow) 머리


<a name="doc-worklog--1101-15-panda-90개를-블록-302-mm-로-다시-생성"></a>

### 11/01 15. Panda 90개를 블록 30.2 mm 로 다시 생성

- **왜** — 시뮬 블록 40 mm 는 실물 크기를 정하기 전 값이었다. 실물 20 mm 를 배율 0.663 으로 키우면 30.2 mm 다 (W5 규칙 "크기 = 실물 ÷ s")
- **한 것** — `pickup_to_hdf5` 에 `--block-mm`(기본 20 ÷ 0.663, W6 값은 그대로) 추가, `.venv` 에서 90개 생성, 옛 40 mm 데이터는 보관 폴더로
- **결과** — 90/90 성공, 손목 전용 로더 확인. **"잡음" 손가락 값 0.0191 → 0.0140** — 동료 Mirobot 데이터(0.0191)와 달라진다 (다음 결정)
- **문서** — [DATASET_HDF5.md](#doc-dataset-hdf5) 4·6-4절


<a name="doc-worklog--1101-16-b-잡음-손가락-값-00191--00140-mirobot-10개-사본"></a>

### 11/01 16. B' "잡음" 손가락 값 0.0191 → 0.0140, Mirobot 10개 사본

- **왜** — Panda 블록을 30.2 mm 로 바꾸자 "블록을 잡았을 때" 손가락 값이 0.0140 이 됐는데, 동료 Mirobot 데이터는 0.0191 이라 같은 상황이 다른 숫자로 들어간다 (사용자 결정: 고친다)
- **한 것** — `common/proprio.py` 잡음 값 0.0140, 식을 끝점이 정확한 꼴로. `tools/rewrite_fingers.py` 로 동료 HDF5 10개의 손가락 2칸만 다시 계산한 사본 (원본은 그대로)
- **결과** — `data/hdf5_mix/mirobot_real/` 10개, 손가락 0.0140–0.0398. 다른 데이터는 원본과 같다. 테스트 6개 통과
- **문서** — [FOLLOW.md](#doc-follow) 3-1·3-4절


<a name="doc-worklog--1101-17-실물-빨강초록-녹화와-블록-위치-기록-요청-문서-최신화"></a>

### 11/01 17. 실물 빨강·초록 녹화와 블록 위치 기록 요청, 문서 최신화

- **왜** — 실물 Mirobot 데이터가 파랑뿐이라 Panda(세 색)와 합쳐도 "모눈 종이(실물) = 파랑" 지름길이 생겨 실물 언어 준수율이 무너질 수 있다. 장면 맞추기만으로는 손가락 모양 등으로 실물을 구분할 수 있어 못 막는다
- **한 것** — 2번에 메일로 요청: 빨강·초록 10개씩, 모든 녹화에 블록 위치(`layout.json` + 사진), `--color` 를 실제 색으로, (선택) 같은 배치에서 색만 바꿔 찍기. CHECKLIST 를 11/01 상태로 고침(완료 36 · 남음 10)
- **결과** — 녹화를 기다린다. 그동안 할 수 있는 것: 장면 맞추기(바닥·블록 색), 합친 데이터·빨강·초록 T5, 시계 오차 실측
- **문서** — CHECKLIST 0절 "11/01 현황"·2절 녹화 요청, [DATASET_HDF5.md](#doc-dataset-hdf5) 7절


<a name="doc-worklog--1102-18-실물-녹화에-남은-것-확인-pick-up-정교화블록-좌표-결정"></a>

### 11/02 18. 실물 녹화에 남은 것 확인, pick up 정교화·블록 좌표 결정

- **왜** — 실물 녹화에 그리퍼·관절·블록 위치가 남았는지 확인하다가, 실물은 비뚤어지거나 붙은 블록도 집는데 Panda 90개는 반듯하고 떨어진 배치뿐이라는 차이가 보였다
- **한 것** — 영상1–10 의 로봇 기록·손목 첫 프레임 확인, W6 붙은 블록 시험(10/7)과 비교. 사용자 결정: 블록 좌표는 계속 기록(변환 코드 검사용 정답), pick up 정교화는 장면 맞추기와 함께 다음 생성 (지금 90개 먼저)
- **결과** — 그리퍼는 명령만, 관절 각도·`Pump PWM` 은 저장 안 됨(응답에는 있음), 보고 손 방향(A·B·C)은 10개 모두 0°(평행 이동만), 첫 프레임에 세 블록·눈금이 보인다. `영상N.mp4` 는 `mp4v` 코덱이라 VS Code 에서 재생 안 됨(H.264 사본으로 확인)
- **문서** — [ISSUES.md](#doc-issues) 2–4절 (처음엔 DATASET_HDF5 8절에 적었다가 19 에서 옮김), CHECKLIST 0절 결정 표·2·3-1·3-3·4-1절


<a name="doc-worklog--1102-19-mirobot-손목-화면이-돌고-기운다--걸리는-점-문서"></a>

### 11/02 19. Mirobot 손목 화면이 돌고 기운다 — 걸리는 점 문서

- **왜** — Mirobot 영상에서 보고 자세 A·B·C 는 0° 그대로인데 손목 화면이 옆으로 가면 돌고 내려가면 기울었다. Panda 손목 영상은 그렇지 않아 섞을 때 걸린다
- **한 것** — 학습 입력 손목 영상 비교 그림(`wrist_camera/compare_views.py`), Panda 손 방향 변화 집계, 설치 사진 확인. 걸리는 점을 한 문서로 모으고 DATASET_HDF5 8절 내용을 옮김 (사용자 지시). 사용자 결정: 합쳐서 1차 파인튜닝까지 먼저
- **결과** — Panda 손가락 방향 변화 최대 0.40°. Mirobot 화면은 옆 이동에 따라 돌고 집게가 화면에서 움직인다 → 카메라가 집게가 아닌 팔 부품에 달린 것으로 추정(확인 안 함). 해결은 1차 파인튜닝 결과를 보고 (사용자)
- **문서** — [ISSUES.md](#doc-issues) 0·1절, 그림 [wrist_camera/compare_views.jpg](wrist_camera/compare_views.jpg)


<a name="doc-worklog--1102-20-1차-파인튜닝-데이터-준비--panda-90--mirobot-10"></a>

### 11/02 20. 1차 파인튜닝 데이터 준비 — Panda 90 + Mirobot 10

- **왜** — 실물 빨강·초록 녹화는 시간이 걸린다. 사용자 방향(19)대로 지금 데이터로 1차 파인튜닝까지 먼저 가려면 두 데이터를 한 폴더로 합치고 세 문장 T5 가 있어야 한다. 동료 학습은 1회 갱신 점검뿐이었다
- **한 것** — `data/hdf5_mix/` 에 Panda 래퍼(`tools/wrap_hdf5.py`, 동료 `observation_mode` 검사 때문에 심볼릭 링크 대신 — 임의 판단) + Mirobot 사본, 공식 LIBERO 통계, T5 세 문장. 로더 검사, 학습 설정 확인(`--dryrun`), 평가 경로 조사
- **결과** — 에피소드 100, step 17,524 (Panda 75% : Mirobot 25%, 1차는 그대로), `training_ready`. 정책을 돌려 볼 평가 도구는 시뮬·실물 모두 아직 없다
- **문서** — [FINETUNE.md](#doc-finetune) 2·7절, CHECKLIST 4-3·4-4절


<a name="doc-worklog--1102-21-d405-장착-확인-동료-보충-전달-방식"></a>

### 11/02 21. D405 장착 확인, 동료 보충 전달 방식

- **왜** — 손목 화면이 돌고 기우는 원인(19)이 카메라 장착 위치로 추정됐지만 사진으로 확인하지 않았다. 빨강·초록 녹화 전에 동료에게 전할 보충(좌표 기준 등)도 남아 있었다
- **한 것** — 사용자가 찍어 온 장착 사진 확인, 문서용으로 줄여 저장. 사용자 결정: 좌표 기준·배치·0.0140 알림·`--color` 는 대면으로, `?` 응답 원문 저장은 답장 메일로
- **결과** — D405 는 팔뚝(손목 관절 J5 앞)의 브래킷에 **고정**, 집게와 따로 → 원인 A 확인. 화면 회전 = J1 같은 정량 확인과 브래킷 치수는 아직
- **문서** — [ISSUES.md](#doc-issues) 1-2·1-3·1-5·3·4절, 사진 [wrist_camera/d405_mount.jpg](wrist_camera/d405_mount.jpg)


<a name="doc-worklog--1102-22-gpu-시간-측정과-본학습-시작"></a>

### 11/02 22. GPU 시간 측정과 본학습 시작

- **왜** — 본학습 step 수와 GPU 수를 정하려면 step 당 시간을 알아야 했다. GPU 작업은 사용자가 tmux 에서 GPU 를 골라 직접 실행한다 (사용자 요청)
- **한 것** — 20 step 측정을 GPU 2개·4개로 한 번씩. 사용자 결정: **GPU 2개 · 2000 step** (1000·2000 체크포인트를 비교, warmup 1000 step). 사용자가 본학습 시작
- **결과** — 2개 5.9 s/step(초당 2.7 샘플), 4개 15.8 s/step(2.0 샘플) — 4개가 약 25% 느리다. 본학습은 10:47 시작, 1000 step 12:30 전후·2000 step 14:10 전후 예상. 성능은 아직
- **문서** — [FINETUNE.md](#doc-finetune) 3–6절, CHECKLIST 0절 결정 표

---

<a name="doc-colorchecker-mini"></a>

## Calibrite ColorChecker Classic Mini로 D405 색 보정하기


색 보정부터 자동 번호 촬영·데이터 변환까지 한 번에 진행하려면 [통합 수집 가이드](#doc-mirobot-data-collection)를 따릅니다. 아래는 직접 출력 이름을 지정하는 상세 예시입니다. 정상 촬영 종료 시 MP4가 자동 생성되므로 `preview` 명령은 MP4가 없을 때만 실행합니다.

현재 `classic_mini.json`은 실촬영 검증을 마친 affine v2 프로필입니다. 아래 18패치 추정·6패치 holdout 설명은 기본 matrix v1 모드에 해당합니다. 새 affine 프로필 생성은 `fit --model affine`을 사용하며, 24회 leave-one-patch-out 교차검증 후 전체 24패치로 추정합니다. 현재 수치와 재촬영 방법은 통합 가이드 3절을 따르고, 같은 카메라(시리얼 `262422272124`)라면 기존 프로필을 다시 만들 필요는 없습니다. **다른 D405에서는 이 프로필이 거부되므로** 2~4절로 그 카메라 전용 프로필을 새로 만듭니다(예: 팀원 A 노트북, [부록 C](#doc-colorchecker-mini--%EB%B6%80%EB%A1%9D-c-team-a-notebook--%EC%B9%B4%EB%A9%94%EB%9D%BC-%EC%B4%AC%EC%98%81-%EC%A0%84%EC%9A%A9)).

**사용할 순서: 색상표 촬영 → 네 모서리 선택 → 보정 확인 → 같은 설정으로 키보드 조작·학습 영상 수집.**
여기서 말하는 색상표는 가지고 계신 **Calibrite ColorChecker Classic Mini, 24패치**입니다. OpenCV `applyColorMap`이나 깊이 영상의 가짜 색상은 사용하지 않습니다.


<a name="doc-colorchecker-mini--1-촬영-준비--로컬-windows-노트북"></a>

### 1. 촬영 준비 — [로컬: Windows 노트북]

1. 학습 영상을 모을 때 쓸 조명·카메라 장착 위치·해상도를 먼저 정합니다.
2. 블록이 놓일 위치에 ColorChecker를 놓습니다. 조명은 고르게 비추고 반사광·그림자·집게 가림을 피합니다.
3. 표가 화면에서 충분히 크게 보이도록 합니다. 가능한 한 정면에서 찍고, 색 패치가 흐리거나 하얗게 날아가지 않게 합니다.
4. 표의 **갈색 피부 패치가 왼쪽 위, 흰색 패치가 왼쪽 아래, 검정 패치가 오른쪽 아래**로 보이게 놓습니다. 가로 6칸 × 세로 4칸입니다.
5. RealSense Viewer를 닫습니다. 수집 프로그램과 카메라를 동시에 열 수 없습니다.

Mini는 표준 Classic 24패치 배열의 소형 제품입니다. 기준값은 동봉한 `d405/classic_reference.json`에 있으며, X-Rite의 **2014년 11월 이후 Classic** Lab 기준값을 사용합니다. 오래된 X-Rite Mini를 재사용하는 경우 제조 시기·기준값이 같은지 확인하세요. 이 값은 개별 표의 실측값이 아니라 일반 기준값입니다.

출처: [Calibrite Classic Mini 제품 설명](https://calibrite.com/product/colorchecker-classic-mini/?noredirect=en-GB), [X-Rite 기준값·제조 시기 안내](https://www.xrite.com/service-support/new_color_specifications_for_colorchecker_sg_and_classic_charts), [원본 Lab 파일 미러](https://babelcolor.com/index_htm_files/ColorChecker24_After_Nov2014.txt).


<a name="doc-colorchecker-mini--2-색상표를-3초-촬영--로컬-windows-powershell"></a>

### 2. 색상표를 3초 촬영 — [로컬: Windows PowerShell]

이 문서의 1~6절은 D405가 연결된 **Windows 노트북에서 실행**합니다. 1~4절(색 보정)은 카메라만 있으면 되고, 5~6절(조작 녹화)은 D405와 Mirobot이 **같은 노트북**에 연결돼 있어야 합니다. 노트북의 시작 메뉴에서 PowerShell을 여세요. VS Code Remote의 <SERVER_HOST> 터미널은 서버 작업용입니다.

로컬 저장소는 `C:\mirobot-vla`라고 가정하며, 다르면 실제 경로로 바꿉니다. 팀원 A 노트북은 `C:\mirobot-vla`가 실제 저장소로 연결돼 있어 그대로 씁니다([부록 C](#doc-colorchecker-mini--%EB%B6%80%EB%A1%9D-c-team-a-notebook--%EC%B9%B4%EB%A9%94%EB%9D%BC-%EC%B4%AC%EC%98%81-%EC%A0%84%EC%9A%A9)).

최초 1회 설치합니다. `setup.ps1`은 Python 3.10 → 3.12 → 3.11 순서로 설치된 버전을 골라 `docs/W9/.venv`를 만듭니다(3.13 이상은 numpy 1.26.4 미지원).

```powershell
cd C:\mirobot-vla
powershell -ExecutionPolicy Bypass -File docs/W9/d405/setup.ps1
```

설치 스크립트가 D405를 조회합니다. 다시 확인하려면:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --list
```

연결된 D405 화면을 저장 없이 실시간으로 보려면 (`q`/`Esc`로 종료, `--depth`를 붙이면 깊이 영상도 옆에 표시, 옵션은 [부록 A](#doc-colorchecker-mini--%EB%B6%80%EB%A1%9D-a-%EC%8B%A4%EC%8B%9C%EA%B0%84-%EB%B3%B4%EA%B8%B0live-%EC%98%B5%EC%85%98)):

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.live
```

Windows에서 `RealSense devices: 0`이거나 프레임이 안 들어오면 [부록 B](#doc-colorchecker-mini--%EB%B6%80%EB%A1%9D-b-%EB%85%B8%ED%8A%B8%EB%B6%81%EB%B3%84-%EC%84%A4%EC%B9%98%EC%B9%B4%EB%A9%94%EB%9D%BC-%EB%AC%B8%EC%A0%9C-%ED%95%B4%EA%B2%B0)를 봅니다. D405가 조회되면 **ColorChecker를 3초 촬영**합니다.

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --out docs/W9/data/raw/chart_001 --seconds 3 --preview
```

결과는 로컬 저장소의 `docs/W9/data/raw/chart_001/`에 저장됩니다. 기존 폴더는 덮어쓰지 않으므로 재촬영은 `chart_002`처럼 새 이름을 사용합니다. 카메라가 여러 대면 `chart_270733_001`처럼 시리얼 끝자리를 넣어 구분합니다. 이 단계에서는 서버에 접속할 필요가 없습니다.

촬영 후 `rgb/00000010.png`를 열어 **색상표가 화면 가로의 1/3 이상**을 차지하는지 확인합니다. 표가 작으면(예: 가로 100px 정도) 패치 하나가 15px 안팎이라 모서리 클릭 오차에 색이 섞이므로, 표를 카메라 쪽으로 옮겨 다시 찍습니다.

프로그램은 자동 노출·화이트밸런스가 안정화될 시간을 주고, 지원하는 설정을 고정합니다. D405는 일반 웹캠과 센서 구성이 다르므로 센서 번호를 임의로 고르지 않고 지원 옵션을 조회합니다. 게인·감마 등 지원 설정도 기록하며 보정 프로필을 쓸 때 복원합니다.

색 보정에는 RGB PNG를 씁니다. 임의의 PNG가 필요하면 `rgb/00000010.png`처럼 녹화 중간 프레임을 고르세요. 흔들림·반사광이 있는 프레임은 제외합니다.


<a name="doc-colorchecker-mini--3-색상표의-네-모서리-선택--로컬-windows-powershell"></a>

### 3. 색상표의 네 모서리 선택 — [로컬: Windows PowerShell]

같은 로컬 PowerShell에서 실행합니다:

```powershell
cd C:\mirobot-vla
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.color_calibration fit --image docs/W9/data/raw/chart_001/rgb/00000010.png --camera-metadata docs/W9/data/raw/chart_001/metadata.json --out docs/W9/data/calibration/classic_mini.json --confirm-edition
```

`classic_mini.json`은 기존 카메라(`262422272124`)의 프로필입니다. **다른 카메라는 덮어쓰지 말고** `--out docs/W9/data/calibration/classic_mini_270733.json`처럼 시리얼 끝자리를 붙인 새 이름으로 만들고, 이후 `apply`·`--color-profile`에도 그 파일을 씁니다.

창이 뜨면 **색 패치 격자를 둘러싼 사각형**의 모서리를 순서대로 클릭합니다. 검은 카드 바깥 테두리나 로고 영역을 포함하지 마세요.

```text
① 왼쪽 위 ───────────────── ② 오른쪽 위
  갈색 피부 …                     …
  …                              …
  …                              …
  흰색       회색 …               검정
④ 왼쪽 아래 ───────────────── ③ 오른쪽 아래
```

클릭 순서는 **왼쪽 위 → 오른쪽 위 → 오른쪽 아래 → 왼쪽 아래**, 이후 `Enter`입니다. 잘못 선택하면 `r`, 취소는 `Esc`입니다. 표를 거꾸로 찍었다면 먼저 올바른 방향으로 다시 촬영하는 편이 쉽습니다.

코드는 원근을 보정한 뒤 각 패치 중앙 40% 영역의 RGB 중앙값을 읽습니다. 모서리의 검정 테두리·먼지 영향을 줄이기 위한 처리입니다. 패치가 과노출·암부 클리핑 상태면 프로필 생성을 거부합니다.

생성 파일:

```text
docs/W9/data/calibration/
  classic_mini.json             RGB 보정 행렬 + 카메라 설정 + 오차 보고서
  classic_mini.patches.png      패치 선택 영역 확인
  classic_mini.comparison.png   왼쪽 원본 / 오른쪽 보정 결과
```

`comparison.png`를 열어보세요. **먼저 `patches.png`가 6×4칸으로 정확히 잘렸는지** 확인해야 합니다. 패치 순서가 다르면 숫자만 좋아 보여도 잘못된 프로필입니다.


<a name="doc-colorchecker-mini--4-보정-결과-판단--로컬-windows-노트북"></a>

### 4. 보정 결과 판단 — [로컬: Windows 노트북]

보고서의 `heldout_mean_before`와 `heldout_mean_after`를 비교합니다. 계산에 쓰지 않은 6패치에서도 색 오차가 줄어야 프로필을 저장합니다. 오차는 **CIE76 ΔE**이며 CIEDE2000이 아닙니다.

보정 행렬은 나머지 18패치로 학습하는 선형광 RGB 3×3 행렬입니다. 기준 Lab(D50)을 Bradford로 D65에 맞춘 뒤 선형 sRGB에서 계산합니다. D405의 ISP RGB를 sRGB에 가까운 입력으로 해석하는 근사 방식이므로 센서 RAW 기반 정밀 프로파일과 같지는 않습니다. 관련 개념은 [OpenCV 색 보정 모델 안내](https://docs.opencv.org/4.8.0/d1/dc1/tutorial_ccm_color_correction_model.html)를 참고하세요.

실제로 확인할 것:

- 회색이 분홍·초록·파랑으로 치우치지 않는가.
- 빨강·초록·파랑 패치가 부자연스럽게 포화되거나 검게 뭉개지지 않는가.
- 흰색 패치의 질감이 남는가.
- 별도로 다시 촬영한 표와 실제 블록에서도 색이 안정적인가.

학습에 넣을 RGB 블록을 **[255,0,0] 같은 원색으로 강제 변환하지 않습니다.** 실제 색·명암·질감을 유지하며 카메라의 색 치우침을 줄이는 것이 목적입니다. 형광등/LED의 스펙트럼, 반사·그림자 차이는 한 행렬로 전부 해결할 수 없습니다.

다른 이미지에 직접 적용해 확인하려면 아래를 실행합니다. **3절 `fit`이 끝나 프로필 JSON이 생긴 뒤에만** 됩니다. 없으면 `FileNotFoundError: ...classic_mini....json`이 납니다. `chart_001`과 프로필 이름은 2·3절에서 실제로 쓴 이름으로 바꿉니다.

```powershell
cd C:\mirobot-vla
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.color_calibration apply --image docs/W9/data/raw/chart_001/rgb/00000020.png --profile docs/W9/data/calibration/classic_mini.json --out docs/W9/data/calibration/check_second_frame.png
```

<a name="doc-colorchecker-mini--5-inverse_kinematicspy로-조작하면서-녹화"></a>


<a name="doc-colorchecker-mini--5-inverse_kinematicspy로-조작하면서-녹화--로컬-windows-powershell"></a>

### 5. inverse_kinematics.py로 조작하면서 녹화 — [로컬: Windows PowerShell]

D405와 Mirobot USB 시리얼을 **둘 다 같은 Windows 노트북에 연결**합니다. 카메라와 로봇 기록이 한 프로그램의 같은 시계로 맞춰져야 6절 정렬이 됩니다. 카메라 전용 노트북(팀원 A 노트북)에서는 5~6절을 실행하지 않습니다. 실제 로봇 COM 포트를 확인하세요. D405는 RealSense SDK로 열며 COM 포트를 지정하지 않습니다.

```powershell
docs/W9/.venv/Scripts/python.exe -m serial.tools.list_ports -v
```

아래 `COM3`는 로봇 포트 예시입니다. 장치 관리자 또는 위 조회 결과에 맞춰 바꿉니다.

기존 조작 코드는 `robot/inverse_kinematics.py`입니다. **기존 동작 키를 사용하며, W9에서는 `--port`로 Windows 로봇 COM 포트를 지정**합니다. 녹화 시에만 W9 어댑터를 통해 같은 시리얼 연결에서 상태를 계속 받습니다. `inverse_kinematics.py`를 별도 터미널에서 동시에 실행하지 마세요.

아래 예는 **red / seed 2** 장면과 기존 좌표 변환을 사용합니다. 블록을 실제로 해당 보정·배치에 맞춰 놓아야 합니다. `mapping-gcode`는 좌표 변환 머리말만 사용하며 그 궤적은 실행하지 않습니다. reference는 시뮬 초기 자세·배치의 기준입니다.

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --teleop --out docs/W9/data/raw/red_s2_001 --color red --seed 2 --reference docs/W6/poses/pickup-red-s2.jsonl --mapping-gcode trajectories/2026_10_11-w6-pickup-red-s2-e5.gcode --color-profile docs/W9/data/calibration/classic_mini.json --initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0 --port COM3 --execute --preview
```

이 명령은 **원래 조작 코드를 실행하므로 시작 시 호밍·초기 위치 이동이 일어납니다.** 먼저 작업 공간을 준비하세요. `--execute` 없이 실행하면 실제 조작을 시작하지 않습니다. teleop에서도 `--port COM3`처럼 실제 로봇 포트를 지정합니다. Windows에서는 기존 `keyboard` 입력을 사용하므로 F8/F9와 조작 키를 누릅니다. 자동 G-code 수집기의 Z 하한 검사는 이 키보드 조작 모드에 적용되지 않습니다. 기존 조작 코드의 이동 범위를 사용합니다.

순서:

1. 실시간 미리보기를 보며 호밍·초기 이동이 완전히 끝나고 `READY`가 표시될 때까지 기다립니다. 이때까지 원본 프레임은 저장하지 않습니다.
2. 기존 `←` 키로 집게를 열어 초기 상태 S40을 맞춥니다. 필요하면 자세를 준비합니다.
3. **START REC 버튼 / F8**: 녹화·학습용 에피소드 시작.
4. 기존 키로 블록에 접근하고 **→** 키로 잡아 들어 올립니다. 실제 동작 키는 기존 코드 기준으로 `w/s`가 X, `a/d`가 Y입니다.
5. 들어 올린 상태를 약 1초 유지합니다.
6. **STOP REC 버튼 / F9**: 녹화·학습용 에피소드 종료. 미리보기는 계속 표시합니다.
7. **q**: 기존 조작 코드 종료·MP4 생성과 저장 완료. **기존 코드의 종료 호밍도 그대로 수행**됩니다. 종료 호밍은 프레임을 저장하지 않습니다.

한 번 실행에 F8/F9 구간 하나를 저장합니다. 다음 에피소드는 `red_s2_002`처럼 새로운 폴더로 다시 실행합니다. 미리보기 창의 `Esc`/터미널 `Ctrl+C`는 수집 중단이며 정상 완료로 표시되지 않습니다. 물리 비상정지를 대체하지 않습니다.

`--gripper-seconds 1.0`은 `gripper_openclose.mp4`에서 첫 번째 닫기·열기 한 쌍을 제외한 7회 동작의 측정 중앙값입니다. [측정 기록](#doc-gripper-calibration)을 참고하세요. 로봇 상태는 목표 20Hz이며, 실제 수신 속도·공백은 후처리 보고서에서 확인합니다.


<a name="doc-colorchecker-mini--원본과-보정-영상은-어떻게-저장되나"></a>

#### 원본과 보정 영상은 어떻게 저장되나

- `rgb/*.png`: 원본 RGB를 그대로 저장합니다.
- `color_profile.json`: 이 에피소드에 적용할 보정과 카메라 고정 설정을 복사합니다.
- 녹화 미리보기와 `review.mp4`: 보정한 RGB를 보여줍니다.
- `export_hdf5`: 프로필을 읽어 손목 RGB를 **한 번만** 보정하고 학습 HDF5에 넣습니다.
- 정책 실행 때도 `color_calibration.apply_rgb()`를 같은 crop·회전 전에 호출합니다.

조명·노출·화이트밸런스·게인·카메라를 바꾸면 색상표를 다시 찍고 새 프로필을 만드세요. 프로필은 카메라 시리얼·해상도·fps를 검사하고 저장된 설정을 복원합니다. 다른 카메라나 다른 해상도에는 그대로 쓰지 않습니다.


<a name="doc-colorchecker-mini--6-영상-검토시간-정렬까지-완료--로컬-windows-powershell"></a>

### 6. 영상 검토·시간 정렬까지 완료 — [로컬: Windows PowerShell]

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.preview docs/W9/data/raw/red_s2_001   # review.mp4가 없을 때만
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.prepare docs/W9/data/raw/red_s2_001
```

`preview`는 MP4가 이미 있으면 덮어쓰지 않고 `FileExistsError`로 멈춥니다. `prepare`는 로봇 기록이 있는 녹화만 받으며, 카메라만 촬영한 폴더는 `Need a complete camera + robot capture`로 거부합니다.

`prepare`는 F8~F9 구간만 0.05초 간격으로 맞춥니다. 초기·종료 호밍은 제외합니다. 이후 서버에서 [D405_GUIDE.md의 6번](#doc-d405-guide--6-%EC%84%9C%EB%B2%84%EC%97%90%EC%84%9C-%EC%99%B8%EB%B6%80-%EC%98%81%EC%83%81action-%EC%83%9D%EC%84%B1--hdf5), [학습 안내](#doc-d405-training)를 따릅니다.

현재 프로젝트는 외부 영상을 시뮬 Panda로 생성하므로, 자유 조작이 시뮬 작업 공간 밖으로 나가거나 실물 블록 배치가 다르면 변환이 거부될 수 있습니다. reference의 초기 배치와 좌표 보정을 맞춘 집기 에피소드를 수집하세요. 시뮬이 따라가며 같은 블록을 잡아 들 수 있어야 성공 데이터로 저장합니다.


<a name="doc-colorchecker-mini--7-서버로-전환--로컬--"></a>

### 7. 서버로 전환 — [로컬 → <SERVER_HOST>]

**여기까지 로컬에서 끝낸 뒤 서버 작업으로 전환합니다.** `review.mp4`와 `alignment_report.json`을 확인한 후 원본 에피소드 폴더 전체와 `data/calibration/`을 OASYS로 보냅니다. `data/`는 Git으로 전송되지 않습니다.

[D405_GUIDE.md 6절](#doc-d405-guide--6-%EC%84%9C%EB%B2%84%EC%97%90%EC%84%9C-%EC%99%B8%EB%B6%80-%EC%98%81%EC%83%81action-%EC%83%9D%EC%84%B1--hdf5)의 **[서버] 폴더 준비 → [로컬] scp 전송 → [서버] HDF5 생성** 순서를 따릅니다. 이후 시뮬·T5·학습은 OASYS의 기존 Cosmos/LIBERO 환경에서 실행합니다.


<a name="doc-colorchecker-mini--부록-a-실시간-보기live-옵션"></a>

### 부록 A. 실시간 보기(`live`) 옵션

아무것도 저장하지 않고 로봇도 움직이지 않습니다. 창 왼쪽 위에 실제 fps가 표시됩니다.

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--width` `--height` `--fps` | 640 480 30 | RGB 해상도·프레임률. 가능한 조합은 `capture --list`의 `RGB profile` 줄 참고 |
| `--depth` | 꺼짐 | 깊이 영상을 RGB에 정렬해 옆에 표시 |
| `--serial` | 자동 | D405가 2대 이상 연결됐을 때 시리얼 지정 |
| `--color-profile` | 없음 | 보정 프로필을 화면에만 적용. 카메라 노출·화이트밸런스는 바꾸지 않음. 카메라 시리얼을 검사하지 않으므로 **그 카메라용 프로필**을 직접 골라야 함 |


<a name="doc-colorchecker-mini--부록-b-노트북별-설치카메라-문제-해결"></a>

### 부록 B. 노트북별 설치·카메라 문제 해결

`setup.ps1`은 Python 3.10 → 3.12 → 3.11 순서로 찾아 `docs/W9/.venv`를 만듭니다(3.13 이상은 numpy 1.26.4 미지원). 스크립트 없이 직접 만들려면:

```powershell
py -0p                                   # 설치된 Python 버전 확인
py -3.12 -m venv docs/W9/.venv
docs/W9/.venv/Scripts/python.exe -m pip install -r docs/W9/d405/requirements.txt
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --list
```

시스템 `python`(예: MSYS2 3.14)에는 `pyrealsense2`가 없으므로 항상 `docs/W9/.venv/Scripts/python.exe`로 실행합니다.

연결 상태 확인(USB 종류·시리얼, 로봇 포트 후보):

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.devices                  # 전체 보고
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.devices --camera-only --check   # 카메라만, 없으면 오류 종료
```

- `usb_type_descriptor`가 `3.2`(또는 3.x)여야 합니다. `2.1`이면 USB 3 포트·케이블로 바꿉니다.
- 카메라마다 시리얼이 다릅니다(확인된 예: `262422272124`, `262422270733`). `--camera-serial`을 주지 않으면 연결된 D405 아무거나 `camera_found: true`입니다. 카메라 전용 노트북은 `--camera-only`로 로봇 포트 검사를 건너뜁니다.
- 색 보정 프로필은 **촬영한 카메라 시리얼·해상도·fps에 묶여** 있습니다. 다른 D405로 `--color-profile`을 쓰면 거부되므로, 그 카메라로 2~4절을 다시 진행해 새 프로필을 만듭니다.

`Frame didn't arrive within 5000` 오류(장치는 조회되는데 프레임이 안 옴):

1. RealSense Viewer·다른 수집 창이 카메라를 쓰고 있지 않은지 확인합니다.
2. Windows 설정 → 개인 정보 → 카메라에서 "데스크톱 앱의 카메라 액세스"가 켜져 있는지 확인합니다.
3. 카메라 리셋 후 다시 실행합니다. 처음 열 때 한두 번 실패하다 정상화되는 경우가 있습니다.

```powershell
docs/W9/.venv/Scripts/python.exe -c "import pyrealsense2 as rs; rs.context().query_devices()[0].hardware_reset()"
```

4. 그래도 안 되면 USB를 뽑았다 다시 꽂습니다.


<a name="doc-colorchecker-mini--부록-c-team-a-notebook--카메라-촬영-전용"></a>

### 부록 C. 팀원 A 노트북 — 카메라 촬영 전용

2026-11-10 확인. 이 노트북은 **D405 촬영만** 하고, Mirobot은 다른 노트북에서 조종합니다.

| 항목 | 값 |
|---|---|
| 저장소 경로 | `<저장소>`. `C:\mirobot-vla`는 이 폴더로 연결된 junction이라 같은 저장소. 예전 사본(2026-09-08)은 `C:\mirobot-vla.old-2026-09-08`로 보관 |
| Python / venv | 시스템에 3.12·3.13·3.14만 있음(3.10 없음) → `docs/W9/.venv`는 **Python 3.12** |
| D405 | 시리얼 `262422270733`, USB 3.2 |
| COM3~COM8 | 모두 블루투스 직렬 링크 — 로봇 포트 아님 |
| Claude Code CLI | `%USERPROFILE%\.local\bin\claude.exe` (사용자 PATH에 추가함) |

이 노트북의 색 보정 순서(2~4절과 같고 파일 이름만 다름):

```powershell
cd C:\mirobot-vla
powershell -ExecutionPolicy Bypass -File docs/W9/d405/setup.ps1     # 최초 1회, 이미 설치됨
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.devices --camera-only --camera-serial 262422270733 --check
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.live               # 화면·색상표 위치 확인

# 2절: 색상표 3초 촬영 (이미 있는 번호는 쓸 수 없으므로 다음 번호 사용)
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --out docs/W9/data/raw/chart_270733_002 --seconds 3

# 3절: 네 모서리 클릭 → 이 카메라 전용 프로필
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.color_calibration fit --image docs/W9/data/raw/chart_270733_002/rgb/00000010.png --camera-metadata docs/W9/data/raw/chart_270733_002/metadata.json --out docs/W9/data/calibration/classic_mini_270733.json --confirm-edition

# 4절: 다른 프레임에 적용해 확인 (3절에서 classic_mini_270733.json이 생긴 뒤에만 실행)
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.color_calibration apply --image docs/W9/data/raw/chart_270733_002/rgb/00000020.png --profile docs/W9/data/calibration/classic_mini_270733.json --out docs/W9/data/calibration/check_270733.png
```

이 노트북에서 실행 확인된 명령: `setup.ps1`, `capture --list`, `devices`, `live`, 카메라만 촬영(`capture --out ... --seconds N`), `color_calibration apply`, `preview`. `fit`은 모서리 클릭이 필요해 아직 실행 전입니다.

주의:

- **색 보정 프로필:** `classic_mini.json`은 다른 카메라(`262422272124`)용이라 `--color-profile`이 거부됩니다. 위 순서로 `classic_mini_270733.json`을 따로 만듭니다. 첫 촬영 `chart_270733_001`은 색상표가 화면에서 약 100×45px로 너무 작아 `fit`에 쓰지 않습니다.
- **실제 fps:** 30fps 요청에 실측 15fps(프레임 간격 0.067초). 녹화 전 `live` 창의 fps로 확인합니다. `--preview`를 켜면 저장 속도가 더 떨어질 수 있습니다([W11 AUTO_COLLECT](../W11/README.md#doc-auto-collect)).
- **로봇 명령은 실행하지 않습니다.** `capture --teleop`, `--execute`, COM 포트 번호는 로봇 노트북 기준입니다.
- **학습 데이터 정렬:** `prepare.py`는 카메라와 로봇이 **한 프로그램·한 시계**(`perf_counter_ns`)로 녹화된 경우만 받습니다. 이 노트북의 카메라만 녹화는 리뷰·결과 영상용이며 그대로 학습 HDF5로 변환할 수 없습니다. 학습용이면 녹화할 때 D405를 로봇 노트북에 꽂는 것이 가장 간단합니다.
- **PATH:** 시스템 PATH에서 Windows 기본 경로가 빠져 있어 사용자 PATH에 `C:\Windows`, `Wbem`, `WindowsPowerShell\v1.0`, `OpenSSH`를 추가했습니다. `powershell`이 안 잡히면 VS Code를 재시작합니다.

---

<a name="doc-d405-guide"></a>

## D405 설치 → 녹화 → 0.05초 타임스텝 → Cosmos Policy 학습 데이터 준비


자동 번호 촬영을 포함한 최신 전체 실행 절차는 [통합 수집 가이드](#doc-mirobot-data-collection)에 모았습니다. 아래 직접 이름 지정 예시도 사용할 수 있습니다. 정상 촬영 종료 시 MP4가 자동 생성되므로 `preview`는 MP4가 없을 때만 실행합니다.

현재 범위는 Cosmos Policy LIBERO가 읽는 HDF5·정규화 통계·실제 T5 임베딩의 준비·검사까지입니다. 파인튜닝 실행과 정책 평가는 후속 작업입니다.

**가지고 계신 Calibrite ColorChecker Classic Mini와 `inverse_kinematics.py`를 사용하는 주 절차는 [COLORCHECKER_MINI.md](#doc-colorchecker-mini)입니다.** 이 문서는 설치·데이터 변환 전체를 설명합니다.
처음에는 **1~3번으로 카메라만 확인**하세요. 실물 학습 데이터는 4번부터 만듭니다.
**1~5절은 [로컬: Windows PowerShell], 6~8절은 [서버: <SERVER_HOST> Bash]**입니다. 로컬 저장소는 `C:\mirobot-vla`(실제 경로에 맞춰 변경), 서버 저장소는 `~/UROP`입니다. 6절의 전송 명령만 로컬 PowerShell에서 실행합니다. 새 코드·환경·녹화 결과는 `docs/W9` 안에 둡니다.


<a name="doc-d405-guide--0-무엇을-설치하고-만들었나"></a>

### 0. 무엇을 설치하고 만들었나

| 위치 | 역할 |
| --- | --- |
| `.venv/` | Windows Python 3.10 수집·보정 환경. 서버 환경과 별도 |
| `d405/setup.ps1` | Windows 노트북의 Python 패키지 설치·D405 조회 |
| `d405/setup.sh` | OASYS의 보조 검사 환경 설치. 현재 연결 구성에서 카메라 수집은 로컬에서 수행 |
| `d405/terminal_keyboard.py` | SSH 터미널 입력. 관리자 권한 없이 동작 키·F8/F9 처리 |
| `d405/capture.py` | D405 RGB 녹화. 선택적으로 G-code 실행·로봇 상태 기록까지 |
| `d405/robot_capture.py` | 명령 순서를 보존하며 이동·그리퍼 동작 중 로봇 상태를 폴링 |
| `d405/teleop.py` | 기존 inverse_kinematics.py에 로봇 포트·상태 기록·F8/F9 연결. 현재 수집은 Windows에서 실행 |
| `d405/color_calibration.py` | Classic Mini 24패치 촬영에서 RGB 색 보정 프로필 생성·적용 |
| `d405/preview.py` | 녹화된 PNG를 확인용 MP4로 변환 |
| `d405/prepare.py` | 프레임·로봇 상태를 0.05초 격자로 맞춤 |
| `d405/export_hdf5.py` | 서버에서 Panda를 따라가게 하며 외부 영상·action 생성, HDF5 저장 |
| `d405/check_dataset.py` | HDF5 키·모양·값·지시문 검사 |
| `d405/make_t5.py` | 서버에서 실제 지시문의 T5 임베딩 생성 |
| `d405/train.py` | LIBERO Policy 체크포인트 파인튜닝 명령 생성·실행 |
| `d405/test_pipeline.py` | 장비 없이 시간 정렬·RGB·HDF5 등 검증 |
| `data/` | 원본 녹화·변환 결과. Git 제외 |

기존 `common/` 좌표·자세 변환과 `docs/W6/rgb_blocks/` 장면을 가져다 씁니다. 이 저장소 전체가 필요하며 W9 폴더만 따로 복사해서는 실행되지 않습니다.

**학습하려는 모델은 `nvidia/Cosmos-Policy-LIBERO-Predict2-2B`입니다.** 일반 영상 생성 모델용 MP4 학습과 입력 형식이 다릅니다. 영상과 함께 로봇 상태·action·지시문이 필요합니다.


<a name="doc-d405-guide--1-설치--로컬-windows-powershell"></a>

### 1. 설치 — [로컬: Windows PowerShell]

Windows 노트북에 Python 3.10과 최신 저장소 코드를 준비한 뒤 로컬 PowerShell에서 실행합니다.

```powershell
cd C:\mirobot-vla
powershell -ExecutionPolicy Bypass -File docs/W9/d405/setup.ps1
```

스크립트는 W9 가상환경에 패키지를 설치하고 카메라만 조회합니다. 로봇 이동 명령을 보내지 않습니다. D405와 Mirobot USB는 Windows 노트북에 연결합니다.

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --list
docs/W9/.venv/Scripts/python.exe -m serial.tools.list_ports -v
```

D405는 RealSense USB 장치이며 COM 포트를 쓰지 않습니다. Mirobot은 실제 `COM3` 등의 시리얼 포트를 확인해 `--port`로 지정합니다. Windows에서 장치가 조회되지 않으면 USB 연결을 확인하세요. 현재 OASYS에 D405가 없는 것은 정상이며 SSH가 노트북 USB를 자동 전달하지 않습니다.


<a name="doc-d405-guide--viewer--로컬-windows-powershell"></a>

#### Viewer — [로컬: Windows PowerShell]

필요하면 `powershell -ExecutionPolicy Bypass -File docs/W9/d405/install_viewer.ps1`로 Windows Viewer를 준비합니다. 녹화 전에는 Viewer를 닫으세요. Python과 동시에 카메라를 열 수 없습니다.


<a name="doc-d405-guide--2-카메라만-10초-녹화--로컬-windows-powershell"></a>

### 2. 카메라만 10초 녹화 — [로컬: Windows PowerShell]

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --out docs/W9/data/raw/camera_test_001 --seconds 10 --preview
```

노트북에서 미리보기를 띄우고 10초간 녹화한 뒤 끝납니다. 미리보기 창의 `Esc`는 중단이며 완료된 데이터로 표시되지 않습니다. 같은 출력 폴더는 덮어쓰지 않으므로 다음 녹화에서는 `002`처럼 이름을 바꾸세요.

기본값은 **RGB 640×480, 요청 30fps**입니다. 실제 프레임 간격은 조명·노출·USB·저장 속도에 따라 달라집니다. 처음 45프레임 동안 자동 노출·화이트밸런스를 안정화하고, 지원하는 설정은 그 값으로 고정합니다.

저장 구조:

```text
docs/W9/data/raw/camera_test_001/
  metadata.json       카메라 설정, 내부 파라미터, 완료 여부, 패키지 버전
  frames.jsonl        각 PNG의 시각, 장치 시각, 프레임 번호
  rgb/00000000.png    손목 RGB 원본
  rgb/00000001.png
```

**MP4만 남기지 마세요.** 학습에서 어느 프레임이 어느 자세와 짝인지 알려면 `frames.jsonl`이 필요합니다. 이 수집기는 PNG와 기록 파일을 원본으로 사용합니다. 깊이 영상은 현재 LIBERO RGB 로더에 들어가지 않아 수집하지 않습니다.


<a name="doc-d405-guide--3-녹화-영상-확인--로컬-windows-powershell"></a>

### 3. 녹화 영상 확인 — [로컬: Windows PowerShell]

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.preview docs/W9/data/raw/camera_test_001
```

같은 폴더에 `review.mp4`가 생깁니다. 노트북의 영상 플레이어로 확인하세요. 이 MP4는 중앙 프레임 간격으로 재생하는 **확인용**이며 시간 정렬 원본은 PNG+JSONL입니다.

확인할 것: 집게와 대상 블록이 보이는지, 빛 반사가 심하지 않은지, 손목 카메라가 흔들리거나 장착 위치가 바뀌지 않는지. 학습 이미지에는 글자나 프레임 번호를 그리지 않습니다.


<a name="doc-d405-guide--4-로봇과-카메라를-함께-기록--로컬-windows-powershell"></a>

### 4. 로봇과 카메라를 함께 기록 — [로컬: Windows PowerShell]

카메라와 로봇은 **Windows 노트북에서 이 프로그램 하나로** 수집합니다. 기존 HTTP 카메라 브리지나 별도 Viewer 녹화는 이 단계에서 사용하지 않습니다.

**이번에 사용할 방식은 기존 `robot/inverse_kinematics.py`로 직접 조작하는 teleop입니다.** [COLORCHECKER_MINI.md 5번](#doc-colorchecker-mini--5-inverse_kinematicspy%EB%A1%9C-%EC%A1%B0%EC%9E%91%ED%95%98%EB%A9%B4%EC%84%9C-%EB%85%B9%ED%99%94)의 명령으로 실행하세요. 로봇 포트를 `--port`로 지정하고 기존 Windows 키보드 입력으로 조작합니다. F8/F9 사이만 학습 구간으로 표시합니다. 시작·종료 호밍은 기존 코드 동작을 유지합니다.

아래는 필요할 때만 사용하는 **별도의 저장된 G-code 재생 모드**입니다. 직접 조작할 때는 사용하지 않아도 됩니다. 기존 red/seed 2 예시 파일을 검사만 하려면:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --gcode trajectories/2026_10_11-w6-pickup-red-s2-e5.gcode
```

기본 플랜지 Z 하한은 기존 프로젝트와 같은 66mm입니다. 이 수집기는 G90, M20, 모든 좌표가 적힌 G0, M4 S, G4 P만 받습니다. G4 P는 초 단위로 해석하고 PC에서 대기하며 계속 상태를 기록합니다. 호밍·상대 좌표·임의 명령은 받지 않습니다.

G-code 자동 재생을 원할 때만, 기존 방법으로 로봇 호밍·장착·작업 공간을 준비한 뒤:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --out docs/W9/data/raw/red_s2_001 --color red --seed 2 --reference docs/W6/poses/pickup-red-s2.jsonl --gcode trajectories/2026_10_11-w6-pickup-red-s2-e5.gcode --port COM3 --initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0 --execute
```

**설정값:** `COM3`는 실제 Mirobot COM 포트로 맞춥니다. D405는 시리얼 장치가 아닙니다. 녹화 전에 집게를 S40으로 열어 두고 `--initial-s 40 --open-s 40 --closed-s 60`을 사용합니다. `--gripper-seconds 1.0`은 `gripper_openclose.mp4`의 첫 번째 닫기·열기 한 쌍을 제외한 7회 동작의 중앙값입니다. 영상의 이동 시간으로 집게 상태를 추정하며 실제 위치 센서값은 아닙니다. [측정 기록](#doc-gripper-calibration)을 참고하세요.

수집기는 waypoint마다 도착을 기다립니다. 기존 `--stream`과 달리 이동 사이의 M4 순서를 보존하고, 이동·집기·대기 중 모두 20Hz를 목표로 `?` 상태를 요청합니다. 실제 속도는 포트 응답에 따라 낮아질 수 있습니다. 이 방식으로 수집한 실물 궤적을 기준으로 나중에 라벨을 만듭니다.

추가 저장 파일:

```text
robot.jsonl         상태(cart = X Y Z A B C), 명령과 전송 시각, 왕복 지연
serial.jsonl        저수준 Probe 기록
source.gcode        실행 파일 또는 teleop에서 사용한 좌표 보정 머리말 파일
reference.jsonl     G-code 생성에 쓴 Panda 기록 원본
```

프레임·로봇 기록의 `t_s`는 한 프로세스의 같은 기준 시각을 사용합니다. **프레임 시각은 PC 수신 시각이며 센서 노출 시각을 정확히 보장하지 않습니다.** 장치 시각·프레임 번호도 보관하므로 누락과 지연을 점검할 수 있습니다. 로봇 응답도 측정·전송 지연이 있습니다.

`Ctrl+C`나 미리보기 `Esc`는 수집을 중단합니다. 이미 보낸 이동을 즉시 취소하는 비상정지 기능은 아닙니다. 실물 수집 중에는 물리 비상정지에 접근할 수 있어야 합니다.


<a name="doc-d405-guide--5-005초-단위로-묶기--로컬-windows-powershell"></a>

### 5. 0.05초 단위로 묶기 — [로컬: Windows PowerShell]

실물 녹화가 정상적으로 끝나면:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.prepare docs/W9/data/raw/red_s2_001
```

같은 폴더에 `aligned.npz`, `alignment_report.json`이 생깁니다. 준비 동작을 잘라내려면 `--start 5 --end 25`처럼 **capture 기준 초**로 지정할 수 있습니다. 경계는 카메라·로봇 기록이 겹치는 범위 안으로 제한됩니다.

| 타임스텝 | 손목 영상·proprio | action 목표 |
| --- | --- | --- |
| k=0 | t=시작 시각 | 시작+0.05초 자세 |
| k=1 | 시작+0.05초 | 시작+0.10초 자세 |
| k=2 | 시작+0.10초 | 시작+0.15초 자세 |

즉 **관측을 먼저 저장하고 그다음 action**을 붙입니다. 마지막 자세는 앞선 action의 목표로만 씁니다. 타임스텝마다 MP4를 잘라 만드는 작업은 필요 없습니다.

처리 규칙:

- 이미지: 해당 시각에 가장 가까운 실제 D405 프레임을 고릅니다. 기본 허용 오차 40ms를 넘으면 중단합니다.
- 위치: 실물 Cartesian을 기존 좌표 변환으로 Panda 좌표로 바꾸고 선형 보간합니다.
- 회전: 쿼터니언 SLERP로 보간하므로 179°→−179° 같은 경계를 안전하게 처리합니다.
- 손가락: 기존 B' 규칙의 열림 0.0398m, 잡기 0.0191m를 사용합니다. 명령·측정한 닫힘 시간으로 이어 붙이는 추정값입니다.
- 로봇 상태 공백: 기본 150ms 초과는 거부합니다. 20Hz 미만 기록을 보간해도 새 측정 정보가 생기지는 않습니다.

보고서의 `robot_hz_median`, `max_robot_gap_ms`, `max_frame_error_ms`, `skipped_camera_frame_numbers`를 확인하세요. 20Hz 상태 기록을 우선 목표로 하세요. `--max-state-gap-ms 75`로 더 엄격하게 검사할 수 있습니다.

카메라 수신 지연을 별도 실험으로 측정했다면 `--camera-latency-ms 20`처럼 보정합니다. **20은 설명용 숫자입니다. 측정 없이 넣지 마세요.** 허용 오차는 기본값이며 검증된 로봇 성능 기준이 아닙니다.


<a name="doc-d405-guide--6-서버에서-외부-영상action-생성--hdf5"></a>

### 6. 서버에서 외부 영상·action 생성 → HDF5

**이 절부터 서버 작업입니다.** 먼저 로컬 1~5절을 마치고 `review.mp4`와 `alignment_report.json`을 확인합니다. MP4만 전송하지 말고 원본 PNG·JSONL·metadata·reference·보정 파일을 포함한 폴더 전체를 옮깁니다. `data/`는 Git 제외 대상이므로 코드 push/pull로는 전송되지 않습니다.


<a name="doc-d405-guide--6-1-서버--bash-받을-폴더-준비"></a>

#### 6-1. [서버: <SERVER_HOST> Bash] 받을 폴더 준비

VS Code Remote의 <SERVER_HOST> 터미널 또는 SSH 접속 후 실행합니다.

```bash
cd ~/UROP
mkdir -p docs/W9/data
```


<a name="doc-d405-guide--6-2-로컬-windows-powershell-서버로-전송"></a>

#### 6-2. [로컬: Windows PowerShell] 서버로 전송

노트북의 로컬 PowerShell로 돌아와 실행합니다. `OASYS_HOST`를 평소 SSH에 사용하는 실제 주소 또는 SSH 별칭으로 바꾸세요. `raw/`와 `calibration/`이 전송되어 서버의 `data/` 아래 같은 구조로 저장됩니다. 같은 이름의 기존 기록을 덮어쓰지 않도록 에피소드마다 고유 이름을 사용하세요.

```powershell
cd C:\mirobot-vla
scp -r docs/W9/data/raw docs/W9/data/calibration <SERVER_USER>@OASYS_HOST:~/UROP/docs/W9/data/
```

가상환경 `.venv`와 Windows 실행 파일은 복사하지 않습니다. 전송이 끝나면 **이후 명령은 서버 터미널로 전환**합니다.


<a name="doc-d405-guide--6-3-서버--bash-원본-확인--시뮬-추종hdf5-생성"></a>

#### 6-3. [서버: <SERVER_HOST> Bash] 원본 확인 → 시뮬 추종·HDF5 생성

```bash
cd ~/UROP
ls docs/W9/data/raw/red_s2_001/
```

`metadata.json`, `frames.jsonl`, `robot.jsonl`, `rgb/`, `reference.jsonl`, `source.gcode`, `color_profile.json` 등 원본이 전송됐는지 확인합니다. **이미 설치된 LIBERO/Cosmos 환경**을 사용합니다. 아래 `cosmos-policy/.venv/bin/python`은 예시 경로이며 실제 설치 위치가 다르면 바꾸세요. 수집용 W9 환경과 별도입니다.

```bash
cosmos-policy/.venv/bin/python -m docs.W9.d405.export_hdf5 \
  docs/W9/data/raw/red_s2_001 \
  --out docs/W9/data/hdf5/mirobot_real \
  --real-success --layout-confirmed
```

외부 영상·action은 시뮬 Panda가 실물 기록을 따라가며 생성합니다.

`--real-success`는 **실물에서 목표 블록을 집어 들었음을 영상으로 확인했다**는 뜻입니다. `--layout-confirmed`는 **실물 블록 위치가 reference의 시뮬 배치와 보정에 맞는다**는 뜻입니다. 실패 영상에 붙이지 마세요.

실행 중 다음을 확인합니다:

1. reset 자세와 블록 배치가 reference와 일치하는가.
2. k칸의 시뮬 관측을 저장한 후 k+1칸의 실물 자세로 이동하는가.
3. 시뮬도 마지막 0.5초 동안 목표 블록을 잡고 들어 올린 상태인가.
4. 추종 오차가 기본 실물 환산 5mm·2° 이내인가.

하나라도 어긋나면 HDF5를 만들지 않고 `export_report.json`에 결과를 남깁니다. 기존 프로토타입에서는 이동 구간 최대 약 8mm가 나왔으므로 기본 5mm를 넘을 수 있습니다. 실제 기록을 검토해서 기준을 채택한 경우에만 `--max-follow-mm 10`처럼 바꾸세요. 성공을 통과시키려고 무작정 올리지 마세요.

D405 영상은 중앙 정사각 crop→256×256 RGB로 만듭니다. 손목 카메라 장착 방향이 다르면 `--rotate 90` / `180` / `270`(반시계 방향)을 쓰세요. 실제 D405 영상에 시뮬 전용 `flipud`를 무조건 적용하지 않습니다. 학습과 실행에서 같은 crop·회전을 사용해야 합니다.

결과:

```text
docs/W9/data/hdf5/
  mirobot_real/
    MIROBOT_red_s2_001_SCENE1_pick_up_the_red_block_on_the_table_demo.hdf5

data/demo_0/obs/agentview_rgb      (T,256,256,3)  시뮬 외부 RGB
data/demo_0/obs/eye_in_hand_rgb    (T,256,256,3)  D405 손목 RGB
data/demo_0/actions               (T,7)          Panda OSC_POSE
data/demo_0/robot_states          (T,9)          손가락2+위치3+쿼터니언xyzw4
```

파일 하나당 실물 에피소드 하나입니다. 여러 에피소드를 같은 suite 폴더에 두면 됩니다. `SCENE1` 뒤 파일 이름이 지시문이므로 임의로 바꾸지 마세요. 실물 관절각·XYZ mm를 `actions`에 직접 넣으면 안 됩니다.


<a name="doc-d405-guide--7-hdf5-검사와-학습-데이터-준비-완료--서버--bash"></a>

### 7. HDF5 검사와 학습 데이터 준비 완료 — [서버: <SERVER_HOST> Bash]

OASYS의 기존 Cosmos 환경에서 구조 확인:

```bash
cosmos-policy/.venv/bin/python -m docs.W9.d405.check_dataset docs/W9/data/hdf5
```

서버에서 실제 Cosmos 로더 확인:

```bash
cosmos-policy/.venv/bin/python -m tools.check_cosmos_dataset \
  --data-dir docs/W9/data/hdf5 --recompute-stats
```

이 기존 검사기는 모양 확인에 **가짜 T5**를 임시로 사용합니다. 학습 임베딩은 따로 만들어야 합니다. [D405_TRAINING.md](#doc-d405-training)의 1~3절에서 서버 환경·최종 데이터 통계·실제 T5 임베딩과 검사를 마치면 이번 데이터 준비 범위가 끝납니다. 4절 이후의 정책 체크포인트 다운로드·학습 실행은 후속 작업입니다.

Panda 시뮬 HDF5도 섞는다면 `docs/W9/data/hdf5/panda_sim/` 아래에 둡니다. 90개/10개 에피소드가 step 비율 90/10을 보장하지 않습니다. `check_dataset`의 suite별 step 수를 확인하고 원하는 혼합 비율은 서버 로더 설정에서 별도로 결정하세요.


<a name="doc-d405-guide--8-테스트와-현재-검증-범위--서버--bash"></a>

### 8. 테스트와 현재 검증 범위 — [서버: <SERVER_HOST> Bash]

서버 보조 W9 환경에서 장비 없이 실행합니다. 필요한 경우 먼저 `bash docs/W9/d405/setup.sh`로 준비합니다. 이때 D405 0대 조회는 현재 연결 구성에서 정상입니다.

```bash
docs/W9/.venv/bin/python -m docs.W9.d405.test_pipeline
```

테스트는 임시 폴더에서만 가짜 기록을 만들며 학습 폴더에 넣지 않습니다. 시간 정렬, 다음 칸 목표, 회전 경계, 데이터 공백 거부, RGB 채널, HDF5 키·차원, 명령 사전 검사를 확인합니다.

작업 시점의 실제 설치·검증 결과는 [D405_INSTALLATION.md](#doc-d405-installation)에 기록합니다. 실물 로봇 수집과 GPU 서버에서의 시뮬 추종·파인튜닝은 별도 검증이 필요합니다.

관련 기존 문서: [데이터 형식](#doc-dataset-hdf5), [Panda 따라가기 설계](#doc-follow).

---

<a name="doc-d405-installation"></a>

## W9 설치, 검증 기록



<a name="doc-d405-installation--현재-작업-분담-2026-10-29"></a>

### 현재 작업 분담 (2026-10-29)

- **[로컬: Windows 노트북]**: D405가 실제 연결된 장비입니다. 수집·색 보정·로봇 조작·영상 검토·시간 정렬을 수행합니다. 로컬의 현재 연결 상태는 노트북에서 다시 조회해야 합니다.
- **[서버: <SERVER_HOST> Linux]**: 로컬에서 전송받은 원본으로 시뮬 추종·HDF5·T5·학습을 수행합니다. 서버에 D405를 연결할 필요가 없으며 `RealSense devices: 0`은 현재 구성에서 정상입니다.
- 로컬 녹화·검토 후 원본을 전송하는 지점에서 서버 터미널로 전환합니다. 자세한 순서는 [통합 수집 가이드](#doc-mirobot-data-collection)를 따릅니다.


<a name="doc-d405-installation--서버--보조-검사-환경-확인-2026-10-29"></a>

### [서버: <SERVER_HOST>] 보조 검사 환경 확인 (2026-10-29)

- 저장소: `~/UROP` (`<USER_PATH>/UROP`). 이 절의 검사 명령은 서버 저장소 루트에서 실행합니다.
- 보조 CPU 검사 환경: `docs/W9/.venv/bin/python`, Python 3.12.3.
- 시스템 `ensurepip`가 없어 `python3 -m venv`는 실패했습니다. 설치된 `uv`의 `--seed`로 `pip`를 포함해 복구했습니다.
- 재설치·검사: `bash docs/W9/d405/setup.sh`. 기존 Cosmos/LIBERO 환경과 별도로 구성합니다.
- requirements의 고정 버전 패키지 6개 설치 완료, `pip check` 통과.
- RealSense SDK import와 장치 조회는 성공했지만 **`RealSense devices: 0`**입니다. USB 카메라는 Windows 노트북에 연결돼 있으므로 서버에서 촬영하지 않습니다.
- Linux 로봇 포트는 `--port`로 지정합니다. W9 teleop는 전역 키 감지 대신 SSH 터미널 입력을 사용합니다.
- `docs/W9/.venv/bin/python -m docs.W9.d405.test_pipeline`: **18개 테스트 통과**. 가짜 시리얼의 Linux 포트 전달, 실제 조작 코드의 터미널 입력 연결, 분할 수신된 방향키·F8/F9 해석, 예외 시 터미널 복원, GUI/포트 누락 시 장치 접근 전 오류 처리를 포함합니다.
- Bash 설치 스크립트 실행·구문 검사와 `git diff --check` 통과. 로봇 동작 검증은 모의 장치로 수행했습니다.
- GPU 시뮬·학습 환경 및 모델 가중치 준비 여부는 이번 W9 설치 결과에 포함되지 않습니다.

실행 절차는 [통합 수집 가이드](#doc-mirobot-data-collection)를 따릅니다.


<a name="doc-d405-installation--이전-windows-로봇-pc-기록-2026-10-29"></a>

### 이전 Windows 로봇 PC 기록 (2026-10-29)

아래는 이전 Windows 환경에서 남긴 시험 기록입니다. 현재 OASYS에서 장치가 연결되거나 촬영에 성공했다는 뜻은 아닙니다. Windows용 `setup.ps1`은 현재 로컬 수집 환경을 준비할 때 사용합니다.


<a name="doc-d405-installation--설치됨"></a>

#### 설치됨

- W9 전용 Python 3.10.11 환경: `docs/W9/.venv/`
- 공식 portable Viewer v2.59.1: `docs/W9/downloads/RealSense.Viewer.exe`
- Viewer SHA256: `622F853F56AFC7A396D575FDF7C02054617B535368F4BCBDC8591892EBE33C7D`
- Viewer 다운로드 정보: `docs/W9/downloads/viewer-install.json`
- 수집·색 보정·동기화·HDF5·서버 학습 도구: `docs/W9/d405/`

| Python 패키지 | 설치 버전 |
| --- | --- |
| pyrealsense2 | 2.59.1.11053 |
| numpy | 1.26.4 |
| opencv-python | 4.10.0.84 |
| h5py | 3.12.1 |
| pyserial | 3.5 |
| keyboard | 0.13.5 |

SDK는 카메라 장치 조회와 시험 수집으로 확인했습니다. Viewer 실행 화면은 확인하지 않았습니다. 기존 전역 Python 환경과 다른 가상환경은 변경하지 않았습니다.


<a name="doc-d405-installation--실제-d405-시험"></a>

#### 실제 D405 시험

- D405 1대 조회 성공, RGB 640×480 지원 확인.
- 카메라만 약 3초 시험 수집 성공.
- 결과: `docs/W9/data/raw/camera_install_check/`
- 47프레임, 첫~마지막 수신 시각 차이 3.052초.
- 요청 fps=30, 실제 수신 간격 중앙값 기준 **약 15.00fps**.
- 최대 프레임 간격 67.42ms, 저장한 프레임 번호 사이 건너뜀 0.
- PNG와 프레임 시각·장치 시각·내부 파라미터 저장 확인.
- `review.mp4` 변환 성공. 실제 조명·노출에서 30fps가 나오는지는 별도로 조정·확인해야 합니다.

이 영상은 설치 확인용이며 로봇 상태가 없는 camera-only 자료입니다. 학습 HDF5로 변환하지 않습니다. ColorChecker 실물 기준으로 보정한 영상도 아닙니다.


<a name="doc-d405-installation--코드-확인"></a>

#### 코드 확인

`python -m docs.W9.d405.test_pipeline`: **12개 테스트 통과**.

검증 범위: 다음 타임스텝 action 목표, F8/F9 구간 잘라내기, 쿼터니언 회전 경계, 누락·중복 시각 거부, 그리퍼 전환·역전, 명령 사전 검사, RGB 채널·crop, HDF5 키·차원·쿼터니언, sRGB/D50-D65 변환, 합성 색 치우침의 미사용 패치 오차 감소, 가짜 시리얼 장치를 통한 명령·상태 분리, 학습 경로 override.

Python 구문 컴파일 및 `git diff --check` 통과.


<a name="doc-d405-installation--기존-조작-코드-연결"></a>

#### 기존 조작 코드 연결

`robot/inverse_kinematics.py`에는 W9 녹화에서만 사용하는 선택적 연결 지점 3곳을 추가했습니다. 원래 **COM3 설정과 키 조작·시작/종료 호밍을 유지**합니다. 일반 실행에서는 기존 방식으로 시리얼을 열며, W9 teleop로 실행할 때만 별도 기록기가 같은 연결을 관리합니다.

W9 teleop는 F8~F9 사이만 학습 구간으로 사용하고 원본 RGB·로봇 보고 자세·그리퍼 전송 명령·시각을 남깁니다. 실제 장비로 teleop 전체 흐름을 검증하지는 않았습니다.


<a name="doc-d405-installation--남은-현장-작업"></a>

#### 남은 현장 작업

1. 가지고 계신 Classic Mini를 실제 작업 조명에서 촬영하고 보정 프로필 생성·검토.
2. 실제 로봇으로 키보드 수집 1회 수행, 상태 수신 속도·기록 공백 확인.
3. 집게 닫힘 시간 실측, 실물·시뮬 배치와 좌표 보정 확인.
4. Linux GPU 서버의 기존 Cosmos/LIBERO 환경에서 시뮬 추종·실제 로더 검증.
5. GPU 서버에서 T5·LIBERO 가중치·학습 환경 준비 후 파인튜닝.

ColorChecker의 실제 촬영 데이터와 로봇 에피소드가 아직 없어 실측 보정 프로필·학습 HDF5는 만들지 않았습니다. GPU 환경·대용량 모델은 이 Windows 수집 환경에 설치하지 않았습니다.

---

<a name="doc-d405-training"></a>

## D405 HDF5를 Cosmos Policy LIBERO에 파인튜닝하기


**현재 작업은 1~3절의 학습 데이터 준비·검사까지입니다.** HDF5·정규화 통계·실제 지시문 T5 임베딩을 준비한 뒤 멈춥니다. 4절 이후 정책 체크포인트 다운로드·파인튜닝·평가는 후속 작업으로 남겨 둡니다.

**이 문서는 전부 [서버: <SERVER_HOST> Linux Bash]에서 실행합니다.** Windows 노트북에서 촬영·색 보정·키보드 녹화·영상 검토를 마치고, 원본 `raw/`와 `calibration/`을 전송한 다음 시작합니다. 전송 절차는 [D405_GUIDE.md 6절](#doc-d405-guide--6-%EC%84%9C%EB%B2%84%EC%97%90%EC%84%9C-%EC%99%B8%EB%B6%80-%EC%98%81%EC%83%81action-%EC%83%9D%EC%84%B1--hdf5)을 따릅니다.

서버에서 `cd ~/UROP` 후 기존 `cosmos-policy/.venv/bin/python`으로 실행합니다. 로컬의 `Scripts/python.exe`나 수집용 W9 환경으로 학습하지 않습니다. W9 수집 환경 설치는 CUDA·모델 가중치 준비와 별개입니다.


<a name="doc-d405-training--1-서버-환경--서버--bash"></a>

### 1. 서버 환경 — [서버: <SERVER_HOST> Bash]

기존 `cosmos-policy/.venv`와 LIBERO 에셋이 있는 서버라면 재설치하지 말고 그 환경을 쓰세요. 이 저장소와 `docs/W6/rgb_blocks` 및 에셋이 필요합니다. CPU용 W9 requirements로 Cosmos 환경을 덮어쓰지 마세요.

새 서버라면 [공식 SETUP.md](https://github.com/NVlabs/cosmos-policy/blob/main/SETUP.md)에 따라 NVIDIA 드라이버·Docker GPU 환경을 준비한 뒤 공식 저장소를 설치합니다. W9 안에 소스를 둘 경우:

```bash
mkdir -p docs/W9/vendor
git clone https://github.com/NVlabs/cosmos-policy.git docs/W9/vendor/cosmos-policy
```

기존 문서의 검증 기준은 `cosmos-policy@18a2acc`입니다. 새 버전에서 설정 이름이 바뀌었는지 확인하세요. 공식 컨테이너에서의 LIBERO 의존성 설치 명령은 다음과 같습니다:

```bash
uv sync --extra cu128 --group libero --python 3.10
```

이 명령은 Cosmos 저장소 안에서 실행합니다. 로컬 CUDA·드라이버와 호환되는 컨테이너는 공식 안내를 따르세요. 학습 스크립트는 `cosmos_policy.scripts.train`입니다. 기본 영상 모델의 다른 train.py를 쓰지 않습니다.

**이후 예시**는 서버의 저장소 루트에서 `cosmos-policy/.venv/bin/python`을 사용합니다. W9/vendor에 설치했다면 경로를 `docs/W9/vendor/cosmos-policy/.venv/bin/python`으로 바꾸세요. 외부 체크아웃에 설치된 패키지가 import되도록 공식 설치 환경을 사용합니다.


<a name="doc-d405-training--2-hdf5-만들기와-실제-로더-확인--서버--bash"></a>

### 2. HDF5 만들기와 실제 로더 확인 — [서버: <SERVER_HOST> Bash]

Windows 노트북에서 전송한 원본이 OASYS의 `docs/W9/data/raw/`에 있는지 확인합니다. 이후 모든 명령은 서버 저장소 루트에서 실행합니다:

```bash
cosmos-policy/.venv/bin/python -m docs.W9.d405.export_hdf5 \
  docs/W9/data/raw/red_s2_001 --out docs/W9/data/hdf5/mirobot_real \
  --real-success --layout-confirmed

cosmos-policy/.venv/bin/python -m tools.check_cosmos_dataset \
  --data-dir docs/W9/data/hdf5 --recompute-stats
```

첫 명령은 실물 성공·배치 확인 후 실행합니다. 추종 오차나 시뮬 실패는 먼저 해결해야 합니다. 두 번째 검사는 데이터 통계를 만들지만 T5는 임시 가짜 값으로 모양만 확인합니다.

실물+시뮬 데이터를 혼합했다면 전체 폴더에 대해 통계를 계산합니다. 정규화 통계는 정책 실행의 역정규화에도 같은 파일을 사용해야 합니다. 기존 LIBERO 통계 유지와 새 데이터 통계 사용은 별도 실험 선택이며 현재 train 도구는 이 데이터 폴더의 통계를 사용합니다. 기존 설계 논점은 [DATASET_HDF5.md 7절](#doc-dataset-hdf5--7-%EC%A0%95%EA%B7%9C%ED%99%94-%ED%86%B5%EA%B3%84-%EB%AC%B8%EC%A0%9C)을 보세요.


<a name="doc-d405-training--3-실제-지시문-t5-임베딩--서버--bash"></a>

### 3. 실제 지시문 T5 임베딩 — [서버: <SERVER_HOST> Bash]

새로운 지시문(예: `pick up the red block on the table`)은 기존 LIBERO 임베딩에 없을 수 있습니다. 단어·대소문자·마침표까지 일치해야 합니다.

서버의 T5-11B 캐시가 이미 있다면:

```bash
cosmos-policy/.venv/bin/python -m docs.W9.d405.make_t5 docs/W9/data/hdf5
```

없다면 **대용량 T5-11B 다운로드와 GPU 메모리 확보가 필요**합니다. 다운로드를 하기로 한 뒤:

```bash
cosmos-policy/.venv/bin/python -m docs.W9.d405.make_t5 docs/W9/data/hdf5 --allow-download
```

`torch`, `transformers`, `sentencepiece`는 서버 Cosmos 환경에 설치되어 있어야 합니다. 출력은 `docs/W9/data/hdf5/t5_embeddings.pkl`입니다. 이 파일은 직접 만든 신뢰할 수 있는 pickle만 로드하세요.

```bash
cosmos-policy/.venv/bin/python -m docs.W9.d405.check_dataset docs/W9/data/hdf5 \
  --t5 docs/W9/data/hdf5/t5_embeddings.pkl
```

학습 도구는 누락·잘못된 모양·0으로 채운 가짜 임베딩을 거부합니다.


<a name="doc-d405-training--4-libero-policy-체크포인트--서버--bash"></a>

### 4. LIBERO Policy 체크포인트 — [서버: <SERVER_HOST> Bash]

기존 서버 캐시의 가중치가 있다면 그 로컬 `.pt` 경로를 사용합니다. 새로 받아야 하면 서버에서:

```bash
hf download nvidia/Cosmos-Policy-LIBERO-Predict2-2B \
  Cosmos-Policy-LIBERO-Predict2-2B.pt \
  --local-dir docs/W9/data/models/libero
```

모델 저장소의 접근 조건·로그인이 필요한 경우 해당 계정에서 먼저 준비합니다. 기본 Video2World가 아니라 **LIBERO Policy 가중치에서 이어 학습**하도록 아래 도구가 `checkpoint.load_path`를 명시합니다.


<a name="doc-d405-training--5-명령을-먼저-확인한-뒤-실행--서버--bash"></a>

### 5. 명령을 먼저 확인한 뒤 실행 — [서버: <SERVER_HOST> Bash]

```bash
cosmos-policy/.venv/bin/python -m docs.W9.d405.train \
  --cosmos-repo cosmos-policy \
  --data-dir docs/W9/data/hdf5 \
  --checkpoint docs/W9/data/models/libero/Cosmos-Policy-LIBERO-Predict2-2B.pt \
  --gpus 1 --batch-size 1 --accum 8 --steps 1000
```

위 명령은 실제 학습을 시작하지 않고 명령을 출력합니다. 준비가 되면 같은 명령 뒤에 `--run`을 붙입니다.

이 작은 배치·학습률·1,000스텝은 **연결 확인을 위한 시작 설정**이며 검증된 최적 학습 조건이 아닙니다. 1 GPU면 반드시 학습된다는 뜻도 아닙니다. VRAM이 부족하면 중단되며 서버 GPU 구성에 맞춰 설정해야 합니다. 공식 학습 안내는 대규모 GPU 환경을 기준으로 합니다. [공식 LIBERO 학습 문서](https://github.com/NVlabs/cosmos-policy/blob/main/LIBERO.md), [공식 요구사항](https://github.com/NVlabs/cosmos-policy#system-requirements).

도구는 DataLoader와 DistributedSampler의 데이터 경로를 함께 바꾸고, 기본 설정에 들어 있는 별도 rollout 데이터 경로를 비웁니다. 사용자 성공 데모만 학습 대상으로 삼는 출발 설정입니다. 실패·가치 함수 학습의 비율을 설계하려면 별도로 설정해야 합니다.


<a name="doc-d405-training--6-실행-전에-남겨둘-것--서버--bash"></a>

### 6. 실행 전에 남겨둘 것 — [서버: <SERVER_HOST> Bash]

- 데이터 구분은 프레임이 아닌 **에피소드·배치(seed) 단위**로 합니다. 같은 에피소드의 이웃 프레임을 검증 데이터로 나누면 안 됩니다. 검증 에피소드는 학습 폴더 밖에 두세요.
- 데이터·T5·통계·색 보정 프로필·카메라 설정·학습 config·checkpoint를 함께 보관합니다.
- 데이터가 바뀌면 정규화 통계도 다시 계산하고 새 지시문 임베딩을 준비합니다.
- 추론에서도 D405 RGB에 같은 색 보정→crop/회전→resize를 적용합니다. 시뮬용 이미지 flip을 실물 RGB에 무조건 적용하지 마세요.
- loss 감소와 실제 집기 성공률을 따로 확인합니다. 학습된 action은 Panda OSC_POSE이며 Mirobot 관절각이나 G-code로 바로 보내지 않습니다. 기존 변환·실행 파이프라인을 사용합니다.

서버에서의 실제 학습·시뮬 검증은 아직 실행하지 않았습니다. 현재 <SERVER_HOST> 설치·검증 결과와 이전 Windows 시험 기록은 [D405_INSTALLATION.md](#doc-d405-installation)를 보세요.

---

<a name="doc-dataset-hdf5"></a>

## Cosmos LIBERO 형식 HDF5 형식, 만드는 법, 확인


> **설계** · 확인 2026-10-29 · 갱신 2026-11-02 · 기준 `cosmos-policy@18a2acc`, W6 `docs/W6/rgb_blocks/pickup.py`
> 5번 파인튜닝에 넣을 에피소드를 Cosmos LIBERO 로더가 그대로 읽는 HDF5 로 만드는 방법. 목표 형식, 짝 맞추기, 파일 이름 규칙,
> 두 도구(`tools/pickup_to_hdf5.py`, `tools/check_cosmos_dataset.py`)의 배경과 동작, 시험판 결과, 정규화 통계 문제. 실물 녹화와 비교해 걸리는 점은 [ISSUES.md](#doc-issues).

할 일과 상태는 [CHECKLIST.md](#doc-checklist) 4절, 시간 순서 기록은 [WORKLOG.md](#doc-worklog).
Mirobot 에피소드의 외부 영상·action·proprio 를 만드는 방법은 [FOLLOW.md](#doc-follow).

실물 D405 수집 코드와 설치·실행 방법: [D405_GUIDE.md](#doc-d405-guide).
Calibrite Classic Mini 색상표 보정과 기존 키보드 조작으로 수집: [COLORCHECKER_MINI.md](#doc-colorchecker-mini).


<a name="doc-dataset-hdf5--0-한눈에"></a>

### 0. 한눈에

- **목표** — Panda 시뮬 90 + Mirobot 실물 10 에피소드를 로더가 읽는 HDF5 로 (10/28 action plan 4·5번)
- **된 것** — Panda 시뮬 쪽 도구가 있고, **90개(색마다 30)를 블록 30.2 mm(실물 20 mm ÷ 0.663)로 다시 만들었다** (11/01, 6-4절). 테이블·블록 색·손목 카메라를 실물에 맞춘 뒤 같은 명령으로 다시 만든다
- **남은 것** — no-op 거르기(Mirobot 데이터를 보고), 정규화 통계(7절, 5번과), Mirobot 쪽([FOLLOW.md](#doc-follow))
- **합친 데이터 (11/02)** — Panda 90 + Mirobot 10 을 `data/hdf5_mix/` 로 합쳐 1차 파인튜닝에 쓴다 → [FINETUNE.md](#doc-finetune) 2절
- **pick up 정교화 (11/02 사용자 결정)** — 실물은 비뚤어지거나 붙은 블록도 집는다. 지금 90개를 먼저 쓰고, 블록 회전·붙은 배치는 1차 파인튜닝 결과가 너무 나쁘면 그때 장면 맞추기와 함께 넣는다 ([ISSUES.md](#doc-issues) 2절)
- **학습은 손목만 (11/01 사용자 결정)** — Mirobot 10개(동료, [MIROBOT_DATA_COLLECTION.md](#doc-mirobot-data-collection))가 손목만이라 Panda 90개도 학습 설정 `use_third_person_images=False` 로 외부 영상을 끈다.
  카메라 구성에 따라 입력 순서가 달라 한 학습에서 섞을 수 없다 — 두 시점은 video 33프레임(손목 2 · 외부 3 · action 4 · value 8칸), 손목만은 25프레임(손목 2 · action 3 · value 6칸).
  Panda 90개는 HDF5 를 다시 만들지 않아도 손목 전용으로 읽힌다(11/01 확인, 공식 LIBERO 통계). `agentview_rgb` 는 HDF5 에 남지만 학습에 쓰지 않는다


<a name="doc-dataset-hdf5--1-목표-형식--cosmos-libero-로더가-읽는-것"></a>

### 1. 목표 형식 — Cosmos LIBERO 로더가 읽는 것

`cosmos_policy/datasets/libero_dataset.py` 기준. 줄 번호는 `cosmos-policy@18a2acc`.

| 무엇 | 형태 | 비고 | 근거 |
| --- | --- | --- | --- |
| `data/demo_<i>/obs/agentview_rgb` | (T, 256, 256, 3) uint8 | 또는 `agentview_rgb_jpeg`. **위아래가 바로 선 영상** (시뮬은 `np.flipud`) | `libero_dataset.py:182-187`, `regenerate_libero_dataset.py:74, 242` |
| `data/demo_<i>/obs/eye_in_hand_rgb` | (T, 256, 256, 3) uint8 | 또는 `eye_in_hand_rgb_jpeg`. **없으면 KeyError** | `libero_dataset.py:189-194` |
| `data/demo_<i>/actions` | (T, 7) → float32 | Panda OSC_POSE 식 (action 번역) | `:196` |
| `data/demo_<i>/robot_states` | (T, 9) → float32 | 손가락 qpos 2 + 손 위치 3 (m, LIBERO world) + 쿼터니언 4 **`xyzw`** | `:200`, `regenerate_libero_dataset.py:222` |
| 지시문 | **파일 이름** | `<아무거나>_SCENE<n>_<단어_단어…>_demo.hdf5` → `SCENE` 뒤 단어를 공백으로 이은 문장 (3절) | `:203-212` |
| 묶음(suite) | `data_dir` 바로 아래 폴더 이름 | 뽑을 때는 폴더와 무관하게 **step 단위로 고르게** 뽑는다 | `:226`, `:519` |

- **한 칸의 짝** — `obs(t)` 는 action(t) 를 넣기 **전** 관측이다 (2절)
- **로더 밖에서 필요한 것** — `data_dir/dataset_statistics.json` (처음 한 번 계산해 저장, `dataset_common.py:262`, 7절), `t5_embeddings.pkl` (지시문 → T5 임베딩, 3절)
- `obs` 의 다른 키(`ee_states`, `joint_states`, `gripper_states`)와 `states`·`rewards`·`dones` 는 로더가 읽지 않는다
- **90/10 은 step 수 비율이다** — 로더가 step 단위로 고르게 뽑으므로, 실물 에피소드가 길면(Mirobot 이 느리면) 실물 비중이 커진다


<a name="doc-dataset-hdf5--2-짝-맞추기--관측은-action-을-넣기-전"></a>

### 2. 짝 맞추기 — 관측은 action 을 넣기 전

- **규칙** — 칸 t 의 영상·`robot_states` 는 action t 를 넣기 **전** 상태다. LIBERO 재생성 코드가 관측을 기록한 뒤 `env.step(action)` 한다
  (`regenerate_libero_dataset.py:213-260`). 실행할 때도 지금 관측을 보고 다음 action 을 낸다
- **왜 중요한가** — 한 칸 밀리면 모델은 "이미 일어난 움직임"을 action 으로 배운다. 형식 검사로는 안 잡히고 학습 결과에서만 드러난다
- **`pickup_to_hdf5` 에서** — W6 `run_pickup` 의 `on_step` 은 action **뒤** 관측을 준다. 그래서 reset 관측부터 한 칸씩 밀어 짝짓고, 마지막 관측은 짝이 없어 버린다
- **확인 방법** — action t 와 손 이동(칸 t → t+1)의 상관을 본다. 짝이 맞으면 한 칸 민 것보다 높다 (결과 6절)


<a name="doc-dataset-hdf5--3-파일-이름--지시문"></a>

### 3. 파일 이름 = 지시문

- **규칙** — 로더는 파일 이름에서 지시문을 만든다. 끝의 `_demo.hdf5` 를 떼고 `_` 로 나눈 뒤, `SCENE` 이 든 단어 뒤의 단어를 공백으로 잇는다 (`libero_dataset.py:203-212`).
  예: `PANDA_SIM_SCENE1_pick_up_the_red_block_on_the_table_demo.hdf5` → "pick up the red block on the table". `SCENE` 앞부분(`PANDA_SIM`)은 버려진다
- **실행할 때 넣는 문장과 글자 하나까지 같아야 한다** — T5 임베딩을 문장 문자열로 찾는다. 다르면 못 찾거나 다른 임베딩이 들어간다
- **지금 문장이 셋이다**

  | 어디 | 문장 |
  | --- | --- |
  | W6 `tasks.py` (실행 쪽) | "Pick up the red block on the table." — 대문자·마침표 |
  | W6 BDDL `:language` | "Pick up the red block on the table" — 대문자 |
  | 시험판 파일 이름 (10/29) | "pick up the red block on the table" — 소문자·마침표 없음 |

- **확정 (10/29, 사용자 결정)** — **소문자·마침표 없음**: `pick up the <색> block on the table`. 체크포인트의 LIBERO 지시문 40개가 모두 이 모양이다(`libero_t5_embeddings.pkl` 열쇠).
  W6 `tasks.py`·BDDL 은 고치지 않는다 — HDF5 는 지시문을 파일 이름에서만 가져온다. 대신 **정책을 실행하는 스크립트는 BDDL·`tasks.py` 의 문장이 아니라 이 문장을 넘긴다**
- **T5** — 우리 지시문은 기존 `libero_t5_embeddings.pkl` 에 없다. 새로 만들려면 `google-t5/t5-11b` 인코더가 필요하다 (`get_t5_emb.py:25`). **크기가 커서 받기 전에 확인한다**


<a name="doc-dataset-hdf5--4-toolspickup_to_hdf5py--panda-시뮬-pick-up--hdf5"></a>

### 4. `tools/pickup_to_hdf5.py` — Panda 시뮬 pick up → HDF5

- **배경** — W6 pick up 은 화면 표시와 손 좌표 JSONL(`--log`)만 남겼고, Cosmos 가 학습할 때 읽는 형식으로 저장하는 기능이 없었다
- **이미 있는 것을 안 쓰고 다시 돌리는 이유** — 있는 것 중 학습용으로 그대로 쓸 수 있는 것이 없다 (10/29 확인)

  | 이미 있는 것 | 못 쓰는 이유 |
  | --- | --- |
  | W6 손 좌표 기록 (`docs/W6/poses/*.jsonl` 18개, `data/pickup/`) | 숫자만 있고 **영상이 없다** |
  | W6 시뮬 영상 (`docs/W6/images/` mp4·gif 19개) | **외부 카메라뿐**(손목 없음 — 로더가 KeyError), 화면 위에 **글자 세 줄**, 크기·간격이 다르다 (mp4 512×512 185프레임 — 145 스텝과 1:1 아님, gif 384×384 6.7 fps), 압축으로 색이 변한다, seed 0–2 의 9개뿐 |

  시뮬은 seed 가 같으면 같은 배치·같은 움직임이 나온다(W6 재현 확인). 그래서 "다시 돌린다" 는 **같은 pick up 을 학습 형식(256×256, 두 카메라, 글자 없음, 스텝과 1:1)으로 다시 찍는 것**이고,
  에피소드 하나에 서버 계산 약 2초라 1번 환경 수정 뒤에도 명령 한 줄로 다시 만든다
- **동작** — 색 × seed 마다 W6 장면을 새로 만들고 `run_pickup` 을 돌린다. step 마다 두 카메라(256×256, `np.flipud`), `robot_states`, 로더가 안 읽는 상태값을
  모으고(`on_step`), action 은 `record` 에서 꺼낸다. **대상 블록을 집어 든** 에피소드만(`target_picked`) 색별 파일 하나에 `demo_0`, `demo_1`, … 로 쓴다.
  `--count N` 이면 색마다 성공이 N 개가 될 때까지 seed 0, 1, 2, … 를 이어 간다 (실패는 건너뜀)
- **실행** — `cosmos-policy/.venv` 에서 (10/29 실행 환경 통일. conda `libero` 에서도 돈다)

  ```bash
  cosmos-policy/.venv/bin/python -m tools.pickup_to_hdf5 --count 30                              # 본 생성 — 색마다 성공 30개
  cosmos-policy/.venv/bin/python -m tools.pickup_to_hdf5 --colors red green blue --seeds 0-1      # 시험판
  ```

  기본 출력은 `data/hdf5/panda_sim` — 폴더 이름(`panda_sim`)이 로더의 묶음 이름이 된다. 데이터는 `data/`(git 제외)
- **선택지와 결정**

  | 항목 | 정한 것 | 누가 · 언제 | 이유 |
  | --- | --- | --- | --- |
  | 지시문 문장 | 소문자·마침표 없음 | 10/29 사용자 결정 (처음엔 임의 판단) | 3절 |
  | 파일 이름·폴더 | `PANDA_SIM_SCENE1_…`, `data/hdf5/panda_sim` | 임의 판단 10/29 | 폴더 이름이 묶음 이름이 된다 |
  | 로더가 안 읽는 키 | `obs/joint_states`·`gripper_states`·`ee_states`(위치 + axis-angle), `phases` 를 남긴다 | 임의 판단 10/29 | 상위집합 기록 원칙 ([계획 6절](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md#로깅-스키마-상위집합-기록-원칙)) |
  | 영상 저장 | 원본 uint8 (JPEG 아님) | action plan 4번 | 로더는 둘 다 읽는다. 원본은 에피소드 하나에 약 57 MB |
  | no-op | 지금은 거르지 않고 세기만. **Mirobot 데이터를 만든 뒤 비율을 보고 정한다** | 10/29 사용자 결정 | Panda 90개는 0개라 결과가 같다. Mirobot 은 기다리는 구간에서 생길 수 있다. LIBERO 재생성은 걸렀다 (`regenerate_libero_dataset.py:89, 209`) |
  | 성공한 것만 | **대상 블록을 집어 들었는가만** 본다 (`target_picked`) | 성공만 남기는 것은 LIBERO 재생성과 같음. 판정 범위는 **10/29 사용자 결정** | 아래 "성공 판정" |
  | 블록 크기 | **30.17 mm** = 실물 20 mm ÷ 배율 0.663 (`--block-mm` 기본값) | 11/01 사용자 결정 | 규칙은 W5 CHECKLIST 4-3 C "크기 = 실물 ÷ s". W6 기본 40 mm(실물 26.5 mm 에 해당)는 실물 크기를 정하기 전 값이라, W6 값은 그대로 두고 W9 도구 기본값으로 바꿨다 |
  | 색마다 개수·seed | 30개, seed 0–29 를 세 색이 같이 쓴다 | 10/29 사용자 결정 (처음엔 임의 판단) | 같은 seed = 같은 블록 배치 — 한 배치를 지시문만 바꿔 세 번 쓴다 (6-2절). 언어 준수율을 직접 가르치는 짝이다 (LIBERO-Goal 과 같은 생각). 다양성이 모자라면 일부 seed 를 색마다 따로 쓴다 |
  | 실행 환경 | **`.venv`** — 따라가기·로더·학습과 같은 환경. 처음엔 conda `libero`(W6 pick up 환경)로 만들었다 | 10/29 사용자 결정 | 두 환경의 렌더링이 미세하게 다르다 ([FOLLOW.md](#doc-follow) 5-3). 지금 90개는 conda `libero` 로 만든 것 — 1번 환경 수정 뒤 `.venv` 로 다시 만든다. 도구는 Python 3.8 에서도 돌게 `common/` 을 쓰지 않는다 |

**성공 판정 (10/29 사용자 결정)** — 성공은 "원하는 블록을 집어 들었는가" 만 본다: 처음엔 안 든 상태에서(`Up` 아님) 손가락이 잡고,
확인 구간(30 스텝) 내내 `Up` 이고 계속 잡고 있다. W6 `pickup_success` 에 있던 **"다른 블록이 1 cm 넘게 밀리면 실패" 는 뺐다.**

- 그 조건은 10/7 블록을 일부러 붙이는 시험을 만들 때 BDDL 영역 검사(`On`)를 대신하려고 넣었고, 1 cm 라는 값의 근거는 기록돼 있지 않다
- 계획서 채점표도 "성공" 과 "간섭(다른 블록을 건드렸는가)" 을 **따로 기록하는 항목**으로 둔다 (`plan/운영기준.md`). 간섭은 성공 조건에 섞지 않고
  에피소드마다 `others_max_move_m`(다른 블록이 움직인 최대 거리)와 `other_blocks_in_place`(옛 판정)로 **기록만** 남긴다
- 10/8 잡는 높이를 바꾼 뒤로 이 조건 때문에 빠진 에피소드는 없었다. 90개에서도 최대 4.3 mm 라 결과는 같다
- W6 `pickup.py` 의 `pickup_success`(W6 뷰어·문서가 쓴다)는 **그대로 둔다** (10/29 사용자 결정) — W6 의 기록(59/60, 60/60)·문서와 코드가 어긋나지 않게


<a name="doc-dataset-hdf5--5-toolscheck_cosmos_datasetpy--cosmos-로더로-읽어-보기"></a>

### 5. `tools/check_cosmos_dataset.py` — Cosmos 로더로 읽어 보기

- **배경** — 1절 표대로 썼어도 실제 학습 코드가 읽는지는 로더로 읽어 봐야 안다. 파일 이름 규칙이나 정규화처럼 표에 드러나지 않는 것이 있다
- **동작** — 학습 설정(`cosmos_policy_experiment_configs.py:41-61` — chunk 16, 이미지 증강, 손목 영상, proprio)과 같은 인자로 `LIBERODataset` 을 만들고,
  에피소드·step 수, 묶음별 step, 지시문, 정규화 통계, 샘플 한 칸의 모양을 찍는다
- **실행** — `cosmos-policy/.venv/bin/python -m tools.check_cosmos_dataset --data-dir data/hdf5`. 데이터를 바꾼 뒤에는 `--recompute-stats`
- **T5 는 가짜다** — 지시문마다 0 으로 채운 (1, 512, 1024) bfloat16 (진짜와 같은 모양)을 임시 파일로 만들어 샘플 모양만 본다. **학습에는 못 쓴다** (임의 판단 10/29)
- **부작용** — 로더가 `<data-dir>/dataset_statistics.json` 과 `dataset_statistics_post_norm.json` 을 만든다. 있으면 다시 계산하지 않고 읽는다


<a name="doc-dataset-hdf5--6-결과-1029"></a>

### 6. 결과 (10/29)


<a name="doc-dataset-hdf5--6-1-시험판--3색--seed-01"></a>

#### 6-1. 시험판 — 3색 × seed 0–1

4절의 시험판 명령. 본 생성(6-2)이 같은 파일 이름으로 덮어써서 지금은 남아 있지 않다.

| | red s0 | red s1 | green s0 | green s1 | blue s0 | blue s1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 칸 수 | 145 | 149 | 144 | 144 | 151 | 147 |
| 성공 | ○ | ○ | ○ | ○ | ○ | ○ |

- **크기·시간** — 에피소드 하나가 **로봇 시간 약 7.3초**(145칸 × 0.05초) 분량이고, 서버가 그것을 계산·렌더링해 쓰는 데 **약 2초**가 걸린다
  (실시간을 기다리지 않는다. 첫 에피소드는 로딩 때문에 5.1초). 파일은 에피소드 하나에 약 57 MB (색마다 2개씩 113–117 MB). LIBERO 규칙의 no-op 0개
- **영상** — 위아래 바로 서 있고, 단계가 settle → lower → lift → verify 순서다
- **쿼터니언** — norm 1, 시작 자세 `xyzw` ≈ (1.000, 0.000, −0.028, 0.000) — 아래를 향한 top-down. x 성분이 에피소드 내내 +1 근처로 이어진다
- **짝** — action t 와 손 이동(t → t+1)의 상관 x 0.947 · y 0.945 · z 0.984. 한 칸 밀면 0.877 · 0.769 · 0.944 로 떨어진다 → 지금 짝이 맞다
- **로더** — 에피소드 6, step 880, 묶음 `panda_sim` 100%. 지시문 3개가 파일 이름에서 정확히 나왔다.
  샘플 한 칸: video (3, 33, 224, 224) uint8, actions (16, 7), proprio (9,), future_proprio (9,) — 모양 정상


<a name="doc-dataset-hdf5--6-2-본-생성--색마다-30개-90개"></a>

#### 6-2. 본 생성 — 색마다 30개 (90개)

`python -m tools.pickup_to_hdf5 --count 30` (conda `libero`, 3분 31초).

- **90/90 성공**, 실패한 seed 없음 → 세 색 모두 seed 0–29. 에피소드 길이 143–153칸(평균 146, 로봇 시간 약 7.3초), 전체 13,140칸
- **크기** — 색마다 약 1.72 GB, 모두 4.9 GB (`data/hdf5/panda_sim/`, git 제외)
- **같은 seed 의 세 색은 첫 화면이 같다** — 30 seed 모두 외부 영상 첫 프레임이 픽셀까지 같다. 한 블록 배치를 지시문만 바꿔 세 번 쓴 셈이라,
  "같은 장면에서 지시문에 따라 다른 블록으로 간다" 를 배우는 짝이 된다
- **다른 블록이 움직인 거리** — 최대 4.3 mm. 옛 1 cm 조건을 넘은 에피소드 0개
- **로더** — `check_cosmos_dataset --recompute-stats`: 에피소드 90, step 13,140, 지시문 3개, 샘플 모양은 시험판과 같다


<a name="doc-dataset-hdf5--6-3-눈으로-확인--hdf5-에서-mp4-로-꺼내기"></a>

#### 6-3. 눈으로 확인 — HDF5 에서 mp4 로 꺼내기

`tools/hdf5_to_mp4.py` — 학습에 들어가는 바로 그 프레임을 사람이 보려고 만들었다(`pickup_to_hdf5` 는 영상 파일을 따로 만들지 않는다).
왼쪽 외부·오른쪽 손목을 2배로 늘려 나란히, 20 fps(로봇 시간 그대로). 프레임 위에는 아무것도 그리지 않고, 칸 번호·단계·action·robot_states 는 아래 띠에 적는다.

```bash
python -m tools.hdf5_to_mp4 data/hdf5/panda_sim/*.hdf5 --random 2 --out docs/W9/hdf5_check   # 난수 seed 20261029
```

색마다 무작위 2개 → 서버 `docs/W9/hdf5_check/` 에 6개 (각 1.3–1.4 MB, 7.15–7.5초, **git 제외** — 위 명령으로 다시 만든다): red seed 14·17, green seed 7·20, blue seed 11·14.
**red 14 와 blue 14 는 같은 배치에서 지시문만 다른 짝**이다 — 같은 76번째 칸에서 각각 빨강·파랑 블록을 잡고 있다(손가락 0.0194).


<a name="doc-dataset-hdf5--6-4-블록-302-mm-로-다시-만든-90개-1101"></a>

#### 6-4. 블록 30.2 mm 로 다시 만든 90개 (11/01)

`cosmos-policy/.venv/bin/python -m tools.pickup_to_hdf5 --count 30` (`.venv`, 3분 7초). 6-1·6-2·6-3 의 숫자는 그 전 40 mm · conda `libero` 데이터 기준이다.

- **90/90 성공**, 실패한 seed 없음 (세 색 모두 seed 0–29). 칸 143–154, 합 13,141. 다른 블록 최대 이동 10.9 mm (기록만)
- **"잡음" 손가락 값이 바뀐다** — lift·verify 구간 중앙 **0.0140** (0.0136–0.0146). 40 mm 블록 때는 0.0191 이었다 → B' 잡음 값을 0.0140 으로 고치고, 동료 Mirobot 10개는 손가락만 다시 계산한 사본을 `data/hdf5_mix/mirobot_real/` 에 만들었다 ([FOLLOW.md](#doc-follow) 3-4절)
- **블록 배치 범위** — 중심 x −0.2882 ~ −0.1108, y −0.1558 ~ 0.1528 m. W6 가 의도한 범위(x −0.2819 ~ −0.1160, y ±0.1508)보다 최대 6 mm(시뮬, Mirobot 기준 약 4 mm) 넓다 —
  BDDL 영역을 40 mm 블록 반지름에 맞춰 넓혀 두었는데 블록이 작아졌기 때문. 가장 가까운 두 블록 중심 간격 최소 42.7 mm (면 사이 약 12.5 mm)
- **로더** — 손목만(`use_third_person_images=False`), 공식 LIBERO 통계: 에피소드 90, step 13,141, video (3, 25, 224, 224)
- 40 mm 데이터는 `data/hdf5_archive/2026_10_29-panda_sim_40mm_conda/` 로 옮겼다 (git 제외). `data/hdf5/dataset_statistics*.json` 은 그 40 mm 시험판에서 계산한 옛 통계다 — 학습에는 공식 LIBERO 통계를 쓴다


<a name="doc-dataset-hdf5--7-정규화-통계-문제"></a>

### 7. 정규화 통계 문제

로더는 데이터에서 min·max 를 계산해 `2(x − min)/(max − min) − 1` 로 [−1, 1] 에 편다 (`dataset_utils.py:201-209`).
우리 데이터는 범위가 좁아서, 같은 값이 LIBERO 체크포인트 때보다 훨씬 크게 펴진다. 시험판(6개)에서 처음 보았고(약 36–39배), 90개로 다시 쟀다.

| | 우리 90개 | LIBERO 체크포인트 통계 | 배율 |
| --- | --- | --- | ---: |
| 회전 action x | −0.010 ~ 0.011 | −0.258 ~ 0.356 | 약 29배 |
| 회전 action y | −0.114 ~ 0.044 | −0.375 ~ 0.375 | 약 5배 |
| 회전 action z | −0.012 ~ 0.011 | −0.364 ~ 0.375 | 약 32배 |
| proprio 쿼터니언 x | 1.000 근처 (소수 셋째 자리까지 같음) | 0.29 ~ 1.0 | — 거의 변하지 않아 작은 흔들림이 [−1, 1] 로 부풀려짐 |

우리 값은 모두 LIBERO 통계 범위 안이다.

| 선택지 | 방법 | 좋은 점 | 걸리는 점 |
| --- | --- | --- | --- |
| A. 우리 데이터로 계산 | 그대로 둔다 (로더 기본) | 우리 값이 [−1, 1] 을 넓게 쓴다 | 체크포인트가 배운 "숫자의 뜻"이 바뀐다. 거의 안 변하는 칸은 흔들림이 부풀려진다 |
| B. LIBERO 통계 그대로 | `libero_dataset_statistics.json` 을 `data_dir` 에 `dataset_statistics.json` 으로 둔다 — 로더가 계산하지 않고 읽는다 | 체크포인트와 같은 뜻으로 이어서 배운다 | 우리 값은 [−1, 1] 의 좁은 부분만 쓴다 |

~~아직 정하지 않았다~~ → **B (공식 LIBERO 통계)** — 동료 파이프라인이 이렇게 했다(`docs/W9/data/hdf5/dataset_statistics.json`, 11/01 확인).
상수에 가까운 칸을 자체 min·max 로 펴면 0 나누기·흔들림 증폭이 생긴다는 같은 이유다. 손목 전용으로 Panda 90개를 읽을 때도 이 통계를 쓴다 (6-4절).


<a name="doc-dataset-hdf5--8-실물-녹화와-비교--issuesmdissuesmd-로-옮김-1102"></a>

### 8. 실물 녹화와 비교 → [ISSUES.md](#doc-issues) 로 옮김 (11/02)

11/02 에 여기 적었던 내용은 걸리는 점 문서로 옮겼다 — 실물 녹화에 남은 것(옛 8-1) → [ISSUES.md](#doc-issues) 4절,
장면 비교(옛 8-2)·pick up 정교화 결정 → 2절, 블록 좌표 결정·검사 → 3절. 손목 카메라 화면이 돌고 기우는 문제는 1절.

---

<a name="doc-finetune"></a>

## 1차 파인튜닝 Panda 90 + Mirobot 10


> **기록** · 확인 2026-11-02 · 기준 `cosmos-policy@18a2acc`, 동료 진입점 `docs/W9/d405/train.py` · `tools/train_cosmos_libero.py`, 서버 RTX 4090 24 GB × 4
> Panda 시뮬 90 + Mirobot 실물 10 을 합쳐 LIBERO 체크포인트에서 처음으로 끝까지 학습한다. 합친 데이터, 실행 방법, GPU 시간 측정과 설정 결정, 본학습 상태, 평가 경로.

할 일과 상태는 [CHECKLIST.md](#doc-checklist) 4절, 시간 순서 기록은 [WORKLOG.md](#doc-worklog) 11/02 20–22.
HDF5 형식은 [DATASET_HDF5.md](#doc-dataset-hdf5), 걸리는 점은 [ISSUES.md](#doc-issues).


<a name="doc-finetune--0-한눈에"></a>

### 0. 한눈에

- **왜** — 11/02 사용자 방향: 결과와 상관없이 합쳐서 1차 파인튜닝까지 먼저 하고, 결과가 너무 나쁘면 그때 pick up 정교화나 Mirobot 이미지 재가공 ([ISSUES.md](#doc-issues) 0절)
- **데이터** — `data/hdf5_mix/`: 에피소드 100, step 17,524 (Panda 75% : Mirobot 25%), 손목만, 공식 LIBERO 통계, T5 세 문장 (2절)
- **설정** — **GPU 2개 · 2000 step** (11/02 사용자). GPU 4개가 오히려 느렸다 — 초당 2.0 vs 2.7 샘플 (4·5절)
- **상태** — 11/02 10:47 시작, 진행 중 (step 당 약 5.9 s). 1000 step 체크포인트 12:30 전후, 2000 step 14:10 전후 예상. **성능 결과는 아직** (6절)
- **평가** — 정책을 돌려 볼 도구가 아직 없다. W10 에서 만든다 (7절)


<a name="doc-finetune--1-배경"></a>

### 1. 배경

- 동료의 Mirobot 학습은 **GPU 4개로 가중치 1회 갱신 점검**(smoke)이었다 — 경로가 돈다는 확인이지 학습된 모델은 아니다
  ([MIROBOT_DATA_COLLECTION.md](#doc-mirobot-data-collection) 1·9절). `outputs/cosmos_policy/w9_mirobot/` 에도 `iter_000000001` 체크포인트 3개뿐이다
- 그래서 이번이 **처음으로 끝까지 하는 학습**이다. 실물 빨강·초록 녹화(2번 요청)는 시간이 걸려, 그동안 지금 데이터(Panda 세 색 90 + Mirobot 파랑 10)로 돌린다


<a name="doc-finetune--2-합친-데이터-datahdf5_mix"></a>

### 2. 합친 데이터 `data/hdf5_mix/`

| 경로 | 내용 |
| --- | --- |
| `panda_sim/` (3 파일, 각 약 120 KB) | 원본 `data/hdf5/panda_sim/`(90개, 4.9 GB)을 **외부 링크로 가리키는 얇은 HDF5** — 데모마다 `observation_mode=wrist_only`, `wrapped_from` 속성. `tools/wrap_hdf5.py` |
| `mirobot_real/` (10 파일, 675 MB) | 동료 HDF5 의 손가락만 0.0140 으로 고친 사본 (11/01, `tools/rewrite_fingers.py`, [FOLLOW.md](#doc-follow) 3-4절) |
| `dataset_statistics.json` | 공식 LIBERO 통계 — HF 캐시 `libero_dataset_statistics.json` 과 같고, 동료 `docs/W9/data/hdf5/dataset_statistics.json` 과도 같다 ([DATASET_HDF5.md](#doc-dataset-hdf5) 7절) |
| `t5_embeddings.pkl` (3.1 MB) | 지시문 3개 `pick up the {red, green, blue} block on the table` |
| `loader_validation.json`, `training_config_validation.json`, `dataset_statistics_post_norm.json`, `*.log` | 검사 결과와 실행 기록 |


<a name="doc-finetune--2-1-심볼릭-링크-대신-얇은-hdf5-임의-판단"></a>

#### 2-1. 심볼릭 링크 대신 얇은 HDF5 (임의 판단)

처음엔 심볼릭 링크로 합쳤다. 동료 `docs/W9/d405/train.py` 의 `observation_mode` 가 Panda 데모에 그 속성이 없어 `two_view` 로 읽고
"Do not mix wrist-only and two-view episodes" 로 멈췄다 (`tools/check_cosmos_dataset.py` 도 같은 함수를 쓴다).
원본은 고치지도 복사하지도 않기로 해서, 데이터는 원본을 가리키고 속성만 더한 파일을 만들었다. **원본을 옮기거나 지우면 이 파일들은 읽히지 않는다.**


<a name="doc-finetune--2-2-t5-임베딩"></a>

#### 2-2. T5 임베딩

동료 `docs/W9/d405/make_t5.py` 로 만들었다 — GPU 0 하나, float32(동료와 같은 방식), 567 s. 파랑 임베딩은 동료 것과 비트 단위로 같다.
모델은 동료가 받아 둔 HF 캐시(T5-11B 약 43 GB)를 오프라인으로 읽었다 — 캐시 크기·파일 변화 없음.


<a name="doc-finetune--2-3-검사-결과"></a>

#### 2-3. 검사 결과

| 검사 | 결과 |
| --- | --- |
| 로더 (`tools/check_cosmos_dataset.py`, 실제 T5, 공식 통계) | passed, `training_ready` True. 에피소드 100, step 17,524, 지시문 3개. 샘플 201개 · 배치 video (2, 3, 25, 224, 224), actions (2, 16, 7) 모두 유한 |
| 묶음별 step | `panda_sim` 13,141 (**75%**) : `mirobot_real` 4,383 (**25%**) — 로더가 묶음 구분 없이 step 단위로 고르게 뽑아 (`libero_dataset.py:519` `idx % num_steps`) 90/10 이 아니라 75:25 다. **1차는 그대로 둔다** (임의 판단, 조정 안 함) |
| 정규화 | 공식 통계로 편 값이 모두 [−1, 1] 안. 쿼터니언 x 만 통계 최댓값 1.0 에 붙어 반올림 수준으로 넘는 칸이 있다 |
| 학습 설정 (`train.py --dryrun`, GPU 안 씀) | passed — `wrist_only`, `state_t` 7, 조건 프레임 3, 25 프레임, 외부 영상 입력 없음. 이때는 GPU 4개 · 1000 step 으로 풀어 봤고, 실제 본학습 값은 6절 `config.yaml` 로 확인 |


<a name="doc-finetune--2-4-다시-만들기"></a>

#### 2-4. 다시 만들기

```bash
cosmos-policy/.venv/bin/python -m tools.wrap_hdf5 data/hdf5/panda_sim/*.hdf5 \
  --out data/hdf5_mix/panda_sim --attr observation_mode=wrist_only
# GPU 를 쓴다 — 사용자가 tmux 에서 (3절)
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 CUDA_VISIBLE_DEVICES=0 \
  cosmos-policy/.venv/bin/python -m docs.W9.d405.make_t5 data/hdf5_mix --model google-t5/t5-11b
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 cosmos-policy/.venv/bin/python -m tools.check_cosmos_dataset \
  --data-dir data/hdf5_mix --statistics <HF 캐시>/libero_dataset_statistics.json \
  --t5 data/hdf5_mix/t5_embeddings.pkl --report data/hdf5_mix/loader_validation.json
```

- `mirobot_real/` 은 `tools/rewrite_fingers.py` 로 만든다 ([FOLLOW.md](#doc-follow) 3-4절)
- **git** — `data/hdf5_mix/` 의 json·pkl·log(약 3.2 MB)가 git 에 잡힌다 (`*.hdf5` 는 빠짐). 10/29 부터 `data/` 가 추적되는 문제 때문이다. 커밋하지 않았다 — 미정 ([CHECKLIST.md](#doc-checklist) 4-3 저장 위치)


<a name="doc-finetune--3-실행--사용자가-tmux-에서-직접"></a>

### 3. 실행 — 사용자가 tmux 에서 직접

GPU 작업(학습·시간 측정·T5)은 **사용자가 tmux 에서 직접 실행**한다 (11/02 사용자 요청). 서버 GPU 를 같이 쓰므로 `nvidia-smi` 를 보고 `CUDA_VISIBLE_DEVICES` 로 고른다.

```bash
cd <USER_PATH>/UROP
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export CUDA_VISIBLE_DEVICES=0,1
CKPT=$(cosmos-policy/.venv/bin/python -c 'from huggingface_hub import hf_hub_download; print(hf_hub_download("nvidia/Cosmos-Policy-LIBERO-Predict2-2B", "Cosmos-Policy-LIBERO-Predict2-2B.pt", local_files_only=True))')
echo "$CKPT"
cosmos-policy/.venv/bin/python -m docs.W9.d405.train \
  --cosmos-repo cosmos-policy --data-dir data/hdf5_mix --checkpoint "$CKPT" \
  --gpus 2 --steps 2000 --job-name w9_mix_p90m10_2000 --run \
  2>&1 | tee outputs/cosmos_policy/w9_mirobot/w9_mix_p90m10_2000.log
```

시간 측정은 같은 명령에서 `--steps 20`, `--job-name w9_mix_timing20_2gpu`(또는 `_4gpu` 와 `CUDA_VISIBLE_DEVICES=0,1,2,3` · `--gpus 4`).

- **`--gpus` 는 `CUDA_VISIBLE_DEVICES` 의 GPU 개수와 같아야 한다** — 모델을 그 수로 나눠 든다 (`model.config.fsdp_shard_size`)
- **두 학습을 동시에 돌리려면 포트를 다르게** — 예전에는 12341 로 고정이라 못 돌렸다. 11/11 부터 `--master-port` 로 바꾼다 ([../W11/Trainingbatch.md](../W11/README.md#doc-trainingbatch))
- **`HF_HUB_OFFLINE=1` 필수** — 설정을 읽을 때 Video2World·ALOHA 체크포인트도 `hf_hub_download` 로 찾는다. 캐시에 있어서 오프라인이면 받지 않는다 (11/02 설정 확인)
- 서버 메모리는 GPU 프로세스마다 이미지 약 6.9 GB 를 올린다 — 손목만 학습해도 외부 영상까지 읽는다
- 체크포인트는 `outputs/cosmos_policy/w9_mirobot/<job>/checkpoints/iter_<번호>` (DCP 형식), 1000 step 마다 (`save_iter`, `cosmos_policy_experiment_configs.py:151`)

**loss 보기** — 5 step 마다 rank 0 의 한 배치 값이 찍힌다 (`iter_speed.py:86`, `logging_iter` 5 — `cosmos_policy_experiment_configs.py:91`). 한 배치 값이라 들쭉날쭉하니 수백 step 의 추세를 본다.

```bash
grep -a -o -E "[0-9]+ : iter_speed [0-9.]+ seconds per iteration \| Loss: [0-9.]+" outputs/cosmos_policy/w9_mirobot/w9_mix_p90m10_2000.log | tail
```


<a name="doc-finetune--4-gpu-시간-측정-1102"></a>

### 4. GPU 시간 측정 (11/02)

20 step 씩 두 번. step 은 **가중치를 한 번 갱신하는 단위**다 — GPU 마다 batch 1 을 8 번 누적한 뒤 1 을 센다 (`trainer.py:237-240`).

| | GPU 2개 (`w9_mix_timing20_2gpu`) | GPU 4개 (`w9_mix_timing20_4gpu`) |
| --- | --- | --- |
| step 당 시간 | **5.88–5.89 s** | 15.74–15.83 s |
| step 당 샘플 | 16 (2 × 1 × 8) | 32 (4 × 1 × 8) |
| **초당 샘플** | **2.7** | 2.0 |
| GPU 메모리 (최대 할당 / 예약) | 17.3 / 19.2 GB | 9.7 / 10.9 GB |
| 준비 (모델 + 데이터 로더) | 8.9 + 8.0 s | 9.8 + 12.2 s |
| 20 step | 10:26:13 – 10:28:19 (약 2분) | 10:39:39 – 10:45:04 (약 5.5분) |
| 체크포인트 저장 | 약 1.5분, 11 GB | 약 1분, 7.4 GB |

- **GPU 4개가 약 25% 느리다.** 원인은 GPU 사이 데이터 주고받기(PCIe 연결)로 추정한다 — 확인하지 않았다
- 사전학습 가중치는 정상으로 올라갔다 — `text2world_model.py:840` 이 `_IncompatibleKeys(missing_keys=[], unexpected_keys=[], incorrect_shapes=[])` 를 찍는다.
  로그의 "Training from scratch" 는 이 job 의 학습 상태(step 수·optimizer)를 이어받을 체크포인트가 없다는 뜻이다
- 측정 모델은 **사실상 학습 전**이다 — 5절 warmup 때문에 20 step 째 학습률이 약 2e-7
- 측정 체크포인트 두 개(11 GB + 7.4 GB)는 쓸모가 없다 — 지울지 미정
- 계획서의 GPU 원칙 "평소 2장, 4장은 협의" ([../plan/UROP_프로젝트_계획.md](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md) 2절)와도 맞는다


<a name="doc-finetune--5-결정-1102-사용자--gpu-2개--2000-step"></a>

### 5. 결정 (11/02, 사용자) — GPU 2개 · 2000 step

| | 1000 step | **2000 step (결정)** |
| --- | --- | --- |
| 시간 (GPU 2개) | 약 1시간 40분 | 약 3시간 20분 |
| 데이터를 보는 횟수 (17,524 샘플) | 약 0.9 번 | 약 1.8 번 |
| 학습률 | 내내 warmup 중 | 앞 절반 warmup, 뒤 절반은 목표 근처 |
| 체크포인트 | 1000 | 1000 · 2000 — 둘을 비교할 수 있다 |

- **GPU 2개** — 더 빠르고, 남는 2·3번은 평가 작업에 쓴다
- **warmup** — 학습률은 처음 1000 step 동안 목표의 1e-6 배에서 1 배까지 선형으로 오른다 (`cosmos_policy_experiment_configs.py:100-106`).
  목표 학습률은 동료 진입점 값 1e-5 다 (`train.py:64` — 공식 LIBERO 실험 설정은 1e-4, `:98`). 1000 step 으로 끝내면 목표에 닿자마자 끝난다


<a name="doc-finetune--6-본학습-상태-1102-1051-기준"></a>

### 6. 본학습 상태 (11/02 10:51 기준)

| 항목 | 값 |
| --- | --- |
| job | `w9_mix_p90m10_2000` — GPU 0·1, 로그 `outputs/cosmos_policy/w9_mirobot/w9_mix_p90m10_2000.log` |
| 실제 설정 (`config.yaml`) | `fsdp_shard_size` 2, `max_iter` 2000, `grad_accum_iter` 8, lr 1e-5, `save_iter` 1000, `logging_iter` 5, `use_third_person_images` False |
| 시작 | 10:47:22 실행, 10:47:45 학습 시작 |
| 진행 | 10:50:51 에 30 step, step 당 5.75–5.99 s, loss 3.2–8.5 (한 배치 값) |
| 재현 | 같은 seed 라 처음 두 step 의 loss 가 2 GPU 측정과 같다 (4.2508, 8.5381) — 같은 데이터·설정이 들어갔다 |
| 예상 | 1000 step 체크포인트 12:30 전후, 2000 step 14:10 전후 (저장 시간 포함) |
| **성능** | **아직 모른다** — 정책을 돌려 볼 도구가 없다 (7절) |


<a name="doc-finetune--7-평가-경로--있는-것--빠진-것-1102-조사-읽기만"></a>

### 7. 평가 경로 — 있는 것 / 빠진 것 (11/02 조사, 읽기만)

| 경로 | 지금 있는 것 | 빠진 것 |
| --- | --- | --- |
| (a) Panda 시뮬 (W6 3색 장면) | `run_libero_eval.py` — 공식 LIBERO 묶음만 받는다 (`:289` assert). 관측 준비 `prepare_observation` (`:324`), 정책 실행 `cosmos_utils.py:851 get_action`, 손목만 옵션 | W6 `create_env` + 관측 준비 + action 묶음 실행 + 판정을 묶은 스크립트. **학습에 seed 0–29 를 썼으니 평가는 30 부터** |
| (b) Mirobot 실물 | 조각만 — `tools/action_to_poses.py` → `poses_to_gcode.py` → `run_gcode.py` (열린 고리, 일괄), 통신 `server/bridge_client.py` · `robot/serial_bridge.py` | 실시간 루프 전체 — D405 프레임에 학습과 같은 처리(색 보정, 가운데 자르기, 256), `?` → proprio (`common/proprio.py`), action 묶음 → 명령, 묶음마다 실제 자세로 다시 맞추기 ([../W5/CHECKLIST.md](../W5/README.md#doc-checklist) 2-4) |
| (c) 오프라인 | 없음 | HDF5 에피소드로 예측 action 오차를 재는 스크립트. 지금은 100개가 모두 학습에 들어가 떼어 둔 데이터가 없다 |

- 학습한 체크포인트는 DCP 형식이다 — 추론 로더가 DCP 를 읽는다 (`cosmos_policy/_src/predict2/utils/model_loader.py:205`)
- 평가 지표는 계획서의 **언어 준수율** — 세 블록 중 지시한 색 쪽으로 손을 뻗었나, 목표 60%, 무작위 33% ([../plan/UROP_프로젝트_계획.md](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md) 1절). 평가 도구와 함께 W10 에서 다룬다

---

<a name="doc-follow"></a>

## 시뮬 Panda 따라가기 Mirobot 에피소드의 외부 영상, action, proprio


> **설계** · 확인 2026-10-29 · 기준 10/28 결정([CHECKLIST.md](#doc-checklist) 0절), `common/proprio.py`, [../W5/ACTION_MEANING.md](../W5/README.md#doc-action-meaning) 1-4
> Mirobot 실물 에피소드에서 외부 영상(시뮬)·action 라벨·proprio 를 만드는 방법. (나) 방식을 고른 이유, 한 칸 앞 목표,
> 실물 자세 → proprio 변환(B' 포함), 따라가기 오차 측정 결과와 남은 결정.

할 일과 상태는 [CHECKLIST.md](#doc-checklist) 3절, 시간 순서 기록은 [WORKLOG.md](#doc-worklog).
만든 칸을 HDF5 로 쓰는 형식은 [DATASET_HDF5.md](#doc-dataset-hdf5).


<a name="doc-follow--0-한눈에"></a>

### 0. 한눈에

> **11/01 바뀜** — 학습은 손목만 쓴다(Panda 90 · Mirobot 10 모두). Mirobot 녹화가 블록 배치를 기록하지 않아 시뮬 외부 영상을 실물 장면과 맞출 수 없었다.
> Mirobot 10개는 동료 파이프라인([MIROBOT_DATA_COLLECTION.md](#doc-mirobot-data-collection) — 빈 탁상 Panda 가 다음 실물 자세를 따라가며 action 을 만든다)으로 만든 것을 쓴다.
> 이 문서의 외부 영상 부분은 그 전의 설계·측정 기록으로 남긴다. proprio 변환(3절)과 따라가기 늦음 측정(4절)은 그대로 유효하다

- **문제** — Mirobot 쪽 카메라는 손목 D405 하나다. 외부 영상은 시뮬 Panda 것을 쓰는데, 두 영상이 다른 로봇에서 나온다
- **방법 (나)** — 녹화가 끝난 뒤 서버에서, 시뮬 Panda 가 실물 자세 기록을 0.05초 격자로 따라가며 외부 영상과 action 라벨을 만든다
- **된 것** — 실물 자세 → proprio 변환과 왕복 확인 (3절), 따라가기 도구 `tools/follow_record.py` (4-2절), **10/5 실물 기록으로 따라가기 오차 측정 — 늦음 약 0.14 s** (4-3절)
- **정한 것 (10/29)** — 간단한 버전으로 가고 10/5 실물 기록으로 확인, 새 도구 파일, 실행 환경 `.venv` (5절)


<a name="doc-follow--1-왜-나-방식인가"></a>

### 1. 왜 (나) 방식인가


<a name="doc-follow--1-1-문제--두-영상이-다른-로봇에서-나온다"></a>

#### 1-1. 문제 — 두 영상이 다른 로봇에서 나온다

Panda 시뮬 에피소드는 외부·손목 카메라가 같은 Panda 를 같은 스텝에서 찍으니 맞출 것이 없다.
Mirobot 에피소드는 외부 영상은 시뮬 Panda, 손목 영상은 실물 Mirobot 이 찍는다 (10/28 — 외부 카메라를 아직 달 수 없음).
그런데 두 로봇은 같은 pick up 을 같은 속도로 하지 않는다.

```
시뮬 Panda (원본 pick up)   접근──내림─집기─들기                  145 스텝 안팎 ≈ 7.2초
실물 Mirobot (G-code 실행)  접근──────내림──────집기────들기       (10/5 실측으로는 약 2.34배 느림)
                                     ↑ 같은 시각: 시뮬은 집는 중, 실물은 아직 내려가는 중
```

속도 차이는 구간마다 달라서(이동, 그리퍼 닫기) 시간을 한 번 밀거나 늘리는 것으로는 맞지 않는다.
**시각이 아니라 동작 진행(자세)으로 맞춰야 한다.**


<a name="doc-follow--1-2-선택지와-결정"></a>

#### 1-2. 선택지와 결정

| | (가) 시뮬 원본에서 골라 붙이기 | (나) 시뮬 Panda 가 실물을 따라가며 다시 찍기 |
| --- | --- | --- |
| 방법 | 실물의 순간마다 시뮬 원본에서 손이 같은 자리였던 스텝의 외부 영상을 붙인다 | 실물 자세 기록을 시뮬 Panda 가 0.05초 격자로 따라가고, 스텝마다 외부 영상을 새로 찍는다 |
| action 라벨 | 따로 만들어야 한다 — 원본 action 도 시간이 안 맞는다 | **같은 시뮬에서 같이 나온다** (W5 9/30 라벨 방식) |
| 남는 어긋남 | 같은 자세 찾기 오차, 멈춘 구간의 모호함 | 시뮬이 실물을 늦게 따라가는 정도 (4절) |

**(나) 로 정했다 (10/28, 사용자 결정).** 라벨을 만들려면 어차피 시뮬 Panda 가 실물을 따라가야 하는데(W5), 같은 시뮬에서 외부 영상까지 찍으면
외부 영상·손목 영상·proprio·action 이 모두 실물 시각 기준의 같은 칸에 묶인다.

- **두 영상은 시계로 직접 맞추지 않는다** — 둘 다 실물 자세 기록에 묶인다. 손목은 **시각**으로(같은 시계의 프레임 시각),
  외부는 **자세**로(시뮬이 그 자세를 따라간다)
- **0.05초는 바꾸지 않는다** — LIBERO 제어 주기(20 Hz)다. 바꾸면 같은 action 이 다르게 움직인다 (action 번역의 전제, ACTION_MEANING 1-4)
- **정책을 실행할 때는** 번역기의 시뮬 Panda 가 명령을 직접 내므로 외부 영상과 실물이 저절로 같은 순간이다. 어긋남은 학습 데이터를 만들 때만의 문제다


<a name="doc-follow--1-3-녹화가-끝난-뒤에-맞춘다-1028"></a>

#### 1-3. 녹화가 끝난 뒤에 맞춘다 (10/28)

학습 데이터를 모으는 단계라 **실시간으로 맞출 필요가 없다** — 녹화 뒤 서버에서 몇 번이든 다시 돌린다 (사용자 지적).
다만 맞추는 데 필요한 재료는 녹화할 때 남겨야 한다. 빠지면 다시 찍어야 한다.

| 녹화 때 남길 것 | 없으면 |
| --- | --- |
| 손목 프레임마다 시각 — 로봇 기록과 같은 시계 | 어느 프레임이 어느 자세 때인지 모른다 (MP4 의 "초당 30장"은 프레임이 빠지면 틀어진다) |
| 로봇 상태 기록 — 시각 포함, 20 Hz 이상 | 기록 사이 자세를 추정해야 한다 (10/5 는 11.3 Hz) |
| 그리퍼 명령(`M4 S`)과 시각 | 시뮬 그리퍼를 언제 닫을지 모른다 |
| 블록 배치(seed) | 시뮬 외부 영상에 블록을 같은 자리에 놓을 수 없다 |


<a name="doc-follow--2-한-칸-앞-목표--t_k1"></a>

### 2. 한 칸 앞 목표 — `t_(k+1)`

격자 `t_k = t_start + k × 0.05 s`. 스텝 k 에서 시뮬 Panda 의 목표는 **`t_(k+1)` 의 실물 자세**다.

- 칸 k 의 그림·proprio 는 action k 를 내기 **전** 상태다 ([DATASET_HDF5.md](#doc-dataset-hdf5) 2절 짝 규칙). 그러면 action k 는 "지금(t_k) → 다음(t_(k+1))" 이어야 한다
- W5 ACTION_MEANING 1-4 에는 "스텝 k 의 목표 = k × 0.05초 자세" 로 적혀 있다. 그대로면 라벨이 한 칸 밀린다
- 녹화 뒤 처리라 다음 자세를 이미 안다 — 실시간이면 못 하는 일이다

```
칸 k = ( 외부: 시뮬 스텝 k 렌더링 | 손목: t_k 에 가장 가까운 실물 프레임 |
         proprio: 실물 t_k 자세 → Panda 형식, 손가락은 B' | action k: 시뮬이 t_(k+1) 로 가도록 낸 것 )
```


<a name="doc-follow--3-실물-자세--proprio--commonpropriopy"></a>

### 3. 실물 자세 → proprio — `common/proprio.py`


<a name="doc-follow--3-1-결정-1028-사용자"></a>

#### 3-1. 결정 (10/28, 사용자)

| 칸 | 결정 | 이유 |
| --- | --- | --- |
| 위치·자세 7칸 | **실물 Mirobot 기록**을 Panda 형식으로 변환 (따라가는 시뮬 값이 아니라) | 정책을 실행할 때도 proprio 는 실물에서 온다 (W5) — 학습과 실행의 출처가 같아야 한다 |
| 손가락 2칸 | **B'** — Mirobot `M4` 명령 기준, 값은 Panda 뜻 | 아래 |

**B' 를 고른 이유** — Panda 손가락 값은 "블록을 잡았는가"를 담는다. 시뮬 pick up(40 mm 블록)에서 열림 0.0396–0.0399, **잡고 있으면 0.019 근처에서 멈추고**,
빈손으로 끝까지 닫으면 0 근처다. 서보 명령을 단순히 S30 → 0.04, S70 → 0 으로 바꾸면 실물이 블록을 잡아도 0 근처가 나와,
모델 입장에서 Mirobot 성공 장면이 모두 "빈손으로 닫음"처럼 보인다 — 같은 학습 데이터 안의 Panda 90개와 뜻이 반대가 된다.
그리고 서보는 실제 위치를 알려 주지 않아(명령값뿐) 측정값인 위치·자세와 종류가 다르다.

| Mirobot 명령 | 손가락 값 (왼쪽. 오른쪽은 부호 반대) | 근거 |
| --- | --- | --- |
| 열기 | 0.0398 | W6 시뮬 pick up red s0 (10/7) approach·lower 0.0396–0.0399 |
| 닫기 | **0.0140** (11/01) | W9 Panda 90개 lift·verify 중앙 — 블록 30.2 mm(실물 20 mm ÷ 0.663). 그 전 40 mm 블록 때는 0.0191 |
| 그 사이 | 두 값을 잇는다. 닫히는 시간은 손목 영상(손가락이 보임)으로 잰다 | — |


<a name="doc-follow--3-2-배경과-동작"></a>

#### 3-2. 배경과 동작

- **배경** — 변환 계산은 `tools/poses_to_gcode.py` 의 역변환 검산 안에 묶여 있어 다른 곳에서 부를 수 없었고, 위치만 확인했지 자세(쿼터니언) 왕복은 확인한 적이 없었다
- **함수** (표준 라이브러리만, `common/` 규약)

  | 함수 | 하는 일 |
  | --- | --- |
  | `settings_from_gcode` | G-code 머리말에서 만들 때 쓴 점 · 짝 · 배율 · 공구 · 자세 모드를 읽는다. 다르게 읽으면 궤적 전체가 밀리거나 기운다 |
  | `mirobot_to_libero_pose` | Mirobot 플랜지 자세(X Y Z mm, A B C 도) → LIBERO 파지점 위치(m) + 쿼터니언. Panda 시작 자세(기준)는 부르는 쪽이 준다 |
  | `align_sign` | q 와 −q 중 기준 쪽 부호를 고른다 |
  | `fingers` | B': 닫힌 정도 0(열림) ~ 1(블록을 잡음) → Panda 손가락 두 칸 |
  | `robot_states` | 손가락 2 + 위치 3 + 쿼터니언 `xyzw` 4 |

- **쿼터니언 부호** — q 와 −q 는 같은 자세지만 숫자가 다르다. LIBERO 데이터는 x 성분이 늘 양수 쪽으로 이어진다
  (체크포인트 통계 0.29 ~ 1.0, 시험판 1.0 근처). 변환한 값도 Panda 시작 자세 쪽으로 맞춘다
- **실행** — `python -m tests.test_proprio` (서버는 `cosmos-policy/.venv/bin/python -B -m tests.test_proprio`)


<a name="doc-follow--3-3-결과-1029"></a>

#### 3-3. 결과 (10/29)

| 확인 | 범위 | 위치 최대 (Mirobot 기준) | 자세 최대 | 부호 |
| --- | --- | ---: | ---: | --- |
| 실제 파일 쌍 왕복 | `docs/W6/poses/pickup-red-s2.jsonl` ↔ 그것으로 만든 `trajectories/2026_10_11-w6-pickup-red-s2-e5.gcode`, G0 31줄 | **0.0112 mm** | **0.0070°** | 모두 같음 |
| 합성 왕복 | 위치 ±10 cm, 기울기 ±10°, 손목 회전 ±40° 조합 15개 | 0.02 mm 안 | 0.02° 안 | 모두 같음 |

G-code 가 소수 둘째 자리로 반올림한 만큼이다. 테스트 6개 통과, 기존 `test_workspace` 17개 · `test_rotation` 13개도 그대로 통과.


<a name="doc-follow--3-4-임의-판단-1029"></a>

#### 3-4. 임의 판단 (10/29)

- 손가락 값 0.0398 / 0.0191 — 40 mm 블록 시뮬 기록에서 읽었다. 시뮬 블록 크기가 바뀌면 다시 잰다
  → **11/01 블록 30.2 mm 로 바꾸며 잡음 값을 0.0140 으로 고쳤다** (사용자 결정). 동료 Mirobot HDF5(0.0191 로 만들어짐)는 원본을 두고,
  `tools/rewrite_fingers.py` 로 손가락 2칸만 다시 계산한 사본을 `data/hdf5_mix/mirobot_real/` 에 만들었다 — 닫힌 정도 c 를 거꾸로 구해 `열림 × (1 − c) + 잡음 × c`.
  다른 데이터는 원본과 같다(확인). 식도 끝점에서 값이 정확히 나오게 `열림 × (1 − c) + 잡음 × c` 로 바꿨다(전엔 `열림 + (잡음 − 열림) × c`)
- 닫히는 동안은 두 값 사이를 **직선**으로 잇는다 — 실물 서보가 닫히는 모양은 아직 모른다
- 쿼터니언 부호는 Panda 시작 자세 쪽으로 맞춘다
- G-code 머리말에 자세 모드가 없으면 `absolute` 로 읽는다 — 두 변환 도구의 기본값이다

**아직 안 한 것** — `?` 응답(상태 기록)을 읽어 이 함수에 넣는 부분, 실물 기록 시각에 맞춰 손가락 닫힌 정도를 만드는 부분.


<a name="doc-follow--4-따라가기-오차-측정-1029"></a>

### 4. 따라가기 오차 측정 (10/29)


<a name="doc-follow--4-1-가짜-기록--간단한-버전-시험"></a>

#### 4-1. 가짜 기록 — 간단한 버전 시험

- **배경** — (나) 방식은 시뮬이 실물을 늦게 따라가면 외부 영상과 손목 영상이 어긋난다. 그 크기를 모르면 방식을 확정할 수 없다
- **가짜 실물 기록** — W6 시뮬 pick up red s2 손 자세(`docs/W6/poses/pickup-red-s2.jsonl`)를 Mirobot 좌표로 바꾸고, 10/5 실측대로
  **2.34배 느리게**, 상태 기록 간격 43–150 ms(가운데 91 ms, 약 10 Hz)로 뽑았다. 그리퍼는 시뮬 action[6] 부호가 바뀐 시각을 늘렸다
- **따라가기** — 같은 장면·seed 에서 스텝 k 마다 목표 = `t_(k+1)` 의 실물 자세, action = `common/servo.py` `servo_action`
  ("목표 − 현재" 를 크기만 1 로 줄임. `libero_follow` 와 같은 식)
- **오차** — 칸 k 마다, 스텝 k 를 내기 전 시뮬 손 vs `t_k` 의 실물 손 (Mirobot 기준 mm, 도)
- **실행** — 시험 코드는 scratchpad(저장소 밖)의 `follow_time_proto.py`. `cosmos-policy/.venv/bin/python -B follow_time_proto.py --slow 2.34` (비교로 `--slow 1.0`)

| | 위치 평균 | 위치 p95 | 위치 최대 | 자세 최대 | 시뮬 집기 |
| --- | ---: | ---: | ---: | ---: | --- |
| Mirobot 속도 (2.34배 느림, 337칸) | 2.54 mm | 6.88 mm | **8.17 mm** | 0.68° | 성공 |
| 시뮬과 같은 속도 (비교, 145칸) | 5.87 mm | 14.46 mm | 18.75 mm | 1.26° | 성공 |

- **단계별 위치 최대 (Mirobot 속도)** — 접근 8.17 · 내림 5.29 · 들기 5.48 · **집기 2.23** · 확인 2.25 mm
- **해석** — 잠정 기준(5 mm · 2°)을 자세는 넘지 않고, 위치는 움직이는 구간에서 넘는다. 집는 순간은 안이다.
  외부 영상(256 px)에서 8 mm 는 약 3 px, 2 mm 는 1 px 아래다
- **임의 판단** — 제어식은 프로젝트 표준 `servo_action` 을 썼다. Panda 90개를 만든 W6 `PandaMover`(성분마다 ±0.5 로 자름)와는 조금 다르다.
  가짜 기록에는 Mirobot 의 위치 흔들림을 넣지 않았다 — 따라가기 오차만 보려고
- **발견 — 실행 환경**
  - `.venv` 의 LIBERO 는 시작할 때 "Local assets not found. Downloading from HuggingFace Hub..." 를 찍고 9/15 에 받아 둔 `~/.cache/libero/assets` 를 쓴다.
    **새로 받은 것은 없다** (그날 생긴 파일 0개). 그 에셋은 W6 에셋과 같다 (HF 메타 파일 2개만 다름)
  - 두 환경의 MuJoCo 가 다르다 — `.venv` 3.3.2, conda `libero` 3.2.3 (robosuite 는 둘 다 1.4.0)


<a name="doc-follow--4-2-정식-도구-toolsfollow_recordpy-1029"></a>

#### 4-2. 정식 도구 `tools/follow_record.py` (10/29)

- **배경** — 4절 시험 코드(scratchpad)를 결정(새 파일, `.venv`)에 따라 도구로 만들었다. 손목 영상 없이 만들고 시험할 수 있다 — 손목 프레임은 나중에 칸 시각 `t` 로 골라 붙인다
- **입력** — 모든 기록을 같은 모양(시각 찍힌 Mirobot 자세 + 그리퍼 명령 시각)으로 읽는다
  - `--fake <손 좌표 기록>` — W6 시뮬 pick up 을 10/5 실측대로 느리고 고르지 않게 (4절과 같은 가짜 기록)
  - `--run-gcode-log <data/gcode_run/…>` — `--stream` 이면 `stream` 줄의 자세 기록(`t_s`)을 쓰고, 첫 `stream_send` 의 시스템 시각(`t_wall − t_s`)으로 시스템 시각에 맞춘다.
    `--auto` 면 waypoint 도착 기록만 있다. 그리퍼는 `M4` 를 보낸 `send` 줄의 시각
  - `--gcode` — 실물에 보낸 G-code. 변환 설정(머리말)을 읽는다. `--poses` — 장면(BDDL·seed)과 Panda 시작 자세를 가져올 손 좌표 기록 (없으면 G-code 머리말의 `; 출처`)
- **출력** — `data/follow_record/<이름>.hdf5`: 칸 시각 `t`, 외부 영상(256), actions, `robot_states`(실물 → Panda 형식, B'), 시뮬 `robot_states`, 칸마다 오차·그리퍼 명령·기록 간격, meta(설정·시뮬 성공·no-op 수·오차 요약)
- **실행**

  ```bash
  cosmos-policy/.venv/bin/python -m tools.follow_record --fake docs/W6/poses/pickup-red-s2.jsonl --gcode trajectories/2026_10_11-w6-pickup-red-s2-e5.gcode
  cosmos-policy/.venv/bin/python -m tools.follow_record --run-gcode-log data/gcode_run/20261005_161137--2026_10_01-translated-mirobot-origin-x4.jsonl \
      --gcode trajectories/2026_10_01-translated-mirobot-origin-x4.gcode --poses docs/W6/poses/pickup-red-s2.jsonl
  ```

- **임의 판단** — 기록 샘플 사이 자세는 위치 선형 · 자세 정규화 선형(nlerp)으로 잇는다(간격 0.15 s 이하라 충분하다고 봤다).
  손가락 닫히는 시간 `--close-s` 기본 1 s (손목 영상으로 잴 값). `M4 S` 는 열기 40 · 닫기 60 중 가까운 쪽으로 읽는다
- **가짜 기록 확인** — 4절 시험 코드와 같은 결과(위치 평균 2.55 · 최대 8.17 mm, 자세 0.68°), no-op 0, 시뮬 집기 성공. 3초


<a name="doc-follow--4-3-실물-기록으로--105---stream-1029"></a>

#### 4-3. 실물 기록으로 — 10/5 `--stream` (10/29)

10/5 실물 Mirobot 기록(`gcode_run.zip` 을 서버로 옮김, 10/29). 번역 G-code 1157줄을 `--home --stream` 으로 보낸 것 — **pick up 이 아니라**
LIBERO 주방 장면 서랍 열기 정책 궤적(배율 1, 4회 반복, 그리퍼 없음)이다. 블록 없이도 따라가기 오차·no-op 은 잴 수 있어 W6 장면(red s2)에서 따라가게 했다.
궤적은 시작점에서 최대 58 mm 내려가 블록보다 약 16 cm 위에 머문다 — 장면과 부딪히지 않는다.

| | 가짜 기록 (pick up, 2.34배 느림) | **실물 10/5** (서랍 궤적) |
| --- | ---: | ---: |
| 길이 · 기록 | 16.9 s · 10.5 Hz | 135.5 s · **11.3 Hz** (간격 최대 0.15 s) |
| 위치 평균 / p95 / 최대 | 2.55 / 6.89 / 8.17 mm | 3.43 / 7.78 / **15.86 mm** |
| 자세 최대 | 0.68° | **7.21°** |
| no-op | 0 | 0 |

- **오차는 늦음이다** — 위치 오차와 실물 속도의 상관 0.85, 자세 오차와 회전 속도의 상관 0.91. 움직이는 칸(20 mm/s 넘게)의 오차 ÷ 속도 = **약 0.14 s (중앙, 약 3칸)**, p90 0.21 s
- 이 궤적은 빠르다 — 속도 중앙 17 · p95 60 · 최대 147 mm/s, 회전 p95 24 · 최대 56 °/s. 위치 최대(15.9 mm)는 111 mm/s 일 때, 자세 최대(7.2°)는 회전 49 °/s 일 때
- 잠정 기준(5 mm · 2°)을 넘는 칸 — 위치 24%, 자세 16%. 10 mm · 5° 를 넘는 칸은 1.5% · 0.4%
- 오차 ≈ 속도 × 0.14 s 라서, **pick up 녹화의 오차는 그때 Mirobot 이 얼마나 빨리 움직이느냐로 정해진다.** 예) 30 mm/s → 약 4 mm, 60 mm/s → 약 8 mm.
  배율 1 인 이 기록과 0.663 인 pick up 은 "Mirobot 기준 mm" 로는 같은 식으로 비교된다(시뮬 속도가 1/0.663 배 빠르지만 오차를 0.663 배로 줄여 잰다)


<a name="doc-follow--4-4-발견--pick-up-을-연속-상태-기록과-함께-보낼-방법이-아직-없다"></a>

#### 4-4. 발견 — pick up 을 연속 상태 기록과 함께 보낼 방법이 아직 없다

`run_gcode` 의 두 방식 모두 pick up 녹화에 맞지 않는다 (10/29 코드 확인).

| 방식 | 그리퍼 `M4` | 상태 기록 |
| --- | --- | --- |
| `--stream` | **거부한다** — 설정 줄을 먼저 몰아 보내 이동 사이 `M4` 의 순서가 바뀌기 때문 (`stream_blocker`, W6) | 이동 중 약 11 Hz, 시각 포함 ✓ |
| `--auto` | 순서대로 보낸다 ✓ | **waypoint 도착 순간만.** 줄마다 멈췄다 간다 — 이동 중 자세가 없다 |

10/11 실물 pick up 기록(`data/gcode_run/20261011_*`)도 `--auto` 라 waypoint 도착 기록만 있다. 실물 pick up 을 따라가려면
**`M4` 를 순서대로 끼워 보내면서 상태를 계속 묻는 방식**(예: `M4` 앞에서 버퍼가 빌 때까지 기다렸다 보내고 시각을 남김)이 필요하다. 녹화(2번)와 맞출 일이다


<a name="doc-follow--5-결정-1029"></a>

### 5. 결정 (10/29)


<a name="doc-follow--5-1-간단한-버전으로-충분한가"></a>

#### 5-1. 간단한 버전으로 충분한가

| | 방법 | 좋은 점 | 걸리는 점 |
| --- | --- | --- | --- |
| A | 그대로 쓰고 기준을 구간별로 — 예: 움직일 때 10 mm, 집을 때 5 mm | action 이 Panda 90개와 비슷한 식이라 라벨 분포가 맞다 | 움직이는 동안 외부 영상이 최대 약 3 px 늦다 |
| B | 스텝마다 "다음 칸에 정확히 도착하는 action" 을 찾는다 (시뮬을 저장했다 되돌리며 시험) | 외부 영상과 실물이 거의 일치한다 | action 이 Panda 90개보다 커질 수 있다(라벨 분포 차이). 구현이 크다 |
| C | 10/5 실물 기록으로 다시 잰 뒤 정한다 | 진짜 Mirobot 움직임 기준이다 | 로봇 노트북 `data/gcode_run/` 의 파일을 서버로 옮겨야 한다 |

제안: A 로 가면서 C 로 확인. 영상 차이는 몇 px 이고, 라벨을 Panda 데이터와 같은 식으로 만드는 이점이 크다.

**결정 (10/29, 사용자)** — **A 로 진행 → C(10/5 실물 기록)로 확인 → 부족하면 B.** 10/28 의 오차 기준 결정(먼저 재고 정한다, 잠정 5 mm · 2°)과 같은 흐름이다


<a name="doc-follow--5-2-도구-자리"></a>

#### 5-2. 도구 자리

- 기존 `tools/libero_follow.py` 에 시간 기준 모드를 넣는다 — CHECKLIST 의 원래 문구 (W5 2-4)
- 새 파일로 만든다

제안: 새 파일. `libero_follow` 는 도착을 기다리는 방식이고 LIBERO suite·2×2 영상용이다. 새 도구는 입력(시각 찍힌 실물 기록, W6 장면)과
출력(HDF5 용 외부 영상)이 다르다. 공통 부분은 이미 `common/` 에 있다.

**결정 (10/29, 사용자)** — **새 파일.** CHECKLIST 의 "`libero_follow` 에 시간 기준 모드" 문구는 "새 도구" 로 고쳤다


<a name="doc-follow--5-3-실행-환경-통일"></a>

#### 5-3. 실행 환경 통일

Panda HDF5 는 conda `libero`(MuJoCo 3.2.3), 따라가기는 `common/` 이 Python 3.10 이라 `.venv`(MuJoCo 3.3.2)에서 돌렸다.
두 데이터의 외부 영상이 같은 분포여야 하므로 한 환경으로 맞추는 게 좋다.

제안: 둘 다 `.venv`. Cosmos 로더도 `.venv` 에 있고, W6 에서 두 환경의 pick up 차이는 손 위치 1.2e-6 m 였다. Panda 시험판만 `.venv` 에서 다시 만들면 된다.

**결정 (10/29, 사용자)** — **둘 다 `.venv`.** Panda 90개는 1번 환경 수정 뒤 `.venv` 에서 다시 만든다.

**확인 (10/29)** — `pickup_to_hdf5` 가 `.venv` 에서 돈다 (red seed 0, 145칸 성공). 같은 에피소드를 두 환경에서 만들어 비교하면

| | conda `libero` vs `.venv` |
| --- | --- |
| `robot_states` | 최대 1.6e-5 (손 위치 0.016 mm) |
| actions | 최대 3.2e-4 |
| 외부 영상 | 첫 프레임부터 다르다. 다른 픽셀 0.037%, 평균 차이 0.0013 (0–255) |
| 손목 영상 | 다른 픽셀 0.247%, 평균 차이 0.0046 |

눈으로는 구분되지 않지만 **같지 않다** — 한 환경으로 맞추는 이유다

---

<a name="doc-gripper-calibration"></a>

## 그리퍼 이동 시간 측정


2026-10-29, `docs/W9/gripper_openclose.mp4`를 분석했습니다. 첫 번째 개폐는 닫기·열기 한 쌍으로 해석하여 처음 두 이동 구간을 제외했습니다.


<a name="doc-gripper-calibration--적용-설정"></a>

### 적용 설정

```text
--initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0
```

열기 S40·닫기 S60은 `robot/inverse_kinematics.py`의 실제 전송 명령값입니다. 영상 자체에는 명령 로그가 없어 S값을 독립적으로 검증할 수는 없습니다. 녹화 전 `←`로 집게를 열어 두어야 `initial-s 40`과 일치합니다. 옵션을 지정하는 것만으로 집게가 열리지는 않습니다. COM 포트는 영상으로 확인할 수 없으므로 기존 포트를 유지하고 장치 관리자에서 확인합니다.


<a name="doc-gripper-calibration--측정-결과"></a>

### 측정 결과

원본은 1080×1920, 2,181프레임이며 OpenCV가 보고한 평균 프레임률은 약 29.959fps입니다. 프레임 타임스탬프의 통상 간격은 약 0.0333초입니다. 아래 프레임 번호는 0부터 시작합니다.

| 방향 | 시작 프레임 | 끝 프레임 | 영상 구간(초) | 이동 시간(초) | 사용 여부 |
| --- | ---: | ---: | --- | ---: | --- |
| 닫기 | 13 | 42 | 0.433–1.400 | 1.000 | 첫 개폐 제외 |
| 열기 | 256 | 286 | 8.533–9.533 | 1.033 | 첫 개폐 제외 |
| 닫기 | 579 | 608 | 19.333–20.300 | 1.000 | 사용 |
| 열기 | 845 | 875 | 28.200–29.200 | 1.033 | 사용 |
| 닫기 | 1113 | 1141 | 37.133–38.067 | 0.967 | 사용 |
| 열기 | 1356 | 1385 | 45.267–46.233 | 1.000 | 사용 |
| 닫기 | 1601 | 1628 | 53.433–54.333 | 0.933 | 사용 |
| 열기 | 1819 | 1850 | 60.700–61.733 | 1.067 | 사용 |
| 닫기 | 2040 | 2068 | 68.067–69.033 | 1.000 | 사용 |

포함된 7회 동작의 중앙값은 **1.000초**, 범위는 약 **0.93–1.07초**입니다. 닫기 4회와 열기 3회의 중앙값도 각각 1.000초입니다. 현재 녹화·후처리 코드가 공통 이동 시간 하나를 사용하므로 **1.0초**로 확정했습니다. 기존 기본값과 같지만 이번에는 영상 측정에 근거한 값입니다.


<a name="doc-gripper-calibration--측정-방법과-한계"></a>

### 측정 방법과 한계

OpenCV로 모든 프레임을 읽고, 원본 좌표 x=300:680, y=760:1180 영역을 절반 크기로 줄여 Farneback optical flow를 계산했습니다. 상단 30행의 중앙 이동 벡터를 빼 카메라 흔들림을 보정한 뒤, 집게 영역(x=20:160, y=55:190) 이동량의 85백분위수를 사용했습니다. 0.65픽셀/프레임을 넘는 구간을 찾고, 최대 3프레임 간격을 연결한 다음 0.4픽셀/프레임까지 양쪽 경계를 확장했습니다. 시간은 끝 타임스탬프에서 시작 타임스탬프를 빼고 프레임 간격 약 1/30초를 더한 추정입니다. 시작 닫힘·열림 구간의 확대 연속 프레임도 눈으로 확인했습니다.

카메라 흔들림과 경계 검출 때문에 몇 프레임의 오차가 있습니다. 위 시간은 MP4 재생 타임스탬프 기준이며, 원본이 슬로모션이나 배속으로 내보내진 경우 실제 시간에 맞춰 재측정해야 합니다. 명령 시각과 동기화된 촬영이 아니므로 명령 수신 지연은 측정하지 못했습니다. 물체 없이 개폐한 영상의 이동 시간을 사용하며, 물체를 잡았을 때의 실제 폭이나 힘은 보정하지 않습니다. 후처리의 집게 상태는 이 시간에 따른 선형 추정값입니다.

---

<a name="doc-issues"></a>

## 걸리는 점 Panda 시뮬 + Mirobot 실물 학습 데이터


> **기록** · 확인 2026-11-02 · 기준 동료 녹화 영상1–10(`docs/W9/data/raw/`, `docs/W9/data/hdf5/mirobot_real/`), Panda 90개(`data/hdf5/panda_sim/`, 11/01), [panda_cameras/cameras.json](panda_cameras/cameras.json), [../W6/rgb_blocks/PICKUP.md](../W6/README.md#doc-rgb-blocks-pickup) 5.3
> 학습 데이터를 만들며 걸리는 점을 모은다. 항목마다 현상·근거·영향·확인할 것·해결 후보·결정 상태.

할 일과 상태는 [CHECKLIST.md](#doc-checklist), 시간 순서 기록은 [WORKLOG.md](#doc-worklog) 11/02 18–19.
2–4절은 11/02 에 [DATASET_HDF5.md](#doc-dataset-hdf5) 8절에 처음 적었다가 이 문서로 옮겼다 (pick up 정교화를 넣은 것은 사용자 지시, 8절 나머지까지 옮긴 것은 임의 판단).


<a name="doc-issues--0-한눈에"></a>

### 0. 한눈에

| # | 걸리는 점 | 상태 | 급한 점 |
| --- | --- | --- | --- |
| 1 | Mirobot 손목 카메라 화면이 돌고 기운다 — Panda 와 다르다 | **미정** — 1차 파인튜닝(Panda 90 + Mirobot 10) 결과를 보고 정한다 (11/02 사용자). 원인(팔뚝 장착)은 사진으로 확인 (11/02) | 그동안 D405 장착은 그대로, 빨강·초록 녹화도 지금 장착으로. 나중에 장착 변경(1-6 ②)으로 가면 그때까지 찍은 녹화는 다시 찍어야 한다 |
| 2 | Panda pick up 이 쉬운 장면에서만 된다 — pick up 정교화 | **A** — 지금 90개를 먼저 쓴다. 1차 파인튜닝 결과가 너무 나쁘면 그때 정교화 (11/02 사용자) | 없음. Mirobot 집게 열림 폭 측정은 미정 |
| 3 | 변환 코드가 실물과 맞는지 모른다 — 블록 좌표 기록 | **계속 기록** (11/02 사용자). 좌표 기준 보충은 **대면으로 전달하기로** (11/02 사용자) | 빨강·초록 녹화 전에 전해야 첫 녹화부터 검사에 쓸 수 있다 |
| 4 | 기존 실물 기록의 빈칸 — 그리퍼는 추정값, 관절·`Pump PWM` 없음 | **11/02 코드 반영** — 새 teleop 녹화의 `state.raw`에 `?` 응답 원문 보존. 기존 영상1–10에는 추가하지 않음 | 새 빨강·초록 녹화에서 실제 응답 수신·카메라 회전과의 관계를 확인 |

- **진행 순서 (11/02, 사용자)** — 지금은 Panda 90 + Mirobot 10 을 합쳐 1차 파인튜닝까지 먼저 한다. 결과가 너무 나쁘면 그때 pick up 정교화(2절)나 Mirobot 이미지 재가공(1-6 ③·④)을 한다. 11/02 본학습 시작 — [FINETUNE.md](#doc-finetune)
- **미정 — 결과 판단 기준.** 무엇을 "너무 작동 안 함" 으로 볼지 아직 안 정했다. Panda 시뮬 성공률과 Mirobot 실물(또는 Mirobot 에피소드 오프라인 평가)을 따로 봐야 문제가 시뮬·학습 쪽인지 실물 카메라 쪽인지 가릴 수 있다 (임의 판단, 제안)


<a name="doc-issues--1-mirobot-손목-카메라-화면이-돌고-기운다--panda-와-다르다-1102-미정"></a>

### 1. Mirobot 손목 카메라 화면이 돌고 기운다 — Panda 와 다르다 (11/02, 미정)


<a name="doc-issues--1-1-현상"></a>

#### 1-1. 현상

Mirobot 은 녹화 내내 손 자세를 그대로 두었다고 보고한다(A·B·C = 0°). 그런데 손목 D405 화면은 옆으로 가면 돌고,
내려가면 시점이 바뀌며 집게가 화면에서 커지고 자리가 바뀐다. Panda 손목 화면은 그렇지 않다.

![학습에 들어가는 손목 영상 — Mirobot 영상7·영상4, Panda blue s0](wrist_camera/compare_views.jpg)

그림은 HDF5 `eye_in_hand_rgb` 그대로(256×256, 정책이 보는 방향)다. Mirobot 칸 위 숫자는 그 순간 보고 자세(xyz mm · abc 도).
다시 만들기: `cosmos-policy/.venv/bin/python docs/W9/wrist_camera/compare_views.py` ([wrist_camera/compare_views.py](wrist_camera/compare_views.py)).

| 줄 | 칸 k (보고 xyz) | 보이는 것 |
| --- | --- | --- |
| 영상7 — 닫을 때 Y +60 mm | 0 (199, 0, 230) | 화면 위쪽에 매트 너머 벽 — 시작부터 앞으로 기울어 본다 |
| | 139 (164, 25, 170) | 모눈이 돌기 시작한다 |
| | 278 (149, 50, 95) · 418 닫기 (159, 60, 75) · 438 (159, 60, 70) | 크게 돈다. 집게가 화면 왼쪽 절반을 덮는다. 블록에 아주 가까우면 흐리다 |
| 영상4 — 닫을 때 Y −5 mm | 0 · 69 · 139 · 209 닫기 · 229 | 모눈은 돌지 않는다. Z 230 → 74 mm 로 내려가며 집게가 화면 아래 작은 끝 → 왼쪽 절반을 덮을 만큼 커진다 |
| Panda blue s0 | 0 settle · 31 approach · 43 lower · 67 grasp · 109 lift | 위에서 수직. 손가락은 화면 아래 같은 자리, 블록만 커진다 |

Mirobot 칸의 보고 자세는 모두 abc = 0, 0, 0 이다.


<a name="doc-issues--1-2-근거"></a>

#### 1-2. 근거

| | Mirobot | Panda |
| --- | --- | --- |
| 기록된 손 방향 | 10개 모두 녹화 구간 내내 A·B·C = 0° (`robot.jsonl` 보고 자세) | 90개, 에피소드 첫 칸 대비: 전체 회전 변화 최대 4.65°(중앙 4.03°), 접근축 기울기 최대 4.63° — 움직이는 동안 2–4.5° 안에서 흔들린다(s0 은 approach 이후 2.04–4.53°). **손가락 축 방향(yaw) 변화 최대 0.40°**. 손을 `TOP_DOWN` 으로 되돌리는 회전 보정이 매 step 들어간다 (`docs/W6/rgb_blocks/pickup.py:36, 88`) |
| 카메라가 달린 곳 | **팔뚝에 고정** (11/02 사용자 사진, 아래) — 팔꿈치와 파란 손목 사이 팔뚝의 검은 사각 관에 클램프로 물린 검은 브래킷이 위로 올라갔다가 앞으로 뻗고, 그 끝에 D405(은색 상자)가 아래를 보며 매달려 있다. 집게(회색)는 파란 손목 아래에 따로 달려 있다. 브래킷의 둥근 부분은 조절 관절이 아니고 카메라는 고정이다 (사용자 확인). 동료 설치 사진 [images/mirobot_tabletop_setup.png](images/mirobot_tabletop_setup.png)(877a831)에서도 집게와 다른 부품에 달려 있다 | `robot0_right_hand`(손)에 고정 — 파지점에서 손 좌표 (0.05, 0, −0.097) m ([panda_cameras/cameras.json](panda_cameras/cameras.json)) |
| 시작 자세 시선 | 앞으로 기울어 매트 너머 벽이 보인다 (각도 미측정) | 수평에서 86.7° 아래 (거의 수직) |
| 학습 영상 시야 | D405 fx 392.2 px (`영상N/metadata.json` intrinsics) — 640×480 은 가로 78.4°, 가운데 480 정사각을 잘라 256 으로 줄이면 **62.9°** | fovy **75°** |
| 화면 속 집게 | 높이에 따라 자리·크기가 바뀐다 | 늘 같은 자리 |
| 블록에 아주 가까울 때 | 흐리다 (영상7 k=418) | 선명 (렌더링) |

수치는 `compare_views.py` 가 함께 찍는다 (Mirobot 10개 A·B·C 범위, Panda 90개 방향 변화). s0 구간별 기울기는 따로 계산했다.

![D405 장착 — 팔뚝의 검은 브래킷 끝에 매달린 D405(은색), 집게는 파란 손목 아래 (11/02 사용자 사진)](wrist_camera/d405_mount.jpg)

**앞선 확인의 한계** — 11/01 "화면 방향이 Panda 손목 영상과 같다 ✓"(CHECKLIST 2절 받은 기록 확인 4)는 정지 화면에서 위아래·좌우 방향만 본 것이다.
움직일 때 돌고 기우는지는 보지 않았다.


<a name="doc-issues--1-3-원인-후보-확정-안-함"></a>

#### 1-3. 원인 후보 (확정 안 함)

| 후보 | 설명 | 맞는 근거 | 모르는 것 |
| --- | --- | --- | --- |
| **A. 장착 위치** — D405 가 손목 관절 J5 앞쪽(팔뚝)에 고정됐다. **장착 부위는 사진으로 확인 (11/02)** | 집게는 J5·J6 이 수직·같은 방향으로 맞춘다. 그 앞 부품은 베이스 회전 J1 을 따라 돌고, 팔 굽힘 J2·J3 에 따라 기운다 | 집게가 화면에서 움직인다 → 카메라와 집게가 한 몸이 아니다. 옆 이동이 큰 영상7 에서만 화면이 돈다 (영상4 와 비교). **사진(1-2): 팔뚝의 브래킷에 고정, 집게와 따로.** J5 뒤·J6 앞이라면 집게가 화면에서 돌기만 하고 크기는 그대로여야 한다 — 크기가 바뀌는 것은 J5 앞쪽을 가리킨다 | 화면이 돈 각도가 J1 과 같은지, 기운 정도가 J2·J3 와 맞는지 (정량 확인은 아직) |
| B. 보고 자세가 실제와 다르다 | Mirobot 은 스테퍼 모터를 위치 센서 없이 돌린다고 알려져 있다 (이 저장소에서 확인한 사실은 아님). 보고 A·B·C 는 제어기가 믿는 값 — 백래시·탈조·영점 오차가 있으면 실제 손은 기운다 | — | 이것만으로는 집게가 화면에서 움직이는 것을 설명 못 한다. A 와 함께 있을 수 있다 |

A 는 장착 부위가 사진으로 확인돼 원인으로 본다 (11/02). 화면 회전 = J1 같은 정량 확인은 아직이다 (1-5 ②). B 가 함께 있는지는 모른다.


<a name="doc-issues--1-4-영향"></a>

#### 1-4. 영향

| | 걸리는 점 |
| --- | --- |
| P1. Mirobot 데이터 안 | 영상은 돌고 기우는데 proprio 쿼터니언·action 회전은 보고 자세로 만들어 회전이 0 이다. 같은 장착이면 실행할 때도 같은 식으로 돌고 기우니 Mirobot 만 보면 일관된다. 모델은 "화면이 돌아도 손은 돌리지 않는다" 를 배워야 한다 |
| **P2. Panda 와 섞을 때 (가장 크다)** | 화면 속 방향 → 손 이동 방향의 관계가 Panda 는 늘 같지만, Mirobot 은 베이스 회전 J1(영상7 닫기 지점 X 159 · Y 60 mm 에서 atan2(60, 159) ≈ 21°, 근사)과 팔 굽힘에 따라 바뀐다. 적은 실물 데이터(10–30개)로 이 관계를 배워야 하고, Panda 데이터의 도움이 줄어든다. 바닥·색 차이보다 맞추기 어렵다 |
| P3. 장면 맞추기 범위 | CHECKLIST 4-1 "손목 카메라" 는 시야각·장착 위치 맞추기로 적었다. 실제로는 카메라가 어느 부품에 달려 어떻게 움직이는지까지 맞춰야 한다 — Panda 손에 단 시뮬 카메라로는 이 움직임이 안 나온다. 시야(62.9° vs 75°)와 시작 시선도 다르다 |
| P4. 실제 자세를 모른다 | 보고 자세만으로는 실제 손·카메라 자세를 알 수 없다. 따라가기 오차(동료 데이터 평균 2.9 · p95 4.9 · 최대 8.2 mm, CHECKLIST 3-3)는 시뮬과 보고 자세의 차이일 뿐이다 (원인 B 가 있다면) |
| P5. 가까우면 흐리다 | 집는 순간 화면 정보가 줄어든다. D405 초점 범위는 확인하지 않았다 |


<a name="doc-issues--1-5-확인할-것-아직-안-함"></a>

#### 1-5. 확인할 것 (아직 안 함)

1. ~~**장착 부위** — 로봇 앞에서 옆·위 사진. 브래킷이 어느 부품에 고정됐는지~~ → **완료 (11/02)** — 사용자 사진: 팔뚝 브래킷에 고정 (1-2)
2. **화면 회전 각도 vs 베이스 회전 J1 = atan2(Y, X)** — 기존 영상에서 모눈 선 각도를 재 비교한다. 같으면 원인 A 의 회전 부분이 확정된다
3. **화면 기울기 vs 팔 굽힘(J2 + J3)** — 모눈 소실점으로 잴 수 있는지
4. **화면 속 집게 위치 vs J5**
5. **원인 B** — 블록 좌표가 오면 3절 검사 ①
6. **브래킷 치수** — 클램프 위치(팔꿈치·손목에서의 거리), 카메라까지 높이·앞 거리, 카메라 기울기. 해결 후보 ③·④ 를 고를 때 필요하다 — 카메라가 고정이라 한 번 재면 된다

관절 각도는 녹화에 없다 (4절). 보고 자세에서 역기구학으로 계산하거나, 다음 녹화부터 `Angle` 을 저장한다.
`Angle(ABCDXYZ)` 순서는 4절 (B = 관절5, Y = 관절2, Z = 관절3, 예 하나로 맞춰 봄).


<a name="doc-issues--1-6-해결-후보-정하지-않음"></a>

#### 1-6. 해결 후보 (정하지 않음)

| 후보 | 내용 | 좋은 점 | 걸리는 점 |
| --- | --- | --- | --- |
| ① 그대로 둔다 | 두 로봇의 손목 화면 차이를 모델이 배우게 한다 | 일이 없다 | P2 그대로 — Mirobot 에서는 위치마다 다른 관계를 적은 데이터로 배워야 한다 |
| ② 실물 카메라를 집게에 고정 | 장착을 바꿔 Panda 처럼 카메라와 손을 한 몸으로 | 가장 근본적. Panda 와 화면 움직임이 비슷해진다 | 그때까지 찍은 녹화(파랑 10개 포함)를 다시 찍는다. 색 보정·카메라 설정 다시, 브래킷 제작 |
| ③ 시뮬 카메라를 Mirobot 처럼 | Panda 시뮬에서 카메라를 손이 아니라 "Mirobot 이면 카메라가 있을 자리" 에 둔다 — 보고 자세 → Mirobot 관절 → 카메라 자세 → 시뮬 좌표 | 실물 녹화는 그대로 | 브래킷 치수(1-5 ⑥)·Mirobot 기구학을 정확히 알아야 한다. Panda 손가락은 그 시점에서 Mirobot 집게처럼 보이지 않는다 |
| ④ 실물 영상을 펴기 | 화면이 돈 만큼 반대로 돌린다 | 간단하다 | 회전만 고친다 — 기울기·집게 위치는 못 고친다. 실행할 때도 같은 처리가 필요하다 |

- 후보 목록은 임의 판단이다 — 더 있을 수 있다
- **11/02 사용자 방향** — 1차 파인튜닝 결과를 보고 정한다. 그동안 장착은 그대로 둔다(①).
  사용자가 말한 "Mirobot 이미지 재가공" 은 ③·④ 같은 소프트웨어 쪽 후보에 해당한다 (④는 회전만 고칠 수 있다)


<a name="doc-issues--2-panda-pick-up-이-쉬운-장면에서만-된다--pick-up-정교화-1102-결정-a-사용자"></a>

### 2. Panda pick up 이 쉬운 장면에서만 된다 — pick up 정교화 (11/02 결정: A, 사용자)

실물은 비뚤어지거나 붙어 있는 블록도 집는데 Panda 90개는 반듯하고 떨어진 배치뿐이다.


<a name="doc-issues--2-1-장면-비교"></a>

#### 2-1. 장면 비교

| | 실물 Mirobot (10개, 첫 프레임 눈대중) | Panda 90개 |
| --- | --- | --- |
| 블록 방향 | 비뚤어진 블록이 있다 (영상1·10 파랑 약 20°) | 항상 반듯 — `docs/W6/rgb_blocks/objects.py:59` yaw 0 고정 |
| 블록 간격 | 붙은 배치가 있다 (영상5·6 은 세 블록이 1 cm 안팎으로 일렬) | LIBERO 배치는 블록을 외접원으로 보고 겹침을 검사해 면 사이 12.5 mm 보다 가깝게 못 놓는다 ([DATASET_HDF5.md](#doc-dataset-hdf5) 6-4절) |
| 집는 동작 | 위에서 수직, 보고 자세로는 손목 회전 없음 (4절). 실제 손목 화면은 돌고 기운다 (1절) | 위에서 수직, 손가락은 world y 로 벌어짐 |
| 붙은 블록 | 집었다 | W6 시험(10/7)에서 면 사이 2 mm·20 mm 모두 실패 — 벌린 손가락이 옆 블록에 걸린다 ([../W6/rgb_blocks/PICKUP.md](../W6/README.md#doc-rgb-blocks-pickup) 5.3) |

다른 것은 **동작이 아니라 장면**이다. 실물 집게가 붙은 블록 사이로 들어간 것은 블록에 비해 덜 벌어지기 때문일 수 있다 — Mirobot 집게 열림 폭은 아직 재지 않았다.


<a name="doc-issues--2-2-결정-1102-사용자"></a>

#### 2-2. 결정 (11/02, 사용자)

| 선택지 | 내용 |
| --- | --- |
| **A. 지금 90개를 먼저 쓰고, 정교화는 장면 맞추기와 함께 다음 생성에** | **결정** |
| B. 지금 정교화부터 하고 다시 생성 | 장면 맞추기 뒤에 한 번 더 생성해야 한다 |
| C. 90개만 계속 사용 | 실물의 어려운 배치는 Mirobot 데이터로만 배운다 |

A 를 고른 이유:

1. 장면 맞추기(바닥·블록 색·손목 카메라) 뒤 어차피 Panda 를 다시 만든다 — 지금 따로 바꾸면 두 번 생성한다
2. 빨강·초록 실물이 아직 없어 최종 데이터는 지금 못 만든다
3. 90개로 먼저 학습하면 정교화한 데이터가 도움이 되는지 비교할 기준이 생긴다

→ **11/02 진행 순서 (사용자)** — 합쳐서 1차 파인튜닝까지 먼저 하고, 결과가 너무 나쁘면 그때 정교화한다 (0절).


<a name="doc-issues--2-3-정교화-때-넣을-것"></a>

#### 2-3. 정교화 때 넣을 것

- 블록 무작위 회전 (지금 yaw 0 고정)
- 붙은 배치 — 배치 규칙 밖이라 `scenarios.py` 처럼 reset 뒤 옮긴다
- 그 장면에서 집는 방법 — 실물처럼 손목을 돌리지 않고 되는지 먼저 재고, 안 되면 손가락을 덜 벌리기·방향 고르기 (W6 5.3 대비책, 아직 구현 안 함)
- 그 전에 Mirobot 집게 열림 폭을 재 두기를 제안한다 (임의 판단, 아직 정하지 않음) — 덜 벌어져서 붙은 블록 사이로 들어간 것이라면, 모르고 Panda 를 고치면 엉뚱한 방향으로 맞출 수 있다
- **1절과 같이 풀어야 한다** — 장면 맞추기의 "손목 카메라" 가 1절 문제다. 다시 생성할 때 1-6 중 무엇으로 갈지 정해져 있어야 한다


<a name="doc-issues--3-변환-코드가-실물과-맞는지-모른다--블록-좌표-기록-1102-결정-계속-기록-사용자"></a>

### 3. 변환 코드가 실물과 맞는지 모른다 — 블록 좌표 기록 (11/02 결정: 계속 기록, 사용자)

- **결정** — 실물 녹화마다 세 블록 좌표를 계속 기록한다 (2번 요청 2 그대로, CHECKLIST 2절).
  손목 첫 프레임에 세 블록과 모눈이 보여(4절) 기존 영상1–10의 **종이 기준 초기 좌표를 영상에서 복원했다**([복원 보고서](#doc-layout-reconstruction)). 영상 추정값으로 배치 분포를 살피고 시뮬 장면을 만들 수 있지만, 변환 코드가 실물과 맞는지 독립적으로 검사할 정답으로는 직접 잰 좌표가 필요하다
- W6 "왕복 최대 0.013 mm"(CHECKLIST 1절 표)는 Mirobot → Panda → Mirobot 이 제자리로 돌아온다는 뜻일 뿐이다. 변환한 자리가 실제 자리와 맞는지는 아니다

**기존 영상 보완 (11/02).** 모눈 간격 1 cm와 첫 원본 프레임의 인쇄 눈금으로 공통 종이 좌표계를 정하고, 카메라 왜곡·원근과 블록 높이를 고려해 세 블록 바닥 중심을 추정했다. 복원 원점은 영상에 보이는 종이 경계와 인쇄 `0` 중심선의 교점이며, 로봇 J1 중심으로 등록된 좌표가 아니다. `layout.json`과 검토 그림 `layout.jpg`를 각 폴더에 남겼다. 기존 `metadata.json`이나 학습 HDF5는 바꾸지 않았으며, 모든 목표는 사용자 확인에 따른 `blue`다. 따라서 이 보완이 빨강·초록 실물 시연이나 언어 준수율 평가를 대신하지는 않는다.

좌표로 할 수 있는 검사:

1. **로봇 보고 위치** — 닫기 순간(`M4 S60`)의 `cart` X·Y 와 잰 블록 중심. 로봇 자체 오차와 매트 위치 (우리 코드와 무관)
2. **변환 코드** — 잰 블록 좌표를 같은 변환으로 Panda 시뮬에 놓고, 변환한 손 궤적과 비교. 점·배율·공구 길이 설정이 맞는지

**좌표 기준 보충 — 대면으로 전달하기로 (11/02 사용자).** 보낸 요청 2 는 "세 블록 모눈 좌표 cm" 만 적었고 무엇을 기준으로 재는지는 적지 않았다.
기준이 매번 다르거나 매트가 움직이면 검사에 쓸 수 없다. 보충안:

- 블록 **중심**의 X·Y, cm, 0.5 cm 단위, 매트에 인쇄된 눈금 기준
- 블록이 돌아가 있으면 대략 각도(도)
- 매트는 테이프로 고정하고, 로봇 베이스 중심의 매트 좌표를 한 번 잰다
- 사진은 따로 찍지 않고, 시작 자세 손목 첫 프레임에 세 블록이 모두 들어오게 놓는다 (임의 판단)

대면으로 함께 전할 것 (11/02): 위 좌표 기준, 세 블록이 시작 자세 첫 프레임에 들어오게, 손가락 잡음 값 0.0191 → 0.0140 알림(`prepare.py` 가 `common/proprio.py` 의 `fingers()` 를 써서 다음 변환부터 반영), 빨강·초록 녹화 때 `--color` 를 실제 색으로. 장착 사진은 사용자가 찍어 와서 완료 (1-2).


<a name="doc-issues--4-실물-기록의-빈칸--그리퍼는-추정값-관절pump-pwm-없음"></a>

### 4. 실물 기록의 빈칸 — 그리퍼는 추정값, 관절·`Pump PWM` 없음

Mirobot 은 `?` 에 한 줄로 답한다 — 관절 각도 7개, 위치·자세 6개, 집게 PWM 이 함께 온다 (10/5 진단 기록 `data/probe/20261005_104416.jsonl`):

```
<Idle,Angle(ABCDXYZ):0.000,-27.545,0.000,0.000,0.000,5.972,21.578,Cartesian coordinate(XYZ RxRyRz):199.993,0.000,149.710,0.000,0.000,0.000,Pump PWM:30,Valve PWM:0,Motion_MODE:1>
```

| 기록 | 녹화에 남았나 | 확인한 내용 |
| --- | --- | --- |
| 위치·자세 (`cart`) | ✓ `robot.jsonl` `state` 줄, 16–17 Hz | 10개 합 11,636줄 |
| 손 방향 | ✓ (`cart` 의 A·B·C) | **10개 모두 녹화 구간 내내 A·B·C = 0°** — 보고 자세로는 손을 돌리지 않고 평행 이동만 했다 (실제 손목 화면은 돌고 기운다, 1절). 닫기 순간 X·Y 가 5 mm 단위 (키보드 조종 한 칸) |
| 그리퍼 | 명령만 (`command` 의 `M4 S60` 닫기 / `M4 S40` 열기, `gripper_initial`) | 연속 값 없음. 녹화 구간 안의 닫기는 10개 모두 한 번뿐이다 (영상9 는 이미 열린 상태에서 열기 명령이 한 번 더 있다). 예: 영상1 은 시작 S40(5.15 s), 녹화 전 34.25 s 닫기 · 34.88 s 열기, 녹화 중 58.34 s 닫기 (기록 시계 `t_s`, 녹화 구간 45.67–61.82 s). HDF5 손가락 2칸은 명령 시각부터 1 s 선형으로 만든 추정값 (B', [FOLLOW.md](#doc-follow) 3절) |
| 관절 각도 · `Pump PWM` | **없음** | 응답에는 있지만 `docs/W9/d405/teleop.py:103` 이 `Cartesian` 만 꺼내 저장하고 원문 줄은 버린다. 10개 모두 해당 줄 0개 |
| 블록 위치 | 숫자 기록 없음 | **손목 첫 프레임(`rgb/00000000.png`)에 세 블록과 모눈 눈금이 보인다** (10개 모두). 배치는 녹화마다 다르다 |
| 영상 `영상N.mp4` | ✓ | MPEG-4 Part 2(`mp4v`, OpenCV 기본) 640×480, 약 10.35 fps. 파일은 정상(끝까지 디코딩)이지만 VS Code·브라우저는 H.264 만 재생한다 — `ffmpeg -i 영상N.mp4 -c:v libx264 -pix_fmt yuv420p -crf 18 out.mp4` 로 사본을 만들어 본다 (VLC 는 원본 재생) |

- **고친 것** — 처음(DATASET_HDF5 8-1)에는 영상1 의 34.25 s 닫기 · 34.88 s 열기를 "다시 잡기" 로 적었다. 둘 다 녹화 시작(45.67 s) 전이다
- 학습에는 관절 각도가 필요 없다 — `robot_states` 는 손가락·손 위치·쿼터니언이고, Mirobot 관절 6개는 Panda 7개와 맞지도 않는다.
  관절·`Pump PWM` 을 남기려면 `teleop.py` 저장 칸에 두 칸을 더하면 된다 (동료 파일이라 고치지 않았다)
- `Angle(ABCDXYZ)` 순서는 관절 번호 순이 아니다 — 위 예에서 B = 관절5, Y = 관절2, Z = 관절3 로 보인다 (손끝 수평이면 관절5 = −(관절2 + 관절3) = −27.55).
  예 하나로 맞춰 본 것이라 쓰게 되면 다시 확인한다

**`?` 응답 원문 저장 — 답장 메일로 부탁하기로 (11/02 사용자).** 두 칸을 따로 꺼내 달라는 대신, 응답 한 줄 원문을 `state` 줄에 함께 저장해 달라고 한다 — 원문에 `Angle`·`Pump PWM` 이 들어 있다. 학습에는 필요 없지만,
1절 원인 확인(1-5 ② J1, ④ 집게 위치 vs J5)에 관절 값이 있으면 역기구학 없이 바로 비교할 수 있다.

**11/02 반영.** `teleop.py`는 이제 각 유효한 Cartesian 상태 줄에 `raw`를 함께 저장합니다. 시리얼 줄 끝 CR/LF만 제거하고 응답 전체와 앞뒤 공백을 보존합니다. 파싱한 `cart`·`state`·`t_s`·왕복 지연은 유지합니다. 분할 수신된 `Angle(ABCDXYZ)`·`Pump PWM`·`Valve PWM` 응답과 공백 보존을 모의 시리얼로 검사했습니다. 이 필드는 HDF5 변환에 사용하지 않으며, 기존 영상1–10의 로그를 소급해서 채우거나 재촬영하지 않았습니다. 향후 관절 순서·PWM 의미를 실제 상태와 비교해 확인할 자료입니다.

새 녹화의 종이 좌표 원점·축·단위와 로봇 베이스 등록의 미측정 상태는 [MirobotTableTop.md](#doc-mirobottabletop)의 좌표 기준을 따릅니다.

---

<a name="doc-layout-reconstruction"></a>

## layout1 layout10 초기 블록 배치 복원


2026-11-02. 기존 실물 시연 열 개의 **첫 원본 RGB 프레임에서 세 블록의 종이 기준 초기 위치를 추정**했다. 녹화 당시 자로 잰 기록을 찾은 것은 아니며, 아래 좌표는 영상에서 복원한 값이다. 배치 이름은 `layout1`–`layout10`이며 각각 원본 영상1–10에 대응한다. 모든 시연의 목표는 사용자 확인에 따라 `blue`다. 빨강·초록 실물 시연을 새로 녹화한 결과는 아니다.

11/02 사용자 요청으로 원본 폴더·MP4 이름은 `layoutblue1`–`layoutblue10`으로 변경했다. 아래 `layout1`–`layout10` 복원 ID와 역사적 영상 번호는 같은 배치의 기존 식별자다. 복원 좌표·원본 내용·HDF5는 이름 변경만으로 다시 계산하지 않았다.


<a name="doc-layout-reconstruction--사용할-수-있는-범위"></a>

### 사용할 수 있는 범위

복원 좌표는 배치 분포·색별 위치 편향을 살피고, 시뮬에 비슷한 장면을 만드는 출발점으로 쓸 수 있다. 블록이 보이는 첫 원본 프레임과 추정 결과를 함께 보관하므로 위치를 다시 검토할 수 있다.

**독립 실측 정답으로는 검증되지 않았다.** 로봇 베이스와 종이 좌표의 등록값이 없으므로, 이 좌표만으로 Mirobot→Panda 변환 코드의 실물 정확도를 입증할 수는 없다. 기존 열 개가 모두 파랑 집기인 사실도 바뀌지 않는다. 실물 언어 준수율을 학습·평가하려면 빨강·초록 시연과 학습에 쓰지 않은 배치에서의 세 색 평가가 계속 필요하다.


<a name="doc-layout-reconstruction--좌표계"></a>

### 좌표계

문서 [MirobotTableTop.md](#doc-mirobottabletop)에 기록된 모눈 간격 **10×10 mm**, 즉 한 칸 **1×1 cm**를 길이 기준으로 삼았다. 모든 영상에서 같은 종이 좌표계를 사용한다.

| 항목 | 정의 |
| --- | --- |
| 원점 | 종이 윗쪽 경계선과 인쇄된 `0`에서 내려오는 중심선의 교점 |
| +X | 초기 영상 위쪽 방향, 종이 작업 영역 바깥쪽 |
| +Y | 초기 영상 왼쪽 방향 |
| +Z | 종이 면의 위쪽 수직 방향, 오른손 좌표계 |
| 단위 | cm |
| 블록 위치 | 종이 위에 놓인 블록 바닥면 중심의 X·Y |

이 축의 영상 방향은 **선택한 초기 프레임**에서의 설명이다. 카메라가 이동한 뒤의 모든 프레임에서 화면 위·왼쪽을 그대로 좌표축으로 쓰는 방식은 아니다. 블록들은 원점보다 영상 아래쪽에 있어 이 정의에서는 X가 음수일 수 있다.

과거 W6 문서의 종이 좌표는 J1 중심을 원점으로 설명한다([MIROBOT_PICKUP.md](../W6/README.md#doc-mirobot-pickup)). 이번 복원에서는 화면에서 식별 가능한 인쇄 눈금을 기준으로 정했다. 두 원점이 같다고 가정하지 않았고, 로봇 베이스 좌표로 바꾸는 이동·회전값도 임의로 넣지 않았다.


<a name="doc-layout-reconstruction--복원-절차"></a>

### 복원 절차

1. 각 `영상N/frames.jsonl`의 첫 항목이 가리키는 원본 RGB PNG를 사용했다. 열 개 모두 `rgb/00000000.png`다. HDF5의 256×256 crop이나 압축 MP4에서 좌표를 읽지 않았다. 첫 프레임에 세 블록이 보이는지 검토했다.
2. 영상별로 인쇄된 `0`과 종이 경계의 대략적인 교점을 확인해 모눈 검색을 시작했다. 가로·세로의 어두운 선 응답으로 실제 교점을 찾았고, 초기 추측 위치를 그대로 측정점으로 쓰지 않았다. 채도가 높은 블록 주변·영상 경계·선 대비가 약한 후보는 제외했다. 카메라가 팔뚝에 고정되어 움직이므로 영상별 기준점을 따로 사용했다.
3. `metadata.json`의 내부 파라미터와 `inverse_brown_conrady` 왜곡 모델을 RealSense SDK `rs2_deproject_pixel_to_point`에 전달해 정규화 광선을 구했다. 일반 Brown 왜곡계수로 바꾸어 OpenCV에 넣지 않았다. 역방향 투영도 SDK `rs2_project_point_to_pixel`을 사용했다.
4. 격자 인덱스로 검증점을 **피팅 전에 분리**했다. 나머지 교점에서 RANSAC으로 방사선·문자 등 잘못 대응한 점을 걸러낸 뒤, 정규화 좌표에 OpenCV `solvePnP`를 적용해 종이→카메라 자세를 구했다. 최종 피팅점은 영상당 57–67개다. 검증 교점은 이 자세의 예측 위치 주변에서 원본 밝기 응답으로 다시 찾았다. 검증점을 자세 피팅에 쓰거나 검증 잔차가 크다는 이유로 버리지는 않았다. 검증점은 영상당 24–27개이며, 다시 찾는 단계의 대비·색 마스크 제외 내역은 `calibration.validation_rejected`에 남긴다. 이번 열 개에서는 이 내역이 모두 빈 목록이다.
5. 색 보정 전 원본 RGB의 OpenCV HSV로 빨강·초록·파랑 영역을 분리했다. 최소 밝기는 35, 최소 채도는 빨강·파랑 65, 초록 20이다. 초록의 옅은 면이 빠지지 않도록 채도 문턱을 낮췄다. 블록 윗면과 보이는 옆면을 포함한 색 영역의 볼록 윤곽에 **한 변 2 cm인 정육면체의 투영 윤곽**을 맞췄다. 바닥 중심 X·Y와 회전을 함께 구했으며, 정육면체의 대칭 때문에 회전은 `yaw_mod_90_deg`로 저장했다. 여기서 2 cm는 기존 실물 블록 크기 기록에 따른 명목값이며, 블록마다 다시 실측한 값은 아니다.
6. 초록 채도 문턱 20·25·35, 빨강·파랑 50·65·80으로 다시 계산해 중심 위치의 민감도를 기록했다. 색 영역 중심을 종이 평면에 바로 투영한 좌표와 정육면체 모델의 중심 차이도 남겼다.
7. 기준점·검증점·블록 윤곽·복원 좌표를 표시한 `layout.jpg`와 추정값·진단을 담은 `layout.json`을 각 폴더에 저장했다. 집기 목표와 성공 여부를 영상 기하 계산으로 새로 판정하지 않았다.

윗면이 종이보다 2 cm 높으므로, 색 영역의 중심에 종이 평면 변환만 적용하면 바닥 중심과 다른 위치가 나올 수 있다. 이를 줄이기 위해 알려진 블록 크기와 보이는 옆면을 사용했다. 이 보정도 블록이 정육면체이고 바닥에 평평하게 놓였다는 가정, 색 분리와 픽셀 위치 선택의 영향을 받는다.


<a name="doc-layout-reconstruction--산출물과-결과"></a>

### 산출물과 결과

각 원본 녹화 폴더 `data/raw/layoutblueN/`(기존 영상N)에 다음 파일을 추가했다.

| 파일 | 내용 |
| --- | --- |
| `layout.json` | 목표 `blue`, 단위 `cm`, 세 블록의 추정 바닥 중심 좌표, 좌표계, 원본 프레임, 복원 방법과 검증 진단 |
| `layout.jpg` | 첫 원본 RGB에 모눈 기준점·검증점·블록 위치를 표시한 검토용 그림 |

`layout.jpg`는 기존 손목 RGB에 표시를 더한 그림이다. 새로 위에서 찍은 독립 사진이나 실측 장면이 아니다. 원본 `metadata.json`의 촬영 색 `red`와 기존 PNG·MP4·정렬·HDF5 파일은 이 작업에서 바꾸지 않았다. 목표가 `blue`라는 근거는 사용자 확인이며, 성공 여부의 근거는 기존 metadata의 사용자 검토 기록이다.

일괄 결과는 [summary.json](data/layout_reconstruction/summary.json), [coordinates.csv](data/layout_reconstruction/coordinates.csv)에 있다. 아래 X·Y는 모두 위에서 정한 **종이 기준 영상 추정값**이며, 0.1 cm로 반올림했다. 마지막 두 열은 기준점 피팅 RMS와 피팅에 쓰지 않은 검증점 RMS다. 표의 표시 자릿수는 실제 정확도를 뜻하지 않는다.

| 배치 | 빨강 (X, Y) cm | 초록 (X, Y) cm | 파랑 (X, Y) cm | 피팅 RMS px | 검증 RMS px |
| --- | --- | --- | --- | ---: | ---: |
| layout1 | (-12.3, 5.5) | (-7.0, -1.5) | (-11.8, -7.9) | 0.454 | 0.684 |
| layout2 | (-14.1, 6.2) | (-7.2, -7.9) | (-10.0, -1.9) | 0.576 | 0.594 |
| layout3 | (-10.4, -2.2) | (-7.3, -8.0) | (-12.5, 4.7) | 0.526 | 0.671 |
| layout4 | (-7.9, -7.0) | (-12.6, 6.1) | (-10.8, -1.0) | 0.498 | 0.696 |
| layout5 | (-11.7, 0.2) | (-11.7, 3.8) | (-11.2, -3.2) | 0.526 | 0.768 |
| layout6 | (-11.5, -1.6) | (-12.0, 3.8) | (-11.8, 0.8) | 0.523 | 0.774 |
| layout7 | (-15.3, -9.8) | (-5.5, -3.0) | (-14.0, 5.7) | 0.554 | 0.690 |
| layout8 | (-15.2, -9.8) | (-3.0, 4.4) | (-6.2, -4.4) | 0.472 | 1.094 |
| layout9 | (-9.0, -0.4) | (-4.8, 2.5) | (-15.1, -2.9) | 0.593 | 0.656 |
| layout10 | (-14.0, 0.5) | (-9.0, -3.7) | (-14.6, -4.9) | 0.577 | 0.788 |

![layout1–layout10의 복원 좌표와 기준점](images/layout_reconstruction/overview.jpg)

그림은 위 줄 layout1–layout5, 아래 줄 layout6–layout10이다. 흰 십자는 추정 바닥 중심, 윤곽선은 정육면체 투영이다. 분홍 점은 피팅에 쓴 모눈 교점, 노란 십자 표시는 검증 교점이다. 개별 원본 크기 검토 그림은 각 `영상N/layout.jpg`에 있다.

예를 들어 [layoutblue1/layout.json](data/raw/layoutblue1/layout.json)의 기본 위치 필드는 다음과 같다. 로봇 베이스 등록은 아직 없으므로 `robot_base_registration`은 `null`이다.

```json
{
  "target": "blue",
  "unit": "cm",
  "blocks": {"red": [-12.3, 5.5], "green": [-7.0, -1.5], "blue": [-11.8, -7.9]},
  "photo": "layout.jpg",
  "estimated": true,
  "source": "estimated_from_initial_frame",
  "coordinate_frame": {"id": "paper_top_border_zero_Xup_Yleft_cm", "robot_base_registration": null},
  "real_success": true
}
```

원본 추적 정보는 `source_frame.file`, `source_frame.sha256`, `source_frame.t_s`, `source_frame.number`, `source_metadata_sha256`에 저장했다. 영상1의 첫 PNG SHA256은 `07da6e15669a6c713739c6a1f2788d5c3f2d5365120445ff6c7f288480594dff`, metadata SHA256은 `3d6c28017443b56266952644c2be3cc690bf4fe8f2a2106c65f2b487d74c7618`이다. 해시는 복원에 쓴 파일의 동일성을 확인하는 값이며, 좌표 정확도를 검증하는 값은 아니다.

세부값은 `reconstruction.calibration`과 `reconstruction.block_fits.<색>`에 있다. 예를 들어 영상1 파랑의 `xy_cm`은 약 `[-11.825, -7.898]`, `uncorrected_silhouette_centroid_projection_cm`은 약 `[-12.156, -8.318]`이며, `correction_from_uncorrected_cm`은 약 `[0.331, 0.419]`다. 중심 좌표는 원래 자릿수로 남기되 기본 `blocks` 필드만 0.1 cm로 표시했다.


<a name="doc-layout-reconstruction--오차를-읽는-방법"></a>

### 오차를 읽는 방법

모눈 기준점의 재투영 잔차는 선택한 점을 카메라 모델이 얼마나 잘 설명하는지 나타낸다. 보정에서 제외한 모눈 교점의 오차는 종이 평면의 좌표 복원을 점검한다. 블록 윤곽의 겹침·잔차는 정육면체 투영과 색 영역이 얼마나 맞는지 나타낸다. 어느 값도 실제 블록 중심을 독립적으로 자로 재어 대조한 오차와 같지 않다.

| 진단 | 실제 결과 범위 | 해석 |
| --- | ---: | --- |
| 모눈 피팅 RMS | 0.454–0.593 px | 영상별 `reprojection_rms_px` |
| 별도 모눈 검증 RMS | 0.594–1.094 px | 영상별 `validation_rms_px` |
| 영상별 모눈 검증 최대 거리 | 0.085–0.189 cm | 종이 위 교점 기준 `validation_max_cm`; 전체 최대 약 1.89 mm |
| 블록 윤곽 RMS | 0.508–1.756 가상 px | 30개 블록의 기본 문턱 `silhouette_rms_virtual_px`; 왜곡을 제거한 광선에 초점거리를 곱한 영상 좌표 단위 |
| 채도 문턱 변경에 따른 블록별 최대 중심 이동 | 0.014–0.089 cm | `segmentation.max_threshold_displacement_cm`; 같은 모델에서 지정한 문턱만 바꾼 민감도 |
| 종이 평면 직접 투영과 정육면체 보정 중심의 거리 | 0.084–0.751 cm | `correction_from_uncorrected_cm`의 길이; 오차 정답이 아니라 모델 보정량 |

요약 파일의 `max_silhouette_rms_virtual_px`, `max_threshold_displacement_cm`, `max_correction_from_plane_cm`은 각 영상에서 세 색 중 최대값이다. 위 윤곽·민감도·보정량 범위는 영상별 최대값 범위가 아니라 **30개 블록 전체**에서 계산했다. 검증 교점도 같은 영상에서 검출한 값이므로 독립 계측 장치로 확인한 검증과는 다르다.

**0.5 cm는 작업상 점검 허용치이며 통계적 신뢰구간이나 보장된 정확도가 아니다.** 렌즈 왜곡, 모눈 교점 선택, 가림, 조명에 따른 색 영역, 블록 모양·높이·기울기 가정에 따른 오차가 남는다. 모눈 평면의 검증이 좋더라도 블록 중심 추정의 정확도를 그대로 보장하지 않는다.

새 녹화부터는 같은 좌표계에서 블록 중심을 직접 재고 원점·축·매트 고정 상태를 기록한다. 베이스 중심의 종이 좌표와 축 방향을 별도로 등록하면 로봇 좌표와도 연결할 수 있다. 영상 추정값과 독립 실측값을 비교해야 이번 복원의 실제 위치 오차와 변환 코드의 정확도를 평가할 수 있다.


<a name="doc-layout-reconstruction--다시-실행"></a>

### 다시 실행

저장소 루트에서 실행한다. 원본 열 개와 해당 프레임·metadata가 있어야 한다.

```bash
docs/W9/.venv/bin/python tools/reconstruct_w9_layouts.py
```

구현은 [reconstruct_w9_layouts.py](../../tools/reconstruct_w9_layouts.py)와 [w9_layout_geometry.py](../../tools/w9_layout_geometry.py)에 있다. 이 명령은 저장된 원본에서 배치 추정 산출물을 재생성하며 로봇을 움직이거나 새 촬영을 수행하지 않는다.

기하 계산 회귀 검사는 다음 명령으로 실행한다. 이 검사는 좌표·왜곡 처리 구현을 확인하며 실제 블록의 실측 정확도를 대신하지 않는다.

```bash
docs/W9/.venv/bin/python -m unittest tests.test_w9_layout_geometry -v
```

**회귀 검사 8개가 통과했다.** 별도 [독립 재검사 기록](data/layout_reconstruction/validation.json)은 열 개 영상의 최초 PNG·metadata 해시, 기존 정렬 입력의 정규화 해시, 추정 표시·공통 좌표계·기준점과 검증점의 분리를 확인했다. 원본 추적 파일과 HDF5 변경 내역은 없었으며, 영상4·7·10의 검토 그림도 별도로 확인했다. 이 재검사는 산출물과 구현의 일관성을 확인한 것으로, 실제 블록 좌표의 독립 실측 검증은 아니다.

---

<a name="doc-mirobot-coordinates"></a>

## Mirobot 좌표 규약과 실측 항목


> **기준·절차** · 확인 2026-11-02 · 기준 `common/rotation.py`, `common/workspace.py`, [ISSUES.md](#doc-issues) 1·3·4절
> 좌표의 정의를 고정하고 D405로 측정할 값과 로봇 좌표에 대응시킬 값을 구분한다. 수치 규약은 [MIROBOT_COORDINATES.json](MIROBOT_COORDINATES.json)에 보관한다.


<a name="doc-mirobot-coordinates--1-확정한-좌표-규약"></a>

### 1. 확정한 좌표 규약

| 항목 | 확정 규약 |
| --- | --- |
| M: 로봇 위치 | 제어기 Cartesian 영점 기준, 오른손 좌표계. +X 앞, +Y 로봇 왼쪽, +Z 위. 플랜지 XYZ **mm** |
| 로봇 방향 | Cartesian ABC = 고정축 XYZ 회전각, **도**. `R_MF = Rz(C) Ry(B) Rx(A)` |
| 쿼터니언 | `common/`은 **wxyz**, LIBERO/HDF5는 **xyzw**. 이전 값·기준 자세와 부호를 맞춤 |
| 초기 목표 | 플랜지 `(198.67, 0, 230.72) mm`, ABC `(0,0,0)°`. 매 실행의 실제 도착 보고값과 구분 |
| H: 초기 상대 위치 | 실제 초기 플랜지 위치를 빼서 계산. 축은 M과 평행. 호밍을 테이블 원점으로 재설정하지 않음 |
| 파지점 | `p_M_grip = p_M_flange + R_MF × tool`. 현행 명목 공구 벡터는 플랜지 로컬 `(15,0,−55) mm` |
| 과거 공구 설정 | `source.gcode`의 `; tool`을 우선. 표시 없는 파일은 기존 legacy `(0,0,−55) mm` 규칙을 유지 |
| T: 종이 원점 | 윗쪽 경계선과 인쇄 `0` 중심선의 교점. 기존 배치 복원과 같은 점 |
| T 축·단위 | 기준 초기 사진의 위쪽이 +X, 왼쪽이 +Y, 종이 법선 위가 +Z. **cm**, 한 칸 1 cm |
| 블록 좌표 | 종이 위 **바닥면 중심** XY. 윗면 중심의 깊이를 그대로 바닥 중심으로 부르지 않음 |
| C_depth: 카메라 | native depth 광학 중심. +X 영상 오른쪽, +Y 아래쪽, +Z 광축 앞쪽. **m** |
| 변환 방향 | `p_도착 = R_도착←출발 × p_출발 + t_도착←출발`. 먼저 길이 단위를 통일 |

초기 ABC0에서 현행 명목 파지점은 `(213.67, 0, 175.72) mm`다. 이는 기존 공구 벡터로 계산한 값이며 이번에 다시 잰 값이 아니다. 베이스 영점, 초기 플랜지, 종이 0점, 테이블 표면은 서로 다른 기준이다.


<a name="doc-mirobot-coordinates--2-d405로-할-수-있는-측정"></a>

### 2. D405로 할 수 있는 측정

D405 깊이와 해당 스트림의 내부 파라미터를 사용하면 픽셀을 **카메라 기준 3D 점**으로 역투영할 수 있다. native depth는 uint16 값에 기기 `depth_scale`을 곱해 m로 바꾼다. 깊이 0과 유효하지 않은 값은 측정으로 사용하지 않는다. RGB 픽셀을 native depth 픽셀로 그대로 취급하지 않고, SDK의 스트림 내부·외부 파라미터로 대응시킨다. [RealSense SDK 투영·역투영 설명](https://dev.realsenseai.com/docs/projection-in-realsense-sdk-2-0/)

이렇게 얻은 값은 카메라 기준이다. Mirobot 베이스 기준 값으로 옮기려면 같은 물리적 점의 로봇 좌표도 필요하다. D405는 팔뚝에 달려 있으므로 집게 ABC가 같아도 카메라 좌표계는 움직인다. 한 초기 자세에서 구한 `M←C` 변환을 모든 동작 프레임에 고정 적용하지 않는다.

공식 D405 동작 범위는 7–50 cm다. 작업 거리에서 실제 깊이 유효 비율·반복 편차·모눈 거리 오차를 확인하며, 범위 내라는 이유만으로 정확도를 보장하지 않는다. [공식 사양](https://www.intel.com/content/www/us/en/products/sku/229218/intel-realsense-depth-camera-d405/specifications.html)


<a name="doc-mirobot-coordinates--3-정확히-실측할-것"></a>

### 3. 정확히 실측할 것

| 우선순위 | 무엇을 잴 것인가 | 기록값·방법 | 주기 |
| --- | --- | --- | --- |
| 필수 1 | 종이 0점 O와 축 방향 | 종이에 O·X·Y 표시, 기준 사진. 테이프로 종이와 로봇 베이스 고정 | 고정 상태를 바꿀 때 |
| 필수 2 | 종이 기준점 4개 | 예: O `(0,0)`, PX `(-5,0)`, PY `(0,+5)`, 검증 Q `(-5,+5)` **cm**. 인쇄 눈금 간격도 실제 자로 확인 | 최초·종이 이동 시 |
| 필수 3 | 위 점들의 D405 3D 좌표 | 같은 초기 자세에서 RGB·native depth·보정값을 함께 저장. O·PX·PY·Q의 픽셀과 XYZ(m), 여러 프레임 반복 편차 기록 | 최초·카메라/종이 이동 시 |
| 필수 4 | 같은 점들의 Mirobot 기준 위치 | **같은 측정점**에 파지점/교정된 포인터를 맞춘 상태의 `?` 응답. XYZ·ABC와 공구 벡터 기록. O·PX·PY로 등록하고 Q는 피팅에서 제외해 검사 | 최초·고정 상태/공구 변경 시 |
| 필수 5 | 파지점 공구 벡터 | 플랜지 기준 파지점의 전후·좌우·높이 3성분(mm). 명목 `(15,0,−55)`가 현재 장착에도 맞는지 확인 | 집게·포인터 장착 변경 시 |
| 필수 6 | 빨강·초록·파랑 블록 크기 | 색마다 가로·세로·높이(mm), 가능하면 캘리퍼스. 기존 20 mm는 명목값과 구분 | 블록 세트 변경 시 |
| 매 녹화 | 세 블록 초기 위치 | 바닥면 중심 X·Y(cm), 실제 목표 색, 초기 사진. 가능하면 블록 회전각도 기록 | 배치를 바꿀 때마다 |
| 매 녹화 | 집기 성공 | 목표 블록을 실제로 들어 올렸는지 영상 검토 후 기록 | 녹화마다 |

위 PX는 **−X 방향** 점이다. 현재 종이 정의에서 +X가 작업 영역 바깥쪽이므로 작업 영역 안에서 고르기 위한 예다. 반드시 표의 숫자일 필요는 없지만 점의 실제 부호·거리를 기록하고, 세 피팅점은 일직선에 놓지 않는다. Q는 결과가 잘 맞는지 확인할 별도 점이다.

파지점을 종이 표면에 맞출 수 없다면 높이를 알고 있는 기준물을 사용한다. 예를 들어 세 점 모두 실제 측정한 높이 `h`의 포인터 표식에 맞추면 종이 좌표는 `(X,Y,h)`다. 공중에 띄운 점을 종이 표면의 Z=0으로 기록하지 않는다. Depth 표면점과 높이 h의 로봇 측정점도 같은 점이 아니므로 높이 차를 반영한다. 이 도구는 로봇을 자동 이동하거나 표면에 접촉시키지 않는다.

**최소 수동 작업은 고정된 O·축 표시, 실제 기준 거리·블록 크기 확인, 공통 기준점의 로봇 좌표 대응이다.** Depth가 보이는 모든 거리·높이를 자로 다시 잴 필요는 없지만, 자로 확인한 거리를 따로 두어 Depth 오차를 검증해야 한다.


<a name="doc-mirobot-coordinates--4-카메라-움직임까지-분석할-때-추가할-것"></a>

### 4. 카메라 움직임까지 분석할 때 추가할 것

`robot.jsonl`의 `state.raw`에 `Angle(ABCDXYZ)`·`Pump PWM`을 포함한 응답 전체를 보존한다. 관절 순서는 아직 검증되지 않았고 PWM을 집게 폭 실측값으로 취급하지 않는다. RGB·Depth·로봇 상태 시각을 함께 남겨 화면 회전과 관절 보고값을 비교한다.

연속 동작에서 카메라의 베이스 기준 자세를 구하는 방법은 다음 중 검증한 경로를 사용한다.

- 매 프레임 종이 격자/표식을 보고 `T←C`를 다시 추정하고, 한 번 실측한 `M←T`와 합성한다.
- 팔뚝–카메라 고정 변환과 해당 팔 링크의 관절 기구학을 교정한다. 이 경로에는 브래킷 위치·길이·각도와 관절 순서 확인이 추가로 필요하다.

지금 장착을 집게 고정 카메라로 가정하는 hand–eye 변환은 사용하지 않는다. [ISSUES.md](#doc-issues) 1절에서 카메라 장착 유지와 후속 분석을 결정한 상태다.


<a name="doc-mirobot-coordinates--5-데이터-보관"></a>

### 5. 데이터 보관


<a name="doc-mirobot-coordinates--1102-실제-측정-진행"></a>

#### 11/02 실제 측정 진행

D405 `262422272124`에서 native RGB·Depth 30프레임을 수집하고 COM3의 `?` 응답 5회를 기록했다. 로봇은 이동하지 않았고, 응답은 모두 Idle·플랜지 `(198.67,0,230.72)`·ABC0이었다. 사용자는 로봇 +X와 종이 +X가 일치하며, **열린 집게 아래끝 중앙에서 종이까지 168mm**임을 확인했다.

실제 RGB 교점과 Depth 평면으로 **종이→native depth 카메라 변환을 계산했다**. 종이 피팅점 43개·제외 검증점 21개, Depth 평면 지지점 13,781개를 사용했다. 평면 잔차 RMS는 약 1.06mm, 같은 평면 위 별도 격자의 일관성 RMS는 약 0.56mm·최대 1.42mm다. 이 수치는 독립 자 측정이나 로봇 위치 오차를 검증한 값이 아니다.

- 원본·기기 보정값: `data/calibration/depth_registration_20261102_01/`.
- 종이→카메라 변환: 위 폴더의 `table_to_camera.json`.
- 사용자 실측: `user_measurements.json`.
- 로봇 응답: `data/calibration/robot_registration_20261102_01.json`.

기존 공구 길이 55mm를 적용하면 종이 Z는 `230.72−55−168=7.72mm`다. 이 값은 기존 공구 기준·종이/베이스 평행 가정에 의존하며 새로 공구를 교정한 결과는 아니다. J1의 종이 XY와 필요한 교차검증은 별도로 완료해야 한다.

새 측정 도구는 학습 RGB 수집과 분리했다. 기존 촬영기와 Viewer를 종료한 상태에서 **새 출력 폴더**로 실행한다.

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.depth_snapshot capture --out docs/W9/data/calibration/depth_new_001 --serial 262422272124 --frames 30
```

원본 깊이·RGB·양쪽 내부 파라미터·factory 외부 파라미터·시각을 함께 보관한다. native depth 미리보기의 픽셀을 지정한 JSON으로 카메라 XYZ와 반복 산포를 구하려면 다음을 사용한다. 픽셀은 `color.png`가 아닌 **native depth 좌표**를 사용한다.

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.depth_snapshot points docs/W9/data/calibration/depth_new_001 --pixels native_pixels.json --out depth_points.json
```

현재 초기 장면과 같은 640×480 모눈 구도에서는 아래 명령으로 Depth 평면과 인쇄 격자를 결합한다. `--origin`은 인쇄0/경계 교점의 RGB 영상상 위치이며 자동으로 모든 구도에 맞는 값이 아니다.

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.register_depth_table docs/W9/data/calibration/depth_new_001 --origin 333 160 --out table_to_camera_new.json
```

새 촬영의 수동 좌표·사진은 `layout.json`과 `layout.png/jpg`, 성공 검토는 `review.json`에 남긴다. 사용법은 [통합 촬영 문서](#doc-mirobot-data-collection)의 새 녹화 절차를 따른다. 로봇–종이 등록값이 아직 없는 동안 `robot_base_registration`은 `null`·`not_measured`로 보존한다. 좌표 규약이 확정됐다는 것과 실제 변환 수치가 측정됐다는 것은 구분한다.

기존 `layoutblue1`–`layoutblue10`의 좌표는 영상 복원값이다. Depth가 기록되지 않은 과거 RGB에서 새 Depth 실측값을 만들어 넣지 않는다. 기존 HDF5의 action·proprio·통계도 이 좌표 정의만으로 바꾸지 않는다.

---

<a name="doc-mirobot-data-collection"></a>

## Mirobot 촬영 → Cosmos Policy LIBERO 학습 데이터


2026-10-29 촬영한 영상1~10을 OASYS에서 변환했다. 목표는 RGB 블록 중 **파란 블록 집어 들기**다.

**11/02 이름 변경:** 원본 폴더·MP4는 `layoutblue1`–`layoutblue10`으로 바꿨다. 아래 연구 기록의 영상N은 같은 `layoutblueN`을 뜻한다. 기존 HDF5의 `videoN` 파일명과 내부 기록은 유지하며, 새 이름으로 다시 실행해도 기존 산출물을 같은 시연으로 재사용한다. 이름 변경 매핑과 주요 파일 해시는 `data/raw/episode_renames_20261102.json`에 있다.

**지시문: `pick up the blue block on the table`**
뜻: 테이블 위의 파란 블록을 집어 들어라. 소문자·마침표 없음. HDF5 파일명·내부 속성·T5 임베딩 키에 같은 문장을 사용한다.

이번에 한 일은 실물 영상·로봇 로그를 0.05초 간격으로 정렬하고, 실제 손목 RGB·상태·행동을 담은 **HDF5 10개, 4,383 타임스텝**을 만든 것이다. 실제 T5와 공식 LIBERO 통계를 연결했으며, 공식 가중치를 불러와 **4 GPU에서 순전파·역전파·옵티마이저 갱신 1회**까지 확인했다. 정책의 집기 성공률을 평가한 단계는 아니다.

바로 실행하려면 [6절의 일괄 검사](#doc-mirobot-data-collection--6-%EC%84%9C%EB%B2%84-%EC%9E%91%EC%97%85-%ED%95%9C-%EB%B2%88%EC%97%90-%EC%8B%A4%ED%96%89) 후 [8절의 Cosmos 학습 명령](#doc-mirobot-data-collection--8-cosmos-%ED%95%99%EC%8A%B5-%EC%8B%A4%ED%96%89)을 사용한다. 마지막 [연구보고서](#doc-mirobot-data-collection--9-%EC%97%B0%EA%B5%AC%EB%B3%B4%EA%B3%A0%EC%84%9C)는 표·실제 사진·그래프를 포함한 약 20분 발표용 설명이다.


<a name="doc-mirobot-data-collection--1-연결-장치와-실행-위치"></a>

### 1. 연결 장치와 실행 위치

| 장치 | 이번 촬영에서 확인한 값 | 촬영 명령 |
| --- | --- | --- |
| Mirobot 제어기 | **COM3**, **115200 baud** | `--port COM3` |
| RealSense D405 | **USB 일련번호 262422272124** | `--serial 262422272124` |

영상1~10의 `metadata.json`에서 로봇 포트와 카메라 일련번호를 확인했다. **D405는 COM 포트를 사용하지 않는다.** 코드 일부의 `COM4`는 자동 G-code 수집 기본값이며 이번 촬영 장치의 연결값이 아니다.

장치 조회와 촬영은 USB가 연결된 **Windows 노트북 PowerShell**에서 한다. 데이터 변환·로더 검사·학습은 **<SERVER_HOST> Bash**에서 한다. 예제의 `C:\mirobot-vla`는 실제 노트북 저장소 경로로 바꾼다.

촬영 직전에 다음 명령으로 COM 번호와 USB 연결 위치를 확인한다. 장치를 조회하며 로봇을 움직이지 않는다.

```powershell
cd C:\mirobot-vla
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.devices --robot-port COM3 --camera-serial 262422272124 --check
```

`robot_found`와 `camera_found`가 모두 `true`여야 한다. `robot_serial_ports`의 `device`, `hwid`, `location`이 로봇 연결 정보다. `realsense_cameras`의 `serial_number`, `physical_port`가 D405 기기 번호와 USB 연결 경로다. Windows 장치 관리자 → 포트(COM 및 LPT)에서도 로봇 COM 번호를 확인할 수 있다. 물리 USB 소켓 경로는 촬영 기록에 없으므로 촬영 PC의 조회 결과로 확인한다. OASYS에는 두 USB 장치가 연결돼 있지 않다.


<a name="doc-mirobot-data-collection--2-windows-설치색-보정"></a>

### 2. Windows 설치·색 보정

최초 설치:

```powershell
cd C:\mirobot-vla
powershell -ExecutionPolicy Bypass -File docs/W9/d405/setup.ps1
```

이번 촬영은 검증된 `docs/W9/data/calibration/classic_mini.json`을 사용했다. 같은 카메라·조명·장착 상태면 그대로 사용한다. 조명이나 장착을 바꿨다면 [색상표 보정 절차](#doc-colorchecker-mini)로 새 프로필을 만들고 별도 촬영으로 확인한다. 원본 PNG에는 색 보정을 입히지 않고 HDF5 생성 시 적용한다. 녹화 전 RealSense Viewer를 닫는다.


<a name="doc-mirobot-data-collection--3-키보드-촬영"></a>

### 3. 키보드 촬영

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --teleop --color blue --seed 2 --reference docs/W6/poses/pickup-blue-s2.jsonl --mapping-gcode trajectories/2026_10_11-w6-pickup-blue-s2-e5.gcode --color-profile docs/W9/data/calibration/classic_mini.json --initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0 --port COM3 --serial 262422272124 --execute --preview
```

이 명령은 호밍하지 않고 초기 자세로만 이동한다(11/04부터 기본). 전원을 켠 뒤, 어딘가 부딪힌 뒤, 초기 화면이 틀어져 보일 때는 녹화 전에 **호밍만 따로** 한다. 호밍 중에는 팔이 크게 움직이므로 작업 공간을 비워 둔다.

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.home_robot --port COM3
```

기존 로봇 조작기나 호밍 명령을 녹화와 동시에 실행하지 않는다. 이번 데이터의 집게 이동 시간 1.0초 근거는 [측정 기록](#doc-gripper-calibration)에 있다.

| 키·버튼 | 동작 |
| --- | --- |
| `w/s`, `a/d`, `↑/↓` | X, Y, Z 이동 |
| `←/→` | 집게 열기 S40 / 닫기 S60 |
| `1/2`, `4/5`, `7/8` | A, B, C 회전 |
| `START REC (F8)` | 초기 위치에서 녹화 시작 |
| `STOP REC (F9)` | 자동 종료 전에 녹화를 수동으로 종료 |
| `F10` / `RESET` 버튼 (미리보기 창 아래 줄) | 지금 시도를 버리고 곧장 위로 올린 뒤 초기 자세로 복귀. 다시 `READY`가 되어 같은 실행에서 F8로 다시 찍는다 |
| `q` | 조작기 종료·초기 자세 복귀·파일 저장 |

초기 이동이 끝나고 `READY`가 표시되면 집게를 열고 F8을 누른다. 블록을 집도록 그리퍼를 닫은 뒤 `↑`로 Z축 상승 명령을 보낸다. **Close 이후 첫 Z축 상승 명령을 전송한 시점부터 3초 후 녹화가 자동 종료된다.** Close 명령 자체나 상승 동작이 끝난 시점부터 3초를 세는 것은 아니다. 자동 종료를 확인한 뒤 `q`로 조작기를 종료하고 저장한다. F9로 먼저 수동 종료할 수도 있다. 블록 배치는 바꿔도 된다. `reference`와 `mapping-gcode`는 로봇 좌표 변환의 기준으로 사용한다.

**자동 종료 (11/03 추가).** 기본 대기 시간은 `--auto-stop-seconds 3.0`이다. 첫 상승 명령 뒤 추가 상승이나 반복 Close를 보내도 타이머는 다시 시작하지 않는다. 녹화 종료 상태와 실제 블록 파지·들기 성공 여부는 별도로 기록한다. 자세한 설정과 결과 입력 방법은 [자동 녹화 종료 조건](#doc-mirobot-data-collection--%EC%9E%90%EB%8F%99-%EB%85%B9%ED%99%94-%EC%A2%85%EB%A3%8C-%EC%A1%B0%EA%B1%B4)을 참고한다.

**RESET (11/03 추가).** 녹화 중(F8 뒤)이나 자동 종료·F9 뒤 q 전에 누를 수 있다. 단축키는 `F10`. 그때까지 찍힌 PNG와 `frames.jsonl`은 지워지고(11/04 수정), 다시 찍은 녹화가 0번 프레임부터 새로 저장된다. `robot.jsonl`에는 `capture_reset` 표시를 남기며, `metadata.json`의 `discarded_takes`에 횟수를 적는다. 정렬(`prepare`)은 마지막 RESET 뒤 F8부터 녹화 종료까지의 구간만 쓴다. 블록을 문 채로 RESET하면 초기 자세까지 들고 오므로, 블록을 제자리에 놓은 뒤 집게를 열고 F8을 누른다.

**호밍 (11/03 추가, 11/04 기본값 변경).** 녹화 명령은 시작과 q 종료 때 `$H` 호밍 대신 초기 자세로만 이동한다. q 때는 녹화 구간을 먼저 닫고 곧장 위로 올린 뒤 초기 자세로 돌아간다. 학습 구간에는 영향이 없다. Mirobot은 스텝모터라 부딪혀 밀린 위치는 다음 호밍 전까지 남으므로, **전원을 켠 뒤와 어딘가 부딪힌 뒤에는 위 `home_robot` 명령으로 호밍**한다. 녹화 명령에서 예전처럼 호밍하려면 `--homing`을 붙인다. 이전 명령의 `--no-homing`은 그대로 받아들인다(기본값과 같음). `metadata.json`의 `homing`에 어느 쪽인지 기록된다.

`--out`을 생략하면 `docs/W9/data/raw/영상N/`에 다음 번호로 저장된다. 폴더 전체를 보관한다: 원본 `rgb/`, MP4, `metadata.json`, `frames.jsonl`, `robot.jsonl`, `reference.jsonl`, `source.gcode`, `color_profile.json`.


<a name="doc-mirobot-data-collection--새-녹화세-색와-좌표-기록--1102-반영"></a>

#### 새 녹화(세 색)와 좌표 기록 — 11/02 반영

**11/04부터 새 녹화는 `Mirobot_data/<주차>/<배치>_<색>/`(예: `Mirobot_data/W10/L01_red`)에 저장한다.** 폴더 규칙·명령·`layout.json` 형식은 [Mirobot_data/README.md](../../Mirobot_data/README.md)가 기준이고, 이 절의 `docs/W9/data/raw/영상N` 자동 번호와 `--layout` 템플릿 예시는 이번 수집에 쓰지 않는다.

기존 파랑 10개는 `layoutblue1`–`layoutblue10`으로 보관하고 새 데이터에는 넣지 않는다. 새 수집은 **세 색 30개씩(90개), 처음부터**다 ([11/02 미팅](../meetings/2026-11-02.md)). 매번 세 블록을 모두 놓고 배치를 바꾸며 실제 집을 색을 `--color`로 지정한다. 카메라 장착·조명·보정은 유지한다. 기존 폴더 번호도 예약된 것으로 계산하므로 자동 촬영은 `영상11`부터 이어진다. 새 촬영을 이 문서 수정으로 이미 수행한 것은 아니다.

좌표 규약·정확히 실측할 항목·D405 Depth 사용 범위는 **[MIROBOT_COORDINATES.md](#doc-mirobot-coordinates)**에 고정했다. 새 종이 좌표는 인쇄된 0 교점 기준 cm이며, 로봇 베이스 mm와 직접 섞지 않는다.

촬영 **전에** 세 블록 바닥 중심을 재고 초기 배치 사진을 찍는다. 예를 들어 `docs/W9/data/layout_inputs/scene01_red.json`을 아래 형식으로 준비한다. `null`은 **반드시 실제 잰 숫자**로 바꾼다. 아래 파일은 형식 설명이며 좌표를 측정해 둔 결과가 아니다.

```json
{
  "target": "red",
  "unit": "cm",
  "blocks": {"red": [null, null], "green": [null, null], "blue": [null, null]},
  "photo": "scene01.jpg"
}
```

`photo`는 JSON과 같은 폴더 기준 경로다. 세 블록과 원점·축이 보이는 집기 전 사진을 쓴다. 위에서 수직 촬영한 사진과 팔뚝 카메라의 기울어진 사진을 구분한다. 코드가 사진의 수직 방향이나 실측 정확도까지 확인한 것으로 표시하지 않는다. 같은 배치에서 다른 색을 찍더라도 템플릿 `target`은 새 실제 목표와 맞춘다.

빨강 촬영:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --teleop --color red --seed 2 --reference docs/W6/poses/pickup-red-s2.jsonl --mapping-gcode trajectories/2026_10_11-w6-pickup-red-s2-e5.gcode --color-profile docs/W9/data/calibration/classic_mini.json --layout docs/W9/data/layout_inputs/scene01_red.json --initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0 --port COM3 --serial 262422272124 --execute --preview
```

초록 촬영은 목표·reference·mapping과 템플릿을 함께 바꾼다:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --teleop --color green --seed 2 --reference docs/W6/poses/pickup-green-s2.jsonl --mapping-gcode trajectories/2026_10_11-w6-pickup-green-s2-e5.gcode --color-profile docs/W9/data/calibration/classic_mini.json --layout docs/W9/data/layout_inputs/scene01_green.json --initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0 --port COM3 --serial 262422272124 --execute --preview
```

PowerShell에서 `--layout-photo "사진/경로.jpg"`를 추가하면 템플릿의 사진 경로를 대체할 수 있다. 좌표 누락·NaN·목표 불일치·손상 사진은 카메라/로봇 실행 전에 거부한다. 유효한 경우 녹화 폴더에 `layout.json`과 사진을 복사한다. 원본 사진 형식에 따라 `layout.png` 또는 `layout.jpg`이며 기존 파일은 덮어쓰지 않는다. 이 파일은 보조 좌표 기록이며 HDF5 action·proprio 변환을 바꾸지 않는다.

촬영 전에 적어 둔 좌표를 녹화 후 별도 입력하려면 다음 도구도 사용할 수 있다. X·Y에는 실제 잰 수치를 넣는다:

```text
python -m docs.W9.d405.layout_record layout <녹화폴더> --red X Y --green X Y --blue X Y --photo <집기전사진>
```

영상을 검토한 뒤, 실제 출력 폴더명으로 성공/실패를 기록한다. `--success yes`는 목표 블록을 집어 든 것을 확인한 경우에만 지정한다. 실패는 `--success no`다.

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.layout_record outcome "docs/W9/data/raw/영상11" --success yes --target red
```

성공 판정은 새 `review.json`에 남기고 촬영 `metadata.json`은 바꾸지 않는다. 새 teleop의 `robot.jsonl`은 상태 줄마다 `raw`에 `?` 응답 원문도 저장한다. `Angle(ABCDXYZ)`·`Pump PWM`·`Valve PWM` 등은 그대로 남기며, 관절 순서나 PWM→집게 폭을 임의로 확정하지 않는다. 기존 `cart`·시각·HDF5 변환은 유지한다.


<a name="doc-mirobot-data-collection--4-005초-타임스텝-정렬"></a>

### 4. 0.05초 타임스텝 정렬

새 촬영분은 영상을 확인한 뒤 기본 40ms 기준으로 정렬한다.

```powershell
Start-Process "docs/W9/data/raw/영상11/영상11.mp4"
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.prepare "docs/W9/data/raw/영상11"
```

PNG·로봇 상태·집게 명령을 F8부터 자동 종료 또는 F9까지의 구간에서 **20Hz 격자**에 맞추고 `aligned.npz`, `alignment_report.json`을 만든다. 관측은 시각 t, action 목표는 t+0.05초 자세다. MP4를 여러 짧은 영상으로 자르는 작업은 아니다.

이번 영상1~10은 이미 정렬했다. 실제 저장 속도는 약 10~11fps이며 기본 40ms 검사는 실패했다. 이번 배치는 **프레임 허용 차이 70ms**, 로봇 상태 공백 한계 150ms로 정렬했다. 실제 최대 프레임 차이는 54.6~67.1ms다. 새 프레임을 만들어 채우지 않았으며, 같은 PNG가 여러 타임스텝에 사용된다.

이번 배치를 다시 검사·정렬해야 할 때만 서버에서 실행한다. 파생 정렬 결과를 재생성한다.

```bash
cosmos-policy/.venv/bin/python docs/W9/data/postprocess/finish_local.py --max-frame-ms 70
```


<a name="doc-mirobot-data-collection--5-windows---전송"></a>

### 5. Windows → <SERVER_HOST> 전송

PNG·MP4·NPZ·검토 JPG는 Git LFS로 관리한다. 양쪽 PC에서 Git LFS를 설치한다.

Windows PowerShell:

```powershell
git lfs install
git add -- docs/W9/data/raw docs/W9/data/calibration docs/W9/data/postprocess
git diff --cached --stat
git commit -m "Add Mirobot recordings"
git push
```

<SERVER_HOST> Bash, 같은 브랜치의 깨끗한 작업 트리에서:

```bash
cd ~/UROP
git lfs install
git pull --ff-only
git lfs pull
```

이미 원본과 `aligned.npz`가 있으면 다시 전송하거나 정렬할 필요가 없다. 입력 해시는 Windows CRLF와 Linux LF 줄바꿈 차이를 허용한다. `.venv`는 각 OS에서 따로 준비한다.


<a name="doc-mirobot-data-collection--6-서버-작업-한-번에-실행"></a>

### 6. 서버 작업 한 번에 실행

기존 `cosmos-policy/.venv`와 LIBERO 환경을 사용한다.

```bash
cd ~/UROP
cosmos-policy/.venv/bin/python -m docs.W9.d405.finish_server --target blue --real-success --gpus 4 --smoke
```

이 명령은 영상1~10의 HDF5 생성 → 실제 T5 임베딩 → 구조 검사 → 실제 Cosmos 로더·통계 검사 → 사전학습 가중치 확인 → GPU 학습 1회 검증을 순서대로 실행한다. 기존 출력은 원본 해시와 설정을 확인한 뒤 재사용한다. 원본이 달라졌다면 덮어쓰지 않고 오류를 낸다. 새 서버에 공식 모델 캐시가 없을 때만 `--allow-download`를 추가한다. T5-11B 원본 가중치는 약 45.2GB다.

검증용 학습은 순전파·역전파·옵티마이저 갱신 1회이며 결과를 `training_smoke.json`에 저장한다. 본학습은 8절에서 시작한다.

출력:

```text
docs/W9/data/hdf5/
  mirobot_real/MIROBOT_video1_SCENE1_pick_up_the_blue_block_on_the_table_demo.hdf5
  ... 영상10까지
  t5_embeddings.pkl
  dataset_statistics.json
  dataset_statistics_post_norm.json
  loader_validation.json
  training_config_validation.json
  training_smoke.json
  independent_validation.json
  ready.json
  validation_logs/
```

**학습은 손목 영상만 사용한다.** HDF5의 `eye_in_hand_rgb`는 실제 D405 RGB를 보정·중앙 정사각 crop·256×256 변환한 것이다. upstream 로더가 두 영상 키를 읽기 때문에 `agentview_rgb`는 같은 데이터의 hard link로 두되, 학습 설정에서 `use_third_person_images=False`로 제외한다. 외부 카메라 영상으로 사용하면 안 된다.

로봇 상태는 기존 좌표 보정으로 Panda 형식의 `robot_states` 9칸에 변환한다. action은 빈 탁상의 Panda가 다음 실물 자세를 20Hz로 따라가며 받는 OSC_POSE 7칸이다. 블록 배치를 가정하거나 시뮬 집기 성공을 실물 성공 대신 사용하지 않는다. 시작 자세를 맞추는 10 step은 학습 시퀀스에 넣지 않는다.


<a name="doc-mirobot-data-collection--7-개별-실행검사"></a>

### 7. 개별 실행·검사

<details>
<summary>단계별로 다시 실행할 때 사용하는 명령</summary>

HDF5만 생성:

```bash
cosmos-policy/.venv/bin/python -m docs.W9.d405.export_real_hdf5 \
  docs/W9/data/raw/layoutblue{1..10} --out docs/W9/data/hdf5/mirobot_real \
  --target blue --real-success --skip-existing
```

HDF5 구조·실제 T5 검사:

```bash
cosmos-policy/.venv/bin/python -m docs.W9.d405.check_dataset docs/W9/data/hdf5 \
  --t5 docs/W9/data/hdf5/t5_embeddings.pkl
```

T5를 새로 만들어야 할 때:

```bash
cosmos-policy/.venv/bin/python -m docs.W9.d405.make_t5 docs/W9/data/hdf5
```

T5는 공식 `google-t5/t5-11b`, Cosmos와 같은 tokenizer·padding을 사용한다. 출력은 지시문 하나당 `(1,512,1024)` bfloat16이다. 실제 문장 뒤 padding은 0으로 만든다. 기존 임베딩은 덮어쓰지 않는다.

실제 로더를 다시 검사하려면 6절 명령을 재실행한다. 회전·쿼터니언처럼 상수인 칸을 자체 min/max로 정규화하면 0으로 나누는 문제가 있어, **공식 LIBERO 체크포인트 통계**를 사용한다. 실제 데이터 범위와 모든 정규화 값의 유한성을 `loader_validation.json`에 기록한다.

</details>


<a name="doc-mirobot-data-collection--8-cosmos-학습-실행"></a>

### 8. Cosmos 학습 실행

Cosmos에는 MP4를 직접 넣지 않는다. 아래 세 입력을 `docs/W9/data/hdf5/`에 두고, 학습 실행기의 `--data-dir`에 그 폴더를 전달한다. 현재 서버에는 모두 준비돼 있다.

| 입력 | 위치 | 역할 |
| --- | --- | --- |
| 시연 HDF5 10개 | `mirobot_real/*.hdf5` | 손목 RGB, 9차원 상태, 7차원 action |
| 실제 언어 임베딩 | `t5_embeddings.pkl` | 지시문을 T5-11B로 인코딩한 값 |
| 공식 LIBERO 정규화 통계 | `dataset_statistics.json` | 사전학습 모델의 상태·action 스케일 유지 |

<SERVER_HOST> Bash에서 저장소 루트로 이동한 뒤 실행한다. `--steps 1000 --run`은 본학습을 시작하므로 GPU를 사용할 수 있을 때 실행한다.

```bash
cd ~/UROP
W9_CHECKPOINT=$(cosmos-policy/.venv/bin/python -c 'from huggingface_hub import hf_hub_download; print(hf_hub_download("nvidia/Cosmos-Policy-LIBERO-Predict2-2B", "Cosmos-Policy-LIBERO-Predict2-2B.pt", local_files_only=True))')
cosmos-policy/.venv/bin/python -m docs.W9.d405.train \
  --cosmos-repo cosmos-policy --data-dir docs/W9/data/hdf5 \
  --checkpoint "$W9_CHECKPOINT" --gpus 4 --steps 1000 --run
```

이번 손목 영상 설정은 `state_t=7`, 조건 프레임 3개, tokenizer 입력 25프레임이다. 학습 loader와 sampler 양쪽에 같은 데이터·영상 설정을 적용한다. 1000 step은 실행 예시이며 성능이 검증된 학습 횟수는 아니다. 검증 데이터를 나눌 때는 프레임이 아니라 영상 단위로 분리한다.

본학습 기본값은 GPU당 batch 1, gradient accumulation 8, learning rate `1e-5`다. `--smoke` 검증 때만 accumulation과 step 수를 각각 1로 바꾼다.

학습 로그와 체크포인트는 HDD의 `outputs/cosmos_policy/w9_mirobot/` 아래에 저장한다. 다른 경로를 쓰려면 `IMAGINAIRE_OUTPUT_ROOT` 환경변수를 지정한다.


<a name="doc-mirobot-data-collection--9-연구보고서"></a>

### 9. 연구보고서


<a name="doc-mirobot-data-collection--실물-mirobot-시연의-cosmos-policy-libero-학습-데이터-전환과-실행-검증"></a>

#### 실물 Mirobot 시연의 Cosmos Policy LIBERO 학습 데이터 전환과 실행 검증

촬영일은 2026-10-29이며, 데이터 변환과 사전학습 모델의 GPU 검증은 10-30에 완료했다. 11-01에는 저장 경로와 회귀 테스트를 다시 확인했다. 아래는 실제 수행한 작업과 산출물을 바탕으로 정리한 발표 본문이다. 그림 설명을 포함해 다음 순서로 약 20분 동안 설명할 수 있도록 구성했다.

| 발표 구간 | 주제 | 시간 |
| --- | --- | ---: |
| 0:00~1:30 | 연구 목적과 완료 기준 | 1분 30초 |
| 1:30~3:30 | 장치 구성, 촬영, 보정 | 2분 |
| 3:30~5:00 | 과제 확인과 원본 보존 | 1분 30초 |
| 5:00~8:00 | 0.05초 타임스텝 정렬 | 3분 |
| 8:00~10:30 | 좌표 변환과 행동 라벨 생성 | 2분 30초 |
| 10:30~12:30 | HDF5와 모델 입력 구성 | 2분 |
| 12:30~14:00 | 언어 임베딩과 정규화 | 1분 30초 |
| 14:00~16:00 | 오류 원인과 수정 | 2분 |
| 16:00~18:30 | 실제 학습과 독립 검증 | 2분 30초 |
| 18:30~20:00 | 결과 해석과 다음 실험 | 1분 30초 |


<a name="doc-mirobot-data-collection--91-연구-목적과-완료-기준"></a>

#### 9.1 연구 목적과 완료 기준

이번 작업의 목표는 Mirobot으로 촬영한 파란 블록 집기 시연을 Cosmos Policy의 LIBERO 학습 경로에 연결하는 것이었다. 영상과 로그를 저장했더라도 파일 형식만 바꾸는 것으로 학습 준비가 끝나지는 않았다. 영상과 로봇 상태의 시각이 다르고, Mirobot이 보고하는 좌표와 LIBERO가 사용하는 상태·action의 의미도 달랐다. 언어 지시문과 카메라 입력 수까지 맞아야 같은 시연으로 해석될 수 있었다.

따라서 완료 기준을 파일 생성에 두지 않았다. 첫째, 원본의 어느 영상과 상태가 각 타임스텝에 대응하는지 추적할 수 있어야 했다. 둘째, 만들어진 HDF5를 실제 Cosmos 로더로 읽었을 때 영상·상태·action·언어 임베딩이 올바른 형상과 유한값으로 나와야 했다. 셋째, 공식 LIBERO 사전학습 가중치를 불러온 모델이 그 배치로 순전파와 역전파를 수행하고 옵티마이저를 한 번 갱신해야 했다. 이 세 단계를 모두 확인한 상태를 이번 작업의 완료로 정했다.

실험 과제는 RGB 세 블록 가운데 파란 블록을 집어 드는 것이다. 지시문은 `pick up the blue block on the table`로 통일했다. 대소문자와 마침표 차이까지 없도록 파일명, HDF5 내부의 instruction 속성, T5 임베딩 사전의 키에 같은 문장을 사용했다.

전체 처리 흐름은 다음과 같다. 시뮬레이터는 가운데의 행동 변환에만 사용하고, 학습 영상에는 실제 D405 RGB만 사용했다.

```mermaid
flowchart LR
    A["실물 시연<br/>RGB · 로봇 로그"] --> B["20Hz 시간 정렬<br/>실제 PNG 선택 · 상태 보간"]
    B --> C["좌표 · action 변환<br/>빈 탁상 Panda"]
    C --> D["HDF5 + 실제 T5<br/>공식 정규화 통계"]
    D --> E["실제 Cosmos 로더<br/>가중치 확인 · GPU 갱신"]
```


<a name="doc-mirobot-data-collection--92-장치-구성-촬영과-보정"></a>

#### 9.2 장치 구성, 촬영과 보정

수집 장치는 Mirobot과 손목에 장착한 RealSense D405였다. USB 장치가 연결된 Windows 노트북에서 촬영과 키보드 조작을 수행했고, OASYS의 Linux 환경에서 정렬 결과를 확인하고 HDF5 변환과 학습 검증을 진행했다. 두 환경은 가상환경을 공유하지 않고 각각 설치했다. 큰 원본 파일은 Git LFS로 전달하되, 아래 발표용 그림과 미리보기는 문서와 함께 읽을 수 있는 일반 Git 파일로 별도 구성했다.

| 항목 | 이번 실험의 설정 또는 확인값 | 의미 |
| --- | --- | --- |
| 로봇 연결 | COM3, 115200 baud | `metadata.json`에 남은 촬영 당시 연결 |
| 카메라 식별 | D405, USB serial `262422272124` | COM 번호가 아닌 카메라 일련번호 |
| RGB 요청 설정 | 640×480, 30fps | 촬영 프로그램이 요청한 스트림 설정 |
| 실제 저장 속도 | 중앙값 약 10.350~11.473Hz | `frames.jsonl`의 수신 시각 차이로 계산 |
| 녹화 구간 | 초기 이동 후 F8부터 F9까지 | 시작·종료 호밍을 학습 구간에서 제외 |
| 집게 명령 | S40 열림, S60 닫힘 | 상태 추정과 action 생성의 기준 |

로봇 포트는 열 개 기록 모두 COM3였고, D405는 COM 포트를 쓰지 않는 USB 장치였다. 물리 USB 소켓 경로는 당시 기록에 없어 촬영 PC에서 `devices --check`로 로봇의 `location`과 카메라의 `physical_port`를 조회하도록 했다.

촬영 때는 초기 이동이 끝난 뒤 집게를 열고 녹화를 시작했다. 파란 블록을 집어 든 뒤 약 1초 유지하고 녹화를 종료했다. 원본 폴더에는 RGB PNG뿐 아니라 `frames.jsonl`, `robot.jsonl`, `metadata.json`, 좌표 변환 기준인 reference와 G-code, 색 보정 프로필을 함께 남겼다. MP4는 사람이 동작을 검토하는 용도다. 학습 타임스텝을 만들 때는 MP4의 재생 프레임 번호보다 개별 PNG의 실제 시각 기록을 사용했다.

색 보정에는 `classic_mini.json` 프로필을 사용했다. 원본 PNG는 바꾸지 않고 HDF5 영상을 만들 때만 보정했다. 프로필에 기록된 ColorChecker 24패치의 CIE76 평균 색차는 보정 전 12.672, 전체 패치에 맞춘 보정 후 3.596이었다. 한 패치씩 제외해 평가한 교차검증 평균은 4.143, 최대는 7.710이었다. 전체 데이터에 맞춘 값과 교차검증 값을 나눠 제시한 이유는 보정에 사용한 패치에서의 개선을 새로운 조건의 성능으로 오해하지 않기 위해서다. 이 결과가 다른 조명에서도 그대로 유지된다고 판단하지는 않았다.

집게의 시간 모델은 별도 측정 기록을 사용했다. 첫 개폐 쌍을 제외한 일곱 동작에서 이동 시간 중앙값이 1.000초였고, 관찰 범위는 약 0.93~1.07초였다. 이에 따라 열림과 닫힘 사이를 1초 동안 선형으로 이동하는 것으로 두었다. 실제 집게 폭이나 파지력을 측정한 모델은 아니며, 명령 전송 지연까지 따로 보정한 것도 아니다. 근거는 [색 보정 프로필](data/calibration/classic_mini.json)과 [집게 측정 기록](#doc-gripper-calibration)에 남아 있다.

![실제 HDF5 손목 영상 예시](images/data_collection_report/wrist_examples.png)

**그림 1.** 실제 HDF5에서 선택한 손목 RGB 예시. 영상 번호와 타임스텝을 함께 표시했다. 원본 RGB에 색 보정과 중앙 crop을 적용한 학습 관측이며, 합성 장면이나 시뮬레이터 렌더링이 아니다. 사진 몇 장만으로 열 개 시연의 성공률을 산출하지는 않았다.

[![영상1 실제 시연 미리보기](images/data_collection_report/video1_preview.gif)](images/data_collection_report/video1_review.mp4)

**동영상 1.** 영상1의 실제 PNG 수신 시각에 맞춘 원속도 미리보기. GIF는 문서 안에서 확인하고, 클릭하면 [H.264 MP4](images/data_collection_report/video1_review.mp4)를 연다. 약 16.2초의 축소 미리보기이며, 재생용 프레임 반복은 촬영 속도 개선이나 학습 데이터 증강을 뜻하지 않는다. 원본 PNG와 시각 기록은 변경하지 않았다.


<a name="doc-mirobot-data-collection--93-과제-확인과-원본-보존"></a>

#### 9.3 과제 확인과 원본 보존

초기 기록을 확인했을 때 촬영 metadata에는 목표 색이 `red`로 남아 있었다. 그러나 이번에 학습할 과제는 파란 블록 집기였다. 또 촬영마다 빨강·초록·파랑 세 블록을 모두 옮겼고, 각 영상의 블록 좌표는 기록하지 않았다. 따라서 예제에 있던 red/seed 2라는 설정을 실제 작업의 목표와 배치로 그대로 받아들일 수 없었다.

이 문제는 파일 속 문자열 하나를 바꾸는 것으로 끝나지 않았다. 기존 방식은 고정된 시뮬레이터 배치에서 로봇 궤적을 재생하고 시뮬 집기 성공 여부까지 확인하려 했다. 실제 배치가 다르다는 사실을 반영하지 않으면, 실물에서 집었더라도 시뮬 블록과 손의 위치가 맞지 않아 실패로 처리될 수 있었다. 반대로 시뮬에서 성공한다고 해서 실제 영상과 같은 장면을 검증한 것도 아니었다.

최종적으로 과제 라벨과 좌표 변환 기준을 분리했다. 실제 과제의 목표는 사용자 확인에 따라 `blue`로 정했고, 원본 metadata의 `red`는 수정하지 않았다. 파생 HDF5에는 `recorded_capture_color=red`와 `reviewed_target=blue`를 함께 남겼다. 원본에 무엇이 적혀 있었고 어떤 검토를 거쳐 학습 지시문을 정했는지 추적할 수 있게 한 것이다. 집기 성공 표시는 사용자 검토에 근거하며, 자동 영상 판정기가 성공을 확인했다고 기술하지 않았다.

reference와 G-code에 남은 시작 자세·배율·공구 정보는 로봇 좌표 대응에 사용했다. 그 안의 블록 좌표를 영상마다의 실측 배치로 사용하지는 않았다. 현재 데이터로는 로봇이 움직인 경로와 본 장면을 학습할 수 있지만, 열 개 배치의 정확한 물체 좌표를 복원했다거나 seed 2의 장면을 재현했다고 주장할 수는 없다. 이 구분을 정리한 뒤에야 시뮬레이션 실패와 데이터 변환 실패를 혼동하지 않고 처리할 수 있었다.

원본 보존은 해시로 확인했다. Windows와 Linux 사이의 CRLF/LF 차이는 텍스트 내용을 바꾼 것으로 처리하지 않도록 정규화하되, 실제 내용이 달라지면 다시 정렬하도록 했다. 선택된 PNG와 정렬 배열에도 해시를 남겼다. 기존 HDF5를 재사용할 때는 지시문·변환 설정·입력 해시가 같은지 검사하므로, 예전 출력이 있다는 이유만으로 현재 데이터의 결과로 인정하지 않는다.


<a name="doc-mirobot-data-collection--94-005초-타임스텝으로-정렬한-방법"></a>

#### 9.4 0.05초 타임스텝으로 정렬한 방법

영상과 로봇 로그는 같은 주기로 들어오지 않았다. 카메라가 요청대로 30fps를 꾸준히 저장한 것도 아니었고, 로봇 상태의 수신 간격도 일정하지 않았다. 학습에서는 이 비동기 기록을 관측과 다음 행동의 쌍으로 묶어야 했다. 그래서 두 기록이 겹치는 F8~F9 구간에 0.05초 간격의 시간 격자를 만들었다. 여기서 20Hz는 데이터를 배치한 기준 주기이며, 카메라의 실측 촬영 속도를 나타내지 않는다.

격자 시각을 `t[k] = t[0] + 0.05 × k`라고 두었다. 각 `t[k]`에 가장 가까운 실제 PNG를 하나 선택하고, 로봇 상태는 그 시각을 사이에 둔 두 측정값에서 구했다. 위치는 선형 보간하고 자세는 quaternion SLERP로 보간했다. 측정 구간 밖으로 자세를 외삽하지 않았으며, 상태 간 공백이 150ms를 넘으면 오류로 처리했다. 관측과 action을 한 행으로 만들 때는 현재 관측 `obs[k]`에 다음 자세 `pose[k+1]`를 향하는 행동 `action[k]`를 대응시켰다.

이때 action이 N개라면 목표 생성용 자세는 N+1개가 필요하다. 마지막 추가 자세는 마지막 action의 목표를 만드는 데만 쓰고, HDF5 관측에는 앞의 N개 상태만 저장했다. 집게도 같은 구분을 적용했다. 현재 상태에는 1초 이동 모델로 추정한 닫힘 정도를 넣고, action의 마지막 값에는 다음 시각에 유지할 열림·닫힘 목표를 넣었다. 현재 상태와 명령 목표를 섞으면 집게가 명령을 받는 순간 이미 끝까지 움직인 것으로 기록되는 문제가 생긴다.

![실제 시각을 이용한 타임스텝 정렬](images/data_collection_report/alignment_timeline.png)

**그림 2.** 영상1의 실제 기록 일부를 확대해 카메라 수신 시각, 50ms 격자, 상태 보간과 다음 자세 목표를 나타냈다. 서로 다른 두 격자점이 같은 PNG를 고를 수 있다. 그림에서 선을 따라가면 관측 시각과 action 목표 시각이 한 칸 어긋나야 하는 이유를 확인할 수 있다.

처음에는 가장 가까운 프레임과 격자의 차이를 40ms 이내로 제한했다. 그러나 이번 배치에서는 열 개 영상 모두 이 기준을 통과하지 못했다. 로그를 확인한 결과 실제 저장 속도 중앙값이 영상별 약 10~11Hz였고, 일부 프레임 간격은 더 길었다. 기존 영상을 더 촘촘하게 저장한 것처럼 처리하는 대신, 이번 배치만 허용 차이를 70ms로 명시해 정렬했다. 그 결과 실제 최대 차이는 54.627~67.137ms였고, 40ms를 넘는 행은 전체 4,383개 중 543개, 약 12.39%였다.

| 영상 | 타임스텝 N | 제어 구간 N×0.05초 | 카메라 Hz 중앙값 | 최대 프레임 차이 ms | PNG 중복 사용 수 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 322 | 16.10 | 10.350 | 63.557 | 157 |
| 2 | 399 | 19.95 | 11.287 | 57.930 | 177 |
| 3 | 366 | 18.30 | 11.473 | 57.811 | 160 |
| 4 | 341 | 17.05 | 11.369 | 57.736 | 149 |
| 5 | 383 | 19.15 | 11.277 | 56.761 | 169 |
| 6 | 529 | 26.45 | 10.751 | 67.137 | 249 |
| 7 | 584 | 29.20 | 11.292 | 57.517 | 258 |
| 8 | 461 | 23.05 | 11.274 | 54.627 | 203 |
| 9 | 480 | 24.00 | 11.022 | 55.478 | 219 |
| 10 | 518 | 25.90 | 11.196 | 61.921 | 230 |
| 합계 | **4,383** | **219.15** | — | — | **1,971** |

표의 제어 구간은 N개의 50ms action이 차지하는 길이다. 첫 관측부터 마지막 관측까지의 차이는 `(N−1)×0.05초`이고, F8~F9 녹화 길이와도 조금 다르다. 중복 사용 수는 `N−선택된 고유 PNG 수`로 계산했다. 전체 원본 PNG는 2,422개이고 학습 관측에 사용한 고유 PNG는 2,412개였다. 이를 4,383개 격자점에 대응시키면서 1,971번 추가로 재사용했다. 같은 이미지가 반복됐다는 사실을 지우거나 보간 영상으로 채우지는 않았다.

시간의 기준은 촬영 프로세스가 기록한 호스트 수신 시각이다. 카메라 노출 순간과 로봇 상태 측정 순간을 별도로 동기화한 것은 아니다. `camera_latency_ms=0`도 지연이 없음을 측정한 결과가 아니라 별도 보정을 적용하지 않았다는 설정이다. 따라서 이번 정렬 결과는 주어진 로그 안에서의 대응을 검증한 것으로 해석해야 한다. 더 빠른 접촉 동작을 다룬다면 촬영 처리량과 지연을 먼저 측정할 필요가 있다. 구현과 수치는 [prepare.py](d405/prepare.py)와 각 영상의 `alignment_report.json`에 남겼다.


<a name="doc-mirobot-data-collection--95-mirobot-좌표와-libero-행동-라벨의-연결"></a>

#### 9.5 Mirobot 좌표와 LIBERO 행동 라벨의 연결

Mirobot 로그의 XYZ는 mm 단위의 플랜지 위치이고 ABC는 도 단위 자세다. Cosmos의 LIBERO 경로가 사용하는 상태는 Panda 파지점 위치와 quaternion, 두 손가락 값이다. action도 절대 XYZ 좌표를 그대로 넣는 형식이 아니다. 따라서 단위를 m로 바꾸는 것만으로는 부족했고, 두 로봇 사이에 이미 정해 둔 기준점·공구 오프셋·배율·자세 대응을 함께 적용해야 했다.

| 변환 항목 | 이번 기록에서 사용한 값 또는 규칙 |
| --- | --- |
| 대응할 점 | 파지점 기준 `point=grip` |
| 기준 자세 짝 | reference의 Panda 시작 자세 ↔ Mirobot `(213.67, 0, 175.72)mm` |
| 공간 배율 | `scale=0.663` |
| 공구 오프셋 | `(15, 0, −55)mm` |
| 자세 모드 | absolute, 기존 x축 180° 프레임 대응 적용 |
| 상태 저장 순서 | 손가락 2 + 파지점 xyz(m) 3 + quaternion xyzw 4 |

이 값들은 각 촬영 폴더에 함께 보관한 G-code 머리말과 reference에서 읽었다. 내부 quaternion 계산에서 쓰는 wxyz 순서와 HDF5에 저장하는 xyzw 순서를 명시적으로 변환했고, 같은 자세를 뜻하는 `q`와 `−q`가 불필요하게 뒤집히지 않도록 기준 quaternion 쪽으로 부호를 맞췄다. 좌표와 상태를 만드는 함수는 [common/proprio.py](../../common/proprio.py)에 모았다.

손가락 두 값은 실제 Panda 관절을 측정한 값이 아니다. Mirobot 집게의 명령과 추정 이동량을 Panda 데이터에서의 의미에 맞춰 대응시켰다. 완전 열림은 좌우 `±0.0398m`, 40mm 블록을 잡은 닫힘 상태는 `±0.0191m`로 두고 그 사이를 보간했다. 단순히 닫힘을 0으로 두면 블록을 잡은 상태와 빈손으로 끝까지 닫은 상태의 의미가 달라질 수 있어 이 대응을 사용했다.

행동 라벨은 블록이 없는 탁상과 LIBERO MountedPanda를 구성해 생성했다. 카메라 렌더링과 물체 집기 판정은 끄고, 20Hz OSC_POSE 제어기가 다음 실물 변환 자세를 따라가게 했다. 현재 시뮬레이터 자세와 다음 목표 자세의 위치 차이는 0.05m, 회전 오차는 0.5rad의 action 스케일로 나눠 6개 성분을 만들었다. 여기에 열림 −1 또는 닫힘 +1을 붙여 7차원 action으로 저장했다. 범위를 넘는 경우에는 위치와 회전 각각의 방향을 유지한 채 크기를 줄였다.

중요한 점은 이 action이 실물의 `pose[k+1]−pose[k]`를 단순 복사한 값이 아니라는 것이다. 시뮬레이터의 실제 현재 자세에서 다음 변환 목표로 향하도록 계산했기 때문에 제어기의 추종 지연이 함께 반영된다. 학습 proprio는 실물 측정에서 만든 현재 상태이며, 두 경로의 차이는 `follow_error_mm_deg`로 별도 기록했다. 초기 Panda 자세를 첫 관측에 맞추는 데 사용한 10 step은 학습 시퀀스에 포함하지 않았다.

추종 오차를 확인한 결과 위치 최대값은 8.244mm, 자세 최대값은 0.479°였다. 여기서 mm는 Panda 좌표 차이에 `1000×0.663`을 곱한 Mirobot 배율 환산값이다. 열 개 영상 모두 어느 구간에서는 잠정 5mm 위치 기준을 넘었으므로, 위치 추종 기준을 통과했다고 표시하지 않았다. 반면 2° 자세 기준은 통과했다. 라벨 생성이 정상 종료됐다는 사실과 목표 궤적을 충분히 정확하게 따라갔다는 평가는 따로 남긴 셈이다.

![영상별 데이터 양과 정렬·추종 품질](images/data_collection_report/episode_quality.png)

**그림 3.** 영상별 타임스텝 수와 최대 프레임 차이, 실물 배율로 환산한 최대 추종 위치 오차. 40ms 선은 기본 정렬 기준, 70ms 선은 이번 배치에서 명시한 허용 기준, 5mm 선은 기존 잠정 추종 기준이다. 마지막 패널은 정책의 예측 오차나 실제 파지 위치 정확도가 아니다. 최종 수치는 [real_export_summary.json](data/hdf5/real_export_summary.json)을 사용했으며, 예전 고정 장면의 실패 보고서와 구분했다.


<a name="doc-mirobot-data-collection--96-hdf5-저장-구조와-cosmos의-실제-입력"></a>

#### 9.6 HDF5 저장 구조와 Cosmos의 실제 입력

한 시연을 하나의 HDF5 파일로 저장했다. 열 개 파일의 총 크기는 약 674.7MiB다. HDF5를 쓰는 이유는 영상을 짧게 잘라 저장하기 위해서가 아니라 같은 행 번호의 관측·상태·행동을 함께 읽을 수 있게 하기 위해서다. 예를 들어 k행은 `timestamps[k]`의 실제 관측과 그때 시작할 행동을 나타낸다. 파일명에도 과제를 넣어 사람이 확인하는 이름과 로더가 읽는 지시문을 맞췄다.

| HDF5 항목 | 형상 | 내용 |
| --- | --- | --- |
| `data/demo_0/obs/eye_in_hand_rgb` | `(N,256,256,3)` uint8 | 실제 D405 RGB, 색 보정·중앙 crop 후 저장 |
| `data/demo_0/obs/agentview_rgb` | 같은 데이터의 hard link | upstream의 필수 영상 키 충족용 |
| `data/demo_0/robot_states` | `(N,9)` | 현재 손가락·파지점 위치·quaternion |
| `data/demo_0/actions` | `(N,7)` | 다음 목표를 향한 OSC_POSE와 집게 명령 |
| `timestamps`, `frame_indices`, `frame_error_s` | 각각 `(N,)` | 시간, 실제 PNG 대응, 정렬 차이 |
| `follow_error_mm_deg` | `(N,2)` | 실물 배율 위치 오차와 자세 오차 |
| 속성·내장 보고서 | 문자열·수치 | 지시문, 목표 검토, 해시, 변환·품질 기록 |

이번 수집에는 외부 카메라가 없었다. 그런데 upstream 로더는 손목 영상만 사용하도록 설정해도 두 영상 키를 읽었다. 이를 맞추기 위해 `agentview_rgb`는 손목 데이터의 hard link로 두었다. 같은 영상을 두 카메라의 관측이라고 해석하지 않도록 `observation_mode=wrist_only`와 `agentview_is_wrist_alias=True`를 기록하고, 학습 dataset과 sampler 양쪽에서 `use_third_person_images=False`로 설정했다. 실제 샘플에서도 현재·미래 외부 영상의 latent index가 −1인지 확인했다.

모델에 들어가는 `(3,25,224,224)` 텐서에서 25는 연속 카메라 영상 25장을 뜻하지 않는다. 실제 로더는 아래 순서의 슬롯을 만든다. tokenizer의 첫 blank 한 장을 제외한 슬롯은 각각 네 장씩 복제하고, 최종적으로 7개 latent에 대응시킨다. proprio와 action 값은 별도 데이터로 전달돼 해당 latent 위치에 주입된다.

| latent 슬롯 | 역할 | tokenizer 입력 장수 | 조건으로 사용 |
| --- | --- | ---: | --- |
| 0 | 초기 blank | 1 | 예 |
| 1 | 현재 proprio 자리 | 4 | 예 |
| 2 | 현재 손목 영상 | 4 | 예 |
| 3 | action chunk 자리 | 4 | 아니오 |
| 4 | 미래 proprio 자리 | 4 | 아니오 |
| 5 | 미래 손목 영상 | 4 | 아니오 |
| 6 | value 자리 | 4 | 아니오 |
| 합계 | 7개 latent | **25** | **3개 조건 슬롯** |

그래서 손목 전용 설정을 `state_t=7`, 조건 프레임 수 3, tokenizer chunk duration 25로 함께 변경했다. 외부 영상이 있는 원래 구성의 9·4·33 가운데 일부만 바꾸면 슬롯 수가 맞지 않는다. HDF5의 256×256 영상은 로더에서 224×224로 전처리된다. action chunk는 16개, 즉 현재 정렬 주기 기준 0.8초의 제어 구간이며, 미래 관측은 k+16에서 가져온다. 끝부분에서 부족한 action은 마지막 값으로 padding하고 미래 관측도 마지막 행을 넘지 않게 제한한다. 모델이 사용하는 고정 `fps=16` 메타값 역시 실제 카메라 속도와는 구분했다.


<a name="doc-mirobot-data-collection--97-실제-언어-임베딩과-정규화"></a>

#### 9.7 실제 언어 임베딩과 정규화

언어 입력은 공식 `google-t5/t5-11b`로 만들었다. 실제 문장을 인코딩한 값을 `t5_embeddings.pkl`에 넣었으며, Cosmos와 같은 FastTokenizer를 사용했다. fp32 encoder 계산 결과는 모델이 사용하는 bfloat16 형태로 저장했다. 원본 T5 가중치 크기는 약 45.2GB였고, 최종 언어 임베딩 파일은 이 지시문 한 개에 대한 약 1.0MiB였다.

생성 결과는 `(1,512,1024)`였고 유효 토큰은 9개였다. 유효 영역의 nonzero 값은 9,216개였으며 나머지 토큰 위치는 0이었다. 모든 값의 유한성과 padding을 검사했고, 독립 검토에서도 같은 파일 해시를 확인했다. 단순히 pickle 파일이 존재한다는 검사로는 목표 문장이 잘못됐거나 전체가 0인 임베딩을 걸러낼 수 없으므로 문장 키·형상·값을 함께 확인했다.

정규화에서는 이번 작은 데이터만으로 min/max를 새로 구했을 때 문제가 드러났다. 촬영 중 자세가 거의 고정돼 quaternion 네 성분이 상수였기 때문이다. 일반적인 min/max 변환의 분모인 `max−min`이 0이 되면 원본 값이 정상이더라도 정규화 결과가 NaN이 될 수 있다. HDF5 구조 검사는 통과하고 학습 직전에야 오류가 드러날 수 있는 종류의 문제였다.

최종 학습에는 공식 LIBERO 체크포인트의 통계를 사용했다. 이는 상수 축의 0 나눗셈을 피하는 동시에 사전학습 모델이 기대하는 입력 스케일을 유지하려는 선택이었다. 이번 데이터 자체의 실제 범위는 따로 측정해 보고서에 남겼다. 공식 통계를 쓴다는 이유로 분포 차이가 사라지는 것은 아니므로, 열 개 영상의 모든 정규화 action과 proprio를 실제 계산해 유한값인지 확인했다. 결과는 [loader_validation.json](data/hdf5/loader_validation.json)에 기록했다.


<a name="doc-mirobot-data-collection--98-중간-오류를-수정한-과정"></a>

#### 9.8 중간 오류를 수정한 과정

작업 중 반복된 오류는 서로 다른 단계의 가정을 한꺼번에 묶은 데서 많이 생겼다. 촬영 완료, 과제 확인, 시간 정렬, 좌표 변환, 로더 호환, 가중치 로딩을 각각 검사하도록 나눈 뒤 원인을 좁힐 수 있었다. 수정 내용과 확인 방법은 다음과 같다.

| 단계·문제 | 확인한 원인 | 수정과 확인 |
| --- | --- | --- |
| 목표 지시문 불일치 | 원본에 예제의 red 설정이 남음 | 원본을 보존하고 검토 목표 blue를 파생 데이터에 기록 |
| 시뮬 집기 실패를 데이터 실패로 처리 | 실제 세 블록 배치가 고정 seed 장면과 다름 | 빈 탁상 Panda를 action 변환에만 사용, 시뮬 성공 조건 제거 |
| 40ms 프레임 정렬 실패 | 요청 30fps와 실제 PNG 저장 속도가 다름 | 실제 간격을 측정하고 이번 배치의 70ms 허용·반복 프레임 수를 명시 |
| OS 간 해시 불일치 | CRLF와 LF 줄바꿈 차이 | 텍스트 해시는 줄바꿈을 정규화하고 내용·PNG 변경은 계속 검출 |
| 언어 입력 검사 부족 | 파일·형상만으로 실제 임베딩 여부를 확정할 수 없음 | 실제 T5 생성 후 문장 키, 유한값, nonzero, padding을 함께 검사 |
| 정규화 후 NaN | 상수 quaternion 축의 자체 min/max 분모가 0 | 공식 LIBERO 통계로 실제 전체 배열 정규화 검사 |
| 체크포인트를 디렉터리로 읽음 | HF symlink를 resolve하면서 `.pt` 확장자가 사라짐 | snapshot의 `.pt` 파일명을 보존해 공식 파일 로더를 선택 |
| 학습은 되지만 사전학습 가중치 미반영 | 기존 진입점의 DCP 경로가 consolidated `.pt`를 건너뜀 | 공식 consolidated-checkpoint helper로 모델 생성 후 native trainer 실행 |
| 가중치 대조 시 이름 불일치 | activation-checkpoint wrapper가 parameter 이름에 포함됨 | 알려진 wrapper만 정규화하고 중복 이름은 오류 처리 |
| 외부 영상 슬롯·형상 불일치 | 필수 키와 실제 카메라 수를 혼동 | hard link는 호환용으로 제한하고 loader·sampler·모델 7/3/25 설정 동시 검사 |
| 학습 산출물이 시스템 디스크를 사용 | upstream 기본 경로가 `/tmp` | 기본 출력은 HDD의 `outputs/`, 기존 검증 결과도 이동하고 원래 경로 유지 |

잘못된 가중치·NaN·0 gradient·잘못된 카메라 설정은 실패해야 하는 조건으로 회귀 테스트에 넣었다. `finish_server`는 HDF5 재사용 검증부터 GPU 1회 검증까지 순서대로 수행하며, 각 단계의 로그와 JSON을 남긴다. 앞 단계가 실패하면 `ready`로 표시하지 않는다.


<a name="doc-mirobot-data-collection--99-실제-cosmos-학습과-독립-검증"></a>

#### 9.9 실제 Cosmos 학습과 독립 검증

먼저 모의 로더가 아니라 upstream의 실제 `LIBERODataset`을 호출했다. 열 개 파일에서 전체 4,383 step을 읽고 에피소드 경계와 내부를 포함한 21개 샘플을 확인했다. 배치 영상은 `(2,3,25,224,224)`, action은 `(2,16,7)`로 나왔고 실제 T5가 함께 전달됐다. 이 단계에서 호환용 외부 영상이 모델 입력으로 소비되지 않는지, 마지막 action padding에서 형상이 깨지지 않는지, 모든 정규화 상태·action이 유한값인지 검사했다.

다음으로 `nvidia/Cosmos-Policy-LIBERO-Predict2-2B`의 공식 가중치를 로딩했다. 로컬 진입점은 Cosmos의 공식 consolidated-checkpoint helper로 모델을 만든 뒤 원래 trainer의 forward, loss, backward, optimizer 흐름을 그대로 사용한다. 검증 callback은 그 과정을 관찰하고 증거를 저장하는 역할만 맡겼다. 학습 직전 학습 대상 파라미터 567개의 이름·형상을 확인하고, 입력 projection·첫 attention query projection·최종 linear의 세 tensor 값을 원본과 정확히 비교했다. 원본을 모델 dtype으로 변환한 뒤 대조하고 SHA256을 남겼으므로, 567개 tensor 전체의 값 해시를 비교했다고 확대해서 해석하지는 않았다.

그 상태에서 GPU 4개를 사용해 각 rank의 batch size 1, gradient accumulation 1, optimizer iteration 1로 실행했다. 네 rank가 각각 가중치 대조를 통과했고, 실제 순전파·역전파·옵티마이저 갱신을 끝냈다. 학습 파라미터 tensor 567개에서 nonzero gradient가 관찰됐으며 loss와 gradient는 모두 유한값이었다.

| GPU rank | 같은 iteration의 loss | 최대 할당 GiB | 최대 예약 GiB | backward / optimizer | 가중치 대조 |
| --- | ---: | ---: | ---: | --- | --- |
| 0 | 4.790888 | 7.655 | 7.979 | 1회 / 1회 | 통과 |
| 1 | 7.292550 | 7.671 | 7.994 | 1회 / 1회 | 통과 |
| 2 | 7.795186 | 7.671 | 7.994 | 1회 / 1회 | 통과 |
| 3 | 4.654483 | 7.671 | 7.994 | 1회 / 1회 | 통과 |

![4 GPU 단일 학습 갱신 검증](images/data_collection_report/training_verification.png)

**그림 4.** 동일한 한 iteration에서 rank별로 기록한 loss와 GPU 메모리. 서로 다른 rank의 값 네 개이며 시간에 따른 학습곡선이 아니다. 이 그림에서 loss 감소나 수렴 속도를 읽을 수는 없다. 할당량과 예약량은 해당 실행에서 관측한 PyTorch 메모리 값이며, 모든 학습 설정에 필요한 GPU 용량으로 일반화하지 않았다.

한 번의 실행 성공 뒤에는 별도 에이전트가 원본과 최종 산출물의 대응을 다시 확인했다. 원본 RGB 50개를 직접 보정·crop한 결과와 HDF5 관측을 비교했고, 모든 선택 PNG의 해시·시각·상태·집게 action 대응도 확인했다. 독립 검증은 T5 padding, 실제 로더 배치, 공식 가중치의 주요 tensor 해시, 네 rank의 proof 파일까지 대조했다. 최종 증거는 [학습 1회 결과](data/hdf5/training_smoke.json)와 [독립 검증 결과](data/hdf5/independent_validation.json)에 남아 있다.

마지막으로 2026-11-01에 저장 경로를 HDD로 변경한 뒤 회귀 테스트 111개와 모의 장치 기반 촬영 테스트 28개를 통과했다. 실제 Cosmos 설정을 다시 로딩해 4 GPU·손목 전용 설정과 `outputs/cosmos_policy/w9_mirobot/d405_libero_finetune` 출력 경로도 확인했다. 이때 GPU 학습을 새로 길게 수행한 것은 아니며, 앞서 완료한 실제 1회 학습 증거와 이후 설정·코드 검증을 구분해 기록했다.


<a name="doc-mirobot-data-collection--910-결과-해석과-다음-실험"></a>

#### 9.10 결과 해석과 다음 실험

최종적으로 실물 시연 열 개를 총 4,383 타임스텝, 제어 구간 합계 219.15초의 HDF5로 만들었다. 실제 언어 임베딩과 공식 정규화 통계를 연결했고, 실제 Cosmos 로더와 공식 가중치를 거쳐 네 GPU에서 한 번의 학습 갱신까지 완료했다. 이번 작업에서 확보한 결과는 영상 파일을 모델 입력으로 이어 주는 경로가 실제로 동작한다는 것이다. 단순 파일 검사보다 강한 근거이지만, 정책 성능을 검증하는 실험과는 범위가 다르다.

| 이번에 확인한 내용 | 아직 확인하지 않은 내용 |
| --- | --- |
| 원본과 타임스텝·HDF5의 대응 및 실제 로더 호환 | 촬영 당시의 정확한 블록별 좌표와 노출 시각 |
| 실제 T5, 공식 가중치의 주요 값 일치 | 충분한 본학습 뒤의 수렴과 과적합 정도 |
| 네 GPU의 유한 loss·gradient 및 optimizer 1회 | 처음 보는 배치·조명에서의 파란 블록 선택 성공률 |
| 시간 정렬·추종 오차의 정량 기록 | 실물 로봇에서 정책을 닫힌 고리로 실행한 성능 |

품질 측면에서는 세 가지가 다음 실험에 직접 영향을 준다. 실제 카메라 기록이 10~11Hz여서 20Hz 격자에서 같은 영상이 반복됐고, 수신 지연은 별도로 측정하지 않았다. 좌표 변환 후의 추종 위치 오차는 최대 8.244mm로 기존 잠정 5mm 기준을 넘었다. 또 손가락 상태는 실제 폭 측정이 아니라 명령과 이동 시간에 따른 추정이다. 따라서 데이터가 로더에 들어간다는 확인을 이 세 오차가 사라졌다는 의미로 사용하면 안 된다.

다음 단계에서는 먼저 같은 장착 상태에서 카메라 저장 처리량과 시간 지연을 측정하고, 로봇의 빠른 이동 구간에서 추종 오차가 커지는 원인을 확인할 필요가 있다. 이후 시연을 더 모아 영상 단위로 학습·검증 세트를 나누고, 보지 않은 블록 배치에서 파란 블록을 선택하고 들어 올리는 성공률을 평가해야 한다. 인접 프레임을 무작위로 나누면 거의 같은 장면이 양쪽에 들어가므로 이번 규모의 데이터에서는 특히 영상 단위 분리가 중요하다. 8절의 1000 step은 본학습 실행 예시일 뿐, 검증된 최적 횟수로 정한 값은 아니다.

보고서 그림과 동영상은 [미디어 폴더](images/data_collection_report/)의 상대 경로로 연결했다. PNG·SVG와 GIF·경량 MP4는 일반 Git 파일로 관리하며, 원본 데이터의 LFS 포인터나 로컬 절대 경로를 문서 미리보기로 사용하지 않는다. 그림을 다시 만들려면 저장소 루트에서 다음 명령을 실행한다.

```bash
cosmos-policy/.venv/bin/python tools/w9_report_figures.py
```

주요 확인 자료: [일괄 결과](data/hdf5/ready.json), [정렬·변환 집계](data/hdf5/real_export_summary.json), [실제 로더 검사](data/hdf5/loader_validation.json), [native 설정 검사](data/hdf5/training_config_validation.json), [GPU 학습 증거](data/hdf5/training_smoke.json), [독립 검증](data/hdf5/independent_validation.json). 구현은 [시간 정렬](d405/prepare.py), [행동 라벨](d405/action_labels.py), [HDF5 생성](d405/export_real_hdf5.py), [실제 T5 생성](d405/make_t5.py), [학습 진입점](../../tools/train_cosmos_libero.py)에 나눠 두었다.


<a name="doc-mirobot-data-collection--자동-녹화-종료-조건"></a>

### 자동 녹화 종료 조건

- START/F8 이후 그리퍼 Close(`M4 S60`, `--closed-s` 설정값)를 전송하고, 그 뒤 현재 명령 위치보다 높은 Z 이동 명령을 처음 전송한 시점부터 **3초 후** 녹화를 자동 종료합니다. 추가 상승이나 반복 Close는 타이머를 다시 시작하지 않습니다.
- 녹화 종료 후에도 조작 프로그램은 유지됩니다. `q`로 저장·종료하고 RESET으로 테이크를 버립니다. RESET은 타이머와 성공 여부도 초기화합니다.
- `--auto-stop-seconds` 기본 3초. 상승 명령이 없으면 Close 후 `--pickup-timeout` 기본 15초, 전체 작업은 START 후 `--episode-timeout` 기본 120초에 종료합니다.
- 종료 상태: `normal` 자동 종료, `manual` STOP/F9, `task_failed` 작업 실패, `abnormal` 로봇·통신·캡처 오류, `timeout` 시간 초과. 실패·오류·시간 초과는 정상 완료로 처리하지 않습니다. 녹화 종료는 로봇 비상 정지를 대신하지 않습니다.
- `capture_result.json`과 최종 `metadata.json`에 종료 상태·사유와 `grasp_success`, `pickup_success`, `lift_motion_complete`, `outcome_source`를 기록합니다. 로봇 상승과 실제 블록 들기 성공을 구분하며, 미확인 성공 값은 `null`입니다.
- 관찰 결과 입력: `v` 파지·들기 성공, `g` 파지 성공·들기 실패, `f` 파지·들기 실패. 자동 종료 후에도 `q` 전에 입력할 수 있습니다. 녹화 중 실패 입력 또는 Close 후 재개방은 `task_failed`로 종료합니다. 기존 `review.json` 사후 검토도 유지됩니다.

---

<a name="doc-mirobottabletop"></a>

## Mirobot Tabletop 환경 세팅


10/29
현재 연결 구성은 **D405·Mirobot USB → Windows 노트북(로컬)**, **데이터 변환용 시뮬·검사 → <SERVER_HOST> 서버**입니다. 이번 작업은 촬영·0.05초 타임스텝 정렬 후 Cosmos Policy LIBERO 학습용 HDF5·통계·실제 T5 임베딩을 준비하는 데까지이며, 모델 학습은 후속 작업입니다.

- **[로컬: Windows PowerShell] Mirobot**: 저장소 루트에서 `docs/W9/.venv/Scripts/python.exe -m serial.tools.list_ports -v`로 실제 포트를 확인하고 `--port COM3`처럼 지정합니다. COM3는 예시이며 장치 관리자와 조회 결과를 따릅니다.
- **[로컬: Windows PowerShell] D405**: RealSense SDK의 USB 장치입니다. COM 포트를 쓰지 않으며 `docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --list`로 확인합니다. 이전 메모의 D405 COM4 표기는 사용하지 않습니다.
- **[로컬 → 서버]**: 촬영·색 보정·로봇 녹화·영상 검토까지 노트북에서 끝내고 원본 폴더를 OASYS로 전송합니다.
- **[서버: <SERVER_HOST> Bash]**: 전송받은 기록으로 시뮬 추종·HDF5 변환·로더 검사·실제 T5 임베딩 준비까지 수행합니다. 서버의 카메라 0대 조회는 현재 구성에서 정상입니다.

설치·촬영·색 보정·조작·자동 번호 저장과 데이터 변환은 [통합 수집 가이드](#doc-mirobot-data-collection)를 따릅니다.

격자판 기준 0도에 Homing에서 고정, 청테이프로 mirobot 밑에 표시 완료

RGB 블록 초기 위치 설정 완료, 샤프로 초기 위치 표시 완료
-> LIBERO TABLETOP으로 XML 작성할 때 초기 환경 수정 필요

그리고 LIBERO D405 기준으로 색상 보정 행렬 써서 맞춰야 합니다.

실험실을 커튼 치고, 불 다 켜고 하시면 됩니다. d405 색상 보정은 제가 했어요!

격자 무늬 1칸당 가로 10mm, 세로 10mm


<a name="doc-mirobottabletop--좌표-기준--2026-11-02"></a>

### 좌표 기준 — 2026-11-02

전체 항목과 D405/로봇 실측 절차는 [MIROBOT_COORDINATES.md](#doc-mirobot-coordinates), 기계 판독용 정의는 [MIROBOT_COORDINATES.json](MIROBOT_COORDINATES.json)을 따른다.

초기 환경은 로봇 밑 청테이프와 모눈 종이 고정 상태로 재현합니다. **호밍 후 초기 자세**와 **블록 배치 원점**을 아래처럼 구분해 기록합니다.

| 좌표계 | 원점·축 | 단위·기록 |
| --- | --- | --- |
| Mirobot 베이스 M | 제어기가 사용하는 베이스 기준. +X 앞, +Y 로봇 기준 왼쪽, +Z 위 | `robot.jsonl`의 `cart`: 플랜지 XYZ mm, ABC 도 |
| 초기 자세 기준 H | 호밍·초기 이동 후 확인한 실제 플랜지 위치를 원점으로 두고 M과 같은 축 사용 | 위치 변위 `p_H = p_M − p_M_initial`. 새 좌표를 로봇에 명령하는 용도가 아닌 비교 기준 |
| 종이·작업 좌표 T | 종이 위쪽 경계선과 인쇄된 0 중심선의 교점. +X는 기준 초기 사진의 위쪽, +Y는 왼쪽, +Z는 종이 위 수직 방향 | 블록 **바닥면 중심** XY, cm. 모눈 한 칸 1 cm |

T는 기존 `layout1`–`layout10` 복원과 같은 원점·축입니다. 기준 사진을 남기고 종이에 O·+X·+Y를 표시해 고정합니다. 이후 손목 화면이 돌아도 종이 축은 돌아가지 않습니다. 이 정의에서는 작업 영역의 X가 음수일 수 있습니다.

기존 제어기의 초기 명령은 플랜지 `(198.67, 0, 230.72) mm`, ABC `(0,0,0)°`입니다. 이는 프로그램의 목표값이며, 매번 실제 도착값을 확인합니다. 호밍했다고 테이블 표면이나 블록 위치가 `(0,0,0)`이 되는 것은 아닙니다.

**M과 T 사이의 등록은 아직 미측정입니다.** 인쇄된 0점과 J1 중심을 같은 점으로 보거나, 사진의 픽셀을 로봇 mm로 바로 바꾸지 않습니다. 연결하려면 종이 위 서로 다른 기준점 최소 3개의 T 좌표와 같은 점의 로봇 기준 위치를 대응시켜 회전·이동을 측정하고, 별도 점으로 오차를 확인합니다. 로봇은 플랜지를 보고하므로 기존 공구 오프셋 `source.gcode`의 `; tool`과 해당 자세를 적용한 **동일한 측정점**으로 비교해야 합니다. 화면 RGB만으로 이 등록이 완료됐다고 표시하지 않습니다.


<a name="doc-mirobottabletop--앞으로-매-녹화에-남길-것"></a>

#### 앞으로 매 녹화에 남길 것

- `layout.json`: 실제 목표 색, 세 블록의 초기 바닥면 중심 T 좌표(cm), 원점·축·수동 측정 표시.
- 초기 배치 사진: 세 블록·0점·축 방향을 확인할 수 있도록 **집기 전에** 촬영. 사진이 손목 시점이면 위에서 수직 촬영한 것으로 표시하지 않습니다.
- `robot.jsonl`: 기존 시각·Cartesian·명령과 `?` 응답 원문 `raw`. 관절·PWM은 원문으로 보존하며 관절 순서를 임의로 해석하지 않습니다.
- `review.json`: 영상을 검토한 목표 색과 실물 집기 성공·실패. 명령을 보냈다는 이유로 성공 처리하지 않습니다.

이 좌표는 장면 재현·언어 준수율 평가·실물 변환 오차 확인을 위한 보조 자료입니다. HDF5의 Panda action이나 proprio를 종이 cm 좌표로 대체하지 않습니다. 기존 영상1–10의 좌표는 [복원 문서](#doc-layout-reconstruction)에 기록된 영상 추정값이며 새 실측값으로 바꾸지 않습니다.


<a name="doc-mirobottabletop--환경-세팅-사진"></a>

### 환경 세팅 사진

격자판과 초기 위치 표시:

![격자판과 초기 위치 표시](images/mirobot_tabletop_grid.png)

Mirobot과 RGB 블록 초기 배치:

![Mirobot과 RGB 블록 초기 배치](images/mirobot_tabletop_setup.png)

---

<a name="doc-why-vla"></a>

## 왜 VLA 인가 직접 짠 코드로 풀면 안 되나


> **설계** · 확인 2026-10-28 · 기준 [../plan/UROP_프로젝트_계획.md](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md)(확인 2026-09-23), [../plan/운영기준.md](../plan/%EC%9A%B4%EC%98%81%EA%B8%B0%EC%A4%80.md), UROP 신청서(2026-09-17 제출)
> 3색 블록 과제는 색 검출 + 좌표 변환 코드로도 풀린다. 그런데도 VLA 를 쓰는 이유, 직접 짠 코드가 프로젝트 안에서 맡는 역할, 아직 안 정한 것(직접 짠 버전을 기준선으로 잴지).

policy 를 쓰는 단계(W9)에 들어가면서 헷갈렸던 부분을 적어 둔다.
목표·지표·일정의 주인은 계획 문서다. 여기는 **그 계획을 이 질문에 비추어 다시 읽은 것**이다.


<a name="doc-why-vla--0-질문"></a>

### 0. 질문

과제는 빨강·파랑·초록 블록 3개가 무작위로 놓인 장면에서 지시한 색의 블록을 집는 것이다.
그렇다면 카메라 영상에서 색으로 블록을 찾고 좌표를 뽑아 그 위치로 움직이게 코딩하면 되지 않나? 왜 VLA 를 쓰나?


<a name="doc-why-vla--1-결론-먼저"></a>

### 1. 결론 먼저

1. **이 과제만 보면 직접 짠 코드가 낫다.** 학습 데이터도 GPU 도 필요 없고, 틀리면 어느 단계에서 틀렸는지 바로 보인다. 보정만 잘 되면 성공률도 VLA 보다 높을 가능성이 크다.
2. **그래도 VLA 를 쓰는 건 연구 대상이 VLA 이기 때문이다.** 목적은 블록을 잘 집는 것이 아니라, VLA 를 작은 실물 로봇에 올려 지시를 따르는지, 언제 실패하는지 보는 것이다. 블록 과제는 그걸 재기 위한 시험 장면이다 (3절).
3. **직접 짠 코드는 이미 쓰고 있다** — VLA 에게 시연을 보여 주는 쪽으로 (4절).


<a name="doc-why-vla--2-직접-짠-코드로-풀면"></a>

### 2. 직접 짠 코드로 풀면

| 단계 | 하는 일 | 필요한 것 |
|---|---|---|
| 색 검출 | 영상에서 지시한 색의 블록 영역을 찾는다 | 색 기준값 (조명이 바뀌면 다시 조정) |
| 좌표 변환 | 픽셀 → 테이블 위 좌표 | 카메라 보정 — 내부 파라미터 + 카메라 위치·방향 |
| 이동 | 그 좌표로 내려가 집고 들어 올린다 | Mirobot 직교 좌표 G-code, 블록이 돌아가 있으면 집게 회전각 |

3색 정육면체라면 모두 풀 수 있는 문제다. 같은 입력에 늘 같은 동작이 나오고, 단계마다 따로 확인할 수 있다는 점이 VLA 보다 낫다.


<a name="doc-why-vla--3-그래도-vla-를-쓰는-이유"></a>

### 3. 그래도 VLA 를 쓰는 이유

| 이유 | 근거 |
|---|---|
| **목표 자체가 VLA 파이프라인이다.** 최소 목표가 "VLA 가 실기에서 end-to-end 로 동작하는 파이프라인"이고, 교수님 지침이 "백본은 Cosmos Policy 또는 Phi", "정확도가 낮아도 어느 정도 돌아가는지 확인"이다 | [계획 1절](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md#1-프로젝트-정의) |
| **3색 블록은 지시문이 정답을 바꾸는 가장 단순한 과제다.** 그래서 지시한 색으로 손을 뻗은 비율(언어 준수율)을 무작위 33% 와 비교해 잴 수 있다. 세 색을 항상 같이 놓는 것도 이 측정 때문이다 | [계획 1절 언어 준수율](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md#최소-목표의-핵심-지표-언어-준수율), [5절 distractor](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md#핵심-원칙-distractor-항상-배치) |
| **실패 감지(권장 목표)는 학습된 정책이 있어야 성립한다.** 신호가 "같은 상황에서 여러 번 뽑은 action 이 얼마나 엇갈리나"와 "모델이 예측한 다음 장면이 실제와 얼마나 다른가"다. 직접 짠 코드에는 이런 불확실성이 없고, 실패해도 원인이 색 검출·보정·이동 중 하나로 바로 추적된다. 미리 감지한다는 질문 자체가 서지 않는다 | [계획 7절 감지 신호 후보](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md#감지-신호-후보) |


<a name="doc-why-vla--4-직접-짠-코드는-이미-쓰고-있다"></a>

### 4. 직접 짠 코드는 이미 쓰고 있다

- **실물 데이터 수집** — 지그로 블록 좌표를 정해 두고, 궤적을 코드로 만들어 재생하며 기록한다 ([계획 6절](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md#채택-스크립트-궤적-생성)).
- **시뮬 pick up** — W6 [`pickup.py`](../W6/rgb_blocks/pickup.py) 는 시뮬레이터가 아는 블록 좌표로 움직인다. 카메라 영상은 화면 표시에만 쓰인다 ([PICKUP.md](../W6/README.md#doc-rgb-blocks-pickup)).

둘 다 카메라로 블록을 찾지 않는다는 점만 빼면 2절의 코드와 같다.
직접 짠 코드는 **답(블록 좌표)을 아는 선생**이고, VLA 는 그 시연을 보고 **영상과 지시문만으로** 같은 일을 하도록 배우는 학생이다.


<a name="doc-why-vla--5-vla-가-직접-짠-코드보다-나은-상황"></a>

### 5. VLA 가 직접 짠 코드보다 나은 상황

| 상황 | 직접 짠 코드 | VLA |
|---|---|---|
| 지시문 표현이 바뀜 ("하늘색 블록", "왼쪽 거", 영어) | 표현마다 규칙 추가 | 학습한 표현과 비슷하면 따라갈 수도 있음 |
| 조명·그림자·비슷한 색 | 색 기준값이 안 맞게 됨 → 다시 조정 | 학습 데이터에 그런 변화가 있으면 견딤 |
| 물체·과제가 늘어남 | 과제마다 새로 작성 | 같은 모델에 데이터 추가 |
| 중간에 블록이 밀리거나 놓침 | 그 경우를 코드로 따로 처리 | action 묶음마다 영상을 다시 보고 다음 동작을 정함 (cosmos-policy LIBERO 설정은 16 step 마다) |

**우리 범위(3색 정육면체, 시연 150개)에서는 이 장점이 거의 드러나지 않는다.**
직접 건드리는 건 평가에 넣는 "학습에 쓰지 않은 배치"와 "학습에 없던 지시문 10개" 정도이고 ([계획 11절](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md#11-안전-및-운영)), 그것도 될지는 실험으로 확인할 대상이다.

그래서 이 프로젝트가 주장할 수 있는 것은 "VLA 가 직접 짠 코드보다 낫다"가 아니라 **"작은 실물 로봇에서도 VLA 가 지시를 따르는가, 실패를 미리 알 수 있는가"**다.


<a name="doc-why-vla--6-미결--직접-짠-버전을-기준선으로-잴지"></a>

### 6. 미결 — 직접 짠 버전을 기준선으로 잴지

**아직 정하지 않았다.** 계획 범위가 바뀌는 문제라 멘토·교수님과 상의해 정한다.

- **제안** — 같은 평가 배치에서 2절의 "색 검출 + 좌표 변환 스크립트" 성공률을 VLA 와 같이 잰다. 발표에서 0절 질문이 그대로 나올 가능성이 높고, 이 숫자가 있으면 VLA 결과가 어느 수준인지 바로 보인다.
- **ACT 베이스라인과 역할이 다르다** — ACT 는 같은 데이터로 학습한 정책끼리 비교해 "데이터 문제냐 모델 문제냐"를 가르는 진단 도구다 ([운영기준](../plan/%EC%9A%B4%EC%98%81%EA%B8%B0%EC%A4%80.md#act-베이스라인--진단-도구)). 직접 짠 기준선은 "이 과제 자체가 얼마나 쉬운가"에 답한다.
- **비용** — 고정 카메라 보정과 색 검출 코드. 보정 결과(카메라 위치·높이·하향각)는 신청서 기대효과 1 에서 남기기로 한 값과 같아 작업이 겹친다.
- **덤** — 색 검출이 안정적이면 지그 없이 블록을 아무 데나 놓고도 시연을 자동으로 모을 수 있다. 배치가 다양해지는 대신, 검출이 틀리면 잘못된 시연이 섞일 위험이 생긴다.
