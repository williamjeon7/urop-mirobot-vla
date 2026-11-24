# W5 정책 출발점과 LIBERO 작업 환경

[주차별 문서](../README.md#주차별-문서), [프로젝트 요약](../PROJECT_SUMMARY.md)

출발 정책을 선택하고, Mirobot과 비교할 LIBERO 탁상 작업과 카메라를 구성했다.

## 목차

- [W5 작업 목록](#doc-checklist)
- [action 의미 action 번역이냐 action 재학습이냐](#doc-action-meaning)
- [출발 가중치 LIBERO policy 냐 video model 이냐](#doc-checkpoint)
- [D405와 LIBERO의 RGB 영상 차이와 보정](#doc-d405-libero-camera)
- [SO-ARM101 + LeRobot 영상 핵심 정리와 연구 생각](#doc-lerobot)
- [1\. LIBERO BDDL 새로운 task를 작업명세서로 작성했을 때 시뮬레이션에서 돌아가는 지 검증](#doc-newtaskbddl)
- [파이프라인 policy 에서 Mirobot 까지](#doc-pipeline)
- [좌표 맞추기 Mirobot 홈은 그대로 두고 Panda 를 맞춘다](#doc-table-alignment)
- [Custom Task 실행 파일](#doc-custom-task-validation-readme)

---

<a name="doc-checklist"></a>

## W5 작업 목록


> **절차** · 확인 2026-09-29 · **갱신 2026-10-05** · 기준 `cosmos-policy@18a2acc`, `RosForMirobot-master@8a60a4c`, 9/28 보고
> 9/28 보고에서 정한 이번 주 계획 — pretrained model 의 action 의미를 Mirobot 에 어떻게 맞출지 먼저 정하고, 그 결과로 LIBERO 환경 구성 두 방향(9/21 action plan 2·3번)을 조사·비교한다. `→` 뒤 빈칸은 **미리 채우지 않는다**.

계획 원문은 [../meetings/2026-09-28/Seokhwan action plan.md](../meetings/2026-09-28/Seokhwan%20action%20plan.md), 2·3번 원문은 [../meetings/2026-09-21.md](../meetings/2026-09-21.md) 에 있다.
W4 에서 넘어온 것은 [../W4/CHECKLIST.md](../W4/README.md#doc-checklist) 9절이 목록이고, **진행은 여기 7절에 적는다.**


<a name="doc-checklist--0-이번-주-목표"></a>

### 0. 이번 주 목표

**Cosmos Policy 를 Mirobot 에 쓸 때 action 을 어떻게 다룰지 정하고, 그 위에서 LIBERO 환경을 어떻게 구성할지 판단을 낸다.**

| | 할 일 | 무엇이 필요한가 |
|---|---|---|
| ① | **action 의미를 어떻게 맞추나** — 실행 단계에서 환산 vs fine-tuning 에서 새로 학습 | 코드·논문 확인은 9/29 에 해 뒀다 (2-2). **출발점 후보가 하나 더 있다**는 것이 드러났다 (2-3) |
| ② | **Mirobot 에 맞춰 LIBERO 환경을 새로 만들기** (2번) | 조사. 재료(URDF)는 있고, 빈 곳이 드러났다 (4-1) |
| ③ | **LIBERO 환경을 골라 Mirobot 을 맞추기** (3번) | 조사. 후보 장면은 좁혀진다 (5-1) |
| ④ | **②·③ 비교와 판단** | ①②③ 결과. 다음 미팅에 가져간다 |

**① 이 선결이다.** ① 의 답에 따라 ②·③ 을 비교하는 기준이 바뀐다 (1절).

**①~④ 에는 실물이 필요 없다.** 로봇 쪽 일은 7절에 모여 있다 — 기록 옮기기, `L` 재측정, 실물 Hz 재기(7-2).
계획서 로드맵의 W5(파일럿 10 에피소드)와는 다르다 — 방향은 미팅이 정한다 ([../README.md](../README.md)).


<a name="doc-checklist--지금-상태-105"></a>

#### 지금 상태 (10/5)

| | 어디까지 | 다음 |
|---|---|---|
| ① | **action 번역으로 정했다 (9/30).** **서버에서 policy 와 번역기가 각각 돈다 (10/1)** — policy LIBERO-Spatial 10/10, 번역기 action 1157개 → G0 1157줄 경고 0. **정책 action 도 번역기를 지난다** — 1:1 로는 Mirobot 을 넘는다 (10/1). **좌표 맞추기를 바꿨다 (10/5)** — 짝 X 120 후보는 실물에서 시작 자세가 거부됐고, 이제 **Mirobot 은 홈에서 시작하고 시뮬 Panda 를 거기에 맞춘다.** 배율은 세로 정렬 `s = (230.72 − Zt) / 264.1` 하나로 정해진다. **`Zt` 를 쟀다 (10/5) — 연 상태 55.715mm → s = 0.663**, 세로 하한은 닫은 상태 60.713mm + 여유 → **플랜지 Z 66~71mm**. 진행은 [PIPELINE.md](#doc-pipeline), 좌표 맞추기는 [TABLE_ALIGNMENT.md](#doc-table-alignment) | 코드 — ~~Z 하한~~ **넣었다 (10/5, 66 막기 · 71 경고, `run_gcode`)**, 짝·배율(홈, 0.663), 번역기를 빈 탁상 + 고정 시작 자세로 (시작 높이가 에피소드마다 달라 세로가 어긋난다 — TABLE_ALIGNMENT 10절). 작업대 높이에서 안쪽 한계 확인 (실물). 계획서 6절 문구 |
| ②③④ | **③ 은 접고 ② 를 구체화한다 (10/5)** — LIBERO 과제는 물건이 많아 실물을 거기에 맞출 수 없다(5절). 첫 과제는 **색 블록 3개 · 손 뻗기만 · 장면은 실물 배치 기준용** (4-3) | 4-3 — `Zt` 로 배율이 정해지면 D(블록 자리) 확정, B·C·G 는 서버에서 |
| 교수님 회신 | **파지점 기준으로 전환 끝 — 서버에서도 확인 (10/1, 7절)** | `L` 재측정 (실물) — **세로 정렬에는 필요 없다** (수직 자세에서 식에서 빠진다) |
| 서버 작업 | **7-1 의 서버 항목 대부분 끝 (10/1)** — 남은 것은 ②③ 조사와 기록이 와야 하는 것 | 7-1 |


<a name="doc-checklist--한-줄-요약--끝나면-채운다"></a>

#### 한 줄 요약 — 끝나면 채운다

| | 한 줄 |
|---|---|
| ① | **LIBERO policy 에서 출발해 action 번역 — Panda 의 action 뜻을 유지하고 실행 때 번역기로 Mirobot 에 옮긴다.** Mirobot 시뮬 모델은 만들지 않는다. 번역기는 서버의 시뮬 Panda(robosuite) — **연결 코드 `tools/action_to_gcode.py` 가 돈다 (10/1).** 좌표는 **Mirobot 홈 고정 · 시뮬 Panda 를 맞춘다 · 배율은 세로 정렬로** (10/5) |
| ② | **LIBERO 탁상에서 물건을 빼고 우리 물건(색 블록 3개)만 둔다 — 시뮬을 실물에 맞춘다.** 첫 과제는 손 뻗기만, 장면은 실물 배치 기준용. 크기·자리는 배율 0.663 으로 옮긴다 (4-3) |
| ③ | **접었다 (10/5)** — LIBERO 과제 물건을 실물로 맞춰 구할 수 없고, 실물이 안 맞으면 어느 용도로도 약하다 (5절) |
| ④ | **비교 대신 ② 구체화** — "③ 은 실물을 맞출 수 없어 접고, ② 를 LIBERO 탁상 + 우리 물건으로 만든다" (6절) |


<a name="doc-checklist--1-순서"></a>

### 1. 순서

```
① action 의미 ── 이미 아는 것(W3) + 코드·논문 → 출발점 → action 번역 / action 재학습 → 정한다
                 ▼
   공통 ──────── LIBERO 환경을 무엇에 쓰나 (3절)
                 ▼
② 새로 만들기 ─┐
③ 골라 맞추기 ─┘  같은 항목으로 나란히 조사
                 ▼
④ 비교와 판단 ── 표 한 장 + 판단 → 다음 미팅
```

**왜 ① 이 먼저인가** — action 번역으로 가면 정책은 Panda 식 action 을 계속 내므로 시뮬에서는 **Panda 가 기준**으로 남는다.
action 재학습으로 가면 action 의 의미를 Mirobot 이 정하므로, 시뮬에 Mirobot 을 세운다면 **실물처럼 위치 제어**로 움직여야 한다.
어느 쪽이냐에 따라 ②·③ 에서 만들어야 할 것이 달라진다.

---


<a name="doc-checklist--2-①-action-의미를-어떻게-맞추나"></a>

### 2. ① action 의미를 어떻게 맞추나

> "Cartesian 7차원이라는 action 형식은 그대로 쓸 수 있지만, 같은 값이 두 로봇에서 다르게 움직이기 때문에 …
> 그 값의 의미를 어떻게 맞출지 정해야 합니다." — 9/28 보고

**왜 하나** — 계획서는 `Cosmos-Policy-LIBERO-Predict2-2B` 에서 fine-tuning 한다고 전제했다 (6절). 근거는 "데모 150개로는 처음부터 못 배운다" 와 "사전학습 헤드를 그대로 쓴다" 였다.
그런데 이 모델이 배운 action 은 Panda 제어기 기준이라 Mirobot 과 의미가 다르다. 그래서 **pretrained model 을 쓰는 것이 우리 프로젝트에 맞는지, 쓴다면 무엇을 가져가는지**를 먼저 확인한다.
이 답에 따라 action 표현(계획서 6절)·학습 비용(4절)·환경 구성(②③)이 바뀐다.

[../W3/CHECKLIST.md](../W3/README.md#doc-checklist) 10절 첫째 질문(9/17)이 이것이다. 그때 후보는 셋(스케일 조정 / 제어 주기 / 재학습)이었고,
9/28 보고에서 둘로 좁혔다.


<a name="doc-checklist--2-1-이미-아는-것--같은-action-다른-움직임-w3"></a>

#### 2-1. 이미 아는 것 — 같은 action, 다른 움직임 (W3)

| action `Δx = 0.5` (목표를 25mm 앞에 잡는다) | 결과 | 근거 |
|---|---|---|
| Panda — 같은 값을 계속 준다 | 스텝당 **약 6.5mm** 로 계속 간다 (26%) | [LIBERO_AXES.md](../W3/README.md#doc-libero-axes) 2절 |
| Panda — 한 번만 주고 그다음은 0 | **5.9mm 에서 선다** | [CONTROL.md](../W3/README.md#doc-control) 3절 ① |
| Mirobot — `G0` 로 `현재 + 25mm` | **25mm 를 다 가서 선다** | [CONTROL.md](../W3/README.md#doc-control) 1절 |

**26% 는 상수가 아니다.** 같은 값을 계속 줄 때의 정상 상태 비율이고, Panda 의 한 스텝 이동은 **지금 속도**에 달려 있다
(spring-damper — `kp = 150`, `kd ≈ 24.5`, 한 스텝 0.05초). 9/28 보고의 "한 스텝에 약 26%" 는 이것을 줄인 말이다.
→ action 번역이 **곱하기 하나로는 끝나지 않는다**는 뜻이다.


<a name="doc-checklist--2-2-코드논문으로-확인한-것-929"></a>

#### 2-2. 코드·논문으로 확인한 것 (9/29)

경로는 `cosmos-policy/cosmos_policy/` 기준이다.

| | 내용 | 근거 |
|---|---|---|
| chunk | LIBERO 는 action 16개를 한 번에 내고, **16개를 전부 실행한 뒤** 다시 추론한다. 그 사이는 open-loop | `constants.py:28`, `experiments/robot/libero/run_libero_eval.py:215-216` |
| 정규화 | 학습 데이터의 차원별 min/max 로 `[-1, 1]` 에 맞춰 학습하고, 추론 때 `libero_dataset_statistics.json` 으로 되돌린다 | `datasets/dataset_utils.py:179`, `run_libero_eval.py:210-212` |
| **action head 가 없다** | action chunk 를 펼쳐 latent frame 하나에 반복해 채우고(latent injection), 생성된 latent 에서 평균으로 읽어 낸다. 논문도 "no architectural changes" | `models/policy_text2world_model.py:45`, `experiments/robot/cosmos_utils.py:557`, 논문 4.1절 |
| **출발점** | LIBERO·RoboCasa·ALOHA checkpoint 는 **모두 video model `Cosmos-Predict2-2B-Video2World`** 에서 각각 fine-tuning 했다. 한 로봇의 policy 에서 다른 로봇으로 옮긴 경우는 설정에도 논문에도 없다 | `config/experiment/cosmos_policy_experiment_configs.py:62,148,228,305` |
| 실물 선례 — ALOHA | proprio·action 모두 관절 14차원, chunk 50 (25Hz), 데모 185개, video model 에서 출발 | 논문 5.1절 |
| video model 의 몫 | 처음부터 학습하면 LIBERO 평균 −3.9점, ALOHA `fold shirt` −18.7점. 동작도 튄다 | 논문 5.2절 |


<a name="doc-checklist--2-3-어떤-가중치에서-fine-tuning-을-시작하나--출발점이-둘이다"></a>

#### 2-3. 어떤 가중치에서 fine-tuning 을 시작하나 — 출발점이 둘이다

fine-tuning 은 이미 학습된 가중치를 초기값으로 두고 우리 데이터로 이어서 학습하는 것이다. 그 초기값("pretrained model")의
후보가 **둘**이다. 9/28 보고는 첫째만 가정했다.
**두 가중치의 정체·비교·판단 근거는 [CHECKPOINT.md](#doc-checkpoint)** 에 있다. 여기는 작업과 결론만 둔다.

| 출발점 (초기 가중치) | action 을 | 선례 | 맞출 것 |
|---|---|---|---|
| `Cosmos-Policy-LIBERO-Predict2-2B` — 영상 + Panda 조작을 배웠다 | Panda OSC 변화량으로 **배웠다** | Cosmos 안에는 없다. VLA 전반에는 있다 (OpenVLA → ALOHA, 아래) | action 의미 — action 번역 또는 재학습 |
| `Cosmos-Predict2-2B-Video2World` — 영상만 배웠다 | **배운 적 없다** | 논문의 세 checkpoint 전부 (실물 ALOHA 포함) | 없다 — Mirobot 데이터가 정한다. 대신 LIBERO 에서 배운 조작을 못 쓴다 |

- [x] **두 출발점에서 얻는 것과 잃는 것** — LIBERO policy 에서 출발하면 탁상 조작, 같은 카메라 구성(3인칭 + 손목), 7차원을 이미 안다.
  대신 Panda 의 의미를 맞추거나 덮어써야 한다
  → **LIBERO policy 에서 출발하고, video model 은 대안으로 둔다 (9/30).**
  - **얻는 것** — latent 배열이 우리와 같다. LIBERO 설정은 proprio · wrist · primary(3인칭 1대) · action · future ×3 · value 의
    9칸이고(`config/experiment/cosmos_policy_experiment_configs.py:116`), 우리도 고정 카메라 1 + 손목 1 이다. ALOHA·RoboCasa 는 카메라 3대라 11칸이다.
    탁상 조작 영상과 7차원도 이미 안다
  - **잃는 것** — action·proprio 의 의미가 Panda 기준이다. action 번역이면 유지하고, action 재학습이면 덮어쓴다
  - **학습 비용** — 가까운 데서 출발하니 적게 들 것으로 **예상**한다. 확인은 계획서의 W3 게이트(학습 소요 역산)가 필요한데 HF 401 에 막혀 있다 (7절)
- [x] **다른 로봇의 policy 에서 fine-tuning 한 선례** — Cosmos 밖(OpenVLA·π0 계열)에서 action 공간이 다른 로봇으로 옮길 때 무엇을 했나
  → **있다 — OpenVLA-OFT (Cosmos Policy 코드의 뿌리, `constants.py` 머리말).** OpenVLA 는 단일 팔 · 3인칭 카메라 1대 · proprio 없음 · 3~10Hz ·
  상대 end-effector action 으로 사전학습됐는데, 이를 ALOHA(양팔 · 절대 관절각 14차원 · 25Hz)로 태스크당 20~300 데모로 fine-tuning 해
  처음부터 학습한 ACT · Diffusion Policy 보다 높았다 ([arXiv 2502.19645](https://arxiv.org/abs/2502.19645)).
  **action 의미를 덮어써도 사전학습 이득이 남을 수 있다는 근거**라 action 재학습과 LIBERO 출발이 함께 갈 수 있다.
  Cosmos Policy 공식 문서에는 새 로봇을 어느 checkpoint 에서 시작하라는 안내가 없다
  - 그래서 ① 의 질문은 "어디서 출발하나" 가 아니라 **"LIBERO policy 에서 출발하되 action 번역·재학습 중 무엇으로 가나"** 가 된다


<a name="doc-checklist--2-4-action-번역-가--실행-단계에서-환산-panda-의-의미를-유지한다"></a>

#### 2-4. action 번역 (가) — 실행 단계에서 환산, Panda 의 의미를 유지한다

정책은 Panda 식 변화량을 그대로 내고, **실행할 때** Mirobot 절대 좌표로 바꾼다.
**설명과 비교는 [ACTION_MEANING.md](#doc-action-meaning) 1절** — 여기는 작업만 둔다.
**뒷부분은 이미 있다** — Panda 가 실제로 간 자세를 Mirobot 절대 좌표로 보내는 **좌표 변환**(`common/workspace.py`·`rotation.py`)이다.
남는 것은 "이 action 을 받으면 Panda 가 얼마나 가나" 를 구하는 **번역기**다 — 서버의 시뮬 Panda 로 한다 (9/30, 아래).

```
정책 action ──▶ 번역기: Panda 가 갈 자세 ──▶ 좌표 변환 ──▶ Mirobot G0 (절대)
                (서버의 시뮬 Panda — robosuite OSC)
```

- [x] **Panda 의 반응을 무엇으로 구하나** — 시뮬 Panda 를 옆에서 돌리기 / 가상 spring-damper(`kp`·`kd`·0.05초)로 계산하기
  / Mirage 처럼 데이터로 맞춘 모형
  → **서버의 시뮬 Panda(robosuite) 로 정함 (9/30).** 떼어 쓸 번역기 라이브러리는 없었고, Mirage 공개 코드도 실제로는
  robosuite 안의 Franka 를 옆에서 돌려 그 손 자세를 넘긴다. robosuite 1.4.0 OSC 는 LIBERO 학습 때와 같은 진짜 Panda 반응이라 근사가 없고,
  policy 추론과 같은 서버에서 돌리니 로봇 노트북에는 robosuite 가 필요 없다. 가상 spring-damper 는 대안·검산용 —
  [ACTION_MEANING.md](#doc-action-meaning) 1-9
  - 번역기는 16개를 **순서대로** 돌리며 속도를 다음 action 과 다음 chunk 로 넘긴다 — 시뮬 Panda 가 스스로 들고 있다.
    Mirobot 에서 속도를 잴 필요는 없다 (Mirobot 은 속도를 재지 못한다 — `?` 는 펄스 카운터의 계산값)
- [x] **연결 코드** — action 을 시뮬 Panda 에 넣고 손 자세를 읽어 좌표 변환으로 넘긴다. `tools/libero_follow.py` 와 비슷한 틀이다 (서버)
  - 시뮬 Panda 와 실물 Mirobot 이 어긋나면(클램핑·도달 실패) 다음 chunk 전에 시뮬 Panda 를 Mirobot 의 실제 자세로 다시 데려다 놓는다
  → **`tools/action_to_gcode.py` (10/1).** 환경은 `libero_follow` 와 같고, 변환은 `libero_to_mirobot_gcode` 와 같은 함수(`libero_to_mirobot_flange_mm`)를 쓴다.
  입력은 세 형식 — jsonl · eval HDF5(`--data_collection True`) · eval 화면 출력. G-code 머리말에 `; point grip`, 줄마다 `; c<chunk>s<step>`.
  `--every N` 으로 솎는다. **같은 action 을 다시 넣으면 기록된 자세와 차이 0.000mm** — 시뮬이 결정론적이다.
  - [ ] **chunk 사이 다시 맞추기는 아직 없다 — 지금은 열린 고리다.** 무엇으로 맞출지부터 정해야 한다(`?` 는 측정이 아니다) → [PIPELINE.md](#doc-pipeline) 4-2
- [x] **끝까지 도는지 확인 (서버, 7-1)** — `data/follow/*.jsonl` 에 기록된 action 열을 시뮬 Panda 에 넣고, 읽은 자세를 좌표 변환해
  Mirobot 명령이 범위 안에 나오는지 `--dry-run` 으로 본다
  → **돈다 (10/1).** 9/28 A 궤적 추종 기록의 action **1157개 → G0 1157줄** (`trajectories/2026_10_01-translated-mirobot-origin-x4.gcode`).
  수평 최대 **250.9mm**(경고선 280), 각도 최대 **25.1°**(30), Z 최저 173.0mm. **`--dry-run` 경고 없음**
  - **다만 이 action 은 정책 출력이 아니다** — 추종 루프가 만든 얌전한 action 이라 **배관 확인**이다. 정책 action 은 위치 성분이
    ±0.95 까지 간다(PIPELINE 3-4). **정책 action 으로 다시 — 같은 장면·초기 상태로 돌려야 한다** → [PIPELINE.md](#doc-pipeline) 4-1
  - (대안을 쓸 때만) 가상 spring-damper 가 같은 action 에서 시뮬 Panda 와 얼마나 맞는지 — 단순한 경우(두 스텝 6.7mm, 20스텝 115mm,
    한 번 주면 5.9mm 에서 선다)는 로컬에서, 실제 궤적은 서버에서. 판단은 16스텝(chunk 하나) 끝의 차이
  → **하지 않았다 (10/1)** — 시뮬 Panda 번역기가 서버에서 돌므로 대안이 필요 없다. 로봇 노트북 단독으로 돌려야 할 일이 생기면 그때
- [x] **정책 action 을 정책이 돈 장면에서 번역하기 (10/1)** — `action_to_gcode` 에 `--suite` · `--task-id` · `--init-state` · `--episode`
  → **10개 중 8개가 eval 과 같은 결과로 재현** (과제 성공이 마지막 action 에서 처음 뜬다). 어긋난 2개는 eval 화면 출력이
  소수 셋째 자리로 반올림돼 있어서다 — 정확한 재현은 `--data_collection True` HDF5 로. **1:1 로 옮기면 10개 전부 수평 494~567mm 로 넘친다**
  → [PIPELINE.md](#doc-pipeline) 4-1
- [x] **크기 맞추기 — 짝과 배율 (10/1)** — 넘치는 양은 도달 거리 비(0.37)가 아니라 **홈에서 바깥으로 남은 여유(81mm)** 가 정한다.
  짝을 홈에 두면 배율 0.23 이 필요하다
  → **후보를 정했다 — 짝 X 120(파지점), 배율 0.44.** 10개 모두 수평 경고 0. **기본값은 아직 홈** — 실물 확인 뒤 올린다.
  선례(Mirage · 원격 조작 · VLA 정규화)와 고르는 기준표는 [PIPELINE.md](#doc-pipeline) 4-4.
  짝·배율은 G-code 머리말 `; pair …` 에 적히고 읽는 도구가 따른다 (`--mapping candidate`)
  - **각도는 배율로 안 준다** — 태스크 4·5 가 40° · 38° 그대로다. 이 두 태스크의 손목 자세는 따로 다뤄야 한다
  - **→ 이 후보는 내려놓았다 (10/5)** — 시작 자세 `G0 X123.15 Y0.01 Z230.63 …` 가 실물에서 `Error,A102,Soft limit:Y`(어깨 J2)로 거부됐다
    (9/16 도 홈 높이에서 X 138.67 통과 · 128.67 거부). 또 기준표에 **세로 조건이 없었다.**
    **새 방식 — Mirobot 은 홈에서 시작하고 시뮬 Panda 의 시작 자세를 거기에 맞춘다.** 가로 도달 범위는 배율이 아니라 장면 설계(블록을 Mirobot 이
    닿는 곳에)가 맞추고, **배율은 세로 정렬 하나로 정해진다** — `s = (230.72 − Zt) / 264.1mm`. 근거·식·표는 [TABLE_ALIGNMENT.md](#doc-table-alignment)
    - 세로는 **"닿는 점" 끼리** — Panda 집게가 빈 탁상에 닿는 파지점은 **탁상 위 9.20mm** (10/5 시뮬 측정, `tools/panda_touch_table.py`).
      수직 자세에서는 Mirobot `L` 이 식에서 빠진다
    - 10/1 의 측정("LIBERO 정책을 그대로 옮기면 넘친다")은 그대로 맞다 — 오히려 "우리 과제로 fine-tuning 해서 쓴다" 의 근거다
- [ ] **번역기를 빈 탁상 장면으로 (10/5)** — 지금 번역기는 LIBERO 과제 장면(KITCHEN_SCENE1, libero_spatial)에서 돈다.
  실제 운용에서는 실물에 없는 시뮬 물체에 Panda 가 부딪혀 궤적이 틀어질 수 있다. 동료분 5장의 "책상과 Panda 만" 장면으로 옮긴다.
  **같이 — 시뮬 Panda 를 정해진 시작 자세(LIBERO 기본, 노이즈 없음)로 세운다** (새 좌표 맞추기, TABLE_ALIGNMENT 2절).
  장면은 `tools/panda_touch_table.py` 의 빈 탁상과 같다
  (재현 검산처럼 정책이 돈 장면이 필요할 때만 과제 장면을 쓴다)
  →
- [x] **fine-tuning 도 한다면 학습 라벨도 Panda 식이어야 한다** — Mirobot 데모를 "Panda 가 이 궤적을 따라가려면 받았을 action" 으로 바꾼다.
  그 도구도 있다 — `tools/libero_follow.py` 가 Mirobot 궤적을 Panda 로 따라가며 스텝마다 action 을 남긴다.
  **단 시간축이 안 맞는다** — 도착을 확인하고 넘어가는 방식이라 스텝 수가 Mirobot 기록과 다르다
  → **정함 (9/30) — 시뮬 Panda 로 따라가게 해서 라벨을 만든다. 따라가는 방식은 "시간이 되면 다음으로"** —
  Mirobot 기록을 0.05초 격자에 맞추고 스텝 k 의 목표를 "k × 0.05초 시점의 Mirobot 자세" 로 둔다. 그래야 스텝 k 의 action 이
  같은 시점의 카메라 그림과 짝지어진다. 근거와 그림은 [ACTION_MEANING.md](#doc-action-meaning) 1-4
  - [ ] `libero_follow` 에 **시간 기준 모드** 를 넣는다 — 지금은 도착 기준뿐이다 (코드, action 번역으로 정해지면)
- [x] **주기 — action 번역에서는 0.05초가 고정이다**
  → **정리 (9/30).** LIBERO policy 가 "action 하나 = 0.05초" 로 배웠으므로 라벨도 0.05초 간격이다.
  **LIBERO 쪽 주기를 Mirobot 에 맞추면 action 뜻이 바뀌어 action 재학습이 된다.** 실행 때 Mirobot 이 20Hz 를 못 따라가면
  번역기는 20Hz 로 계산하고 Mirobot 에는 두 번에 한 번만 보낸다. 수집 쪽 조건은 7절 "수집(W6) 전에"
- [ ] **chunk 16개가 open-loop 로 실행된다** (2-2) — 환산 오차가 chunk 안에서 쌓이는지
  →
- [ ] **입력도 Panda 형식이어야 한다** — proprio(파지점·쿼터니언·손가락 2칸)를 Mirobot 값에서 만들어 넣는다.
  좌표 변환이 여기에 쓰인다. 기준점은 **파지점으로 정해졌다** (9/30 회신 — 8절) — Mirobot 플랜지 보고값에서 55mm 내린 점을 쓴다
  (`common/workspace.py` `mirobot_flange_to_grip_mm`). 손가락 2칸은 7절 그리퍼 항목에 남아 있다
  →


<a name="doc-checklist--2-5-action-재학습-나--fine-tuning-에서-mirobot-방식으로-새로-학습"></a>

#### 2-5. action 재학습 (나) — fine-tuning 에서 Mirobot 방식으로 새로 학습

Mirobot 데모의 action 라벨을 **Mirobot 기준**으로 정하고, 모델이 그 의미를 새로 배우게 한다.
**설명과 비교는 [ACTION_MEANING.md](#doc-action-meaning) 2절** — 여기는 작업만 둔다.

- [ ] **라벨을 무엇으로** — 다음 스텝의 절대 자세 / 스텝 사이 자세 차 / 다음 waypoint 의 절대 자세.
  계획서 6절 "상위집합 기록" 원칙대로 모으면 **학습 시점에 고를 수 있다.** 지금 확인할 것은 **기록 형식이 세 후보를 다 담는가**다
  → **action 번역으로 정해 더 파지 않는다 (9/30).** 후보 셋과 차이는 [ACTION_MEANING.md](#doc-action-meaning) 2-3
- [ ] **크기 차이는 정규화가 흡수하는가** — min/max 로 `[-1, 1]` 에 맞추므로(2-2) "약 4배" 같은 크기 차이는 통계가 흡수할 것이다.
  남는 것은 의미(목표 오프셋 vs 실제 이동)다
  → action 번역으로 정해 해당 없음 — action 번역은 LIBERO 통계를 쓸 수 있다 ([ACTION_MEANING.md](#doc-action-meaning) 1-5)
- [ ] **그래도 LIBERO policy 에서 출발할 이유가 남는가** — action 재학습은 LIBERO 에서 배운 action 의미를 덮어쓴다. 그러면 video model 출발(2-3)과 무엇이 다른가.
  데이터는 150개 계획이고(계획서 6절), ALOHA 는 185개로 video model 에서 출발했다
  → **남는다 (9/30).** action 재학습도 LIBERO 에서 출발하며 action 의 뜻만 덮어쓴다 — 입력 배열·장면·문장·action 틀은 그대로 쓴다 ([ACTION_MEANING.md](#doc-action-meaning) 2-2)
- [ ] **실행 모습** — Mirobot 이 목표 16개를 받아 차례로 간다. 멈추지 않는 `--stream` 실행이 된다 → 7절 `--stream` 누적 확인과 이어진다.
  명령 주기도 걸린다 — 9/21 `--stream` 기록의 9.3Hz 는 기록 간격 버그였고 고쳤다. **고친 뒤 실물 Hz 는 아직 안 쟀다** (`tools/run_gcode.py:115-118`)
  → action 번역으로 정해 해당 없음. 다만 action 번역도 번역된 16자리를 연속으로 보내므로 `--stream` 누적 확인(7절)과 실물 Hz(7-2)는 그대로 필요하다


<a name="doc-checklist--2-6-정한다"></a>

#### 2-6. 정한다

- [x] **출발점 × action 번역/재학습을 한 표로** — 모델이 배운 것을 쓰는가 / 새로 만들 것 / 선례 / 위험
  → **action 번역으로 간다 (9/30).** Mirobot 시뮬 모델을 새로 만들지 않기로 했고, action 번역은 시뮬에 Panda 를 그대로 세운다.
  시뮬 Panda 데이터를 그대로 섞을 수 있고 LIBERO 에서 배운 것을 모두 쓴다. 표와 다시 볼 조건은 [ACTION_MEANING.md](#doc-action-meaning) 3·4절
- [ ] **파생 — 계획서 6절 "액션 표현" 을 코드 기준으로 다시 본다.** 지금 표는 Cartesian 7차원의 근거로
  "사전학습 헤드를 그대로 쓴다" 를, joint 의 단점으로 "출력층 재학습" 을 든다. **Cosmos Policy 에는 action head 가 없다** (2-2) —
  ALOHA 는 같은 구조로 관절 14차원을 쓴다. 4절 LoRA 설계의 "액션 / value 헤드 → 전체 학습" 도 같은 전제다.
  **"헤드" 근거가 빠지면 Cartesian 을 고른 이유로 무엇이 남는가**
  → **action 번역이라 action 은 Panda 형식 Cartesian 7차원 그대로다 (9/30).** 근거가 "헤드를 그대로 쓴다" 에서
  **"Panda 의 action 뜻을 유지한다(action 번역)"** 로 바뀐다
  - [ ] 계획서 6절 표와 4절 LoRA 설계의 "헤드" 문구를 고친다

---


<a name="doc-checklist--3-②③-에-들어가기-전에--무엇에-쓸-환경인가"></a>

### 3. ②·③ 에 들어가기 전에 — 무엇에 쓸 환경인가

**2번과 3번은 목적이 정해져야 비교가 된다.**

**9/30 판단 — LIBERO 에 우리 task(색 블록 → 그릇) 장면은 action 번역·재학습과 상관없이 만든다.** ② 는 새로 만들고 ③ 은 기존 장면(LIBERO-Object 등)을
고쳐 쓰는 차이일 뿐, 둘 다 결과는 우리 task 장면이다. action 번역이면 Panda 로 시뮬 데이터를 뽑는 데([ACTION_MEANING.md](#doc-action-meaning) 1-5),
action 재학습이어도 실물 배치의 기준과 시뮬 평가에 쓴다. 그래서 ②·③ 의 질문은 "만들까" 가 아니라 **"어떻게 만드나(새로 vs 고쳐 쓰기)"** 와
**"장면에 어느 로봇을 세우나(Panda vs Mirobot 모델)"** 다 — 로봇은 ① 의 답을 따른다
→ **① 이 action 번역으로 정해져 로봇은 Panda 다 (9/30).** Mirobot 시뮬 모델은 만들지 않는다

- [x] **LIBERO 환경을 무엇에 쓰나** — (a) 실물 작업대·카메라 배치의 기준 / (b) 시뮬에서 Mirobot 데이터 생성 / (c) 실물 전에 정책을 시뮬에서 평가.
  계획서는 LIBERO 를 **Panda 로 그대로** 쓰는 시뮬 검증 트랙에 두고(5절), 학습 데이터는 **실물에서** 모은다(6절). 2·3번은 여기서 한 발 나간 것이다.
  (a) 만이면 시뮬에 Mirobot 이 없어도 되고, (b)·(c) 면 로봇 모델(4-2)이 필요하다
  → **(a) 실물 배치 기준으로 정함 (10/5).** 그래서 장면은 **위치·거리·높이만** 맞으면 되고, 카메라 색·화각 보정은 지금 하지 않는다.
  (b)·(c) 로 넓힐지는 교수님 의도를 여쭌 뒤에 (8절)
  - **action 번역의 실제 경로에는 과제 장면이 필요 없다 (10/5)** — 실행(정책 action → 시뮬 Panda → Mirobot)과 학습 라벨(Mirobot 데모 → Panda action)
    모두 **빈 탁상 + Panda** 면 된다. 정책은 시뮬 그림이 아니라 실물 카메라를 본다. 오히려 실물에 없는 시뮬 물체에 Panda 가 부딪힐 수 있어 해롭다
    → 번역기를 빈 탁상 장면으로 옮긴다 (2-4)
  - 9/30 의 "장면은 action 번역·재학습과 상관없이 만든다" 는 (b) 를 염두에 둔 판단이었다. (a) 로 정했으므로 장면은 **배치 설계도**다
- [x] **3번의 "Mirobot 을 맞춘다" 가 무엇인지** — 시뮬 안에 Mirobot 을 세워 장면에 맞추는가, 실물 Mirobot 의 배치를 LIBERO 장면에 맞추는가
  → **③ 을 접어서 더 정하지 않는다 (10/5)** — 5절
- 스스로 못 정하면 8절 질문으로 가져간다

---


<a name="doc-checklist--4-②-mirobot-에-맞춰-libero-환경을-새로-만들기-2번"></a>

### 4. ② Mirobot 에 맞춰 LIBERO 환경을 새로 만들기 (2번)

로봇 모델과 장면(작업대·물체 배치)을 **Mirobot 크기로 새로** 만든다.


<a name="doc-checklist--4-1-재료--있는-것과-빈-곳-929-확인"></a>

#### 4-1. 재료 — 있는 것과 빈 곳 (9/29 확인)

| | 상태 |
|---|---|
| URDF | `RosForMirobot-master/mirobot_urdf_2/urdf/mirobot_urdf_2.urdf` — joint 6개의 origin·axis·limit, STL 7개. **`Link6` 에서 끝난다 — 그리퍼도 tool frame 도 없다** |
| 영점 자세 | URDF 로 계산한 `Link6` 원점이 `(198.67, −0.12, 238.72)`mm. 펌웨어 홈 `(198.67, 0, 230.72)` 과 **x 는 같고 z 가 8.00mm 높다** — 베이스 원점을 다른 곳에 잡았다 |
| 관절 한계 | **URDF 값이 실제와 다르다** — J1 `−100°~+160°`, J2 `−30°~+70°`, J3 `−170°~+60°`, J4 `±350°`, J5 `−205°~+36°`, J6 `±360°`. J5 의 펌웨어 값은 `+30°` 다 (W4 4절) |
| 질량·관성 | 링크마다 **1g**, 베이스 10g — 자리만 채운 값이다 |
| 메시 경로 | `package://mirobot_urdf_2/meshes/...` — ROS 경로라 MuJoCo 에서 바로 안 읽힌다 |


<a name="doc-checklist--4-2-할-일"></a>

#### 4-2. 할 일

**9/30 — ① 이 action 번역으로 정해져 시뮬 로봇은 Panda 다. 앞 네 항목(로봇 모델)은 하지 않는다.** action 재학습으로 돌아가면 다시 연다.

- [ ] **URDF → MJCF** — 메시 경로 정리, 베이스 원점 8mm 를 펌웨어 기준에 맞출지
  → action 번역이라 하지 않는다
- [ ] **robosuite 로봇으로 등록** — Panda 가 어떤 파일로 이뤄지는지 서버 소스에서 본다
  (robosuite `models/robots/manipulators/panda_robot.py`, `models/assets/robots/panda/robot.xml`, LIBERO `envs/robots/mounted_panda.py`).
  이름 규칙, `init_qpos`, 기본 그리퍼·마운트·컨트롤러 가운데 무엇을 요구하나
  → action 번역이라 하지 않는다
- [ ] **컨트롤러** — OSC_POSE(Panda 와 같은 힘 제어, **실제에 가까운 질량·관성이 필요하다** — 4-1) / 관절 위치 제어(실물 Mirobot 과 같은 방식).
  ① 이 action 재학습이라면 후자가 자연스럽다. OSC 절대 모드(`control_delta: false`)도 있지만 문제 보고가 있다 ([CONTROL.md](../W3/README.md#doc-control) 3절)
  → action 번역이라 하지 않는다 — 시뮬 Panda 는 LIBERO 그대로 OSC_POSE
- [ ] **그리퍼와 파지점** — 그리퍼 모델이 없다. 최소한 플랜지에서 55mm 떨어진 파지점(`grip_site`)을 둔다 (W3 8절 실측).
  **파지점 기준으로 정해졌으므로(9/30) 이 점이 변환과 proprio 의 기준이 된다** — 55mm 는 7절에서 캘리퍼스로 다시 잰 값으로 바꾼다
  → 그리퍼 **모델**은 action 번역이라 하지 않는다. 파지점 55mm 는 좌표 변환에 이미 들어 있다 (`common/workspace.py`)
- [ ] **관절 한계는 펌웨어 값으로** — 9/28 `$$` 기록(로봇 노트북 `data/probe/`)에서 여섯 축을 옮긴다. W4 4절에는 J5 만 적었다
  - 로봇 모델에는 안 쓰지만 **아래 궤적 거르기에 필요하다**
  → **기록이 로봇 노트북에만 있다 (10/5)** — 저장소에는 J5 뿐이다. `data/probe/` 를 서버로 넘긴다 (7절)
- [ ] **장면** — BDDL 로 작업대 크기와 물체 위치를 Mirobot 도달 범위(약 315mm)에 맞춰 새로 쓴다. LIBERO 물체·장면 파일을 그대로 가져다 쓸 수 있나
  → **4-3 으로 구체화한다 (10/5)**
- [ ] **시뮬 Panda 궤적이 Mirobot 이 갈 수 있는 자세인지 거르기** (9/30 새로) — Panda 는 관절이 7개라 Mirobot(6개, J5 `+30°`)이 못 가는 자세도 간다.
  지금 도구는 수평 거리만 본다 (`tools/run_gcode.py:56`, 280mm 경고). 관절 한계까지 보려면 **Mirobot 역기구학 계산**이 필요하다 —
  시뮬 모델이 아니라 계산식이다 (URDF 의 관절 구조로 짤 수 있다). ②·③ 어느 쪽이든 장면을 Mirobot 범위에 맞추면 걸러질 것이 줄어든다
  →


<a name="doc-checklist--4-3-②-구체화--첫-과제-장면-105"></a>

#### 4-3. ② 구체화 — 첫 과제 장면 (10/5)

**③ 과 비교하는 대신 ② 를 구체화한다** — ③ 은 실물을 LIBERO 물건에 맞춰야 해서 접었다 (5절).
9/28 보고의 "두 방법의 장단점과 제 판단" 은 **"③ 은 이 이유로 접고 ② 를 이렇게 만든다"** 로 드린다.

**정한 것 (10/5)**

| | 정한 것 | 이유 |
|---|---|---|
| 물체 | **색 블록 3개** (빨강·파랑·초록) | 시뮬에서 상자로 쉽게 만든다. 우연 33% 라 60% 목표가 롤아웃 약 20회로 우연과 갈린다 (2개면 50%, 약 150회) |
| 과제 | **손 뻗기만** — "빨간 블록으로 움직여" | 계획서 언어 준수율의 정의와 같다. 파지가 없어 그리퍼 문제(proprio 2칸 vs 1칸, `L`)를 비껴간다 |
| 장면 용도 | **(a) 실물 배치 기준** (3절) | 위치·거리·높이만 맞으면 된다. 카메라 색·화각 보정은 지금 하지 않는다 |
| 기반 | **LIBERO 탁상 장면에서 물건을 빼고 우리 물건만** | 동료분 A·B 가 한 방식([NewTaskBDDL.md](#doc-newtaskbddl) 10.3). 탁상·조명·카메라가 LIBERO 그대로다 |

**단계**

| | 할 일 | 상태 |
|---|---|---|
| B | 기반 장면 — `LIBERO_Tabletop_Manipulation`, 탁상 1.0×1.2m, Panda | 방법 검증됨 (동료분 5·8장) |
| C | 색 블록 3개를 새 Object 로 등록 — 동료분 C(파란 상자) 방식. **크기 = 실물 ÷ s** (Panda 공간으로 키움, **s = 0.663** — 10/5 `Zt` 실측), 색 = `rgba` | 실물 블록 크기 정하기 |
| D | 배치 Region — 블록을 실물에서 Mirobot 이 닿는 곳에 놓고, 그 자리를 `시뮬 위치 = Panda 시작 xy + (Mirobot 위치 − 홈 xy) / s` 로 옮긴다. **s 0.663** 이면 Mirobot X 150~260 · Y ±100 → **탁상 x −0.282~−0.116, y ±0.151m** ([TABLE_ALIGNMENT.md](#doc-table-alignment) 5절). 10/5 오전의 후보값(X 120 · 0.44) 영역 그림은 [mirobot_reach_on_libero_table.png](images/mirobot_reach_on_libero_table.png) | **배율 확정 (10/5)** — 안쪽 끝 X 150 이 **작업대 높이에서** 닿는지 확인 필요 (J2 내측 한계는 Z 165~231 에서만 쟀다) |
| E | 높이 — **"닿는 점" 끼리 맞추고 배율로 흡수한다** (10/5). Panda 닿는 점은 재 뒀다(탁상 위 9.20mm). Mirobot 은 `Zt` 하나 | **끝 (10/5)** — 연 55.715 · 닫은 60.713mm. 세로 하한 플랜지 Z 66~71mm 는 **코드로 막아야** 한다 ([TABLE_ALIGNMENT.md](#doc-table-alignment) 7절) |
| F | 카메라 — 실물 카메라를 대략 어디 둘지. 용도가 (a) 라 위치만 | 실물 카메라 자리 정하기 |
| G | 성공 판정 — "손끝이 지시한 블록 위로 갔나". 새 Predicate (손끝–대상 수평 거리 ≤ 몇 cm) — 동료분 E 방식 | 설계 |
| H | 검증 — BDDL → `reset` → Panda 스크립트로 세 블록 각각 성공 → 번역기로 Mirobot 범위 | 파이프라인 있음 |

- [ ] **실물 블록 크기** — 시뮬 크기가 여기서 나온다 (÷ s)
  →
- [ ] B·C·D·G — 서버에서 BDDL 과 블록 모델을 만든다
  →
- [ ] E·F — 실측이 오면 채운다
  →
- [ ] H — 검증
  →

---


<a name="doc-checklist--5-③-libero-환경을-골라-mirobot-을-맞추기-3번"></a>

### 5. ③ LIBERO 환경을 골라 Mirobot 을 맞추기 (3번)

**있는 장면을 그대로 두고** Mirobot 을 거기에 맞춘다.

> **접었다 (10/5).** LIBERO 과제는 물건이 많고 복잡해서, **실물을 그 장면에 맞추려면 그 물건들을 배율·색까지 맞춰 구해야 한다** — 할 수 없다.
> 실물이 안 맞으면 어느 용도로도 약하다 — (a) 배치 기준이 못 되고, (b)·(c) 로 써도 시뮬 과제(케첩 → 바구니)와 실물 과제(블록)가 달라 시뮬 결과가 실물에 대해 말해 주는 게 적다.
> 반대로 ② 는 **시뮬을 실물에 맞추므로** 물건 몇 개만 모델링하면 된다 → 4-3.
> 아래 5-1·5-2 는 접기 전에 잰 것이다


<a name="doc-checklist--5-1-후보-장면"></a>

#### 5-1. 후보 장면

- Cosmos checkpoint 는 LIBERO 네 suite 를 모두 학습했다 (`cosmos-policy/docs/upstream/LIBERO.md:39`)
- **우리 task 와 구조가 가장 가까운 것은 LIBERO-Object** — 여러 물체 가운데 문장이 고른 것을 바구니에 넣는다
  (`cosmos_policy/experiments/robot/libero/libero_object_metainfo.json`). 계획서 5절의 "색이 다른 블록 → 그릇" 도 이 축을 본떴다.
  다음은 LIBERO-Goal `put_the_cream_cheese_in_the_bowl`, LIBERO-Spatial(그릇 → 접시)

- [x] **후보 장면의 치수** — 작업대 크기, 물체가 놓이는 범위, 로봇 베이스에서의 거리 (BDDL·장면 파일, 서버)
  → **쟀다 (10/5, 시뮬에서 직접)** — Panda 베이스 기준

  | | LIBERO-Object | LIBERO-Spatial |
  |---|---|---|
  | 손끝 시작 | 수평 446mm, 위로 254mm | 수평 457mm, 위로 261mm |
  | 물체 | 수평 408~755mm | 수평 496~756mm |
  | 담는 곳 | 바구니 666mm | 접시 745mm |

  물체가 거의 다 손끝 시작점보다 **바깥(앞쪽)** 에 있다 — 정책 동작이 바깥으로 300~400mm 인 이유다 ([PIPELINE.md](#doc-pipeline) 4-1)
- [x] **장면 종류** — suite 마다 탁상인지 바닥인지 다를 수 있다. 확인한다
  → **LIBERO-Object 는 바닥 장면이다 (10/5)** — `LIBERO_Floor_Manipulation`, Panda 가 바닥에 서 있다. Spatial·Goal 은 탁상(`LIBERO_Tabletop_Manipulation`),
  LIBERO-10 은 부엌·거실·서재 탁상. "구조가 가장 가깝다" 고 꼽은 Object 가 우리 탁상 실물과 형태가 다르다


<a name="doc-checklist--5-2-맞추는-방법"></a>

#### 5-2. 맞추는 방법

- [ ] **도달 범위가 핵심 제약이다** — Panda 약 855mm, Mirobot 약 315mm, **2.7배.** 장면을 줄이나 / Mirobot 을 물체 가까이 두나 / 범위 안 물체만 쓰나.
  **W4 8절 "궤적 축소 방법" 과 같은 문제다** → 8절 질문
  → **도달 범위는 ②·③ 을 가르지 않는다 (10/5)** — 후보 짝·배율(X 120, 0.44)이면 **기존 장면의 물체가 전부 Mirobot 수평 105~256mm 안**이다
  (Object 최대 256.3mm, Spatial 최대 253.3mm). 장면을 줄일 필요 없이 짝·배율로 들어온다.
  **대신 높이가 새 문제다** — Panda 탁상 면이 Mirobot Z 약 56~64mm 에 온다. 실물 작업대 면 Z 를 재서 짝 Z 를 정해야 한다 (4-3 E)
  → **10/5 오후 — 닿는 점끼리 맞추고, Mirobot 홈 고정 · 시뮬 Panda 를 맞추는 방식으로 바꿨다** ([TABLE_ALIGNMENT.md](#doc-table-alignment))
- [ ] **카메라** — 3인칭·손목 카메라를 Mirobot 크기에 맞춰 옮기나, LIBERO 위치를 그대로 두나.
  LIBERO policy 에서 출발한다면(2-3) 학습 때 본 그림과 닮을수록 유리할 것이다
  →
- [ ] **시작 자세** — Mirobot 은 홈 고정이다 (W4 4절 파생 결정). LIBERO 는 3.25° 에 판마다 노이즈가 얹힌다 ([LIBERO_AXES.md](../W3/README.md#doc-libero-axes) 1절)
  →
- [ ] **시뮬 안에 Mirobot 을 세운다면 로봇 모델은 ② 와 같다** (4-2 의 앞 다섯 항목). ③ 이 ② 와 다른 점은 **장면을 새로 만들지 않는다**는 것뿐이다.
  3절의 답에 따라 이 항목은 필요 없을 수도 있다
  → **필요 없다 (9/30)** — ① 이 action 번역이라 시뮬에는 Panda 를 세운다

---


<a name="doc-checklist--6-④-②③-비교와-판단"></a>

### 6. ④ ②·③ 비교와 판단

> **비교 대신 ② 구체화로 바꿨다 (10/5)** — ③ 을 접었으므로(5절) 표를 채우는 대신 4-3 에서 ② 를 만든다.
> 판단은 **"③ 은 실물을 맞출 수 없어 접고, ② 를 LIBERO 탁상 + 우리 물건으로 만든다"** 다

- [x] **같은 기준으로 표 한 장** → 접음

  | 기준 | ② 새로 만들기 | ③ 골라 맞추기 |
  |---|---|---|
  | 새로 만들 것 | | |
  | 도달 범위 (315mm) | | |
  | LIBERO 학습 그림과의 거리 — ① 의 출발점에 따라 무게가 달라진다 | | |
  | 실물 작업대와의 대응 | | |
  | ① 의 결론과 맞는가 | | |
  | 예상 작업량 | | |

  →
- [x] **판단** — 어느 쪽인지와 그 이유. 9/28 보고에서 "제 판단을 함께 말씀드리겠다" 고 했다
  → **② (10/5)** — 위 인용

---


<a name="doc-checklist--7-w4-에서-넘어온-것"></a>

### 7. W4 에서 넘어온 것

목록과 사정은 [../W4/CHECKLIST.md](../W4/README.md#doc-checklist) 9절에 있다. **진행은 여기 적는다.** ①~④ 가 먼저다.

- [ ] **`Zt` — 작업대에 닿는 높이 (10/5 새로, 가장 급하다)** — 공구 축 수직(`A0 B0 C0`), 집게 연 채, X 200 Y 0 / X 240 Y ±60 세 자리.
  손가락 끝과 작업대 사이에 종이를 끼워 안 빠지는 첫 높이의 `?` 플랜지 Z. **누르면 스텝을 잃는다 — 닿기 전에 멈춘다.** ±1mm.
  호밍 직후 `?` 도 한 줄 (홈 Z 230.72 확인). **이 값 하나로 배율이 정해진다** ([TABLE_ALIGNMENT.md](#doc-table-alignment) 4·6절)
  - **취소 (10/5)** — 짝 X 120 시작 자세·베이스 근처 점 두 줄, 배율별 시작 자세 시험. Mirobot 은 홈에서 시작한다
  → **쟀다 (10/5)** — 연 상태 **55.715**, 닫은 상태 **60.713**mm (아래 "10/5 실물"). → **배율 s = 0.663**, 세로 하한 **플랜지 Z 66~71mm** ([TABLE_ALIGNMENT.md](#doc-table-alignment) 4·7절)
- [ ] **작업대 높이에서 안쪽 한계 (10/5 새로)** — 블록 자리의 안쪽 끝 X 150~170 에서 작업대 바로 위(플랜지 Z 70~80)까지 내려가는지.
  J2 내측 한계(X 128~139)는 Z 165~231 에서만 쟀다
  →
- [ ] **`data/probe/` 도 서버로** (10/5 새로) — 9/28 `$$` 전체가 여기 있다. 여섯 축 관절 한계 (4-2)
  →
- [ ] **`data/gcode_run/` 을 서버로 옮긴다** — 로봇 노트북에만 있다. 오면 바로 되는 것 둘
  - [ ] `F` 수치화 (W4 5-1-1) — `F` 의 근거가 아직 **눈**이다
  - [ ] 보고 `Z` 오프셋 98 waypoint 확인 (W4 5-2)
  → **옮겼다 (10/29)** — `scp` 로 서버 `data/gcode_run.zip` (41개, 9/20–10/11), `data/gcode_run/` 에 풀었다. W9 FOLLOW.md 4-3절에서 쓴다.
  → **묶었다 (10/5), 옮기기는 아직.** `gcode_run.zip` (로봇 노트북 저장소 루트) — 9/20~10/5 기록 21개. 서버 `UROP/data/` 에 풀면 `data/gcode_run/` 이 된다. 이 zip 은 gitignore 가 아니라 커밋하지 않도록 주의
- [x] **`--stream` 누적 확인** (W4 5-2) — ① 이 action 재학습이면 chunk 를 연속 실행하게 되어 **실제로 쓰는 모습이 이것**이다 (2-5)
  → **누적 추세 없음 (10/5).** 번역 1157줄(A 궤적 4회)을 `--home --stream` 으로, 기록 `data/gcode_run/20261005_161137--2026_10_01-translated-mirobot-origin-x4.jsonl`. 자세한 숫자는 [PIPELINE.md](#doc-pipeline) 4-3
    - 같은 순번 waypoint 를 가장 가까이 지나간 보고 자세끼리 — r1(뒤 286줄) vs r4 위치 중앙 0.33 · 최대 4.09mm, 자세 중앙 0.07 · 최대 2.36° / r2 vs r4 0.31 · 6.50mm, 0.07 · 2.57° / r3 vs r4 0.22 · 7.06mm, 0.06 · 2.06°. **회차가 멀수록 커지지 않는다** (r3–r4 가 r1–r4 보다 크다). 최대값은 버퍼가 비어 선 자리에 따라 모서리를 다르게 깎은 몫으로 본다
    - 회차별 시간 r1 34.83s (299줄) · r2 32.98 · r3 34.01 · r4 33.21s (각 286줄). r2~r4 는 명령이 같고, r1 은 앞 13줄이 다르며 나머지도 최대 0.66mm 다르다
    - 눈 — 부드러웠고 4회가 같은 모양. 영상은 없다
    - 한계 — 보고값은 펄스 카운터라 실제 스텝 손실은 이 비교로 안 보인다 (W4 ④ 4절)
    - **실패 두 번 (`161020`, `161122`)** — 점심 때 로봇 전원을 껐다 켠 뒤라 축이 잠겨 첫 줄에서 `Error,A106,Locked status of each axis`. `--home` 을 붙여 풀었다. **전원을 다시 넣으면 호밍이 필요하다**는 것이고, 오전에는 같은 날 포트를 스무 번 넘게 다시 열어도 잠기지 않았다 — 포트 열기가 리셋하는 것은 아니다. `run_stream` 은 에러를 화면에만 찍고 로그에 안 남겨, 두 기록에 에러 원문이 없다 → **고쳤다 (10/5, 서버)** — `stream` 줄에 `error` 칸. 에러로 멈추면 Hz 판정도 건너뛴다(엉뚱한 "20Hz 를 못 맞췄다" 가 찍혔다). `run_gcode` 머리말에 "전원을 다시 넣으면 `--home`"
- [ ] **그리퍼** — proprio 대응(Panda 2칸 vs Mirobot 1칸), 9/28 실물 개폐 시험 결과 확인 (W4 6절)
  → **일부 (10/5).** `S30` 활짝 · `S70` 완전히 닫힘 재확인(9/13 과 같다). **호밍하면 `Pump PWM` 이 0 으로 돌아간다.** 닫으면 끝단이 **5.0mm 더 내려온다** — 조가 평행 이동이 아니라 회전식. 개폐 폭·걸리는 시간은 못 쟀다. **10/5 로봇 노트북** — 아래 "10/5 실물" 블록
- [ ] **문서 반영 셋** — ANSWER ③ 에 J5 `-200°~+30°`, ② 에 IK/FK 읽기, `CONTROL.md`·② 에 "멈춤 기준은 파지점" (W4 9절)
  →
- [ ] **누적 판정의 대조군** — 교란을 넣어 도구가 누적을 잡아내는지 본다 (W4 9절)
  →

**10/5 실물** (로봇 노트북, COM4) — 기록은 `data/gcode_run/20261005_*` · `data/probe/20261005_*`, 궤적은 `trajectories/2026_10_05-*`

- **장착부가 헐거웠다** — 그리퍼↔플랜지 연결이 헐거워 연 상태에서 집게가 **2mm 처져** 있었다. 조인 뒤 다시 쟀다. 헐거울 때 잰 값(연 상태 53.7)은 버린다
- **`Zt` — 작업대에 닿는 플랜지 Z** (`A0 B0 C0`, 집게와 작업대 사이 종이가 안 빠지는 첫 높이, 조인 뒤)

  | | 연 상태 `S30` | 닫은 상태 `S70` |
  |---|---|---|
  | **세 자리 공통으로 둔 값** | **55.715** (명령 z56) | **60.713** (명령 z61) |
  | 실제로 잰 것 | X200 Y0 55.715 · X240 Y+60 54.712 · X240 Y−60 조인 뒤 기록 없음 | X200 Y0 60.713 (조임 전후 같음) |

  - **1mm 는 통일했다** — Y+60 은 헐거울 때 기준보다 1mm 위, 조인 뒤 1mm 아래에서 닿아 **방향이 뒤집혔다.** 작업대 기울기가 아니라 종이를 당기는 세기 차이로 본다.
    55.715 로 두면 Y+60 에서는 실제보다 1mm 위를 바닥으로 잡는 쪽이라 안전하다
  - **먼저 닿는 곳은 집게 양 끝단**, 두 끝이 동시에 닿는다 → 공구 축이 수직이고 집게가 기울지 않았다
  - **닫으면 5.0mm 더 내려온다** → 세로 하한에는 닫은 값을 쓴다
  - **종이 시험의 분해능은 ±1mm 쯤**이다 (당기는 힘에 달렸다). 서버 표의 바닥 여유 1.1~1.6mm 와 같은 크기라 **+5~10mm 여유는 필수**
  - `Zt` 는 "작업대가 로봇 Z 로 몇 mm" 와 "플랜지 → 끝단" 의 합이라, 세로 하한에는 둘을 따로 잴 필요가 없다. `L`(접촉면 세로 중앙)은 변환식용이라 따로 필요하다
- **호밍 직후 `?`** — `Angle 0 ×7, Cartesian 198.670, 0.000, 230.720` **정확히**. `G0 X198.67 … Z230.72` 를 보내면 230.449 가 된다 → 0.27mm 는 **IK 로 명령 좌표를 풀 때만** 생긴다
- **J2 내측 한계 — 플랜지 X ≈ 128~139mm, Z 165~231 에서 높이와 거의 무관** (`Error,A102,Soft limit:Y`, Y = J2)

  | 플랜지 X | Z | 자세 | 결과 |
  |---|---|---|---|
  | 138.67 | 230.72 | B0 | ok (9/16) |
  | 139.07 | 165.02 | B3.20 | ok |
  | 128.67 | 230.72 | B0 | 거부 (9/16) |
  | 123.15 | 230.63 | B3.28 | 거부 |
  | 123.07 | 176.04 | B3.20 | 거부 |

  낮추면 더 들어갈 거라는 기대는 **맞지 않았다.** → PIPELINE 4-4 나
- 서버가 **Mirobot 은 홈에서 시작, 시뮬 Panda 시작 자세를 거기에 맞추는** 방식으로 바꿨다 (10/5). 위 내측 한계 문제는 이 방식에서는 걸리지 않는다


**9/30 회신(파지점)으로 생긴 것** — [../meetings/2026-09-28/Professor reply.md](../meetings/2026-09-28/Professor%20reply.md)

- [x] **변환을 파지점 기준으로 바꾼다**
  → **했다 (9/30).** `common/workspace.py` 의 기본이 `point="grip"` — 양쪽을 각자의 길이(Panda 97mm, Mirobot 55mm)로
  파지점까지 내려 변위를 옮기고 G0 에는 플랜지로 올려 적는다. 짝은 "Panda 시작 파지점 ↔ Mirobot 홈 파지점 `(198.67, 0, 175.72)`".
  - **옛 파일은 그대로 읽힌다** — 새 G-code 머리말에 `; point grip` 을 적고, 표시가 없는 파일(9/17~9/28)은 플랜지로 읽는다.
    `libero_to_mirobot_gcode` · `libero_follow` · `roundtrip_check` · `drift_check` 에 `--point` 를 붙였다
  - **부호 함정** — Mirobot 자세 규약은 `F` 만큼 달라 공구 축이 −z 다. Mirobot 쿼터니언을 `flange_to_grip` 에 그대로 넣으면
    파지점이 55mm **위**로 잡힌다. `mirobot_flange_to_grip_mm` 이 규약을 바꾼 뒤 넣고, 테스트가 부호를 고정한다
  - 확인 — `tests.test_workspace` 11개 통과(파지점 7개 추가), `test_rotation` 13 · `test_servo` 6 통과.
    9/17 absolute 궤적을 `--point flange` 로 다시 만들면 **옛 G-code 와 G0 7줄이 모두 같다**. 같은 궤적을 grip 으로 만들면
    Mirobot 플랜지 명령이 waypoint 마다 0.29~10.55mm 달라진다 (시작 대비 기운 각에 `ΔL` 이 곱해진 몫)
  - ~~**LIBERO 가 있는 서버에서는 아직 안 돌렸다**~~ → **서버에서 확인했다 (10/1)** — [PIPELINE.md](#doc-pipeline) 3-1
    - 테스트 30개 통과 (`test_workspace` 11 · `test_rotation` 13 · `test_servo` 6), **서버 scipy 로 T12 도 돈다**
    - 옛 기록 `drift_check` — 머리말 없는 파일이 **`point flange`** 로 읽혀 끝에서 끝 **2.092mm · 2.496mm · 0.346°**, 전환 전과 같다
    - grip G-code(9/17 absolute) — 머리말 `; point grip`, 자세는 그대로이고 위치만 기운 각에 따라 0.3~10.3mm 달라진다.
      `libero_follow` 로 **7/7 도착**(137스텝, 최대 1.90mm · 0.34°), 끝에서 끝 **1.898mm** = 추종 잔차 → 변환 왕복 손실은 반올림 수준
    - `roundtrip_check compare`(9/20 실물) — **최대 0.30mm · 0.05°**, 기존 값 그대로
    - [ ] `roundtrip_check` 끝의 설명 문구가 *"자세 오차가 **9.7cm** 아래에서 벌어진 몫"* 이라 Panda 길이만 말한다. 파지점 기준에서는 Mirobot 55mm 도 걸린다 — 문구만
- [ ] **Mirobot `L` 을 캘리퍼스로 다시 잰다** — 지금 55mm 는 자로 잰 값이고 ±5mm 다(W3 8절). 파지점 기준에서는 이 값이
  변환식에 들어가는데, **왕복 검증으로는 안 보인다** — 나갈 때와 들어올 때 같은 `L` 을 써서 상쇄된다(`F` 와 같은 구조).
  잰 값은 `common/workspace.py` `MIROBOT_FLANGE_TO_GRIP_M` 한 곳만 바꾸면 된다 (실물 필요)
  → **`L` 은 못 쟀다 (10/5, 세션 한도).** 대신 작업대에 닿는 플랜지 Z(`Zt`)를 직접 쟀다 — 세로 하한에는 이 값이 바로 쓰인다. **10/5 로봇 노트북** — 아래 "10/5 실물" 블록
- [ ] **그리퍼(⑤) 가 풀린다** — 플랜지 기준에서는 집게가 블록 42mm 위에서 닫혀 물 수 없었다(W4 6절). 파지점 기준이면 물 수 있다.
  **proprio 대응(Panda 2칸 vs Mirobot 1칸)은 그대로 남는다** — 위 그리퍼 항목
  →


<a name="doc-checklist--곁가지"></a>

#### 곁가지

- [ ] **HF 접근 — 9/28 에 `Cosmos-Policy-LIBERO-Predict2-2B` 가 `GatedRepoError: 401`** (W4 9절).
  다만 [../MODELS.md](../MODELS.md) 에는 9/9 에 <SERVER_HOST> 캐시에 **이미 받아져 있다**고 적혀 있다 — 권한 문제인지, 캐시·토큰이 다른 환경이었는지부터 본다.
  **2-3 의 둘째 출발점 `Cosmos-Predict2-2B-Video2World` 도 받을 수 있는지** 같이 확인한다
  - **9/30 확인 — tokenizer 가 video model 저장소(gated)에 있다.** LIBERO policy 에서 출발해도 받아야 하고, 401 이 여기서 났을 가능성이 있다 (추정).
    서버 로그에서 어느 파일을 받다 막혔는지 본다 → [CHECKPOINT.md](#doc-checkpoint) 6절
  → **풀었다 (10/1).** 막힌 파일은 **`Cosmos-Predict2-2B-Video2World/tokenizer/tokenizer.pth`** — 추정이 맞았다.
  원인은 권한이 아니라 **서버에 토큰이 아예 없던 것**(익명 요청). 그 저장소는 `gated="auto"` 라 약관 동의 즉시 열리고, LIBERO policy 는 `gated=False`.
  약관 동의 + `huggingface-cli login`(계정 `Williamjeon7`, read) 뒤 받았다.
  - [MODELS.md](../MODELS.md) 의 "9/9 에 캐시에 있다" 도 맞았다 — 출발 가중치 3.7GB 는 그대로 있었고, 없던 것은 tokenizer 다
  - **policy 를 돌리면 받는 것은 셋**이다 — 출발 가중치 3.7GB · tokenizer 0.5GB · **베이스 video model `model-480p-16fps.pt` 3.9GB**
    (`…libero__inference_only` config 가 베이스를 먼저 세운다). 같은 실행이 쓰지 않는 **ALOHA 체크포인트도** 받았다 (config 레지스트리, 추정)
  - **그 결과 policy 가 서버에서 처음 돌았다** — LIBERO-Spatial 10태스크 × 1회 **10/10 성공**, action 1019개 → [PIPELINE.md](#doc-pipeline) 3-2
  - **둘째 출발점 `Cosmos-Predict2-2B-Video2World` 도 받을 수 있다** — 같은 저장소다
  - [ ] [../W4/CHECKLIST.md](../W4/README.md#doc-checklist) 9절 곁가지의 "LIBERO policy 가 gated" 는 **틀린 진단**이었다 — 거기 한 줄 정정
- [ ] **계획서 6절 로깅 스키마의 "관절각 명령값 / 실측값 분리"** — W4 ④ 4절 이후로 `?` 는 실측이 아니라 펄스 카운터의 계산값이다.
  "필드 하나가 빠지면 재수집 외에 복구 불가" 라고 적힌 목록이라 **수집(W6) 전에** 문구와 실제로 남길 값을 고친다
  →


<a name="doc-checklist--7-1-서버에서-한-번에--①-을-정한-뒤"></a>

#### 7-1. 서버에서 한 번에 — ① 을 정한 뒤

**9/30 정함** — 서버 작업은 따로따로 가지 않고 모아서 한다. action 번역·재학습이 정해져야 할지 말지가 갈리는 것이 있어서다.

- [x] **번역기 연결 코드와 끝까지 도는지 확인** (2-4) — action → 시뮬 Panda → 좌표 변환 → G-code `--dry-run`. **action 번역으로 정했으니 반드시** (9/30)
  → **돈다 (10/1)** — 2-4. 남은 것은 **정책 action 으로**(같은 장면·초기 상태) → [PIPELINE.md](#doc-pipeline) 4-1
- [x] **HF 401 — 어느 파일을 받다 막혔나** (위 곁가지, [CHECKPOINT.md](#doc-checkpoint) 6절)
  → **tokenizer, 토큰 없음. 풀었고 policy 가 10/10 으로 돈다 (10/1)** — 위 곁가지
- [x] **파지점 전환을 서버에서 한 번** — `libero_follow --gcode` 로 grip 파일 따라가기, 옛 로그로 `drift_check`, `roundtrip_check compare`
  → **셋 다 맞는다 (10/1)** — 7절 파지점 항목
- [ ] **②③ 조사** — robosuite·LIBERO 의 로봇 정의 파일 (4-2), LIBERO-Object 장면 치수 (5-1)
  → **동료 조사 자료를 받아서 진행한다 (10/1).** LIBERO-Object 장면 치수(작업대 크기, 물체 범위, 로봇 베이스 위치, 탁상/바닥)도 거기서
- [ ] (기록을 옮겨 왔으면) `F` 수치화, `Z` 98 waypoint — 위 첫 항목


<a name="doc-checklist--7-2-수집w6-전에--시간-맞추기"></a>

#### 7-2. 수집(W6) 전에 — 시간 맞추기

학습 한 칸은 "같은 시점의 카메라 그림 + 상태 + action" 이라, 기록들이 **같은 시계, 충분한 촘촘함**이어야 격자에 맞출 수 있다
([ACTION_MEANING.md](#doc-action-meaning) 1-4). 로봇 기록은 이미 대비돼 있다 — `run_gcode --stream` 이 응답마다 `t_s` 를 남기고 20Hz 격자로 묻는다.

- [x] **고친 `run_gcode --stream` 으로 실물 Hz 를 잰다** — 20Hz 보다 촘촘한가. 9/21 의 9.3Hz 는 기록 간격 버그였고 고쳤다
  (`tools/run_gcode.py:115-118`), 9/13 `move_and_poll` 은 77Hz 였다 (실물 필요)
  → **11.3Hz — 20Hz 를 못 맞췄다 (10/5).** 1529개 샘플 / 135.5초, 간격 최소 43 · 중앙 91 · 최대 150ms, 무응답 0. 9/21 9.3Hz 보다는 올랐다. 9/13 `?` 만 묻던 `move_and_poll` 은 77Hz 였으니, 줄 보내기와 한 루프에 묶인 탓으로 추정한다 (확인 안 함). 기록 격자를 20Hz 로 맞추려면 보내기와 묻기를 떼어야 한다
- [ ] **카메라와 로봇 기록을 같은 시계로** — 로봇은 `perf_counter`, 카메라(`robot/camera_bridge.py`)는 `time.time()` 이다
  →
- [ ] 위 곁가지의 로깅 스키마 정리와 같이 본다

---


<a name="doc-checklist--8-다음-미팅에-가져갈-질문"></a>

### 8. 다음 미팅에 가져갈 질문

- [ ] **궤적 축소 방법** — Panda 도달 약 855mm vs Mirobot 약 315mm. 비율 축소 / 범위 안 구간만 / 기타.
  W4 8절에서 넘어왔고 **아직 여쭙지 않았다.** ③ 의 핵심 제약이다 (5-2)
  - **10/1 — 숫자와 후보가 생겼다.** 정책 동작을 1:1 로 옮기면 수평 494~567mm. 짝을 홈에 두면 배율 0.23, **X 120 으로 당기면 0.44**.
    선례와 기준표(PIPELINE 4-4)를 들고 **"짝을 옮기고 균일 배율로 줄인다"** 가 맞는 방향인지, 배율이 작아질 때 사전학습 분포에서 벗어나는 문제를 어떻게 보시는지 여쭙는다
  - **10/5 — 방향이 바뀌었다.** LIBERO 과제 동작을 Mirobot 에 넣는 게 아니라 **우리 과제로 fine-tuning 해서 쓰므로** 가로 범위는 장면이 맞추고,
    배율은 세로 정렬로 정한다(**0.663**, 10/5 `Zt` 실측). 여쭐 것은 **"Mirobot 홈 고정 · 시뮬 Panda 를 맞추고 · 균일 배율" 이 맞는지**와,
    Panda 시작을 LIBERO 그대로 두어 proprio 를 학습 분포 안에 두는 판단이다 ([TABLE_ALIGNMENT.md](#doc-table-alignment))
- [x] **손끝이냐 플랜지냐** — 9/28 에 여쭸다 ([../W4/ANSWER.md](../W4/README.md#doc-answer) ①). **회신 대기.** action 번역의 proprio(2-4)와 그리퍼 파지점(4-2)이 여기에 걸린다
  → **회신 받음 — 파지점 (9/30).** [../meetings/2026-09-28/Professor reply.md](../meetings/2026-09-28/Professor%20reply.md).
  변환 전환은 끝났고(7절), 남은 것은 `L` 재측정과 그리퍼다
- [ ] **LIBERO 환경을 무엇에 쓰려는 것인지** — 배치 기준 / 시뮬 데이터 / 시뮬 평가.
  **우리는 (a) 배치 기준으로 정했다 (10/5).** 9/21 action plan 2·3번을 주실 때 (b)·(c) 를 염두에 두셨는지 여쭙는다 — 그렇다면 카메라 색·화각까지 맞춰야 한다
- [ ] **③ 을 접고 ② 를 구체화한 판단** — 9/28 에 "두 방법의 장단점과 제 판단" 을 약속했다. 5절 인용과 4-3 을 들고 간다
- [ ] **① 은 제어 주기와 떼어 놓을 수 없다** — Panda 의 한 스텝은 0.05초이고 chunk 16개는 0.8초다.
  9/14 "timestep 은 아직 고려하지 않아도 된다" 의 범위를 넘는지 여쭙는다

---


<a name="doc-checklist--9-다음-action-plan--빈-탁상-손-뻗기로-좌표-변환을-실물에서-처음-검증한다-105-정함"></a>

### 9. 다음 action plan — 빈 탁상 손 뻗기로 좌표 변환을 실물에서 처음 검증한다 (10/5 정함)

**왜** — 지금까지 실물에 보낸 G-code 는 Mirobot 쪽에서 만든 시험 궤적이었고, 번역기 출력(1157줄)은 LIBERO 부엌 장면 · 옛 방식(배율 1)이다.
`?` 는 측정이 아니라서 **좌표 변환이 실물에서 맞는지는 아직 아무도 재지 않았다.** 빈 탁상에서 블록 자리로 손을 뻗게 하고,
실물 작업대의 같은 자리에 종이로 표시해 두면 **손끝이 그 위 몇 mm 에 오는지를 자로 잴 수 있다** — 0.663 과 세로 정렬을 함께 검증한다.

| | 할 일 | 어디서 |
|---|---|---|
| ① | **번역기를 빈 탁상 + 고정 시작 자세로**(`panda_touch_table.py` 의 장면, LIBERO 과제 장면은 재현 검산용 옵션으로 남긴다), **기본 짝·배율을 홈 · 0.663 으로** (`common/workspace.py`) | 서버 |
| ② | **손 뻗기 스크립트** — 시뮬 Panda 가 블록 자리 3곳 위로 갔다 돌아오는 action 을 남기고 → 번역기 → G-code → `run_gcode --dry-run` | 서버 |
| ③ | **실물 확인** — 같은 자리에 종이 표시, 손끝 위치·높이를 자로 잰다. 처음은 `--auto` 로 한 줄씩 | 로봇 노트북 |

- 블록 자리(제안) — **`Zt` 를 잰 세 자리 X200 Y0 · X240 Y±60** (작업대 높이를 아는 곳). 손끝은 작업대 위 **30mm** 까지만
  →
- 함께 — 작업대 높이에서 안쪽 한계(X 150~170) 확인, ~~1157줄 `--stream`~~ (10/5 했다), `L`, 그리퍼 폭·시간 (7절)
- **`--stream` 보내기 속도 — 정하고 고친다** — 지금은 한 바퀴에 한 줄 보내고 `?` 를 한 번 물어 초당 8.5줄, Panda 의 2.34배 시간이다 (PIPELINE 4-3).
  먼저 정할 것 — `ok` 가 오는 대로 보낼지(Mirobot 최대 속도, Panda 시간과 무관) / 20Hz 시계에 맞출지(chunk 0.8초를 지킨다).
  20Hz 가 되는지부터 모른다 — G0 의 `ok` 가 최대 66ms(9/13)라 한 줄 받는 데 50ms 가 넘으면 `--every 2`(10Hz) 를 생각한다. 실물에서 한 줄 받는 시간을 재고, 미팅 질문 4(제어 주기)의 답을 들은 뒤
  →
- 그 뒤 — 4-3 B·C·G(색 블록 장면 · BDDL · 성공 판정) → fine-tuning 데모

---


<a name="doc-checklist--관련-문서"></a>

### 관련 문서

- [../meetings/2026-09-28/Seokhwan action plan.md](../meetings/2026-09-28/Seokhwan%20action%20plan.md) — 9/28 보고와 이번 주 계획 원문
- [../meetings/2026-09-28/Professor reply.md](../meetings/2026-09-28/Professor%20reply.md) — 손끝이냐 플랜지냐 회신 (파지점, 9/30)
- [../meetings/2026-09-21.md](../meetings/2026-09-21.md) — 9/21 action plan 2·3번 원문
- [PIPELINE.md](#doc-pipeline) — **policy 에서 Mirobot 까지 — 번역기를 만들고 돌린 기록** (10/1~)
- [TABLE_ALIGNMENT.md](#doc-table-alignment) — **좌표 맞추기 — Mirobot 홈 고정, Panda 를 맞춘다, 세로는 닿는 점끼리** (10/5)
- [CHECKPOINT.md](#doc-checkpoint) — 출발 가중치 두 후보 비교와 판단 (2-3)
- [../W4/CHECKLIST.md](../W4/README.md#doc-checklist) 9절 — W4 에서 넘어온 목록
- [../W3/CONTROL.md](../W3/README.md#doc-control) — 두 로봇이 명령을 받아 움직이는 방식, Panda 를 목표까지 보내는 세 방식(3절)
- [../W3/LIBERO_AXES.md](../W3/README.md#doc-libero-axes) 2·3절 — action 대비 실제 이동(26%)
- [../plan/UROP_프로젝트_계획.md](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md) — 4절 자원·LoRA, 5절 태스크, 6절 액션 표현·데이터 수집
- [../MODELS.md](../MODELS.md) — checkpoint 와 캐시
- `cosmos-policy/docs/upstream/LIBERO.md`, `papers/cosmos.pdf` ([../PAPERS.md](../PAPERS.md)) — 학습 설정과 논문

---

<a name="doc-action-meaning"></a>

## action 의미 action 번역이냐 action 재학습이냐


> **설계** · 확인 2026-09-30 · 기준 `cosmos-policy@18a2acc`, W3 측정 ([../W3/LIBERO_AXES.md](../W3/README.md#doc-libero-axes) 2절, [../W3/CONTROL.md](../W3/README.md#doc-control) 3절)
> LIBERO policy 에서 출발할 때, 그 모델이 배운 Panda 식 action 을 Mirobot 에 어떻게 맞출지 — 두 방법의 구조, 비용, 판단.

작업 목록은 [CHECKLIST.md](#doc-checklist) 2-4·2-5·2-6 이다. 여기는 **두 방법의 설명과 비교, 판단 근거**를 둔다.
출발점을 LIBERO policy 로 정한 이유는 [CHECKPOINT.md](#doc-checkpoint).


<a name="doc-action-meaning--0-질문"></a>

### 0. 질문

**같은 action 이 두 로봇에서 다르게 움직인다** ([CHECKLIST.md](#doc-checklist) 2-1). action `Δx = 0.5` 는 "목표를 25mm 앞에 잡아라" 인데,
Panda 는 그 목표를 스프링으로 당겨 **한 스텝에 약 6.5mm** 만 가고, Mirobot 에 `현재 + 25mm` 를 주면 **25mm 를 다 간다.**

LIBERO policy 는 Panda 쪽 의미로 action 을 배웠다. 이것을 어떻게 할지가 질문이고, 방법이 둘이다.

| | 한 줄 |
|---|---|
| **action 번역** (가) — 실행 단계에서 환산 | Panda 의 의미를 **유지**한다. 모델은 계속 Panda 식 action 을 내고, 실행할 때 번역한다 |
| **action 재학습** (나) — fine-tuning 에서 재학습 | Mirobot 의 의미로 **새로 배운다**. 라벨을 Mirobot 기준으로 만들어 fine-tuning 한다 |

두 방법을 **action 번역**, **action 재학습**이라 부른다 (9/30). 처음에는 (가)·(나) 로 불렀다. **우리는 action 번역으로 간다** (4절).

---


<a name="doc-action-meaning--1-action-번역-가--실행-단계에서-환산"></a>

### 1. action 번역 (가) — 실행 단계에서 환산


<a name="doc-action-meaning--1-1-한-줄로"></a>

#### 1-1. 한 줄로

**모델 입장에서는 여전히 Panda 를 조종하고 있다.** 우리는 모델과 Mirobot 사이에 "Panda 라면 이 action 을 받고 어디로 갔을까"
를 계산하는 **번역기**를 두고, Mirobot 에는 그 자리로 가라고 시킨다.


<a name="doc-action-meaning--1-2-실행할-때--chunk-하나가-도는-모습"></a>

#### 1-2. 실행할 때 — chunk 하나가 도는 모습

```
① 관측     Mirobot 카메라 2장 + Mirobot 상태
              │ proprio 를 Panda 형식으로 — 파지점 위치 · 쿼터니언 (좌표 변환, 9/30 파지점 기준)
              │                            손가락 2칸 ← 서보 1개 (미정)
② 정책     Cosmos (LIBERO 에서 출발) → action 16개 — Panda 식 변화량
③ 번역기   "Panda 가 이 16개를 차례로 받으면 어디로 가나" → Panda 파지점 자세 16개      ← 연결 코드만 새로
              (서버의 시뮬 Panda — robosuite OSC 에 그대로 넣고 손 자세를 읽는다, 1-9)
④ 좌표 변환 Panda 자세 → Mirobot G0 절대 좌표 — common/workspace.py · rotation.py  ← 이미 있다
⑤ 실행     Mirobot 이 16자리를 차례로 간다 → 다시 ①
```

**새로 만들 것은 ③ 의 연결 코드뿐이다** — 번역기 자체는 robosuite 가 한다 (1-9). ④ **좌표 변환**은 Panda 손의 위치·자세를 Mirobot 명령으로 바꾸는 계산이다 — 기준점끼리 짝지어 변위만 옮기고
(Panda 시작 자세 ↔ Mirobot 홈), 단위와 자세 표현을 바꾼다. "Panda 가 실제로 간 자세를 Mirobot 절대 좌표로 보내는" 경로로 9/17~9/28 실물에서 이미 검증했다
([../W3/CONTROL.md](../W3/README.md#doc-control) 4절 — LIBERO → Mirobot 은 action 차이의 영향을 받지 않는다).


<a name="doc-action-meaning--1-3-왜-번역기가-필요한가--곱하기로는-안-된다"></a>

#### 1-3. 왜 번역기가 필요한가 — 곱하기로는 안 된다

"Panda 는 26% 만 가니 action 에 0.26 을 곱해 Mirobot 에 주자" 는 **틀린다.** Panda 의 한 스텝 이동은 action 크기만이 아니라
**지금 속도**에 달려 있기 때문이다 (spring-damper).

| 같은 action `Δx = 0.5` | Panda 가 간 거리 |
|---|---|
| 20스텝 계속 준다 | 스텝당 **약 6.5mm** — 속도가 붙은 뒤 |
| 한 번만 주고 그다음은 0 | 모두 합쳐 **5.9mm** 에서 선다 |

같은 첫 스텝이라도 앞뒤에 무엇이 오느냐에 따라 결과가 다르다. 그래서 번역기는 **속도를 기억하면서** 스텝을 따라가야 하고,
chunk 가 바뀌어도 그 속도를 이어받아야 한다.

**번역기는 서버의 시뮬 Panda 로 한다 (1-9).** 아래 **가상 spring-damper** 는 시뮬 Panda 를 통째로 돌리지 않고 컨트롤러만 흉내 내는
계산이다 — 가벼운 대안·검산용으로 둔다.

```
매 스텝 (0.05초)
  목표   = 현재 + action × (0.05 m, 0.5 rad)          robosuite control_utils.py:135
  가속도 = kp × (목표 − 현재) − kd × 속도              kp = 150, kd ≈ 24.5  (osc.py:158,319)
  → 0.05초 동안 적분해 다음 위치·속도
```

실제 OSC 는 팔의 질량 행렬까지 쓰므로 이 계산은 **근사**다. 얼마나 맞는지는 아직 모른다 (1-7).


<a name="doc-action-meaning--1-4-학습할-때--라벨도-panda-식이어야-한다"></a>

#### 1-4. 학습할 때 — 라벨도 Panda 식이어야 한다

Mirobot 카메라 그림은 LIBERO 와 다르니 **fine-tuning 은 action 번역에서도 한다.** 그때 Mirobot 데모의 action 라벨을
**"Panda 가 이 궤적을 따라가려면 받았어야 할 action"** 으로 만들어야 모델이 배운 의미가 유지된다.

| 라벨 만드는 법 | 장점 | 걸리는 것 |
|---|---|---|
| 시뮬 Panda 로 Mirobot 궤적을 따라가게 하며 action 을 기록 — **`tools/libero_follow.py` 가 이미 한다** (Mirobot 궤적 → 시뮬 Panda 재생 도구) | 진짜 OSC 반응이다 | **시간축이 안 맞는다** — 도착을 확인하고 넘어가는 방식이라 스텝이 Mirobot 기록과 다르다. 카메라 그림과 짝지으려면 다시 맞춰야 한다 |
| 가상 spring-damper 를 **거꾸로** 푼다 — 기록된 자세열(20Hz 로 다시 뽑은 것)에서 "다음 자세로 가게 하는 action" 을 계산 | 시간축이 그대로다 | 모형이 근사다 |

**라벨과 실행에 같은 모형을 쓰면 서로 맞는다.** 모형이 실제 OSC 와 조금 달라도, 라벨을 만든 모형과 실행 때 번역하는 모형이 같으면
우리 파이프라인 안에서는 일관된다. 모형이 정확할수록 LIBERO 에서 배운 것을 더 살린다.

**정함 (9/30) — 시뮬 Panda 로 따라가게 해서 라벨을 만든다.** 진짜 OSC 반응을 그대로 쓰는 쪽이다. 대신 따라가는 방식을 바꾼다.

```
Mirobot 데모 (실물) — 카메라 그림 + 타임스탬프 찍힌 자세 기록
        │ 자세 기록을 0.05초 격자에 맞춘다 (가장 가까운 기록, 또는 앞뒤 기록 사이 짧은 보간)
        │ 좌표 변환 → Panda 목표
        ▼
시뮬 Panda — 스텝 k 의 목표 = "k × 0.05초 시점의 Mirobot 자세"   ← 시간이 되면 다음으로
        │ 매 스텝 준 action 을 기록
        ▼
학습 한 칸 = (k × 0.05초의 Mirobot 카메라 그림, 그때의 Mirobot 상태를 Panda 형식으로, 스텝 k 의 action)
```

- **"도착하면 다음으로" 가 아니라 "시간이 되면 다음으로"** — 지금 `libero_follow` 는 waypoint 마다 도착을 확인한다.
  그러면 Mirobot 이 멈추지 않은 구간에도 라벨에 멈칫거림이 찍히고, 스텝이 카메라 그림과 짝지어지지 않는다.
  시간 기준으로 절대 목표를 따라가며 action 으로 바꾸는 것은 MimicGen 이 정해진 자세열을 재생하는 방식과 같다 ([../W3/CONTROL.md](../W3/README.md#doc-control) 3절)
- **0.05초는 action 번역에서 고정이다** — LIBERO policy 는 "action 하나 = 0.05초" 로 배웠다. 간격을 바꾸면 같은 action 이 다르게 움직인다
  (0.1초면 스프링이 두 배 오래 당긴다). **LIBERO 쪽 주기를 Mirobot 에 맞추는 것은 action 뜻을 바꾸는 일이라 action 재학습에 해당한다**
- **Mirobot 기록이 20Hz 여도 격자 맞추기는 필요하다** — Hz 는 평균이고 기록 하나하나의 시각은 흔들린다. 그래서 필요한 조건은
  "정확히 20Hz" 가 아니라 **(1) 기록마다 타임스탬프, (2) 20Hz 보다 촘촘하게** 다
  - 이미 대비돼 있는 것 — `tools/run_gcode.py --stream` 이 `?` 응답마다 `t_s` 를 남기고 20Hz 고정 격자로 묻는다
  - 아직 안 된 것 — 고친 코드로 실물 Hz 를 안 쟀다 (9/21 의 9.3Hz 는 기록 간격 버그였다, `run_gcode.py:115-118`).
    그리고 **카메라와 로봇 기록의 시계가 다르다** — 로봇은 `perf_counter`, 카메라(`robot/camera_bridge.py`)는 `time.time()`.
    같은 격자에 맞추려면 같은 시계로 찍어야 한다


<a name="doc-action-meaning--1-5-얻는-것"></a>

#### 1-5. 얻는 것

- **모델이 배운 action 의 의미가 그대로다.** LIBERO 에서 배운 "어떻게 다가가서 집는가" 가 action 수준까지 살아 있을 수 있다
- **정규화 통계도 LIBERO 것을 그대로 쓸 수 있다** — 라벨이 같은 의미라 범위도 비슷할 것이다 (벗어나는지 확인)
- **시뮬 Panda 데이터를 변환 없이 섞을 수 있다** — action 뜻이 같으므로, 실물 Mirobot 데모에 **우리 task 를 LIBERO 에 만들어 Panda 로 뽑은
  롤아웃**을 더해 학습할 수 있다. 실물 데모를 덜 모아도 된다
  - 선례 — Sim-and-Real Co-Training ([arXiv 2503.24361](https://arxiv.org/abs/2503.24361)): 실물 데모(태스크당 20~50)에 닮은 시뮬 데이터를 섞어
    실물 성공률이 평균 38% 올랐다. 조건은 task 정의·성공 기준을 같게, 카메라 위치를 맞추고, 섞는 비율을 조정할 것
  - 걸리는 것 — 시뮬 장면을 **Mirobot 도달 범위(약 315mm)에 맞춰** 만들어야 한다. 실물·시뮬 개수와 비율은 그 작업 때 실험으로 정한다
  - 그래서 action 번역이라면 **LIBERO 에 만든 우리 task 장면**(②·③ 공통)으로 데이터까지 만들 수 있다 — 시뮬에 Mirobot 모델 없이 Panda 로 뽑는다


<a name="doc-action-meaning--1-6-치르는-것"></a>

#### 1-6. 치르는 것

- **번역기가 하나 더 들어간다** — 매 chunk 시뮬 Panda 를 돌린다. **policy 추론과 같은 서버에서** 하므로 로봇 노트북에는 robosuite 가 필요 없다 (1-9)
  - 시뮬 Panda 와 실물 Mirobot 이 **어긋나지 않게 맞추는 일**이 생긴다 — Mirobot 이 클램핑 등으로 번역된 자리에 못 가면, 다음 chunk 전에
    시뮬 Panda 를 Mirobot 의 실제 자세로 다시 데려다 놓아야 한다
- **오차가 겹친다** — 좌표 변환(0.3mm 급, 검증됨) + Mirobot `L` ±5mm. 번역기는 진짜 OSC 라 근사가 아니다 (가상 spring-damper 를 쓰면 근사가 하나 더)
- **입력도 Panda 형식이어야 한다** — proprio 손가락 2칸을 Mirobot 서보 1개에서 만들어야 한다 (미정)
- **속도가 안 맞을 수 있다** — 번역된 16자리는 Panda 의 20Hz 간격이다. Mirobot 이 그 속도로 명령을 받아 따라가는지 **아직 모른다.**
  9/21 `--stream` 기록이 9.3Hz 였던 것은 Mirobot 한계가 아니라 기록 간격 버그였고 고쳤다 — 고친 뒤 실물에서는 아직 안 쟀다
  (`tools/run_gcode.py:115-118`. 9/13 `move_and_poll` 은 77Hz). 늦으면 chunk 가 0.8초보다 길어져 다음 관측이 밀린다.
  못 따라가면 번역기는 20Hz 로 계산하고 Mirobot 에는 두 번에 한 번만 보낸다
  → [CHECKLIST.md](#doc-checklist) 8절 timestep 질문
- **Mirobot 에 Panda 의 버릇을 입힌다** — Mirobot 은 목표에 딱 서는 로봇인데, 번역기를 거치면 "목표를 앞에 두고 조금씩 따라가는"
  Panda 의 움직임을 흉내 낸다. 부드러워지는 장점일 수도, 불필요한 우회일 수도 있다
- **도달 범위** — Panda 식 목표가 Mirobot 약 315mm 를 넘을 수 있다. 번역 뒤 클램핑이 필요하다


<a name="doc-action-meaning--1-7-실물-없이-확인할-수-있는-것"></a>

#### 1-7. 실물 없이 확인할 수 있는 것

- **번역기 → 좌표 변환 → G-code 를 끝까지 (서버)** — action chunk 를 시뮬 Panda 에 넣고, 읽은 자세를 좌표 변환해 Mirobot 명령이 범위 안에
  나오는지 본다 (`--dry-run`). action 은 `data/follow/*.jsonl` 에 기록된 것을 쓰면 된다 → [CHECKLIST.md](#doc-checklist) 2-4, 7-1
- (대안을 쓸 때만) **가상 spring-damper 가 시뮬 Panda 와 맞는가** — 같은 기록의 action 을 모형에 넣어 예측한 위치를 기록된 `eef_pos` 와 댄다


<a name="doc-action-meaning--1-8-선례--mirage-930-조사"></a>

#### 1-8. 선례 — Mirage (9/30 조사)

**우리와 같은 출발점에서 action 번역과 같은 방법을 썼다** ([Mirage, arXiv 2402.19249](https://arxiv.org/abs/2402.19249), RSS 2024).

| | Mirage | 우리 |
|---|---|---|
| 출발 policy | robosuite Franka Panda, **OSC 변화량** action | LIBERO Panda (robosuite OSC), 같다 |
| 옮긴 곳 | UR5e · IIWA · Kinova · Sawyer (시뮬), UR5 (실물) | Mirobot (실물) |
| 번역기 | 논문은 **forward dynamics 모형**이라 적었지만, 공개 코드의 시뮬 실험은 **robosuite 안의 Franka 를 옆에서 돌려** 그 손 자세를 넘긴다 (1-9) | 시뮬 Panda (robosuite) — 같다 |
| 실행 | 번역된 자세를 좌표계 변환해 **blocking 제어**(가서 멈춘다)로 간다 | Mirobot `G0` 도 가서 멈춘다 |
| 그림 | cross-painting — Panda 를 그려 넣어 fine-tuning 없이 옮긴다 | Mirobot 그림으로 fine-tuning 한다 |

- **번역기가 필요하다는 실험** — 변화량을 대상 로봇에 그대로 주면(non-blocking) Stack 이 **95% → 36%**, Can 이 98% → 87% 로 떨어졌다
- **"가서 멈추는" 실행으로 됐다** — Mirobot 이 20Hz 를 못 따라가도, 스텝마다 도착하고 넘어가는 실행이 선택지로 남는다 (1-6)
- **한계** — 논문이 "blocking OSC 로 실행하므로 준정적(quasistatic) 작업에 가장 맞는다" 고 적었다. 우리 블록 → 그릇 task 는 여기에 든다


<a name="doc-action-meaning--1-9-번역기--서버의-시뮬-panda-로-한다-930"></a>

#### 1-9. 번역기 — 서버의 시뮬 Panda 로 한다 (9/30)

**떼어 쓸 번역기 라이브러리는 없다.** Mirage 공개 코드([BerkeleyAutomation/mirage](https://github.com/BerkeleyAutomation/mirage), 마지막 커밋 2024-04)는
ROS 2 · Gazebo · 자체 수정 robosuite 를 통째로 요구하는 실험 틀이고, 논문의 forward dynamics 모형 파일은 저장소에 없으며, 최상위에 LICENSE 가 없다.

**그런데 그 코드가 실제로 번역하는 방식이 답이다** — `mirage/benchmark/robosuite/evaluate_policy_demo_source_robot_server.py` 에서
Source Robot(Franka)을 robosuite 안에서 policy action 그대로 실행하고(OSC, non-blocking), 그 손 자세(`compute_eef_pose`)를 Target Robot 에
넘겨 blocking 으로 가게 한다. **번역기가 따로 있는 게 아니라 시뮬 Panda 를 옆에서 같이 돌린 것**이다.

```
서버   policy ─▶ action 16개 ─▶ 시뮬 Panda (robosuite 1.4.0 OSC, LIBERO 학습 때와 같다) ─▶ 스텝마다 손 자세
                                                                                           │ 좌표 변환
로봇 노트북                                                                          Mirobot G0 ◀┘
```

- **배포된 코드를 쓴다** — robosuite 자체다. 서버에 이미 있고, OSC 가 진짜 Panda 반응이라 근사가 없다
- **서버에서 돌린다** — policy 추론이 어차피 서버에 있으니 시뮬 Panda 도 옆에서 돌린다. 로봇 노트북에는 robosuite 가 필요 없다
- **새로 짤 것은 연결 코드뿐** — action 을 시뮬 Panda 에 넣고 손 자세를 읽어 좌표 변환으로 넘긴다. `tools/libero_follow.py` 가 이미 비슷한 일을 한다
- **맞춰 둘 것** — 시뮬 Panda 와 실물 Mirobot 이 어긋나면(클램핑, 도달 실패) 다음 chunk 전에 시뮬 Panda 를 Mirobot 의 실제 자세로 다시 데려다 놓는다
- **가상 spring-damper 는 대안·검산용** — 로봇 노트북 단독으로 돌려야 할 일이 생기거나 속도가 문제일 때

---


<a name="doc-action-meaning--2-action-재학습-나--fine-tuning-에서-다시-배운다"></a>

### 2. action 재학습 (나) — fine-tuning 에서 다시 배운다


<a name="doc-action-meaning--2-1-한-줄로"></a>

#### 2-1. 한 줄로

**Mirobot 데모에서 "Mirobot 이 실제로 어떻게 움직였나" 를 그대로 정답으로 삼아, action 의 뜻을 새로 가르친다.**

```
학습   Mirobot 실물 데모 ── 카메라 그림 + 타임스탬프 찍힌 자세 기록
             │ 기록에서 바로 라벨을 뽑는다                          ← 시뮬 Panda 불필요
             ▼
       (그림, 상태, Mirobot 식 action) 으로 LIBERO policy 를 fine-tuning

실행   모델 ──▶ action 16개 (Mirobot 식) ──▶ Mirobot G0             ← 번역기 없음
```


<a name="doc-action-meaning--2-2-출발-가중치는-같다--libero-에서-무엇이-남나"></a>

#### 2-2. 출발 가중치는 같다 — LIBERO 에서 무엇이 남나

**action 재학습도 `Cosmos-Policy-LIBERO-Predict2-2B` 에서 출발한다.** 가중치를 버리는 것이 아니라 action 의 뜻 부분만 덮어쓴다.

| LIBERO 에서 배운 것 | action 번역 | action 재학습 |
|---|---|---|
| 입력 배열 (카메라 2대 + proprio + action + 미래 + value 의 9칸) | 쓴다 | 쓴다 |
| 탁상 장면을 보는 눈, 물체 위치 파악 | 쓴다 | 쓴다 |
| 문장으로 대상 고르기 | 쓴다 | 쓴다 |
| action 이 16스텝짜리 7차원 흐름이라는 틀 | 쓴다 | 쓴다 |
| **action 숫자의 뜻** (Panda 식 "목표를 여기 잡아라") | 쓴다 | **덮어쓴다** |

뜻을 덮어써도 사전학습 이득이 남을 수 있다는 선례가 OpenVLA-OFT 다 ([CHECKPOINT.md](#doc-checkpoint) 4절).


<a name="doc-action-meaning--2-3-mirobot-식-action-의-후보"></a>

#### 2-3. Mirobot 식 action 의 후보

| 후보 | 뜻 | Mirobot 에 줄 때 | 특징 |
|---|---|---|---|
| **다음 스텝의 절대 자세** | "다음엔 여기로 가" | 그대로 `G0` | 목표가 늘 절대 좌표라 오차가 쌓이지 않는다. LIBERO 가 배운 모양(변화량)과는 가장 멀다 |
| **스텝 사이 자세 차** | "이번 스텝에 이만큼 움직여" | 현재 + 차 → `G0` | LIBERO 와 모양이 같다(Δx…Δrz). chunk 안에서 차를 이어 더하니 오차가 쌓일 수 있다 |
| **다음 waypoint 자세** | "다음 경유점은 여기" | 그대로 `G0` | 스크립트 궤적과 잘 맞지만 "한 action = 한 스텝" 틀과 맞지 않는다 |

둘째 후보는 겉모양이 action 번역과 같아 헷갈리기 쉽다. action 번역의 `Δx` 는 "목표를 25mm 앞에 잡아라"(Panda 는 6.5mm 간다)이고,
action 재학습의 `Δx` 는 "6.5mm 움직여라"(Mirobot 은 정말 6.5mm 간다)다.


<a name="doc-action-meaning--2-4-시뮬-panda-데이터는--자세만-옮겨-쓴다"></a>

#### 2-4. 시뮬 Panda 데이터는 — 자세만 옮겨 쓴다

action 재학습의 라벨은 "어디로 갔나" 에서 뽑으므로, 시뮬 Panda 롤아웃에서 **action 은 버리고 실제로 간 자세만** 좌표 변환으로 옮겨 라벨을 새로 만든다.

- **Mirobot 이 갈 수 있는 자세인지 걸러야 한다** — Panda 는 관절이 7개라 Mirobot(6개, J5 `+30°` 까지)이 못 가는 자세도 간다
- **움직이는 버릇이 섞인다** — 시뮬 자세열에는 Panda 가 스프링으로 다가가는 속도 변화가 찍혀 있고, 실물 데모는 스텝 모터의 움직임이다
- **그림 차이는 action 번역과 같다**

버릇이 섞이지 않게 하려면 시뮬 장면에 **Mirobot 시뮬 모델**을 세워 뽑아야 한다. 그 모델은 없고 새로 만들어야 한다 —
URDF 변환, 그리퍼 모델(URDF 에 없다), 질량·관절 한계 수정, robosuite 등록 ([CHECKLIST.md](#doc-checklist) 4-1·4-2).


<a name="doc-action-meaning--3-나란히-놓으면"></a>

### 3. 나란히 놓으면

| | action 번역 | action 재학습 |
|---|---|---|
| 출발 가중치 | LIBERO policy | LIBERO policy (같다) |
| action 의 뜻 | Panda 식을 **유지** | Mirobot 식으로 **덮어쓴다** |
| LIBERO 에서 가져가는 것 | 다섯 줄 모두 (2-2) | 넷 — action 의 뜻은 다시 배운다 |
| 학습 라벨 | 시뮬 Panda 로 만든다 — "시간이 되면 다음으로" 따라가기 (1-4) | Mirobot 기록에서 바로 |
| 실행 경로 | 번역기 → 좌표 변환 → Mirobot | 바로 Mirobot |
| 새로 만들 코드 | 번역기, `libero_follow` 시간 기준 모드 | 라벨 뽑는 코드 |
| **시뮬 Panda 데이터** | **그대로 섞는다** (1-5) | 자세만 옮겨 라벨을 새로. 도달·관절 거르기, 버릇이 섞인다 (2-4) |
| **Mirobot 시뮬 모델** | **필요 없다** — 시뮬에는 Panda | 시뮬 데이터를 제대로 쓰거나 시뮬 평가를 하려면 **필요하다** |
| 스텝 간격 | 0.05초 **고정** | 우리가 정한다 |
| 오차가 끼는 곳 | 좌표 변환 + `L` ±5mm + 시뮬 Panda 와 실물의 어긋남 (번역기는 진짜 OSC, 1-9) | 좌표 변환 + `L` ±5mm |
| proprio | Panda 형식 — 손가락 2칸 ← 서보 1개 대응 필요 | Mirobot 형식으로 둘 수도 있다 |
| 정규화 통계 | LIBERO 것을 쓸 수 있다 | Mirobot 데이터로 새로 |
| 선례 | **Mirage** (RSS 2024) — robosuite Panda 의 OSC 변화량 policy 를 다른 팔로 옮겼다 (1-8) | OpenVLA-OFT (뜻을 덮어쓴 fine-tuning) |
| Mirobot 이 20Hz 를 못 따라가면 | 번역기는 20Hz, Mirobot 에는 솎아서 보낸다 | 간격을 Mirobot 에 맞춘다 |


<a name="doc-action-meaning--4-판단"></a>

### 4. 판단

**action 번역으로 간다 (9/30).**

1. **Mirobot 시뮬 모델을 만들지 않는다** — 새로 만드는 비용(그리퍼 모델부터)을 들이지 않기로 했다. action 번역은 시뮬에 Panda 를 그대로 세운다
2. **시뮬 Panda 데이터를 그대로 섞을 수 있다** — LIBERO 에 만들 우리 task 장면(②·③ 공통)에서 Panda 로 데이터를 뽑아 실물 데모를 보탤 수 있다
3. **LIBERO 에서 배운 것을 다섯 줄 모두 쓴다**
4. **같은 출발점(robosuite Panda OSC)에서 같은 방법으로 다른 팔에 옮긴 선례가 있다** — Mirage (1-8)

**다시 볼 조건**

- **시뮬 Panda 와 실물 Mirobot 이 자꾸 어긋날 때** — 번역된 자리에 Mirobot 이 못 가는 일(도달 범위·관절 한계)이 잦으면 동기화가 무너진다
  ([CHECKLIST.md](#doc-checklist) 2-4, 7-1). 번역기 자체는 robosuite OSC 라 Panda 반응과 어긋나지 않는다 (1-9)
- **Mirobot 이 20Hz 에 한참 못 미쳐** 솎아 보내기로도 움직임이 무너질 때 ([CHECKLIST.md](#doc-checklist) 7-2)

**action 번역을 제대로 했는데도 성능이 나쁠 때의 순서** — Mirage 의 95% → 36% 는 **번역기를 뺐을 때**의 숫자라 action 번역의 근거다 (1-8).
그래도 action 번역이 기대만큼 안 되면 아래 순서로 본다.

1. **번역기와 동기화를 고친다** — 시뮬 Panda 와 실물 Mirobot 이 어긋나는 지점을 찾는다 (1-9 맞춰 둘 것)
2. **실행을 바꾼다** — 스텝마다 도착을 확인하고 넘어간다 (Mirage 의 blocking 실행)
3. **그래도 안 되면 action 재학습** — 실물 데모만 쓰면 action 재학습도 Mirobot 시뮬 모델 없이 된다. 대신 시뮬 Panda 데이터를 섞는 이점은 잃는다

**따라 바뀌는 것**

- 번역기 확인이 "action 번역이 남을 때만" 에서 **반드시 할 것**이 된다 — 9/30 에 번역기를 시뮬 Panda 로 정해, 확인할 것은
  **action → 시뮬 Panda → 좌표 변환 → G-code 가 끝까지 도는지**다 (1-7, 1-9)
- ② 의 **로봇 모델 작업이 필요 없어진다** — ②·③ 은 장면을 어떻게 만드나만 남는다
- **시뮬 Panda 궤적이 Mirobot 이 갈 수 있는 자세인지는 따로 거른다.** 지금 도구는 수평 거리만 본다
  (`tools/run_gcode.py:56`, 280mm 경고). 관절 한계(J5 `+30°` 등)까지 보려면 Mirobot 역기구학 계산이 필요하다 — 시뮬 모델이 아니라 계산식이다

---


<a name="doc-action-meaning--관련-문서"></a>

### 관련 문서

- [CHECKLIST.md](#doc-checklist) — 2-1 같은 action 다른 움직임, 2-4·2-5·2-6 작업 목록
- [CHECKPOINT.md](#doc-checkpoint) — 출발 가중치 (LIBERO policy)
- [../W3/CONTROL.md](../W3/README.md#doc-control) — 두 로봇이 명령을 받아 움직이는 방식, Panda 를 목표까지 보내는 세 방식(3절), LIBERO → Mirobot 경로(4절)
- [../W3/LIBERO_AXES.md](../W3/README.md#doc-libero-axes) 2·3절 — action 대비 실제 이동 측정

---

<a name="doc-checkpoint"></a>

## 출발 가중치 LIBERO policy 냐 video model 이냐


> **설계** · 확인 2026-09-30 · **갱신 2026-10-01** · 기준 `cosmos-policy@18a2acc`, 논문 arXiv 2601.16163v1, HuggingFace 모델 카드(9/30)
> fine-tuning 을 시작할 가중치 두 후보(`Cosmos-Policy-LIBERO-Predict2-2B`, `Cosmos-Predict2-2B-Video2World`)가 무엇이고 어떻게 다른지, 우리는 어느 쪽에서 출발하는지.

작업 목록은 [CHECKLIST.md](#doc-checklist) 2-3절이다. 여기는 **비교와 판단의 근거**를 둔다.
코드 경로는 `cosmos-policy/cosmos_policy/` 기준, 논문은 `papers/cosmos.pdf` ([../PAPERS.md](../PAPERS.md)).


<a name="doc-checkpoint--0-결론-먼저"></a>

### 0. 결론 먼저

**`Cosmos-Policy-LIBERO-Predict2-2B` 에서 출발한다. `Cosmos-Predict2-2B-Video2World` 는 대안으로 둔다.**

1. **입력 배열이 우리 구성과 같다** — 카메라 2대(3인칭 1 + 손목 1) + proprio + 문장. video model 에서 출발하면 이 배열부터 배워야 한다
2. **탁상 조작을 이미 안다** — 150개(계획서 6절)라는 적은 데이터에서는 가까운 데서 출발하는 편이 유리할 것이다
3. **action 의미가 달라도 사전학습 이득이 남는다는 선례가 있다** — OpenVLA-OFT (4절)

**걸리는 것** — 이 모델이 배운 action·proprio 는 Panda 기준이다. 유지할지(action 번역) 덮어쓸지(action 재학습)는 [ACTION_MEANING.md](#doc-action-meaning) 에서 정했다 — **action 번역** (9/30).
**어느 쪽이든 먼저 풀 것** — HF 에서 video model 저장소 약관 동의. tokenizer 가 거기 있어서 LIBERO 에서 출발해도 필요하다 (6절).

---


<a name="doc-checkpoint--1-두-가중치는-무엇인가"></a>

### 1. 두 가중치는 무엇인가

**구조는 같고 가중치만 다르다.** LIBERO policy 는 video model 을 구조 변경 없이 fine-tuning 한 것이다 (논문 4절, "no architectural changes").

```
Cosmos-Predict2-2B-Video2World ──── LIBERO 데모로 전체 fine-tuning ────▶ Cosmos-Policy-LIBERO-Predict2-2B
  영상 생성 모델                     H100 64장 · 48시간 · 40K step           로봇 policy
  그림 + 문장 → 이어지는 영상                                                 그림 2장 + proprio + 문장
                                                                              → action 16개 + 미래 그림 + value
```


<a name="doc-checkpoint--1-1-cosmos-predict2-2b-video2world--영상-생성-모델"></a>

#### 1-1. `Cosmos-Predict2-2B-Video2World` — 영상 생성 모델

| | |
|---|---|
| 무엇 | latent video diffusion model — **시작 그림과 문장을 받아 이어지는 짧은 영상을 만든다** (논문 3절) |
| 구성 | 2B diffusion transformer(DiT) + Wan2.1 VAE tokenizer(그림 ↔ latent) + T5-XXL(문장) |
| 변형 | 480p/720p × 10/16fps. cosmos-policy 는 **`model-480p-16fps.pt`** 를 초기값으로 쓴다 (`config/experiment/cosmos_policy_experiment_configs.py:148`) |
| 로봇 | **본 적 없다** — action·proprio·value 라는 개념이 없다 |
| 라이선스 | NVIDIA Open Model License (상업 이용 가능) |
| 접근 | **gated** — HF 에서 연락처 공유에 동의해야 받는다 (모델 카드) |


<a name="doc-checkpoint--1-2-cosmos-policy-libero-predict2-2b--libero-로봇-policy"></a>

#### 1-2. `Cosmos-Policy-LIBERO-Predict2-2B` — LIBERO 로봇 policy

| | |
|---|---|
| 무엇 | 위 모델을 LIBERO 네 suite 데모(suite 당 500개)로 **전체 가중치** fine-tuning 한 policy. 실패 데모(10~20%)는 policy 학습에서 뺐다 (논문 5.1절) |
| 입력 | 3인칭(agentview)·손목(eye-in-hand) **224×224** 각 1장, **proprio 9차원**(그리퍼 2 + eef 위치 3 + 쿼터니언 4), 문장 |
| 출력 | **action 16 × 7**(Panda OSC 변화량 6 + 그리퍼 1), 16스텝 뒤의 두 카메라 그림과 proprio, value |
| latent 배열 | blank · proprio · wrist · primary · action · 미래 proprio · 미래 wrist · 미래 primary · value — **9칸** (`cosmos_policy_experiment_configs.py:116`) |
| 학습 | 40K step, H100 64장, global batch 1920, 48시간 (논문 A.2.2) |
| 성능 | LIBERO 평균 **98.5%** |
| 추론 | GPU 1장 6.8GB (모델 카드). H100 에서 chunk 하나에 0.61초 (논문 A.4.2) |
| 라이선스 | NVIDIA One-Way Noncommercial (NSCLv1) — **연구용**. 우리 용도에는 문제없다 |
| 파일 | 가중치 3.7GB + T5 임베딩 + action 정규화 통계 ([../MODELS.md](../MODELS.md)) |

---


<a name="doc-checkpoint--2-나란히-놓으면"></a>

### 2. 나란히 놓으면

| | LIBERO policy | video model |
|---|---|---|
| 배운 것 | 영상 + **Panda 조작** (action 까지) | **영상만** |
| action | Panda OSC 변화량으로 배웠다 — 한 스텝에 목표의 약 26%만 간다 ([CHECKLIST.md](#doc-checklist) 2-1) | 모른다 |
| 입력 배열 | **9칸 — 카메라 2대. 우리와 같다** | 없다 — 데이터에 맞춰 새로 배운다 |
| 장면 | 탁상 조작 (Spatial·Object·Goal·Long) | 일반 영상 |
| 문장 ↔ 물체 | "X 를 집어 바구니에" 를 이미 배웠다 (LIBERO-Object) | 없다 |
| step 당 학습 비용 | **같다** — 구조가 같다 | 같다 |
| 필요한 step 수 | 적을 것으로 **예상** — 확인 안 됨 | 논문의 새 로봇 경로. ALOHA 185개에 H100 8장 · 48시간 · 50K step (논문 A.2.4) |
| 선례 | Cosmos 안에는 없다. VLA 전반에는 있다 (4절) | 논문의 세 checkpoint 전부 (실물 ALOHA 포함) |
| 라이선스 | 연구용 | 상업 가능 |
| 접근 | 모델 카드상 gated 아님. 단 tokenizer 는 video model 저장소에서 받는다 (6절) | gated |

---


<a name="doc-checkpoint--3-우리-프로젝트에서--얻는-것과-잃는-것"></a>

### 3. 우리 프로젝트에서 — 얻는 것과 잃는 것


<a name="doc-checkpoint--libero-policy-에서-출발하면"></a>

#### LIBERO policy 에서 출발하면

- **얻는 것**
  - 입력 배열이 우리 구성(고정 카메라 1 + 손목 1)과 같다. ALOHA·RoboCasa 는 카메라 3대라 11칸이다
  - 탁상에서 물체를 집어 옮기는 영상과, 문장으로 대상을 고르는 구조를 이미 안다 — 우리 task(색 블록 → 그릇, 계획서 5절)가 LIBERO-Object 를 본떴다
  - 7차원 action 틀이 같다
- **잃는 것 / 걸리는 것**
  - action 의미가 Panda 기준이다 — 같은 값이 Mirobot 에서는 약 4배 크게 움직인다 ([CHECKLIST.md](#doc-checklist) 2-1)
  - proprio 도 Panda 기준(파지점 위치 + 쿼터니언 + 손가락 2칸)이다. 위치·자세는 좌표 변환(`common/workspace.py`·`rotation.py`)으로 만들 수 있다 (파지점 기준, 9/30 회신). 손가락 2칸 vs Mirobot 서보 1개는 아직 정해지지 않았다
  - 정규화 통계는 어느 쪽이든 Mirobot 데이터로 새로 잡는다 — LIBERO 통계를 그대로 쓰는 것은 action 번역뿐이다


<a name="doc-checkpoint--video-model-에서-출발하면"></a>

#### video model 에서 출발하면

- **얻는 것** — Panda 습관이 없다. 논문이 새 로봇마다 쓴 경로 그대로다
- **잃는 것** — 입력 배열, 탁상 조작, 문장-물체 대응을 **우리 데이터 150개로** 처음부터 배워야 한다.
  ALOHA 는 185개로 됐지만 H100 8장 48시간이 들었다. 우리 GPU 는 24GB 공유다 (계획서 2절)

---


<a name="doc-checkpoint--4-선례--action-의미가-다른-로봇으로-옮긴-경우"></a>

### 4. 선례 — action 의미가 다른 로봇으로 옮긴 경우

**OpenVLA-OFT** ([arXiv 2502.19645](https://arxiv.org/abs/2502.19645)) — Cosmos Policy 코드의 뿌리다 (`constants.py` 머리말).

| | 사전학습 (OpenVLA) | fine-tuning 대상 (ALOHA) |
|---|---|---|
| 팔 | 단일 | 양팔 |
| 카메라 | 3인칭 1대 | 3대 |
| proprio | 없음 | 관절 14차원 |
| 제어 | 3~10Hz | 25Hz |
| action | **상대 end-effector** | **절대 관절각** |

이렇게 다 다른데도 태스크당 20~300 데모로 fine-tuning 해 **처음부터 학습한 ACT·Diffusion Policy 보다 높았다.**
→ action 의미를 덮어써도(우리의 action 재학습) 사전학습 이득이 남을 수 있다.

**Cosmos Policy 안에서는 선례가 없다** — 세 checkpoint 모두 video model 에서 따로 출발했고, 공식 문서에도 새 로봇을
어느 checkpoint 에서 시작하라는 안내가 없다. OpenVLA-OFT 는 action 을 MLP head 로 내고 Cosmos 는 latent 에 채우므로,
**구조가 달라 그대로 옮겨지는 근거는 아니다.**

---


<a name="doc-checkpoint--5-판단과-바꿀-조건"></a>

### 5. 판단과 바꿀 조건

**LIBERO policy 에서 출발한다.** 근거는 0절 세 가지.

**확인 못 한 것** — "가까운 데서 출발하니 덜 든다" 는 예상이다. 확인하려면 계획서의 W3 게이트(학습 소요 역산)를 돌려야 한다.

**video model 로 바꿀 조건** — 아래가 보이면 다시 본다. 판단은 **같은 데이터, 같은 step 수**로 두 출발점을 나란히 돌려 비교할 때만 공정하다.

- fine-tuning 뒤에도 Panda 식 움직임(목표를 앞에 두고 조금씩 따라가는 버릇)이 남아 Mirobot 에서 지워지지 않는다
- 같은 step 에서 action loss 가 video model 출발보다 늦게 내려간다

---


<a name="doc-checkpoint--6-먼저-풀-것--hf-접근"></a>

### 6. 먼저 풀 것 — HF 접근

**tokenizer 가 video model 저장소에 있다.** LIBERO policy 에서 출발해도 코드가 그림 ↔ latent 변환기(Wan2.1 VAE)를
`nvidia/Cosmos-Predict2-2B-Video2World/tokenizer/` 에서 받는다 (`config/defaults/tokenizer.py:27`, `tokenizers/wan2pt1.py:208,211`).
이 저장소는 gated 다 (1-1).

- **9/28 의 `GatedRepoError: 401` 은 이 tokenizer 에서 났을 가능성이 있다** — 추정이다. LIBERO policy 모델 카드에는 gated 표시가 없다.
  [../W4/CHECKLIST.md](../W4/README.md#doc-checklist) 9절 곁가지는 "LIBERO policy 가 gated" 로 적었는데, 서버 로그(`codex_robot_icl_20260928/summary.json`)에서 **어느 파일을 받다 막혔는지** 확인한다
- **할 일** — HF 계정으로 video model 저장소 약관에 동의하고, 서버에 토큰을 둔다. 어느 출발점이든 이게 먼저다

**→ 확인하고 풀었다 (10/1).**

- **추정이 맞았다** — 9/28 로그(`codex_robot_icl_20260928/summary.json`, 10/5 에 저장소에서 지워졌다 — 필요한 내용은 이 절에 옮겨 적었다)의 막힌 주소는
  `…/Cosmos-Predict2-2B-Video2World/resolve/main/tokenizer/tokenizer.pth` 다
- **원인은 승인이 아니라 로그인이었다** — 서버에 토큰이 아예 없었다(`~/.cache/huggingface/token` 없음, `HF_TOKEN` 없음).
  저장소는 `gated="auto"` 라 약관 동의 즉시 열린다. LIBERO policy 는 `gated=False`
- 약관 동의 + `huggingface-cli login` 뒤 tokenizer(507.6MB)를 받았다
- **policy 를 실제로 돌리면 받는 것은 셋**이다 — 출발 가중치 3.7GB, tokenizer 0.5GB, 베이스 `model-480p-16fps.pt` 3.9GB.
  `…libero__inference_only` config 가 베이스 video model 을 먼저 세우고 그 위에 policy 가중치를 얹는다
- 그 뒤 LIBERO-Spatial 10태스크 × 1회 **10/10** — [PIPELINE.md](#doc-pipeline) 3-2

---


<a name="doc-checkpoint--관련-문서"></a>

### 관련 문서

- [CHECKLIST.md](#doc-checklist) — 2-3 이 이 문서의 작업 목록, 2-4·2-5 가 action 번역·재학습, 7절 곁가지가 HF 접근
- [../MODELS.md](../MODELS.md) — 가중치 받는 법, 캐시 위치
- [../plan/UROP_프로젝트_계획.md](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md) — 2절 자원, 4절 정책 선택·자원 제약, 6절 액션 표현·데이터 예산
- [../PAPERS.md](../PAPERS.md) — Cosmos Policy 논문
- 모델 카드 — [Cosmos-Policy-LIBERO-Predict2-2B](https://huggingface.co/nvidia/Cosmos-Policy-LIBERO-Predict2-2B), [Cosmos-Predict2-2B-Video2World](https://huggingface.co/nvidia/Cosmos-Predict2-2B-Video2World)

---

<a name="doc-d405-libero-camera"></a>

## D405와 LIBERO의 RGB 영상 차이와 보정



<a name="doc-d405-libero-camera--목차"></a>

### 목차

1. [RGB 정보의 차이](#doc-d405-libero-camera--1-rgb-%EC%A0%95%EB%B3%B4%EC%9D%98-%EC%B0%A8%EC%9D%B4)
2. [RGB 색 지정 방식과 색감 보정](#doc-d405-libero-camera--2-rgb-%EC%83%89-%EC%A7%80%EC%A0%95-%EB%B0%A9%EC%8B%9D%EA%B3%BC-%EC%83%89%EA%B0%90-%EB%B3%B4%EC%A0%95)
3. [시야각과 해상도 보정](#doc-d405-libero-camera--3-%EC%8B%9C%EC%95%BC%EA%B0%81%EA%B3%BC-%ED%95%B4%EC%83%81%EB%8F%84-%EB%B3%B4%EC%A0%95)
4. [비교 결과](#doc-d405-libero-camera--4-%EB%B9%84%EA%B5%90-%EA%B2%B0%EA%B3%BC)


<a name="doc-d405-libero-camera--1-rgb-정보의-차이"></a>

### 1. RGB 정보의 차이

**RGB**는 빨강(R)·초록(G)·파랑(B) 값으로 색을 표현하는 방식이다. D405와 LIBERO의 차이는 **색을 만드는 과정**과 **장면을 담는 범위**에 있다. 두 영상의 저장 형식을 RGB로 통일해도 같은 물체의 색과 크기가 곧바로 같아지지는 않는다.

| 항목 | D405 | LIBERO |
|---|---|---|
| RGB 생성 | 실제 빛 → 센서 → 영상 처리 → RGB 영상 | 가상 물체의 재질·텍스처·조명 → 렌더링 → RGB 영상 |
| 색을 결정하는 요소 | 실제 조명·물체 표면, 노출과 카메라 영상 처리 | 물체 색·표면 이미지, 조명 색·세기·방향, 반사 설정 |
| 최종 픽셀 표현 | 출력을 `RGB8`로 받으면 R·G·B 각각 0–255 | 이번 실행의 RGB 관측은 R·G·B 각각 0–255 |
| 시야각·구도 | 렌즈와 카메라 설치 위치·방향으로 결정 | 가상 카메라의 시야각·위치·방향으로 결정 |

**픽셀**은 영상을 이루는 작은 점이다. `RGB8`은 각 색을 8비트로 저장하는 형식으로, 채널마다 0–255의 정수를 사용한다. LIBERO에서 확인한 `uint8`도 이 정수 범위를 저장하는 자료형이다. **렌더링(rendering)**은 가상 장면을 영상으로 계산하는 과정이다. [RealSense RGB 형식 정의](https://github.com/realsenseai/librealsense/blob/master/include/librealsense2/h/rs_sensor.h), [MuJoCo RGB 픽셀 출력](https://github.com/google-deepmind/mujoco/blob/2.3.7/src/render/render_gl2.c#L98)


<a name="doc-d405-libero-camera--2-rgb-색-지정-방식과-색감-보정"></a>

### 2. RGB 색 지정 방식과 색감 보정


<a name="doc-d405-libero-camera--21-d405의-rgb-생성"></a>

#### 2.1. D405의 RGB 생성

D405는 **왼쪽 스테레오 센서**에서 받은 컬러 신호를 **ISP(Image Signal Processor, 영상 신호 처리부)**로 처리해 RGB 영상을 만든다. 스테레오는 두 시점의 영상을 이용하는 구성을 뜻한다. 실제 물체가 반사한 빛을 측정하므로 촬영 조명과 카메라 설정이 픽셀값에 영향을 준다. [D405 공식 RGB 설명](https://www.realsenseai.com/product-family/d405-series/)

![D405 왼쪽·오른쪽 센서의 RGB·깊이 영상 생성 구조](d405_libero_camera/d405_rgb_path.png)

**그림 1. D405의 RGB·깊이 영상 생성 구조.** RGB 경로는 파란색, 깊이 생성 경로는 회색으로 표시했다. [D400 Rev.021, Figure 7-2](https://dev.realsenseai.com/download/42003/)

**노출**은 센서가 빛을 받는 시간, **게인(gain)**은 신호를 증폭하는 정도다. **화이트밸런스(white balance)**는 조명 때문에 흰 물체에 색이 끼는 현상을 줄이는 처리다. 같은 물체라도 이 조건이 바뀌면 영상의 밝기나 R·G·B 비율이 달라질 수 있다.

D405는 RGB가 스테레오 센서에서 나오므로 노출·게인 제어도 그 센서의 설정을 사용한다. 색 보정용 영상을 수집할 때는 조명을 유지하고, 지원되는 범위에서 자동 노출·자동 화이트밸런스를 끈 뒤 촬영 설정값을 고정한다. **SDK**는 장치를 프로그램에서 사용하도록 제공하는 개발 도구다. 옵션의 지원 여부와 범위는 SDK의 `supports()`와 `get_option_range()`로 확인한다. [D405 센서 구성](https://github.com/realsenseai/librealsense/blob/master/src/ds/d400/d400-color.cpp), [공식 색 제어 옵션](https://github.com/realsenseai/librealsense/blob/master/src/ds/ds-color-common.cpp)


<a name="doc-d405-libero-camera--22-libero의-rgb-지정"></a>

#### 2.2. LIBERO의 RGB 지정

LIBERO에서는 카메라에 하나의 ‘기본 RGB 색’을 넣는 방식으로 장면을 만들지 않는다. 물체의 **재질(material)**과 **텍스처(texture)**, 조명을 지정하고 MuJoCo가 최종 색을 계산한다. 재질은 표면의 색·광택·반사 성질이고, 텍스처는 표면에 입히는 이미지나 무늬다.

| 설정 | 색에 영향을 주는 내용 |
|---|---|
| `rgba` | 재질의 R·G·B와 불투명도 A. 각 값은 0–1 |
| `texture` | 나뭇결·물체 라벨 등 표면 이미지 |
| 조명 `ambient` | 방향과 무관하게 더해지는 주변광 성분 |
| 조명 `diffuse` | 표면 방향에 따라 달라지는 조명 성분 |
| `specular`, `shininess` | 밝게 반짝이는 부분의 세기와 집중 정도 |

예를 들어 `rgba="1 0 0 1"`은 불투명한 빨간 재질을 지정한다. 조명과 반사가 반영되므로 영상의 모든 해당 픽셀이 `(255,0,0)`이 되는 것은 아니다. 텍스처가 있으면 재질 RGB와 텍스처 색이 성분별로 곱해진다. 재질의 기본값 `(1,1,1,1)`은 텍스처 색을 그대로 유지하는 역할을 한다. **재질의 0–1 값과 렌더링 후 픽셀의 0–255 값은 서로 다른 단계의 정보다.** [MuJoCo 재질·텍스처 정의](https://mujoco.readthedocs.io/en/2.3.7/XMLreference.html#asset-material)

이 프로젝트의 Tabletop 장면 설정(`LIBERO/libero/libero/assets/scenes/libero_tabletop_base_style.xml`)도 테이블에 나무 텍스처를 사용하고, 두 조명의 `diffuse`를 `(0.8,0.8,0.8)`로 지정한다. 따라서 실제 작업대에 가까운 RGB 영상을 만들려면 **표면 텍스처·재질·조명을 함께 조정**해야 한다. 조명의 RGB 비율은 색조에, 세기와 방향은 밝기 분포에, 반사 설정은 광택에 영향을 준다. [MuJoCo 조명 정의](https://mujoco.readthedocs.io/en/2.3.7/XMLreference.html#body-light)


<a name="doc-d405-libero-camera--23-rgb-형식-통일"></a>

#### 2.3. RGB 형식 통일

색감 보정 전에 두 영상의 채널 순서와 값의 범위를 같게 둔다.

| 처리 | 목적 |
|---|---|
| D405를 `RGB8`로 받고 LIBERO도 RGB 순서로 사용 | R·G·B 채널의 대응 통일 |
| OpenCV에서 BGR로 읽은 영상은 RGB로 변환 | 빨강과 파랑이 뒤바뀌는 오류 제거 |
| 계산에 0–1 값이 필요하면 두 영상 모두 255로 나눔 | 숫자 범위 통일 |

예를 들어 `(128,64,32)`를 255로 나누면 약 `(0.502,0.251,0.125)`가 된다. 색을 유지하면서 숫자 범위를 바꾸는 **정규화(normalization)**다. **255로 나누거나 채널 순서를 바꾸는 작업만으로 카메라와 시뮬레이션의 색감 차이가 없어지지는 않는다.**


<a name="doc-d405-libero-camera--24-색-기준표를-이용한-보정"></a>

#### 2.4. 색 기준표를 이용한 보정

**색 기준표(ColorChecker)**는 여러 색과 회색 조각을 가진 표다. 같은 색 조각이 실제 영상과 기준 영상에서 어떤 RGB 값으로 나타나는지 비교해 변환을 구한다.

D405에 가까운 시뮬레이션 영상을 만들려면 D405 촬영값을 기준으로 다음처럼 대응값을 만든다.

1. 일정한 조명·카메라 설정에서 실제 색 기준표를 D405로 촬영한다.
2. MuJoCo 장면의 **MJCF에 ColorChecker 모양의 물체를 하나 추가**하고 LIBERO 카메라로 렌더링한다. 물체 안의 각 사각형에 `rgba`로 색을 지정한다. 보정 계산에 넣는 LIBERO RGB는 **렌더링된 영상에서 읽은 픽셀값**이다.
3. 각 색 조각의 중앙 영역에서 평균 RGB를 구해 `LIBERO 관측값 → D405 기준값` 쌍으로 묶는다. 강한 반사나 값이 255에 붙어 색 차이를 잃은 부분은 제외한다.
4. 대응값 사이의 차이를 줄이는 **색 보정 행렬(CCM, Color Correction Matrix)**을 구한다. 보정 계산에 사용하지 않은 색 조각이나 별도 촬영으로 결과를 확인한다.

**MJCF 물체의 구조와 색 지정**

**BDDL**은 작업에 등장하는 대상, 초기 상태, 목표 조건을 기술하는 형식이다. **MJCF(MuJoCo XML Format)**는 MuJoCo의 물체·재질·조명·카메라를 기술하는 XML 형식이다. XML은 `<body>`와 같은 태그와 그 속성으로 내용을 구조화하는 형식이다. 색 기준표의 형상과 색은 MJCF에서 정의한다.

하나의 `<body>`로 기준표 전체를 묶고, 그 안에 배경판과 색 조각을 넣는다. `<geom>`은 물체의 모양을 정의하는 요소다. 24칸 기준표는 얇은 상자형 `<geom type="box">` 24개를 가로 6칸·세로 4칸으로 배치하면 된다. LIBERO가 조립한 장면의 MJCF에 이를 추가한 뒤 시뮬레이터에 불러온다.

아래는 두 칸만 표시한 색 지정 예시다. `material`은 기존 `<asset>` 안에, `body`는 기존 `<worldbody>` 안에 추가한다. 재질에는 텍스처를 지정하지 않고 광택을 0으로 둔다.

```xml
<!-- 기존 <asset> 안 -->
<material name="checker_matte" rgba="1 1 1 1"
          specular="0" shininess="0" />

<!-- 기존 <worldbody> 안 -->
<body name="colorchecker" pos="0 0 0.91">
  <geom name="checker_back" type="box" size="0.11 0.075 0.001"
        material="checker_matte" rgba="0.05 0.05 0.05 1" />
  <geom name="patch_01" type="box" pos="-0.0875 0.0525 0.002"
        size="0.015 0.015 0.001" material="checker_matte"
        rgba="0.8 0.2 0.2 1" />
  <geom name="patch_02" type="box" pos="-0.0525 0.0525 0.002"
        size="0.015 0.015 0.001" material="checker_matte"
        rgba="0.2 0.8 0.2 1" />
</body>
```

`patch_01`의 `rgba`는 R=0.8·G=0.2·B=0.2·A=1인 빨간 계열, `patch_02`는 초록 계열이다. **각 칸의 `rgba`를 따로 지정하면 서로 다른 색이 된다.** `geom`의 `pos`는 기준표 내부의 상대 위치이며, `body`의 `pos`로 표 전체를 옮긴다. 상자의 `size`는 각 방향 길이의 절반이므로 위 색 조각은 가로·세로 3cm, 두께 2mm다. 표 전체의 위치와 방향은 작업대와 카메라 구도에 맞게 조정한다. [MuJoCo 물체·색·크기 정의](https://mujoco.readthedocs.io/en/2.3.7/XMLreference.html#body-geom)

**위 색 숫자는 문법 설명용 예시이며 ColorChecker의 공식 기준색이 아니다.** 실제 비교에는 사용하는 기준표 모델의 칸 순서와 기준색을 맞춰 지정한다. 기준 RGB를 0–1로 바꾸어 입력해도 물체의 실제 반사 특성이나 최종 촬영색이 그대로 재현되는 것은 아니다. 렌더링 후 각 칸의 RGB를 읽어 D405에서 촬영한 같은 칸과 대응시킨다.

CCM은 R·G·B를 섞는 계수를 모은 표다. 계수는 여러 색 조각에서 보정 후 RGB와 기준 RGB의 차이가 작아지도록 구한다. 계산 방법은 다음 절에 정리했다.

**색공간(color space)**은 RGB 숫자가 어떤 색을 뜻하는지 정하는 규칙이고, **밝기 응답**은 빛의 밝기를 RGB 숫자로 바꾸는 관계다. 알려진 색공간의 기준표로 보정할 때는 밝기 응답도 고려한다. OpenCV의 `ColorCorrectionModel`은 측정 색과 기준 색, 해당 색공간을 받아 이런 보정을 계산한다. [OpenCV 색 보정 방법](https://docs.opencv.org/4.6.0/d1/dc1/tutorial_ccm_color_correction_model.html)

`RGB8`이나 `uint8`만으로 특정 색공간이나 밝기 응답을 단정할 수는 없다. 두 영상의 관측 RGB 자체를 기준으로 맞추는 경우에는 **대응 RGB 수치 사이의 경험적 변환**으로 다루고, 별도 색 조각의 RGB 차이로 평가한다. `ColorCorrectionModel`에 기준 색공간을 지정할 때도 그 규칙이 확인된 기준값을 사용한다.

LIBERO의 색감에 실물 입력 영상을 맞추는 경우에는 대응 쌍의 기준을 반대로 두고 `D405 → LIBERO` 변환을 구한다.

공개 시야각·해상도에는 이 색 보정 계수가 들어 있지 않다. 계수는 대응하는 실제 RGB 측정값으로 결정한다. 또한 전체 영상에 적용하는 하나의 색 행렬은 전반적인 색 치우침을 줄이는 방법이다. 그림자 위치나 반사 무늬까지 맞추려면 장면의 조명·재질도 조정해야 한다.


<a name="doc-d405-libero-camera--25-색-보정-계수의-계산"></a>

#### 2.5. 색 보정 계수의 계산

LIBERO를 D405에 맞추는 경우 **입력값은 LIBERO에서 읽은 RGB, 목표값은 대응하는 D405 촬영 RGB**다. 여러 색 조각에서 이 쌍을 모아, 전체 차이가 가장 작아지는 계수를 계산한다.

3×3 보정 행렬 `M`에는 계수 아홉 개가 있다. 입력 색을 `R,G,B`, 보정 후 색을 `R',G',B'`라고 쓰면 다음과 같다.

```text
R' = m11 × R + m12 × G + m13 × B
G' = m21 × R + m22 × G + m23 × B
B' = m31 × R + m32 × G + m33 × B
```

`m11`은 입력 R을 보정 후 R에 얼마나 반영할지, `m12`는 입력 G를 보정 후 R에 얼마나 섞을지를 나타낸다. 계수를 바꾸면 각 색 조각의 보정 RGB도 바뀐다.

RGB 숫자 차이를 기준으로 하는 기본 방법은 **최소제곱법(least squares)**이다. 각 색 조각에서 보정값과 목표값의 차이를 제곱한 뒤 모두 더하고, 이 합이 가장 작아지는 계수를 선택한다.

```text
한 색 조각의 오차 = (R' − 목표 R)² + (G' − 목표 G)² + (B' − 목표 B)²
전체 오차 = 모든 색 조각의 오차 합
```

세 출력 채널에 대해 각각 계수 세 개를 구하면 행렬 `M`이 완성된다. Python의 수치 계산 라이브러리 **NumPy**는 `numpy.linalg.lstsq()`로 이 계산을 수행한다. [NumPy 최소제곱 계산](https://numpy.org/doc/1.22/reference/generated/numpy.linalg.lstsq.html)

회색만 측정하면 R·G·B가 함께 변해 각 채널의 영향을 구분하기 어렵다. 빨강·초록·파랑 계열과 여러 밝기의 색 조각을 포함해야 한다. 구한 행렬은 계산에 쓰지 않은 색 조각에도 적용해 목표 RGB와의 차이가 줄어드는지 확인한다. 이 방법은 선택한 조명·촬영 설정에서의 RGB 대응을 추정하는 것이다.

계수는 재질의 `rgba`와 달리 0–1로 제한되는 값이 아니며, 음수가 나올 수도 있다. 실제 계수는 촬영·렌더링한 대응 데이터로 정해진다.


<a name="doc-d405-libero-camera--3-시야각과-해상도-보정"></a>

### 3. 시야각과 해상도 보정


<a name="doc-d405-libero-camera--31-카메라-파라미터-비교"></a>

#### 3.1. 카메라 파라미터 비교

**시야각(FOV)**은 카메라가 볼 수 있는 각도 범위이고, **해상도**는 영상의 가로·세로 픽셀 수다. 같은 위치에서 시야각이 넓어지면 주변이 더 많이 보이고 물체는 작게 보인다.

| 비교 항목 | D405 RGB: 데이터시트 Rev.021 기준 | LIBERO 외부 카메라 | LIBERO 손목 카메라 |
|---|---:|---:|---:|
| 가로 시야각 | 84° | 45°¹ | 75°¹ |
| 세로 시야각 | 58° | 45° | 75° |
| 해상도 | 지원 모드 중 1280×720 | 이번 실험 512×512 | 이번 실험 512×512 |
| 가로:세로 비율 | 위 모드에서 16:9 | 위 설정에서 1:1 | 위 설정에서 1:1 |

¹ LIBERO의 가로 시야각은 1:1 출력 조건이다. 외부 카메라 이름은 `agentview`, 손목 카메라는 `robot0_eye_in_hand`다. 값은 이번 Tabletop 장면에서 읽었다.

[D400 데이터시트 Rev.021, Table 3-49](https://dev.realsenseai.com/download/42003/)는 D405 컬러 시야각을 84°·58°로 기재하고, [현재 D405 제품 페이지](https://www.realsenseai.com/product-family/d405-series/)는 RGB도 87°·58°로 기재한다. **아래 실험의 84°는 Rev.021을 기준으로 정한 목표값**이다. 장치의 정확한 투영에는 선택한 RGB 영상 설정의 `get_intrinsics()`로 얻는 내부 파라미터를 사용한다. [RealSense 내부 파라미터 설명](https://dev.realsenseai.com/docs/projection-in-realsense-sdk-2-0/)


<a name="doc-d405-libero-camera--32-시야각-설정과-영상-변환"></a>

#### 3.2. 시야각 설정과 영상 변환

LIBERO가 사용하는 MuJoCo 2.3.7은 `fovy`라는 **세로 시야각**과 영상 비율로 가로 시야각을 결정한다. 외부 카메라의 `fovy`를 45°에서 58°로 바꾸고 1280×720으로 렌더링하면 가로 시야각은 **89.16°**다. [MuJoCo 카메라 정의](https://mujoco.readthedocs.io/en/2.3.7/XMLreference.html#body-camera)

```text
가로 시야각 = 2 × atan[(1280 / 720) × tan(58° / 2)] ≈ 89.16°
```

`tan`은 각도를 길이의 비로 바꾸는 삼각함수이고, `atan`은 그 비에서 각도를 구하는 함수다. 세로 시야각과 출력 비율을 바꾼 뒤에도 가로 방향의 보정이 필요하다.

3차원 물체를 영상의 위치로 옮기는 계산을 **투영(projection)**이라고 한다. 작은 구멍으로 장면을 본다고 단순화하는 **핀홀 카메라 모델**에서, `fx,fy`는 물체의 영상 크기를 결정하는 픽셀 단위 초점거리다. 카메라의 정면 방향이 영상에 나타나는 **주점**은 이번 계산에서 중앙 `(640,360)`으로 두었다. 초점거리는 다음 관계로 계산했다.

```text
fx = 가로 픽셀 수 / [2 × tan(가로 시야각 / 2)]
fy = 세로 픽셀 수 / [2 × tan(세로 시야각 / 2)]
```

| 1280×720 투영 설정 | 가로 시야각 | 세로 시야각 | `fx` | `fy` |
|---|---:|---:|---:|---:|
| C: 세로 58°로 렌더링 | 89.16° | 58° | 649.46px | 649.46px |
| D: Rev.021 기준 목표 투영 | 84° | 58° | 710.79px | 649.46px |

`px`는 픽셀 단위다. D의 값은 공개 시야각과 중앙 주점으로 계산한 설계값이다. 가로 초점거리를 약 1.09444배 키우고 세로는 유지했다. 가로·세로 픽셀 위치를 `u,v`라고 하면 변환은 다음과 같다.

```text
새 u = 640 + (710.7920 / 649.4572) × (기존 u − 640)
새 v = 기존 v
```

화면 중앙은 유지되고 대상의 가로 크기가 커진다. 영상 처리 라이브러리 **OpenCV**의 `warpPerspective`로 이 좌표 대응을 적용했다. [OpenCV 영상 좌표 변환](https://docs.opencv.org/4.x/da/d54/group__imgproc__transform.html)

![MuJoCo 원본 영상과 Rev.021 시야각을 기준으로 변환한 영상](d405_libero_camera/projection_alignment.png)

**그림 2. 왼쪽 C는 가로 89.16°·세로 58°, 오른쪽 D는 가로 84°·세로 58°의 목표 투영이다.** 같은 장면에서 만든 1280×720 시뮬레이션 영상이다. 이 그림은 시야각 보정 결과를 보여 준다.


<a name="doc-d405-libero-camera--4-비교-결과"></a>

### 4. 비교 결과

| 차이 | 맞추는 방법 |
|---|---|
| RGB/BGR 채널 순서·숫자 범위 | RGB 순서와 동일한 값 범위로 통일 |
| 실제 촬영과 가상 재질·조명에서 생기는 색감 | 촬영 조건 고정, 재질·텍스처·조명 조정, 색 기준표의 대응 RGB로 보정 |
| 시야각·해상도 | `fovy`와 출력 크기 변경 후 목표 내부 파라미터로 영상 변환 |

RGB 색감과 시야각은 별도의 보정 대상이다. **RGB 색감은 대응하는 색의 측정값으로, 시야각은 카메라 내부 파라미터로 맞춘다.** 재질의 `rgba`를 실제 RGB 값으로 단순 환산하는 방식은 렌더링의 조명·표면 효과를 반영하지 못한다.

기하 실험에서는 카메라 설정을 바꾸고 다시 렌더링해 목표 영상을 생성했다. 장면 상태가 유지됐고, 검사한 세 점의 변환 좌표 차이는 약 `5.7×10⁻¹⁴px`였으며, 출력 전체가 원본 범위 안에서 만들어졌다. 이 수치는 시야각 변환 코드의 계산 차이다. 색 보정 행렬은 해당 실험에서 구한 값이 아니므로 색감 보정 성능으로 해석하지 않는다.

실험 코드와 자료는 W5의 `d405_libero_camera` 폴더에 있다.

- [시야각 영상 생성·보정 코드](d405_libero_camera/render_camera_comparison.py)
- [카메라 설정·변환 행렬·실행 결과](d405_libero_camera/camera_parameters.json)
- [보정 전 원본 C](d405_libero_camera/nominal58_wide.png) · [보정 후 원본 D](d405_libero_camera/nominal84x58_wide.png)

---

<a name="doc-lerobot"></a>

## SO-ARM101 + LeRobot 영상 핵심 정리와 연구 생각


영상: [This $150 Robot Arm Is The Best Way to Start With Advanced Robotics](https://www.youtube.com/watch?v=59JTCvpG_Ec)

기존 정리본을 영상의 큰 목차 흐름에 맞춰 요약하고, 영상 전사와 공식 기술 자료를 대조해 표현을 점검했다. 아래 학습 시간과 성공·실패 사례는 제작자의 실험 결과이다.


<a name="doc-lerobot--1-로봇팔-프로젝트-소개와-목표"></a>

### 1. 로봇팔 프로젝트 소개와 목표

SO-ARM101을 이용해 **사람의 시연 데이터를 수집하고, Policy를 학습해 실제 로봇이 물체를 집어 용기에 넣는 작업을 자율적으로 수행하는 과정**을 보여 준다.

사람이 움직이는 Leader Arm과 실제 작업을 수행하는 Follower Arm을 사용한다. 데이터 수집 때는 Follower가 Leader의 움직임을 따라가고, 학습 후에는 Policy가 Follower를 제어한다.


<a name="doc-lerobot--2-프로젝트-진행-계획과-구성-요소"></a>

### 2. 프로젝트 진행 계획과 구성 요소

프로젝트는 로봇팔 조립, 소프트웨어 설정, 데이터 수집, Policy 학습, 실제 로봇 평가 순서로 진행된다. Kit에는 두 로봇팔을 구성하는 서보 모터, 케이블, 제어 보드, 3D 프린팅 부품과 고정 부품이 포함된다.


<a name="doc-lerobot--3-vision-language-action과-lerobot"></a>

### 3. Vision-Language-Action과 LeRobot

VLA는 카메라 영상과 언어 지시를 바탕으로 로봇의 Action을 출력하는 방식이다. 영상에서는 “티셔츠를 접어라”처럼 직접 프로그램으로 구현하기 어려운 작업을 예로 든다.

실제 로봇과 환경의 상호작용 데이터가 부족하기 때문에 시연 데이터를 수집해 모방학습에 사용하거나, 강화학습과 시뮬레이션 환경을 활용한다. LeRobot은 **데이터 수집·처리와 모델 학습을 연결하는 도구**로 소개된다.


<a name="doc-lerobot--4-so-arm101-조립-설정-calibration"></a>

### 4. SO-ARM101 조립, 설정, Calibration

조립할 때는 관절에 맞는 모터 감속비를 확인해야 한다. 서보 ID는 모터를 하나씩 연결해 설정하므로, 조립 과정에서 함께 설정하면 재분리하는 수고를 줄일 수 있다.

LeRobot을 설치한 뒤 Leader와 Follower의 각 관절을 움직여 동작 범위를 Calibration한다. 이후 Leader를 움직여 Follower가 정상적으로 따라가는지 확인한다. 이 단계는 사람이 조작하는 Teleoperation이며, Policy의 자율 작업 수행은 학습 후에 평가한다.


<a name="doc-lerobot--5-운영체제-문제-해결과-실험-환경-구성"></a>

### 5. 운영체제 문제 해결과 실험 환경 구성

Ubuntu 가상 머신에서는 로봇만 제어할 때는 동작했지만, 카메라를 함께 사용하자 영상 끊김과 제어 지연이 발생했다. Ubuntu를 PC에 직접 설치한 Dual Boot 환경에서는 로봇과 카메라가 안정적으로 동작했다.

로봇과 카메라를 고정한 Rig를 만들어 작업 공간을 구성한다. 카메라 영상은 Policy의 Observation이므로, 데이터 수집 전에 로봇 제어와 영상 입력이 동시에 안정적으로 작동해야 한다.

제작자는 기존 VLA를 Zero-shot으로 바로 사용하고 싶었지만, 자신의 Setup에서는 Task별 데이터를 수집해 학습 또는 Fine-tuning해야 했다고 설명한다.


<a name="doc-lerobot--6-데이터-수집-policy-학습-자율-실행"></a>

### 6. 데이터 수집, Policy 학습, 자율 실행


<a name="doc-lerobot--첫-작업과-데이터-수집"></a>

#### 첫 작업과 데이터 수집

첫 Task는 **빨간 Cube를 집어 검은 Bowl에 넣는 작업**이다. Leader로 시연하면서 Cube와 Bowl의 위치를 바꿔, 다양한 초기 배치의 데이터를 수집한다. 첫 데이터셋은 50 Episodes이며 수집에 약 1시간이 걸렸다.

Recording 화면에서는 카메라 영상과 서보 위치 그래프를 확인하고, 키보드로 다음 Episode 진행이나 재기록을 선택한다. 시연 중 카메라 Observation과 로봇 동작이 Episode 단위로 기록된다.


<a name="doc-lerobot--학습-결과와-일반화-실험"></a>

#### 학습 결과와 일반화 실험

약 2시간의 학습 후 로봇은 Cube를 집어 Bowl에 넣는 데 성공했다. Cube 위치나 색상을 바꾼 경우에도 성공했지만, Cube 두 개를 동시에 배치하자 정상적인 작업 수행이 어려웠다. 제작자는 어느 Cube를 선택할지 혼란스러워하는 것처럼 보인다고 해석했다. 새로운 조건에 대한 대응에는 한계가 있었다.


<a name="doc-lerobot--복잡한-작업의-실패와-재학습"></a>

#### 복잡한 작업의 실패와 재학습

여러 Lego Brick을 정리하는 작업에서는 ACT와 SmolVLA를 시도했지만 안정적인 수행이 어려웠다. 작업을 **큰 Brick 하나를 회색 Bin에 넣기**로 단순화하고, 다시 50 Episodes를 수집했다. 이후 30,000 Steps를 약 4시간 학습해 작업 성공을 확인했지만, 반복 실행에서는 실패도 발생했다.


<a name="doc-lerobot--act와-smolvla의-관찰-결과"></a>

#### ACT와 SmolVLA의 관찰 결과

ACT 실험에서는 Brick을 집은 뒤 Bin을 옮겨도 기존 위치에 놓는 경우가 있었다. 제작자는 이를 여러 단계의 동작을 미리 예측하는 방식과 연결해 설명했다. 마지막 SmolVLA 실험에서는 이동한 Bin을 따라가 Brick을 넣는 모습을 보였다. 이 결과는 해당 실험에서의 관찰이며, 안정성과 환경 변화 대응은 추가 평가가 필요하다.

전체 과정은 **Task 설계 → 시연 데이터 수집 → 학습 → 실제 실행 → 실패 확인 → Task·데이터 수정 → 재학습**으로 이어진다.


<a name="doc-lerobot--7-sts3215-servo-motor"></a>

### 7. STS3215 Servo Motor

STS3215는 현재 위치를 읽을 수 있는 서보 모터이며, 이 기능이 Leader의 관절 위치를 Follower에 전달하는 제어에 사용된다. 모터를 Daisy Chain으로 연결하고, 제어 보드를 통해 컴퓨터나 마이크로컨트롤러에서 통신할 수 있다. 같은 계열에서도 감속비와 Torque가 다른 버전이 있으므로 관절에 맞는 모터를 선택해야 한다.

---


<a name="doc-lerobot--내가-느낀-점과-앞으로-생각해야-할-점"></a>

### 내가 느낀 점과 앞으로 생각해야 할 점


<a name="doc-lerobot--1-vla의-목적과-데이터-확보-방식"></a>

#### 1. VLA의 목적과 데이터 확보 방식

전통적인 로봇 제어 방식으로 “티셔츠를 접어라” 같은 복잡한 작업을 프로그램으로 작성하기는 어렵다. VLA는 영상과 언어 지시를 바탕으로 Action을 생성해 이런 작업에 접근할 수 있게 한다.

Real world에는 로봇의 상호작용 데이터가 충분하지 않다. 영상에서는 사람이 로봇을 직접 조작해 시연 데이터를 수집하고, 그 데이터를 이용해 로봇의 행동을 학습한다. 여기서 **사람의 시연은 학습 데이터의 원천이고, 모방학습은 그 시연을 따라 행동하도록 Policy를 학습하는 과정**이다. 강화학습과 Simulation도 언급되지만, 영상의 실제 실험은 시연 데이터를 이용한 학습을 중심으로 진행된다.

우리 실험에서는 **시뮬레이터와 사람의 시연을 함께 사용한다.** 모방학습은 학습 방법이고, 시뮬레이터는 시연 수집과 Policy 평가 등에 사용할 수 있는 환경이다. 사람이 시뮬레이터 안의 로봇을 조작해 시연 데이터를 만들고, 그 데이터로 모방학습을 진행할 수도 있다. 실제로 LIBERO는 사람의 Teleoperation 시연 데이터와 모방학습 실험을 제공한다. [LIBERO 공식 자료](https://github.com/Lifelong-Robot-Learning/LIBERO)

**생각해 볼 질문:** 우리 실험에서 사람의 시연을 어디에서 어떻게 수집하고 모방학습에 사용할까? 이 과정에서 시뮬레이터는 어떤 역할을 할까? 시뮬레이터에서 수집한 시연과 실제 로봇에서 수집한 시연의 차이, 반복 평가의 이점, 실제 로봇에 적용할 때 발생하는 차이를 살펴보고 두 환경의 데이터를 어떻게 연결할지 정리해야 한다.

LeRobot 프로젝트의 목적은 데이터 수집, 처리, 다양한 모델 학습을 연결하는 것이다. 우리 연구에서도 이 전체 흐름을 이해하고 재현하는 것이 중요하다.


<a name="doc-lerobot--2-leader-arm의-역할을-mirobot에서-어떻게-구현할까"></a>

#### 2. Leader Arm의 역할을 MiRobot에서 어떻게 구현할까?

SO-ARM101은 Leader Arm과 Follower Arm 두 대를 사용한다. 사람이 Leader를 움직여 Follower의 동작을 시연하고, 기록된 데이터를 모방학습에 사용한다.

MiRobot에서는 사람이 Controller로 목표 위치·자세를 입력하고, Inverse Kinematics와 로봇 제어 코드를 통해 움직이는 방식으로 Leader Arm의 조작 역할을 대신할 수 있을 것 같다. Inverse Kinematics는 목표 위치·자세에 맞는 관절값을 계산하며, 사람의 입력과 명령 전달 기능도 함께 필요하다. 기존 코드가 조작에 따라 MiRobot을 움직이는 것은 3D 구조물을 장착한 실험 영상에서 확인했다.

다음에는 이 조작 방식을 이용해 Task를 반복 시연하고, 학습에 사용할 Observation과 Action을 함께 기록할 수 있는지 확인해야 한다.


<a name="doc-lerobot--3-실행-환경과--서버-활용"></a>

#### 3. 실행 환경과 <SERVER_HOST> 서버 활용

영상에서는 Ubuntu 가상 머신과 Conda 환경을 사용하다가 카메라·USB 문제로 Dual Boot로 전환했다. 이후 Windows와 Ubuntu 사이의 시간 설정 등에서도 문제가 발생했다.

우리는 <SERVER_HOST> 서버의 Conda 환경에서 학습과 모델 실행을 진행하려고 한다. 프로젝트 문서에는 주 정책으로 **Cosmos Policy(Cosmos-Predict2-2B 기반)**가 정리되어 있으며, LIBERO용 체크포인트는 `nvidia/Cosmos-Policy-LIBERO-Predict2-2B`이다. 로컬 운영체제와 관계없이 SSH로 서버에 접속할 수 있다는 점에서 편리할 것 같다. [Cosmos Policy 공식 코드](https://github.com/NVlabs/cosmos-policy)

다만 서버에서 모델이 실행되는 것과 실제 로봇까지 연결된 전체 과정이 동작하는 것은 별도로 확인해야 한다. 특히 로컬에 연결된 MiRobot과 카메라의 데이터를 서버로 전달하고, 서버의 Action 출력을 로봇에 적용하는 흐름과 지연을 검토해야 한다. 서버 접속을 위한 SSH 연결과 실시간 로봇 제어를 위한 데이터 통신 방식도 구분해서 설계해야 한다.


<a name="doc-lerobot--4-로봇과-카메라의-배치"></a>

#### 4. 로봇과 카메라의 배치

영상에서는 나무판을 작업 공간으로 사용해 Follower를 고정하고, Leader는 책상에서 Controller 역할로 사용한다. 화면을 보고 Leader가 고정되지 않았다고 생각했지만, 전사에서 제작자는 Leader를 책상에 고정했다고 설명한다.

내가 확인한 장면에서는 외부 카메라 한 대가 보이며, 로봇팔과 작업 공간을 촬영하는 방식으로 보인다. 다만 영상 전체의 카메라 수와 구성은 이 관찰만으로 확정하지 않는다. 우리 실험에서도 로봇, Object, Target을 안정적으로 관찰할 수 있도록 카메라 위치와 촬영 범위를 정해야 한다.


<a name="doc-lerobot--5-zero-shot과-task별-학습의-관계"></a>

#### 5. Zero-shot과 Task별 학습의 관계

영상에서 제작자는 기존 모델로 자신의 환경에서 Zero-shot 작업을 수행하고 싶었지만, Task별 데이터 수집과 Fine-tuning이 필요했다고 설명한다. 이 설명만으로 모든 Zero-shot 실행이 불가능하다고 단정할 수는 없지만, 우리 환경에 맞는 데이터 수집과 학습의 필요성을 생각하게 한다.

Cosmos Policy는 사전학습된 영상 모델인 Cosmos-Predict2를 로봇 시연 데이터로 추가 학습해 Action을 생성하도록 만든 정책이다. 프로젝트에서 사용하는 LIBERO용 체크포인트는 LIBERO의 Observation과 Action 형식에 맞춰 학습되어 있다. 이를 MiRobot에 적용하려면 카메라 입력, 로봇 상태, Action의 의미·단위·좌표계와 정규화를 맞추고, MiRobot 데이터로 추가 학습할 필요가 있는지 검토해야 한다. 사전학습되어 있다는 사실만으로 새로운 로봇에서 Zero-shot 수행이 보장되지는 않는다. [Cosmos Policy 연구 설명](https://research.nvidia.com/labs/cosmos-lab/cosmos-policy/), [공식 입력·출력 예시](https://github.com/NVlabs/cosmos-policy)

교수님이 지난번에 제시한 Zero-shot 관련 내용은 이번 프로젝트에서 기본 흐름을 완성한 뒤, 추가로 확장해 연구할 주제로 생각하고 있다.


<a name="doc-lerobot--6-실제-task-시연과-학습-데이터-구성"></a>

#### 6. 실제 Task 시연과 학습 데이터 구성

영상의 첫 Task는 빨간 블록을 검은 그릇에 넣는 것이다. Leader Arm으로 시연하면서 블록과 그릇의 위치를 바꿔 데이터를 수집한다. 목표는 학습 때와 다른 위치에서도 블록을 집어 그릇에 넣는 것이다.

우리는 Leader Arm 대신 Controller 코드를 사용해 같은 방식으로 시연할 수 있을 것 같다. 기존 Inverse Kinematics 코드가 실제 MiRobot을 조작대로 움직이므로, 이를 데이터 수집 단계로 연결하는 방법을 생각해야 한다.

**추가로 알아볼 내용:** 수집한 영상과 로봇 상태·Action을 어떻게 모델이 학습할 수 있는 데이터로 구성할까? 각 시점의 카메라 영상·로봇 상태와 사람이 내린 Action을 시간에 맞춰 기록하고, 그리퍼 동작과 Episode 구분도 포함해야 한다. 현재 측정한 관절 상태와 로봇에 보낸 목표 명령을 구분해 어떤 값을 Observation과 Action에 사용할지 정해야 한다. [LeRobot 시연 수집·학습 가이드](https://huggingface.co/docs/lerobot/il_robots)


<a name="doc-lerobot--7-데이터-다양성과-새로운-상황에-대한-대응"></a>

#### 7. 데이터 다양성과 새로운 상황에 대한 대응

영상에서는 빨간 블록을 넣는 Task를 학습한 뒤 색상이 다른 블록 하나에도 대응했지만, 블록 두 개를 동시에 놓자 작업이 정상적으로 수행되지 않았다. Object 수처럼 학습 때와 다른 변수가 생기면 성능이 떨어질 수 있다는 점을 보여 준다.

우리 실험에서도 여러 초기 배치와 상황을 포함한 데이터를 구성하고, 학습한 Policy가 변화에 얼마나 대응하는지 확인해야 한다. 기존 프로젝트 계획에서 주 정책은 Cosmos Policy이고 ACT는 데이터 품질 검증 등을 위한 진단용이므로, 영상의 ACT 실험을 우리 연구의 주 모델과 구분해서 참고해야 한다. 어떤 변화를 데이터에 포함하고 어떤 변화를 평가에 사용할지도 생각해야 한다.


<a name="doc-lerobot--8-episode-기록과-로봇-상태-시각화"></a>

#### 8. Episode 기록과 로봇 상태 시각화

영상의 데이터 수집 화면에서는 카메라 영상과 서보 위치 그래프를 함께 확인하고, 한 Episode가 끝나면 좌우 화살표 키로 다음 기록이나 재기록을 선택한다.

MiRobot에서도 말단의 위치와 자세인 `x, y, z, rx, ry, rz`를 그래프로 표시할 수 있지 않을까? 로봇 관절 위치인 `qpos`와 말단의 위치·자세는 서로 다른 값이다. 명령한 목표값과 실제 측정값도 구분하고, 위치·각도의 단위와 좌표계를 정해 어떤 값을 기록하고 시각화할지 다음 Action Plan에서 알아봐야 한다.


<a name="doc-lerobot--9-action-policy가-예측하는-동작-범위"></a>

#### 9. Action Policy가 예측하는 동작 범위

영상에서 ACT는 여러 단계의 Action Sequence를 예측하는 것으로 설명된다. 공식 자료를 보면 **ACT와 SmolVLA 모두 여러 단계의 Action Chunk를 출력한다.** 따라서 영상에서 나타난 반응 차이를 ACT만 여러 단계를 예측하기 때문이라고 설명해서는 안 된다. 예측한 Action 중 몇 단계를 실행한 뒤 새로운 Observation으로 다시 예측하는지, 실행 주기와 데이터 구성은 어떤지 함께 확인해야 한다. [ACT 공식 설명](https://huggingface.co/docs/lerobot/act), [SmolVLA 공식 설명](https://huggingface.co/docs/lerobot/smolvla)

우리 모델에서도 한 번에 몇 단계의 Action을 예측하는지, 새로운 Observation을 언제 반영하는지 확인해야 한다. 이를 실제 실행 중 환경 변화에 대응하는 능력과 연결해 생각해 볼 수 있다.

---

<a name="doc-newtaskbddl"></a>

## 1\. LIBERO BDDL 새로운 task를 작업명세서로 작성했을 때 시뮬레이션에서 돌아가는 지 검증


로컬 Windows PC의 Nvidia RTX 5070으로 진행했다. 명령어는 VSCode의 PowerShell 터미널 기준이다. 아래 순서대로 설치 → 기존 task 확인 → custom BDDL 초기화 → action 및 goal 검사를 진행한다.

먼저 파이프라인과 각 요소의 역할을 정리하고, 실제 명령어·코드·검증 결과는 아래 [실행과정 1–9장](#doc-newtaskbddl--%EC%8B%A4%ED%96%89%EA%B3%BC%EC%A0%95)과 10장의 전체 정리에서 설명한다.


<a name="doc-newtaskbddl--작업명세서-bddl-parser-및-실행-pipeline"></a>

### 작업명세서, BDDL, Parser 및 실행 Pipeline


<a name="doc-newtaskbddl--전체-파이프라인"></a>

#### 전체 파이프라인

작업명세서를 BDDL로 작성한 뒤, LIBERO가 내용을 해석해 환경을 구성한다. `env.reset()`으로 초기 상태를 만들고, `env.step(action)`으로 로봇을 움직이며, `env.check_success()`로 goal condition을 확인한다.

1–4장은 설치, 5장은 책상과 Panda만 있는 초기 장면을 구성하는 준비 과정이다. 6–7장은 서랍 Task로 로딩부터 실제 Panda 동작까지 확인하고, 8장은 같은 파이프라인에 두 BDDL을 넣어 새 Task를 검증한다. 9장은 새 물체·Fixture·Predicate·카메라와 제어 설정을 코드에 추가한 뒤 같은 검증 절차를 적용한다. 10장은 5장의 초기 상태부터 9장의 결과까지 정리한다.

```text
작업명세서
    ↓
로봇이 수행할 task 정의
예: "가운데 서랍을 연다."
    ↓
[실행과정 6번: BDDL 준비 / 환경 생성 / 초기 상태 확인]
BDDL 작성 / 기존 BDDL 복사 및 수정
    ↓
custom_tasks/custom_test.bddl
    ↓
9장: 새 물체·Predicate·Problem 모듈을 import하여 등록
     (환경 생성 전에 수행)
    ↓
OffScreenRenderEnv(bddl_file_name=...)
    ↓
get_problem_info()로 problem 이름 확인
    ↓
TASK_MAPPING에서 BDDL의 problem 이름에 해당하는 환경 선택
6–8장: LIBERO_Tabletop_Manipulation
9장 D·F: 새로 등록한 환경
    ↓
BDDL Parser로 내용 해석
(objects / regions / fixtures / init / goal)
    ↓
robosuite / MuJoCo scene 구성
    ↓
env.reset()
    ↓
BDDL의 :init 조건을 기반으로 초기 상태 생성
Panda 초기 자세 / Cabinet / Object 배치
    ↓
obs 반환 → obs["agentview_image"]
    ↓
초기 상태 PNG·실시간 화면·녹화 영상 확인
    ↓
[실행과정 7번: action 전달 / observation 갱신 / goal 검사]
env.check_success()로 초기 goal 확인
현재 서랍 task에서는 False 예상
    ↓
action 생성
현재 7.2: zero action / 이후: 실제 작업 수행 action
    ↓
env.step(action)
    ↓
컨트롤러를 통해 Panda action 실행
MuJoCo 물리 시뮬레이션 진행
    ↓
새로운 observation / reward / done / info 반환
    ↓
agentview_image 갱신
(실시간 viewer 사용 시 cv2.imshow()로 화면 갱신)
    ↓
env.check_success()
    ↓
BDDL의 :goal 조건 만족 여부 확인
    ├─ False → goal 미충족 → 다음 action으로 반복
    └─ True  → goal 충족 → task 성공
```

아래 표는 실행 파이프라인의 각 단계와 세부 목차의 대응이다. 7.3과 8.5, 9.4.6에서는 **시뮬레이터 상태를 직접 변경**해 Goal 판정을 시험한다.

| 파이프라인 단계 | 기존 서랍 Task | 변경한 Custom Task |
| --- | --- | --- |
| BDDL 준비·환경 선택 | 6.1 공식 BDDL 확인, 6.2 `custom_tasks` 구성 | 8.1 검증 기준, 8.2 Task 설계, 8.3 두 BDDL 작성 |
| BDDL 로딩·`env.reset()`·초기 이미지 | 6.3 직접 실행, 6.4 실시간·PNG·영상, 6.5 Windows 렌더링 설정 | 8.4 환경 로딩·초기 상태·사진 확인 |
| 초기 Goal·`env.step(action)` | 7.1 초기 `False`, 7.2 zero action과 관측값 확인 | 8.4 초기 `False`, 8.5 실제 OSC_POSE action과 영상 확인 |
| Goal 판정과 실제 수행 구분 | 7.3 서랍 joint 직접 변경, 7.4 Panda로 서랍 열기 | 8.5 물체 상태 직접 변경과 Panda action 결과를 따로 기록 |
| 검증의 적용 범위와 결론 | 6–7번의 서랍 Task 결과 | 8.6 BDDL·코드 확장 범위, 10장의 5–9장 종합 결과 |

9장의 C–F는 **일반적인 추가 방법 → 실험 예시와 구현 → BDDL 작성 → 초기 상태 → Action·Goal** 순서로 진행한다. 각 사례의 1–5번 소절은 이 순서에 대응하며, 추가 구현 방법과 전체 정리까지 다음 표에 연결했다.

| 파이프라인 단계 | 9장 세부 목차 | 코드가 담당하는 부분 |
| --- | --- | --- |
| 검증 기준과 일반적인 추가 방법 | 9.1 공통 기준, 9.2.1 C, 9.3.1 D, 9.4.1 E, 9.5.1 F | 추가할 요소 선정, 코드 작성·등록 절차와 확인 기준 |
| 실험 예시의 설계·구현 | 9.2.2 C, 9.3.2 D, 9.4.2 E, 9.5.2 F | C의 새 Object 등록, D의 Fixture·배치 높이, E의 Predicate 등록, F의 카메라·컨트롤러 설정 |
| 추가 요소의 구현 방법 | 9.1.1 코드 작성 항목, 9.3.6 장면·Init 확장, 9.5.6 로봇·작업대 설정 | 환경 생성과 초기화 단계에서 작성·적용할 코드 |
| BDDL 준비·Problem 선택 | 9.2.3 C, 9.3.3 D, 9.4.3 E, 9.5.3 F | 등록한 요소를 BDDL 이름과 연결 |
| BDDL 로딩·`reset()`·초기 상태 | 9.2.4 C, 9.3.4 D, 9.4.4 E, 9.5.4 F | 초기 사진, Init 조건, 초기 Goal `False` 검사 |
| `step(action)`·최종 Goal | 9.2.5 C, 9.3.5 D, 9.4.5 E, 9.5.5 F | 실제 Panda 동작, 놓기·후퇴 이후 Goal 유지 확인 |
| Predicate 의미와 결론 | 9.4.6 경계 조건 검사, 10장 전체 정리 | E의 거부 조건 검증, 5–9장 결과와 적용 범위 정리 |

새 요소의 등록은 환경 생성 전에 끝내야 한다. D의 배치 높이는 초기 상태를 만들 때, E의 판정 함수는 `check_success()`를 호출할 때 사용된다. F의 카메라와 컨트롤러는 환경을 구성할 때 설정하며, 실제 실행 중에는 각각 화면 관측과 로봇 제어를 담당한다.


<a name="doc-newtaskbddl--작업명세서란"></a>

#### 작업명세서란?

작업명세서는 로봇이 어떤 작업을 수행해야 하는지를 사람이 이해할 수 있는 형태로 정의한 것이다. 작업명세서에는 다음 내용이 포함된다.

- 어떤 물체를 사용할 것인지
- 물체의 초기 위치는 어디인지
- 로봇이 어떤 행동을 수행해야 하는지
- 어떤 상태가 되면 작업이 성공한 것인지

예를 들어, "테이블 위에 있는 우유를 집어서 바구니 안에 넣는다."라는 문장은 사람이 이해할 수 있는 작업명세서이다. 즉, 작업명세서는 **"로봇에게 어떤 작업을 시킬 것인가?"**를 정의하는 상위 개념이다.


<a name="doc-newtaskbddl--bddl이란--작업명세서와의-차이"></a>

#### BDDL이란? — 작업명세서와의 차이

BDDL은 사람이 작성한 작업명세서를 LIBERO 시뮬레이터가 읽고 사용할 수 있도록 구조화한 작업 정의 파일이다. 작업명세서와 BDDL은 서로 다른 task가 아니라 같은 task를 서로 다른 형태로 표현한 것이다.

작업명세서가 "우유를 집어서 바구니 안에 넣는다."라면, BDDL에서는 사용할 물체, 배치 영역, 초기 상태, 성공 조건 등을 나누어 정의한다. 작업명세서는 무엇을 수행할지 사람이 이해하기 쉽게 정의하고, BDDL은 그 작업을 LIBERO에서 사용할 수 있도록 구체적으로 표현한다.

BDDL 파일의 전체 구조와 각 항목은 실행과정 6.2의 예시에서 확인할 수 있다. BDDL에 목표를 적으면 환경과 성공 조건이 정의되며, 그 목표를 달성할 action은 별도로 만들어 입력해야 한다.

**Fixture와 Object of interest**

| 항목 | 의미 | 이번 Task의 예시 |
| --- | --- | --- |
| Fixture (`:fixtures`) | 작업 장면의 구조나 기준이 되는 요소다. 주로 배치 후 위치가 고정되는 작업대·캐비닛·스토브를 선언한다. | `wooden_cabinet_1 - wooden_cabinet`: 캐비닛을 장면에 추가한다. 캐비닛의 위치는 고정돼도 내부 서랍 joint는 움직일 수 있다. |
| Object of interest (`:obj_of_interest`) | Task에서 관심 대상으로 지정한 물체나 영역의 이름 목록이다. | 우유 놓기에서는 `milk_1 plate_1`, 서랍 열기에서는 `wooden_cabinet_1_middle_region`을 지정한다. |

Fixture의 BDDL 표기는 복수형 `:fixtures`다. `main_table - table`도 이 항목에 선언하지만, 실제 작업대는 환경의 TableArena로 구성된다. `:obj_of_interest`는 이미 선언되거나 생성된 대상을 참조하며, 여기에 이름을 적는 것만으로 물체가 생성되거나 성공 조건이 정해지지는 않는다. 성공 여부는 `:goal`이 결정한다.



<a name="doc-newtaskbddl--bddl-parser란"></a>

#### BDDL Parser란?

BDDL Parser는 `.bddl` 파일에 작성된 내용을 읽고 해석하는 프로그램이다. `custom_test.bddl`은 텍스트 형태의 작업 정의 파일이기 때문에 MuJoCo가 그 내용을 바로 이해하는 것은 아니다.

따라서 Parser가 problem, domain, language, objects, regions, fixtures, init condition, goal condition을 읽고 LIBERO가 사용할 수 있는 형태로 해석한다.

예를 들어 BDDL에 다음과 같이 작성되어 있으면,

```lisp
(:objects
    milk_1 - milk
)
```

"milk 타입의 milk_1이라는 물체가 필요하다."라고 해석한다. 여기서 인스턴스(instance)는 장면에 생성할 개별 물체를 뜻한다. `milk_1 - milk`의 오른쪽 `milk`는 LIBERO에 등록된 Object 종류(type), 왼쪽 `milk_1`은 그 종류로 만들 인스턴스의 이름이다. 또한 `:goal`을 해석해서 어떤 상태가 되어야 task가 성공한 것인지 LIBERO가 판단할 수 있도록 정보를 전달한다.


<a name="doc-newtaskbddl--predicate란"></a>

#### Predicate란?

**Predicate(프레디케이트)는 현재 상태가 어떤 조건을 만족하는지 `True` 또는 `False`로 판정하는 함수**다. BDDL에서 `On`이나 `Open`처럼 조건의 맨 앞에 적는 이름이 Predicate다.

| BDDL 조건 | 검사하는 내용 |
| --- | --- |
| `(On milk_1 plate_1)` | 우유가 접시 위에 놓였는가? |
| `(Open wooden_cabinet_1_middle_region)` | 캐비닛의 가운데 서랍이 열렸는가? |
| `(Close wooden_cabinet_1_middle_region)` | 가운데 서랍이 닫혔는가? |

예를 들어 우유가 접시와 떨어져 있으면 첫 조건은 `False`, 접시 위에 놓이면 `True`다. 이 조건을 `:goal`에 적으면 `env.check_success()`가 현재 상태를 검사해 작업 성공 여부를 반환한다. `And`로 여러 조건을 묶으면 모두 만족해야 성공한다. **조건을 검사하는 함수이므로 우유를 옮기거나 서랍을 여는 동작은 하지 않는다.** 실제 동작은 `env.step(action)`으로 입력한다. Python 구현은 8.1에서 `On`과 `Open`의 짧은 코드로 확인한다.


<a name="doc-newtaskbddl--libero_tabletop_manipulation이란"></a>

#### LIBERO_Tabletop_Manipulation이란?

BDDL 파일의 첫 부분에는 다음과 같은 내용이 들어간다.

```lisp
(define (problem LIBERO_Tabletop_Manipulation)
```

이 의미는 "이 작업은 LIBERO_Tabletop_Manipulation이라는 Tabletop 조작 문제 형식을 사용한다."라는 뜻이다. LIBERO는 이 problem 이름을 확인하고, 이에 해당하는 Tabletop manipulation 환경을 생성한다.

실제 코드에서는 `OffScreenRenderEnv`가 `get_problem_info()`로 problem 이름을 읽고, `TASK_MAPPING`에서 환경 클래스를 선택한다. 선택된 환경은 `robosuite_parse_problem()`으로 나머지 BDDL 내용을 해석해 장면과 조건을 구성한다.

MuJoCo는 로봇과 물체의 움직임, 접촉 등 실제 물리 simulation을 수행하는 엔진이다. LIBERO와 robosuite는 BDDL로 정의된 환경을 구성하고, action 전달과 observation 반환, 성공 조건 판정을 연결한다.


<a name="doc-newtaskbddl--envreset이란"></a>

#### env.reset()이란?

LIBERO 환경을 생성한 뒤 `obs = env.reset()`을 실행하면 BDDL에 정의된 scene과 `:init` 조건을 기준으로 시뮬레이션의 초기 상태를 만든다. 현재 서랍 Task에서는 Panda 로봇 초기 자세, Tabletop과 Cabinet, 서랍의 초기 상태를 준비한다.

5장은 BDDL 없이 책상과 Panda의 기본 초기 자세를 구성한다. 6장부터 `env.reset()`이 BDDL의 배치 영역과 초기 조건으로 장면을 만든다. Region 안에서 좌표를 샘플링하므로 물체의 위치는 seed에 따라 달라질 수 있다.

**Sampler(샘플러)**는 정해진 범위와 조건에서 초기 상태의 값을 뽑는 코드다. 예를 들어 BDDL의 `milk_region`이 우유를 놓을 수 있는 범위를 지정하면, 배치 sampler가 그 안에서 실제 시작 위치를 선택한다. Region은 **허용 영역**, sampler는 **그 영역에서 좌표를 정하는 구현**이다. `seed`는 이 무작위 선택의 기준이며, 같은 환경에서 같은 seed를 사용하면 초기 배치를 재현할 수 있다. 배치 sampler는 위치·회전을, 속성 sampler는 지원되는 서랍 관절 상태 등을 초기화한다. 로봇을 움직일 Action은 별도로 입력한다.


이때 얻는 `obs`에는 카메라 이미지, 로봇 상태 등의 observation이 들어 있다.

**Offset(오프셋)**은 기준 위치에서 더하거나 빼는 보정값이다. 위치 계산에서는 보통 `최종 위치 = 기준 위치 + offset`으로 생각할 수 있다. 값의 기준 좌표와 단위는 사용하는 코드에서 확인한다.

| 코드의 예 | 의미 |
| --- | --- |
| `table_offset=(0, 0, 0.90)` | 원점에서 X·Y 이동은 없고 Z 방향으로 0.90 m 떨어진 곳을 작업대 상판의 기준 위치로 사용한다. |
| 배치 sampler의 `z_offset=-0.04` | 계산한 배치 높이에 −0.04 m를 더해 4 cm 낮춘다. D의 새 받침대에서는 이 보정이 필요 없어 0으로 바꿨다. |
| 로봇 모델의 `base_xpos_offset` | 작업대 크기에 맞춰 로봇 바닥의 설치 위치를 정하는 값 또는 함수다. |




<a name="doc-newtaskbddl--agentview_image란"></a>

#### agentview_image란?

`agentview_image`는 LIBERO 시뮬레이션 환경을 외부 카메라 시점에서 촬영한 RGB 이미지이다. `obs["agentview_image"]`로 가져와 OpenCV를 이용해 저장하거나 실시간으로 확인할 수 있다.

PNG를 저장할 때는 6.3 코드처럼 이미지 방향을 보정하고 RGB를 OpenCV용 BGR로 변환한다. 화면을 계속 확인하려면 `env.step()`으로 새로운 observation을 받고, `cv2.imshow()`와 `cv2.waitKey()`를 반복 호출한다. 실시간 viewer의 전체 코드는 7.2에 있다.


<a name="doc-newtaskbddl--envstepaction이란"></a>

#### env.step(action)이란?

`env.reset()`은 초기 환경만 생성한다. 실제로 로봇을 움직이려면 action을 입력해야 한다.

```python
obs, reward, done, info = env.step(action)
```

`env.step(action)`은 하나의 action을 컨트롤러에 전달하고 시뮬레이션의 제어 step을 한 번 진행한다. 이 제어 주기 안에서 MuJoCo의 물리 계산은 여러 timestep 실행될 수 있다.

이 예제의 Panda는 기본 `OSC_POSE` 컨트롤러를 사용한다. Action의 7차원 구성과 zero action 테스트 방법은 7.2에서 설명한다.


<a name="doc-newtaskbddl--envcheck_success란"></a>

#### env.check_success()란?

BDDL의 `:goal`에는 task 성공 조건이 정의되어 있다. Drawer task라면 "가운데 drawer가 열린 상태"가 goal condition이 될 수 있다.

`success = env.check_success()`로 현재 시뮬레이션 상태가 goal condition을 만족하는지 확인한다.

- `False` → 아직 task 성공 조건을 만족하지 않음
- `True` → BDDL에 정의된 goal condition 만족

이 함수는 현재 상태를 검사하는 역할이며 로봇을 움직이거나 goal을 자동으로 달성하지 않는다. 7.2의 `False`는 zero action 테스트에서 예상하는 결과다. 7.3에서는 서랍이 열린 상태에서 `True`가 되는지 확인해, BDDL의 goal 정의와 Panda action 수행을 나누어 검증한다.

---


<a name="doc-newtaskbddl--실행과정"></a>

### 실행과정


<a name="doc-newtaskbddl--1-libero-공식-코드-받기"></a>

#### 1\. LIBERO 공식 코드 받기

VSCode에서 `mirobot-vla` 폴더를 열고 **터미널 → 새 터미널 → PowerShell**을 선택한다. 이 PC의 작업 경로를 먼저 정한다. 아래 조건부 명령은 LIBERO가 없을 때만 공식 코드를 받는다.

```powershell
$projectRoot = Join-Path $env:USERPROFILE 'Desktop\PML\urop\mirobot-vla'
$liberoRoot = Join-Path $projectRoot 'docs\W5\LIBERO'
$taskBundle = Join-Path $projectRoot 'docs\W5\custom_task_validation'
Set-Location -LiteralPath $projectRoot
if (-not (Test-Path -LiteralPath "$liberoRoot\setup.py")) {
    git clone https://github.com/Lifelong-Robot-Learning/LIBERO.git $liberoRoot
    if ($LASTEXITCODE -ne 0) { throw 'LIBERO clone failed' }
    git -C $liberoRoot checkout 8f1084e3132a39270c3a13ebe37270a43ece2a01
    if ($LASTEXITCODE -ne 0) { throw 'LIBERO checkout failed' }
}
```

현재 PC에는 `docs/W5/LIBERO`가 준비돼 있다. 이후 모든 실행 파일은 이 폴더를 기준으로 사용한다.


<a name="doc-newtaskbddl--2-tabletop-코드와-검증-파일-준비"></a>

#### 2\. Tabletop 코드와 검증 파일 준비

공식 코드에는 이 문서의 테스트 파일과 C–F 확장 모듈이 들어 있지 않다. 새로 코드를 받은 경우에는 함께 제공한 `custom_task_validation`의 파일을 복원한다. 기존 검증 파일이 준비된 현재 PC에서는 복사 구간을 건너뛴다.

```powershell
if (-not (Test-Path -LiteralPath "$liberoRoot\check_libero_setup.py")) {
    New-Item -ItemType Directory -Path "$liberoRoot\custom_tasks" -Force | Out-Null
    Copy-Item "$taskBundle\*.py" "$liberoRoot\" -Force
    Copy-Item "$taskBundle\requirements-windows-validation.txt" "$liberoRoot\" -Force
    Copy-Item "$taskBundle\custom_tasks\*.bddl" "$liberoRoot\custom_tasks\" -Force
    Copy-Item "$taskBundle\libero\libero\*" "$liberoRoot\libero\libero\" -Recurse -Force
}
Set-Location -LiteralPath $liberoRoot
Get-Location
Get-ChildItem .\libero\libero\envs\problems
Test-Path .\test_panda_initial_pose.py
```

목록에서 `libero_tabletop_manipulation.py`를 확인하고, 마지막 출력이 `True`인지 확인한다. **PowerShell 블록은 터미널에 입력하고, Python 블록은 `.py` 파일의 코드로 사용한다.** 환경 클래스의 메서드만 발췌한 부분은 해당 파일에서 확인하는 구현 설명이며, 독립 실행 명령은 바로 옆 PowerShell 블록에 적었다.


<a name="doc-newtaskbddl--3-libero-전용-conda-환경-생성"></a>

#### 3\. LIBERO 전용 conda 환경 생성

이미 `libero` 환경이 있다면 새로 설치하지 않고 5.1의 공통 실행 준비부터 시작할 수 있다.


<a name="doc-newtaskbddl--31-anaconda-설치-winget으로-설치-진행"></a>

##### 3.1) Anaconda 설치: winget으로 설치 진행

Anaconda가 없는 PC에서 실행한다.

```powershell
winget --version
winget install -e --id Anaconda.Anaconda3
```

설치가 끝나면 VSCode를 다시 열고, 1장의 경로 설정을 실행한다. 아래 명령은 이 PC에서 확인한 사용자 폴더의 `anaconda3` 경로를 사용한다.


<a name="doc-newtaskbddl--32-사용할-conda와-python-실행-파일-지정"></a>

##### 3.2) 사용할 conda와 Python 실행 파일 지정

`python`과 `pip`만 입력하면 MSYS2나 다른 Python이 선택될 수 있다. 설치와 실행 모두 **LIBERO 환경의 실행 파일을 직접 지정**한다. DLL을 찾을 수 있도록 이 환경의 `Library\bin`도 현재 터미널의 PATH에 넣는다. 이 설정이 빠지면 `pip`에서 SSL 모듈 오류가 발생할 수 있다.

```powershell
$liberoConda = Join-Path $env:USERPROFILE 'anaconda3\Scripts\conda.exe'
$liberoPython = Join-Path $env:USERPROFILE 'anaconda3\envs\libero\python.exe'
$liberoEnvironment = Split-Path -Parent $liberoPython
$env:PATH = "$liberoEnvironment;$liberoEnvironment\Library\bin;$liberoEnvironment\Scripts;$env:PATH"
if (-not (Test-Path -LiteralPath $liberoConda)) { throw 'Anaconda path not found' }
& $liberoConda --version
```

3.3에서 환경을 만든 뒤, 활성화된 터미널을 사용하려면 현재 창에서 다음을 실행한다. 뒤의 검증 명령은 활성화 여부와 관계없이 `$liberoPython`을 사용한다.

```powershell
. "$env:USERPROFILE\anaconda3\shell\condabin\conda-hook.ps1"
conda activate libero
& $liberoPython -c "import sys; print(sys.executable)"
```

출력 경로가 `anaconda3\envs\libero\python.exe`인지 확인한다. hook 실행이 정책으로 차단되는 창에서도 위의 직접 실행 파일 방식으로 진행할 수 있다.


<a name="doc-newtaskbddl--33-libero-환경-생성"></a>

##### 3.3) LIBERO 환경 생성

환경이 없을 때만 Python 3.8.13 환경을 만든다.

```powershell
if (-not (Test-Path -LiteralPath $liberoPython)) {
    & $liberoConda create -n libero python=3.8.13 -y
    if ($LASTEXITCODE -ne 0) { throw 'Conda environment creation failed' }
}
& $liberoPython --version
```

`Python 3.8.13`이 나와야 한다. `CondaToSNonInteractiveError`가 발생한 경우에는 아래 채널의 약관을 확인하고 동의한 뒤 환경 생성 명령을 다시 실행한다.

```powershell
& $liberoConda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/main
& $liberoConda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/r
& $liberoConda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/msys2
```


<a name="doc-newtaskbddl--4-libero-설치"></a>

#### 4\. LIBERO 설치

설치는 `docs/W5/LIBERO`에서 실행한다. [requirements-windows-validation.txt](custom_task_validation/requirements-windows-validation.txt)는 실제 검증 환경의 버전을 지정한 목록이다. **Python 3.8.13, robosuite 1.4.0, MuJoCo 2.3.7**을 사용했다.

```powershell
Set-Location -LiteralPath $liberoRoot
& $liberoPython -m pip install pip==24.2 setuptools==75.1.0 wheel==0.44.0
& $liberoPython -m pip install -r .\requirements-windows-validation.txt
& $liberoPython -m pip install robomimic==0.2.0 --no-deps
& $liberoPython -m pip install -e . --no-deps
```

`robomimic`은 `--no-deps`로 설치해 Windows WGL 검증에 사용하지 않는 `egl_probe` 빌드를 건너뛴다. 나머지 시뮬레이션 의존성은 위 목록에서 설치한다. 이 환경은 본문의 로딩·렌더링·로봇 동작 검증에 사용한다.

**Windows 렌더링과 DLL 설정**

robosuite 1.4.0의 원본 GPU 설정은 Windows에서도 `egl`을 선택할 수 있다. 또한 `binding_utils.py`가 찾는 위치에 MuJoCo DLL이 없으면 import가 실패한다. [configure_libero_windows.py](custom_task_validation/configure_libero_windows.py)는 해당 분기와 DLL을 검사하고, 필요한 경우에만 Windows용 `wgl` 분기를 추가하고 설치된 MuJoCo의 DLL을 복사한다.

```powershell
$env:MUJOCO_GL = 'wgl'
$env:NUMBA_DISABLE_JIT = '1'
& $liberoPython .\configure_libero_windows.py --apply
if ($LASTEXITCODE -ne 0) { throw 'Windows renderer configuration failed' }
```

`Windows compatibility OK`를 확인한다. 실행 파일은 robosuite의 `/tmp/robosuite.log` 경로도 LIBERO 폴더의 `robosuite.log`로 보정하므로 별도로 `C:\tmp`를 만들 필요가 없다.

VSCode에서 `Ctrl+Shift+P` → **Python: Select Interpreter → Enter interpreter path**를 선택하고 `<USER_PATH>\anaconda3\envs\libero\python.exe`를 지정한다. 편집기의 실행 버튼과 아래 터미널 명령에서 같은 환경을 사용하게 된다.


<a name="doc-newtaskbddl--5-책상과-panda만으로-초기-상태-구성"></a>

#### 5\. 책상과 Panda만으로 초기 상태 구성


<a name="doc-newtaskbddl--51-설치된-패키지-확인과-공통-실행-준비"></a>

##### 5.1) 설치된 패키지 확인과 공통 실행 준비

**새 PowerShell 터미널을 열 때마다 아래 블록부터 실행한다.** 현재 터미널의 위치와 기본 Python 설정에 관계없이 작업 폴더와 실행 환경을 맞춘다. 5–9장의 명령은 이 준비가 끝난 같은 터미널에서 실행한다.

```powershell
$liberoRoot = Join-Path $env:USERPROFILE 'Desktop\PML\urop\mirobot-vla\docs\W5\LIBERO'
$liberoPython = Join-Path $env:USERPROFILE 'anaconda3\envs\libero\python.exe'
$liberoEnvironment = Split-Path -Parent $liberoPython
$env:PATH = "$liberoEnvironment;$liberoEnvironment\Library\bin;$liberoEnvironment\Scripts;$env:PATH"
if (-not (Test-Path -LiteralPath $liberoPython)) { throw 'LIBERO Python not found; complete chapter 3' }
Set-Location -LiteralPath $liberoRoot
$env:MUJOCO_GL = 'wgl'
$env:NUMBA_DISABLE_JIT = '1'
& $liberoPython .\check_libero_setup.py
if ($LASTEXITCODE -ne 0) { throw 'Resolve the setup error before running a task' }
```

검사기는 Python·패키지 버전, import 경로, 테스트 파일·BDDL·확장 모듈·XML의 존재를 확인한다. 마지막에 `LIBERO setup OK`가 나와야 한다. LIBERO 첫 import에서 데이터셋 경로를 묻는 경우, 이번 시뮬레이션 검증에서는 `N`을 입력해 기본 경로를 사용한다.


<a name="doc-newtaskbddl--52-task를-불러오기-전-panda-초기-자세만-렌더링"></a>

##### 5.2) Task를 불러오기 전 Panda 초기 자세만 렌더링

먼저 **책상과 Panda만 있는 장면**을 만든다. [test_panda_initial_pose.py](custom_task_validation/test_panda_initial_pose.py)는 LIBERO의 `MountedPanda`와 빈 TableArena를 구성한다. 작업 물체나 Fixture, BDDL, benchmark의 저장 상태는 이 단계에 추가하지 않는다. Task에 필요한 물체는 6장부터 각 작업에 맞게 선언한다.

파일은 기존 테스트 코드와 같은 `docs/W5/LIBERO` 루트에 두고, 해당 폴더의 PowerShell에서 실행한다.

```powershell
& $liberoPython .\test_panda_initial_pose.py
```

`initialization_noise=None`으로 자세에 무작위 잡음을 넣지 않고 `MountedPanda.init_qpos`를 적용한다. 작업 물체가 0개인지, Panda의 7개 관절값이 설정과 일치하는지 코드로 검사한다. 책상 크기는 `(1.0, 1.2, 0.05) m`, 상판 높이는 `0.90 m`다. 사진은 로봇 전체가 보이는 카메라에서 512×512로 저장한다.

![책상과 Panda만 있는 초기 장면](images/panda_initial_pose.png)


<a name="doc-newtaskbddl--53-빈-초기-장면을-png로-저장하고-확인"></a>

##### 5.3) 빈 초기 장면을 PNG로 저장하고 확인

[test_libero_tabletop.py](custom_task_validation/test_libero_tabletop.py)는 위 초기 자세 코드를 실행하고 같은 빈 장면을 `libero_tabletop_test.png`로 저장한다. 기존 benchmark의 BDDL이나 `init_states`를 불러오지 않으므로, 다른 물체가 장면에 추가되지 않는다.

```powershell
& $liberoPython .\test_libero_tabletop.py
```

VSCode 탐색기에서 PNG를 열거나 PowerShell에서 다음 명령으로 확인한다.

```powershell
Invoke-Item .\libero_tabletop_test.png
```

사진에서 책상과 Panda만 보이는지, 로봇의 초기 자세가 정상인지 확인한다. 이후 6장에서 서랍 Task에 필요한 Fixture를 추가하고, 7장에서 그 작업의 Action과 Goal을 검사한다.

![PNG로 확인한 빈 초기 장면](images/libero_tabletop_test.png)


<a name="doc-newtaskbddl--6-새-libero-bddl-task를-작업명세서로-작성하고-실제-tabletop-시뮬레이션에서-돌아가는지-검증"></a>

#### 6\. 새 LIBERO BDDL task를 작업명세서로 작성하고, 실제 Tabletop 시뮬레이션에서 돌아가는지 검증

> **6번은 위 [전체 파이프라인](#doc-newtaskbddl--%EC%A0%84%EC%B2%B4-%ED%8C%8C%EC%9D%B4%ED%94%84%EB%9D%BC%EC%9D%B8)의 `BDDL 준비 → 환경 생성 → env.reset() → 초기 이미지 확인` 구간이다.** 작업을 시작할 수 있는 환경이 만들어지는지 확인한다.


<a name="doc-newtaskbddl--61-기준이-되는-공식-서랍-bddl-확인"></a>

##### 6.1) 기준이 되는 공식 서랍 BDDL 확인

6장부터 Task에 필요한 요소를 추가한다. 가운데 서랍 열기의 기준 파일은 다음 경로에 있다.

```text
libero/libero/bddl_files/libero_goal/open_the_middle_drawer_of_the_cabinet.bddl
```

공식 파일의 서랍 이름·Region·Goal을 참고하되, 실행할 Custom BDDL에는 서랍 작업에 필요한 요소만 남긴다.


<a name="doc-newtaskbddl--62-custom_tasks-폴더-생성"></a>

##### 6.2) custom_tasks 폴더 생성

LIBERO 루트에서 `custom_tasks` 폴더를 준비한다. 이미 있어도 아래 명령은 그대로 실행할 수 있다.

```powershell
New-Item -ItemType Directory -Path .\custom_tasks -Force | Out-Null
```

Custom BDDL이 없는 경우에만 공식 Tabletop BDDL을 복사해 작성한다. 이미 준비된 파일은 바로 내용을 확인한다.

**현재 task: 나무 캐비닛의 가운데 서랍 열기**

영어 작업 명령은 `Open the middle layer of the drawer`다. Panda 로봇이 가운데 서랍 손잡이를 잡고 당겨 서랍을 여는 작업이다. BDDL의 성공 조건은 가운데 서랍 영역인 `wooden_cabinet_1_middle_region`이 열린 상태가 되는 것이다.

```powershell
if (-not (Test-Path -LiteralPath ".\custom_tasks\custom_test.bddl")) {
    Copy-Item `
    ".\libero\libero\bddl_files\libero_goal\open_the_middle_drawer_of_the_cabinet.bddl" `
    ".\custom_tasks\custom_test.bddl" `
    -Force
}
```

복사 확인

`Get-Content .\custom_tasks\custom_test.bddl | Select-Object -First 10`

복사한 파일을 VSCode 탐색기에서 열고, 아래 BDDL 전체로 교체해 저장한다. 불필요한 물체·Fixture와 그 Region·Init을 제거한 실행용 `custom_test.bddl`이다.

```lisp
(define (problem LIBERO_Tabletop_Manipulation)
  (:domain robosuite)
  (:language Open the middle layer of the drawer)

  (:regions
    (cabinet_region
      (:target main_table)
      (:ranges ((0.02 -0.25 0.04 -0.23)))
      (:yaw_rotation ((3.141592653589793 3.141592653589793)))
    )
    (middle_region (:target wooden_cabinet_1))
  )

  (:fixtures
    main_table - table
    wooden_cabinet_1 - wooden_cabinet
  )

  (:objects)

  (:obj_of_interest wooden_cabinet_1_middle_region)

  (:init
    (On wooden_cabinet_1 main_table_cabinet_region)
    (Close wooden_cabinet_1_middle_region)
  )

  (:goal
    (And (Open wooden_cabinet_1_middle_region))
  )
)
```

**첫 custom task에서의 고려 요소**

첫 custom task에서는 `(define (problem LIBERO_Tabletop_Manipulation)` 부분을 유지한다. 이 이름은 LIBERO가 Tabletop manipulation 환경 클래스를 선택할 때 사용한다.

첫 Task에서는 LIBERO가 지원하는 캐비닛과 서랍 Goal로 로딩·초기화·Action·성공 판정을 확인한다. 수정할 때는 다음 항목을 함께 확인한다.

- Objects → 어떤 물체를 사용할 것인가
- Regions → 테이블 위 어디에 배치하거나 어떤 물체의 영역을 사용할 것인가
- Init → 시작할 때 물체가 어디에 있고 어떤 상태인가
- Goal → 어떤 상태가 되면 task 성공인가

현재 `custom_test.bddl`은 공식 서랍 Task를 참고해 책상·캐비닛과 필요한 조건만 남긴 파일이다. 조작 물체가 필요 없어 `:objects`는 비워 두었다. 이 파일로 로딩과 초기화가 되는지 확인하고, 새로운 작업을 정의할 때 `:language`와 `:goal`을 함께 수정한다. 대상이 달라지면 `:obj_of_interest`도 맞춰 주고, 배치가 달라지면 `:regions`와 `:init`을 확인한다. 자연어 설명만 바꿔서는 성공 조건이 바뀌지 않는다.

BDDL의 각 항목은 다음과 같다.

```lisp
(define (problem LIBERO_Tabletop_Manipulation)

(:domain robosuite)

(:language ...)
; 자연어 작업 명령

(:regions
    ...
)
; 물체/fixture가 배치될 영역

(:fixtures
    ...
)
; 테이블, 캐비닛, 스토브 등 고정 환경 요소

(:objects
    ...
)
; 조작 대상 물체

(:obj_of_interest
    ...
)
; task에서 중요하게 보는 대상

(:init
    ...
)
; 시작 상태

(:goal
    ...
)
; 성공 조건
)
```

이 구조를 바탕으로 물체, 초기 상태, 성공 조건을 정의한다. Parser와 환경 생성 과정은 위 [전체 파이프라인](#doc-newtaskbddl--%EC%A0%84%EC%B2%B4-%ED%8C%8C%EC%9D%B4%ED%94%84%EB%9D%BC%EC%9D%B8)에서 확인할 수 있다.


<a name="doc-newtaskbddl--63-custom-bddl-직접-실행"></a>

##### 6.3) Custom BDDL 직접 실행

`OffScreenRenderEnv`에 BDDL 경로를 직접 전달한다. Benchmark 등록은 여러 Task를 suite로 관리하는 절차이며, BDDL 한 개를 실행할 때 필수는 아니다.

```text
LIBERO/
├─ custom_tasks/custom_test.bddl  ← 책상·서랍 캐비닛·조건 정의
├─ test_custom_bddl.py           ← 로딩·PNG·모니터링·별도 판정 시험
└─ libero/
```

[test_custom_bddl.py](custom_task_validation/test_custom_bddl.py)를 LIBERO 루트에 저장한다. 아래 코드는 같은 폴더의 `test_custom_bddl.py`에서 Windows 설정과 환경 생성 함수를 가져와 초기 장면을 저장한다. import부터 종료까지 포함한 최소 실행 예제다. 60 step 검증은 아래 PowerShell 명령으로 실행한다.

```python
import test_custom_bddl as validation

env = validation.make_env(seed=0, size=512)
try:
    obs = env.reset()
    print("Initial goal success:", bool(env.check_success()))
    print("Initial checks:", validation.init_checks(env))
    validation.save_frame(
        validation.IMAGES / "custom_bddl_test.png", obs,
        "Drawer task: initial | goal=False",
    )
finally:
    env.close()
```

`reset()`은 BDDL의 Region과 Init으로 새 장면을 만든다. Benchmark의 저장 상태를 가져오는 과정은 아니다. `agentview_image`는 상하 방향과 RGB/BGR 순서를 보정한 뒤 PNG로 저장한다.

```powershell
& $liberoPython .\test_custom_bddl.py --headless --steps 60 --size 512 --seed 0
```

실행 결과 초기 Goal은 `False`였고, 캐비닛의 `On`과 중간 서랍의 `Close` Init은 모두 `True`였다. 코드에서도 조작 물체 목록이 비어 있고 Fixture가 `wooden_cabinet_1` 하나뿐인지 검사했다. 초기 PNG에는 책상·Panda·서랍 캐비닛만 보인다.

![서랍 Task에 필요한 요소만 남긴 초기 장면](images/custom_bddl_test.png)


<a name="doc-newtaskbddl--64-시뮬레이터-화면을-실시간png영상으로-확인하기"></a>

##### 6.4) 시뮬레이터 화면을 실시간·PNG·영상으로 확인하기

`custom_test.bddl`이 초기화된 뒤 화면을 확인하는 방법은 세 가지다. [실행 코드](custom_task_validation/test_custom_bddl.py)는 `agentview_image`를 OpenCV 창에 표시하고, 초기·종료 화면을 PNG로 저장하며, `--record`를 지정하면 zero action 구간을 MP4로 기록한다. 이미지의 상하 방향과 RGB/BGR 색 순서는 저장·표시 전에 보정한다.

**실시간 화면.** LIBERO 루트에서 다음 명령을 실행한다. OpenCV 창에서 Panda와 서랍이 보이고, 각 step의 `goal=` 값이 갱신되는지 확인한다. 창을 클릭한 뒤 `q`, `Q`, `Esc`로 닫을 수 있다.

```powershell
& $liberoPython .\test_custom_bddl.py --steps 60 --size 512 --seed 0
```

**PNG로 초기·종료 상태 비교.** 같은 실행에서 `reset()` 직후 초기 장면과 zero action 실행 후 종료 장면을 저장한다. 두 사진을 열어 서랍과 Panda가 보이는지, 의도하지 않은 장면 변화가 없는지 확인한다. 화면 창 없이 파일만 만들려면 `--headless`를 붙인다.

```powershell
& $liberoPython .\test_custom_bddl.py --headless --steps 60 --size 512 --seed 0
```

VSCode 탐색기에서 `images` 폴더의 PNG를 클릭하거나 다음 명령으로 연다.

```powershell
Invoke-Item .\images\custom_bddl_test.png
Invoke-Item .\images\libero_live_agentview.png
```

**MP4로 step 사이의 움직임 확인.** `--record`를 붙이면 기본 경로 `images/custom_bddl_monitoring.mp4`에 저장한다. 원하는 경로를 지정하려면 `--record images/파일명.mp4`처럼 입력한다. zero action 모니터링 영상에서 초기화 이후 관측 화면이 이어지는지 확인할 수 있다.

```powershell
& $liberoPython .\test_custom_bddl.py --headless --steps 60 --size 512 --seed 0 --record
Invoke-Item .\images\custom_bddl_monitoring.mp4
```

![zero action 관측 미리보기](images/custom_bddl_monitoring.gif)

이 세 방법은 **환경 로딩과 관측 갱신**을 확인한다. zero action은 서랍을 열기 위한 제어 명령이 아니므로 여기서 Goal 달성을 기대하지 않는다. 7.3의 `--predicate-test`는 서랍 joint를 직접 바꾸어 Goal 판정만 시험하는 별도 실행이다. Panda가 `OSC_POSE` action으로 실제 서랍을 열어 성공한 과정은 7.4의 `test_panda_drawer_action.py`와 그 결과 사진·영상에서 확인한다.


<a name="doc-newtaskbddl--65-windows-렌더링-설정-유지하기"></a>

##### 6.5) Windows 렌더링 설정 유지하기

5.1에서 현재 PowerShell에 `MUJOCO_GL=wgl`을 설정하며, 테스트 파일도 robosuite를 import하기 전에 같은 설정을 적용한다. `NUMBA_DISABLE_JIT=1`은 이 Windows 환경에서 오래 걸리는 Numba 초기화를 피하기 위한 설정이다.

```powershell
$env:MUJOCO_GL = 'wgl'
$env:NUMBA_DISABLE_JIT = '1'
& $liberoPython .\configure_libero_windows.py
& $liberoPython .\test_custom_bddl.py --headless --steps 60 --size 512 --seed 0
```

첫 명령은 현재 설치의 WGL 분기와 DLL을 확인하고, 두 번째 명령은 실제 환경 생성·렌더링을 확인한다. 새 터미널에서는 5.1을 다시 실행한다. 실시간 OpenCV 창을 열려면 `--headless`를 빼고 실행한 뒤 `q`, `Q`, `Esc`로 종료한다.


<a name="doc-newtaskbddl--7-libero-custom-task-action-실행-및-goal-condition-검증"></a>

#### 7. LIBERO Custom Task Action 실행 및 Goal Condition 검증

> **7번은 위 [전체 파이프라인](#doc-newtaskbddl--%EC%A0%84%EC%B2%B4-%ED%8C%8C%EC%9D%B4%ED%94%84%EB%9D%BC%EC%9D%B8)의 `초기 goal 확인 → action 전달 → observation 갱신 → goal 검사` 구간이다.** 6번에서 만든 환경에 action을 전달하고, 실행 전후의 성공 조건을 확인한다. 7.2에서는 zero action으로 연결을 점검하고, 7.3에서는 goal condition이 정상적으로 판정되는지 확인한다.

이 단계에서도 6장의 [test_custom_bddl.py](custom_task_validation/test_custom_bddl.py)를 사용한다. 초기 Goal과 zero action을 확인하고, `--predicate-test`를 지정하면 모니터링 녹화가 끝난 뒤 서랍 joint의 판정 시험을 수행한다. 실제 Panda의 서랍 열기는 별도 실행 파일로 검증한다.

먼저 6.2에서 준비한 `custom_tasks/custom_test.bddl`이 있는지 확인한다. 터미널의 현재 위치는 `custom_tasks`나 `libero` 하위 폴더가 아닌, `requirements.txt`와 `custom_tasks`가 있는 LIBERO 루트여야 한다. 이 저장소에서는 `docs/W5/LIBERO`에 해당한다.

```powershell
Test-Path .\custom_tasks\custom_test.bddl
```

결과가 `True`이면 아래 코드 작성으로 진행한다. `False`이면 6.2의 BDDL 복사 과정과 현재 폴더를 확인한다.


<a name="doc-newtaskbddl--71-initial-state에서-goal이-false인지-확인"></a>

##### 7.1) initial state에서 goal이 False인지 확인

현재 서랍 task는 시작할 때 가운데 서랍이 닫혀 있고 goal은 열린 상태이므로 `False`가 예상된다. `True`가 나오면 초기 상태가 이미 goal을 만족하는지 BDDL과 장면을 확인한다.

아래 최소 예제는 환경을 생성한 뒤 초기 Goal을 출력하고 종료한다. 같은 검사는 `test_custom_bddl.py`에도 포함돼 있다. 실행 후 `Initial goal success: False`를 확인한다.

```python
import test_custom_bddl as validation

env = validation.make_env(seed=0, size=512)
try:
    env.reset()
    print("Initial goal success:", bool(env.check_success()))
finally:
    env.close()
```


<a name="doc-newtaskbddl--72-envstepaction이-정상적으로-동작하는지-확인"></a>

##### 7.2) env.step(action)이 정상적으로 동작하는지 확인

실제 서랍을 당기기 전에 값이 모두 0인 `zero action`으로 Action 인터페이스와 관측 갱신을 확인한다. `env.step(action)`은 컨트롤러를 통해 MuJoCo에 명령을 반영하고 제어 step을 진행한 뒤 observation·reward·done·info를 반환한다.

기본 Panda `OSC_POSE`의 Action은 7차원이다.

```text
[dx, dy, dz, dRx, dRy, dRz, gripper]
```

- `dx, dy, dz`: 말단(End-Effector)의 위치 변화 명령
- `dRx, dRy, dRz`: 말단의 회전 변화 명령
- `gripper`: 그리퍼 개폐 명령

이번 검사는 다음 코드를 반복한다. 값이 0이어도 중력·접촉과 물리 시뮬레이션은 계속 진행된다.

```python
import test_custom_bddl as validation
import numpy as np

env = validation.make_env(seed=0, size=512)
try:
    obs = env.reset()
    action = np.zeros(7, dtype=np.float32)
    obs, reward, done, info = env.step(action)
    print("Goal after one step:", bool(env.check_success()))
    print("Image shape:", obs["agentview_image"].shape)
finally:
    env.close()
```

```powershell
& $liberoPython .\test_custom_bddl.py --headless --steps 60 --size 512 --seed 0 --record
```

새 최소 장면에서 60 step을 실행했고 Goal은 계속 `False`였다. 초기 상태는 `reset()`으로 한 번 생성하며, 반복 중에는 `step()`과 관측·Goal 갱신만 수행한다. 결과는 [JSON](images/custom_bddl_result.json)의 `monitoring`에 기록했다.

![zero action 후의 서랍 Task](images/bddl_zero_action_test.png)

![zero action 모니터링 영상](images/custom_bddl_monitoring.gif)

실시간 창으로 보려면 `--headless`를 빼고 실행한다. `cv2.putText()`로 각 frame의 Goal을 표시하며, 창을 클릭한 뒤 `q`, `Q`, `Esc`로 종료한다. `env.close()`와 `cv2.destroyAllWindows()`는 종료 시 실행된다.

이 단계는 **Action 전달 → MuJoCo 진행 → 관측 반환 → Goal 검사**가 연결되는지 확인한 결과다. 서랍을 여는 제어 명령은 아직 입력하지 않았으므로 Goal `False`가 정상이다.


<a name="doc-newtaskbddl--73-bddl-goal-condition-정상-동작-확인"></a>

##### 7.3) BDDL Goal Condition 정상 동작 확인

Panda의 실제 서랍 열기와 별도로, 서랍이 열린 상태에서 `Open` Predicate가 `True`를 반환하는지 확인한다. Goal 정의가 맞는지 먼저 알아야 로봇 동작이 실패했을 때 원인을 구분할 수 있다.

```lisp
(:goal (And (Open wooden_cabinet_1_middle_region)))
```

다음 명령의 `--predicate-test`는 zero action 녹화가 끝난 뒤 joint 값을 직접 바꾼다. 따라서 모니터링 MP4와 직접 상태 변경 시험의 MP4는 별도 파일이다.

```powershell
& $liberoPython .\test_custom_bddl.py --headless --steps 60 --size 512 --seed 0 --record --predicate-test
```

실행 코드의 핵심은 joint의 범위 안에서 값을 설정하고, 시뮬레이터·관측을 갱신한 뒤 Goal을 읽는 것이다.

```python
import test_custom_bddl as validation

env = validation.make_env(seed=0, size=512)
try:
    env.reset()
    joint_id = env.sim.model.joint_name2id(validation.JOINT_NAME)
    low, high = env.sim.model.jnt_range[joint_id]
    for fraction in (0.9, 0.1):
        target = float(low + fraction * (high - low))
        env.sim.data.set_joint_qpos(validation.JOINT_NAME, target)
        obs = validation.refresh_obs(env)
        print("Joint:", target, "Goal:", bool(env.check_success()))
finally:
    env.close()
```

joint `wooden_cabinet_1_middle_level`의 범위는 `[-0.16, 0.01] m`다. 같은 범위에서 두 방향을 검사한 결과는 다음과 같다.

| 직접 설정한 상태 | joint qpos | Goal |
| --- | ---: | --- |
| high 쪽 90% 위치 | −0.007 m | `False` |
| low 쪽 10% 위치 | −0.143 m | `True` |

qpos가 감소하는 방향으로 서랍이 열리며, 사진에서 열린 모습과 `Open=True`가 일치했다. [결과 JSON](images/custom_bddl_result.json)의 `predicate_test`에 설정값과 판정이 있다.

![직접 joint를 설정한 Goal 판정 시험](images/custom_bddl_goal_test.png)

![직접 상태 변경 Predicate 시험](images/custom_bddl_predicate_test.gif)

이 결과는 Predicate의 동작을 확인한 것이다. Panda가 손잡이를 잡고 당긴 결과는 다음 절에서 별도로 확인한다.


<a name="doc-newtaskbddl--74-panda-osc_pose-action으로-실제-서랍-열기-및-task-success-검증"></a>

##### 7.4) Panda OSC_POSE Action으로 실제 서랍 열기 및 Task Success 검증

7.3에서는 가운데 서랍의 MuJoCo joint 값을 직접 변경하여 BDDL의 Goal Condition이 `False → True`로 변경되는지 확인하였다. 7.4에서는 Panda 로봇에 실제 OSC_POSE action을 입력하여 서랍을 열고, 최종적으로 `env.check_success()`가 `True`가 되는지 확인한다.

**7.4에서 사용하는 용어**

**Drawer joint 뜻:** `Drawer`는 서랍, `joint`는 관절 또는 연결부를 뜻한다. 여기서는 **서랍의 이동 관절**, 즉 서랍이 캐비닛에 연결되어 레일을 따라 앞뒤로 움직이도록 하는 부분을 말한다.

실제 서랍으로 생각하면, 서랍 본체는 `body`, 레일을 따라 움직이는 방식은 `joint`, 손잡이의 모양과 접촉 부분은 `geom`에 해당한다. `site`는 물체에 붙여 둔 기준 위치나 영역이다.

| 용어 | 뜻 | 이번 코드에서의 역할 |
| --- | --- | --- |
| `body` | 함께 움직이는 물체의 한 부분 | 가운데 서랍 본체. 여기에 손잡이 geom과 서랍 내부 site가 붙어 있다. |
| `Drawer joint` — 서랍의 이동 관절 | 서랍을 캐비닛에 연결해 레일을 따라 앞뒤로 움직이게 하는 부분 | `wooden_cabinet_1_middle_level`. 한 축을 따라 이동하는 slide joint다. |
| `qpos` | joint의 현재 위치 값 | 이 slide joint에서는 이동량이며 단위는 m다. 현재 값과 goal을 비교해 서랍이 얼마나 열렸는지 확인한다. |
| `joint range` | joint가 움직일 수 있는 위치 범위 | `[-0.16, 0.01]`. 이 범위 자체가 성공 조건은 아니며, 성공 여부는 `env.check_success()`로 확인한다. |
| `joint axis` | joint 위치 값이 증가하는 방향 | 이 서랍이 레일을 따라 움직이는 방향을 나타낸다. 열리는 쪽은 이번 task에서 이 축의 반대 방향이다. |
| `site` | 위치·방향 또는 영역을 지정하는 가상의 기준. 자체적으로 충돌을 만들지는 않는다. | `wooden_cabinet_1_middle_region`은 서랍 내부 영역이다. Panda의 `grip_site`는 그리퍼 제어 기준 위치다. |
| `geom` | 물체를 이루는 모양. 설정에 따라 화면 표시나 충돌 계산에 사용된다. | `wooden_cabinet_1_g29`는 손잡이의 충돌 geom이다. 코드에서는 그 위치를 읽어 그리퍼의 접근 목표로 사용한다. |
| `EEF` / `End-Effector` | 로봇 팔 끝에서 작업하는 부분 | 이번 Panda에서는 그리퍼 끝의 제어 기준 위치를 뜻한다. `obs["robot0_eef_pos"]`로 현재 위치를 읽는다. |
| `local` / `world` 좌표계 | 물체에 붙은 좌표 기준 / 시뮬레이션 전체의 좌표 기준 | 캐비닛이 회전하면 local 축과 world 축도 달라진다. Panda가 어느 방향으로 당길지 정하려면 world axis를 사용한다. |

Joint·site·geom의 기본 정의는 [MuJoCo 공식 XML 문서](https://mujoco.readthedocs.io/en/stable/XMLreference.html#body-joint)를 참고했다. 표의 이름과 값은 현재 LIBERO의 wooden cabinet 모델과 실행 코드를 기준으로 한다.

**서랍 내부 영역과 손잡이 위치의 구분**

`wooden_cabinet_1_middle_region`은 가운데 서랍 내부에 설정된 site다. 7.3에서는 이 영역에 연결된 joint를 찾아 서랍이 열렸는지 확인한다. 이 site의 위치를 그대로 손잡이 위치로 사용하면 서랍 안쪽을 향하게 된다.

7.4에서는 손잡이 geom인 `wooden_cabinet_1_g29`의 위치를 접근 목표로 사용한다. 따라서 joint는 **어느 방향으로 움직이고 얼마나 열렸는지**, 손잡이 geom은 **그리퍼가 어디로 접근해야 하는지**를 확인하는 데 쓰인다.

**코드에 나온 변수 읽기**

- `joint_name2id()` / `geom_name2id()`: 이름으로 해당 joint·geom의 내부 번호를 찾는다. `joint_id`, `body_id`, `handle_id`는 좌표가 아니라 이 번호다.
- `geom_xpos[handle_id]`: 현재 손잡이 geom의 world 좌표 위치를 읽는다. 코드에서는 이를 `handle_pos`에 저장한다.
- `body_xmat[body_id]`: 서랍 body가 world 좌표계에서 어떤 방향을 향하는지 나타내는 회전 행렬이다. `body_rotation @ joint_axis_local`로 local 축을 world 축으로 바꾼다.
- `opening_direction`: 실제로 서랍을 당길 방향이다. 이번 task는 qpos가 감소할 때 열리므로 `-axis_world`를 사용한다.

기존 7.4.1의 정보 확인 내용은 이 단계에 합치고, 실행 코드는 아래 두 파일로 분리한다. 두 파일 모두 LIBERO 루트에 저장하며, `test_custom_bddl.py`에 이어 붙이지 않는다.

| 실행 파일 | 역할 |
| --- | --- |
| [`test_panda_drawer_info.py`](custom_task_validation/test_panda_drawer_info.py) | Panda EEF 위치, Drawer joint world axis, 손잡이 geom 위치 확인 |
| [`test_panda_drawer_action.py`](custom_task_validation/test_panda_drawer_action.py) | 손잡이에 접근 → 잡기 → 당기기 → Task Success 확인 |

두 파일은 각각 `env.reset()`으로 닫힌 초기 상태에서 시작한다. 7.3의 joint 직접 변경 코드를 실행하지 않으므로, 이미 열린 서랍에서 `True`가 나오는 경우와 구분할 수 있다.

**먼저 Panda End-Effector와 Drawer Joint 정보 확인**

7.3에서 확인한 가운데 서랍 joint는 `wooden_cabinet_1_middle_level`이고, 범위는 `[-0.16, 0.01]`이다. `qpos ≈ -0.007`에서는 Goal이 `False`, `qpos ≈ -0.143`에서는 `True`였으므로 joint qpos가 음수 방향으로 이동할수록 열리는 구조임을 확인하였다.

하지만 joint qpos의 음수 방향이 곧바로 world 좌표계의 -X, -Y, -Z를 의미하는 것은 아니다. 따라서 action을 작성하기 전에 Panda End-Effector 위치, 서랍 joint의 world axis, 손잡이 위치를 먼저 확인한다.

LIBERO 루트에 `test_panda_drawer_info.py`를 만들고 아래 전체 코드를 저장한다. 위치와 joint 정보를 출력한 뒤 종료하는 코드다.

```python
"""Inspect the only task fixture and the Panda in the minimal drawer scene."""

import json
import test_custom_bddl as validation


def main():
    env = validation.make_env(seed=0, size=512)
    try:
        obs = env.reset()
        scene = validation.scene_info(env)
        joint_id = env.sim.model.joint_name2id(validation.JOINT_NAME)
        body_id = env.sim.model.jnt_bodyid[joint_id]
        local_axis = env.sim.model.jnt_axis[joint_id]
        world_axis = env.sim.data.body_xmat[body_id].reshape(3, 3) @ local_axis
        handle_id = env.sim.model.geom_name2id("wooden_cabinet_1_g29")
        result = {"scene": scene, "eef_position_m": obs["robot0_eef_pos"].tolist(),
                  "initial_goal": bool(env.check_success()),
                  "initial_checks": validation.init_checks(env),
                  "drawer_joint": validation.JOINT_NAME,
                  "drawer_joint_range_m": env.sim.model.jnt_range[joint_id].tolist(),
                  "drawer_joint_qpos_m": float(env.sim.data.get_joint_qpos(validation.JOINT_NAME)),
                  "drawer_joint_local_axis": local_axis.tolist(),
                  "drawer_joint_world_axis": world_axis.tolist(),
                  "handle_geom": "wooden_cabinet_1_g29",
                  "handle_position_m": env.sim.data.geom_xpos[handle_id].tolist()}
        validation.IMAGES.mkdir(parents=True, exist_ok=True)
        output = validation.IMAGES / "panda_drawer_info.json"
        output.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result, indent=2), flush=True)
        print("Saved:", output, flush=True)
    finally:
        env.close()


if __name__ == "__main__":
    main()
```

LIBERO 루트의 PowerShell 터미널에서 실행한다.

```powershell
& $liberoPython .\test_panda_drawer_info.py
```

출력 JSON에서 `initial_goal: false`, joint range, world axis, 손잡이 geom의 이름과 위치를 확인한다. 현재 asset의 가운데 손잡이 충돌 geom은 `wooden_cabinet_1_g29`다. World axis는 대략 `[0, -1, 0]`이므로 이 배치에서 서랍이 열리는 방향은 반대쪽인 world `+Y`다. 위치는 초기화할 때 달라질 수 있으므로 코드에서 현재 모델의 좌표를 읽어 사용한다.

**Panda OSC_POSE Action으로 실제 서랍 열기**

실제 서랍 열기는 다음 순서로 진행한다.

```text
손잡이 위치와 서랍이 움직이는 축 확인
    ↓
Gripper open → 손잡이 앞쪽 위에서 자세 맞추기 → 손잡이에 접근
    ↓
Gripper close → 손잡이를 잡은 상태로 잠시 유지
    ↓
서랍 opening 방향으로 End-Effector 이동
    ↓
Gripper release → 손잡이에서 후퇴
    ↓
env.check_success(): False → True, 마지막 검증 구간 유지 확인
```

OSC_POSE action의 구성은 7.2와 같으며, 마지막 값으로 gripper를 제어한다. PandaGripper에서는 `-1`이 open, `+1`이 close다. 위치와 회전 오차를 기본 OSC_POSE의 action scale에 맞춰 변환하고, joint 값은 직접 수정하지 않는다.

LIBERO 루트에 `test_panda_drawer_action.py`를 만들고 아래 전체 코드를 저장한다. `HANDLE_GEOM`은 현재 wooden cabinet asset의 손잡이 이름이므로, 다른 asset을 사용하면 정보 확인 코드로 이름을 다시 확인한다.

```python
"""Open the minimal scene's middle drawer using Panda actions only."""

import argparse
import json

import test_custom_bddl as validation
import cv2
import numpy as np
from scipy.spatial.transform import Rotation

JOINT_NAME = validation.JOINT_NAME
HANDLE_GEOM = "wooden_cabinet_1_g29"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--headless", action="store_true", help="Run without an OpenCV window.")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--size", type=int, default=512)
    args = parser.parse_args()
    env = validation.make_env(args.seed, args.size)
    writer = None
    try:
        obs = env.reset()
        initial_goal = bool(env.check_success())
        scene = validation.scene_info(env)
        initial_checks = validation.init_checks(env)
        if initial_goal or not all(initial_checks.values()):
            raise RuntimeError("Start with a correctly placed, closed middle drawer.")
        validation.save_frame(validation.IMAGES / "panda_drawer_action_initial.png", obs,
                              "Panda drawer action: initial | goal=False")
        video_path = validation.IMAGES / "panda_drawer_action.mp4"
        writer = validation.open_writer(video_path, args.size, fps=10)
        writer.write(validation.frame_from(obs, "Panda drawer action: initial | goal=False"))
        initial_joint = float(env.sim.data.get_joint_qpos(JOINT_NAME))
        print("Initial goal success:", initial_goal, flush=True)
        joint_id = env.sim.model.joint_name2id(JOINT_NAME)
        body_id = env.sim.model.jnt_bodyid[joint_id]
        rotation = env.sim.data.body_xmat[body_id].reshape(3, 3)
        axis_world = rotation @ env.sim.model.jnt_axis[joint_id]
        opening_direction = -axis_world / np.linalg.norm(axis_world)
        handle_id = env.sim.model.geom_name2id(HANDLE_GEOM)
        handle_pos = env.sim.data.geom_xpos[handle_id].copy()
        print("Handle position:", handle_pos, flush=True)
        print("Opening direction:", opening_direction, flush=True)
        tool_z = -opening_direction
        tool_x = np.array([0.0, 0.0, 1.0])
        tool_y = np.cross(tool_z, tool_x)
        target_rotation = np.column_stack((tool_x, tool_y, tool_z))
        step_count = 0
        eef_site_id = env.env.robots[0].eef_site_id
        phases = []
        verification_goals = []
        grasp_confirmed = False

        def eef_rotation():
            return env.sim.data.site_xmat[eef_site_id].reshape(3, 3).copy()

        def step_toward(target, gripper, phase):
            nonlocal obs, step_count
            rotation_error = Rotation.from_matrix(target_rotation @ eef_rotation().T).as_rotvec()
            action = np.zeros(7, dtype=np.float32)
            action[:3] = np.clip((target - obs["robot0_eef_pos"]) / .05, -.4, .4)
            action[3:6] = np.clip(rotation_error / .5, -.4, .4)
            action[6] = gripper
            obs, _, _, _ = env.step(action)
            step_count += 1
            if phase == "Verify":
                verification_goals.append(bool(env.check_success()))
            if step_count % 2 == 0:
                writer.write(validation.frame_from(obs, "{} | goal={}".format(phase, env.check_success())))
            if step_count % 25 == 0:
                print("{} | Step: {} | Joint: {:.4f} | Success: {}".format(
                    phase, step_count, env.sim.data.get_joint_qpos(JOINT_NAME), env.check_success()), flush=True)
            if not args.headless:
                cv2.imshow("Panda Drawer Action", validation.frame_from(obs, "{} | goal={}".format(
                    phase, env.check_success())))
                if cv2.waitKey(1) & 0xFF in (ord("q"), ord("Q"), 27):
                    raise KeyboardInterrupt

        def move_to(target, gripper, phase, max_steps=200, hold=False):
            target = np.asarray(target, dtype=float)
            start_step = step_count
            for _ in range(max_steps):
                step_toward(target, gripper, phase)
                error = np.linalg.norm(target - obs["robot0_eef_pos"])
                rotation_error = Rotation.from_matrix(target_rotation @ eef_rotation().T).magnitude()
                if not hold and error < .015 and rotation_error < .12:
                    break
            if not hold and (error >= .015 or rotation_error >= .12):
                raise RuntimeError("{}: EEF error={:.4f} m, rotation error={:.4f} rad".format(
                    phase, error, rotation_error))
            phases.append({"phase": phase, "steps": step_count - start_step,
                           "joint_qpos_m": float(env.sim.data.get_joint_qpos(JOINT_NAME)),
                           "goal": bool(env.check_success())})

        pregrasp = handle_pos + .10 * opening_direction
        above = pregrasp + np.array([0., 0., .15])
        move_to(above, -1., "Above handle")
        move_to(pregrasp, -1., "Before handle")
        move_to(handle_pos, -1., "Approach handle")
        move_to(handle_pos, 1., "Close gripper", max_steps=30, hold=True)
        cabinet = env.env.fixtures_dict["wooden_cabinet_1"]
        gripper = env.env.robots[0].gripper
        # Check both finger pads against the middle drawer's handle geometry.
        grasp_confirmed = bool(env.env._check_grasp(gripper, HANDLE_GEOM))
        start = obs["robot0_eef_pos"].copy()
        start_step = step_count
        for distance in np.linspace(0., .18, 180):
            step_toward(start + distance * opening_direction, 1., "Pull drawer")
            if env.check_success():
                break
        phases.append({"phase": "Pull drawer", "steps": step_count - start_step,
                       "joint_qpos_m": float(env.sim.data.get_joint_qpos(JOINT_NAME)),
                       "goal": bool(env.check_success())})
        if not env.check_success():
            raise RuntimeError("The Panda action did not open the drawer.")
        # Release and retreat, then verify the drawer stays open without hand support.
        released_position = obs["robot0_eef_pos"].copy()
        move_to(released_position, -1., "Release", max_steps=20, hold=True)
        move_to(released_position + .10 * opening_direction + [0., 0., .12], -1., "Retreat")
        move_to(obs["robot0_eef_pos"].copy(), -1., "Verify", max_steps=30, hold=True)
        success = bool(env.check_success())
        gripper_released = not bool(env.env.check_contact(gripper, cabinet))
        if not success or not all(verification_goals) or not gripper_released or not grasp_confirmed:
            raise RuntimeError("Final goal, grasp, release or stability check failed.")
        validation.save_frame(validation.IMAGES / "panda_drawer_action_result.png", obs,
                              "Panda drawer action complete | goal=True")
        result = {"bddl": "custom_tasks/custom_test.bddl", "seed": args.seed,
                  "camera_size": args.size, "scene": scene, "initial_goal": initial_goal,
                  "initial_checks": initial_checks, "initial_drawer_joint_m": initial_joint,
                  "action": {"steps": step_count, "phases": phases,
                    "goal_after_robot_action": success,
                    "final_drawer_joint_m": float(env.sim.data.get_joint_qpos(JOINT_NAME)),
                    "grasp_confirmed": grasp_confirmed, "gripper_released": gripper_released,
                    "verification_steps": len(verification_goals),
                    "goal_true_throughout_verification": all(verification_goals),
                    "direct_object_state_changes_during_action": False,
                    "control_frequency_hz": 20, "video_frequency_hz": 10,
                    "video": str(video_path.relative_to(validation.ROOT))}}
        output = validation.IMAGES / "panda_drawer_action_result.json"
        output.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result, indent=2), flush=True)
        print("Saved:", output, flush=True)
    finally:
        if writer is not None:
            writer.release()
        env.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped by user.", flush=True)
```

![7.4 Panda action 실행 결과: Success True](images/panda_drawer_action_result.png)

저장한 뒤 실행한다. 창에는 각 단계와 현재 성공 여부가 표시된다. 실행 중 영상 창에서 `q`, `Q`, `ESC`를 누르거나 터미널에서 `Ctrl+C`를 누르면 종료한다.

```powershell
& $liberoPython .\test_panda_drawer_action.py
```

창 없이 실행해도 같은 해상도로 기록할 수 있다. 다음 명령은 512×512 사진과 영상을 저장한다.

```powershell
& $liberoPython .\test_panda_drawer_action.py --headless --size 512 --seed 0
```

책상·Panda·캐비닛만 있는 장면에서 `seed=0`으로 다시 실행했다. 초기 `On`·`Close`는 모두 `True`, Goal은 `False`였다. 실제 Action은 **369 step**이었고, 그리퍼가 손잡이에서 떨어진 뒤 마지막 30 step 내내 Goal `True`가 유지됐다. 최종 서랍 joint는 **−0.141538 m**였다. 이 검증 구간도 총 step에 포함된다.

![Panda Action 전 닫힌 서랍](images/panda_drawer_action_initial.png)

![Panda가 실제로 서랍을 여는 과정](images/panda_drawer_action.gif)

[서랍 Action 결과 JSON](images/panda_drawer_action_result.json)

결과 이미지는 `LIBERO/images/panda_drawer_action_result.png`에 저장된다. Panda가 `env.step(action)`으로 손잡이를 잡고 서랍을 연 뒤 `env.check_success()`가 `False → True`로 바뀌면 실제 task 수행에 성공한 것이다. 목표 위치에 도달하지 못하거나 최종 goal이 `False`이면 오류를 출력하므로, 접근 위치와 grasp 상태를 확인한다.


<a name="doc-newtaskbddl--8-bddl-구성-요소-변경-및-새로운-요소-추가를-통한-custom-task-검증"></a>

#### 8. BDDL 구성 요소 변경 및 새로운 요소 추가를 통한 Custom Task 검증


<a name="doc-newtaskbddl--81-검증-목적과-고려-사항"></a>

##### 8.1) 검증 목적과 고려 사항

기존 Tabletop 환경에서 새로운 Custom Task를 정의할 때 `Object`, `Region`, `Init`, `Goal` 네 요소를 검토한다. 네 요소를 모두 변경해야 하는 것은 아니다. 먼저 기존 Task에서 유지할 항목과 바꿀 항목을 정하고, 변경한 정의가 환경의 초기 상태와 성공 판정에 실제로 반영되는지 확인한다.

| 요소 | 구체적으로 고려할 사항 |
| --- | --- |
| `Object` | 조작 대상이 무엇인지, 기존 BDDL의 물체를 그대로 사용할지 또는 LIBERO에 등록된 다른 물체를 `:objects`에 추가할지 정한다. 새 물체를 쓰면 배치할 공간과 초기 조건도 함께 확인한다. |
| `Region` | 물체의 시작 위치와 목표 위치를 어느 `:target`을 기준으로 정의할지 정한다. Table을 유지하고 작업 영역만 바꾸는 경우에는 `main_table`을 그대로 두고 `:ranges`의 좌표가 물체 크기와 로봇 도달 범위에 맞는지 확인한다. |
| `Init` | 시작 시 각 물체가 어느 Region에 놓이고 Fixture가 어떤 상태여야 하는지 정한다. `:init`에서 참조하는 물체와 Region의 이름이 실제 정의와 일치하는지, 초기 배치가 Goal을 이미 만족하지 않는지 확인한다. |
| `Goal` | 성공으로 인정할 물체와 상태 또는 영역을 정한다. `:goal`에 사용한 Predicate가 LIBERO에서 지원되는지 확인하고, 초기 상태에서는 `False`, 목표 상태에서는 `True`가 되는지 검사한다. |

기존 조건이 어떻게 판정되는지 코드를 확인했다. 아래 코드는 `docs/W5/LIBERO/libero/libero/envs/predicates/base_predicates.py`의 [`On`과 `Open` 구현](custom_task_validation/reference_code/libero/libero/envs/predicates/base_predicates.py)에서 가져왔다.

```python
import test_custom_bddl
from libero.libero.envs.predicates.base_predicates import BinaryAtomic, UnaryAtomic

class On(BinaryAtomic):
    def __call__(self, arg1, arg2):
        return arg2.check_ontop(arg1)

class Open(UnaryAtomic):
    def __call__(self, arg):
        return arg.is_open()
```

예를 들어 BDDL의 `(On plate_1 main_table_plate_region)`은 `On`에 접시와 영역을 전달한다. `check_ontop()`이 접시가 그 영역 위에 있다고 판단하면 `True`를 반환한다. `(Open wooden_cabinet_1_middle_region)`은 `is_open()`으로 해당 서랍이 열렸는지 판단한다. `:init`은 시작할 때 만족시킬 조건을, `:goal`은 성공 여부를 확인할 조건을 적는 곳이다. `And`는 여러 조건을 모두 만족해야 한다는 논리 연산자다.

| 요소 | BDDL에서 확인할 항목 | 검증 기준 |
| --- | --- | --- |
| `Object` | `:objects`의 인스턴스 이름과 물체 종류, `:obj_of_interest`의 대상 | 물체 종류가 LIBERO에 등록되어 있고 인스턴스 이름이 중복되지 않는지, Init·Goal에서 참조하는 물체가 실제로 선언되어 생성되는지 확인한다. |
| `Region` | `:regions`의 영역 이름, `:target`, `:ranges`, 필요한 경우 `:yaw_rotation` | `:target`이 존재하는 Table·Fixture·Object를 가리키는지, 좌표 범위와 회전이 유효한지, 물체를 놓을 수 있고 로봇이 도달할 수 있는지 확인한다. Table을 유지하면서 작업 영역만 바꾸는 경우에는 `:target`을 유지하고 `:ranges`를 검토한다. |
| `Init` | `:init`의 각 Predicate와 인수로 사용한 Object·Region·Fixture 이름 | 참조하는 이름과 Predicate가 유효한지, 서로 충돌하는 초기 조건이 없는지, `env.reset()` 후 지정한 위치와 상태가 재현되는지 확인한다. |
| `Goal` | `:goal`의 Predicate, 논리 조합(`And` 등), 목표 대상 | 성공 조건이 Task 지시문과 일치하고 지원되는 Predicate로 표현되는지 확인한다. 초기 상태에서는 `env.check_success()`가 `False`이고 목표를 달성한 상태에서는 `True`인지 검증한다. |

`Fixture`는 캐비닛·스토브처럼 장면에 배치되는 고정 요소이고, `Table`은 물체 배치의 기준면이다. 기존 Fixture와 Table을 유지한다면 추가 선언은 필요 없다. Table 위 작업 영역만 바꾸는 경우에는 Region의 `:target`을 유지하고 `:ranges`를 조정한다. Fixture나 Table 자체를 바꿀 경우에는 연결된 Region과 Init의 참조도 함께 확인한다.

LIBERO에 이미 등록된 물체와 지원되는 Predicate는 BDDL에 추가해 사용할 수 있다. LIBERO에 없는 물체 모델이나 새로운 판정 방식이 필요하다면 BDDL 수정 외에 모델 등록 또는 Predicate 구현이 필요하다. 해당 확장 범위는 뒤에서 별도로 정리한다.


<a name="doc-newtaskbddl--82-새로운-task-설계-및-objectregioninitgoal-선정"></a>

##### 8.2) 새로운 Task 설계 및 Object·Region·Init·Goal 선정

서랍 Task의 로딩·Action·Goal을 확인한 다음, 두 개의 BDDL을 별도로 구성한다. 각 작업에 필요한 물체와 Fixture만 선언한다.

- **검증안 A — 공식 접시 밀기 Task의 요소 재사용:** 공식 `push_the_plate_to_the_front_of_the_stove.bddl`에 있는 `plate_1`, `flat_stove_1`, 시작·목표 Region을 사용한다. 접시의 시작 범위를 조정하고 나머지 물체·Fixture는 제거한다.
- **검증안 B — 등록된 우유를 새 Task에 추가:** `hope_objects.py`의 `Milk` 클래스로 생성하는 `milk`를 사용한다. A의 접시를 놓을 대상으로 유지하고, `milk_1 - milk`와 우유의 Region·Init·Goal을 추가한다. 우유 놓기에 필요 없는 스토브는 제거한다.

6–7장의 `custom_test.bddl`은 서랍장만 있는 파일이다. 접시는 A의 `custom_goal_change.bddl`에서, 우유와 접시는 B의 `custom_milk_task.bddl`에서 각각 선언한다. 두 Task는 같은 책상·Panda·기본 제어 설정을 사용한다.

| 구분 | A: 접시 밀기 | B: 우유를 접시 위에 놓기 |
| --- | --- | --- |
| Task 지시문 | `Push the plate to the front of the stove` | `Put the milk on the plate` |
| Object·Fixture | `plate_1 - plate`, `flat_stove_1 - flat_stove`, `main_table - table` | `milk_1 - milk`, `plate_1 - plate`, `main_table - table` |
| Region | 접시 시작 위치, 스토브 위치, 스토브 앞 목표 영역 | 접시 시작 위치와 새 `milk_region` |
| Init | 접시와 스토브의 `On` 2개 | 접시와 우유의 `On` 2개 |
| Goal | `(On plate_1 main_table_stove_front_region)` | `(On milk_1 plate_1)` |
| 함께 맞출 항목 | `:language`, `:obj_of_interest`의 접시·목표 Region | `:language`, `:obj_of_interest`의 우유·접시 |

**우유 모델의 출처와 원래 Tabletop 장면**

`milk`는 [hope_objects.py](custom_task_validation/reference_code/libero/libero/envs/objects/hope_objects.py)의 `Milk` 클래스가 [milk.xml](custom_task_validation/reference_code/libero/libero/assets/stable_hope_objects/milk/milk.xml)을 읽어 생성하는 등록 물체다. 이 모델을 사용하는 공식 Tabletop 예시는 [LIVING_ROOM_SCENE2_pick_up_the_milk_and_put_it_in_the_basket.bddl](custom_task_validation/reference_code/libero/libero/bddl_files/libero_90/LIVING_ROOM_SCENE2_pick_up_the_milk_and_put_it_in_the_basket.bddl)이다.

[test_milk_source_scene.py](custom_task_validation/test_milk_source_scene.py)로 이 공식 파일을 원래 구성대로 `reset()`하고 초기 장면을 렌더링했다. 아래 사진의 가운데 아래쪽, 빨간 `Milk` 글자가 있는 상자가 우유다. 이 사진은 물체 출처를 확인하는 자료이므로 원본 Task의 바구니와 주변 식품도 함께 보인다.

![같은 milk 모델을 사용하는 공식 Living Room Tabletop의 원래 배치](images/milk_source_scene.png)

원본 Task와 새 B Task는 모두 `milk_1 - milk`를 선언하고 같은 `Milk` 모델을 생성한다. 원본에서는 우유를 바구니에 넣고, B에서는 접시 위에 놓는다. B의 실행 장면에는 우유와 접시만 남긴다. 원본 장면의 [렌더링 결과 JSON](images/milk_source_scene.json)에는 BDDL 경로·Problem 이름·물체 목록을 기록했다.

```powershell
& $liberoPython .\test_milk_source_scene.py
```

A·B는 모두 `reset()` 후 초기 Goal이 `False`인지 확인하고, Panda Action으로 목표를 달성한 뒤 `check_success()`가 `True`인지 확인한다. 별도로 상태를 직접 바꾸는 Predicate 검사도 수행하되 실제 동작 영상과 구분한다.


<a name="doc-newtaskbddl--83-변경-요소를-반영한-custom-bddl-작성"></a>

##### 8.3) 변경 요소를 반영한 Custom BDDL 작성

8.2에서 정의한 검증안 A와 검증안 B를 실제 BDDL 파일로 작성한다.

작성하기 전에 LIBERO 공식 파일을 기준으로 사용할 요소가 실제로 존재하는지 확인

```text
검증안 A
push_the_plate_to_the_front_of_the_stove.bddl
→ LIBERO 공식 BDDL에 실제 존재

검증안 B에서 사용하는 milk
hope_objects.py
→ Milk class 실제 존재

milk_1 - milk
→ 기존 LIBERO BDDL에서 실제 사용

(On milk_1 ...)
→ 기존 LIBERO BDDL의 Init에서 실제 사용

(On object plate_1)
→ 기존 put_the_bowl_on_the_plate.bddl에서 실제 사용
```

따라서 검증안 A는 LIBERO의 공식 Task를 바탕으로 시작 Region 범위를 조정하고,
검증안 B는 LIBERO에 실제로 존재하는 Object와 Predicate를 조합하여
현재 BDDL에는 없는 새로운 Task를 작성한다.

단, 검증안 B의 `milk + main_table + plate` 조합 자체가
LIBERO 공식 BDDL에 그대로 존재하는 것은 아니다.

즉 검증안 B는 다음과 같다.

```text
실제로 존재하는 LIBERO 요소
        +
새로운 BDDL 조합
        ↓
Custom Task 작성
```

실제 환경에서 정상적으로 생성되는지는 8.4에서 검증한다.

---


<a name="doc-newtaskbddl--831-검증용-bddl-파일-분리"></a>

###### 8.3.1) 검증용 BDDL 파일 분리

기존 `custom_test.bddl`은 서랍 Task 기준 파일로 그대로 보관한다.

검증안 A와 B는 다음 두 파일로 분리한다.

```text
custom_tasks/

├── custom_test.bddl
│   └── 기존 가운데 서랍 Task
│
├── custom_goal_change.bddl
│   └── 검증안 A
│       공식 접시·스토브 사용, 접시 시작 Region 범위 조정
│
└── custom_milk_task.bddl
    └── 검증안 B
        milk Object + 새 Region + 새 Init + 새 Goal
```

---


<a name="doc-newtaskbddl--832-검증안-a--공식-접시-밀기-task를-기반으로-작성"></a>

###### 8.3.2) 검증안 A — 공식 접시 밀기 Task를 기반으로 작성

검증안 A의 Task는 다음과 같다.

```text
Push the plate to the front of the stove
```

이 Task는 LIBERO 공식 BDDL에 실제로 존재한다.

파일 위치:

```text
libero/libero/bddl_files/libero_goal/
push_the_plate_to_the_front_of_the_stove.bddl
```

공식 BDDL을 복사한 뒤 접시·스토브와 그 Region·Init·Goal만 남긴다. 캐비닛·와인 랙·그릇·와인병·크림치즈와 그 참조는 삭제한다. 접시 시작 Region은 초기 `On` 판정과 사진의 배치가 일치하도록 범위를 조정한다.

LIBERO 루트의 PowerShell에서 실행한다. 작성된 BDDL이 있으면 복사를 건너뛴다.

```powershell
if (-not (Test-Path -LiteralPath ".\custom_tasks\custom_goal_change.bddl")) {
    Copy-Item `
    ".\libero\libero\bddl_files\libero_goal\push_the_plate_to_the_front_of_the_stove.bddl" `
    ".\custom_tasks\custom_goal_change.bddl" `
    -Force
}
```

복사한 파일의 내용을 확인한 뒤, VSCode 탐색기에서 열어 아래 Region 범위를 적용한다.

```powershell
Get-Content .\custom_tasks\custom_goal_change.bddl
```

| 시작 Region | 적용할 `:ranges` | 유지하는 것 |
| --- | --- | --- |
| `plate_region` | `(0.03 -0.04 0.07 0.0)` | 중심 `(0.05, -0.02)`, `:target main_table` |

접시 Region은 중심을 유지하고 폭을 0.02 m에서 0.04 m로 넓혔다. A·B에 같은 접시 범위를 적용했으며, `seed=0`에서 `env.reset()` 후 각 `On` 조건을 다시 평가해 확인한다.

수정한 파일을 저장한 뒤 내용을 확인한다.

```powershell
Get-Content .\custom_tasks\custom_goal_change.bddl
```

검증안 A의 핵심 정의는 다음과 같다.

```lisp
(:language Push the plate to the front of the stove)
```

Object는 기존 `plate_1`을 그대로 사용한다.

```lisp
(:objects
    plate_1 - plate
)
```

plate의 초기 Region 이름과 중심은 유지하고 범위를 다음과 같이 적용한다.

```lisp
(plate_region
    (:target main_table)
    (:ranges (
        (0.03 -0.04 0.07 0.0)
    ))
)
```

초기 상태는 다음과 같다.

```lisp
(On plate_1 main_table_plate_region)
```

Goal에서 사용하는 `stove_front_region` 역시
기존 BDDL에 실제로 존재한다.

```lisp
(stove_front_region
    (:target main_table)
    (:ranges (
        (-0.09 0.16999999999999998 -0.010000000000000002 0.25)
    ))
)
```

`obj_of_interest`는 공식 BDDL과 동일하게 다음 두 항목을 사용한다.

```lisp
(:obj_of_interest
    plate_1
    main_table_stove_front_region
)
```

Goal은 다음과 같다.

```lisp
(:goal
    (And
        (On plate_1 main_table_stove_front_region)
    )
)
```

따라서 검증안 A의 구조는 다음과 같다.

```text
plate_1

초기 상태:
main_table_plate_region

        ↓
Panda Action

목표 상태:
main_table_stove_front_region

        ↓

(On plate_1 main_table_stove_front_region)

        ↓

env.check_success()
False → True
```

검증안 A에서는 새로운 Object나 Region을 추가하지 않는다.

```text
Object  → 공식 접시 밀기 Task의 접시 사용
Region  → 접시 시작 범위 조정, 스토브 앞 목표 영역 유지
Init    → 접시·스토브 배치 조건 유지
Goal    → 공식 접시 밀기 Task의 Goal 유지
```

서랍 작업에서 접시 이동으로 Task를 바꾸어도 같은 실행 파이프라인이 연결되는지 확인한다. 접시·스토브와 Goal은 공식 접시 밀기 Task의 정의를 재사용한다. 최종 [전체 BDDL](custom_task_validation/custom_tasks/custom_goal_change.bddl)에는 이 두 대상과 책상만 있다.

---


<a name="doc-newtaskbddl--833-검증안-b--milk-object를-추가한-새로운-custom-bddl-작성"></a>

###### 8.3.3) 검증안 B — milk Object를 추가한 새로운 Custom BDDL 작성

검증안 B의 Task는 다음과 같다.

```text
Put the milk on the plate
```

현재 `custom_test.bddl`에는 `milk`가 존재하지 않는다.

하지만 LIBERO의

```text
libero/libero/envs/objects/hope_objects.py
```

파일에는 `Milk`가 실제 Object로 등록되어 있다. 다음 코드로 이 클래스를 가져와 `milk_1` 모델을 생성할 수 있다.

```python
import test_custom_bddl  # Windows renderer and log setup
from libero.libero.envs.objects.hope_objects import Milk

milk = Milk(name="milk_1")
print("Object class:", type(milk).__name__)
print("Instance name:", milk.name)
```

또한 LIBERO 공식 BDDL인

```text
LIVING_ROOM_SCENE2_pick_up_the_milk_and_put_it_in_the_basket.bddl
```

에서도 실제로 다음 선언을 사용한다.

```lisp
milk_1 - milk
```

따라서 새로운 Object 모델을 만드는 것이 아니라
LIBERO가 이미 지원하는 `milk` Object의 instance인
`milk_1`을 현재 Tabletop BDDL에 추가한다.

A의 BDDL을 복사해 접시 정의를 재사용하고, B에서 불필요한 스토브·스토브 Region·Init을 삭제한다.

```powershell
if (-not (Test-Path -LiteralPath ".\custom_tasks\custom_milk_task.bddl")) {
    Copy-Item `
    ".\custom_tasks\custom_goal_change.bddl" `
    ".\custom_tasks\custom_milk_task.bddl" `
    -Force
}
```

파일 내용을 확인하고, VSCode 탐색기에서 열어 수정한다.

```powershell
Get-Content .\custom_tasks\custom_milk_task.bddl
```

접시의 시작 Region·Init은 A와 같게 두고, 아래 절차로 우유의 선언과 조건을 추가한다.

---


<a name="doc-newtaskbddl--834-새로운-milk-region-추가"></a>

###### 8.3.4) 새로운 milk Region 추가

`milk_1`을 초기 상태에서 `main_table` 위에 배치하려면
새로운 Region이 필요하다.

이번에는 임의의 좌표를 새로 추측하지 않고,
현재 동일한 Tabletop 환경에서 LIBERO 공식 BDDL이 실제로 사용하는
`stove_front_region`의 좌표 범위를 기준으로 사용한다.

공식 Region은 다음과 같다.

```lisp
(stove_front_region
    (:target main_table)
    (:ranges (
        (-0.09 0.16999999999999998 -0.010000000000000002 0.25)
    ))
)
```

이 좌표는 현재 Tabletop 장면에서 실제 BDDL이 사용하는
`main_table` 위의 영역이다.

검증안 B에서는 같은 좌표 범위를 사용하지만
새로운 Region 이름인 `milk_region`을 만든다.

`:regions` 내부에 다음 내용을 추가한다.

```lisp
(milk_region
    (:target main_table)
    (:ranges (
        (-0.09 0.16999999999999998 -0.010000000000000002 0.25)
    ))
)
```

즉,

```text
기존 실제 Region
stove_front_region
        ↓
동일한 main_table 좌표 범위 사용
        ↓
새 Region 이름
milk_region
```

으로 작성한다.

Region 이름이 `milk_region`이고 target이 `main_table`이므로
Init에서 사용하는 전체 Region 이름은 다음과 같다.

```text
main_table_milk_region
```

공식 파일에 있는 좌표라도 우유의 크기와 접근 경로에 맞는지는 확인해야 한다. `milk_1`의 초기 배치와 충돌 여부는 8.4의 `env.reset()` 결과로 검증했다.

---


<a name="doc-newtaskbddl--835-milk-object-추가"></a>

###### 8.3.5) milk Object 추가

`:objects`에 다음 한 줄을 추가한다.

```lisp
milk_1 - milk
```

변경 후 다음과 같다.

```lisp
(:objects
    plate_1 - plate
    milk_1 - milk
)
```

여기서

```text
milk
= LIBERO에 실제 등록되어 있는 Object type

milk_1
= 현재 Custom BDDL에서 새로 만든 instance
```

이다.

---


<a name="doc-newtaskbddl--836-obj_of_interest-변경"></a>

###### 8.3.6) obj_of_interest 변경

A의 `obj_of_interest`는 다음과 같다.

```lisp
(:obj_of_interest
    plate_1
    main_table_stove_front_region
)
```

새로운 Task에서는 `milk_1`을 조작하여 `plate_1` 위에 올리는 것이므로
두 Object를 사용한다.

```lisp
(:obj_of_interest
    milk_1
    plate_1
)
```

기존 LIBERO의 Object-to-Object Task에서도
조작 대상과 목표 대상을 함께 `obj_of_interest`에 지정하는 형태를 사용한다.

---


<a name="doc-newtaskbddl--837-새로운-init-condition-추가"></a>

###### 8.3.7) 새로운 Init Condition 추가

접시의 Init을 유지하고 우유의 초기 배치 조건을 추가한다.

```lisp
(On milk_1 main_table_milk_region)
```

전체 Init은 다음과 같다.

```lisp
(:init
    (On plate_1 main_table_plate_region)
    (On milk_1 main_table_milk_region)
)
```

따라서 `env.reset()`을 실행하면 의도한 초기 상태는 다음과 같다.

```text
milk_1
    ↓
main_table_milk_region

plate_1
    ↓
main_table_plate_region
```

milk와 plate가 서로 다른 Region에서 시작하므로
초기 Goal은 `False`가 되어야 한다.

---


<a name="doc-newtaskbddl--838-새로운-goal-작성"></a>

###### 8.3.8) 새로운 Goal 작성

기존 Goal:

```lisp
(:goal
    (And
        (On plate_1 main_table_stove_front_region)
    )
)
```

을 제거하고 다음 Goal을 사용한다.

```lisp
(:goal
    (And
        (On milk_1 plate_1)
    )
)
```

`On` Predicate 자체는 기존 LIBERO에서 실제로 사용되고 있으며,
Object를 `plate_1` 위에 올려놓는 Goal 역시
기존 `put_the_bowl_on_the_plate.bddl`에서 사용되는 방식이다.

이번 Custom Task에서는 그 첫 번째 Object만

```text
akita_black_bowl_1
```

대신

```text
milk_1
```

으로 변경한다.

따라서 목표 상태는 다음과 같다.

```text
milk_1
        ↓
plate_1 위로 이동
        ↓
(On milk_1 plate_1)
        ↓
env.check_success() == True
```

---


<a name="doc-newtaskbddl--839-custom_milk_taskbddl-전체-코드"></a>

###### 8.3.9) custom_milk_task.bddl 전체 코드

최종 파일에는 책상·접시·우유와 그 Region·Init·Goal만 남긴다.

```lisp
(define (problem LIBERO_Tabletop_Manipulation)
  (:domain robosuite)
  (:language Put the milk on the plate)
  (:regions
    (plate_region (:target main_table) (:ranges ((0.03 -0.04 0.07 0.0))))
    (milk_region (:target main_table) (:ranges ((-0.09 0.17 -0.01 0.25))))
  )
  (:fixtures
    main_table - table
  )
  (:objects
    plate_1 - plate
    milk_1 - milk
  )
  (:obj_of_interest milk_1 plate_1)
  (:init
    (On plate_1 main_table_plate_region)
    (On milk_1 main_table_milk_region)
  )
  (:goal (And (On milk_1 plate_1)))
)
```


<a name="doc-newtaskbddl--8310-작성한-두-bddl-확인"></a>

###### 8.3.10) 작성한 두 BDDL 확인

검증안 A:

```powershell
Get-Content .\custom_tasks\custom_goal_change.bddl
```

다음 항목을 확인한다.

```text
Push the plate to the front of the stove

plate_1

main_table_stove_front_region

(On plate_1 main_table_stove_front_region)
```

검증안 B:

```powershell
Get-Content .\custom_tasks\custom_milk_task.bddl
```

다음 항목을 확인한다.

```text
Put the milk on the plate

milk_region

milk_1 - milk

milk_1
plate_1

(On milk_1 main_table_milk_region)

(On milk_1 plate_1)
```

이 단계까지는 BDDL 파일을 작성한 것이다.

검증안 A는 LIBERO 공식 BDDL을 바탕으로 하며, 접시 시작 Region의 범위를 조정하고 미사용 Region을 정리했다. 사용한 Object와 Goal은 공식 정의를 따른다.

검증안 B는 기존 `milk`, `main_table`, `plate`를 조합해 작성한 새 Task다.

다음 8.4에서 두 파일을 각각 `OffScreenRenderEnv`에 전달하여

```text
BDDL Parser 성공
        ↓
환경 생성 성공
        ↓
env.reset() 성공
        ↓
Object 실제 생성 확인
        ↓
초기 배치 확인
        ↓
Initial Goal == False 확인
```

순서로 실제 시뮬레이션에서 검증한다.

<a name="doc-newtaskbddl--84-환경-로딩과-초기-상태-검증"></a>

##### 8.4) 환경 로딩과 초기 상태 검증

8.3에서 작성한 두 파일을 각각 `OffScreenRenderEnv`에 전달했다. 실행 코드는 [`test_custom_task_variants.py`](custom_task_validation/test_custom_task_variants.py)이며, 파일은 앞 절과 같은 `docs/W5/LIBERO` 루트에 둔다. Windows의 `libero` conda 환경(Python 3.8.13), `MUJOCO_GL=wgl`, `seed=0`, `agentview` 512×512을 사용했다. 스크립트는 이 환경에서 오래 걸리는 Numba 초기화를 피하기 위해 `NUMBA_DISABLE_JIT=1`을 설정한다.

```powershell
& $liberoPython .\test_custom_task_variants.py --task both --seed 0 --size 512
```

각 환경에서 BDDL 로딩, `env.reset()`, 화면 저장, 초기 `env.check_success()`를 확인했다. 성공 판정이 처음부터 `True`라면 Task가 시작 전에 끝난 것이므로 초기 조건과 Goal을 다시 검토해야 한다.

| 확인 항목 | 검증안 A: 접시 이동 | 검증안 B: 우유 추가 |
| --- | --- | --- |
| BDDL 로딩·환경 생성·`reset()` | 성공 | 성공 |
| 장면에 생성된 조작 대상 | `plate_1` 확인 | `milk_1`, `plate_1` 확인 |
| 초기 장면 | 접시가 시작 위치에 있음 | 우유 상자가 접시와 떨어진 위치에 보임 |
| 초기 `check_success()` | `False` | `False` |
| `:init`의 `On` 조건 재평가 | 2개 모두 `True` | 2개 모두 `True` |

사진에서 확인한 배치를 코드로도 확인했다. A·B 각각 2개의 초기 `On` 조건이 모두 `True`였다. B의 우유는 지정한 `milk_region` 위에 있었고, 다른 물체나 고정물과 의도하지 않은 접촉도 없었다. 조건별 결과는 [A 결과 JSON](images/custom_task_validation/A_result.json)과 [B 결과 JSON](images/custom_task_validation/B_result.json)에 있다.

아래 사진에서 A·B의 초기 장면을 확인할 수 있다. 사진에서 B의 우유가 보인다는 사실은 `milk_1`이 시뮬레이터 장면에 생성됐다는 시각적 근거다. 화면 밖에서 생성됐거나 다른 물체와 겹친 경우를 성공으로 처리하지 않기 위해 사진을 함께 확인했다.

![검증안 A의 초기 장면](images/custom_task_validation/A_initial.png)

![검증안 B의 초기 장면](images/custom_task_validation/B_initial.png)

8.5의 동작 움짤은 위 초기 장면에서 시작해 실제 `env.step(action)` 실행을 보여 준다.


<a name="doc-newtaskbddl--85-action-실행과-goal-condition-검증"></a>

##### 8.5) Action 실행과 Goal Condition 검증

Panda의 7차원 `OSC_POSE` action을 `env.step(action)`에 전달해 두 작업을 수행했다. 그리퍼의 현재 위치와 자세를 읽어 목표와의 오차를 줄인다. A는 닫힌 그리퍼를 접시 표면에 접촉시킨 뒤, 접시를 들어 올리지 않고 +Y와 -X 방향으로 이동시킨다. B는 우유를 잡아 들어 올리고 접시 위로 옮긴 뒤 그리퍼를 연다. 두 경우 모두 그리퍼를 물러나게 한 뒤 Goal을 다시 확인했다.

| 구분 | 총 Panda action step 수 | 영상에서 확인한 것 | action 종료 후 Goal |
| --- | ---: | --- | --- |
| A | 645 | 접시가 테이블 위에서 이동해 스토브 앞 목표 Region에 도달함 | `True` |
| B | 273 | 우유를 잡아 약 0.170 m 들어 올린 뒤 접시 위에 놓고 그리퍼를 놓음 | `True` |

총 step 수에는 마지막 Goal 검증 구간(A 40 step, B 30 step)이 포함된다.

![검증안 A의 action 종료 장면](images/custom_task_validation/A_action_end.png)

![검증안 B의 action 종료 장면](images/custom_task_validation/B_action_end.png)

동작 전 과정은 아래 A·B 움짤에서 볼 수 있다. A는 접촉 종료 후 40 step, B는 놓기와 후퇴 후 30 step 동안 Goal이 계속 `True`였다. 최종 상태에서 물체는 그리퍼에 잡혀 있지 않았다. 영상의 동작 구간에서는 물체 위치나 관절 상태를 직접 바꾸지 않았다.

| A: 접시 이동 | B: 우유를 접시 위에 놓기 |
| --- | --- |
| ![A 성공 영상 미리보기](images/custom_task_validation/A_robot_action.gif) | ![B 성공 영상 미리보기](images/custom_task_validation/B_robot_action.gif) |

Goal 정의가 작동하는지는 별도 시험으로 확인했다. 같은 seed로 다시 `reset()`하고 20 step 동안 초기 물체를 안정시킨 뒤, A는 접시의 자유 관절 위치를 목표 Region 중심으로, B는 우유의 위치를 접시 위로 **직접** 옮겼다. `sim.forward()`로 상태를 반영하고 30 step 동안 물리 시뮬레이션을 진행한 뒤 사진과 `env.check_success()`를 확인했다. 두 경우 모두 `False → True`가 나왔다.

| 구분 | 초기 Goal | 물체 상태 직접 변경 후 Goal | 해석 |
| --- | --- | --- | --- |
| A | `False` | `True` | `(On plate_1 main_table_stove_front_region)` 판정 동작 |
| B | `False` | `True` | `(On milk_1 plate_1)` 판정 동작 |

![검증안 A의 Goal 판정 시험](images/custom_task_validation/A_predicate_probe.png)

![검증안 B의 Goal 판정 시험](images/custom_task_validation/B_predicate_probe.png)

이 두 사진은 **직접 상태 변경 시험**의 결과다. B의 `On`은 두 물체의 접촉과 높이·수평 위치 관계를 검사한다. 수치 기록은 [A 결과 JSON](images/custom_task_validation/A_result.json)과 [B 결과 JSON](images/custom_task_validation/B_result.json)에 남겼다. 두 작업은 `seed=0`의 초기 배치에서 작성한 제어 규칙으로 수행했다.


<a name="doc-newtaskbddl--86-bddl로-설정-가능한-범위와-libero에-없는-새로운-요소를-추가할-때-필요한-확장-구조-정리"></a>

##### 8.6) BDDL로 설정 가능한 범위와 LIBERO에 없는 새로운 요소를 추가할 때 필요한 확장 구조 정리

이번 검증안 B는 **LIBERO에 이미 등록된** `milk` 물체를 새 BDDL에서 사용한 사례다.

| 바꾸려는 것 | BDDL만으로 가능한 범위 | 추가 구현이 필요한 경우 |
| --- | --- | --- |
| Object·Fixture | 등록된 종류를 `:objects`, `:fixtures`에서 선택하고 인스턴스 이름을 지정 | 새로운 형상·물성의 물체는 asset과 [Object 등록 코드](custom_task_validation/reference_code/libero/libero/envs/objects/hope_objects.py) 필요 |
| Region·Init | 기존 장면의 기준 대상에 대해 `:target`, `:ranges`, 지원되는 초기 Predicate를 지정 | 새 장면 구조나 지원되지 않는 초기 상태는 환경 코드와 초기화 방식 수정 필요 |
| Goal | [기존 Predicate](custom_task_validation/reference_code/libero/libero/envs/predicates/base_predicates.py)의 `On`, `Open` 등을 조합 | 새로운 판정 의미는 Predicate 구현 및 등록 필요 |
| 로봇·카메라·제어 | BDDL에서 고르는 Task 조건과 별개 | 로봇 모델, 작업대 크기, 카메라와 컨트롤러는 [환경 생성 코드](custom_task_validation/reference_code/libero/libero/envs/bddl_base_domain.py)와 [wrapper 설정](custom_task_validation/reference_code/libero/libero/envs/env_wrapper.py)에서 변경 |

![기존 LIBERO 물체를 추가한 검증안 B의 장면](images/custom_task_validation/B_initial.png)


---


<a name="doc-newtaskbddl--9-bddl에서-표현할-수-없는-요소를-libero-코드로-확장한-custom-task-검증"></a>

#### 9. BDDL에서 표현할 수 없는 요소를 LIBERO 코드로 확장한 Custom Task 검증


<a name="doc-newtaskbddl--91-검증-목적과-공통-기준"></a>

##### 9.1) 검증 목적과 공통 기준

8장에서는 기존 LIBERO에 등록된 물체와 Predicate를 BDDL에서 다시 조합했다. 9장에서는 그 범위를 한 단계 넓힌다. 새 물체(C), 새 고정 지지대(D), 새 성공 조건(E), 카메라·제어 설정(F)을 실제 코드에 추가하고, 각 요소를 참조하는 BDDL이 시뮬레이터에서 실행되는지 확인한다. **새 요소가 화면에 나타나고 Panda의 동작으로 Goal에 도달하는지** 확인한다.

네 사례 모두 같은 Tabletop 작업대와 Panda를 사용한다. C에는 상자·접시, D에는 우유·받침대, E·F에는 우유·접시만 남겼다. 캐비닛·스토브·와인병 등 각 Task의 조건과 동작에 필요 없는 요소는 선언과 참조를 함께 삭제했다. 실행 코드는 [test_extended_custom_tasks.py](custom_task_validation/test_extended_custom_tasks.py)이며, Windows `libero` 환경에서 `seed=0`, 512×512 화면으로 최종 실행 결과를 각각 한 번 기록했다. 각 실험에서 `env.reset()` 직후 `:init`의 `On` 조건을 다시 검사하고 초기 Goal `False`를 확인했다. 이후 미리 정한 경유점을 따라가는 규칙 기반 제어로 `env.step(action)`에 접근·파지·들기·이동·놓기·그리퍼 이탈 명령을 전달했다. 마지막에는 추가 제어 step을 실행하면서 Goal이 계속 `True`인지 확인했다. Action 구간에는 물체의 MuJoCo 상태를 직접 바꾸지 않았다.

```powershell
& $liberoPython .\test_extended_custom_tasks.py --case all --seed 0 --size 512
```


<a name="doc-newtaskbddl--911-bddl-밖에서-작성해야-하는-코드"></a>

###### 9.1.1) BDDL 밖에서 작성해야 하는 코드

8.6에서 정리한 확장 항목은 아래 파일에서 구현한다. BDDL에는 구현된 요소의 이름과 작업 조건을 적고, Python과 XML에는 **그 요소를 생성하거나 상태를 판정하는 방법**을 작성해야 한다. 파일 경로는 기존 실행 파일과 같은 LIBERO 루트를 기준으로 한다.

| 확장 항목 | 코드에서 작성해야 하는 내용 | 적용 방법을 설명하는 절 |
| --- | --- | --- |
| 새 Object의 형상·물성 | `libero/libero/assets/`의 XML에 충돌·시각 형상, 크기, 질량, 마찰, 배치 기준 site를 정의한다. `libero/libero/envs/objects/`의 클래스에서 XML 경로·자유 관절·회전 범위를 지정하고 `@register_object`로 등록한다. | 9.2.2 C의 XML·Object 클래스 |
| 새 장면·초기 상태 | 장면 XML과 Arena 연결, Fixture·Region 생성, 배치 sampler, 초기 관절·물체 상태를 작성한다. 기존 환경에서 처리할 수 없는 부분은 새 Problem과 초기화 코드로 확장한다. | 9.3.2 D의 Fixture·배치 코드, 9.3.6 장면·Init 확장 |
| 새 Goal 의미 | Predicate 클래스의 `__call__()`에 검사할 대상·접촉·거리·자세 기준과 `True/False` 반환을 작성한다. 실행 전에 Predicate 사전에 이름을 등록한다. | 9.4.2 E의 함수·등록 코드 |
| 로봇·작업대·카메라·제어 | 로봇 모델과 초기 관절각, 작업대 크기·높이, 카메라 위치·방향, 컨트롤러 설정을 작성한다. Wrapper에서 사용할 로봇·카메라·제어 종류를 선택한다. | 9.5.2 F의 카메라·제어 코드, 9.5.6 로봇·작업대 설정 |

구현 후에는 **모듈 import·등록 → BDDL에서 이름 연결 → `reset()`과 Init 확인 → Panda Action → Goal·사진·영상 확인** 순서로 검증한다. Table 위 영역이나 이미 지원되는 Init만 바꾸는 경우에는 `:target`, `:ranges`, `:init`을 수정하면 된다.


<a name="doc-newtaskbddl--92-c--libero에-없던-object-모델-추가"></a>

##### 9.2) C — LIBERO에 없던 Object 모델 추가


<a name="doc-newtaskbddl--921-새-물체를-추가하는-일반적인-방법"></a>

###### 9.2.1) 새 물체를 추가하는 일반적인 방법

LIBERO에 없는 물체를 추가할 때는 **모델 작성 → 클래스 구현·등록 → BDDL 선언 → 시뮬레이션 확인** 순서로 진행한다. 여기서는 MuJoCo XML로 물체를 정의하는 방법을 설명한다. **Asset**은 형상과 물리 속성을 담은 모델 파일이고, **Registry**는 BDDL의 종류 이름과 Python 클래스를 연결하는 목록이다.

1. **물체 모델을 작성한다.** `libero/libero/assets/` 아래에 XML을 만들고 충돌 형상, 크기, 질량 또는 밀도, 마찰을 정의한다. 색·표시용 형상을 따로 만들 경우에는 충돌 여부도 지정한다. `MujocoXMLObject`가 읽는 body 구조와 `bottom_site`·`top_site`·`horizontal_radius_site`를 갖춘 기존 물체 XML을 참고할 수 있다. 이 site들은 배치 높이와 수평 크기를 계산하는 정보다.
2. **물체 클래스를 작성한다.** `libero/libero/envs/objects/`에서 `MujocoXMLObject`를 상속하고 XML 경로를 연결한다. Tabletop의 조작 물체에는 위치·자세를 바꿀 수 있는 `free` joint를 두며, 배치기가 사용할 `rotation`, `rotation_axis`, `object_properties`도 지정한다.
3. **종류 이름을 등록한다.** 클래스에 `@register_object`를 붙이고 실행 전에 해당 모듈을 import한다. 이 데코레이터는 클래스 정의 시 등록 함수를 실행하는 표기다. 현재 LIBERO는 클래스 이름에서 종류 이름을 만들므로, BDDL에는 등록된 이름을 사용한다.
4. **Task에 연결한다.** `:objects`에 인스턴스 이름과 물체 종류를 선언하고, 시작 Region·Init·Goal을 작성한다. 인스턴스 이름은 장면의 개별 물체를 가리킨다.
5. **생성과 동작을 확인한다.** `reset()` 후 사진과 Init 판정을 대조하고, 물체가 겹치거나 떠 있지 않은지 확인한다. 이후 파지·이동·놓기 Action을 실행해 화면의 결과와 Goal 판정이 일치하는지 검사한다.


<a name="doc-newtaskbddl--922-실험-예시--파란색-표식-상자의-모델과-등록"></a>

###### 9.2.2) 실험 예시 — 파란색 표식 상자의 모델과 등록

Task는 **새로 만든 파란색 표식 상자를 접시 위에 놓기**다. `milk`처럼 기존에 등록된 물체의 인스턴스를 늘리는 경우와 달리, 이 사례에서는 물체의 형상과 등록 클래스를 새로 만들었다.

| 요소 | C에서 사용한 정의 |
| --- | --- |
| Object | 새 종류 `custom_marker_box`, 장면 인스턴스 `custom_marker_box_1` |
| Region | `main_table`의 `custom_marker_box_region`에서 시작 |
| Init | `(On custom_marker_box_1 main_table_custom_marker_box_region)` |
| Goal | `(On custom_marker_box_1 plate_1)` |

접시는 8장에서 사용한 `plate_1`을 유지했다. 따라서 결과 차이는 새 물체 모델과 그 초기 배치에서 확인할 수 있다.

[marker_box.xml](custom_task_validation/libero/libero/assets/custom_validation_objects/marker_box.xml)에 크기 52×52×110 mm인 상자를 정의했다. `collision` geom이 물리적 접촉을 계산하고, `visual` geom과 주황색 `marker` geom은 물체를 구분하기 위해 표시한다. 표시용 geom에는 `contype="0"`, `conaffinity="0"`을 지정해 충돌을 제외했다. [custom_validation_objects.py](custom_task_validation/libero/libero/envs/objects/custom_validation_objects.py)의 `CustomMarkerBox`를 `@register_object`로 등록하고, [실행 코드](custom_task_validation/test_extended_custom_tasks.py)에서 모듈을 import했다.

이 상자의 XML에서 형상과 물성을 정의한 부분은 다음과 같다. Box의 `size`는 각 방향의 **절반 크기**이므로 전체 크기는 두 배다. `mass`는 kg 단위 질량이고, `friction`은 미끄럼·비틀림·구름 마찰 계수다. `bottom_site`와 `top_site`는 배치 높이를 계산하는 기준점이다.

```xml
<geom name="collision" type="box" size="0.026 0.026 0.055"
      mass="0.1" friction="1 0.005 0.0001" group="0"
      solref="0.01 1" solimp="0.95 0.99 0.001"/>
<site name="bottom_site" pos="0 0 -0.055" size="0.001" rgba="0 0 0 0"/>
<site name="top_site" pos="0 0 0.055" size="0.001" rgba="0 0 0 0"/>
```

다음으로 클래스의 생성자에서 XML을 읽고 관절·회전 속성을 지정한다. `CustomMarkerBox`는 등록 과정에서 `custom_marker_box`라는 종류 이름으로 연결된다.

```python
from pathlib import Path

from robosuite.models.objects import MujocoXMLObject

from libero.libero.envs.base_object import register_object


@register_object
class CustomMarkerBox(MujocoXMLObject):
    """A 52 x 52 x 110 mm box with one collision shape and an orange marker."""

    def __init__(self, name="custom_marker_box", joints=None):
        asset = (Path(__file__).resolve().parents[2] / "assets" /
                 "custom_validation_objects" / "marker_box.xml")
        super().__init__(
            str(asset), name=name,
            joints=[dict(type="free", damping="0.0005")] if joints is None else joints,
            obj_type="all", duplicate_collision_geoms=False,
        )
        self.category_name = "custom_marker_box"
        self.rotation = (0.0, 0.0)
        self.rotation_axis = "z"
        self.object_properties = {"vis_site_names": {}}
```

생성자의 관절 설정은 `joints=[dict(type="free", damping="0.0005")] if joints is None else joints`다. `free` joint는 상자가 테이블 위에서 위치와 자세를 바꾸는 **자유 관절**이다. 이것이 있어야 Panda가 집어 들고 접시 위로 옮길 수 있다. 위 코드는 `libero/libero/envs/objects/custom_validation_objects.py`에 저장한다.

XML 작성 후 클래스에 `category_name`, `rotation`, `rotation_axis`, `object_properties`를 지정한다. 실행 파일에서 `import libero.libero.envs.objects.custom_validation_objects`를 수행한 뒤, 9.2.3의 `custom_marker_box_1 - custom_marker_box` 선언으로 장면에 생성한다.


<a name="doc-newtaskbddl--923-bddl-작성"></a>

###### 9.2.3) BDDL 작성

[custom_new_object_task.bddl](custom_task_validation/custom_tasks/custom_new_object_task.bddl)의 핵심 선언은 다음과 같다. `:objects`에서 새 종류를 참조하며, 시작 Region과 Goal은 기존 BDDL과 같은 `On` Predicate를 사용한다.

```lisp
(custom_marker_box_region
    (:target main_table)
    (:ranges ((-0.09 0.16999999999999998 -0.010000000000000002 0.25)))
)

(:objects
    plate_1 - plate
    custom_marker_box_1 - custom_marker_box
  )

(On custom_marker_box_1 main_table_custom_marker_box_region)
(And (On custom_marker_box_1 plate_1))
```

마지막 두 줄은 각각 `:init`과 `:goal` 안에서 발췌했다. 접시와 상자의 나머지 선언·Init은 [전체 BDDL](custom_task_validation/custom_tasks/custom_new_object_task.bddl)에 있다.


<a name="doc-newtaskbddl--924-환경-로딩과-초기-상태"></a>

###### 9.2.4) 환경 로딩과 초기 상태

```powershell
& $liberoPython .\test_extended_custom_tasks.py --case C --seed 0 --size 512
```

환경 생성과 `reset()`이 성공했고, 초기 Goal은 `False`였다. 2개의 `On` 초기 조건이 모두 `True`였으며, 새 상자와 주변 물체 사이의 의도하지 않은 초기 접촉도 기록되지 않았다. 초기 사진에는 파란 상자와 주황색 표식이 테이블 위에 보인다. 이는 XML 형상·물체 등록·BDDL 선언이 실제 장면으로 연결됐음을 보여준다.

![C: 새 상자의 초기 배치](images/extended_task_validation/C_initial.png)


<a name="doc-newtaskbddl--925-panda-action과-goal-검증"></a>

###### 9.2.5) Panda Action과 Goal 검증

Panda가 상자에 접근해 파지하고 약 0.173 m 들어 올린 다음 접시 위에 놓았다. 그리퍼가 상자에서 떨어진 뒤에도 Goal은 `True`였고, 30개 검증 step 동안 유지됐다. 이 검증 구간을 포함해 총 277 action step이 기록됐으며 접시와 상자의 접촉도 확인했다. 물체 상태를 직접 설정한 성공 판정은 사용하지 않았다.

![C: 상자를 접시에 놓은 최종 장면](images/extended_task_validation/C_action_end.png)

![C: 상자를 접시로 옮기는 동작 미리보기](images/extended_task_validation/C_robot_action.gif)

[C 결과 JSON](images/extended_task_validation/C_result.json)


<a name="doc-newtaskbddl--93-d--새-fixture와-윗면-region-추가"></a>

##### 9.3) D — 새 Fixture와 윗면 Region 추가


<a name="doc-newtaskbddl--931-fixture와-표면-region을-추가하는-일반적인-방법"></a>

###### 9.3.1) Fixture와 표면 Region을 추가하는 일반적인 방법

새 Fixture는 **고정 구조의 모델 → 사용할 표면 Region → 초기 배치 → BDDL 연결** 순서로 만든다. Fixture의 외부 위치를 고정하는 것과 서랍처럼 내부 관절을 움직이는 것은 각각 모델에서 정의한다.

1. **고정 구조를 모델링한다.** XML에 실제 지지·접촉을 계산할 geom을 작성하고, 클래스에서 모델을 읽는다. 장면에 고정할 Fixture는 외부 `free` joint를 만들지 않는다. 내부의 hinge·slide joint는 필요한 기능에 맞게 둘 수 있다.
2. **작업에 사용할 면을 정의한다.** 윗면이나 내부 공간에 site를 만들고 BDDL의 `:regions`에서 해당 Fixture를 `:target`으로 연결한다. 물체를 받치는 물리 형상과 Goal이 참조할 영역의 위치·크기를 맞춘다.
3. **배치 방식을 연결한다.** 기존 환경의 로더와 sampler로 처리할 수 있으면 재사용한다. 배치 높이·Region 처리처럼 추가 구현이 필요한 경우에는 환경을 확장하고 `@register_problem`으로 새 Problem을 등록한다. 새 Problem 이름에 사용할 Region sampler도 연결한다.
4. **조건을 작성하고 확인한다.** `:fixtures`, `:regions`, `:init`, `:goal`에 이름을 연결한다. `reset()` 후 고정물의 높이와 Init 판정을 확인한다. Action 실행 후에는 목표 물체를 실제로 지지하는지, 사진과 Goal 판정이 일치하는지 확인한다.


<a name="doc-newtaskbddl--932-실험-예시--받침대와-윗면-region의-구현"></a>

###### 9.3.2) 실험 예시 — 받침대와 윗면 Region의 구현

Task는 **우유를 새로 만든 받침대 위에 놓기**다. 기존 물체 `milk_1`을 사용하되, 놓을 대상은 새 Fixture인 `raised_support_1`로 바꿨다. Fixture는 테이블에 고정되어 작업의 기준이 되는 요소다.

| 요소 | D에서 사용한 정의 |
| --- | --- |
| Object | 기존 `milk_1 - milk` 사용 |
| Fixture | 새 종류 `raised_support`, 인스턴스 `raised_support_1` |
| Region | 받침대 시작 영역 `main_table_support_region`, 받침대 윗면 `raised_support_1_top_region` |
| Init | `(On raised_support_1 main_table_support_region)` 및 기존 물체 배치 |
| Goal | `(On milk_1 raised_support_1_top_region)` |

[raised_support.xml](custom_task_validation/libero/libero/assets/custom_validation_objects/raised_support.xml)에 가로·세로 12 cm, 높이 4 cm인 블록을 정의했다. `support_block` geom은 우유를 실제로 받치는 충돌 면이고, `support_visual`은 화면 표시용이다. `top_region` site는 윗면의 위치와 범위를 표시하는 기준 요소이며 BDDL Goal이 참조한다. [custom_validation_fixtures.py](custom_task_validation/libero/libero/envs/objects/custom_validation_fixtures.py)의 `RaisedSupport`를 `@register_object`로 등록했다. 자유 관절을 만들지 않아 받침대는 배치된 위치에 고정된다.

기본 Tabletop 환경의 Fixture 배치기는 기존 Fixture를 위한 `z_offset=-0.04 m`를 사용한다. 이 값을 새 받침대에 그대로 적용하면 아래로 가라앉으므로 [libero_custom_support.py](custom_task_validation/libero/libero/envs/problems/libero_custom_support.py)에서 이 Fixture의 배치 sampler에 한해 `z_offset=0.0`을 적용했다. `z_offset`은 배치 높이를 보정하는 값이다. 새 환경 클래스 `Libero_Custom_Support`를 `@register_problem`으로 등록하고 Tabletop의 Region sampler도 연결했다. **Problem 등록**은 BDDL 첫 줄의 이름으로 실행할 환경 클래스를 찾게 하는 과정이다. 여기서는 BDDL만 수정해서는 물리적 받침대와 올바른 배치 높이를 만들 수 없었다.

```python
"""Tabletop environment extension for a platform with its own top Region."""
from libero.libero.envs.bddl_base_domain import TASK_MAPPING, register_problem
from libero.libero.envs.objects.custom_validation_fixtures import RaisedSupport
from libero.libero.envs.regions import REGION_SAMPLERS, TableRegionSampler


# register_problem stores the class in TASK_MAPPING; its decorator return is None.
_TabletopBase = TASK_MAPPING["libero_tabletop_manipulation"]
REGION_SAMPLERS["libero_custom_support"] = {"table": TableRegionSampler}


@register_problem
class Libero_Custom_Support(_TabletopBase):
    """Reuse the tabletop scene and place the new support at the table surface."""

    def _add_placement_initializer(self):
        super()._add_placement_initializer()
        # This platform's bottom_site matches its true collision bottom.
        # Tabletop's legacy fixture z_offset (-0.04 m) would sink the platform.
        for name, fixture in self.fixtures_dict.items():
            if isinstance(fixture, RaisedSupport):
                self.placement_initializer.samplers[name + "_sampler"].z_offset = 0.0
```


<a name="doc-newtaskbddl--933-bddl-작성"></a>

###### 9.3.3) BDDL 작성

[custom_new_fixture_task.bddl](custom_task_validation/custom_tasks/custom_new_fixture_task.bddl)의 핵심은 새 Problem `LIBERO_Custom_Support`, Fixture, 시작 위치, 윗면 Region을 연결하는 부분이다.

```lisp
(support_region (:target main_table) (:ranges ((0.09 0.13 0.11 0.15))))
(top_region (:target raised_support_1))

(:fixtures
    main_table - table
    raised_support_1 - raised_support
  )

(On raised_support_1 main_table_support_region)
(On milk_1 raised_support_1_top_region)
```

마지막 두 줄은 각각 `:init`과 `:goal` 안에서 발췌했다. `:init`에는 `And`가 없고, `:goal`에서만 `And`가 조건을 묶는다. `top_region`의 실제 site는 위 XML asset 안에 있다. BDDL의 `:regions` 선언은 그 site를 `raised_support_1_top_region`이라는 이름으로 연결한다. 기존 Init 조건은 [전체 BDDL](custom_task_validation/custom_tasks/custom_new_fixture_task.bddl)에 남아 있다.


<a name="doc-newtaskbddl--934-환경-로딩과-초기-상태"></a>

###### 9.3.4) 환경 로딩과 초기 상태

```powershell
& $liberoPython .\test_extended_custom_tasks.py --case D --seed 0 --size 512
```

새 환경 Problem을 불러온 뒤 `reset()`이 성공했다. 초기 Goal은 `False`, 2개의 `On` 초기 조건은 모두 `True`였다. 받침대가 테이블 위에 놓였고 초기 물체와 받침대 사이에 원하지 않은 접촉이 없었다. 초기 사진에서 우유와 파란 받침대가 서로 떨어져 보인다.

![D: 우유와 새 받침대의 초기 배치](images/extended_task_validation/D_initial.png)


<a name="doc-newtaskbddl--935-panda-action과-goal-검증"></a>

###### 9.3.5) Panda Action과 Goal 검증

Panda가 우유를 잡아 약 0.170 m 들어 올리고 받침대 위에 놓았다. 총 294 action step이 기록됐고, 그리퍼를 이탈시킨 뒤 마지막 40개 검증 step 동안 `env.check_success()`가 `True`로 유지됐다. 우유와 받침대의 접촉도 `True`였다.

![D: 우유가 받침대 위에 놓인 최종 장면](images/extended_task_validation/D_action_end.png)

![D: 우유를 받침대에 놓는 동작 미리보기](images/extended_task_validation/D_robot_action.gif)

[D 결과 JSON](images/extended_task_validation/D_result.json)


<a name="doc-newtaskbddl--936-새-장면과-지원되지-않는-init을-작성하는-방법"></a>

###### 9.3.6) 새 장면과 지원되지 않는 Init을 작성하는 방법

테이블이나 주변 구조를 새로 만들 때는 사용할 Arena와 초기 상태의 생성 방식을 먼저 정한다. **장면 구조 작성 → 환경 연결 → 초기 상태 적용 → 관측과 Init 확인** 순서로 진행한다.

**일반적인 방법 — 장면 구조**

장면은 `libero/libero/assets/scenes/` 아래 XML로 만들고, [환경 생성 코드](custom_task_validation/reference_code/libero/libero/envs/bddl_base_domain.py)의 `scene_xml`과 연결한다. 기존 [TableArena](custom_task_validation/reference_code/libero/libero/envs/arenas/table_arena.py)를 사용할 때는 `table` body, `table_collision`, `table_visual`, `table_top`, 다리와 바닥·벽 texture처럼 이 클래스가 찾는 XML 요소를 유지한다. 기존 장면 XML을 복사해 필요한 형상을 추가하는 방식으로 시작할 수 있다.

```python
import test_custom_task_variants as base
from libero.libero.envs.env_wrapper import OffScreenRenderEnv

env = OffScreenRenderEnv(
    bddl_file_name=str(base.ROOT / "custom_tasks/custom_milk_task.bddl"),
    scene_xml="scenes/libero_tabletop_base_style.xml",
    camera_heights=512, camera_widths=512,
)
try:
    env.seed(0)
    obs = env.reset()
    print("Image shape:", obs["agentview_image"].shape)
    print("Initial goal:", bool(env.check_success()))
finally:
    env.close()
```

위 예제는 저장소에 있는 기본 장면 XML을 선택해 초기화한다. 새 장면을 작성하면 `scene_xml`을 그 파일의 `assets/` 기준 상대경로로 바꾼다. TableArena와 구조가 다른 작업 공간을 만들면 Arena 클래스와 새 Problem의 `_load_model()`을 작성해 연결하고, `_load_fixtures_in_arena()`·`_load_sites_in_arena()`에서 고정물과 Region 기준도 정의해야 한다. Tabletop은 `arena_type="table"`을 사용하므로 이 선택을 바꾸는 구현도 새 환경에서 담당한다.

**일반적인 방법 — 지원되지 않는 초기 상태**

초기 상태는 [기본 환경 코드](custom_task_validation/reference_code/libero/libero/envs/bddl_base_domain.py)의 `_add_placement_initializer()`가 BDDL 조건을 배치·속성 sampler로 바꾸고, `_reset_internal()`이 샘플링한 위치·자세·관절값을 적용한다. 새로운 Init 의미를 사용하려면 **조건을 해석하는 분기, 설정할 상태값, reset 시 적용하는 코드**를 작성해야 한다. 예를 들어 서랍을 정해진 위치에서 시작하도록 만들 때는 새 Problem 클래스 내부에 다음 메서드를 작성한다. 독립 실행 파일이 아닌 환경 클래스의 구현 예시다.

```python
def _reset_internal(self):
    super()._reset_internal()
    if not self.deterministic_reset:
        drawer = self.object_states_dict["wooden_cabinet_1_middle_region"]
        drawer.set_joint(-0.08)
        self.sim.forward()
```

`-0.08 m`는 초기화 방법을 설명하기 위한 예시값이다. 새 조건 이름을 `:init`에 적으려면 해당 이름을 처리하는 sampler·초기화 분기도 함께 추가한다. Predicate 사전에 함수를 등록하는 작업은 상태를 **검사**하는 기능이며, 원하는 초기 상태를 **생성**하는 코드는 별도로 필요하다. `reset()`이 끝나면 새 관측값의 사진과 Init 판정이 일치하는지 확인한다.

**실험에서의 적용 — D의 초기 배치 보정**

D에서는 기존 Tabletop 장면에 새 받침대와 윗면 Region을 추가했다. [환경 코드](custom_task_validation/libero/libero/envs/problems/libero_custom_support.py)의 `_add_placement_initializer()`에서 받침대 sampler의 `z_offset`을 0으로 바꾸어 상판 위에 배치했다. `reset()` 후 사진과 초기 `On` 조건을 함께 확인한 결과는 9.3.4–9.3.5에 제시했다.


<a name="doc-newtaskbddl--94-e--새로운-goal-predicate-추가"></a>

##### 9.4) E — 새로운 Goal Predicate 추가


<a name="doc-newtaskbddl--941-goal-predicate를-추가하는-일반적인-방법"></a>

###### 9.4.1) Goal Predicate를 추가하는 일반적인 방법

새로운 성공 조건은 **판정 기준 정의 → 함수 구현·등록 → BDDL Goal 연결 → 만족·불만족 상태 검사** 순서로 작성한다. 먼저 무엇을 성공으로 볼 것인지 수치나 상태 기준으로 정한다.

1. **입력과 기준을 정한다.** 검사할 대상이 하나면 `UnaryAtomic`, 두 개면 `BinaryAtomic`을 사용하고 `__call__()`에 받을 대상을 정한다. 위치·접촉·관절값·자세 중 필요한 값과 허용 범위를 선택한다.
2. **판정 함수를 구현한다.** `libero/libero/envs/predicates/`에 클래스를 작성한다. 현재 시뮬레이터 값을 읽어 조건을 검사하고 `True` 또는 `False`를 반환한다. 기존 Predicate를 조합해 더 엄격한 조건을 만들 수도 있다.
3. **이름을 등록한다.** 실행 전에 모듈을 import하고 `get_predicate_fn_dict()`에 소문자 이름과 Predicate 인스턴스를 넣는다. BDDL의 `:goal`에는 이 함수에 대응하는 이름과 인수를 적는다.
4. **경계까지 검사한다.** 성공하는 상태뿐 아니라 거리·각도·접촉 기준을 벗어난 상태도 검사한다. 판정식만 확인하는 상태 변경 시험과 실제 로봇의 작업 수행 결과는 따로 확인한다.


<a name="doc-newtaskbddl--942-실험-예시--접시-중앙에-세워-놓는-조건"></a>

###### 9.4.2) 실험 예시 — 접시 중앙에 세워 놓는 조건

8장의 `(On milk_1 plate_1)`은 우유가 접시 위에 놓였는지를 판정한다. E에서는 **접시 중앙에서 똑바로 선 상태**까지 성공 조건에 포함했다. 장면의 물체와 배치는 B를 유지하고 Goal만 더 엄격하게 만들었다.

| 요소 | E에서 사용한 정의 |
| --- | --- |
| Object | 기존 `milk_1`, `plate_1` 유지 |
| Region·Init | B의 시작 Region과 초기 조건 유지 |
| Goal | `(CenteredUprightOn milk_1 plate_1)` |
| 추가 판정 | 기존 `On`, XY 중심 거리 ≤ 0.01 m, 우유의 수직 방향 내적 ≥ 0.95 |

[custom_validation_predicates.py](custom_task_validation/libero/libero/envs/predicates/custom_validation_predicates.py)의 `CenteredUprightOn`은 기존 `On`이 `True`인지 먼저 확인한다. 다음으로 우유와 접시 중심의 평면 거리(XY)를 1 cm 이내로 제한한다. **로컬 Y축**은 우유 상자에 고정된 방향이며, 이 asset에서는 상자 윗면을 향한다. 이를 시뮬레이터의 수직 Z축과 비교한 내적이 1이면 완전히 같은 방향이다. 기준 0.95는 수직에서 약 18.2° 이내의 기울기를 허용한다.

```python
import test_custom_bddl
import numpy as np

from libero.libero.envs.predicates.base_predicates import BinaryAtomic, On


class CenteredUprightOn(BinaryAtomic):
    """Milk contacts the plate, is centered within 1 cm, and stands upright.

    The milk asset's local positive Y axis points toward the carton top.
    """

    def __call__(self, milk, plate):
        if not On()(milk, plate):
            return False
        milk_pos = milk.get_geom_state()["pos"]
        plate_pos = plate.get_geom_state()["pos"]
        xy_distance = np.linalg.norm(milk_pos[:2] - plate_pos[:2])
        body_id = milk.env.obj_body_id[milk.object_name]
        rotation = milk.env.sim.data.body_xmat[body_id].reshape(3, 3)
        local_y_world_z = float(rotation[2, 1])
        return bool(xy_distance <= 0.01 and local_y_world_z >= 0.95)
```

새 함수를 파일에 만드는 것만으로는 LIBERO의 Goal 평가 코드가 이름을 찾지 못한다. [실행 코드](custom_task_validation/test_extended_custom_tasks.py)는 E 환경을 만들기 전에 모듈을 import하고 `get_predicate_fn_dict()["centereduprighton"] = CenteredUprightOn()`으로 Predicate registry에 명시적으로 등록한다. 이는 BDDL에 없는 **판정 의미 자체**를 Python에서 추가한 사례다.

두 물체를 받는 조건은 E처럼 `BinaryAtomic`을 상속해 `__call__(self, milk, plate)`를 작성한다. 함수 안에서 시뮬레이터의 현재 값을 읽어 위 기준을 검사하고 bool을 반환한다. 실행 파일의 등록 부분은 다음과 같다.

```python
import test_custom_bddl  # Windows renderer and log setup
from libero.libero.envs.predicates import get_predicate_fn_dict
from libero.libero.envs.predicates.custom_validation_predicates import CenteredUprightOn

get_predicate_fn_dict()["centereduprighton"] = CenteredUprightOn()
```

등록 후 BDDL의 `:goal`에 `(CenteredUprightOn milk_1 plate_1)`을 작성하고, 9.4.6처럼 만족하는 상태와 기준을 벗어난 상태를 모두 검사한다.


<a name="doc-newtaskbddl--943-bddl-작성"></a>

###### 9.4.3) BDDL 작성

[custom_new_predicate_task.bddl](custom_task_validation/custom_tasks/custom_new_predicate_task.bddl)은 B의 물체·Region·Init을 유지하면서 지시문과 Goal을 변경했다.

```lisp
(:language Put the milk upright at the center of the plate)

(:goal
    (And (CenteredUprightOn milk_1 plate_1))
)
```

BDDL에는 Predicate의 **이름과 대상**을 적고, 접촉·거리·자세를 계산하는 실제 함수는 위 Python 코드에 둔다. [전체 BDDL](custom_task_validation/custom_tasks/custom_new_predicate_task.bddl)에서 기존 Init도 확인할 수 있다.


<a name="doc-newtaskbddl--944-환경-로딩과-초기-상태"></a>

###### 9.4.4) 환경 로딩과 초기 상태

```powershell
& $liberoPython .\test_extended_custom_tasks.py --case E --seed 0 --size 512
```

새 Predicate를 등록한 뒤 BDDL 로딩과 `reset()`이 성공했다. 초기 Goal은 `False`였고, 2개의 `On` 초기 조건이 모두 `True`였다. 초기 사진의 우유는 접시와 떨어져 있으므로 이 판정은 자연스럽다.

![E: 우유와 접시의 초기 배치](images/extended_task_validation/E_initial.png)


<a name="doc-newtaskbddl--945-panda-action과-goal-검증"></a>

###### 9.4.5) Panda Action과 Goal 검증

Panda가 우유를 파지해 약 0.170 m 들어 올리고 접시 위에 놓았다. 총 273 action step 후 기존 `On`과 새 `CenteredUprightOn`이 모두 `True`였다. 우유·접시 중심의 XY 거리는 **0.000795 m**, 우유 로컬 Y축과 수직 Z축의 내적은 **0.999832**로 기록됐다. 그리퍼가 이탈한 뒤에도 총 step에 포함된 마지막 30개 검증 step 동안 Goal이 유지됐다.

![E: 중앙에 똑바로 놓인 우유의 최종 장면](images/extended_task_validation/E_action_end.png)

![E: 우유를 접시 중앙에 놓는 동작 미리보기](images/extended_task_validation/E_robot_action.gif)

[E 결과 JSON](images/extended_task_validation/E_result.json)


<a name="doc-newtaskbddl--946-새-predicate의-경계-조건-검사"></a>

###### 9.4.6) 새 Predicate의 경계 조건 검사

새 조건이 기존 `On`보다 엄격한지도 별도 시험했다. [경계 조건 검사 코드](custom_task_validation/test_custom_predicate_conditions.py)는 우유의 MuJoCo 상태를 **직접 변경**해 접시 중심에서의 거리와 기울기를 바꾼다.

```powershell
& $liberoPython .\test_custom_predicate_conditions.py
```

| 직접 설정한 상태 | XY 거리 | 우유 로컬 Y축·수직 Z축 내적 | 기존 `On` | 새 `CenteredUprightOn` |
| --- | ---: | ---: | --- | --- |
| 중심 | 0 m | 0.999971 | `True` | `True` |
| 1 cm 안쪽 | 0.0099 m | 0.999971 | `True` | `True` |
| 1 cm 바깥쪽 | 0.0101 m | 0.999971 | `True` | `False` |
| 중심에서 더 벗어남 | 0.015 m | 0.999971 | `True` | `False` |
| 중심에서 20° 기울임 | 0 m | 0.937041 | `True` | `False` |

결과는 [E 경계 조건 JSON](images/extended_task_validation/E_predicate_conditions.json)에 기록했다. 기존 `On`이 모두 `True`여도 거리 또는 자세 기준을 벗어나면 새 조건만 `False`가 됐다.


<a name="doc-newtaskbddl--95-f--카메라와-제어-설정을-바꾼-환경-추가"></a>

##### 9.5) F — 카메라와 제어 설정을 바꾼 환경 추가


<a name="doc-newtaskbddl--951-카메라와-제어-설정을-추가하는-일반적인-방법"></a>

###### 9.5.1) 카메라와 제어 설정을 추가하는 일반적인 방법

실행 환경은 **관측·제어 요구 정의 → 환경 코드 설정 → Wrapper 연결 → 실제 값과 동작 확인** 순서로 바꾼다. BDDL에는 작업 조건과 사용할 Problem을 적고, 카메라와 컨트롤러의 수치는 환경 코드에서 정한다.

1. **관측 시점을 만든다.** 장면 XML이나 환경의 `_setup_camera()`에서 카메라 이름·위치·방향을 정의한다. Wrapper의 `camera_names`에 같은 이름을 전달하고 해상도와 필요한 관측값을 지정한다.
2. **제어 종류와 값을 정한다.** Wrapper의 `controller`에서 컨트롤러 종류를 선택한다. Wrapper가 생성해 전달하는 `controller_configs`를 환경 클래스의 생성자에서 조정해 이득·감쇠를 설정하고, Action의 구성과 제어 주기를 맞춘다.
3. **환경을 Task에 연결한다.** 설정을 새 환경 클래스로 구현한 경우 `@register_problem`으로 등록하고, BDDL의 problem 이름을 맞춘다. 기존 배치 기능을 재사용하려면 해당 Region sampler도 연결한다.
4. **적용 결과를 확인한다.** 선택한 카메라의 이미지와 실제 컨트롤러 값을 확인한 뒤 Action·Goal을 검사한다. 제어 성능을 비교하려면 초기 배치와 Task를 맞춰 반복 평가한다.


<a name="doc-newtaskbddl--952-실험-예시--새-카메라와-제어-이득을-적용한-환경"></a>

###### 9.5.2) 실험 예시 — 새 카메라와 제어 이득을 적용한 환경

F는 B의 **우유를 접시 위에 놓기** Task를 유지하면서 관찰 시점과 Panda 제어 설정을 바꾼다. 같은 BDDL 물체 배치와 Goal을 사용하므로 새 환경 코드의 역할을 따로 볼 수 있다.

| 요소 | F에서 사용한 정의 |
| --- | --- |
| Object·Region·Init | B의 우유·접시 및 시작 배치 유지 |
| Goal | `(On milk_1 plate_1)` 유지 |
| 카메라 | `custom_overview` 추가, 넓은 작업 장면을 촬영 |
| 제어 | `OSC_POSE`의 `kp=180`, `damping_ratio=1.0` 설정 |

[libero_custom_camera_control.py](custom_task_validation/libero/libero/envs/problems/libero_custom_camera_control.py)는 기존 Tabletop 환경을 상속하고 `@register_problem`으로 새 환경 이름을 등록한다. D와 같은 방식으로 새 Problem 이름에 Tabletop 배치 sampler도 연결했으며, 기존 `agentview`를 유지한 채 `custom_overview` 카메라를 추가했다.

```python
from copy import deepcopy

from libero.libero.envs.bddl_base_domain import TASK_MAPPING, register_problem
from libero.libero.envs.problems import libero_tabletop_manipulation  # noqa: F401
from libero.libero.envs.regions import REGION_SAMPLERS


REGION_SAMPLERS["libero_custom_camera_control"] = dict(
    REGION_SAMPLERS["libero_tabletop_manipulation"]
)


@register_problem
class Libero_Custom_Camera_Control(TASK_MAPPING["libero_tabletop_manipulation"]):
    """Preserve the tabletop scene while extending its control and observation."""

    def __init__(self, bddl_file_name, *args, **kwargs):
        controller = deepcopy(kwargs.get("controller_configs") or {})
        controller["kp"] = 180
        controller["damping_ratio"] = 1.0
        kwargs["controller_configs"] = controller
        super().__init__(bddl_file_name, *args, **kwargs)

    def _setup_camera(self, mujoco_arena):
        super()._setup_camera(mujoco_arena)
        mujoco_arena.set_camera(
            camera_name="custom_overview",
            pos=[0.9, 0.0, 1.8],
            quat=[
                0.6380177736282349,
                0.3048497438430786,
                0.30484986305236816,
                0.6380177736282349,
            ],
        )
```

위 코드는 `libero/libero/envs/problems/libero_custom_camera_control.py`에 저장한다. `kp`는 목표 자세와 현재 자세의 오차에 반응하는 강도를 정하는 제어 이득이다. 여섯 값은 말단의 **위치 3축과 회전 3축**에 대응한다. 기본 실험의 실제 controller 값은 모두 150이었고, F에서는 모두 180으로 읽혔다. `damping_ratio`는 목표 근처의 진동을 줄이기 위한 감쇠 비율로 코드에서 1.0을 전달했다.


<a name="doc-newtaskbddl--953-bddl-작성"></a>

###### 9.5.3) BDDL 작성

[custom_camera_control_task.bddl](custom_task_validation/custom_tasks/custom_camera_control_task.bddl)은 Problem 이름을 새 환경 클래스에 맞춰 바꾸고 B의 Goal을 유지했다.

```lisp
(define (problem LIBERO_Custom_Camera_Control)
  (:domain robosuite)
  (:language Put the milk on the plate)
```

Goal은 `(And (On milk_1 plate_1))`이다. 카메라 위치나 제어 이득의 수치는 BDDL에 적지 않았다. 이 파일은 새 Problem을 선택하고 작업 조건을 정의하며, 카메라·컨트롤러 구현은 환경 코드가 담당한다. Object·Region·Init은 [전체 BDDL](custom_task_validation/custom_tasks/custom_camera_control_task.bddl)에 있다.


<a name="doc-newtaskbddl--954-환경-로딩과-초기-상태"></a>

###### 9.5.4) 환경 로딩과 초기 상태

```powershell
& $liberoPython .\test_extended_custom_tasks.py --case F --seed 0 --size 512
```

새 Problem으로 환경을 만들고 `custom_overview`에서 초기 화면을 받았다. 초기 Goal은 `False`, 2개의 `On` 초기 조건은 모두 `True`였다. 초기 사진은 기존 시점보다 테이블 주변을 넓게 보여준다. JSON에는 관측 카메라 이름 `custom_overview`와 controller 이득 `[180, 180, 180, 180, 180, 180]`이 기록됐다.

![F: custom_overview로 본 초기 장면](images/extended_task_validation/F_initial.png)


<a name="doc-newtaskbddl--955-panda-action과-goal-검증"></a>

###### 9.5.5) Panda Action과 Goal 검증

동일한 우유 집기·이동·놓기 동작을 새 환경에서 실행했다. 총 261 action step 뒤 우유와 접시의 접촉 및 Goal `True`를 확인했고, 그리퍼 이탈 후 마지막 30개 검증 step 내내 `True`가 유지됐다. 이 검증 구간도 총 step에 포함된다. 최종 사진과 영상은 새 카메라 시점에서 기록됐다. 이 결과는 새 카메라와 제어 설정을 적용한 환경에서도 Task가 실제로 수행됨을 보여준다.

![F: custom_overview로 본 Goal 달성 장면](images/extended_task_validation/F_action_end.png)

![F: 새 카메라 시점의 우유 놓기 동작 미리보기](images/extended_task_validation/F_robot_action.gif)

[F 결과 JSON](images/extended_task_validation/F_result.json)


<a name="doc-newtaskbddl--956-로봇작업대관측-설정을-작성하는-방법"></a>

###### 9.5.6) 로봇·작업대·관측 설정을 작성하는 방법

로봇·작업대 설정은 **모델과 초기 자세 정의 → 작업 공간 설정 → Wrapper에서 선택 → 초기화와 Action 확인** 순서로 적용한다.

**일반적인 방법 — 로봇 모델과 초기 자세**

새 로봇 모델을 추가할 때는 **관절·actuator가 있는 로봇 XML, 모델 클래스, 초기 관절각, mount·gripper, 설치 위치, 사용할 컨트롤러**를 작성한다. Actuator는 관절을 구동하는 요소다. 모델 모듈을 import해 등록하고, `ROBOT_CLASS_MAPPING`에 이름을 연결한다. Tabletop 환경은 입력한 로봇 이름 앞에 `Mounted`를 붙이므로 이 이름 규칙도 맞춰야 한다. 이후 관절 수, 그리퍼, 컨트롤러에 맞게 Action 구성과 접근 경로를 정한다.

초기 자세만 바꿀 때는 기존 모델을 사용하면서 `init_qpos`에 관절 수와 제한 범위에 맞는 값을 정의한다. `initialization_noise=None`으로 자세에 무작위 잡음을 넣지 않고, `reset()` 후 실제 관절값과 화면의 자세를 확인한다.

**일반적인 방법 — 작업대 크기와 높이**

작업대 크기는 [libero_tabletop_manipulation.py](custom_task_validation/libero/libero/envs/problems/libero_tabletop_manipulation.py)의 `table_full_size`, 상판 높이는 `table_offset`에서 정한다. 전달받은 크기는 환경 생성자의 다음 코드로 읽는다. `self`와 `kwargs`를 사용하는 생성자 내부 발췌다.

```python
if "table_full_size" in kwargs:
    self.table_full_size = kwargs["table_full_size"]
else:
    self.table_full_size = (1.0, 1.2, 0.05)
self.table_offset = (0, 0, 0.90)
```

크기를 바꾼 후에는 Region이 상판 범위에 들어가는지, 로봇 설치 위치와 도달 범위가 맞는지 확인한다. 상판 높이를 바꾸면 배치 기준 좌표와 Fixture의 높이 보정도 함께 검토한다.

**실험에서의 적용 — F의 Panda와 관측 설정**

C–F에서는 로봇 모델을 `MountedPanda`로 유지했다. Tabletop은 `robots=["Panda"]`를 받아 이 모델을 선택한다. 초기 관절각은 [mounted_panda.py](custom_task_validation/reference_code/libero/libero/envs/robots/mounted_panda.py)의 `init_qpos`, 설치 위치는 `base_xpos_offset`에 정의돼 있다. [robots/__init__.py](custom_task_validation/reference_code/libero/libero/envs/robots/__init__.py)는 모델을 다음처럼 실행 클래스에 연결한다. 아래는 해당 모듈 내부의 등록 코드다.

```python
import test_custom_bddl
from robosuite.robots.single_arm import SingleArm
from robosuite.robots import ROBOT_CLASS_MAPPING

ROBOT_CLASS_MAPPING.update({"MountedPanda": SingleArm})
```

로봇과 관측 설정은 [Wrapper](custom_task_validation/reference_code/libero/libero/envs/env_wrapper.py)를 통해 환경에 전달했다. F를 불러올 때의 핵심 설정은 다음과 같다. 컨트롤러의 `kp`와 `damping_ratio`는 9.5.2의 환경 클래스에서 설정한다.

```python
import test_custom_task_variants as base
from libero.libero.envs.env_wrapper import OffScreenRenderEnv
import libero.libero.envs.problems.libero_custom_camera_control

env = OffScreenRenderEnv(
    bddl_file_name=str(base.ROOT / "custom_tasks/custom_camera_control_task.bddl"),
    robots=["Panda"], initialization_noise=None,
    controller="OSC_POSE", camera_names=["custom_overview"],
    camera_heights=512, camera_widths=512,
)
try:
    env.seed(0)
    obs = env.reset()
    print("Image shape:", obs["custom_overview_image"].shape)
    print("Controller kp:", env.env.robots[0].controller.kp)
    print("Initial goal:", bool(env.check_success()))
finally:
    env.close()
```

**별도 설정 확인 — 작업대 크기 변경**

실행 파일에서 `table_full_size=(1.1, 1.3, 0.05)`를 전달해 길이 1.1 m, 폭 1.3 m, 두께 0.05 m로 생성했다.

```powershell
& $liberoPython .\test_tabletop_configuration.py
```

[설정 확인 코드](custom_task_validation/test_tabletop_configuration.py)로 변경한 크기를 적용해 `reset()`을 검사했다. 실제 충돌 형상의 절반 크기는 `(0.55, 0.65, 0.025) m`, 로봇 base의 X 위치는 `-0.71 m`였다.


<a name="doc-newtaskbddl--10-panda-초기-장면부터-확장-custom-task까지의-검증-결과"></a>

#### 10. Panda 초기 장면부터 확장 Custom Task까지의 검증 결과

이번 검증의 목적은 **새 Task를 BDDL로 작성했을 때, 의도한 장면이 시뮬레이터에 나타나고 Panda가 실제로 움직여 Goal을 달성하는지 확인하는 것**이다. 화면에 물체가 생성되는 과정부터 로봇의 작업 완료까지 확인해, 앞으로 Task를 설계할 때 필요한 근거를 얻고자 했다.

5장에서는 책상과 Panda만 있는 초기 장면을 준비했다. 6–7장에서는 서랍 Task의 로딩·관측·Action·성공 판정을 연결했고, 8장에서는 등록된 요소로 새 BDDL을 구성했다. 9장에서는 새 물체·Fixture·Predicate·카메라와 제어 설정을 코드에 추가했다.

작업명세서는 로봇이 수행할 일과 성공 기준을 정한 설명이다. **BDDL**은 이를 물체·영역·초기 상태·목표 조건으로 나눠 적은 파일이다. LIBERO가 이 파일을 읽어 환경과 성공 조건을 구성하고, MuJoCo가 로봇과 물체의 움직임·접촉을 계산한다. 목표를 적은 뒤에는 그 목표를 수행할 **Action**을 별도로 만들어 로봇에 전달한다.

| 구성 요소 | 뜻과 이번 실험의 예 |
| --- | --- |
| Object | Task에 등장하는 물체다. 잡아서 옮기는 우유와 받침으로 쓰는 접시가 모두 해당한다. `milk_1 - milk`는 등록된 `milk` 종류로 `milk_1`이라는 개별 물체, 즉 인스턴스를 만드는 선언이다. |
| Fixture | 작업의 기준이 되는 구조물이다. 캐비닛·스토브·받침대가 해당하며, 캐비닛 내부 서랍처럼 움직이는 관절을 가질 수 있다. |
| Region | 물체를 배치하거나 목표로 사용할 영역이다. 작업대의 좌표 범위나 받침대 윗면을 지정한다. |
| Init | 작업을 시작할 때 갖춰야 할 상태다. 우유의 시작 위치나 닫힌 서랍 상태를 정의한다. |
| Goal·Predicate | Goal은 성공 조건, Predicate는 그 조건을 현재 상태에서 검사하는 함수다. `On`은 위에 놓였는지, `Open`은 열렸는지 판정한다. |

BDDL의 `:objects`에는 물체, `:fixtures`에는 기준 구조물을 선언한다. `:obj_of_interest`는 작업에서 관심을 둘 물체나 Region의 목록이며, 생성할 물체와 성공 조건은 각각 Object·Fixture 선언과 Goal에서 정한다. `:language`는 작업의 자연어 설명이고, `problem` 이름은 사용할 환경 클래스를 선택한다.

실행은 **BDDL 준비 → 환경 생성 → `reset()`으로 초기 상태 구성 → 사진·Init·초기 Goal 확인 → `step(action)`으로 조작 → 종료 장면·Goal 확인** 순서다. 여기서 한 step은 `env.step(action)`을 한 번 호출한 단위다. `check_success()`는 현재 Goal의 참·거짓을 반환한다. 초기 Goal은 `False`로 시작하고, 작업이 끝난 뒤에는 그리퍼를 놓고 후퇴한 상태에서도 `True`가 유지되는지 검사했다.



<a name="doc-newtaskbddl--101-5장--빈-작업-공간과-panda의-초기-자세"></a>

##### 10.1) 5장 — 빈 작업 공간과 Panda의 초기 자세

먼저 **책상과 Panda만 있는 장면**에서 로봇 모델과 렌더링을 확인했다. 5.2의 `test_panda_initial_pose.py`는 BDDL 없이 `MountedPanda`와 빈 TableArena를 구성한다. TableArena는 작업대의 형상과 배치 기준을 제공하는 모델이다. 크기는 `(1.0, 1.2, 0.05) m`, 상판 높이는 `0.90 m`로 정했고, 작업 물체나 캐비닛·스토브는 추가하지 않았다.

Panda는 `init_qpos`에 정의된 7개 관절각으로 시작한다. `initialization_noise=None`으로 무작위 자세 변화를 없애고, `reset()` 후 실제 관절값이 설정과 일치하는지 검사했다. 작업 물체가 0개인지도 확인했다. 이 단계에서 초기 자세가 틀어지거나 화면이 나오지 않으면 뒤의 Task 배치와 동작을 판단하기 어려우므로, 가장 단순한 구성부터 확인했다.

![5장: 작업 물체 없이 책상과 Panda만 있는 초기 장면](images/panda_initial_pose.png)

5.3의 `test_libero_tabletop.py`는 같은 장면을 `libero_tabletop_test.png`로 저장해 확인하는 과정이다. 따라서 5장에서 확인한 것은 **로봇의 시작 자세·빈 작업 공간·이미지 출력**이며, BDDL Task 수행은 다음 단계부터 검증했다.


<a name="doc-newtaskbddl--102-67장--서랍-bddl의-로딩에서-실제-작업-완료까지"></a>

##### 10.2) 6–7장 — 서랍 BDDL의 로딩에서 실제 작업 완료까지


<a name="doc-newtaskbddl--1021-필요한-fixture와-초기-조건만-남긴-서랍-task"></a>

###### 10.2.1) 필요한 Fixture와 초기 조건만 남긴 서랍 Task

6장에서는 공식 가운데 서랍 열기 BDDL을 참고해 `custom_test.bddl`을 작성했다. 책상·Panda·서랍 캐비닛만 남기고 조작 물체를 선언하는 `:objects`는 비웠다. 캐비닛의 시작 위치와 중간 서랍 Region을 정의하고, Init에는 캐비닛이 책상 위에 있다는 `On`과 서랍이 닫혀 있다는 `Close`를 지정했다.

Goal은 `(Open wooden_cabinet_1_middle_region)`이다. BDDL 경로를 `OffScreenRenderEnv`에 전달했다. 이 Wrapper는 환경을 만드는 호출을 연결하는 코드로, BDDL의 Problem 이름에 맞는 환경 클래스를 선택한다. Parser는 파일의 물체·영역·Init·Goal 선언을 읽어 환경에서 사용할 데이터로 바꾼다. `env.reset()` 후 Init 두 조건은 모두 `True`, Goal은 `False`였다. 단일 파일을 실행하는 데 여러 Task를 묶은 benchmark suite에 별도로 등록할 필요는 없었다.

![6장: 책상·Panda·서랍 캐비닛만 남긴 초기 배치](images/custom_bddl_test.png)


<a name="doc-newtaskbddl--1022-실시간-화면png영상으로-관측-갱신-확인"></a>

###### 10.2.2) 실시간 화면·PNG·영상으로 관측 갱신 확인

6.4에서는 OpenCV 창으로 실시간 화면을 보고, 초기·종료 PNG를 비교하며, 진행 과정을 MP4로 기록하는 방법을 정리했다. 세 방법은 같은 `agentview_image` 관측값을 사용한다. 표시·저장 전에 이미지의 상하 방향과 RGB/BGR 순서를 보정해 장면이 정상적으로 보이도록 했다.

7.2에서는 모든 성분이 0인 7차원 명령, 즉 `zero action`을 60 step 전달했다. `env.step(action)`이 시뮬레이션을 진행하고 관측값을 반환하는지, 매 step의 Goal 검사도 이어지는지 확인했다. 의도적인 이동 명령을 주지 않아도 중력과 접촉 계산은 계속 진행된다. 이 구간에서 Goal은 계속 `False`였으며, 아래 영상은 **관측 갱신을 확인한 기록**이다.

![6.4·7.2: zero action 60 step의 관측 갱신](images/custom_bddl_monitoring.gif)


<a name="doc-newtaskbddl--1023-서랍이-열렸을-때-goal-판정이-바뀌는지-검사"></a>

###### 10.2.3) 서랍이 열렸을 때 Goal 판정이 바뀌는지 검사

7.3에서는 서랍 joint 값을 직접 설정해 `Open` Predicate를 시험했다. 먼저 Goal 판정을 확인한 뒤 Panda의 실제 당기기 동작을 실행했다.

서랍 joint의 범위는 `[-0.16, 0.01] m`다. `qpos=-0.007 m`에서는 Goal이 `False`, `qpos=-0.143 m`에서는 `True`였다. 값을 바꾼 뒤 시뮬레이터와 관측을 갱신했고, 아래 화면에서 중간 서랍이 열린 모습과 판정이 일치했다. 이 시험은 직접 상태를 설정한 결과이며, Panda의 서랍 열기 동작과는 별도로 기록했다.

![7.3: 서랍 joint를 직접 설정한 Predicate 시험](images/custom_bddl_predicate_test.gif)


<a name="doc-newtaskbddl--1024-panda가-손잡이를-잡고-실제로-서랍-열기"></a>

###### 10.2.4) Panda가 손잡이를 잡고 실제로 서랍 열기

7.4에서는 닫힌 초기 상태로 다시 시작해 `OSC_POSE` Action을 실행했다. 이 컨트롤러에 전달하는 7차원 Action은 말단 위치 3축·회전 3축·그리퍼 1개 명령으로 구성된다. 손잡이의 충돌 형상인 geom의 현재 위치와 서랍이 움직이는 축을 읽고, **접근 → 파지 → 당기기 → 놓기 → 후퇴** 순서로 Panda를 제어했다. 동작 구간에서 서랍 joint를 직접 설정하지 않았다.

총 **369 Action step**을 실행했고, 최종 서랍 joint는 약 **−0.141538 m**였다. 손잡이 파지와 그리퍼 이탈을 확인했으며, 마지막 30 step 내내 Goal `True`가 유지됐다. 아래 영상과 종료 사진은 서랍이 실제 로봇의 접촉으로 열렸음을 보여 준다.

![7.4: Panda의 실제 서랍 열기 동작](images/panda_drawer_action.gif)

![7.4: 그리퍼가 이탈한 뒤에도 열린 중간 서랍](images/panda_drawer_action_result.png)

6–7장을 통해 **BDDL 로딩 → Init 확인 → Action 전달 → 관측 변화 → Goal 판정**을 하나의 작업에서 연결했다. 직접 joint를 바꾸는 시험과 실제 조작을 구분한 점도 이후 검증의 기준으로 삼았다.


<a name="doc-newtaskbddl--103-8장--기존-libero-요소로-새로운-bddl-구성"></a>

##### 10.3) 8장 — 기존 LIBERO 요소로 새로운 BDDL 구성

새 Task를 만들 때는 먼저 물체 종류와 Predicate가 LIBERO에 등록돼 있는지 확인한다. 기존 요소를 사용할 수 있으면 BDDL의 Object·Region·Init·Goal을 조합해 작업을 정의한다. A·B는 같은 책상·Panda·기본 제어 설정을 사용하면서, 각 작업에 필요한 물체와 Fixture만 남긴 사례다.


<a name="doc-newtaskbddl--1031-a--접시를-스토브-앞-영역으로-밀기"></a>

###### 10.3.1) A — 접시를 스토브 앞 영역으로 밀기

A는 공식 접시 밀기 BDDL을 바탕으로 접시와 스토브만 남겼다. 접시의 시작 Region은 중심을 유지하면서 폭을 0.02 m에서 0.04 m로 넓혔고, 공식 스토브 앞 목표 Region은 그대로 사용했다. Init은 접시·스토브의 배치 조건 2개, Goal은 `(On plate_1 main_table_stove_front_region)`이다.

Panda가 접시 표면에 접촉해 테이블 위에서 밀었다. 접시를 들어 올려 옮기는 방식은 사용하지 않았다. 총 **645 step** 후 목표 영역에 도달했고, 접촉 종료·후퇴 이후 마지막 40 step 동안 Goal이 유지됐다. 이 사례는 기존 물체와 Region으로 정의한 작업이 실제 접촉 동작까지 이어지는지 확인한 결과다.

![8-A: 접시를 스토브 앞 목표 영역으로 미는 실제 동작](images/custom_task_validation/A_robot_action.gif)


<a name="doc-newtaskbddl--1032-b--다른-tabletop-task의-우유-모델을-접시-놓기에-사용"></a>

###### 10.3.2) B — 다른 Tabletop Task의 우유 모델을 접시 놓기에 사용

`milk`는 `hope_objects.py`의 `Milk` 클래스가 기존 `milk.xml`을 읽어 생성하는 등록 물체다. 같은 모델을 사용하는 공식 `LIVING_ROOM_SCENE2_pick_up_the_milk_and_put_it_in_the_basket.bddl`을 원래 구성대로 렌더링해 출처를 확인했다. 아래 사진의 가운데 아래쪽, 빨간 `Milk` 글자가 있는 상자가 우유다. 출처 사진에는 원본 Task의 바구니와 다른 식품도 함께 보인다.

![8-B의 우유 출처: 공식 Living Room Tabletop의 원래 장면](images/milk_source_scene.png)

B에서는 `milk_1 - milk`로 우유를 선언했다. 오른쪽 `milk`는 물체 종류, 왼쪽 `milk_1`은 새 환경에 생성할 인스턴스 이름이다. 우유와 접시만 남기고 우유의 시작 Region·Init을 추가했으며, Goal을 `(On milk_1 plate_1)`로 정했다. 원본의 바구니 넣기와 달리 새 작업은 접시 위에 놓기다.

초기에는 우유와 접시가 떨어져 있고 Goal은 `False`였다. Panda가 우유를 파지해 약 0.170 m 들어 올린 뒤 접시 위에 놓았다. 총 **273 step**, 마지막 30 step 동안 Goal `True`를 확인했다. 새 모델을 구현하지 않고 **기존 물체를 다른 초기 배치와 Goal에 연결한 경우**다.

![8-B: 기존 milk 모델을 집어 접시 위에 놓는 실제 동작](images/custom_task_validation/B_robot_action.gif)


<a name="doc-newtaskbddl--104-9장--새-요소를-코드에-구현한-뒤-bddl에-연결"></a>

##### 10.4) 9장 — 새 요소를 코드에 구현한 뒤 BDDL에 연결

LIBERO에 없는 형상이나 판정 의미를 사용하려면 먼저 모델·함수를 구현하고 등록해야 한다. 9장에서는 일반적인 추가 방법을 설명한 뒤 C–F 실험으로 적용 결과를 확인했다. 네 경우 모두 필요한 대상만 남기고 초기 `On` 2개와 Goal `False`를 검사한 다음 실제 Panda Action을 실행했다.


<a name="doc-newtaskbddl--1041-c--새-object의-형상물성등록"></a>

###### 10.4.1) C — 새 Object의 형상·물성·등록

새 물체는 **XML 모델 작성 → Object 클래스 구현·등록 → BDDL 선언** 순서로 추가한다. XML은 MuJoCo가 읽는 모델 파일 형식이며, 물체의 형상과 물리 속성을 담은 이 파일을 asset이라고 부른다. XML에는 충돌 형상·크기·질량·마찰을 정의하고, 클래스가 이 파일을 읽도록 연결한다. 실행 전에 모듈을 import해야 등록된 종류 이름을 BDDL에서 찾을 수 있다.

C에서는 파란색 표식 상자를 만들었다. 크기는 52×52×110 mm이며, 충돌 계산용 geom과 색·주황 표식 표시용 geom을 분리했다. `CustomMarkerBox`를 등록하고 `custom_marker_box_1 - custom_marker_box`를 선언했다. 장면에는 이 상자와 접시만 있다. Panda가 상자를 약 0.173 m 들어 올려 접시 위에 놓았고, **277 step** 후 마지막 30 step 동안 Goal이 유지됐다.

![9-C: 새로 만든 파란색 표식 상자를 접시에 놓는 실제 동작](images/extended_task_validation/C_robot_action.gif)


<a name="doc-newtaskbddl--1042-d--새-fixture와-물체를-놓을-윗면-region"></a>

###### 10.4.2) D — 새 Fixture와 물체를 놓을 윗면 Region

고정 구조를 추가할 때는 실제로 물체를 받칠 형상과 Goal이 참조할 영역을 함께 만든다. 충돌 geom은 물리적 지지를 계산하고, site는 윗면의 위치·범위를 표시하는 기준이다. site만 정의하면 물체를 받치는 형상이 생기는 것은 아니다.

D에서는 가로·세로 12 cm, 높이 4 cm의 받침대를 Fixture로 등록했다. Sampler는 Region의 범위에서 초기 배치 좌표를 정하는 코드이고, offset은 기준에 더하는 보정값이다. 기존 높이 보정 `z_offset=-0.04 m`를 새 받침대에 적용하면 가라앉으므로, 이 Fixture의 보정값을 0으로 바꿨다. 우유·받침대만 남기고 `(On milk_1 raised_support_1_top_region)`을 Goal로 사용했다.

Panda가 우유를 새 받침대 위에 놓고 후퇴했다. 총 **294 step** 후 우유와 받침대의 물리적 접촉을 확인했고, 마지막 40 step 동안 Goal이 유지됐다. 새 Fixture의 생성뿐 아니라 초기 높이·윗면 Region·실제 지지가 함께 맞는지 검증한 사례다.

![9-D: 새 받침대 위에 우유를 놓는 실제 동작](images/extended_task_validation/D_robot_action.gif)


<a name="doc-newtaskbddl--1043-e--접시-중앙에-똑바로-놓는-새-predicate"></a>

###### 10.4.3) E — 접시 중앙에 똑바로 놓는 새 Predicate

새 성공 조건은 검사할 상태와 허용 범위를 정한 뒤 Python 함수로 구현한다. 현재 시뮬레이터 값을 읽어 참·거짓을 반환하고, Predicate registry에 등록한 이름을 BDDL Goal에서 사용한다. registry는 조건 이름과 판정 함수를 연결하는 목록이다.

E의 `CenteredUprightOn`은 기존 `On`에 **접시 중심과의 XY 거리 ≤ 1 cm**, **우유의 직립 방향과 수직축의 내적 ≥ 0.95**를 더했다. 우유 모델에서는 로컬 Y축이 윗면을 향하며, 내적이 1이면 수직축과 완전히 같은 방향이다. 물체와 초기 배치는 B를 유지하고 Goal을 더 엄격하게 바꿨다.

실제 Panda 동작은 **273 step**이었다. 최종 중심 거리는 **0.000795 m**, 방향 내적은 **0.999832**였고, 그리퍼 이탈 후 마지막 30 step 동안 새 Goal이 유지됐다. 별도 직접 상태 변경 검사에서는 9.9 mm가 `True`, 10.1 mm와 20° 기울임이 `False`였다. 이때 기존 `On`은 모두 `True`여서, 새 조건이 위치·자세를 추가로 구분함을 확인했다.

![9-E: 우유를 접시 중앙에 세워 놓는 실제 동작](images/extended_task_validation/E_robot_action.gif)


<a name="doc-newtaskbddl--1044-f--새-관측-카메라와-제어-설정"></a>

###### 10.4.4) F — 새 관측 카메라와 제어 설정

카메라 위치·방향과 컨트롤러 수치는 환경 코드에 작성하고 Wrapper에서 선택한다. F에서는 새 Problem에 `custom_overview` 카메라를 추가하고, `OSC_POSE`의 위치·회전 6축 `kp`를 150에서 180으로 설정했다. `kp`는 목표 자세와 현재 자세의 오차에 얼마나 강하게 반응할지 정하는 제어 이득이다. 감쇠 비율 `damping_ratio=1.0`도 전달했다. BDDL은 이 Problem을 선택하고 우유·접시의 배치와 기존 `On` Goal을 정의한다.

같은 Panda 모델로 우유 놓기를 실행해 **261 step** 후 Goal에 도달했고, 마지막 30 step 동안 유지됐다. 아래 영상은 넓어진 관측 시점에서 기록한 결과다.

![9-F: 새 카메라와 제어 설정에서 수행한 우유 놓기](images/extended_task_validation/F_robot_action.gif)


<a name="doc-newtaskbddl--105-전체-결과와-새-task-설계에-적용할-기준"></a>

##### 10.5) 전체 결과와 새 Task 설계에 적용할 기준

**사례별 Task 구성**

| 사례·세부 Task | Object·Fixture | Region | Goal과 Predicate |
| --- | --- | --- | --- |
| 7장: 가운데 서랍 열기 | Object 없음<br>Fixture: 캐비닛 `wooden_cabinet_1` | 시작 `cabinet_region`<br>서랍 `middle_region` | `Open`: 가운데 서랍이 열림<br>`(Open wooden_cabinet_1_middle_region)` |
| A: 접시를 스토브 앞 영역으로 밀기 | 접시 `plate_1`<br>Fixture: 스토브 `flat_stove_1` | 시작 `plate_region`, `stove_region`<br>목표 `stove_front_region` | `On`: 접시가 목표 영역 위에 있음<br>`(On plate_1 main_table_stove_front_region)` |
| B: 기존 우유를 집어 접시에 놓기 | 우유 `milk_1`, 접시 `plate_1` | 시작 `milk_region`, `plate_region` | `On`: 우유가 접시 위에 있음<br>`(On milk_1 plate_1)` |
| C: 새 파란색 표식 상자를 접시에 놓기 | 상자 `custom_marker_box_1`<br>접시 `plate_1` | 시작 `custom_marker_box_region`, `plate_region` | `On`: 상자가 접시 위에 있음<br>`(On custom_marker_box_1 plate_1)` |
| D: 우유를 새 받침대 위에 놓기 | 우유 `milk_1`<br>Fixture: 받침대 `raised_support_1` | 시작 `milk_region`, `support_region`<br>목표 `top_region` | `On`: 우유가 받침대 윗면에 있음<br>`(On milk_1 raised_support_1_top_region)` |
| E: 우유를 접시 중앙에 똑바로 놓기 | 우유 `milk_1`, 접시 `plate_1` | 시작 `milk_region`, `plate_region` | `CenteredUprightOn`: `On` + 중심 거리 ≤ 1 cm + 직립 내적 ≥ 0.95<br>`(CenteredUprightOn milk_1 plate_1)` |
| F: 새 카메라·제어 설정으로 우유를 접시에 놓기 | 우유 `milk_1`, 접시 `plate_1` | 시작 `milk_region`, `plate_region` | `On`: B의 목표 유지<br>`(On milk_1 plate_1)` |

모든 사례에서 책상은 `main_table` Fixture로 선언했다. 표의 시작 Region에 각 물체·구조물을 놓는 `On` 조건을 Init에 지정했고, 서랍 Task에는 `Close`도 추가했다. F의 카메라 `custom_overview`와 제어 이득 `kp=180`은 환경 코드에서 설정했다.

표에는 Region의 선언 이름을 적었으며, 실행 중에는 대상 이름이 앞에 붙는다. 예를 들어 `plate_region`은 `main_table_plate_region`, 받침대의 `top_region`은 `raised_support_1_top_region`이 된다. Goal은 각 조건을 `And`로 묶어 작성했으므로, 안에 적은 조건이 모두 참이면 성공이다.

**사례별 실행 결과**

| 사례 | 초기 Goal·Init | Action·마지막 Goal 유지 | 종료 사진 | 실제 동작 |
| --- | --- | --- | --- | --- |
| 7장 | Goal `False`<br>`On·Close` 2/2 `True` | 총 369 step<br>마지막 30 step `True` | <img src="images/panda_drawer_action_result.png" width="220" alt="7장 종료 장면"> | <img src="images/panda_drawer_action.gif" width="220" alt="7장 실제 동작"> |
| A | Goal `False`<br>`On` 2/2 `True` | 총 645 step<br>마지막 40 step `True` | <img src="images/custom_task_validation/A_action_end.png" width="220" alt="A 종료 장면"> | <img src="images/custom_task_validation/A_robot_action.gif" width="220" alt="A 실제 동작"> |
| B | Goal `False`<br>`On` 2/2 `True` | 총 273 step<br>마지막 30 step `True` | <img src="images/custom_task_validation/B_action_end.png" width="220" alt="B 종료 장면"> | <img src="images/custom_task_validation/B_robot_action.gif" width="220" alt="B 실제 동작"> |
| C | Goal `False`<br>`On` 2/2 `True` | 총 277 step<br>마지막 30 step `True` | <img src="images/extended_task_validation/C_action_end.png" width="220" alt="C 종료 장면"> | <img src="images/extended_task_validation/C_robot_action.gif" width="220" alt="C 실제 동작"> |
| D | Goal `False`<br>`On` 2/2 `True` | 총 294 step<br>마지막 40 step `True` | <img src="images/extended_task_validation/D_action_end.png" width="220" alt="D 종료 장면"> | <img src="images/extended_task_validation/D_robot_action.gif" width="220" alt="D 실제 동작"> |
| E | Goal `False`<br>`On` 2/2 `True` | 총 273 step<br>마지막 30 step `True` | <img src="images/extended_task_validation/E_action_end.png" width="220" alt="E 종료 장면"> | <img src="images/extended_task_validation/E_robot_action.gif" width="220" alt="E 실제 동작"> |
| F | Goal `False`<br>`On` 2/2 `True` | 총 261 step<br>마지막 30 step `True` | <img src="images/extended_task_validation/F_action_end.png" width="220" alt="F 종료 장면"> | <img src="images/extended_task_validation/F_robot_action.gif" width="220" alt="F 실제 동작"> |

모든 장면에 책상과 Panda가 있으며, 전체 Action step에는 마지막 검증 구간도 포함된다. 성공 여부는 초기 배치 사진, 실제 동작 영상, 종료 Goal과 그리퍼 이탈을 함께 확인했다. 직접 상태 변경으로 Predicate를 시험한 결과는 실제 로봇 수행 기록과 구분했다.

작업대 크기 변경은 `(1.1, 1.3, 0.05) m` 설정과 `reset()`까지만 확인했다. 각 작업은 `seed=0`의 초기 배치에서 규칙 기반 제어로 수행했다.

새 Task를 설계할 때는 **필요한 요소 선정 → BDDL과 코드 작성 → 초기 배치 확인 → 실제 Action → Goal 검증** 순서로 진행할 수 있다. 기존 요소가 있으면 BDDL에서 조합하고, 새 요소가 필요하면 모델·환경·판정 함수를 구현해 연결한다. 이번 검증에서는 이 과정을 따라 명세가 화면의 장면으로 만들어지고, Panda의 실제 동작으로 목표에 도달하며, 눈으로 본 결과와 Goal 판정이 일치하는지 확인했다.

---

<a name="doc-pipeline"></a>

## 파이프라인 policy 에서 Mirobot 까지


> **절차** · 확인 2026-10-01 · **갱신 2026-10-05** · 기준 `cosmos-policy@18a2acc`, `nvidia/Cosmos-Policy-LIBERO-Predict2-2B@cb689ec`, 서버(<SERVER_HOST>)
> action 번역으로 정한 뒤(9/30) 그 길을 실제로 이어 붙이고 어디까지 도는지 적는다. `→` 뒤 빈칸은 **미리 채우지 않는다**.

**왜 action 번역인가, 왜 번역기가 시뮬 Panda 인가**는 여기 적지 않는다 — 판단은 [ACTION_MEANING.md](#doc-action-meaning) 1-9, 출발 가중치는 [CHECKPOINT.md](#doc-checkpoint).
여기는 **만든 것, 돌리는 법, 확인한 것과 아직 못 한 것**만 둔다. 작업 목록과 진행 표시는 [CHECKLIST.md](#doc-checklist) 2-4 · 7-1.


<a name="doc-pipeline--0-한-줄로"></a>

### 0. 한 줄로

```
policy ──action──▶ 번역기 ──손 자세──▶ 좌표 변환 ──▶ Mirobot G0 ──▶ 실물
(Cosmos)   변화량     시뮬 Panda          파지점 기준     절대 좌표
           16개씩     (robosuite OSC)    common/workspace
```

**지금 어디까지 왔나 (10/5)** — 서버에서 **policy 가 돌고**(LIBERO-Spatial 10/10), **번역기가 돌고**(기록된 action 1157개 → G0 1157줄, 경고 0),
**좌표 변환이 파지점 기준으로 서버에서도 맞는다.** **정책이 낸 action 도 번역기를 지난다** — 정책이 돈 장면에서 10개 중 8개가
같은 결과로 재현되고, **Mirobot 도달 범위는 10개 전부 크게 넘는다**(수평 최대 494~567mm, 변위를 약 1/4 로 줄여야 들어간다). **짝을 X 120 으로 당기고 배율 0.44 로 줄이면 10개 모두 들어갔지만**(10/1 후보, 4-4) 그 시작 자세가 실물에서 거부됐다.
**10/5 — 좌표 맞추기를 바꿨다: Mirobot 은 홈에서 시작하고 시뮬 Panda 를 거기에 맞추며, 배율은 세로 정렬 하나로 정한다** ([TABLE_ALIGNMENT.md](#doc-table-alignment)).
**`Zt` 를 쟀다 (10/5) — 배율 0.663, 세로 하한 플랜지 Z 66~71mm.** **Z 하한은 코드에 넣었다 (10/5)** — `run_gcode` 가 플랜지 Z 66 아래 줄이 있는 파일은 보내지 않는다. 남은 것은 코드(짝·배율, 번역기를 빈 탁상 + 고정 시작 자세로)와 **실물**이다.

| 토막 | 상태 |
|---|---|
| policy | **돈다** (3-2) |
| 번역기 | **돈다** — 단, 지금까지 넣은 action 은 정책 출력이 아니다 (3-3) |
| 좌표 변환 | **맞는다** — 파지점 기준, 서버 확인 (3-1) |
| 정책 action → 번역기 | **돈다 — 1:1 로는 넘친다** (4-1). 크기 맞추기는 Mirobot 홈 고정 · 배율은 세로 정렬로 (4-4, TABLE_ALIGNMENT) |
| 실물 | **아직** (4절) |

---


<a name="doc-pipeline--1-토막마다-무엇을-보장하나"></a>

### 1. 토막마다 무엇을 보장하나

| 토막 | 들어오는 것 | 나가는 것 | 보장하는 것 | 보장하지 **않는** 것 |
|---|---|---|---|---|
| **policy** | 카메라 2장 + proprio 9칸 + 지시문 | action 16개 (Panda OSC 변화량) | LIBERO 장면에서 학습대로 움직인다 | 우리 과제·우리 장면 |
| **번역기** | action | 스텝마다 Panda 손 자세(파지점) | 그 action 을 받은 Panda 가 **실제로 어디로 가는지** — 학습 때와 같은 컨트롤러라 근사가 없다 | 실물이 그 자리에 있다는 것 (열린 고리) |
| **좌표 변환** | Panda 자세 | Mirobot `G0 X Y Z A B C` | 같은 파지점 자세를 Mirobot 좌표로 옮긴다 | 도달 범위 안이라는 것, 실물이 그대로 간다는 것 |
| **Mirobot** | G0 줄 | 움직임 | 받은 줄을 거부·알람 없이 실행했다 | **어디로 갔는지** — `?` 는 측정이 아니다 (W4 ANSWER ④ 4절) |

**번역기가 하는 일은 하나다 — "action → 자세"**. action 은 "지금 자리에서 이만큼" 이라 좌표 뜻이 없어서, Panda 가 실행해 봐야 자세가 나온다.
그래서 **정책이 끼었을 때만** 필요하다. Mirobot 좌표를 Panda 로 옮기는 반대 방향(W3)에는 action 이 없어 번역기가 낄 자리가 없다.

---


<a name="doc-pipeline--2-돌리는-법-서버-cosmos-policyvenv"></a>

### 2. 돌리는 법 (서버, `cosmos-policy/.venv`)

```bash
# 1) policy — LIBERO 장면에서 돌리며 action 을 남긴다
#    action 은 화면에 스텝마다 찍히고(`t: … action: [ … ]`), --data_collection True 면 HDF5 로도 남는다
cd cosmos-policy && CUDA_VISIBLE_DEVICES=0 .venv/bin/python -m cosmos_policy.experiments.robot.libero.run_libero_eval \
  --config cosmos_predict2_2b_480p_libero__inference_only \
  --ckpt_path nvidia/Cosmos-Policy-LIBERO-Predict2-2B --config_file cosmos_policy/config/config.py \
  --dataset_stats_path nvidia/Cosmos-Policy-LIBERO-Predict2-2B/libero_dataset_statistics.json \
  --t5_text_embeddings_path nvidia/Cosmos-Policy-LIBERO-Predict2-2B/libero_t5_embeddings.pkl \
  --task_suite_name libero_spatial --num_trials_per_task 1 --seed 195 --deterministic True \
  --available_gpus "0" --local_log_dir <로그 폴더>

# 2) 번역기 — action → 시뮬 Panda → 좌표 변환 → G-code
python -m tools.action_to_gcode --log <action 기록> [--every N] [--out <파일>.gcode]

# 3) 범위 확인 — 보내지 않고 표만
python -m tools.run_gcode <파일>.gcode --dry-run
```

**`action_to_gcode --log` 이 받는 세 형식**

| 형식 | 무엇 |
|---|---|
| `.jsonl` | `action` 칸이 있는 줄 — `libero_follow` · `action_to_gcode` 기록 |
| `.hdf5` | `run_libero_eval --data_collection True` 의 episode 파일 (`actions`) |
| 그 밖 | eval 의 화면 출력 — `t: … action: [ … ]` 줄을 긁는다. 재실행 없이 쓰려고. **소수 셋째 자리로 반올림돼 있다** (4-1) |

**정책 action 은 정책이 돈 장면에서 번역한다** — `--suite` · `--task-id`(eval 은 태스크 0 부터 차례로) · `--init-state`(1회차 = 0) ·
`--episode`(한 실행에 여럿일 때). 대기 스텝은 기록에서 읽는다 (eval 은 10).

```bash
python -m tools.action_to_gcode --log <eval 화면 출력> --episode 5 --suite libero_spatial --task-id 4 --init-state 0 \
    --scale 0.663                # 짝은 홈 그대로, 배율만 (10/5 Zt 실측으로 정함, TABLE_ALIGNMENT 4절)
                                 # --mapping candidate(짝 X 120 · 0.44)는 10/5 에 내려놓았다 (4-4)
```

**짝과 배율은 파일에 적힌다** — 머리말 `; pair X… Y… Z… scale …`. 읽는 도구가 그대로 따라 읽으니 따로 맞춰 줄 필요가 없다.

**Z 하한 (10/5)** — 번역기는 플랜지 Z 66mm 아래 줄을 **경고만** 하고 값은 그대로 적는다. 막는 것은 `run_gcode` 다 —
66 아래 줄이 하나라도 있으면 파일 전체를 보내지 않는다 (71 아래는 경고). 근거는 [TABLE_ALIGNMENT.md](#doc-table-alignment) 7·10절.

**남는 것** — G-code(머리말 `; point grip`, 줄마다 `; c<chunk>s<step>` 라벨), `data/translate/<날짜>-<시각>.jsonl`(스텝마다 action · Panda 자세 · Mirobot 명령).

**처음 돌리기 전에** — policy 는 HF 에서 **세 파일**을 받는다. 출발 가중치만이 아니다 (3-2).

---


<a name="doc-pipeline--3-확인한-것"></a>

### 3. 확인한 것


<a name="doc-pipeline--3-1-바탕--테스트와-파지점-전환-101"></a>

#### 3-1. 바탕 — 테스트와 파지점 전환 (10/1)

- **테스트 30개 통과** — `tests.test_workspace` 11 · `test_rotation` 13 · `test_servo` 6. 서버 scipy 로 **T12 도 돈다**
- **파지점 전환을 서버에서 한 번** — 9/30 에 바꾸고 LIBERO 가 있는 곳에서는 처음이다

  | 확인 | 결과 |
  |---|---|
  | 옛 기록 `drift_check` (`2026_09_21-09_45_06`) | 머리말 **`point flange`** 로 읽힌다. 끝에서 끝 **2.092mm · 2.496mm · 0.346°** — 전환 전과 같다 |
  | grip G-code 생성 (9/17 absolute) | 머리말 **`; point grip`**. 자세는 그대로, 위치만 기운 각에 따라 **0.3~10.3mm** 달라진다 |
  | 그 파일을 `libero_follow` 로 | **7/7 도착**, 137스텝, 최대 1.90mm · 0.34°. 끝에서 끝 **1.898mm** = 추종 잔차와 같다 → 변환 왕복 손실은 반올림 수준 |
  | `roundtrip_check compare` (9/20 실물) | `point flange` 로 읽어 **최대 0.30mm · 0.05°** — 기존 값 그대로 |

  **옛 파일이 그대로 읽힌다** — 표시 없는 9/17~9/28 파일은 전부 플랜지로 읽혀 숫자가 안 변했다


<a name="doc-pipeline--3-2-policy-토막--서버에서-처음-돌았다-101"></a>

#### 3-2. policy 토막 — 서버에서 처음 돌았다 (10/1)

- **9/28 의 401 은 tokenizer 였다** — `nvidia/Cosmos-Predict2-2B-Video2World/tokenizer/tokenizer.pth`. 서버에 **토큰이 아예 없어서** 익명 요청이 거절됐다.
  그 저장소는 `gated="auto"` 라 약관 동의 즉시 열린다. LIBERO policy 저장소는 `gated=False`. 자세한 것은 [CHECKPOINT.md](#doc-checkpoint) 6절
- **policy 가 받는 파일은 셋이다** — 출발 가중치만으로는 안 돈다

  | 파일 | 크기 | 왜 |
  |---|---|---|
  | `Cosmos-Policy-LIBERO-Predict2-2B.pt` | 3.7 GB | 출발 가중치 (9/9 부터 캐시에 있었다) |
  | `Cosmos-Predict2-2B-Video2World/tokenizer/tokenizer.pth` | 0.5 GB | 그림 ↔ latent. 경로가 코드에 박혀 있다 (`config/defaults/tokenizer.py:27`) |
  | `Cosmos-Predict2-2B-Video2World/model-480p-16fps.pt` | 3.9 GB | `…libero__inference_only` config 가 베이스 video model 을 먼저 세운다 |

  - 같은 실행이 **`Cosmos-Policy-ALOHA-Predict2-2B.pt` 도 받았다** — 쓰지 않는 체크포인트다. config 레지스트리가 끌어오는 것으로 보인다 (추정)
- **LIBERO-Spatial 10태스크 × 1회 — 10/10 성공 (100%)**. 모델 카드 98.5% 와 맞는다. **이 프로젝트에서 정책이 로봇을 움직인 첫 실행이다**
  - action **1019개**, 에피소드 10개 (길이 76~128스텝). 스텝 10 부터 찍힌다 — 앞 10스텝은 대기(`NUM_STEPS_WAIT`)
  - 영상 `cosmos-policy/archive/rollouts/2026_10_01/` (에피소드마다 일반 · 미래 예측 두 개)
  - 끝의 `EGLError: EGL_NOT_INITIALIZED` 는 종료 때 렌더러를 정리하며 나는 경고다. exit 0


<a name="doc-pipeline--3-3-번역기--toolsaction_to_gcodepy-101"></a>

#### 3-3. 번역기 — `tools/action_to_gcode.py` (10/1)

- **같은 action → 같은 궤적** — 9/28 추종 기록의 action 을 다시 넣으면 기록된 자세와 **차이 0.000mm** (위치·쿼터니언 모두). 시뮬이 결정론적이다
- **끝까지 돈다** — 같은 기록의 action **1157개 → G0 1157줄**
  `trajectories/2026_10_01-translated-mirobot-origin-x4.gcode`

  | | 값 | 경고선 |
  |---|---|---|
  | 수평 최대 | **250.9mm** | 280 |
  | 각도 최대 | **25.1°** | 30 |
  | Z 최저 | **173.0mm** | — |

  `run_gcode --dry-run` **경고 없음**. 9/28 실물이 이미 돈 동작(A 궤적)과 같은 자리들을 지난다 — 그때 수평 최대 258mm
- **세 입력 형식** — eval 화면 출력 형식으로 만든 가짜 기록에서 jsonl 과 **같은 줄**이 나온다

**다만 이 1157개는 정책 출력이 아니다** — 우리 추종 루프가 만든 얌전한 action 이다. 그래서 이건 **배관 확인**이고 번역기의 진짜 시험은 4-1 이다.


<a name="doc-pipeline--3-4-정책-action-은-이만큼-크다-101-에피소드-5--128스텝"></a>

#### 3-4. 정책 action 은 이만큼 크다 (10/1, 에피소드 5 · 128스텝)

*"pick up the black bowl in the top drawer of the wooden cabinet and place it on the plate"*

| | 최소 | 최대 | 절대 평균 |
|---|---|---|---|
| `dx` | −0.768 | +0.954 | 0.345 |
| `dy` | −0.425 | +0.898 | 0.281 |
| `dz` | −0.957 | +0.955 | **0.505** |
| `drx` | −0.080 | +0.026 | 0.015 |
| `dry` | −0.234 | +0.164 | 0.053 |
| `drz` | −0.115 | +0.253 | 0.061 |
| 그리퍼 | −1.006 | +1.007 | 1.002 |

- 위치 성분이 **±0.95 까지** 간다 — 액션 1.0 이 50mm 라 한 스텝 목표가 최대 약 48mm 다. 3-3 의 추종 루프 action 보다 훨씬 크다
- 회전은 작다 — 절대 평균 0.015~0.061 (액션 1.0 = 0.5rad)
- 그리퍼가 **±1 을 살짝 넘는다** (±1.006) — 학습 통계로 되돌린(unnormalize) 값이라 그렇다. 컨트롤러가 잘라 쓴다 (추정)

---


<a name="doc-pipeline--4-아직-확인-안-한-것"></a>

### 4. 아직 확인 안 한 것


<a name="doc-pipeline--4-1-정책-action-을-번역기에--번역기의-진짜-시험"></a>

#### 4-1. 정책 action 을 번역기에 — 번역기의 진짜 시험

- [ ] **같은 장면 · 같은 초기 상태로 돌려야 한다** — `action_to_gcode` 의 기본은 `libero_90` `KITCHEN_SCENE1` 의 초기 상태 0 이다.
  정책은 `libero_spatial` 의 다른 장면에서 돌았다. 다른 장면·다른 시작 자세에 같은 action 을 넣으면 **그 정책이 간 궤적이 아니다**.
  `--suite` · `--task-name` 에 더해 **초기 상태 번호**를 받아야 한다 (eval 은 `seed 195`, trial 0)
  → **고쳤다 (10/1).** `--task-id` · `--init-state` · `--episode` 를 붙였고, eval 이 장면을 세우는 순서
  (`env.seed(0)` → `reset()` → `set_init_state` → 대기)와 같다. **대기 동작을 eval 과 똑같이** 바꿨다 — 그리퍼 정확히 −1.
  정책 action 의 그리퍼는 −1.005 처럼 넘쳐서, 첫 action 에서 빌려 오던 이전 방식은 대기 중에도 다른 값을 넣었다.
  대기 스텝 수는 기록의 첫 `t` 에서 읽는다 (eval 은 대기 중엔 안 찍으므로 첫 `t` = 10)
  - **재현 검산 — 과제 성공(`done`)이 처음 뜨는 스텝.** eval 은 성공 순간 멈췄으니 같은 장면이면 마지막 action 에서 떠야 한다

    | | 결과 |
    |---|---|
    | 10개 에피소드 | **8개가 마지막 action 에서 성공** · 태스크 0 은 한 스텝 일찍(75/76) · 태스크 1 은 성공 없음 |
    | 대조 — 장면이 다름(KITCHEN_SCENE1) | **성공 없음** → 검산이 장면 차이는 잡는다 |
    | 대조 — 대기만 30스텝 | **128/128 그대로, 자세 0.1mm 차** → 작은 차이는 **못 가린다** |

    그래서 이 검산이 말하는 것은 **"같은 결과"** 까지다. 자세까지 같은지는 eval 의 proprio 와 대야 안다
  - **두 개가 어긋난 이유 — 화면 출력이 반올림돼 있다.** `robot_utils.py:33` 이 `np.set_printoptions(… "{0:0.3f}")` 로 소수 셋째 자리만 찍는다.
    그릇을 집는 순간처럼 접촉이 있는 곳에서는 그 차이가 결과를 바꾼다.
    **정확한 재현은 `--data_collection True` 의 HDF5 로** — 전체 정밀도로 남고, 같은 실행에서 proprio 도 남아 자세 비교까지 된다
- [x] **번역 결과 — 도달 범위를 어디서 얼마나 넘나**
  → **10개 전부, 크게 넘친다 (10/1).** 변위를 1:1 로 옮기면 (Panda 시작 ↔ Mirobot 홈 파지점)

  | 태스크 | 스텝 | 수평 최대 | 경고선(280) 넘은 줄 | 각도 최대 | Z 최저(플랜지) |
  |---|---|---|---|---|---|
  | 0 | 76 | 504.6mm | 65 | 11.1° | −13.6mm |
  | 1 | 110 | 547.3mm | 92 | 16.4° | −42.8mm |
  | 2 | 99 | **566.8mm** | 86 | 16.2° | −36.4mm |
  | 3 | 79 | 535.0mm | 69 | 10.8° | −9.0mm |
  | 4 | 128 | 527.9mm | **118** | **40.0°** | 7.9mm |
  | 5 | 87 | 494.0mm | 48 | 38.1° | 5.1mm |
  | 6 | 108 | 561.9mm | 98 | 18.3° | −37.4mm |
  | 7 | 115 | 540.3mm | 42 | 9.6° | 13.1mm |
  | 8 | 109 | 533.1mm | 94 | 25.8° | −31.8mm |
  | 9 | 108 | 513.4mm | 97 | 12.2° | −13.6mm |

  - **수평 변위가 300~400mm** 다. Mirobot 홈이 이미 수평 199mm 라 경고선까지 남은 여유가 바깥쪽으로 약 80mm 뿐이다
  - 각도는 대부분 괜찮다 — 태스크 4·5(서랍·라메킨 위 그릇)만 30° 를 넘는다
  - **장면 탓이 아니다** — 장면을 KITCHEN_SCENE1 로 바꿔도 수평 510mm. **정책 동작의 크기 자체**다
  - **얼마나 줄이면 들어가나 (어림)** — 위치 변위에만 배율을 곱한다고 하면 **0.23~0.28**, 10개 모두면 **약 0.23 (≈ 1/4)**.
    그때 Z 최저는 162~175mm. 어림인 이유 — 플랜지 변위로 셈(파지점 오프셋의 회전 무시), 기준이 실제 한계(약 315mm)가 아니라 경고선 280mm,
    관절 한계·IK 해는 안 봤다
  - **흔히 말한 "2.7배"(855 vs 315mm)보다 훨씬 세다** — 도달 거리의 비가 아니라 **홈에서 바깥으로 남은 여유**가 정하기 때문이다.
    LIBERO 장면을 그대로 두고 동작만 1/4 로 줄이면 그릇·접시에 손이 안 닿으므로, **장면도 같이 줄여야** 한다 → ②③ 의 설계 조건
    (W4 8절 "궤적 축소 방법" 질문의 근거)
  - **→ 짝을 옮기면 배율을 키울 수 있다 — 4-4.** 이 0.23 은 짝을 홈에 둔 값이다
- [ ] **그리퍼 칸** — 지금 번역기는 그리퍼 action 을 시뮬 Panda 에만 넣고 G-code 에는 안 적는다 (`M4` 없음)
  →


<a name="doc-pipeline--4-2-열린-고리--chunk-사이-다시-맞추기"></a>

#### 4-2. 열린 고리 — chunk 사이 다시 맞추기

- [ ] **지금 번역기는 열린 고리다** — 받은 action 을 넣고 나온 자세를 적을 뿐, 실물이 어디 있는지 안 본다.
  실제 운용에서는 **chunk 사이에 시뮬 Panda 를 Mirobot 의 실제 자세로 다시 데려다 놓아야** 한다 (CHECKLIST 2-4).
  다만 Mirobot 의 "실제 자세" 는 `?` 라 측정이 아니다 — 무엇으로 맞출지부터 정해야 한다
  →


<a name="doc-pipeline--4-3-실물"></a>

#### 4-3. 실물

- [x] **촘촘한 연속 명령을 받아 내는가** — 지금까지 실물에 보낸 가장 긴 파일이 61줄이다. 번역 결과는 20Hz 로 1157줄.
  `--stream` 으로 버퍼가 버티는지, 솎아(`--every`) 보내야 하는지. **이건 번역이 맞는지를 말해 주지 않는다** — 받아 내는지를 본다
  → **받아 낸다 — 다만 느리다 (10/5, `--home --stream`).** 1157줄 전부 거부·알람 0, 무응답 0. 눈으로 **부드러웠고 4회가 같은 모양** (영상 없음). 기록 `data/gcode_run/20261005_161137--2026_10_01-translated-mirobot-origin-x4.jsonl`
    - **135.5초 = Panda 57.85초의 2.34배.** 줄 사이 보낸 간격 중앙 103ms · 평균 117ms · 최대 215ms (`c40s0631`) → 초당 8.5줄. 처음부터 이 속도라 **버퍼가 찬 적이 없다**
    - **원인은 보내는 쪽이다** — `run_stream` 은 루프 한 번에 한 줄 보내고 `?` 를 한 번 묻는다(`run_gcode.py:172-175`). 보내기가 묻는 속도(≈11Hz)에 묶여 20Hz 에 못 미친다.
      그래서 로봇이 줄을 기다리며 **56번 멈췄다** (중간 Idle 샘플 95개, 한 번 중앙 109ms · 최대 496ms, 합 8.3초). 눈으로는 끊김이 안 보였다 — 솎기(`--every`)보다 보내는 루프를 고치는 게 먼저다
    - 끝 자세 — 마지막 명령 대비 위치 0.28mm(전부 Z) · 자세 0.011°. IK 잔차 그대로
    - 가장 가까이 지나간 거리 (탐색을 보낸 뒤 2초로 제한, 3초도 같다) — 위치 중앙 0.31 · 95% 1.37 · 최대 4.33mm (`c14s0210`), 자세 중앙 0.05 · 95% 0.64 · 최대 1.69° (`c08s0114`)
    - **화면 끝 표는 이 기록에서 틀린다** — `print_closest` 가 자세 최근접 샘플을 실행 끝까지 찾아, 자세가 거의 일정한 이 궤적에서는 10번째 줄에 벌써 탐색 시작점이 133초 뒤로 넘어간다. 화면에는 중앙 23mm · 최대 77mm 가 찍혔다. 코드는 안 고쳤다 — 탐색 창을 보낸 시각 근처로 묶어야 한다
      → **고쳤다 (10/5, 서버)** — 창으로 묶지 않고 **줄 순서를 지키며 오차 합이 가장 작은 짝**을 찾는다(동적 계획법, `run_gcode.closest_passes`).
      창으로 묶으면 버퍼가 차서 실행이 늦을 때(9/21 61줄) 되풀이되는 홈 자세를 잘못 집는다. 같은 크기의 가짜 기록(1157 × 1529)에서
      옛 탐색 중앙 42mm → 새 탐색 0.12mm, 1.2초. 화면에는 앞뒤 10줄과 요약(중앙 · 95% · 최대)만 찍는다. 테스트 `tests/test_run_gcode.py` 머리말 `; point grip`, `; pair` 없음 → 홈 짝·배율 1
- [ ] **같은 동작인가** — `?` 로는 못 잰다. 촬영해서 Panda 영상과 나란히
  →


<a name="doc-pipeline--4-4-크기-맞추기--짝과-배율-101"></a>

#### 4-4. 크기 맞추기 — 짝과 배율 (10/1)

> **10/5 — 이 절의 후보(짝 X 120 · 배율 0.44)는 내려놓았다.** 시작 자세 `G0 X123.15 Y0.01 Z230.63 …` 가 실물에서
> `Error,A102,Soft limit:Y`(어깨 J2)로 거부됐고, 아래 기준표에는 **세로 조건이 없었다.**
> **새 방식 — Mirobot 은 홈에서 시작하고 시뮬 Panda 의 시작 자세를 거기에 맞춘다.** 가로 도달 범위는 배율이 아니라
> 장면 설계(블록을 Mirobot 이 닿는 곳에)가 맞추고, **배율은 세로 정렬 하나로 정해진다** — `s = (230.72 − Zt) / 264.1mm` — **10/5 `Zt` 실측(55.715mm)으로 0.663.** 세로 하한은 플랜지 Z 66~71mm.
> 근거·식·표는 [TABLE_ALIGNMENT.md](#doc-table-alignment). 아래는 그 판단에 이른 기록이다 — 선례 조사와 기준 가~라는 새 방식에도 그대로 쓰인다

**왜 필요한가** — 4-1 대로 정책 동작을 1:1 로 옮기면 10개 전부 Mirobot 을 넘는다. 넘치는 양을 정하는 것은 두 로봇의
도달 거리 비(315 / 855 ≈ 0.37)가 아니라 **Mirobot 홈에서 바깥으로 남은 여유**다. 홈이 이미 수평 199mm 라
경고선(280mm)까지 앞쪽으로 **81mm** 뿐인데, 정책은 시작점에서 바깥으로 300~400mm 를 움직인다. 그래서 짝을 홈에 두면
배율을 **0.23** 까지 줄여야 하고, 0.37 로는 여전히 넘친다.

**손잡이는 둘이다** — `Mirobot 위치 = 짝(Mirobot) + (Panda 위치 − 짝(Panda)) × 배율` (`common/workspace.py`)

- **배율** — 변위에 곱한다. 세 축 같게, 고정값. 짝을 중심으로 늘고 준다
- **짝** — 지금까지는 "Panda 시작 ↔ Mirobot 홈". **Mirobot 쪽 짝을 베이스 쪽으로 당기면** 앞쪽 여유가 늘어 배율을 키울 수 있다

| Mirobot 쪽 짝 X (파지점) | 들어가는 배율 (10개 모두) | 가장 넉넉한 태스크 | 베이스에 가장 가까운 점 | Z 최저 (플랜지) |
|---|---|---|---|---|
| **199 (홈)** | **0.23** | 0.28 | 186mm | 167mm |
| 160 | 0.34 | 0.41 | 143mm | 137mm |
| **120** | **0.44** | 0.54 | **103mm** | 110mm |
| 80 | 0.54 | 0.67 | 71mm | 84mm |
| 60 | 0.58 | 0.73 | 61mm | 72mm |

LIBERO-Spatial 정책 10개 에피소드에서 계산한 어림이다 (플랜지 변위로 셈, 기준은 경고선 280mm). 당길수록 배율은 오르지만
**팔이 베이스 가까이 접혀 들어오고 더 낮게 내려간다** — 안쪽 한계는 아직 모른다.

**다른 연구는 어떻게 했나** — 우리 경우(큰 Panda 로 학습한 정책을 훨씬 작은 팔로)를 그대로 다룬 논문은 찾지 못했다. 세 갈래에서 한 조각씩 가져온다

| 선례 | 무엇을 했나 | 우리에게 |
|---|---|---|
| **Mirage** (RSS 2024) — 번역기 방식의 원조 | 두 좌표계를 고정 변환(이동·회전)으로만 맞춘다. **배율 없음.** *"common robot arms with similar workspaces"*, *"tasks … in both robots' workspace"* 를 가정 | **Mirobot 은 이 가정 밖이다** — 배율은 우리가 더하는 것이라 근거가 따로 필요하다 |
| **원격 조작** (teleoperation) | 크기가 다른 두 팔의 표준 짝짓기가 **기준점 맞추기 + 배율**. 배율은 따라가는 팔의 작업 공간을 덮고 경계에서 다시 잡는 일을 줄이도록 | **"짝 + 배율" 구조 자체는 정착된 방식** |
| **VLA fine-tuning** (OpenVLA · SmolVLA · Cosmos Policy) | 데이터셋마다 action 을 [−1, 1] 로 정규화. 학습과 실행이 같은 정규화를 쓴다. Cosmos Policy 도 데이터셋 최솟값·최댓값으로 맞춘다 (`cosmos_utils.py:623-645`, LIBERO 위치 action 범위 ±0.9375) | **학습과 실행이 같은 짝·배율을 써야 한다** |

**고르는 기준**

| | 기준 | 성격 | 근거 |
|---|---|---|---|
| 가 | 모든 점이 Mirobot 안전 범위 안 (수평 280mm) | 반드시 | 원격 조작 · 위 표 |
| 나 | 시작 자세와 베이스 근처 점이 실물에서 거부되지 않는다 | 반드시 | 역기구학·관절 한계는 실물만 안다 — **미확인** |
| 다 | 배율은 세 축 같게, 고정값 | 단순하게 | 원격 조작 · `workspace.py` "축마다 다르면 찌그러진다" |
| 라 | 학습과 실행이 같은 짝·배율 | 반드시 | OpenVLA · SmolVLA 의 정규화 일치 |
| 마 | 우리 과제를 Panda 공간으로 옮겼을 때 LIBERO 동작과 비슷한 크기 | **우리 판단** (논문 근거 아님) | 아래 |

**마** — action 번역에서는 학습 라벨이 "Mirobot 데모를 Panda 공간으로 키운 동작" 이다. 배율이 s 면 Mirobot 의 100mm 가
Panda 에서 100/s mm 가 된다. **s = 0.23 이면 435mm** 로 LIBERO 정책의 평소 동작(300~400mm)보다 커서 사전학습 분포 밖으로 나가고,
**s = 0.44 면 227mm** 로 그 안에 머문다. 배율이 너무 작으면 가를 지켜도 마를 잃는다 — 짝을 당겨 배율을 키우는 둘째 이유다.

**정한 것 — 짝 X 120, 배율 0.44 를 후보로 둔다** (`MAPPINGS["candidate"]`). **기본값은 아직 홈이다** — 나를 확인한 뒤 올린다

- [x] **코드** — Mirobot 쪽 짝을 바꿀 수 있게 하고(`ref_mirobot_mm`), 짝·배율을 **G-code 머리말** `; pair X120.00 Y0.00 Z175.72 scale 0.44` 에 적는다.
  쓰는 쪽(`action_to_gcode` · `libero_to_mirobot_gcode`)은 `--mapping {home,candidate}`, 읽는 쪽(`libero_follow` · `drift_check` · `roundtrip_check`)은
  머리말을 따른다. **표시가 없는 파일은 홈·배율 1** 로 읽는다 (파지점 전환 때와 같은 방식)
  - **원래 있던 구멍도 막았다** — `libero_follow` · `drift_check` 는 배율을 아예 안 읽어서, `--scale` 로 만든 파일을 배율 1 로 잘못 읽었다
  - 테스트 3개 추가 (`test_workspace` 14개), 전체 33개 통과
- [x] **검산**

  | 확인 | 결과 |
  |---|---|
  | 옛 파일 | `drift_check` 끝에서 끝 2.092 / 2.496mm · 0.346°, `roundtrip_check` 0.30mm — **그대로** |
  | 정책 10개를 후보값으로 | **수평 경고 0** — 최대 246.5~279.6mm (태스크 2 가 경계에 바짝 붙는다). Z 최저 109~135mm |
  | 후보값 파일을 만들어 시뮬이 따라가게 | 끝에서 끝 **1.895mm** = 홈일 때 1.898mm → **읽는 쪽이 머리말대로 되돌린다** |

- **각도는 그대로 넘는다** — 태스크 4·5 가 40.0° · 38.1° 로 배율 전과 같다. **배율은 위치에만 먹고 자세에는 안 먹는다.**
  J5 는 −200° ~ +30° 다 (W4 4절). 이 두 태스크의 손목 자세는 따로 다뤄야 한다
- **기존 LIBERO 장면의 물체도 후보값이면 들어온다 (10/5)** — Object·Spatial 장면의 물체를 옮기면 Mirobot 수평 105~256mm.
  그래서 도달 범위는 장면을 새로 만들지(②) 골라 쓸지(③)를 가르지 않는다 ([CHECKLIST.md](#doc-checklist) 5-2)
- **높이가 새 문제다 (10/5)** — 지금 짝 Z 는 홈 파지점 높이(175.72mm)를 그대로 쓴 값이라, Panda 의 탁상 면이 Mirobot Z 약 56~64mm 에 온다.
  실물 작업대 면이 그 높이가 아니면 손끝이 물체 위 허공에서 멈춘다. **짝 Z = 실물 작업대 Z + 0.44 × (Panda 시작 손끝의 탁상 위 높이 254~273mm)**
  로 다시 정한다 — 작업대 Z 는 로봇 노트북에서 잰다 (CHECKLIST 7절)
  → **10/5 오후 — 세로는 "닿는 점" 끼리 맞추고 배율로 흡수한다** ([TABLE_ALIGNMENT.md](#doc-table-alignment)). Panda 집게가 빈 탁상에 닿는 파지점은 탁상 위 9.20mm,
  Mirobot 은 `Zt` 하나. 수직 자세에서는 `L` 이 식에서 빠진다. **기준표에 세로 두 줄이 붙는다 — 바: 작업대 아래로 가지 않는다(하한),
  사: 닿는 점끼리 맞는다(정렬)**
- [x] **나 — 실물에서 두 줄** (로봇 노트북, `run_gcode` 기본 모드로 한 줄씩) — **10/5 첫 줄이 거부됐고, 방식을 바꿨다**
  - 시작 자세 — `G0 X123.15 Y0.01 Z230.63 A-0.01 B3.28 C0.02` (파지점이 짝 X 120 에 오는 자리)
  - 베이스에 가장 가까운 점 — `G0 X95.63 Y-42.30 Z135.06 A-1.79 B4.39 C0.27` (수평 104.6mm, 태스크 7)
  → **나 는 깨졌다 (10/5).** 시작 자세 `X123.15 Z230.63` → `Error,A102,Soft limit:Y`(J2) — 베이스 근처 점은 그 뒤라 안 보냈다. 테이블 정렬로 짝 Z 를 내린 배율별 시작 자세는 **0.30 · 0.35 · 0.40 통과, 0.44 거부**(`X123.07 Z176.04`). 내측 한계는 플랜지 X ≈ 128~139mm 이고 **Z 165~231 에서 높이와 거의 무관**하다 — 짝 Z 를 내려도 X 가 더 들어가지 않는다. 또 궤적의 가장 안쪽 점이 짝 X 보다 ~17mm 안쪽이라(옛 표) 0.40 도 궤적 중간에서 막힐 것으로 보였다 — 시작 자세만으로는 판정이 안 된다. → 서버가 **Mirobot 은 홈에서 시작하고 시뮬 Panda 시작 자세를 맞추는** 쪽으로 바꿨다. 세로 하한에 쓸 `Zt` 는 [CHECKLIST.md](#doc-checklist) 7절 "10/5 실물"
- [x] **마 — 우리 과제의 동작 범위로 다시 본다** — 위 숫자는 pretrained LIBERO 정책 기준이다. fine-tuning 뒤에는 ②③ 장면의 데모가 정한다
  → **새 방식이 바로 이것이다 (10/5)** — 동작 범위는 우리 블록 배치가 정하고, 배율 0.663 이면 Mirobot 100mm 가 Panda 151mm 로
  LIBERO 동작 크기 안에 든다
- [ ] **교수님께** — 궤적 축소 방법(W4 8절, 아직 안 여쭘)을 이 기준표를 들고 여쭌다
  →

출처 — [Mirage (arXiv 2402.19249)](https://arxiv.org/abs/2402.19249) ·
[OpenVLA](https://arxiv.org/html/2406.09246) ·
[SmolVLA (LeRobot)](https://learnopencv.com/smolvla-lerobot-vision-language-action-model/) ·
[Workspace mapping scaling factor in teleoperation](https://link.springer.com/article/10.1007/s12206-023-1036-y) ·
[Master-slave asymmetric teleoperation workspace mapping](https://www.researchgate.net/publication/323406740_Modular_Development_of_Master-Slave_Asymmetric_Teleoperation_Systems_With_a_Novel_Workspace_Mapping_Algorithm) ·
[Motion scaling in surgical teleoperation](https://arxiv.org/html/1902.03290)

---


<a name="doc-pipeline--5-실물-운용-절차"></a>

### 5. 실물 운용 절차

> 4-3 을 한 뒤에 채운다.

---


<a name="doc-pipeline--관련-문서"></a>

### 관련 문서

- [ACTION_MEANING.md](#doc-action-meaning) — action 번역으로 정한 판단 (1-9: 번역기가 왜 시뮬 Panda 인가)
- [CHECKPOINT.md](#doc-checkpoint) — 출발 가중치, HF 접근(6절)
- [CHECKLIST.md](#doc-checklist) — 작업 목록 (2-4, 7-1)
- [../W4/ANSWER.md](../W4/README.md#doc-answer) ④ 4절 — Mirobot `?` 가 측정이 아닌 이유
- `tools/action_to_gcode.py` — 번역기 · `tools/libero_follow.py` — 추종 루프 · `common/workspace.py` — 좌표 변환

---

<a name="doc-table-alignment"></a>

## 좌표 맞추기 Mirobot 홈은 그대로 두고 Panda 를 맞춘다


> **절차** · 확인 2026-10-05 · 기준 `cosmos-policy@18a2acc`, LIBERO 탁상(윗면 0.90m)
> 두 로봇의 좌표를 어떻게 맞출지 — 어디를 짝짓고, 배율은 무엇이 정하고, 세로는 어떻게 맞추나. Panda 쪽은 시뮬에서 잰 값이고,
> Mirobot 쪽 `Zt` 는 로봇 노트북에서 쟀다 (10/5, 6절). `→` 뒤 빈칸은 미리 채우지 않는다.


<a name="doc-table-alignment--0-한-줄로"></a>

### 0. 한 줄로

**Mirobot 은 늘 홈에서 시작하고, 시뮬 Panda 의 시작 자세를 거기에 맞춘다** (10/5 오후에 바꿨다).
짝은 "Panda 시작 ↔ Mirobot 홈" 이고, **배율은 세로 정렬 하나로 정해진다** —

```
s = (Mirobot 홈 플랜지 Z − Zt) / (Panda 시작 파지점 − Panda 닿는 점) = (230.72 − Zt) / 264.1mm
```

가로 도달 범위는 배율이 아니라 **장면 설계**가 맞춘다 — 우리 블록은 Mirobot 이 닿는 곳에 놓는다.
실물에서 잴 것은 **`Zt` 하나** (집게가 수직일 때 작업대에 닿는 플랜지 Z) 이고, 수직 자세라 **`L` 은 이 식에서 빠진다.**
**10/5 실측 — `Zt` 55.715mm(집게 연 상태) → 배율 s = 0.663.** 세로 하한은 집게를 닫은 상태의 `Zt` 60.713mm 에 여유 5~10mm 를 얹은
**플랜지 Z 66~71mm** 이고, 이건 코드에서 막아야 한다 (7절).

---


<a name="doc-table-alignment--1-어떻게-여기까지-왔나"></a>

### 1. 어떻게 여기까지 왔나

| 언제 | 방식 | 막힌 곳 |
|---|---|---|
| 9/30~10/1 | 짝 = **Panda 시작 ↔ Mirobot 홈**, 배율 1 | LIBERO 정책 동작을 옮기면 수평 494~567mm 로 넘친다 ([PIPELINE.md](#doc-pipeline) 4-1). 홈이 이미 수평 199mm 라 앞쪽 여유가 81mm 뿐 |
| 10/1 | 짝을 **X 120** 으로 당기고 **배율 0.44** (PIPELINE 4-4) | 배율을 "LIBERO 과제를 재생했을 때 수평 280mm 에 드는가" 로 정했다 |
| 10/5 오전 | 그 시작 자세를 실물로 | **`G0 X123.15 Y0.01 Z230.63 …` → `Error,A102,Soft limit:Y` (어깨 J2) 로 거부.** 9/16 기록도 홈 높이에서 X 138.67 통과 · 128.67 거부 |
| 10/5 | 기준표에 **세로 조건이 없었다** | 짝 Z 를 홈 높이로 둔 채라 Panda 탁상이 Mirobot Z 약 56~64mm 에 왔다. 또 짝의 Panda 쪽이 에피소드 시작이라 시작 높이(폭 27mm)를 따라 세로가 흔들렸다 |
| 10/5 | **세로를 "닿는 점" 끼리** 맞추자 (2·3절) | 그래도 Mirobot 시작 자세를 배율마다 실물에서 하나씩 시험해야 했다 |
| **10/5 오후** | **Mirobot 홈 고정, Panda 를 맞춘다** | — |

**왜 바꿔도 되나** — 배율을 "LIBERO 정책의 동작이 들어가는가" 로 정한 게 출발점이었다. 그런데 우리가 실제로 쓸 것은
**우리 과제로 fine-tuning 한 정책**이고, 그 동작 범위는 우리가 놓는 블록이 정한다. 그래서 가로는 장면이 해결하고,
배율은 세로 하나로만 정하면 된다. 10/1 의 측정("LIBERO 정책을 그대로 옮기면 넘친다")은 그대로 맞고, 오히려 이 판단의 근거다.

---


<a name="doc-table-alignment--2-새-방식--무엇을-고정하고-무엇을-정하나"></a>

### 2. 새 방식 — 무엇을 고정하고 무엇을 정하나

| | 정하는 것 | 값 |
|---|---|---|
| **Mirobot 시작** | 고정 | **홈** — 플랜지 `(198.67, 0, 230.72)`, 파지점 `(198.67, 0, 175.72)`. 실물에서 수백 번 간 자세. W4 의 "시작 자세는 홈 고정" 그대로 |
| **Panda 시작** | 시뮬에서 세운다 | **LIBERO 기본 자세** — 빈 탁상의 시작 파지점 `(−0.2085, 0, 1.1733)`, 노이즈 없음. LIBERO-Spatial 10개 평균(1.1753)과 2mm 차라 학습 분포 안이다 |
| **짝** | 위 둘 | Panda 시작 ↔ Mirobot 홈 (지금 코드의 `MAPPINGS["home"]` 과 같은 짝) |
| **배율** | **세로 정렬** | `s = (230.72 − Zt) / 264.1` — 4절 |
| **가로 도달** | **장면 설계** | 블록을 Mirobot 이 닿는 곳에 놓고, 시뮬 장면은 그 자리를 거꾸로 옮겨 만든다 (5절) |

**무엇이 풀리나**

- Mirobot 시작 자세가 거부될 일이 없다 — 홈이다. 시작 전에 한 줄 더 움직일 필요도 없다
- Panda 시작이 고정이라 에피소드마다 흔들리지 않는다
- 배율별 시작 자세를 실물에서 하나씩 시험할 필요가 없다 — 실물에서 잴 것은 `Zt` 하나다

**대가** — Panda 시작을 LIBERO 에서 멀리 옮기면 정책이 받는 proprio 가 학습 분포 밖으로 나간다 (action 번역에서도 proprio 는 Panda 형식이다,
[CHECKLIST.md](#doc-checklist) 2-4). 그래서 **Panda 시작 높이는 LIBERO 그대로 두고 배율을 맞춘다.** 반대로 배율을 먼저 정하면
(예: 0.44) Panda 시작을 닿는 점 위 400mm 로 — LIBERO 보다 135mm 높게 — 세워야 한다

---


<a name="doc-table-alignment--3-panda-쪽--닿는-점을-잰-결과-105"></a>

### 3. Panda 쪽 — 닿는 점을 잰 결과 (10/5)

**도구** `tools/panda_touch_table.py` · 기록 `data/calibration/2026_10_05-10_03_52--panda-touch.json`

- **장면** — 탁상 1.0×1.2×0.05m(윗면 0.90m)과 Panda 만. 동료분의 "책상과 Panda 만" 장면과 같다
  (`custom_task_validation/test_panda_initial_pose.py`). 로봇 베이스 `(−0.66, 0, 0.912)`, 시작 파지점 `(−0.2085, 0, 1.1733)`
- **자세** — 공구 축이 정확히 아래 (Mirobot `A0 B0 C0` 를 LIBERO 규약으로 옮긴 것, `FRAME_F`)
- **내리는 법** — 탁상 위 12cm 로 간 뒤 스텝마다 목표를 1mm 씩 낮춘다. 집게와 탁상 충돌 형상 사이에 **접촉이 처음 생긴 스텝**의 파지점 z 를 적는다

| 자리 (x, y) m | 집게 연 채 | 닫은 채 | 처음 닿은 형상 |
|---|---|---|---|
| (−0.20, 0.00) | 9.19mm | 9.19mm | 손가락 두 개 (`finger1/2_collision`) |
| (−0.10, +0.15) | 9.20mm | 9.20mm | 〃 |
| (−0.10, −0.15) | 9.20mm | 9.20mm | 〃 |
| (0.00, 0.00) | 9.22mm | 9.22mm | 〃 |
| (+0.05, +0.10) | 9.21mm | 9.21mm | 〃 |

값은 탁상 윗면 위 파지점 높이다.

- **Panda 닿는 점 = 파지점 z 0.9092m, 탁상 위 9.20mm** (폭 0.03mm). 탁상이 평평하고 측정이 반복된다
- **연 채·닫은 채가 같다** — 닫기는 실제로 됐다(손가락 간격 0.0208 → 0.001m). 손가락은 옆으로만 움직인다
- 파지점(손가락 사이 무는 점)보다 **손가락 끝이 9.2mm 아래**로 나와 있다
- 처음 닿을 때 겹침 0.02~0.06mm — 1mm 스텝으로 잰 정밀도다

---


<a name="doc-table-alignment--4-정렬식과-배율"></a>

### 4. 정렬식과 배율

**세로는 "닿는 점" 끼리** — 로봇 노트북은 Mirobot 집게 끝을 작업대에 대고 `?` 의 Z 를 읽고, 여기서는 같은 일을 시뮬 Panda 로 했다.
닿는 상태끼리 짝지으니 두 집게의 생김새가 저절로 들어간다.

```
Mirobot 플랜지 Z = Zt + s × (Panda 파지점 z − 0.9092m)        (수직 자세)
Panda 시작(1.1733m) ↔ Mirobot 홈(230.72mm)  ⇒  s = (230.72 − Zt) / 264.1mm
```

**수직 자세에서는 `L` 이 빠진다** — Mirobot 에 주는 것도 닿는 점도 플랜지라 `L` 이 상쇄된다. 시작 자세(B 3.2°)로 확인:

| `L` | 시작 플랜지 Z − 닿는 점 플랜지 Z | 시작 플랜지 X |
|---|---|---|
| 50mm | **+116.54mm** | 122.79 |
| 55mm | **+116.53mm** | 123.07 |
| 60mm | **+116.53mm** | 123.35 |

세로 차는 0.01mm 안에서 같다. `L` 은 자세가 기울 때 가로로만 들어온다 (±5mm 가 X ±0.28mm). (이 확인은 배율 0.44 · 짝 X 120 으로 했지만 상쇄는 짝·배율과 무관하다)

**`Zt` 에 따른 배율** — 실측 전에 만든 표다. 실측은 표 아래

| `Zt` (플랜지) | Mirobot 홈이 닿는 점 위 | **배율 s** | Mirobot 100mm 가 Panda 에서 | LIBERO 정책의 최저 높이(닿는 점 위 4.0mm)가 Mirobot 에서 |
|---|---|---|---|---|
| 45mm | 185.7mm | 0.703 | 142mm | 2.8mm |
| 50mm | 180.7mm | 0.684 | 146mm | 2.7mm |
| **55mm** | **175.7mm** | **0.665** | **150mm** | **2.7mm** |
| 60mm | 170.7mm | 0.646 | 155mm | 2.6mm |
| 65mm | 165.7mm | 0.627 | 159mm | 2.5mm |

55mm 는 "Mirobot 파지점이 작업대에서 Z 0" 일 때(`L` 55mm)의 값이다. **배율은 약 0.63~0.70 범위에 들 것이다** — 10/1 의 후보 0.44 나
두 로봇 도달 거리 비 0.37 보다 크다. Mirobot 이 블록까지 100mm 움직이는 동작이 Panda 에서는 140~160mm 라 LIBERO 동작 크기 안이다

**실측 (10/5, 로봇 노트북 — [CHECKLIST.md](#doc-checklist) 7절 "10/5 실물")** — Panda 쪽 차를 반올림 없이 쓰면 264.07mm (시작 1.17328 − 닿는 점 0.90921)

| 집게 | `Zt` (플랜지) | Mirobot 홈이 닿는 점 위 | 배율 | 쓰는 곳 |
|---|---|---|---|---|
| **연 상태 `S30`** | **55.715mm** | 175.005mm | **0.6627 → 0.663** | **배율** |
| 닫은 상태 `S70` | 60.713mm — 끝단이 5.0mm 더 내려온다 | 170.007mm | (0.644) | **세로 하한** (7절) |

- **배율은 연 상태로 정한다** — 첫 과제는 집게를 연 채 손을 뻗고, Panda 는 연 채·닫은 채 닿는 높이가 같았다(3절). 연 상태끼리 맞추는 게 같은 상태끼리다
- 세 자리(X 200 Y 0 / X 240 Y ±60)의 1mm 차는 종이 시험의 잡음으로 보고 한 값으로 통일했다 — 근거는 CHECKLIST 7절. 종이 시험 분해능은 ±1mm 쯤
- 먼저 닿는 곳은 **집게 양 끝단이 동시에** — 공구 축이 수직이었다
- 측정 전에 **그리퍼 장착부가 헐거워 연 상태에서 2mm 처져** 있었다. 조인 뒤 잰 값이다
- 홈 `?` 은 `198.670, 0.000, 230.720` 으로 정확하다 — 식에 쓰는 230.72 그대로
- **예상 범위(0.63~0.70) 안이다.** Mirobot 100mm 가 Panda 151mm

---


<a name="doc-table-alignment--5-가로--장면이-맞춘다"></a>

### 5. 가로 — 장면이 맞춘다

블록을 실물 작업대에서 Mirobot 이 닿는 곳에 놓고, 시뮬 장면은 그 자리를 거꾸로 옮겨 만든다 ([CHECKLIST.md](#doc-checklist) 4-3 D).

```
시뮬 탁상 위치 = Panda 시작 xy + (Mirobot 위치 − 홈 xy) / s
```

s 0.663 (10/5 실측) 이면

| Mirobot 플랜지 | 시뮬 탁상 (x, y) m |
|---|---|
| X 150, Y 0 | (−0.282, 0.000) |
| X 260, Y 0 | (−0.116, 0.000) |
| X 200, Y +100 | (−0.206, +0.151) |
| X 200, Y −100 | (−0.206, −0.151) |

**블록 자리는 작업대 높이에서 닿아야 한다** — `Zt` 를 잰 세 자리(X 200 Y 0, X 240 Y ±60)는 작업대 높이에서 **닿았다** (10/5).
**안쪽은 아직 모른다** — 어깨(J2) 내측 한계가 플랜지 X 128~139mm 인 건 **Z 165~231 에서만** 쟀다(10/5). 블록 자리의 안쪽 끝 X 150 이
**작업대 높이(플랜지 Z 70 근처)** 에서도 닿는지는 확인해야 한다 (6절)

---


<a name="doc-table-alignment--6-로봇-노트북에서-잴-것"></a>

### 6. 로봇 노트북에서 잴 것

- [x] **홈의 `?`** — 호밍 직후 한 줄. 식에 쓰는 홈 플랜지 Z 230.72(9/13)가 그대로인지
  → **그대로다 (10/5)** — `Angle 0 ×7, Cartesian 198.670, 0.000, 230.720`. `G0` 로 같은 좌표를 보내면 230.449 — 0.27mm 는 IK 로 풀 때만 생긴다
- [ ] **`Zt`** — 공구 축 수직(`A0 B0 C0`), 집게를 연 채, 세 자리 (X 200 Y 0 / X 240 Y +60 / X 240 Y −60).
  각 자리 위 안전한 높이에서 Z 를 5mm 씩, 가까워지면 1mm 씩 내린다. **집게 끝과 작업대 사이에 종이 한 장**을 끼워 두고
  종이가 안 빠지는 첫 높이에서 `?` 를 읽는다. **Mirobot 은 힘을 못 느껴 작업대를 누르면 스텝을 잃는다** — 닿기 전에 멈춘다.
  집게에서 가장 먼저 닿는 부분도 적는다. ±1mm
  → **쟀다 (10/5) — 연 상태 55.715mm**, 세 자리 공통으로 통일. 집게 양 끝단이 동시에 닿는다. 4절 실측 표
- [x] (있으면) 같은 첫 자리에서 집게를 닫은 채 한 번 더 — Mirobot 집게는 닫을 때 손가락 끝 높이가 바뀌는지
  → **바뀐다 (10/5) — 닫은 상태 60.713mm, 끝단이 5.0mm 더 내려온다.** 조가 평행 이동이 아니라 회전식이다. Panda 와 다르다
- [ ] **작업대 높이에서 안쪽 한계** (10/5 새로) — 블록 자리의 안쪽 끝 X 150~170 에서, 작업대 바로 위(플랜지 Z 70~80)까지 내려가는지.
  J2 내측 한계는 Z 165~231 에서만 쟀다
  →
- `L` 캘리퍼스 재측정은 그대로 하되 **세로 정렬을 막지 않는다** (4절)

---


<a name="doc-table-alignment--7-의견--정렬-오차를-얼마나-봐도-되나"></a>

### 7. 의견 — 정렬 오차를 얼마나 봐도 되나

- **위아래가 비대칭이다** — 첫 과제는 손 뻗기만이라 낮으면 작업대·블록과 부딪히고, 높으면 손해가 없다.
  그래서 ±가 아니라 **"아래로 0, 위로 +10~20mm"** 로 보고, 위로 여유를 조금 얹는 쪽을 권한다
- **아래 여유가 작다** — 세로 움직임은 배율만큼 줄어서, LIBERO 정책이 그릇을 집으러 닿는 점 4mm 위까지 오던 동작이 Mirobot 에서는
  **2.5~2.8mm 위**가 된다. **`Zt` 는 ±1mm 로 재야 한다.** 다만 우리 첫 과제(손 뻗기)를 fine-tuning 하면 그만큼 내려오지 않을 수 있다
- **실측 뒤 — 세로 하한은 플랜지 Z 66~71mm 다 (10/5)** — 집게를 닫은 상태의 `Zt` 60.713mm 에 여유 5~10mm. 닫으면 끝단이 5mm 더 내려오는데
  Panda 는 연·닫은 높이가 같아서, **닫은 상태에서는 정렬이 Mirobot 쪽으로 5mm 불리하다.** 배율 0.663 으로 LIBERO 정책의 최저 동작을 옮기면
  연 상태로는 닿는 점 위 **2.65mm** 지만 닫은 상태로는 **2.35mm 아래**다. 종이 시험의 분해능도 ±1mm 라
  **문서의 기준만으로는 못 지킨다 — 번역기나 `run_gcode` 가 Z 하한 아래 줄을 막아야 한다** (10절)
- **나중에 집기로 가면** 블록 반높이 안쪽이라 ±5mm 정도
- **Z 만 다른 배율은 최후 수단** — 세 축 같은 배율을 풀면 접근 각도가 찌그러진다. 새 방식에서는 배율이 세로로 정해지고 가로는 장면이
  맞추므로 필요해질 일이 거의 없다

---


<a name="doc-table-alignment--8-버린-것--배율별-mirobot-시작-자세-105-오전오후"></a>

### 8. 버린 것 — 배율별 Mirobot 시작 자세 (10/5 오전~오후)

짝 X 를 배율마다 "수평 280mm 안 가장 바깥" 으로 두고 Mirobot 시작 자세를 실물에서 하나씩 시험하려던 표다. 위 1절의 이유로 쓰지 않는다.
기록으로만 남긴다 (`Zt` = 닿는 점 플랜지 Z, 세로는 닿는 점끼리).

| 배율 | 짝 X | 시작 자세 G0 (플랜지) |
|---|---|---|
| 0.30 | 176 | `G0 X179.07 Y-0.03 Z(Zt+79.43) A0.03 B3.20 C-0.10` |
| 0.35 | 157 | `G0 X160.07 Y-0.03 Z(Zt+92.68) A0.03 B3.20 C-0.10` |
| 0.40 | 136 | `G0 X139.07 Y-0.03 Z(Zt+105.93) A0.03 B3.20 C-0.10` |
| 0.44 | 120 | `G0 X123.07 Y-0.03 Z(Zt+116.53) A0.03 B3.20 C-0.10` |

---


<a name="doc-table-alignment--9-참고--libero-spatial-정책-값-105"></a>

### 9. 참고 — LIBERO-Spatial 정책 값 (10/5)

10/1 에 돌린 10 에피소드. 전부 파지점 · 월드 m. 배율을 정하는 데는 이제 안 쓰지만 세로 여유(7절)의 근거다.

| | 값 | 출처 |
|---|---|---|
| (a) 시작 파지점 z | 평균 1.1753 · 최소 1.1579(태스크 7) · 최대 1.1850(태스크 2), 폭 27.1mm | 시뮬에서 새로 잼 (init state 0 + 대기 10스텝) |
| (b) 탁상 윗면 z | 10개 모두 0.9000 | 시뮬에서 새로 잼 |
| (c) 가장 낮은 파지점 | 탁상 위 +13.2 ~ +51.1mm | 10/1 번역기 재현 기록 |
| (d) 집게를 닫는 순간 파지점 | 탁상에 놓인 그릇 +13~46mm, 라메킨 위 +68mm, 서랍 안 +195mm, 캐비닛 위 +260mm | 〃 |

| 태스크 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| (a) 시작 z (m) | 1.1742 | 1.1847 | 1.1850 | 1.1740 | 1.1729 | 1.1672 | 1.1801 | 1.1579 | 1.1785 | 1.1782 |
| (c) 최저 (탁상 위 mm) | +30.1 | +13.2 | +18.1 | +34.4 | +51.1 | +41.7 | +14.5 | +40.4 | +16.4 | +35.5 |
| (d) 닫는 순간 (탁상 위 mm) | +33.4 | +13.2 | +29.0 | +40.3 | +194.6 | +68.1 | +14.6 | +45.7 | +36.8 | +260.1 |

- (d) 맞춰야 할 면은 과제마다 다르다 — 물체가 서랍 안·캐비닛 위면 탁상이 아니다
- (c)(d) 는 eval 화면 출력(소수 셋째 자리 반올림)으로 재현한 기록이다. 태스크 1 은 재현이 안 돼 실제 정책과 다를 수 있다

---


<a name="doc-table-alignment--10-남은-것"></a>

### 10. 남은 것

- [x] **`Zt` 를 받아 배율을 정한다** (4절 표)
  → **s = 0.663 (10/5)** — 연 상태 `Zt` 55.715mm
- [x] **코드 — Z 하한** — 번역기와 `run_gcode` 에 플랜지 Z 하한(66~71mm)을 넣는다. 지금 `run_gcode` 경고는 수평 280mm 와 각도 30° 뿐이고
  Z 는 안 본다. `--dry-run` 에서 경고로, 실제 보낼 때는 그 줄을 막는다
  → **넣었다 (10/5) — 66 아래는 막고, 66~71 은 경고.** `run_gcode` 는 **보내기 전에 파일 전체를 보고** 66 아래 줄이 하나라도 있으면
  아무것도 보내지 않는다 (`--stream` 은 버퍼에 든 이동을 취소할 수 없어서 줄마다 멈추는 식으로는 못 막는다). `--dry-run` 은 줄만 보여준다.
  여섯 축이 다 없는 `G0 Z50` 같은 줄도 본다. Zt 측정처럼 일부러 내려가는 파일은 `--z-floor 40` 처럼 낮춰서 보낸다.
  번역기는 **경고만 하고 값은 그대로** 둔다 — 잘라 쓰면 정책 동작과 Mirobot 동작이 몰래 달라진다. 테스트 `tests/test_run_gcode.py`
  - **LIBERO-Spatial 정책 10개를 0.663 으로 옮겨 보니 4개가 하한 아래다** (태스크 1 · 2 · 6 · 8, Z 최저 48.7 · 53.6 · 52.1 · 56.5mm), 2개는 경고 구간(68.2 · 68.7). 정책이 작업대를 누르는
    것만이 아니다 — **번역기가 에피소드마다 그 장면의 시작 자세를 짝으로 써서**, 시작 파지점 z 가 명목 1.17328 보다 −15.8~+11.7mm
    다르고, 높게 시작한 만큼 Mirobot 은 0.663 배로 더 내려간다 (+11.7mm → 7.8mm). 아래 "정해진 시작 자세" 가 필요한 근거다.
    시작을 고정해도 이 정책은 그릇을 집으러 닿는 점 4~9mm 위까지 내려가므로 플랜지 58.4~61.6mm — 하한 아래다. 손 뻗기만 하는
    첫 과제와는 상관없지만, **집기를 하면 블록 높이가 하한을 정한다** (끝단이 작업대 위 5~10mm 보다 아래로 못 간다)
- [ ] **코드 — 번역기가 시뮬 Panda 를 정해진 시작 자세로 세운다.** 빈 탁상 장면(3절과 같은 장면)으로 옮기는 일과 같이 한다.
  지금 번역기는 LIBERO 과제 장면에서 그 장면의 시작 자세를 쓴다 ([CHECKLIST.md](#doc-checklist) 2-4) — 그 시작 높이가 에피소드마다
  −15.8~+11.7mm 달라 세로가 그만큼 어긋난다 (위 Z 하한 항목)
  →
- [ ] **코드 — `common/workspace.py`** — 짝은 `home` 그대로, 배율만 `Zt` 로 정한 값 (**0.663**). 그전까지는 `--scale 0.663` 으로 쓴다. `MAPPINGS["candidate"]`(X 120 · 0.44)는 쓰지 않는다.
  세로를 닿는 점 기준으로 따로 받을지는 — Panda 시작을 고정하면 시작 기준과 닿는 점 기준이 상수만큼 차이 나서 같은 결과다. 따로 둘 필요가 없을 수 있다
  →
- [ ] **장면(CHECKLIST 4-3)** — 블록 자리를 5절 식으로 옮겨 BDDL Region 으로. 실물 블록 크기가 정해지면 시뮬 블록은 실물 ÷ s
  →
- [ ] **PIPELINE 4-4 · CHECKLIST 와 합치기** — 로봇 노트북 쪽 문서 수정과 합칠 때 함께 정리한다
  →

---


<a name="doc-table-alignment--관련-문서"></a>

### 관련 문서

- [PIPELINE.md](#doc-pipeline) 4-1 · 4-4 — LIBERO 정책을 옮겼을 때의 넘침, 10/1 의 짝·배율 후보
- [CHECKLIST.md](#doc-checklist) 4-3 — ② 구체화 (D 배치 영역, E 높이), 7절 — 로봇 노트북 할 일
- [NewTaskBDDL.md](#doc-newtaskbddl) 5장 — "책상과 Panda 만" 장면
- `tools/panda_touch_table.py` — Panda 닿는 점 측정 · `common/workspace.py` — 좌표 변환

---

<a name="doc-custom-task-validation-readme"></a>

## Custom Task 실행 파일


5장의 Panda 초기 장면과 6–9장의 검증에 사용한 코드와 BDDL이다. 실행 원본은 `../LIBERO/`에 있다. 각 Task에는 필요한 물체·Fixture만 남겼다.


<a name="doc-custom-task-validation-readme--vscode-powershell에서-실행"></a>

### VSCode PowerShell에서 실행

새 터미널에서 아래 경로를 설정한다. 설치된 `libero` 환경이 없다면 [본문 3–4장](#doc-newtaskbddl)의 설치 과정을 먼저 진행한다.

```powershell
$projectRoot = Join-Path $env:USERPROFILE 'Desktop\PML\urop\mirobot-vla'
$liberoRoot = Join-Path $projectRoot 'docs\W5\LIBERO'
$taskBundle = Join-Path $projectRoot 'docs\W5\custom_task_validation'
$liberoPython = Join-Path $env:USERPROFILE 'anaconda3\envs\libero\python.exe'
$liberoEnvironment = Split-Path -Parent $liberoPython
$env:PATH = "$liberoEnvironment;$liberoEnvironment\Library\bin;$liberoEnvironment\Scripts;$env:PATH"
if (-not (Test-Path -LiteralPath "$liberoRoot\setup.py")) {
    git clone https://github.com/Lifelong-Robot-Learning/LIBERO.git $liberoRoot
    if ($LASTEXITCODE -ne 0) { throw 'LIBERO clone failed' }
    git -C $liberoRoot checkout 8f1084e3132a39270c3a13ebe37270a43ece2a01
    if ($LASTEXITCODE -ne 0) { throw 'LIBERO checkout failed' }
}
if (-not (Test-Path -LiteralPath "$liberoRoot\check_libero_setup.py")) {
    New-Item -ItemType Directory -Path "$liberoRoot\custom_tasks" -Force | Out-Null
    Copy-Item "$taskBundle\*.py" "$liberoRoot\" -Force
    Copy-Item "$taskBundle\requirements-windows-validation.txt" "$liberoRoot\" -Force
    Copy-Item "$taskBundle\custom_tasks\*.bddl" "$liberoRoot\custom_tasks\" -Force
    Copy-Item "$taskBundle\libero\libero\*" "$liberoRoot\libero\libero\" -Recurse -Force
}
Set-Location -LiteralPath $liberoRoot
$env:MUJOCO_GL = 'wgl'
$env:NUMBA_DISABLE_JIT = '1'
& $liberoPython .\check_libero_setup.py
if ($LASTEXITCODE -ne 0) { throw 'Resolve the setup error before running a task' }
```

각 실행은 위 준비가 끝난 같은 터미널에서 진행한다.

```powershell
& $liberoPython .\test_panda_initial_pose.py
& $liberoPython .\test_libero_tabletop.py
& $liberoPython .\test_custom_bddl.py --headless --steps 60 --size 512 --seed 0 --record --predicate-test
& $liberoPython .\test_panda_drawer_info.py
& $liberoPython .\test_panda_drawer_action.py --headless --size 512 --seed 0
& $liberoPython .\test_milk_source_scene.py
& $liberoPython .\test_custom_task_variants.py --task both --seed 0 --size 512
& $liberoPython .\test_extended_custom_tasks.py --case all --seed 0 --size 512
& $liberoPython .\test_custom_predicate_conditions.py
& $liberoPython .\test_tabletop_configuration.py
```

`test_milk_source_scene.py`는 우유 모델을 사용하는 공식 Tabletop 장면의 초기 상태를 렌더링한다. `test_tabletop_configuration.py`는 작업대 크기 변경과 초기화까지만 검사한다. C–F 실행 파일은 Object·Fixture·Predicate·Problem 모듈을 import해 등록한다.


<a name="doc-custom-task-validation-readme--사진과-영상-반영"></a>

### 사진과 영상 반영

현재 PC에서 확인한 FFmpeg를 지정해 결과를 반영한다.

```powershell
$liberoFFmpeg = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe'
if (-not (Test-Path -LiteralPath $liberoFFmpeg)) { throw 'Set liberoFFmpeg to the installed ffmpeg.exe path' }
& $liberoPython .\export_custom_task_media.py --chapter both --ffmpeg $liberoFFmpeg
```

내보내기는 초기 상태와 실제 Panda 동작의 Goal·파지·해제·유지 검사를 통과한 결과에 적용한다. `--chapter 8`이나 `--chapter 9`로 해당 장의 결과만 선택할 수 있다. `reference_code`는 공식 코드와 MIT 라이선스의 참고 사본이며, 복원할 확장 코드와 별도로 보관한다.
