# W6 RGB 블록 집기와 Panda·Mirobot 재생

[주차별 문서](../README.md#주차별-문서), [프로젝트 요약](../PROJECT_SUMMARY.md)

색 블록에 손을 뻗고 집는 Panda 시연을 만들고, Mirobot에서 동작을 재생했다.

## 목차

- [W6 작업 목록](#doc-checklist)
- [W6 분업 Panda 쪽과 Mirobot 쪽](#doc-division)
- [W6 Mirobot pick up 9자리 시뮬 영상과 실물 확인](#doc-mirobot-pickup)
- [W6 Panda 동작 재생과 Mirobot 좌표 변환](#doc-panda-replay)
- [손 좌표 견본 Panda 쪽 → Mirobot 쪽](#doc-poses-readme)
- [Panda Pick up 구현 기록](#doc-rgb-blocks-pickup)
- [RGB 정육면체 시뮬레이터](#doc-rgb-blocks-readme)

---

<a name="doc-checklist"></a>

## W6 작업 목록


> **절차** · 확인 2026-10-07 · **갱신 2026-10-11** · 기준 10/5 action plan, `dd9c28c`
> Mirobot을 촬영할 카메라가 아직 도착하지 않았다. 그래서 이번 주는 **Panda(시뮬레이션) 정보만으로 할 수 있는 일**로 범위를 정했다.
> `→` 뒤 빈칸은 **미리 채우지 않는다**.

계획 원문: [../meetings/2026-10-05.md](../meetings/2026-10-05.md).
W5에서 넘어온 것: [../W5/CHECKLIST.md](../W5/README.md#doc-checklist) 4-3절(색 블록 장면), 9절(다음 action plan).
pick up 구현의 결정과 결과: [rgb_blocks/PICKUP.md](#doc-rgb-blocks-pickup).
**분업(10/8)과 넘겨주는 파일 형식: [DIVISION.md](#doc-division)** — Panda 쪽 / Mirobot 쪽 할 일은 거기서 관리한다.


<a name="doc-checklist--0-이번-주-목표"></a>

### 0. 이번 주 목표

**시뮬레이션에서 잘 되는 pick up을 Mirobot 명령으로 바꿔 보냈을 때도 같은 동작이 나오는지 확인한다.**
10/5 파이프라인의 마지막 칸인 "실제 로봇 명령"까지 Panda 정보만으로 잇는다.
시뮬레이션 Panda가 pick up을 수행하고, 그 결과를 좌표·자세 → Mirobot 좌표 → G-code(`--dry-run`) → 실물 순서로 넘긴다.

**10/8 팀 결정 — 이번 주 우선순위: 지금의 pick up을 Mirobot으로 옮겨 실제 경향성을 확인한다.**
pick up이 단조롭다는 점(그리퍼 방향 고정, 블록 회전 0°, 가까운 블록 미대응)은 알고 있지만, 다양화는 그다음으로 미룬다.
"경향성"은 Mirobot이 지시한 색 블록 쪽으로 가서, 내려가고, 집고, 드는 흐름이 시뮬과 같은지를 눈으로 보는 것이다(정밀 측정보다 흐름 우선).

**실물 확인은 세 단계로 나눈다 (10/7 정함).** 카메라가 없으므로 W5 9-③처럼 종이 표시와 자로 확인한다.

| 단계 | 확인 | 필요한 것 |
| --- | --- | --- |
| 1 | 손끝이 블록 자리 위로 정확히 가는가 (mm) | 좌표 변환, 배율 0.663 |
| 2 | 작업대에 부딪히지 않고 잡을 높이까지 내려가는가 | Z 하한 66~71 mm |
| 3 | 실제로 집어 드는가 | **그리퍼 명령**(번역기에 없음), 실물 블록 크기 |

1·2단계는 W5 4-3에서 정한 "손 뻗기"와 같은 범위다. 손 뻗기로 좌표 변환을 먼저 확인하고, 그다음 그리퍼를 더해 pick up으로 넘어간다.

**지금은 로봇을 조작할 수 없다 (10/7).** 실물 블록도 아직 없다. 그래서 로봇 없이 할 수 있는 일을 먼저 한다.
서버에서는 dry-run과 역변환 검산으로 변환을 확인한다(4절). dry-run은 필요조건이다.
Z 하한 아래 줄이 있으면 실물 실행도 파일 전체를 보내지 않는다. 다만 soft limit 거부와 실제 손끝 오차는 실물에서만 보인다.


<a name="doc-checklist--지금-상태-107"></a>

#### 지금 상태 (10/7)

| 파이프라인 단계 | 상태 | 어디 |
| --- | --- | --- |
| MuJoCo Object XML | 완료 (동료) | [rgb_blocks/objects.py](rgb_blocks/objects.py), `assets/` |
| BDDL | 완료 (동료). 색상 task Goal을 `Up`으로 바꿨다 (10/6). **블록 자리를 Mirobot 범위로 옮겼다 (10/7)** | `rgb_blocks/tasks/*.bddl` |
| LIBERO Tabletop · Simulator 작동 | 완료 (동료) | `preview.py`, `browser_viewer.py` |
| **LIBERO / Panda Action 수행** | **완료 (10/6)** — red/green/blue × seed 0–4, 15/15 성공. 새 자리에서도 15/15 (10/7) | [rgb_blocks/pickup.py](rgb_blocks/pickup.py), PICKUP.md |
| 좌표·자세 획득 | **완료 (10/7)** — `pickup.py --log`가 매 step action·EEF·관절값을 JSONL로 남긴다 | 3절 |
| Mirobot 좌표계로 변환 | **손 뻗기 완료 (10/7)** — 번역기가 우리 장면에서 돌고, G-code 3개가 `--dry-run`을 경고 없이 통과했다. pick up은 Z 하한에 걸린다 | 4절 |
| 실제 로봇 명령 | 도구는 있다(`tools/run_gcode.py`). 카메라 없이도 할 수 있다 | 5절 |

**범위 밖 (카메라 도착 후)** — 6절
- 영상만으로 하는 pick up과 VLA 학습 데이터 수집
- D405 색·화각 보정을 이 장면에 적용 ([../W5/D405_LIBERO_CAMERA.md](../W5/README.md#doc-d405-libero-camera), 동료)


<a name="doc-checklist--1-순서"></a>

### 1. 순서

```
2. 먼저 맞출 것 — W5 결정과 10/5 action plan이 다른 점
        ▼
3. 좌표·자세 획득 ── pickup.py가 기록을 남기게 한다
        ▼
4. Mirobot 변환 ──── 번역기를 우리 장면에 연결 → G-code → run_gcode --dry-run
        ▼
5. 실물 ─────────── 로봇 노트북에서 종이 표시와 자로 확인 (카메라 불필요)
```


<a name="doc-checklist--2-먼저-맞출-것--w5-결정과-105-action-plan이-다른-점"></a>

### 2. 먼저 맞출 것 — W5 결정과 10/5 action plan이 다른 점

W5 CHECKLIST 4-3절은 10/5 커밋 `209ed24`로, 10/5 action plan보다 먼저 또는 같은 날 정해졌다.
두 문서가 서로 다르게 말하는 곳이 있다. 3–5절을 진행하기 전에 정한다.

| | W5 CHECKLIST (10/5) | 10/5 action plan · W6 구현 |
| --- | --- | --- |
| 과제 | **손 뻗기만** — "빨간 블록으로 움직여". 그리퍼 문제(proprio 2칸 vs 1칸, `L`)를 피하려고 정함 | **Pick up** — 집어 들기. 구현 완료 |
| 성공 판정 | 손끝–대상 수평 거리 ≤ 몇 cm인 새 predicate (4-3 G) | `Up`(z ≥ 1.0 m) + `_check_grasp` + 다른 블록 `On` 유지 |
| 블록 배치 | Mirobot이 닿는 곳에서 거꾸로 계산 → 탁상 **x −0.282~−0.116, y ±0.151 m** (4-3 D, [TABLE_ALIGNMENT.md](../W5/README.md#doc-table-alignment) 5절) | 현재 region x −0.25~0.05. red y −0.37~−0.17, green y −0.10~0.10, blue y 0.17~0.37 → **red·blue는 범위 밖, green은 x 일부만 겹친다** |
| 블록 크기 | 실물 크기 ÷ s (s = 0.663) | 40 mm. 실물 블록 크기는 아직 미정 |
| LIBERO 환경 용도 | **(a) 실물 배치 기준**. 카메라 색·화각 보정은 지금 하지 않는다. (b) 시뮬 데이터 · (c) 시뮬 평가 의도가 있었는지 교수님께 여쭐 예정 (W5 8절) | 시뮬+실제 데이터를 섞어 학습한다는 이해 (10/7 대화). 근거는 동료의 D405 보정 작업 |

- [ ] **과제** — pick up인가, 손 뻗기인가. 10/5 action plan이 W5 4-3을 대체한 것인지 확인한다
  → **둘 다 단계로 간다 (10/7).** 실물은 손 뻗기(0장 1·2단계)로 좌표 변환을 먼저 확인하고, 그리퍼를 더해 pick up(3단계)으로 간다.
  시뮬 pick up은 그대로 둔다. 10/5 action plan이 W5 4-3을 대체했는지는 미팅에서 확인한다 (8절)
- [ ] **LIBERO 환경 용도** — (a)/(b)/(c) 중 무엇인가. W5 8절 질문의 답을 받았는지 확인한다
  →
- [ ] **블록 region을 Mirobot 범위(4-3 D)로 옮길지** — 옮기면 BDDL 4개를 고치고 pick up을 다시 검증한다.
  W5 9절이 제안한 블록 자리는 Mirobot X200 Y0, X240 Y±60이다. 시뮬 좌표로는 약 (−0.206, 0), (−0.146, ±0.090) m다.
  이 시뮬 좌표는 TABLE_ALIGNMENT 5절 표에서 선형으로 계산한 값이며, 아직 검산하지 않았다
  → **옮겼다 (10/7).** `common/workspace.py`의 `mirobot_to_libero_xyz_m`로 다시 계산했고, 선형 근사와 같았다.
  짝은 Panda 시작 파지점 (−0.2085, 0) ↔ Mirobot 홈 파지점이고, s = 0.663이다.

  | 색 | Mirobot 파지점 (mm) | 시뮬 중심 (m) | BDDL `:ranges` |
  | --- | --- | --- | --- |
  | red | X240 Y−60 | (−0.1462, −0.0905) | (−0.1762 −0.1205 −0.1162 −0.0605) |
  | green | X200 Y0 | (−0.2065, 0.0000) | (−0.2365 −0.0300 −0.1765 0.0300) |
  | blue | X240 Y+60 | (−0.1462, +0.0905) | (−0.1762 0.0605 −0.1162 0.1205) |

  - LIBERO는 영역에서 블록 반경(40 mm 블록이면 28.3 mm)을 뺀 범위에 블록을 놓는다.
    그래서 반폭을 30 mm로 잡으면 seed마다 축별로 ±1.7 mm 안에 놓여 사실상 고정이다(Mirobot 기준 약 ±1.1 mm).
    seed 0–2에서 놓인 위치가 1 mm 단위 출력으로 목표와 1–2 mm 안에 있음을 확인했다
  - 같은 영역을 BDDL 4개(`tabletop.bddl`, `tasks/*.bddl`)에 똑같이 적었다
  - 블록 사이 간격이 0.109 m로 좁아져서 블록 크기 상한을 120 mm에서 **60 mm**로 내렸다 (`preview.py`)
  - 재검증: `test_rgb_blocks` scene/red/green/blue 통과, `pickup.py` 15/15 (모두 146 step, 들어 올린 높이 0.146–0.147 m), 뷰어 테스트 47 OK
  - 대가: 위치 다양성이 없어진다. 시뮬 데이터 수집(6절)에서 다양한 위치가 필요해지면 그때 영역을 넓힌다
  - **무작위 배치로 넓혔다 (10/7, 사용자 결정 A)** — 세 점 주변 **Mirobot ±10 mm**(시뮬 ±15.1 mm), 영역 반폭 0.0434 m.
    ±20 mm는 red와 green이 겹칠 수 있어서 안 된다. 실물 블록 26.5 mm 기준으로 √2 × 26.5 = 37.5 mm 간격이 필요한데, ±20 mm면 20 mm까지, ±15 mm면 31.6 mm까지 가까워진다.
    ±10 mm면 최소 44.7 mm다. **실물 블록이 26.5 mm보다 크면 다시 계산한다.**
    pick up 세 색 × seed 0–19, **60/60 성공** (146–147 step). 블록은 중심에서 최대 15.0 mm까지 놓였다.
    모서리의 수평 거리는 최대 259.6 mm다. 모서리 도달은 실물에서 확인해야 한다(5절)
  - **세 블록이 Mirobot 작업 영역 전체를 공유하도록 넓혔다 (10/7, 사용자 결정 1)** — 위 ±10 mm 배치를 대신한다.
    블록이 너무 가깝게 모여 있다는 의견에 따라 바꿨다. W5 4-3 D의 Mirobot 파지점 X 150~260, Y ±100 mm를 시뮬로 옮기면
    블록 중심 x −0.2819~−0.1160, y ±0.1508 m다. BDDL에는 영역 `work_region` 하나를 두고, 블록 반경 0.0283 m만큼 넓힌
    `(-0.3102 -0.1791 -0.0877 0.1791)`을 쓴다. 세 블록 모두 `(On … main_table_work_region)`이다.
    **색 순서도 seed마다 무작위다.** 나중에 VLA 데이터로 쓸 때 위치만 외워 지시문을 무시하는 것을 막는다(계획서 1장 언어 준수율).
    - seed 0–199 배치: 중심 x −0.2813~−0.1161, y −0.1502~+0.1503. 좌우 색 순서 6가지 모두 나왔다(27~46번).
      블록 중심 간격은 최소 56.7 mm, 가장 가까운 쌍의 중앙값은 85.3 mm다. 200개 모두 Mirobot 작업 영역 안이다
    - pick up 세 색 × seed 0–19: **59/60**. 실패한 red seed 16은 들어 올렸지만 green을 11 mm 밀었다
      (y로 66 mm, 면 사이 26 mm, 손가락이 벌어지는 방향). 무작위 배치에서 자연히 나온 "가까운 블록" 사례다 (PICKUP.md 5.3)
    - 손 뻗기 세 색 × seed 0–9, 30개 G-code: dry-run 경고 0, 수평 최대 271.5 mm, 역변환 최대 0.013 mm
    - 영역 안쪽 끝(Mirobot X 150~170)이 작업대 높이에서 닿는지는 아직 실측하지 않았다(W5 TABLE_ALIGNMENT 6절). 실물 단계에서 모서리를 먼저 확인한다
    - `scenarios.py adjacent`는 옮길 자리에 세 번째 블록이 있으면 반대쪽에 놓는다. 양쪽 다 막히면 겹쳐 놓지 않고 그 episode를 실패로 알린다
- [ ] **실물 블록 크기** — 시뮬 크기 = 실물 ÷ 0.663
  →


<a name="doc-checklist--3-좌표자세-획득--panda-정보"></a>

### 3. 좌표·자세 획득 — Panda 정보

`pickup.py`가 지금은 단계별 EEF `xyz_m`와 `rxyz_deg`(scipy extrinsic xyz, 도)를 stdout에만 출력한다.
이 각도 규약은 Mirobot `RxRyRz`(extrinsic XYZ, 9/13)와 같다. EEF는 `grip_site`(파지점)이고, 변환기 기본값 `DEFAULT_POINT = "grip"`과 맞다.

- [ ] **무엇을 기록하나** — 번역기 입력에 맞추면 **매 step action**이 필요하다. 사람이 확인할 값으로는 단계별 keyframe을 쓴다
  → **매 step 기록 (10/7).** `pickup.py --log`가 `data/pickup/<시각>-<mode>-<task>-s<seed>.jsonl`을 남긴다.
  첫 줄 `meta`에는 bddl, register, seed, `settle 0`이 들어가고, step마다 `action`, `eef_pos`, `eef_quat_xyzw`,
  `eef_rxyz_deg`, `joint_pos`(7), `gripper_qpos`, `goal`이 들어간다. 마지막 줄은 `result`다. 단계별 keyframe은 지금처럼 stdout에 출력한다
- [ ] **관절값 추가** — Panda 7관절과 그리퍼. 10/5 회의 노트에 들어 있다.
  Mirobot은 6관절이라 관절값을 그대로 옮기지는 않고, 기록만 해 둔다
  → `joint_pos`로 기록한다 (10/7). 관측에는 꺼져 있어서 `sim.data.qpos`에서 읽는다
- [ ] **파일 저장 허락** — `data/`(git 제외)에 JSONL로 저장한다. rgb_blocks AGENTS.md는 요청 없이 결과 파일을 저장하지 않는 기준이다
  → **허락 (10/7).** `--log`를 줄 때만 저장한다. G-code는 기존 관례대로 `trajectories/`(git 포함)에 둔다


<a name="doc-checklist--4-mirobot-좌표-변환--w5-번역기-연결"></a>

### 4. Mirobot 좌표 변환 — W5 번역기 연결

W5에서 **action 번역**으로 정했다 (9/30).
번역기 `tools/action_to_gcode.py`는 action을 시뮬 Panda에 넣고, 나온 손 자세를 `common/workspace.py`로 Mirobot G0 절대 좌표로 바꾼다.
**10/8 두 단계로 나눴다** — `action_to_poses.py`(action → 손 좌표)와 `poses_to_gcode.py`(손 좌표 → G-code). `action_to_gcode.py`는 둘을 차례로 부른다([DIVISION.md](#doc-division) 2.1).
`pickup.py`의 action도 같은 OSC_POSE 7차원이다.

- [ ] **번역기를 우리 장면에서 돌게 하기** — 지금은 LIBERO suite 장면만 받는다(`--suite`, `--task-name`).
  W5 9-①은 "빈 탁상 + 고정 시작 자세"를 제안했다. RGB 블록 BDDL을 쓰는 방법을 정한다
  → **된다 (10/7).** `--bddl`, `--register 파일.py:함수`, `--seed`를 추가했고, 주지 않으면 기록 meta의 값을 쓴다. 기존 suite 사용법은 그대로다.
  초기 자세 노이즈는 LIBERO 기본값이 `None`이라 시작 자세가 같다.
  **재현 확인** — 번역기는 `cosmos-policy/.venv`(LIBERO site-packages)에서, pickup은 conda `libero`(W6 LIBERO)에서 돈다.
  그래도 step마다 손 위치 차이가 손 뻗기는 최대 1.2e-15 m, pick up은 1.2e-6 m였다. pick up의 Goal도 같은 step 105에서 처음 뜬다
- [ ] **기본 짝·배율을 홈 · 0.663으로** — W5 9-①. 지금 `common/workspace.py`는 `DEFAULT_MAPPING = "home"`, 배율 1.0 그대로다
  → 기본값은 바꾸지 않았다. 이번에는 `--scale 0.663`을 직접 줬다. 기본값 변경은 다른 도구에도 영향을 주므로 W5 9-① 항목으로 남긴다
- [x] **pick up G-code를 실물로 보낼 수 있게 (10/8)** — 팀 결정(0장)에 따라 pick up을 그대로 옮긴다.
  - **잡는 높이**: 블록 중심 +15 mm에서 잡는다(`pickup.py` `GRASP_ABOVE_CENTRE_M`). 중심에서 잡으면 플랜지 Z 63.5 mm로 하한 66 mm에 걸린다.
    시뮬 pick up 세 색 × seed 0–19 **60/60** (전날 실패한 red seed 16도 성공 — 손가락이 더 높은 곳에서 닫혀 옆 블록을 덜 건드린다)
  - **그리퍼**: Panda는 action[6]의 부호만 쓴다(robosuite `panda_gripper.py` `format_action`, step마다 0.01씩).
    Mirobot은 `M4 S<값>` 한 줄이 목표 개폐 위치다. 번역기 `--gripper`가 부호가 바뀌는 첫 step 앞에 `M4`를 넣는다.
    기본값은 W4·`robot/inverse_kinematics.py`의 열기 `M4 S40`, 닫기 `M4 S60` (W5 10/5 실측은 활짝 S30, 완전히 닫힘 S70).
    S60이 몇 mm인지, 닫히는 데 몇 초 걸리는지는 아직 재지 않았다. 닫기 뒤 같은 자리 G0 30줄(grasp 단계)이 기다림이 된다
  - **`run_gcode --stream` 거부**: `--stream`은 설정 줄을 먼저 몰아 보내서 이동 사이 `M4`의 순서가 바뀐다.
    이런 파일은 dry-run에서 경고하고 `--stream`이면 보내지 않는다(`stream_blocker`, 테스트 2개). **`--auto`로만 실행한다**
  - pick up 세 색 × seed 0–9, 30개 G-code (`--scale 0.663 --gripper`, scratchpad): Z 하한 아래 0, 수평 최대 271.8 mm, Z 최저 69.8 mm,
    `M4` 2줄씩(스텝 1 열기, grasp 시작 닫기), 재실행 Goal step 30/30 같음. 5개는 Z 71 mm 경고(66–71, 경고만)
  - 줄이 145개 안팎이라 `--auto`로는 오래 걸린다. `--every 5`면 그리퍼 줄을 남긴 채 약 30줄이다(아직 실물에서 안 해 봄)
- [ ] **그리퍼** — 번역기와 G-code는 위치·자세(G0)만 다루고 그리퍼 개폐 명령은 없다.
  pick up이면 필요하다(`common/servo.py` 확인). 손 뻗기로 정하면 필요 없다
  →
- [ ] **`run_gcode --dry-run`** — 도달 범위(수평 280 mm), 각도 30°, Z 하한(66 막기 · 71 경고) 경고가 있는지 확인한다
  → **손 뻗기 3개는 통과, pick up은 막힘 (10/7, seed 0)**

  | G-code (`trajectories/`) | 줄 | 수평 최대 | 각도 최대 | Z 최저 | 블록 위 정지 플랜지 | 목표와 차이 | dry-run |
  | --- | ---: | ---: | ---: | ---: | --- | ---: | --- |
  | `2026_10_07-w6-reach-red-s0.gcode` | 114 | 251.3 mm | 2.9° | 85.3 mm | X240.74 Y−60.39 Z85.55 | 0.84 mm | 경고 없음 |
  | `2026_10_07-w6-reach-green-s0.gcode` | 113 | 202.6 mm | 2.9° | 85.2 mm | X199.93 Y0.06 Z85.63 | 0.09 mm | 경고 없음 |
  | `2026_10_07-w6-reach-blue-s0.gcode` | 115 | 248.8 mm | 2.9° | 85.3 mm | X238.70 Y59.19 Z85.55 | 1.53 mm | 경고 없음 |
  | `2026_10_07-w6-pickup-red-s0.gcode` | 146 | 251.3 mm | 2.9° | **62.5 mm** | — | — | **Z 66 아래 32줄 → 보내지 않음** |

  - 손 뻗기는 블록 위에서 손끝이 작업대 위 30 mm에 오도록 멈춘다(플랜지 Z ≈ Zt 55.7 + 30). 목표와의 차이는 블록 배치(±1.1 mm)와 정지 오차를 합친 값이다
  - 마지막 줄은 홈 근처다(X 195~198, Z 228). 처음 몇 줄은 Panda 시작 기울기 3°를 바로잡는 동작이다(B 2.9° → 0)
  - **무작위 배치 변환 확인 (10/7)** — 손 뻗기 세 색 × seed 0–4, 15개 G-code (scratchpad, 저장소에 넣지 않음).
    번역기 경고 0, `run_gcode --dry-run` 경고 0/15, 수평 최대 260.2 mm, Z 최저 85.2 mm.
    **역변환 검산**: G-code를 LIBERO 파지점으로 되돌린 값과 원래 `eef_pos`의 차이가 Mirobot 기준 **최대 0.013 mm**였다(파일 소수 둘째 자리 반올림).
    변환과 역변환에 같은 값을 쓰므로 `F`와 `L`의 오차는 이 검산으로 잡히지 않는다(roundtrip_check와 같은 한계)
  - **pick up이 막히는 이유**: 블록 중심(작업대 위 20 mm)에서 잡으면 플랜지 Z = 55.7 + 0.663 × 11.8 ≈ 63.5 mm다.
    닫은 집게가 작업대에 닿는 높이(60.7 mm)에 여유를 둔 하한 66 mm보다 낮다. 3단계로 가려면 정해야 한다 — 잡는 높이를 블록 위쪽으로 /
    실물 블록 크기 / 이 파일만 `--z-floor` 낮추기(Zt 측정 때처럼)


<a name="doc-checklist--5-실물--로봇-노트북-카메라-불필요"></a>

### 5. 실물 — 로봇 노트북 (카메라 불필요)

W5 9-③: 블록 자리에 종이로 표시하고, 손끝의 위치·높이를 자로 잰다. 처음에는 `--auto`로 한 줄씩 실행한다.
보낼 파일은 4절 표의 손 뻗기 G-code 3개다. 로봇 노트북이 받으려면 push가 필요하다.
줄이 113~115개라 `--auto`로는 waypoint마다 멈춰 오래 걸린다. 줄 수를 줄이려면 번역기 `--every N`을 쓴다(10/11부터 `--every 5`, pick up 31–34줄).

- [ ] 작업대 높이에서 안쪽 한계(X 150~170) 확인 (W5 9절)
  →
- [ ] G-code 실행과 손끝 오차 측정
  → 10/11 seed 2 red 손 뻗기·pick up을 실물로 돌렸다. 시뮬과 같은 모양이고 20 mm 블록을 집어 든다.
  이후는 pick up만 9자리에서 확인한다(손 뻗기는 건너뜀). 자리별 파일·영상·결과는 [MIROBOT_PICKUP.md](#doc-mirobot-pickup), 진행은 [DIVISION.md](#doc-division) 5장 7번
  → **집게가 플랜지 축에서 앞으로 15 mm 비켜 있었다 (10/11)** — 변환의 공구 오프셋을 벡터 (15, 0, −55) mm 로 고쳤다. G-code 는 1 mm 안으로 그대로,
  블록 자리(종이 표시)가 X +15 mm 로 바뀐다. 고친 뒤 seed 2 세 자리 모두 집어 들었고, blue 만 받침대 쪽으로 약 5 mm 치우친다 — DIVISION 5장 1·7번


<a name="doc-checklist--6-카메라-도착-후--이번-주-범위-밖"></a>

### 6. 카메라 도착 후 — 이번 주 범위 밖

- [ ] D405 색·화각·해상도 보정을 RGB 블록 장면에 적용 (동료 [D405_LIBERO_CAMERA.md](../W5/README.md#doc-d405-libero-camera)). 지금 장면은 LIBERO 기본 `agentview` 512×512다
- [ ] 영상만으로 색과 좌표를 판단하는 pick up — 지금은 정답 좌표와 대상 이름을 쓴다 (PICKUP.md 7장)
- [ ] VLA 학습 데이터 — episode마다 영상·지시문·action·proprio. 계획서 6장 로깅 스키마와 같은 형식으로
- [ ] pick up이 확인하지 않은 범위 — region 밖, 블록 회전(yaw), 가까운 배치 (PICKUP.md 8장)
  → 가까운 배치는 `--scenario`로 재현했다 (10/7). 그리퍼 방향 고정이라 실패한다. 그리퍼를 돌려 잡는 것은 아직이다 (PICKUP.md 5.3)


<a name="doc-checklist--7-끝난-것"></a>

### 7. 끝난 것

- [x] **Panda pick up과 `Up` Goal** (10/6) — 15/15 성공, 브라우저 `--pickup`으로 세 색 화면 확인, `dd9c28c` push
- [x] **동료 README 문장 정정** — "로컬 Goal은 배치 확인용"을 "색상 task goal False가 정상"으로 고쳤다 (10/6, 같은 커밋)
- [x] **블록 자리를 Mirobot 범위로** (10/7) — 2절. 새 자리에서 pick up 15/15
- [x] **좌표·자세 기록과 번역기 연결** (10/7) — 3·4절. 손 뻗기 G-code 3개 dry-run 통과
- [x] **브라우저 조작판** (10/7) — seed 선택, 일시정지, 한 step 이동, 되돌리기, 자동 진행. 10/6부터 상태 문구가 멈춰 있던 페이지 오류도 고쳤다
- [x] **가까운 배치 시나리오** (10/7) — `--scenario adjacent|sandwich`, 지금 pick up은 실패 (PICKUP.md 5.3)


<a name="doc-checklist--8-다음-미팅에-가져갈-질문"></a>

### 8. 다음 미팅에 가져갈 질문

- [ ] 첫 과제는 pick up인가, 손 뻗기인가 (2절)
- [ ] LIBERO 환경 용도 — 배치 기준 / 시뮬 데이터(실제 데이터와 혼합) / 시뮬 평가 (2절, W5 8절)


<a name="doc-checklist--관련-문서"></a>

### 관련 문서

- [../meetings/2026-10-05.md](../meetings/2026-10-05.md) — 이번 주 action plan과 파이프라인
- [rgb_blocks/PICKUP.md](#doc-rgb-blocks-pickup) — pick up 결정·구현·결과
- [rgb_blocks/README.md](#doc-rgb-blocks-readme) — RGB 블록 장면 실행법
- [../W5/CHECKLIST.md](../W5/README.md#doc-checklist) — 4-3 색 블록 장면 결정, 8 미팅 질문, 9 다음 action plan
- [DIVISION.md](#doc-division) — 10/8 분업, 손 좌표 JSONL 형식, 각 쪽 할 일
- [../W5/PIPELINE.md](../W5/README.md#doc-pipeline) — 번역기 `action_to_gcode.py` 기록
- [../W5/TABLE_ALIGNMENT.md](../W5/README.md#doc-table-alignment) — 좌표 맞추기, 배율 0.663, 블록 자리 계산
- [../W5/D405_LIBERO_CAMERA.md](../W5/README.md#doc-d405-libero-camera) — D405와 LIBERO 영상 보정 (동료)
- [../plan/UROP_프로젝트_계획.md](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md) — 6장 스크립트 궤적 생성, 로깅 스키마, 액션 표현

---

<a name="doc-division"></a>

## W6 분업 Panda 쪽과 Mirobot 쪽


> **절차** · 확인 2026-10-08 · **갱신 2026-10-11** · 기준 `b8a6ea2`(번역기 분리 + 견본 18개)
> 10/8 팀 결정: 이번 주는 지금의 간단한 pick up을 그대로 Mirobot으로 옮겨 실제 경향성을 확인한다([CHECKLIST.md](#doc-checklist) 0장).
> 일을 **Panda 쪽**(시뮬 Panda의 손 좌표를 남김)과 **Mirobot 쪽**(손 좌표를 Mirobot 명령으로 바꾸고 실물에서 확인)으로 나눈다.
> 두 쪽은 **손 좌표 JSONL**(3장) 하나로 만난다. `→` 뒤 빈칸은 미리 채우지 않는다.
> 이 문서는 **역할로만** 쓴다. 누가 어느 쪽을 맡는지는 적지 않는다.
> 처음 읽는다면 **1장**(두 작업이 무엇인지)부터 읽는다. 4·5장은 할 일 목록이다.


<a name="doc-division--1-두-작업은-무엇을-하나"></a>

### 1. 두 작업은 무엇을 하나


<a name="doc-division--11-먼저-알아-둘-것--panda의-명령은-좌표가-아니다"></a>

#### 1.1 먼저 알아 둘 것 — Panda의 명령은 좌표가 아니다

시뮬레이션 Panda는 매 step 7개 숫자(action)를 받는다(OSC_POSE).
`[0:3]`은 "손을 이만큼 움직여라", `[3:6]`은 "이만큼 돌려라", `[6]`은 그리퍼(−1 열기, +1 닫기)다.
**변화량 명령**이라서, 같은 숫자를 넣어도 실제로 얼마나 가는지는 컨트롤러와 물리 시뮬레이션이 정한다.
그래서 action만 보고는 손이 어디 있는지 알 수 없고, **시뮬에서 실제로 돌려 봐야 손 좌표**(world 기준 x, y, z와 자세)가 나온다.

Mirobot은 반대로 `G0 X Y Z A B C`처럼 **"이 좌표로 가라"는 절대 좌표 명령**을 받는다.
그래서 두 로봇 사이는 "Panda 손 좌표 → Mirobot 손 좌표"로 이어야 한다. 이 손 좌표 파일이 두 작업이 만나는 지점이다.

```text
  Panda 쪽                                           Mirobot 쪽
  ─────────────────────────────────────────────      ──────────────────────────────────────────────
  pick up(pickup.py) → action → 시뮬 Panda → 손 좌표   ──▶  Mirobot 좌표로 변환 → G-code → 실물 Mirobot
  (블록을 제대로 집는가?)                    (파일)      (블록 기준으로 같은 행동을 하는가?)
```


<a name="doc-division--12-panda-쪽--시뮬-panda의-손-좌표를-정확히-남겨-넘긴다"></a>

#### 1.2 Panda 쪽 — 시뮬 Panda의 손 좌표를 정확히 남겨 넘긴다

**이번 주는 지금 만든 간단한 pick up을 그대로 쓴다**(10/8 팀 결정, CHECKLIST 0장). 동작을 새로 만들거나 다듬는 일은 뒤로 미룬다.

- **손 좌표 파일을 만들어 넘긴다.** `pickup.py`가 지시한 색 블록으로 가서 내려가고, 잡고, 들어 올리는 action을 내고,
  실행하면서 step마다 손 위치·자세, action, 관절값을 기록한다(3장 형식). 견본은 `docs/W6/poses/`에 있다.
  시뮬에서 성공했는지도 함께 판정한다(`Up` Goal, 잡고 있는지, 다른 블록을 밀지 않았는지).
- **Mirobot 쪽 결과에 맞춰 값만 조정한다.** 실물 측정이 요구할 때 잡는 높이와 블록 크기를 바꾸고 견본을 다시 만든다(4장 2·3). 동작의 구조는 그대로 둔다.
- **재현 확인**: 같은 action을 새 시뮬에서 다시 넣었을 때 **같은 손 좌표가 나오는지** 본다(`tools/action_to_poses.py`).
  - **비교하는 것은 좌표(결과)다. action(입력)이 아니다.** action은 원래 실행에서 그대로 복사해 넣으므로 항상 같다.
    달라질 수 있는 것은 그 결과로 손이 간 곳이다. 시작 자세, 블록 배치(seed), 컨트롤러, 시뮬 버전이 다르면 같은 action이 다른 곳으로 간다.
  - **step 사이 이동량이 아니라 world 기준 절대 좌표를 비교한다.** 이동량만 보면 시작부터 일정하게 어긋난 경우를 놓친다.
    예를 들어 시작 자세가 1 cm 다르면 매 step 이동량은 같아도 손은 내내 블록 1 cm 옆에 있다.
  - **10/8 위치·자세 재현 확인 완료:** 견본 18개를 재생하고 시작 자세·각 action의 절대 위치·자세·Goal을 비교했다.
    측정값, 오차 그래프, 실험 범위는 [PANDA_REPLAY.md](#doc-panda-replay)에 남겼다. 실물 Mirobot 오차와는 별개다.
- **(미룸) 동작 다듬기** — 그리퍼를 돌려 잡기, 블록 회전, 가까운 블록 대응처럼 pick up 자체를 바꾸는 일은
  지금 동작이 Mirobot에서 확인된 뒤에 한다(4장 5). 동작이 바뀌면 Mirobot 쪽이 확인할 대상도 바뀌기 때문이다.


<a name="doc-division--13-mirobot-쪽--그-손-좌표를-mirobot-명령으로-바꾸고-실물이-같은-행동을-하는지-잰다"></a>

#### 1.3 Mirobot 쪽 — 그 손 좌표를 Mirobot 명령으로 바꾸고, 실물이 같은 행동을 하는지 잰다

- **변환을 만들고 다듬는다.** Panda 손 좌표 → Mirobot G0(`tools/poses_to_gcode.py`). 들어가는 값은 다음과 같다.
  - **짝**: "Panda 시작 자세 ↔ Mirobot 홈"을 같은 점으로 보고, 거기서 움직인 만큼만 옮긴다(두 로봇의 원점이 다르기 때문)
  - **배율 0.663**: Panda가 100 mm 움직이면 Mirobot은 66.3 mm. 작업대 높이를 맞추는 세로 정렬로 정했다(W5 TABLE_ALIGNMENT)
  - **자세 변환 F**(x축 180°): 두 로봇이 "손이 아래를 향함"을 다르게 적는 차이
  - **파지점 ↔ 플랜지**: 짝과 변위는 파지점(손가락 사이)끼리 맞춘다. Mirobot G0는 플랜지(손목 끝) 좌표라서
    Panda는 파지점→플랜지 97 mm를 오간다. Mirobot은 거리 하나가 아니라 **공구 벡터 (앞 15, 옆 0, 아래 55) mm** 다 — 집게가 플랜지 축에서 앞으로 15 mm 비켜 달려 있다(10/11 실물, 5장 1번). 아래 55 mm는 자로 잰 값(±5 mm)이다(W5 회신 "파지점끼리", 9/30)
  - **그리퍼**: Panda의 `action[6]` 부호가 바뀌는 곳에 Mirobot `M4 S40`(열기)·`M4 S60`(닫기)을 넣는다
  - **안전 검사**: 보내기 전에 `run_gcode --dry-run`으로 도달 거리·각도·Z 하한(작업대 충돌)을 본다
- **실물에서 같은 행동을 하는지 잰다.** "같다"의 뜻은 다음과 같다.
  - **동작이 아니라 행동이 같다.** Panda는 관절 7개, Mirobot은 6개라 관절 움직임은 다르다. **손끝이 같은 곳으로 가는지**를 본다
  - **크기는 0.663배다.** 블록 자리도 같은 비율로 옮겨 두었으므로(CHECKLIST 2절), 블록을 기준으로 보면 같은 행동이 된다
  - **비교하는 것**: 손끝이 블록 자리(종이 표시) 위 몇 mm에 오는지, 그리고 지시한 색으로 가서 내려가고 집고 드는 흐름이 시뮬과 같은지
- **결과를 Panda 쪽에 돌려준다.** 집게 폭, 손끝 오차, 실패 장면이 Panda 쪽의 잡는 높이·블록 크기를 바꾼다(6장).


<a name="doc-division--2-경계"></a>

### 2. 경계

```text
[Panda 쪽]                                   [Mirobot 쪽]
pickup.py · action_to_poses.py · BDDL · 뷰어    poses_to_gcode.py · common/workspace.py · common/rotation.py
   │                                            run_gcode.py · (실물 로봇)
   │  action → 시뮬 Panda → 손 좌표
   ▼
손 좌표 JSONL (panda-poses/1, 3장)  ───────────▶  짝·배율·F → Mirobot G0 · 그리퍼 M4 → dry-run → 실물
                                     넘겨주는 지점
```

| | Panda 쪽 | Mirobot 쪽 |
| --- | --- | --- |
| 묻는 것 | 시뮬 Panda의 손 좌표가 정확한가 (지시한 블록을 집고, 다시 돌려도 같은가) | 그 손 좌표가 Mirobot에서 블록 기준으로 같은 행동이 되는가 |
| 결과물 | 손 좌표 JSONL (`docs/W6/poses/`) | Mirobot G-code와 실물 측정 결과 |
| 실행 환경 | 서버 conda `libero` (Python 3.8, LIBERO·MuJoCo) | 표준 라이브러리, **Python 3.9 이상**. 서버 `cosmos-policy/.venv`(3.10)·로봇 노트북 |

`common/`은 `tuple[...]` 표기를 써서 Python 3.8에서는 import부터 실패한다. 그래서 conda `libero`에서는 `poses_to_gcode.py`를 돌릴 수 없다.


<a name="doc-division--21-번역기를-두-파일로-나눴다-108"></a>

#### 2.1 번역기를 두 파일로 나눴다 (10/8)

전에는 `tools/action_to_gcode.py` 하나가 두 쪽 일을 같이 했다. 경계에 맞춰 나눴다.

| 파일 | 하는 일 | 쪽 |
| --- | --- | --- |
| [`tools/action_to_poses.py`](../../tools/action_to_poses.py) **새 파일** | action을 시뮬 Panda에 다시 넣어 step마다 손 좌표를 남긴다. 원래 실행과 같은 step에서 Goal이 뜨는지로 재현을 확인한다 | Panda |
| [`tools/poses_to_gcode.py`](../../tools/poses_to_gcode.py) **새 파일** | 손 좌표 → Mirobot G0, 그리퍼 `M4`, `--every`, 범위·각도·Z 경고, 역변환 검산 | Mirobot |
| [`tools/action_to_gcode.py`](../../tools/action_to_gcode.py) | 위 둘을 차례로 부른다. 기존 사용법·옵션·출력은 그대로다(W5 `PIPELINE.md`) | — |

`pickup.py --log`는 실행하면서 손 좌표 JSONL을 바로 남긴다. 그래서 pick up은 `action_to_poses.py` 없이 `poses_to_gcode.py`로 넘어간다.
`action_to_poses.py`는 정책(VLA)처럼 action만 있을 때, 그리고 같은 action이 같은 좌표를 내는지 재현을 볼 때 쓴다.

**나눈 뒤 확인한 것** (red pick up seed 0, LIBERO-90 기록 60 step)

| 비교 | 결과 |
| --- | --- |
| 이전 `action_to_gcode` ↔ 새 `action_to_gcode` (W6 pick up, LIBERO-90 둘 다) | G0·M4 줄 **완전히 같음**. 주석 두 줄의 문구만 다름 |
| 새 `action_to_gcode` ↔ `action_to_poses` → `poses_to_gcode` | **완전히 같음** |
| 새 `action_to_gcode` ↔ `pickup.py` 기록 → `poses_to_gcode` | 149줄 중 73줄이 **0.01**(G-code 마지막 자리) 다름. 두 Python 환경의 시뮬 손 위치 차이 0.0012 mm가 반올림에 드러난 것 |
| `poses_to_gcode`를 numpy·LIBERO 없이 실행 | 된다. 결과도 같다 |
| 역변환 검산 (absolute · relative) | 최대 0.012 mm (Mirobot 기준, 반올림 크기). 견본 18개는 최대 0.013 mm |
| 테스트 | `tests/` 48개 통과 (`test_poses_to_gcode.py` 7개 새로) |


<a name="doc-division--3-넘겨주는-파일--손-좌표-jsonl-panda-poses1"></a>

### 3. 넘겨주는 파일 — 손 좌표 JSONL (`panda-poses/1`)

한 줄에 JSON 하나다. 첫 줄이 `meta`, 그 뒤가 step마다 한 줄이다. `pickup.py --log`가 남긴 파일은 마지막에 `result` 줄이 하나 더 있고, 읽는 쪽은 건너뛴다.
red pick up 한 번(145 step)이 약 95 KB다.

**meta — 반드시 있어야 하는 것**

| 키 | 뜻 |
| --- | --- |
| `format` | `"panda-poses/1"` |
| `start_eef_pos` | **짝의 Panda 쪽** — 첫 action 직전 손(파지점) 위치, m, LIBERO world |
| `start_eef_quat_xyzw` | 같은 때 손 자세, 쿼터니언 xyzw (LIBERO 순서) |

**meta — 있으면 쓰는 것**: `task`, `instruction`, `target`, `seed`, `bddl`, `register`, `scenario`, `block_size_mm`, `mode`(pickup·reach), `settle`,
`blocks_start_xyz_m`(블록 이름 → 중심 m, reset 직후 — 종이 표시용, 10/8 추가).
만든 쪽에 따라 더 있다 — `action_to_poses.py`는 `scene`, `first_done`, `expected_done` 등을 남긴다. 읽는 쪽은 모르는 키를 무시한다.

**step 줄**

| 키 | 뜻 | 쓰는 곳 |
| --- | --- | --- |
| `step` | 1부터 | 줄 이름, `--every` |
| `eef_pos` | 손(파지점) 위치, m, LIBERO world (테이블 중심 원점, 윗면 z 0.90) | 좌표 변환 |
| `eef_quat_xyzw` | 손 자세 | 좌표 변환 |
| `action` | Panda OSC_POSE 7개. `[6]`의 **부호**가 그리퍼(−1 열기, +1 닫기) | 그리퍼 `M4` |
| `goal` 또는 `done` | 그 step의 Goal | 재현 확인 |
| `phase`, `eef_rxyz_deg`, `joint_pos`(7), `gripper_qpos` | `pickup.py`만 남김 | 사람이 볼 때 |

**좌표의 약속**: LIBERO world, m. 점은 파지점(`robot0_eef_pos`, 손가락 사이)이다. 쿼터니언은 xyzw로 남기고 계산할 때 wxyz로 바꾼다.
Panda 시작 자세는 LIBERO 기본값이다(약 (−0.2085, 0, 1.1733), 노이즈 없음).

**형식을 바꿀 때**: 키를 빼거나 뜻을 바꾸면 `format`을 `panda-poses/2`로 올리고 이 장을 고친 뒤 상대에게 알린다. 키를 더하는 것은 버전을 올리지 않는다.


<a name="doc-division--4-panda-쪽-할-일"></a>

### 4. Panda 쪽 할 일

이번 주에는 지금의 간단한 pick up을 그대로 쓴다(1.2). 우선순위는 다음과 같다.

| 순서 | 항목 | 이유 |
| --- | --- | --- |
| 먼저 | 1 견본 넘기기, 7 재현 확인에 자세 추가 (둘 다 끝남) | Mirobot 쪽이 받는 좌표가 정확한지가 이번 주 일의 바탕이다 |
| Mirobot 결과가 오면 | 2 잡는 높이, 3 블록 크기 | 값만 바꾸고 동작 구조는 그대로 둔다 |
| 그다음 | 4 브라우저 시연 | 미팅 결과물 |
| 미룸 | 5 pick up 다양화, 6 카메라 도착 후 | 지금 동작이 Mirobot에서 확인된 뒤 |

- [x] **1. 견본 손 좌표를 넘긴다** — `data/`는 git에서 빠지므로 `git pull`로 못 받는다. 6장대로 `docs/W6/poses/`에 올린다.
  세 색 × seed 몇 개, `pickup` 모드. 실물 1·2단계용 `reach` 모드도 함께
  → **올렸다 (10/8)** — [poses/](#doc-poses-readme) 18개(세 색 × seed 0–2 × pickup·reach). 18개 모두 dry-run 통과.
  meta에 블록 시작 위치 `blocks_start_xyz_m`를 더했다(형식 버전은 그대로). seed별 종이 표시 좌표는 poses/README.md 2장
- [ ] **2. 잡는 높이를 Mirobot 쪽 결과에 맞춘다** — 지금은 블록 중심 +15 mm(`pickup.py` `GRASP_ABOVE_CENTRE_M`). Z 하한 66 mm 때문이다.
  실물 블록 크기와 집게 폭(S60)이 정해지면 다시 정한다
  →
- [ ] **3. 실물 블록 크기를 반영한다** — 시뮬 크기 = 실물 ÷ 0.663(`objects.py` `BLOCK_SIZE_MM`).
  바꾸면 무작위 배치 간격과 손 뻗기 높이(블록 위 30 mm)가 맞는지 다시 확인하고 pick up 성공률을 다시 잰다
  →
- [ ] **4. 브라우저 시연** — 미팅 결과물 1: Mirobot 작업 영역 안 무작위 배치에서 pick up 성공률
  →
- [ ] **5. pick up 다양화 (팀 결정으로 미룸)** — 그리퍼를 0°/90° 중 빈 쪽으로 돌려 잡기, 블록 회전(yaw), 가까운 블록(`--scenario`).
  그리퍼를 90° 돌리면 Mirobot C ≈ 90°로 `run_gcode` 각도 경고선 30°를 넘는다 — Mirobot 쪽과 같이 본다
  →
- [ ] **6. 카메라 도착 후** — 영상 기반 pick up, VLA 데이터(CHECKLIST 6절)
  →
- [ ] **8. 종이 표시 표를 공구 오프셋에 맞춘다 (10/11, Mirobot 쪽 요청)** — Mirobot 집게가 플랜지 축에서 앞으로 15 mm 비켜 있어서
  짝(Mirobot 홈 파지점)이 (198.67, 0, 175.72) → **(213.67, 0, 175.72)** 로 바뀌었다(5장 1번). 그래서 [poses/README.md](#doc-poses-readme) 2장의
  블록 좌표는 **X 를 모두 +15 mm** 해야 한다(Y 는 그대로). 견본(손 좌표)과 pick up 동작은 바꿀 것이 없다
  →
- [x] **7. 재현 확인에 자세도 넣는다** — `action_to_poses.py`가 원래 기록과 step마다 손 **위치와 자세**(쿼터니언 각도 차)를 비교해 최대 차이를 출력하게 한다.
  자세는 Mirobot A·B·C로 그대로 넘어가므로 같이 본다.
  → **완료 (10/8)** — 위치·자세의 최대·평균·마지막 차이, 시작 자세, 각 action의 Goal을 비교한다.
  견본 18개 재생 결과와 실제 시뮬 사진·GIF는 [PANDA_REPLAY.md](#doc-panda-replay)에 정리했다.


<a name="doc-division--5-mirobot-쪽-할-일"></a>

### 5. Mirobot 쪽 할 일

- [ ] **1. 변환을 읽고 검토한다** — `poses_to_gcode.py` → `common/workspace.py`(짝·배율·파지점↔플랜지 `L` 55 mm) → `common/rotation.py`(`F` = x축 180°).
  근거는 W3 `CONVERSION.md`·`LIBERO_AXES.md`, W5 `TABLE_ALIGNMENT.md`. 견본으로 `--dry-run`까지 돌려 본다
  → **파지점↔플랜지가 틀렸었다 (10/11).** 집게가 플랜지 축에서 **앞으로 15 mm** 비켜 달려 있는데(사진으로 확인), 변환은 "플랜지 바로 아래 55 mm" 로 셌다.
    실물에서 블록을 그 계산대로 놓았더니(red s2, 종이 X 18.3) 집게가 종이 X 19.5 에서 닫혀 블록을 놓쳤다.
    - **고침** — `common/workspace.py` 의 공구 오프셋을 벡터 `MIROBOT_TOOL_MM = (15, 0, −55)` 로 (Mirobot 공구 좌표, A0 B0 C0 이면 월드 축).
      파지점 = 플랜지 + R(자세)·벡터 — 집게를 돌리거나 기울이면 오프셋도 같이 돈다. 홈 파지점(짝) = **(213.67, 0, 175.72)**
    - **G-code 는 거의 그대로다** — 짝과 G0 가 같은 값으로 같이 틀려서 서로 상쇄됐다. 다시 만든 파일의 플랜지 차이는 최대 0.77 mm(시작 자세 기울기 3° 몫).
      **바뀌는 것은 블록 자리(종이 표시)로, X 가 모두 +15 mm** 다 (4장 8번)
    - 새 G-code 머리말에 `; tool X15.00 Y0.00 Z-55.00` 을 적는다. 이 줄이 없는 파지점 파일(9/30~10/11)은 읽는 도구들
      (`roundtrip_check`·`drift_check`·`libero_follow`)이 옛 값 `LEGACY_TOOL_MM = (0, 0, −55)` 으로 읽는다 — 옛 기록을 읽은 결과는 바꾸기 전과 같다(10/11 확인)
    - 테스트 72개 통과 (`test_workspace` 3개 추가: 오프셋이 집게와 같이 도는지, 옛 파일, 옛 파일을 새 값으로 잘못 읽으면 15 mm)
    - 15 mm 는 사진·눈으로 정한 값이다(종이로 읽으면 약 13 mm, 격자 ±5 mm). red·green 이 블록 앞뒤 가운데를 물어 맞는 것으로 본다. 자로 더 재면 숫자 하나만 바꾼다
- [ ] **2. 기본 짝·배율** — 지금은 `--scale 0.663`을 손으로 준다. `common/workspace.py` 기본값을 홈·0.663으로 바꿀지 정한다(W5 CHECKLIST 9-①).
  바꾸면 W3–W5 도구에도 영향이 간다
  →
- [ ] **3. 그리퍼** — `M4 S40` 열기 / `M4 S60` 닫기는 W4 값이다(W5 10/5 실측은 활짝 S30, 완전히 닫힘 S70).
  S60일 때 집게 폭(mm), 닫히는 시간(초)을 잰다. 지금은 닫은 뒤 같은 자리 G0 30줄이 기다림 역할이다. `G4` dwell이 되는지도 본다
  → 일부 (10/11) — `S70` 이 완전히 닫힘인 것을 다시 봤다(9/13 과 같다). **호밍하면 그리퍼 명령이 0 으로 돌아간다.** `S60` 으로 20 mm 블록을 잡아 든다.
    폭·시간·`G4` 는 아직 못 쟀다
- [ ] **4. 줄 수** — pick up은 145줄 안팎이라 `--auto`로는 오래 걸린다. `--every N`을 정한다(그리퍼 줄은 항상 남는다)
  → 10/11 `--every 5`로 쓴다(pick up 31–34줄). 그리퍼가 바뀌기 직전 스텝도 남기도록 고쳤다(`d165080`, 전에는 `M4 S60`이 잡는 높이보다 약 15 mm 위에서 실행됐다)
- [ ] **5. 실물 1·2단계 (손 뻗기)** — W5 9-③: 블록 자리에 종이 표시, 손끝 위치·높이를 자로 잰다. `run_gcode --auto`.
  종이 표시는 **Mirobot 원점(받침대 J1 중심)에서 자로 재서** 놓는다 — 로봇을 보내서 표시하면 변환이 아니라 반복 정밀도만 잰다.
  seed별 블록 좌표는 [poses/README.md](#doc-poses-readme) 2장. 처음은 안쪽 끝을 쓰지 않는 seed 2부터
  → 10/11 seed 2 red를 실물로 돌려 시뮬과 같은 모양을 확인했다. pick up이 되므로 나머지 자리의 손 뻗기는 건너뛰고 7번으로 확인한다
- [ ] **6. 작업 영역 안쪽 끝** — Mirobot X 150–170이 작업대 높이(플랜지 Z 70 근처)에서 닿는지(W5 TABLE_ALIGNMENT 6절). 무작위 배치가 이 범위를 쓴다.
  견본에서는 seed 0 blue(X 157.8)와 seed 1 blue(X 165.4)가 이 범위다
  →
- [ ] **7. 실물 3단계 (pick up)** — 그리퍼까지. 블록 대용품(약 26 mm)으로 경향성을 본다: 지시한 색으로 가는가, 내려가는가, 집는가, 드는가
  → 10/11 seed 2 red: RGB 20 mm 정육면체로 집어 드는 것을 확인했다. 다음은 견본 9자리(seed 2 → seed 0·1 → 안쪽 끝 blue s0·s1)를 차례로 돌린다.
  파일은 `trajectories/2026_10_11-w6-pickup-<색>-s<seed>-e5.gcode`(`--scale 0.663 --every 5 --gripper`, 9개 모두 dry-run 통과)이고,
  같은 자리의 시뮬 영상은 `images/mirobot/<색>_seed<seed>_pickup_sim.mp4`다(화면에 G-code 줄 `[n/N]`과 `M4 S60` 위치를 표시).
  자리별 값·영상 읽는 법·실물 결과 표는 [MIROBOT_PICKUP.md](#doc-mirobot-pickup)에 모았다.
  실물에서 본 것: `M4 S60` 뒤에 2–3.5 mm 더 내려갔다가 올라온다. 견본의 grasp 단계 움직임이다(Panda 쪽 `move_to` tolerance 6 mm)
  → **10/11 실물 결과** — 로봇 밑에 깐 좌표종이(cm, 원점 J1 중심, 가로 X·세로 Y)로 집게 중심을 읽었다. 격자 1 cm 라 ±5 mm 보다 작은 차이는 못 가른다.
    파일은 공구 오프셋을 고친 뒤 다시 만든 것이고, 블록은 고친 종이 표시에 놓았다

    | 자리 | 블록 (종이 cm) | 결과 |
    | --- | --- | --- |
    | red s2 | (19.79, −4.66) | 집어 듦. 블록 가운데를 문다. 고치기 전(블록 18.3)에는 집게가 X 19.5 에서 닫혀 놓쳤다 |
    | green s2 | (25.14, 7.08) | 집어 듦. 집게 (25, 7) — 기대와 같다. 가운데를 문다 |
    | blue s2 | (25.81, −8.41) | 집어 듦. 첫 회 집게 (25, −9), 둘째 회(블록을 정확히 놓음) **받침대 쪽으로 약 5 mm 치우쳐** 문다 |

    - 명령은 세 자리 모두 블록 표시에서 1.5 mm 안이다 — blue 의 5 mm 는 변환이 아니라 **실물이 명령대로 못 간 것**이거나 종이 쪽이다
    - blue 는 가장 멀리 뻗는 자리(플랜지 수평 257 mm)이고 오른쪽이다. green(246 mm, 왼쪽)은 맞았다. 다음에 seed 0 red(257 mm, 거의 정면)로
      "멀리 뻗을 때" 인지 "오른쪽 앞 구역" 인지 가르고, 받침대 중심에서 blue 표시까지 자로 재서 종이도 확인한다. 로봇 쪽이면 관절 캘리브레이션을 다시 해 본다
    - 20 mm 블록은 ±10 mm 까지 잡히므로 이번 주 pick up 에는 지장이 없다
    - seed 0·1 의 pick up 6개는 이 노트북에서 고친 값으로 다시 만들었다(서버 `23cdb1e` 의 6개를 덮어씀, 차이 1 mm 미만). 손 뻗기 6개도 같이 만들었다. 아직 실물에서 안 돌렸다
- [ ] **8. Z 경고 구간** — 플랜지 Z 66–71 mm 줄은 경고만 하고 보낸다. 견본 pick up 9개 중 3개에 있다
  (blue-s0 11줄, blue-s1 4줄, red-s1 4줄. 최저 70.1 mm). 잡는 높이가 하한 가까이 내려가서다. 그대로 둘지 정한다
  → `--every 5` 파일에서는 blue-s0 2줄(최저 70.08), blue-s1 1줄(70.91), red-s1 1줄(70.94)이다.
    공구 오프셋을 고친 뒤(10/11)는 blue-s0 3줄(최저 69.80), blue-s1 1줄(70.72), red-s1 1줄(70.75) — 시작 자세 기울기 몫만큼 조금 낮아졌다. 하한 66 은 그대로 지킨다
- [ ] **(나중에)** W3 `tools/libero_to_mirobot_gcode.py`(waypoint만, 그리퍼 없음)와 `poses_to_gcode.py`를 합칠지
  →


<a name="doc-division--6-함께-정할-것"></a>

### 6. 함께 정할 것

- [x] **손 좌표를 넘기는 방법** — (가) 견본을 git이 추적하는 폴더(예: `docs/W6/poses/`)에 올린다 / (나) Mirobot 쪽이 서버에서 `pickup.py --log`를 직접 실행한다.
  (가)는 파일 하나에 약 95 KB다
  → **(가)로 했다 (10/8).** Panda 쪽이 `docs/W6/poses/`에 견본을 올리고 push한다. 이름은 `<mode>-<색>-s<seed>.jsonl`.
  Mirobot 쪽은 `git pull`로 받는다. 서버 conda 환경 없이도 변환을 시작할 수 있어서다. 더 필요한 seed는 (나)로 직접 만들어도 된다
- [x] **실물 로봇 담당** — 로봇 앞에서 측정할 사람. 측정 결과는 CHECKLIST 5절에 남긴다
  → **Mirobot 쪽 (10/8 정함).** 실물 로봇을 다룰 시간이 더 있는 쪽이 Mirobot 쪽을 맡았다.
  "Panda 좌표가 Mirobot으로 실제로 잘 변환되는지 확인"도 Mirobot 쪽 일이다.
  W6–W7 수집은 계획서 10장대로 둘이 같이 한다(한 명 조작, 한 명 리셋)
- [ ] **결과를 돌려주는 방법** — Mirobot 쪽 측정(손끝 오차, 집게 폭, 실패 장면)이 Panda 쪽의 잡는 높이·블록 크기를 바꾼다(4장 2·3)
  → **잠정 (10/8):** Mirobot 쪽은 측정값을 5장 해당 항목의 `→` 뒤와 CHECKLIST 5절에 적고 push한다.
  Panda 쪽 값을 바꿔야 하는 결과(예: S60 집게 폭이 블록보다 넓다, 손끝이 n mm 어긋난다)는 4장 해당 항목에 한 줄 남겨 알린다.
  Panda 쪽이 견본을 새로 만들면 `docs/W6/poses/`를 갱신하고 push한다

**공용 코드 규칙 (잠정, 두 쪽이 확인)**: `common/`과 `tools/`의 공용 파일은 Mirobot 쪽이 맡는다. Panda 쪽이 고칠 일이 생기면 먼저 알린다.
예외로 `tools/action_to_poses.py`는 Panda 쪽이 맡는다. `docs/W6/rgb_blocks/`와 `docs/W6/poses/`도 Panda 쪽이다. 3장 형식은 둘이 같이 바꾼다.


<a name="doc-division--7-실행-예"></a>

### 7. 실행 예

```bash
# Panda 쪽 — 서버 conda libero
source <USER_PATH>/miniforge3/etc/profile.d/conda.sh && conda activate libero
python -B docs/W6/rgb_blocks/pickup.py --task red --seed 0 --log            # data/pickup/<시각>-pickup-red-s0.jsonl
python -B docs/W6/rgb_blocks/pickup.py --task red --seed 0 --mode reach --log
conda deactivate

# Mirobot 쪽 — 저장소 루트, cosmos-policy/.venv (또는 표준 라이브러리 Python 3.9+). 견본으로 시작한다
cosmos-policy/.venv/bin/python -m tools.poses_to_gcode --poses docs/W6/poses/pickup-red-s2.jsonl --scale 0.663 --gripper --out trajectories/<이름>.gcode
cosmos-policy/.venv/bin/python -m tools.poses_to_gcode --poses docs/W6/poses/reach-red-s2.jsonl --scale 0.663 --out trajectories/<이름>.gcode   # 손 뻗기는 --gripper 없이
cosmos-policy/.venv/bin/python -m tools.run_gcode trajectories/<이름>.gcode --dry-run
# 로봇 노트북 — 그리퍼가 든 파일은 --auto 로만 (--stream 은 거부된다)
python -m tools.run_gcode trajectories/<이름>.gcode --port COM4 --auto

# 재현 확인 (Panda 쪽, conda libero) — 같은 action에서 절대 위치·자세·Goal 비교
conda activate libero
python -B -m tools.action_to_poses --log data/pickup/<기록>.jsonl --out data/poses/<이름>.jsonl
```

한 셸에서 conda `libero`를 켠 채로 `cosmos-policy/.venv` Python을 실행하면 출력이 비는 일이 있었다(10/7·10/8). 위처럼 `conda deactivate`한 뒤 실행한다.


<a name="doc-division--관련-문서"></a>

### 관련 문서

- [CHECKLIST.md](#doc-checklist) — 이번 주 목표, 실물 3단계, 블록 배치, 변환 확인 기록
- [poses/README.md](#doc-poses-readme) — 견본 18개, seed별 블록 좌표(종이 표시), 변환 확인 결과
- [PANDA_REPLAY.md](#doc-panda-replay) — Panda 재생의 위치·자세 측정, 시뮬 사진·GIF, 남은 확인
- [rgb_blocks/PICKUP.md](#doc-rgb-blocks-pickup) — pick up 설계·결과
- [../W5/PIPELINE.md](../W5/README.md#doc-pipeline) — 번역기(`action_to_gcode.py`)를 처음 만든 기록
- [../W5/TABLE_ALIGNMENT.md](../W5/README.md#doc-table-alignment) — 짝·배율 0.663·세로 정렬
- [../W3/CONVERSION.md](../W3/README.md#doc-conversion), [../W3/LIBERO_AXES.md](../W3/README.md#doc-libero-axes) — 좌표·자세 변환의 근거
- [../meetings/2026-09-28/Professor reply.md](../meetings/2026-09-28/Professor%20reply.md) — 파지점끼리 맞추라는 회신 (9/30)
- [../plan/UROP_프로젝트_계획.md](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md) 10장 — 2인 협업, 인터페이스 불일치가 가장 큰 실패 원인

---

<a name="doc-mirobot-pickup"></a>

## W6 Mirobot pick up 9자리 시뮬 영상과 실물 확인


> **기록** · 만든 날 2026-10-11 · 공구 오프셋 (15, 0, −55) mm 반영(`ab240e6`) · 기준 견본 [poses/](poses/) `pickup-*` 9개, `tools/poses_to_gcode.py --scale 0.663 --every 5 --gripper`
> 실물 pick up을 견본 9자리에서 확인할 때 쓰는 G-code·시뮬 영상과 자리별로 볼 값을 한곳에 모았다. 자리별 장면은 4장, 실물 결과는 6장에 적는다.
> 분업과 할 일은 [DIVISION.md](#doc-division) 5장 7번에 있다.


<a name="doc-mirobot-pickup--1-목적"></a>

### 1. 목적

10/11 seed 2 red를 실물로 돌려 RGB 20 mm 블록을 집어 드는 것을 확인했다. 그래서 손 뻗기는 건너뛰고 pick up만 9자리에서 확인한다.

자리마다 확인하는 것은 **변환된 X·Y·Z가 실물에서 블록 기준으로 맞는가**다. 블록 자리는 로봇 밑 좌표종이(cm, 원점 = J1 중심)에 표시한다.
여러 자리의 어긋남 모양을 보고 원인을 가린다.

**공구 오프셋 (10/11, `ab240e6`)** — Mirobot 집게는 플랜지 축에서 앞으로 15 mm 비켜 달려 있다. 그래서 파지점 = 플랜지 + R(자세)·(15, 0, −55) mm로 센다.
고치기 전에는 집게가 블록 표시보다 약 15 mm 앞에서 닫혀 블록을 놓쳤다. G-code는 거의 그대로(플랜지 차이 최대 0.77 mm)이고,
**블록 자리(종이 표시)가 X +15 mm**로 바뀌었다. 이 문서의 값과 영상은 모두 고친 뒤 기준이다.

| 어긋남 모양 | 의심할 것 |
| --- | --- |
| 자리와 관계없이 일정하다 | 짝(Panda 시작 ↔ Mirobot 홈) 또는 종이 원점 |
| 홈에서 멀수록 커진다 | 배율 0.663 |
| 좌우가 반대로 어긋난다 | 회전 `F` |
| 들쭉날쭉하다 | 측정 오차, 반복 오차(red s2 세 번으로 본다) |


<a name="doc-mirobot-pickup--2-영상-읽는-법"></a>

### 2. 영상 읽는 법

영상은 견본 action을 같은 장면에서 다시 실행해 찍었다. 다시 실행한 손 좌표는 견본과 같다(차이 0). 한 자리에 파일이 세 개다.

| 파일 | 크기 | 쓰임 |
| --- | --- | --- |
| `images/mirobot/<색>_seed<seed>_pickup_sim.mp4` | 512 px, 20 FPS (시뮬 1 step = 1 frame), 약 9.5초 | 원본. 한 장씩 넘겨 볼 때 |
| `images/mirobot/<색>_seed<seed>_pickup_sim.gif` | 384 px, 10 FPS | 이 문서 안에서 바로 보는 미리보기 |
| `images/mirobot/<색>_seed<seed>_pickup_close.png` | 512 px | 집게를 닫기 직전 줄의 순간 |

영상은 처음 1초 시작 자세, 끝 1초 마지막 장면에서 멈춘다.

화면 위 글자는 세 줄이다.

| 줄 | 예 | 뜻 |
| --- | --- | --- |
| 1 | `red pick up \| seed 2 \| block paper X19.79 Y-4.66 cm` | 집을 블록과 그 중심의 종이 좌표 |
| 2 | `step 59 \| lower \| gripper open \| goal False \| G-code [13/31]` | 시뮬 step, 단계, Panda 집게, BDDL 목표(`Up`) 달성 여부, **이 순간에 해당하는 G-code 줄** |
| 3 | `Mirobot gripper open (M4 S40)` | Mirobot 집게 상태. 닫기 직전 줄에서는 `Mirobot: M4 S60 after this line`, 그 뒤로는 `Mirobot gripper closed (M4 S60 after [13/31])`이다 |

- `G-code [n/N]`은 `run_gcode`가 보여 주는 `[n/N]`과 같은 줄이다. G-code는 5 step마다 한 줄이라, 줄 사이 step에서는 마지막으로 지난 줄 번호가 보인다
- 단계는 `settle`(시작 자세 유지 20 step) → `approach`(블록 위 15 cm) → `lower` → `grasp`(30 step) → `lift`(15 cm) → `verify` 순서다
- Panda는 `grasp` 30 step 동안 집게를 천천히 닫는다. Mirobot은 `M4 S60` 한 줄로 닫는다
- 실물은 한 줄씩 Enter로 넘기므로 시간이 영상과 다르다. **시간이 아니라 줄 번호로 맞춰 본다**
- 시뮬 블록은 한 변 40 mm(Mirobot 크기로 26.5 mm)다. 실물 블록은 20 mm라 크기가 다르다


<a name="doc-mirobot-pickup--3-자리별-정리"></a>

### 3. 자리별 정리

측정 순서대로 적었다. 종이 좌표는 [poses/README.md](#doc-poses-readme) 2장 값(mm)에 공구 오프셋 X +15 mm를 더해 cm로 바꾼 것이다(README는 아직 옛 값). G-code는 `trajectories/2026_10_11-w6-pickup-<색>-s<seed>-e5.gcode`다.

| 측정 | 자리 | 종이 좌표 (cm) | 줄 | 닫기 직전 줄 (Z) | 손 − 블록 (mm) | 열린 집게 끝 높이 | 가장 낮은 줄 (Z) | 잡는 동안 손 X (mm) | 영상 · G-code |
| --- | --- | --- | ---: | --- | --- | ---: | --- | --- | --- |
| 1–3 | red s2 | X 19.79 Y −4.66 | 31 | #13 (75.06) | dX −1.1 dY +0.1 | 19.3 mm | #15 (71.57) | 195.8–197.8 | [mp4](images/mirobot/red_seed2_pickup_sim.mp4) · [gcode](../../trajectories/2026_10_11-w6-pickup-red-s2-e5.gcode) |
| 4 | green s2 | X 25.14 Y +7.08 | 33 | #14 (75.74) | dX −0.8 dY −0.1 | 20.0 mm | #17 (72.32) | 250.4–250.9 | [mp4](images/mirobot/green_seed2_pickup_sim.mp4) · [gcode](../../trajectories/2026_10_11-w6-pickup-green-s2-e5.gcode) |
| 5 | blue s2 | X 25.81 Y −8.41 | 32 | #14 (75.62) | dX −0.8 dY +0.1 | 19.9 mm | #16 (72.34) | 257.3–257.7 | [mp4](images/mirobot/blue_seed2_pickup_sim.mp4) · [gcode](../../trajectories/2026_10_11-w6-pickup-blue-s2-e5.gcode) |
| 6 | red s0 | X 27.10 Y −2.33 | 32 | #14 (74.81) | dX −0.9 dY +0.1 | 19.1 mm | #17 (72.47) | 270.1–270.9 | [mp4](images/mirobot/red_seed0_pickup_sim.mp4) · [gcode](../../trajectories/2026_10_11-w6-pickup-red-s0-e5.gcode) |
| 7 | green s0 | X 22.32 Y +1.36 | 31 | #13 (75.35) | dX −1.0 dY −0.1 | 19.6 mm | #15 (72.14) | 222.0–222.9 | [mp4](images/mirobot/green_seed0_pickup_sim.mp4) · [gcode](../../trajectories/2026_10_11-w6-pickup-green-s0-e5.gcode) |
| 8 | red s1 | X 18.75 Y +7.56 | 32 | #14 (75.06) | dX −1.3 dY −0.1 | 19.3 mm | #16 (70.75) ⚠ | 183.9–187.8 | [mp4](images/mirobot/red_seed1_pickup_sim.mp4) · [gcode](../../trajectories/2026_10_11-w6-pickup-red-s1-e5.gcode) |
| 9 | green s1 | X 23.87 Y −1.65 | 31 | #13 (75.62) | dX −0.7 dY +0.1 | 19.9 mm | #15 (72.28) | 237.8–238.5 | [mp4](images/mirobot/green_seed1_pickup_sim.mp4) · [gcode](../../trajectories/2026_10_11-w6-pickup-green-s1-e5.gcode) |
| 10 | blue s0 | X 17.28 Y −8.26 | 34 | #15 (75.20) | dX −1.1 dY +0.3 | 19.5 mm | #18 (69.80) ⚠ | 167.6–173.7 | [mp4](images/mirobot/blue_seed0_pickup_sim.mp4) · [gcode](../../trajectories/2026_10_11-w6-pickup-blue-s0-e5.gcode) |
| 11 | blue s1 | X 18.04 Y −6.04 | 33 | #14 (74.57) | dX −1.3 dY +0.2 | 18.9 mm | #17 (70.72) ⚠ | 176.8–180.7 | [mp4](images/mirobot/blue_seed1_pickup_sim.mp4) · [gcode](../../trajectories/2026_10_11-w6-pickup-blue-s1-e5.gcode) |

- **닫기 직전 줄**: 이 줄 다음에 `M4 S60`이 있다. Z는 G-code에 적힌 플랜지(손목 끝) 높이(mm)다
- **손 − 블록**: 닫기 직전 줄의 손(파지점 = 플랜지 + 공구 벡터) X·Y에서 블록 중심을 뺀 값이다. 파일 자체의 값이라 이만큼은 변환 오차가 아니다
- **열린 집게 끝 높이**: 닫기 직전 줄에서 열린 집게 끝이 작업대에서 얼마나 떠 있는지 예상한 값이다. 플랜지 Z − 55.7 mm로 계산했다(W5 실측 `Zt`, 연 집게 끝이 작업대에 닿는 플랜지 Z). 실물 20 mm 블록의 윗면 높이와 거의 같다
- **가장 낮은 줄**: 닫은 뒤 손이 더 내려간 가장 낮은 점이다. ⚠는 Z 66–71 mm 경고 구간이다(blue s0은 #17–#19 세 줄). 경고만 하고 보낸다. 하한 66 mm 아래 줄은 없다
- **잡는 동안 손 X**: `grasp` 단계 줄들의 손 X 범위다. 안쪽 세 자리(red s1, blue s0, blue s1)는 3.8–6.1 mm 움직인다


<a name="doc-mirobot-pickup--4-자리별-장면"></a>

### 4. 자리별 장면

왼쪽 사진은 Mirobot이 집게를 닫기 직전 줄에 해당하는 순간이다. 실물에서 그 줄에서 멈췄을 때와 나란히 비교한다.
오른쪽 GIF는 전체 동작이다. 시간과 글자는 mp4와 같고, 크기만 384 px, 10 FPS로 줄였다(2 step마다 1장).


<a name="doc-mirobot-pickup--측정-13-red-s2--종이-x-1979-y-466-cm"></a>

#### 측정 1–3. red s2 — 종이 X 19.79 Y −4.66 cm

닫기 직전 줄 #13 (Z 75.06) · 손 − 블록 dX −1.1 dY +0.1 mm · 가장 낮은 줄 #15 (Z 71.57) · [mp4](images/mirobot/red_seed2_pickup_sim.mp4) · [G-code](../../trajectories/2026_10_11-w6-pickup-red-s2-e5.gcode)

| 닫기 직전 — `[13/31]` 다음에 `M4 S60` | 전체 동작 (GIF) |
| --- | --- |
| ![red seed 2 집게를 닫기 직전](images/mirobot/red_seed2_pickup_close.png) | ![red seed 2 pick up 전체 동작](images/mirobot/red_seed2_pickup_sim.gif) |


<a name="doc-mirobot-pickup--측정-4-green-s2--종이-x-2514-y-708-cm"></a>

#### 측정 4. green s2 — 종이 X 25.14 Y +7.08 cm

닫기 직전 줄 #14 (Z 75.74) · 손 − 블록 dX −0.8 dY −0.1 mm · 가장 낮은 줄 #17 (Z 72.32) · [mp4](images/mirobot/green_seed2_pickup_sim.mp4) · [G-code](../../trajectories/2026_10_11-w6-pickup-green-s2-e5.gcode)

| 닫기 직전 — `[14/33]` 다음에 `M4 S60` | 전체 동작 (GIF) |
| --- | --- |
| ![green seed 2 집게를 닫기 직전](images/mirobot/green_seed2_pickup_close.png) | ![green seed 2 pick up 전체 동작](images/mirobot/green_seed2_pickup_sim.gif) |


<a name="doc-mirobot-pickup--측정-5-blue-s2--종이-x-2581-y-841-cm"></a>

#### 측정 5. blue s2 — 종이 X 25.81 Y −8.41 cm

닫기 직전 줄 #14 (Z 75.62) · 손 − 블록 dX −0.8 dY +0.1 mm · 가장 낮은 줄 #16 (Z 72.34) · [mp4](images/mirobot/blue_seed2_pickup_sim.mp4) · [G-code](../../trajectories/2026_10_11-w6-pickup-blue-s2-e5.gcode)

| 닫기 직전 — `[14/32]` 다음에 `M4 S60` | 전체 동작 (GIF) |
| --- | --- |
| ![blue seed 2 집게를 닫기 직전](images/mirobot/blue_seed2_pickup_close.png) | ![blue seed 2 pick up 전체 동작](images/mirobot/blue_seed2_pickup_sim.gif) |


<a name="doc-mirobot-pickup--측정-6-red-s0--종이-x-2710-y-233-cm"></a>

#### 측정 6. red s0 — 종이 X 27.10 Y −2.33 cm

닫기 직전 줄 #14 (Z 74.81) · 손 − 블록 dX −0.9 dY +0.1 mm · 가장 낮은 줄 #17 (Z 72.47) · [mp4](images/mirobot/red_seed0_pickup_sim.mp4) · [G-code](../../trajectories/2026_10_11-w6-pickup-red-s0-e5.gcode)

| 닫기 직전 — `[14/32]` 다음에 `M4 S60` | 전체 동작 (GIF) |
| --- | --- |
| ![red seed 0 집게를 닫기 직전](images/mirobot/red_seed0_pickup_close.png) | ![red seed 0 pick up 전체 동작](images/mirobot/red_seed0_pickup_sim.gif) |


<a name="doc-mirobot-pickup--측정-7-green-s0--종이-x-2232-y-136-cm"></a>

#### 측정 7. green s0 — 종이 X 22.32 Y +1.36 cm

닫기 직전 줄 #13 (Z 75.35) · 손 − 블록 dX −1.0 dY −0.1 mm · 가장 낮은 줄 #15 (Z 72.14) · [mp4](images/mirobot/green_seed0_pickup_sim.mp4) · [G-code](../../trajectories/2026_10_11-w6-pickup-green-s0-e5.gcode)

| 닫기 직전 — `[13/31]` 다음에 `M4 S60` | 전체 동작 (GIF) |
| --- | --- |
| ![green seed 0 집게를 닫기 직전](images/mirobot/green_seed0_pickup_close.png) | ![green seed 0 pick up 전체 동작](images/mirobot/green_seed0_pickup_sim.gif) |


<a name="doc-mirobot-pickup--측정-8-red-s1--종이-x-1875-y-756-cm"></a>

#### 측정 8. red s1 — 종이 X 18.75 Y +7.56 cm

닫기 직전 줄 #14 (Z 75.06) · 손 − 블록 dX −1.3 dY −0.1 mm · 가장 낮은 줄 #16 (Z 70.75) ⚠ · [mp4](images/mirobot/red_seed1_pickup_sim.mp4) · [G-code](../../trajectories/2026_10_11-w6-pickup-red-s1-e5.gcode)

| 닫기 직전 — `[14/32]` 다음에 `M4 S60` | 전체 동작 (GIF) |
| --- | --- |
| ![red seed 1 집게를 닫기 직전](images/mirobot/red_seed1_pickup_close.png) | ![red seed 1 pick up 전체 동작](images/mirobot/red_seed1_pickup_sim.gif) |


<a name="doc-mirobot-pickup--측정-9-green-s1--종이-x-2387-y-165-cm"></a>

#### 측정 9. green s1 — 종이 X 23.87 Y −1.65 cm

닫기 직전 줄 #13 (Z 75.62) · 손 − 블록 dX −0.7 dY +0.1 mm · 가장 낮은 줄 #15 (Z 72.28) · [mp4](images/mirobot/green_seed1_pickup_sim.mp4) · [G-code](../../trajectories/2026_10_11-w6-pickup-green-s1-e5.gcode)

| 닫기 직전 — `[13/31]` 다음에 `M4 S60` | 전체 동작 (GIF) |
| --- | --- |
| ![green seed 1 집게를 닫기 직전](images/mirobot/green_seed1_pickup_close.png) | ![green seed 1 pick up 전체 동작](images/mirobot/green_seed1_pickup_sim.gif) |


<a name="doc-mirobot-pickup--측정-10-blue-s0--종이-x-1728-y-826-cm"></a>

#### 측정 10. blue s0 — 종이 X 17.28 Y −8.26 cm

닫기 직전 줄 #15 (Z 75.20) · 손 − 블록 dX −1.1 dY +0.3 mm · 가장 낮은 줄 #18 (Z 69.80) ⚠ · [mp4](images/mirobot/blue_seed0_pickup_sim.mp4) · [G-code](../../trajectories/2026_10_11-w6-pickup-blue-s0-e5.gcode)

| 닫기 직전 — `[15/34]` 다음에 `M4 S60` | 전체 동작 (GIF) |
| --- | --- |
| ![blue seed 0 집게를 닫기 직전](images/mirobot/blue_seed0_pickup_close.png) | ![blue seed 0 pick up 전체 동작](images/mirobot/blue_seed0_pickup_sim.gif) |


<a name="doc-mirobot-pickup--측정-11-blue-s1--종이-x-1804-y-604-cm"></a>

#### 측정 11. blue s1 — 종이 X 18.04 Y −6.04 cm

닫기 직전 줄 #14 (Z 74.57) · 손 − 블록 dX −1.3 dY +0.2 mm · 가장 낮은 줄 #17 (Z 70.72) ⚠ · [mp4](images/mirobot/blue_seed1_pickup_sim.mp4) · [G-code](../../trajectories/2026_10_11-w6-pickup-blue-s1-e5.gcode)

| 닫기 직전 — `[14/33]` 다음에 `M4 S60` | 전체 동작 (GIF) |
| --- | --- |
| ![blue seed 1 집게를 닫기 직전](images/mirobot/blue_seed1_pickup_close.png) | ![blue seed 1 pick up 전체 동작](images/mirobot/blue_seed1_pickup_sim.gif) |


<a name="doc-mirobot-pickup--5-측정할-때-볼-것"></a>

### 5. 측정할 때 볼 것

1. **X·Y**: 닫기 직전 줄에서 멈춘 상태(Enter를 누르기 전)로, 열린 집게 가운데와 블록 중심의 차이를 잰다. 3장의 "손 − 블록"(모두 −X 쪽 0.7–1.3 mm)을 빼고 본다
2. **Z**: 같은 줄에서 열린 집게 끝의 작업대 위 높이를 잰다. 3장의 "열린 집게 끝 높이"(18.9–20.0 mm)와 비교한다
3. **집기**: 닫은 뒤 블록이 밀린 방향과 양, 들어 올렸는지를 본다
4. **닫은 뒤 더 내려감**: 닫은 뒤 2–3.5 mm 더 내려갔다가 올라온다(seed 2 red 실물에서 봄). 견본의 `grasp` 단계에 있는 움직임이다
5. **안쪽 세 자리**: 잡는 동안 파일이 손을 X로 3.8–6.1 mm 움직인다. 블록이 X로 밀려도 변환보다 견본의 움직임 때문일 수 있다


<a name="doc-mirobot-pickup--6-실물-결과"></a>

### 6. 실물 결과

종이 격자는 1 cm라 집게 중심은 가장 가까운 격자점으로 읽는다(±5 mm).

| 측정 | 자리 | 날짜 | 집었나 | 닫기 직전 X·Y 차이 (mm) | 집게 끝 높이 (mm) | 블록이 밀린 방향·양 | 메모 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | red s2 | 10/11 | 집어 듦 | | | 가운데를 문다 | 공구 오프셋 고치기 전에는 약 15 mm 앞에서 닫혀 놓쳤다 |
| 2 | red s2 | | | | | | |
| 3 | red s2 | | | | | | |
| 4 | green s2 | 10/11 | 집어 듦 | 집게 (25, 7) cm, 기대와 같음 | | 가운데를 문다 | |
| 5 | blue s2 | 10/11 | 집어 듦 | | | 받침대 쪽으로 약 5 mm (2회 같은 방향) | 명령은 블록 표시에서 1.5 mm 안. 가장 멀리 뻗는 자리(플랜지 수평 257 mm). seed 0 red로 원인을 가른다 |
| 6 | red s0 | | | | | | |
| 7 | green s0 | | | | | | |
| 8 | red s1 | | | | | | |
| 9 | green s1 | | | | | | |
| 10 | blue s0 | | | | | | |
| 11 | blue s1 | | | | | | |


<a name="doc-mirobot-pickup--7-다시-만드는-법"></a>

### 7. 다시 만드는 법

G-code (저장소 루트, conda를 끈 셸, Python 3.9 이상):

```bash
cosmos-policy/.venv/bin/python -m tools.poses_to_gcode --poses docs/W6/poses/pickup-red-s0.jsonl \
    --scale 0.663 --every 5 --gripper --out trajectories/2026_10_11-w6-pickup-red-s0-e5.gcode
cosmos-policy/.venv/bin/python -m tools.run_gcode trajectories/2026_10_11-w6-pickup-red-s0-e5.gcode --dry-run
```

영상은 서버 conda `libero`에서 견본 action을 [rgb_blocks/preview.py](rgb_blocks/preview.py)의 `create_env`로 다시 실행해 만들었다.
frame 하나를 `ffmpeg` 한 번에 넣어 mp4(`libx264 -crf 20`, 20 FPS)와 GIF(10 FPS, 384 px, 128색 palette)를 함께 만들고,
닫기 직전 step의 frame은 PNG로 저장했다. 이 영상 스크립트는 아직 저장소에 넣지 않았다.

견본이 다시 만들어지면(블록 크기·잡는 높이 변경) 같은 seed라도 블록 자리가 바뀐다. 그때는 G-code·영상·이 문서의 3·4장을 다시 만든다.

---

<a name="doc-panda-replay"></a>

## W6 Panda 동작 재생과 Mirobot 좌표 변환


> **기록** · 확인 2026-10-09 · 기준 W6 손 좌표 견본 18개, `tools/poses_to_gcode.py`
> Panda 동작의 재생 결과와 LIBERO 좌표를 Mirobot 명령으로 바꾼 방법을 정리했다.


<a name="doc-panda-replay--1-실험-목적"></a>

### 1. 실험 목적

LIBERO에서 Panda가 블록을 잡는 동작을 Mirobot으로 옮기려면, 먼저 Panda 손이 어디로 움직였는지 알아야 한다. 그래서 동작을 실행하면서 매 step의 손 위치와 방향을 파일로 저장했다.

저장한 action을 같은 장면에서 다시 실행해 원래 손 위치와 방향이 재현되는지 확인했다. 또 저장된 LIBERO 좌표를 Mirobot 좌표로 변환하고, 로봇에 보낼 G-code를 만들었다.


<a name="doc-panda-replay--2-저장한-값과-비교-방법"></a>

### 2. 저장한 값과 비교 방법

Panda의 action은 한 step에 넣는 7개 값으로 이루어진 제어 입력이다. 앞의 세 값은 이동, 다음 세 값은 회전, 마지막 값은 집게 개폐에 사용한다. 마지막 값이 −1이면 열고, +1이면 닫는다.

Panda 동작을 재생하는 이유는 처음 실행할 때 저장한 Action을 다시 실행해도 동일한 손 위치, 자세와 Goal 결과가 나오는지 검증하기 위해서 -> Panda 동작 재현이 가능한 지 확인하기 위함.

① Panda 최초 실행
Action 실행 → 손 위치·자세 기록

② Panda 재생 및 비교
동일한 Action 재실행 → 원래 기록과 비교

③ Mirobot 좌표 변환
검증한 Panda 손 좌표 → Mirobot G-code 생성

이동·회전 action은 컨트롤러에 주는 입력이다. 실제 손 좌표는 action을 시뮬레이터에서 실행한 뒤 읽었다. 재생할 때도 같은 action을 넣고, 실행 후 얻은 좌표를 원래 기록과 비교했다.

```text
원래 실행:  action → Panda 시뮬레이션 → 손 위치·자세 기록
재생 실행:  같은 action → 새 Panda 시뮬레이션 → 손 위치·자세 기록
                                            ↓
                              같은 action 순번의 두 결과 비교
```

한 step은 action을 한 번 넣고 결과를 받는 단위다. 첫 action부터 1, 2, 3으로 센다. `seed`는 무작위 블록 배치를 다시 만드는 데 쓰는 번호다. `BDDL` 파일에는 장면에 놓을 물체와 배치 범위, 과제 성공 조건이 들어 있다.

손 위치는 LIBERO 장면 전체를 기준으로 한 `(x, y, z)`이며 단위는 m다. 두 위치 사이의 직선거리를 구해 mm로 바꿨다.

```text
위치 차이(mm) = 1000 × √[(x재생 − x원래)² + (y재생 − y원래)² + (z재생 − z원래)²]
```

시작 위치와 매 step의 위치를 모두 비교했다. 시작부터 손이 1 cm 옆에 있는 경우에는 step 사이의 이동량만 비교하면 차이를 놓칠 수 있다.

이 문서에서 **자세**는 손이 향하는 방향을 뜻한다. 파일에는 방향을 쿼터니언이라는 네 숫자로 저장한다. 비교할 때는 한 방향을 다른 방향과 겹치도록 돌리는 데 필요한 최소 각도를 구했다. 예를 들어 자세 차이가 0.004°라면 두 손의 방향이 그만큼 다르다는 뜻이다. 쿼터니언 `q`와 `−q`는 같은 방향을 나타내므로 부호만 다른 경우는 0°로 처리했다.

s## 3. LIBERO 좌표를 Mirobot 좌표로 바꾼 방법

변환에는 [`tools/poses_to_gcode.py`](../../tools/poses_to_gcode.py)를 사용했다. 입력 파일에서 손 위치인 `eef_pos`와 방향인 `eef_quat_xyzw`를 읽어 Mirobot의 `G0 X Y Z A B C` 명령으로 바꾼다. 이런 형태로 로봇에 이동과 집게 개폐를 지시하는 명령을 G-code라고 한다. `X Y Z`는 위치(mm), `A B C`는 x·y·z축 회전각(°)이다.


<a name="doc-panda-replay--31-두-로봇에서-어느-점을-맞췄나"></a>

#### 3.1 두 로봇에서 어느 점을 맞췄나
파지점끼리 먼저 맞추는 이유는 Panda와 Mirobot의 집게 길이가 다르고, 실제로 물체를 잡는 위치는 플랜지가 아니라 파지점이기 때문

**파지점**은 집게가 물체를 무는 손가락 사이의 기준점이다. **플랜지**는 집게를 장착하는 손목 끝의 면이다. LIBERO의 `robot0_eef_pos`는 파지점 위치이고, Mirobot의 `G0 X Y Z`는 플랜지 위치를 받는다.

따라서 먼저 두 로봇의 파지점을 맞추고, 마지막에 Mirobot 파지점을 플랜지 좌표로 바꿨다. 이번에 사용한 기준점은 다음과 같다.

| 기준점 | 위치 | 단위 |
| --- | --- | --- |
| Panda 시작 파지점 | `(-0.208464661, 0, 1.173279476)` | m |
| Mirobot 홈 플랜지 | `(198.67, 0, 230.72)` | mm |
| Mirobot 홈 파지점 | `(198.67, 0, 175.72)` | mm |

Panda 시작값은 입력 파일 첫 줄의 `meta.start_eef_pos`에서 읽었다. Mirobot 홈은 로봇이 기준 위치로 돌아가는 초기화 과정인 호밍 후의 보고값을 사용했다. Mirobot의 플랜지와 파지점 사이 길이를 55 mm로 두었으므로, 수직인 홈 자세에서 파지점 Z는 `230.72 − 55 = 175.72 mm`다.


<a name="doc-panda-replay--32-시작점에서-움직인-거리를-옮겼다"></a>

#### 3.2 시작점에서 움직인 거리를 옮겼다

두 로봇은 좌표 원점이 다르다. LIBERO의 좌표를 그대로 1,000배 하면 단위만 mm로 바뀌고 원점 차이는 남는다. 그래서 **Panda 시작점에서 이동한 거리**를 구해 Mirobot 홈 파지점에 더했다.

앞·뒤, 좌·우, 위·아래 축 방향은 두 로봇이 같아서 축을 교환하거나 부호를 뒤집는 과정은 없다([축 확인 기록](../W3/README.md#doc-libero-axes)). 세 축에 같은 식을 적용했다.

```text
Mirobot 파지점(mm)
  = Mirobot 홈 파지점(mm)
    + (현재 Panda 파지점 − Panda 시작 파지점)(m) × 1000 × 0.663
```

`1000`은 m를 mm로 바꾸는 값이고, `0.663`은 각 로봇이 시작점에서 작업대까지 내려가는 거리를 맞추기 위해 정한 배율이다. 예를 들어 Panda가 시작점에서 100 mm 앞으로 움직이면 Mirobot은 홈 파지점에서 66.3 mm 앞으로 움직인다. 회전각에는 이 배율을 곱하지 않았다.

배율은 집게가 작업대에 닿는 높이를 측정해서 구했다. Mirobot은 열린 집게가 닿을 때 플랜지 Z가 55.715 mm였다. Panda는 시작 파지점에서 작업대에 닿는 파지점까지 264.07 mm 내려갔다([높이 측정 기록](../W5/README.md#doc-table-alignment)).

```text
배율 = (Mirobot 홈 플랜지 Z − 작업대에 닿을 때 플랜지 Z) / Panda가 내려간 거리
     = (230.72 − 55.715) / 264.07
     ≈ 0.6627 → 0.663
```

코드의 기본 배율은 아직 `1.0`이므로 실행할 때 `--scale 0.663`을 넣었다.


<a name="doc-panda-replay--33-손-방향을-mirobot-회전각으로-바꿨다"></a>

#### 3.3 손 방향을 Mirobot 회전각으로 바꿨다

LIBERO는 손 방향을 쿼터니언 `(qx, qy, qz, qw)`로 기록한다. 변환 코드에서는 `(qw, qx, qy, qz)` 순서를 쓰므로 먼저 순서를 바꿨다.

두 로봇은 손이 아래를 향하는 자세를 다른 숫자로 표현한다. Mirobot은 `A=0, B=0, C=0`이고, LIBERO는 x축으로 180° 회전한 자세다. 같은 방향을 나타내도록 이 차이를 보정한 뒤, Mirobot의 회전각 세 개로 바꿨다.

```python
q_libero = quat_xyzw_to_wxyz(eef_quat_xyzw)  # 저장 순서 변경
q_mirobot = libero_to_mirobot_quat(q_libero) # 두 로봇의 방향 표현 맞추기
A, B, C = quat_to_euler_xyz_deg(q_mirobot)   # 회전각(도)으로 변환
```

`libero_to_mirobot_quat` 안에서는 `q_mirobot = q_libero ⊗ F⁻¹`을 계산한다. `F`는 x축 180° 회전, `F⁻¹`은 그 역회전이며, `⊗`는 두 회전을 합치는 쿼터니언 곱이다. 이렇게 얻은 `A B C`는 고정된 x→y→z축 순서의 오일러각이다. 구현은 [`common/rotation.py`](../../common/rotation.py)에 있다.

이번 변환은 기록된 방향을 그대로 옮기는 `--orientation absolute`를 사용했다. Panda 시작 손이 약 3.3° 기울어 있어, 시작 파지점이 Mirobot 홈 파지점에 대응하더라도 플랜지 위치와 회전각은 홈값에서 조금 달라진다.

**역회전 F⁻¹을 곱하는 이유**

LIBERO(Panda)와 Mirobot은 손이 아래를 향하는 동일한 자세를 서로 다른 회전값으로 표현한다. LIBERO에서는 x축으로 180° 회전한 자세이고, Mirobot에서는 A=0°, B=0°, C=0°이다.

F는 두 로봇의 기본 손 자세 사이에 존재하는 x축 180° 회전 차이이다. LIBERO의 회전값에는 이 차이가 포함되어 있으므로, Mirobot 기준의 회전값을 구하려면 역회전 F⁻¹을 곱해 기존 회전 차이를 상쇄해야 한다.

q_libero = q_mirobot ⊗ F
q_libero ⊗ F⁻¹ = q_mirobot ⊗ F ⊗ F⁻¹

F ⊗ F⁻¹ = I이므로,

q_mirobot = q_libero ⊗ F⁻¹

여기서 I는 회전하지 않은 상태를 나타내는 항등 회전이다. 즉, 역회전을 적용해 LIBERO와 Mirobot의 기본 자세 차이를 제거하는 것이다.

이번에 사용한 F는 x축 180° 회전이므로 F와 F⁻¹은 동일한 물리적 회전을 나타낸다. 또한 쿼터니언 곱은 교환법칙이 일반적으로 성립하지 않으므로, 코드에서 정의한 회전 합성 순서에 따라 F⁻¹을 오른쪽에 곱해야 한다.

**X축으로 180도 회전**
X축은 유지하면서 Y축과 Z축 방향을 반대로 뒤집는 회전, LIBERO의 각도 표현 방식이다.


<a name="doc-panda-replay--34-파지점을-플랜지-좌표로-바꿨다"></a>

#### 3.4 파지점을 플랜지 좌표로 바꿨다

Mirobot에 보낼 좌표는 파지점에서 손목 방향으로 55 mm 떨어진 집게 장착면의 위치다. 손이 수직이면 Z에 55 mm를 더하면 된다. 손이 기울어져 있으면 집게 길이가 x·y 방향에도 영향을 주므로, 벡터의 방향을 바꾸는 회전행렬을 사용해 그 방향을 구했다.

```text
u = 플랜지에서 손가락 쪽을 향하는 길이 1의 방향 벡터
Mirobot 플랜지(mm) = Mirobot 파지점(mm) − 55 × u
```

수직일 때 `u = (0, 0, −1)`이므로 플랜지 Z가 파지점보다 55 mm 높아진다. 코드에서는 [`common/workspace.py`](../../common/workspace.py)의 `mirobot_grip_to_flange_mm`이 이 계산을 한다.

실제 코드의 공통 변환 함수는 Panda 플랜지를 입력으로 받는다. 그래서 `poses_to_gcode.py`는 파지점에서 Panda 공구 길이 97 mm를 되짚어 플랜지를 구하고, 공통 함수 안에서 다시 파지점으로 내려온다. 이번 `--point grip` 계산에서는 이 두 과정이 상쇄되고, 파지점의 변위가 그대로 사용된다.


<a name="doc-panda-replay--35-저장된-좌표로-계산한-예시"></a>

#### 3.5 저장된 좌표로 계산한 예시

[`pickup-red-s2.jsonl`](poses/pickup-red-s2.jsonl)의 **step 65**, 집게를 닫고 있는 구간을 10/9에 다시 변환했다. 아래 입력은 읽기 쉽게 반올림해 적었고, 계산에는 파일의 원래 값을 사용했다.

```text
Panda 시작 파지점(m) = (-0.208465,  0.000000, 1.173279)
step 65 파지점(m)    = (-0.235355, -0.071490, 0.933421)
시작점에서 변위(m)   = (-0.026891, -0.071490, -0.239858)
```

이 변위에 `1000 × 0.663`을 곱하고 Mirobot 홈 파지점에 더했다.

```text
X = 198.67 + (-0.026890752 × 1000 × 0.663) = 180.841 mm
Y =   0.00 + (-0.071490376 × 1000 × 0.663) = -47.398 mm
Z = 175.72 + (-0.239858494 × 1000 × 0.663) =  16.694 mm
```

이 좌표는 아직 Mirobot **파지점**이다. 같은 step의 LIBERO 쿼터니언은 `(0.999991002, 0.000985508, 0.004125828, −0.000056529)`이며 순서는 `xyzw`다. 앞의 자세 변환을 적용하면 `A=0.006°, B=−0.473°, C=0.113°`가 된다.

이 방향에서 파지점→플랜지 보정값은 `(-0.454, -0.007, +54.998) mm`다. 위 파지점 좌표에 더하고 소수 둘째 자리까지 적으면 다음 명령이 나온다.

```gcode
G0 X180.39 Y-47.40 Z71.69 A0.01 B-0.47 C0.11
```


<a name="doc-panda-replay--36-집게-명령과-변환-확인"></a>

#### 3.6 집게 명령과 변환 확인

집게는 `action[6]`의 부호가 바뀌는 지점에 `M4` 명령을 넣었다. 이 파일은 step 1 앞에 `M4 S40`(열기), step 60 앞에 `M4 S60`(닫기)이 들어간다. `--every 1`로 모든 step을 남겨 이동 명령 `G0`는 144줄이 나왔다.

변환한 red seed 2 파일을 `run_gcode --dry-run`으로 확인했을 때 Mirobot 원점에서의 수평 거리 `√(X²+Y²)`는 최대 202.6 mm, 플랜지 Z 최저는 71.7 mm였고 범위 경고는 없었다. 소수 둘째 자리로 저장한 명령을 LIBERO 좌표로 되돌렸을 때 최대 위치 차이는 **0.012 mm**였다. 역변환 후 LIBERO 좌표 차이에 `1000 × 0.663`을 곱해 Mirobot 이동 거리로 환산한 값이다.

역변환으로는 계산과 반올림을 확인했다. 실제 집게 길이가 코드의 55 mm와 다른 경우에는 같은 값을 양방향으로 쓰면서 차이가 상쇄된다. 실물 손끝 오차는 별도로 측정해야 한다.


<a name="doc-panda-replay--4-재생-비교-코드"></a>

### 4. 재생 비교 코드

[`tools/action_to_poses.py`](../../tools/action_to_poses.py)에 원래 기록과 재생 기록의 위치·자세 비교를 추가했다. `Goal`은 BDDL에서 정한 성공 조건의 `True/False` 판정이다.

- 첫 action 직전의 위치와 자세를 비교한다.
- 매 action의 위치 차이와 자세 차이에서 최대·평균·마지막 값을 구한다. 최대 차이가 생긴 action 번호도 남긴다.
- 처음 Goal이 나타나는 번호뿐 아니라, 각 action의 Goal 판정도 비교한다.
- 기록에 좌표나 Goal이 없으면 비교한 개수를 표시한다. 없는 값을 0 오차로 처리하지 않는다.
- `--max-steps`로 앞부분만 재생하면 그 구간만 비교한다.

비교 결과는 출력 JSONL의 `meta.replay_comparison`에 저장한다. JSONL은 한 줄마다 JSON 하나를 적는 파일 형식이고, 첫 줄의 `meta`에는 실행 조건이 들어 있다. 손 좌표 파일 형식은 `panda-poses/1`을 유지했다.

로컬 `libero` 환경의 Python 3.8에서도 실행되도록 필요한 시점에 시뮬레이터를 불러오게 하고, 이 도구에서 `common/`을 불러오는 부분을 없앴다. 블록 크기는 원래 기록에서 읽는다. 이웃 블록 배치를 바꾸는 `adjacent`·`sandwich`는 아직 초기 배치 복원을 지원하지 않아 재생을 막았다. 이번 실험은 기본 배치인 `scenario=none`, 블록 40 mm 조건으로 진행했다.


<a name="doc-panda-replay--5-재생-실험-결과"></a>

### 5. 재생 실험 결과

기존 [손 좌표 견본](#doc-poses-readme) 18개를 새 시뮬레이터에서 각각 재생했다. 빨강·초록·파랑 × seed 0–2 × 두 동작이다. 블록을 들어 올리는 `pickup`은 9개, 블록 위로 손을 뻗었다가 돌아오는 `reach`는 9개다.

| 항목 | 이번 실험 조건 |
| --- | --- |
| 실행 환경 | Windows, conda `libero`, Python 3.8.13 |
| 물리 시뮬레이터 | MuJoCo 2.3.7, robosuite 1.4.0 |
| 장면 | RGB 블록 40 mm, yaw 0°, `scenario=none` |
| 시작 | BDDL과 seed로 reset, 기록에 따라 추가 대기 action 0개 |
| 입력 | 원래 파일의 action을 기록된 순서대로 실행 |
| 재생 카메라 | 128×128, 실제 장면 사진은 별도 실행에서 512×512 |
| 비교 대상 | 시작 파지점 위치·자세, 매 action의 위치·자세·Goal |

**18개 파일의 2,358개 action을 모두 비교했고, Goal 판정이 다른 action은 없었다.** Pickup 9개는 Goal이 처음 나타나는 번호도 원래와 같았다. Reach는 블록을 들어 올리지 않는 동작이므로 Goal이 계속 `False`인 것이 정상이다.

| 파일 | action 수 | 최대 위치 차이 (mm) | 최대 자세 차이 (°) | 첫 Goal action |
| --- | ---: | ---: | ---: | ---: |
| pickup-red-s0 | 145 | 0.021258 | 0.001947 | 105 |
| pickup-red-s1 | 149 | 0.000432 | 0.0000363 | 108 |
| pickup-red-s2 | 144 | 0.000135 | 0.0000190 | 103 |
| pickup-green-s0 | 144 | 0.000189 | 0.0000202 | 103 |
| pickup-green-s1 | 144 | 0.044098 | 0.004200 | 103 |
| pickup-green-s2 | 146 | 0.000223 | 0.0000179 | 105 |
| pickup-blue-s0 | 151 | 0.000209 | 0.0000214 | 110 |
| pickup-blue-s1 | 147 | 0.000246 | 0.0000939 | 106 |
| pickup-blue-s2 | 149 | 0.000357 | 0.0000425 | 108 |
| reach-red-s0 | 115 | < 0.000001 | < 0.000001 | — |
| reach-red-s1 | 116 | < 0.000001 | < 0.000001 | — |
| reach-red-s2 | 112 | < 0.000001 | < 0.000001 | — |
| reach-green-s0 | 113 | < 0.000001 | < 0.000001 | — |
| reach-green-s1 | 113 | < 0.000001 | < 0.000001 | — |
| reach-green-s2 | 116 | < 0.000001 | < 0.000001 | — |
| reach-blue-s0 | 121 | < 0.000001 | < 0.000001 | — |
| reach-blue-s1 | 113 | < 0.000001 | < 0.000001 | — |
| reach-blue-s2 | 120 | < 0.000001 | < 0.000001 | — |

표의 `< 0.000001`은 차이가 그 값보다 작았다는 뜻이다. 시작 위치 차이는 모든 파일에서 0.000000001 mm보다 작았고, 시작 자세 차이도 0.000000001°보다 작았다.

가장 큰 차이는 `pickup-green-s1`에서 나왔다. 위치 최대는 **0.044098 mm, action 96**, 자세 최대는 **0.004200°, action 91**이었다. 이 파일의 평균 위치 차이는 0.017830 mm, 마지막 위치 차이는 0.043673 mm였다. 평균 자세 차이는 0.001701°, 마지막 자세 차이는 0.004171°였다.

![18개 재생에서 action 순번에 따른 위치·자세 차이](images/panda_replay/replay_pose_errors.png)

회색 선은 나머지 파일의 차이이고, 파란 선은 차이가 가장 컸던 `pickup-green-s1`이다. 위 그래프의 세로축에 적힌 `1e−2`는 눈금 4가 0.04 mm라는 뜻이다. 아래의 `1e−3`에서는 눈금 4가 0.004°다.

Green seed 1은 중간에 차이가 커졌고, 마지막에도 0.043673 mm가 남았다. 발생 원인은 추가 확인이 필요하다. 이번에 재생한 길이는 파일당 112–151 action이었다.

재생 오차의 허용 기준은 아직 정하지 않아 측정값을 그대로 기록했다.


<a name="doc-panda-replay--6-픽업-실행-장면"></a>

### 6. 픽업 실행 장면

아래는 red, seed 2를 `run_pickup`으로 실행한 장면이다. 사진은 시뮬레이터의 `agentview_image`를 512×512로 저장했다. 재생 오차 측정과는 별도로 실행했다.

| 시작: action 전 | 잡기: 누적 action 89 | 들어 올린 뒤: 누적 action 144 |
| --- | --- | --- |
| ![세 블록과 Panda 시작 상태](images/panda_replay/red_seed2_reset.png) | ![빨간 블록을 잡은 상태](images/panda_replay/red_seed2_grasp.png) | ![빨간 블록을 들어 올려 유지하는 상태](images/panda_replay/red_seed2_success.png) |

이 실행은 144 action 뒤 `pickup_success=True`였다. 블록 상승량은 0.1465 m였고, 양쪽 손가락의 파지가 확인됐다. 마지막 확인 구간 30 step 동안 Goal이 유지됐으며, 다른 두 블록도 제자리를 유지했다. 이 전체 성공 조건은 [PICKUP.md](#doc-rgb-blocks-pickup)에 정의되어 있다.

![빨간 블록 pick up 과정](images/panda_replay/red_seed2_pickup.gif)

GIF는 3 step마다 저장한 관측 49장을 약 7.5초로 재생한 영상이다. 동작 순서를 보여주기 위해 재생 속도를 정했다.

재생 18개는 손 위치·자세와 Goal을 비교했다. 양쪽 손가락의 파지와 주변 블록 이동까지 다시 확인한 것은 위 red seed 2 실행이다.


<a name="doc-panda-replay--7-실행-방법"></a>

### 7. 실행 방법


<a name="doc-panda-replay--71-좌표-변환"></a>

#### 7.1 좌표 변환

시뮬레이터를 켜지 않고 저장된 손 좌표 파일만으로 변환할 수 있다. 저장소 루트의 PowerShell에서 실행한다. 아래는 로컬 Python 3.12를 사용한 명령이다. Python 3.9 이상에서 실행할 수 있으며, conda `libero`의 Python 3.8과는 다른 셸을 쓴다.

```powershell
$env:PYTHONIOENCODING = 'utf-8'
py -3.12 -B -m tools.poses_to_gcode --poses docs/W6/poses/pickup-red-s2.jsonl --mapping home --point grip --orientation absolute --scale 0.663 --gripper --every 1 --out data/translate/w6-coordinate-check/pickup-red-s2.gcode --log-dir data/translate/w6-coordinate-check
py -3.12 -B -m tools.run_gcode data/translate/w6-coordinate-check/pickup-red-s2.gcode --dry-run
```

`--mapping home`은 Panda 시작 파지점을 Mirobot 홈 파지점에 대응시키는 옵션이다. `--point grip`은 파지점 기준, `--orientation absolute`는 기록된 손 방향을 옮기는 옵션이다. `--gripper`는 집게 개폐 명령을 넣고, `--every 1`은 모든 step을 남긴다.

출력 G-code와 step별 변환 기록은 `data/translate/w6-coordinate-check/`에 저장된다. `--dry-run`은 명령과 범위 경고를 확인하며 로봇에는 전송하지 않는다. 집게 명령이 포함된 파일의 실물 실행에는 `run_gcode --auto`를 사용한다.


<a name="doc-panda-replay--72-panda-동작-재생"></a>

#### 7.2 Panda 동작 재생

재생에는 W5에서 구성한 conda `libero` 환경과 WGL/DLL 설정을 사용한다. 처음 구성하는 경우에는 [W5 실행 절차](../W5/README.md#doc-newtaskbddl)를 따른다.

```powershell
$liberoPython = Join-Path $env:USERPROFILE 'anaconda3\envs\libero\python.exe'
$liberoEnvironment = Split-Path -Parent $liberoPython
$env:PATH = "$liberoEnvironment;$liberoEnvironment\Library\bin;$liberoEnvironment\Scripts;$env:PATH"
$env:MUJOCO_GL = 'wgl'
$env:NUMBA_DISABLE_JIT = '1'
$env:LIBERO_CONFIG_PATH = Join-Path $env:USERPROFILE '.libero'
$env:PYTHONIOENCODING = 'utf-8'

# 한 파일의 action을 다시 실행하고 원래 위치·자세와 비교
& $liberoPython -B -m tools.action_to_poses --log docs/W6/poses/pickup-green-s1.jsonl --res 128 --out data/poses/check-green-s1.jsonl

# 비교 계산과 누락 기록 처리 테스트
& $liberoPython -B -m unittest tests.test_action_to_poses
```

18개를 모두 다시 확인하려면 같은 환경에서 아래를 실행한다. 원래 견본을 덮어쓰지 않고 `data/poses/`에 재생 기록을 남긴다.

```powershell
Get-ChildItem -LiteralPath docs/W6/poses -Filter '*.jsonl' | Sort-Object Name | ForEach-Object {
    $replayOutput = Join-Path 'data/poses' ('check-' + $_.Name)
    & $liberoPython -B -m tools.action_to_poses --log $_.FullName --res 128 --out $replayOutput
    if ($LASTEXITCODE -ne 0) { throw "재생 실패: $($_.Name)" }
}
```

10/8에 비교 테스트 17개가 Python 3.8.13에서 통과했고, 변환·실행 도구를 포함한 전체 테스트 65개도 Python 3.12.10에서 통과했다. 재생 실험은 Python 3.8.13 환경에서 수행했다. 10/9에는 7.1절 명령으로 red seed 2 좌표 변환과 dry-run을 다시 확인했고, 재생 비교 테스트 17개도 Python 3.12.10에서 통과했다.


<a name="doc-panda-replay--8-추가로-확인할-것"></a>

### 8. 추가로 확인할 것

현재 견본 18개에서 Panda 동작을 재생해 위치·자세·Goal을 비교했고, 저장된 좌표를 Mirobot G-code로 변환했다. 다음에는 실물 Mirobot으로 실행해 블록 표시 위치와 손끝 사이의 거리, 집게 폭, 실제 파지 성공을 측정해야 한다.

이번 픽업은 시뮬레이터가 알려주는 블록 좌표를 사용했다. 영상에서 블록의 색과 위치를 판단하는 VLA 실행은 별도로 진행해야 한다. 더 긴 동작에서 오차가 쌓이는지, 블록을 돌려 놓거나 이웃 블록을 가까이 놓아도 잡을 수 있는지도 추가 실험이 필요하다.

실물 측정 후에는 [DIVISION.md](#doc-division) 4–6장대로 Panda의 잡는 높이와 블록 크기를 조정하고 손 좌표 파일을 다시 만든다.

---

<a name="doc-poses-readme"></a>

## 손 좌표 견본 Panda 쪽 → Mirobot 쪽


> **기록** · 만든 날 2026-10-08 · 확인 2026-10-09
> Mirobot 쪽이 바로 변환을 시작할 수 있도록 Panda 쪽이 올려 두는 손 좌표 JSONL(`panda-poses/1`)이다.
> 형식과 분업은 [../DIVISION.md](#doc-division) 3장·6장에 있다.
> 18개 견본의 재생 결과와 LIBERO → Mirobot 좌표 변환 예시는 [../PANDA_REPLAY.md](#doc-panda-replay)에 정리했다.


<a name="doc-poses-readme--1-파일"></a>

### 1. 파일

세 색 × seed 0–2 × 두 동작, 모두 18개다. 이름은 `<동작>-<색>-s<seed>.jsonl`이다. 파일 하나는 73–98 KB다.

- `pickup-*`: 블록 중심 +15 mm에서 잡아 15 cm 들어 올린다. 그리퍼 열기→닫기가 한 번 있다(`action[6]` −1 → +1)
- `reach-*`: 블록 위에서 손끝이 Mirobot 기준 작업대 위 30 mm에 멈췄다가 시작 자세로 돌아온다. 그리퍼는 계속 연다. 실물 1·2단계용이다

만든 설정: 블록 40 mm(`objects.py`), Mirobot 작업 영역 무작위 배치(`tasks/*.bddl`), 블록 회전 0°, 시나리오 없음.


<a name="doc-poses-readme--2-seed별-블록-위치--종이-표시"></a>

### 2. seed별 블록 위치 — 종이 표시

**같은 seed는 동작·색과 관계없이 배치가 같다**(6개 파일 모두 확인). 그래서 seed마다 종이 한 벌이면 된다.
값은 블록 중심의 **Mirobot 파지점 X·Y (mm)**다. meta `blocks_start_xyz_m`를 짝(Panda 시작 ↔ Mirobot 홈)·배율 0.663으로 옮겼다
(`common/workspace.py` `libero_to_mirobot_xyz_mm`). 실물 블록 한 변은 시뮬 40 mm × 0.663 ≈ 26.5 mm에 해당한다.

| seed | red | green | blue |
| --- | --- | --- | --- |
| 0 | X 256.0 Y −23.3 | X 208.2 Y 13.6 | X 157.8 Y −82.6 ⚠ |
| 1 | X 172.5 Y 75.6 | X 223.7 Y −16.5 | X 165.4 Y −60.4 ⚠ |
| 2 | X 182.9 Y −46.6 | X 236.4 Y 70.8 | X 243.1 Y −84.1 |

- ⚠ X 150–170은 작업대 높이에서 닿는지 **아직 실측하지 않은** 안쪽 끝이다(W5 TABLE_ALIGNMENT 6절). 처음 실물 시험은 seed 2부터 하는 것을 추천한다
- 종이 표시는 **Mirobot 원점(받침대 J1 중심)에서 자로 재서** 놓는다. 로봇을 그 자리로 보내서 표시하면 변환이 아니라 반복 정밀도만 잰다
- `blocks_start_xyz_m`의 z(0.93)는 reset 직후, 블록이 내려앉기 전 값이다. 쓰는 것은 x·y뿐이다


<a name="doc-poses-readme--3-시뮬-결과와-변환-확인-108"></a>

### 3. 시뮬 결과와 변환 확인 (10/8)

모든 파일을 `tools/poses_to_gcode.py --scale 0.663`(pickup은 `--gripper`) → `tools/run_gcode.py --dry-run`으로 확인했다.

| 파일 | step | 시뮬 결과 | 수평 최대 | Z 최저 | Z 66–71 mm 줄 |
| --- | ---: | --- | ---: | ---: | ---: |
| pickup-red-s0 / s1 / s2 | 145 / 149 / 144 | 성공, 0.144–0.147 m 상승 | 260.4 / 202.6 / 202.6 mm | 72.5 / 70.9 / 71.7 mm | 0 / 4 / 0 |
| pickup-green-s0 / s1 / s2 | 144 / 144 / 146 | 성공 | 209.4 / 226.2 / 248.7 mm | 72.2 / 72.3 / 72.3 mm | 0 |
| pickup-blue-s0 / s1 / s2 | 151 / 147 / 149 | 성공 | 202.6 / 202.6 / 259.1 mm | 70.1 / 70.9 / 72.4 mm | 11 / 4 / 0 |
| reach-* (9개) | 112–121 | 성공, 블록 위 수평 오차 0.1–0.5 mm | 202.6–260.1 mm | 83.4–85.4 mm | 0 |

- Z 하한(66 mm) 아래 줄은 18개 모두 없다. 경고 구간(66–71 mm) 줄은 pickup 3개에 있다(blue-s0 11줄, blue-s1·red-s1 4줄씩). 경고만 하고 보낸다
- 역변환 검산(파일 값으로 되돌린 손 좌표와 원래의 차이)은 최대 0.013 mm다(반올림 크기)
- 수평 202.6 mm는 시작 자세 쪽 값이다(블록이 홈 가까이 있을 때 그 값이 최대)
- pickup G-code는 `M4 S40`(시작)·`M4 S60`(잡을 때) 두 줄을 포함하므로 `run_gcode --auto`로만 실행한다


<a name="doc-poses-readme--4-쓰는-법--다시-만드는-법"></a>

### 4. 쓰는 법 · 다시 만드는 법

```bash
# Mirobot 쪽 — 저장소 루트, conda 를 끈 셸 (Python 3.9 이상 — conda libero 3.8 에서는 common/ import 가 실패한다)
cosmos-policy/.venv/bin/python -m tools.poses_to_gcode --poses docs/W6/poses/pickup-red-s2.jsonl --scale 0.663 --gripper --out trajectories/<이름>.gcode
cosmos-policy/.venv/bin/python -m tools.run_gcode trajectories/<이름>.gcode --dry-run

# Panda 쪽 — 다시 만들 때 (서버 conda libero)
python -B docs/W6/rgb_blocks/pickup.py --task red --mode pickup --seed 2 --log docs/W6/poses/pickup-red-s2.jsonl
```

잡는 높이나 블록 크기가 바뀌면(DIVISION 4장 ②③) Panda 쪽이 이 폴더를 다시 만들고 push한다. 형식은 그대로라 변환 코드는 고치지 않아도 된다.

---

<a name="doc-rgb-blocks-pickup"></a>

## Panda Pick up 구현 기록


> **진행 기록** · 시작 2026-10-06
> RGB 블록 Tabletop에서 Panda가 색상별 블록을 실제로 집어 들어 올리는 action과 성공 Goal을 구현한다.


<a name="doc-rgb-blocks-pickup--1-범위"></a>

### 1. 범위

- Task: `Pick up the red / green / blue block on the table.`
- 파이프라인([2026-10-05 회의](../meetings/2026-10-05.md))에서 **LIBERO / Panda Action 수행** 단계를 맡는다.
  다음 단계에서는 LIBERO 좌표(x, y, z)와 자세 값을 받아 Mirobot 좌표로 변환한다.
- 시작 시점 커밋 `6f64688`: 블록 등록, 색상별 BDDL, 브라우저 뷰어까지 완료한 상태.
  pick up action과 성공 Predicate는 아직 없다.


<a name="doc-rgb-blocks-pickup--2-시작-상태-확인-2026-10-06"></a>

### 2. 시작 상태 확인 (2026-10-06)

`test_rgb_blocks.py --task red --headless --steps 60 --size 512 --seed 0` 실행 결과:

| 항목 | 값 |
| --- | --- |
| 세 블록 `table_contact` | 모두 `true` |
| 초기 goal / 60 step 후 goal | `True` / `True` (배치 확인용 Goal이므로 정상) |
| 블록 중심 z (40 mm 블록) | 약 0.920 m → 테이블 윗면 약 0.90 m |


<a name="doc-rgb-blocks-pickup--21-블록-배치-조정-범위-2026-10-06-확인"></a>

#### 2.1 블록 배치 조정 범위 (2026-10-06 확인)

> **10/7 배치 변경**: 블록 자리를 Mirobot이 닿는 세 점으로 옮겼다가(±1.7 mm → ±10 mm), 같은 날 세 블록이 Mirobot 작업 영역 전체를
> 공유하고 색 순서도 무작위인 배치로 바꿨다.
> 아래 seed 표는 **변경 전 배치**의 값이다. 새 배치와 재검증은 [../CHECKLIST.md](#doc-checklist) 2절에 있다.

- 좌표: 테이블 중심이 (0, 0), 윗면 z = 0.90 m, 테이블 크기 x −0.5~0.5, y −0.6~0.6.
  Panda base는 (−0.66, 0, 0.912)이므로 x가 클수록 로봇에서 멀어진다.
- BDDL `:ranges (x1 y1 x2 y2)`는 **놓일 영역**이다. 영역 안 위치는 seed로 무작위 결정된다.

| seed (`--task red`) | red (x, y) | green | blue |
| --- | --- | --- | --- |
| 0 | (+0.013, −0.287) | (−0.093, +0.010) | (−0.204, +0.211) |
| 1 | (−0.172, −0.216) | (−0.059, −0.012) | (−0.188, +0.227) |
| 2 | (−0.149, −0.303) | (−0.093, −0.052) | (−0.177, +0.311) |

| 항목 | 조정 방법 |
| --- | --- |
| 영역 | BDDL `:ranges` — `tabletop.bddl`, `tasks/*.bddl` 4개를 함께 수정 |
| 정확한 위치 | 직접 지정 불가. 범위를 매우 좁게 잡으면 사실상 고정 (미검증) |
| 크기 | `objects.py` `BLOCK_SIZE_MM` (≤ 120 mm) |
| 회전 yaw | `objects.py` `self.rotation = (0, 0)`으로 고정. BDDL `:yaw_rotation`은 fixture에만 적용 |


<a name="doc-rgb-blocks-pickup--3-기존-pick-up-action-유무"></a>

### 3. 기존 Pick up action 유무

- LIBERO(robosuite)에는 "pick up" 같은 고수준 action이 **없다**.
  Panda가 받는 것은 매 step 입력하는 7차원 OSC_POSE action 하나다.
  - `[0:3]` EEF 위치 변화, `[3:6]` 회전 변화, `[6]` gripper (`-1` open, `+1` close)
- 따라서 pick up은 이 action을 여러 step 이어서 만드는 **scripted controller**로 구현한다.
- 참고 코드: W5 [`test_custom_task_variants.py`](../W5/custom_task_validation/test_custom_task_variants.py)
  `run_robot_attempt`의 task B(우유 잡아 들기).
  잡는 높이와 그리퍼 방향이 우유 기준이므로 블록에 맞게 수정해야 한다.


<a name="doc-rgb-blocks-pickup--4-결정-사항"></a>

### 4. 결정 사항


<a name="doc-rgb-blocks-pickup--41-성공-goal--a안-libero-기본-up-predicate-2026-10-06-결정"></a>

#### 4.1 성공 Goal — A안: LIBERO 기본 `Up` predicate (2026-10-06 결정)

| 안 | 내용 | 결과 |
| --- | --- | --- |
| **A** | BDDL Goal을 `(Up <color>_block_1)`로 둔다. grasp 여부는 스크립트에서 `_check_grasp`로 따로 확인한다. | **채택** |
| B | grasp 확인과 상대 높이를 묶은 새 predicate(`PickedUp` 등)를 등록한다. | 보류 (A가 동작한 뒤 필요하면 추가) |

A안을 고른 이유: LIBERO 코드를 수정하지 않고 Goal이 `False → True`로 바뀌는 것을 확인할 수 있다.

`Up` 정의(`LIBERO/libero/libero/envs/predicates/base_predicates.py`):

```python
class Up(BinaryAtomic):
    def __call__(self, arg1):
        return arg1.get_geom_state()["pos"][2] >= 1.0
```

- 높이 기준이 **절대값 z ≥ 1.0 m**다. 40 mm 블록은 중심을 약 **8 cm** 이상 들어 올려야 한다.
- 높이만 판정하므로 BDDL만 보면 "잡고 있는지"는 알 수 없다. → 스크립트에서 `_check_grasp`로 따로 확인한다.

**BDDL 동작 검증 (2026-10-06)**

`tasks/red.bddl`의 Goal만 `(And (Up red_block_1))`로 바꾼 사본을 scratchpad에 만들었다.
저장소 파일은 수정하지 않았다. W5 8.5의 직접 상태 변경 시험과 같은 방식으로 블록의 free joint z를 직접 바꿨다.

| 확인 | 결과 |
| --- | --- |
| parser 결과 `goal_state` | `[['up', 'red_block_1']]` |
| 초기 goal | `False` |
| 블록 z = 0.990 m | `False` |
| 블록 z = 1.010 m | `True` |

→ `Up`은 BDDL Goal에서 정상 동작한다.


<a name="doc-rgb-blocks-pickup--42-action-구조-2026-10-06-추천안으로-진행"></a>

#### 4.2 Action 구조 (2026-10-06, 추천안으로 진행)

구현을 먼저 끝내기로 하면서 아래 두 항목은 추천안으로 진행했다. 바꿔야 하면 다시 정한다.

- **마지막 상태: 들고 있는 상태로 종료.** 내려놓으면 블록이 테이블로 돌아가 `Up`이 다시 `False`가 된다.
- **EEF 자세 출력: stdout만.** 단계마다 위치 `xyz_m`와 자세 `rxyz_deg`를 출력하고 파일로 저장하지 않는다.
  `rxyz_deg`는 scipy `as_euler("xyz")`(extrinsic x→y→z, deg)다. Mirobot 변환 단계에서 각도 규약을 맞춰야 한다.

```text
settle   (20 step, gripper open)
approach 블록 중심 위 +0.15 m
lower    블록 중심 높이 (grip_site와 finger pad 높이가 거의 같음)
grasp    gripper close 30 step → _check_grasp 확인
lift     +0.15 m (블록 z 약 1.06 m)
verify   30 step 유지 — goal True, 계속 잡고 있는지 확인
```

- 그리퍼 자세는 top-down이고 `TOP_DOWN = [[0,1,0],[1,0,0],[0,0,-1]]`로 W5 task B와 같다.
  Panda reset 자세와 거의 같으며 손가락은 world y 방향으로 벌어진다. 블록 yaw가 0이므로 손가락이 블록 면과 나란하다.
- 제어 방식은 W5와 같은 feedback 제어다. `action[:3] = clip((목표 − EEF)/0.05, ±0.5)`, 회전은 rotvec 오차/0.5를 쓴다.
- 물체 위치나 관절 값은 직접 바꾸지 않는다. 오직 `env.step(action)`으로만 움직인다.


<a name="doc-rgb-blocks-pickup--43-성공-판정-2026-10-06"></a>

#### 4.3 성공 판정 (2026-10-06)

"지시한 색의 블록을 들어 올렸는가"를 아래 세 조건으로 판정한다.

| 조건 | 확인 위치 | 의미 |
| --- | --- | --- |
| `(Up <color>_block_1)` | BDDL Goal (`env.check_success()`) | 지시한 색 블록이 z ≥ 1.0 m |
| `_check_grasp(gripper, block)` | `pickup.py` | 그 블록을 그리퍼가 잡고 있음 |
| 나머지 두 블록의 `On ... region` | `pickup.py` | 다른 색 블록은 건드리지 않음 |

시작할 때 goal이 `False`여야 하고, verify 30 step 동안 계속 `True`여야 한다.


<a name="doc-rgb-blocks-pickup--5-구현-2026-10-06"></a>

### 5. 구현 (2026-10-06)

| 파일 | 변경 |
| --- | --- |
| [pickup.py](rgb_blocks/pickup.py) | **신규.** `run_pickup(env, obs, target, on_step=None)`과 CLI |
| [tasks/red·green·blue.bddl](rgb_blocks/tasks/) | Goal을 `(And (Up <color>_block_1))`로 교체 |
| [tasks.py](rgb_blocks/tasks.py) | 색상 task는 `goal_kind: "pickup"`, `pickup_implemented: True` |
| [preview.py](rgb_blocks/preview.py) `scene_state` | 배치 판정을 `:init` 조건으로 수행. goal `True`는 `scene`에서만 요구 |
| [test_rgb_blocks.py](rgb_blocks/test_rgb_blocks.py) | 배치는 `:init`으로 확인. pickup task는 시작 goal이 `False`인지 확인 |
| [browser_viewer.py](rgb_blocks/browser_viewer.py) | "배치 정상" 표시는 `placement_ok`를 기준으로 함. `--pickup` 모드 추가 (5.1) |
| [test_browser_viewer_http.py](rgb_blocks/test_browser_viewer_http.py) | `zero_actions_only: False`(pickup 모드)를 정상 상태로 인정. 모드가 다른 서버는 재사용하지 않음 (47 tests OK) |

실행:

```bash
source <USER_PATH>/miniforge3/etc/profile.d/conda.sh
conda activate libero
python -B <USER_PATH>/UROP/docs/W6/rgb_blocks/pickup.py --task red --seed 0
```

성공하면 exit 0, 실패하면 exit 1이다. 단계별 JSON 한 줄과 마지막 요약을 stdout에 출력한다.


<a name="doc-rgb-blocks-pickup--51-브라우저에서-pick-up-보기-2026-10-06"></a>

#### 5.1 브라우저에서 pick up 보기 (2026-10-06)

```bash
bash <USER_PATH>/UROP/docs/W6/rgb_blocks/run_browser.sh --task red --pickup
```

- `pickup.py`의 `run_pickup`을 `on_step` callback으로 연결했다. Panda가 움직이는 모든 step을 20 FPS 실시간으로 보여준다.
- seed → seed+1 → … 순서로 반복한다. 각 episode가 끝나면 결과 자세를 3초 보여준 뒤 다음 seed로 reset한다.
  같은 env에서 `env.seed(s); env.reset()`을 하면 처음 만든 env와 같은 배치가 나오는 것을 확인했다.
- 화면 아래에 episode, seed, phase, step, goal, 누적 성공 수, 직전 결과가 표시된다.
  터미널에는 단계별 JSON과 seed별 결과를 출력한다.
- **사용자 화면 확인 (2026-10-06)**: red에서 블록을 정상적으로 집었고, goal이 단계에 맞게 `False → True`로 바뀌는 것을 확인했다.
  green, blue도 정상 동작을 확인했다. 뷰어 실행 기록: green seed 0–4, blue seed 0–2 모두 성공.
- `--pickup` 없이 실행하면 기존처럼 Panda가 움직이지 않는 배치 확인 화면이다. `--pickup`은 red / green / blue에서만 쓸 수 있다.
- **10/7 조작판 추가** — 자동으로 seed를 넘기는 방식이 확인하기 불편하다는 요청에 따라 바꿨다.
  episode가 끝나면 멈추고, 일시정지·한 step 이동·슬라이더 되돌리기·seed 선택·자동 진행을 할 수 있다(README 1.1).
  지나간 장면은 지금 episode 것만 JPEG로 메모리에 둔다(한 episode 최대 약 700장).
  실제 시뮬레이션으로 확인한 것: 일시정지 중 2초 동안 장면 수가 그대로였다(계산 중이던 1 step은 반영된다).
  끝 장면에서 한 step 앞으로 가면 정확히 1장이 늘었다. seek 10 뒤 재생하면 저장된 장면을 20 FPS로 다시 보여 주며 따라잡는다.
  `run_seed`와 자동 진행으로 seed가 바뀐다. 뷰어 테스트는 57개다.
- **10/7 설정을 브라우저에서 고르기** — 서버는 옵션 없이 한 번 실행하고, 위쪽 설정 줄에서 task·동작(배치 확인/pick up/손 뻗기)·
  시나리오·seed를 골라 불러온다. task가 바뀔 때만 시뮬 스레드에서 환경을 닫고 새로 만든다. 측정해 보니 첫 장면까지 0.5–1.1초였다.
  배치 확인도 60 step episode가 되어 같은 조작판을 쓴다. 이미 떠 있는 서버를 다른 옵션으로 다시 실행하면 거부하지 않고 연결하며 안내한다.
  실제 시뮬레이션 확인: scene 배치 확인 → red pick up 성공(146 step) → red 손 뻗기 seed 2 성공(수평 0.4 mm, 손끝 29.9 mm)
  → green sandwich 실패(2.3 cm 위) → green 배치 확인 성공. 잘못된 조합(scene + pick up)은 400으로 거부된다. 뷰어 테스트는 58개다.
- **10/8 Windows 기본 실행을 서버와 통일** — `run_local.cmd`도 `browser_viewer.py`를 기본 실행한다.
  기존 OpenCV 창은 `-OpenCV`, 창 없는 배치 검증은 `-Headless`로 선택한다. 서버와 같은 최초 설정·포트·종료 옵션을 전달한다.
  Windows에서 닫힌 localhost 포트의 연결 거부가 약 2초 늦게 도착해 종료를 실패로 보고하던 문제도 수정했다.
  실제 로컬 검증: scene·blue Headless 각각 60 step 통과, 브라우저 설정 전환 후 red pick up seed 0 성공(145 step),
  별도 포트의 blue 손 뻗기 seed 0 성공(121 step), 512×512 MJPEG 디코딩 및 두 포트의 `-Stop` 종료 확인.
  green sandwich는 서버 기록과 같이 lower 단계에서 2.3 cm 위에 막혀 실패했다. HTTP 테스트는 Windows에서 60개 통과했다.
  초기 설정 문서의 경로 예시를 사용자 폴더의 Anaconda 기준으로 수정하고, 없는 Python·LIBERO 경로는 입력된 경로를 표시하도록 보완했다.
  이 PC의 기존 Anaconda `libero` 환경과 `.libero` 설정으로 `run_local.cmd -Setup`이 성공했으며,
  없는 예시 경로를 전달해 실패해도 정상 설정 파일을 덮어쓰지 않는 것을 확인했다.
- **10/6–10/7 페이지 오류 (바로잡음)** — 10/6 `--pickup` 상태 문구를 넣을 때 Python 문자열의 `\n`이
  JavaScript 따옴표 안에서 실제 줄바꿈이 되어, **페이지 스크립트 전체가 문법 오류로 멈췄다.**
  영상과 영상 위 글자는 보였지만 영상 아래 상태 문구는 "시뮬레이터 준비 중…"에서 갱신되지 않았을 것이다.
  고쳤고, 같은 종류의 오류를 잡는 테스트(`test_page_script_strings_do_not_span_lines`)를 넣었다.


<a name="doc-rgb-blocks-pickup--52-손-뻗기-모드와-기록-2026-10-07"></a>

#### 5.2 손 뻗기 모드와 기록 (2026-10-07)

- `--mode reach`: settle → approach → hover(손끝이 Mirobot 기준 작업대 위 30 mm) → 20 step 유지 → rise → 시작 자세로 return.
  성공 조건은 블록 위 수평 오차 < 5 mm, 어떤 블록에도 닿지 않음, 모든 블록이 제자리, Goal이 `False`로 끝남이다.
  seed 0에서 세 색 모두 성공했다(수평 오차 0.2–0.4 mm, 손끝 29.9–30.0 mm).
- `--log`: 번역기 입력용 JSONL. 형식과 Mirobot 변환 결과는 [../CHECKLIST.md](#doc-checklist) 3·4절에 있다.
- 공통 동작은 `PandaMover`로 묶었다. `run_pickup`의 동작과 결과는 바뀌지 않았다(red seed 0, 146 step).


<a name="doc-rgb-blocks-pickup--521-잡는-높이와-그리퍼-명령-2026-10-08"></a>

#### 5.2.1 잡는 높이와 그리퍼 명령 (2026-10-08)

- 팀 결정: 이번 주는 지금의 pick up을 Mirobot으로 옮겨 경향성을 본다(../CHECKLIST.md 0장).
- 잡는 높이를 블록 중심에서 **중심 +15 mm**로 올렸다. Mirobot 플랜지 Z 하한(66 mm) 때문이다. 세 색 × seed 0–19 60/60.
- Mirobot 그리퍼 명령(`M4 S40` 열기 / `M4 S60` 닫기)은 번역기 `--gripper`가 넣는다(../CHECKLIST.md 4절).


<a name="doc-rgb-blocks-pickup--53-블록이-가까이-붙은-상황-2026-10-07"></a>

#### 5.3 블록이 가까이 붙은 상황 (2026-10-07)

- 지금 pick up은 그리퍼 방향이 고정이다(손가락이 world y로 벌어짐). 옆 블록이 손가락 자리를 막는지 검사하지 않는다.
- LIBERO BDDL 배치는 블록을 외접원(반경 √2 × 20 mm)으로 보고 겹침을 검사한다. 그래서 중심 간격 56.6 mm(면 사이 16.6 mm)보다
  가깝게는 BDDL로 놓을 수 없다. `scenarios.py`는 reset 직후 이웃 블록을 대상 블록 y 방향 옆으로 한 번 옮긴다
  (W5 8.5 직접 상태 변경 시험과 같은 방식). `adjacent`는 한쪽, `sandwich`는 양쪽이다.
- "다른 블록 제자리" 판정은 시작 위치에서 1 cm 넘게 움직이지 않았는지로 본다. 시나리오에서는 이웃이 BDDL 영역 밖이라 `On` 검사를 하지 않는다.
- 결과 (seed 0):

| 간격 (면 사이) | 시나리오 | 결과 |
| --- | --- | --- |
| 2 mm | adjacent, sandwich × red/green/blue | 6개 모두 실패 — lower 단계에서 손가락이 이웃 블록에 걸려 2.0–2.5 cm 위에서 멈춤 |
| 20 mm (현재 기본값) | sandwich × green | 실패 — 2.3 cm 위에서 멈춤 (브라우저 확인) |

- **무작위 배치에서 자연히 나온 사례 (10/7)**: red seed 16. red (−0.2702, +0.133)와 green (−0.269, +0.067)이 y로 66 mm(면 사이 26 mm) 떨어져 있다.
  손가락이 green을 11 mm 밀었고 블록은 들어 올렸다. "다른 블록 1 cm 이내" 조건에 걸려 실패로 판정된다. 브라우저에서 red · pick up · seed 16으로 볼 수 있다.
- 대비하려면: 손가락 양쪽이 빈 방향(0° 또는 90°)을 골라 그리퍼를 돌려 잡기, 블록 회전 맞추기, 양쪽 다 막히면 밀어서 떼기.
  Mirobot에서 90° 돌리면 C ≈ 90°로 `run_gcode` 각도 경고선 30°를 넘는다(경고만). 9/14 회의의 "그리퍼도 기울고 돈다" 방향과 맞다.
  **아직 구현하지 않았다.**


<a name="doc-rgb-blocks-pickup--6-결과-2026-10-06"></a>

### 6. 결과 (2026-10-06)

`pickup.py`를 red / green / blue × seed 0–4로 15회 실행했다. **15/15 성공.**

| 항목 | 결과 |
| --- | --- |
| 초기 goal | 모두 `False` |
| grasp 확인 / verify 후에도 잡고 있음 | 모두 `True` / `True` |
| 들어 올린 높이 | 0.143–0.147 m |
| verify 30 step 동안 goal | 모두 계속 `True` |
| 다른 블록 배치 유지 | 모두 `True` |
| 총 step | 146–185 (20 Hz 기준 약 7–9초) |

**10/7 재검증 (새 배치)**: red / green / blue × seed 0–4, **15/15 성공**. 모두 146 step이고, 들어 올린 높이는 0.146–0.147 m다.

red seed 0 단계별 EEF (`xyz_m`, `rxyz_deg`):

| phase | step | EEF xyz (m) | Rx, Ry, Rz (deg) | 블록 z (m) | goal |
| --- | ---: | --- | --- | ---: | --- |
| settle | 20 | (−0.209, 0.000, 1.173) | (179.9, 0.0, 90.0) | 0.920 | False |
| approach | 57 | (0.016, −0.289, 1.073) | (−179.2, −0.5, 90.0) | 0.920 | False |
| lower | 23 | (0.012, −0.286, 0.924) | (179.9, 0.1, 90.0) | 0.920 | False |
| grasp | 30 | (0.014, −0.287, 0.921) | (−180.0, −0.1, 90.0) | 0.919 | False |
| lift | 25 | (0.011, −0.286, 1.066) | (179.6, 0.2, 90.0) | 1.064 | True |
| verify | 30 | (0.011, −0.286, 1.065) | (180.0, 0.0, 90.0) | 1.064 | True |

기존 검증 재실행: `test_rgb_blocks.py --headless --steps 60 --size 512 --seed 0`를 scene / red / green / blue로 모두 통과했다.
`scene`은 goal `True`를 유지했고, 색상 task는 goal `False`이면서 배치가 정상이었다.
`python -m unittest test_browser_viewer_http`는 45개 테스트를 모두 통과했다.


<a name="doc-rgb-blocks-pickup--7-한계와-나아갈-방향-2026-10-06"></a>

### 7. 한계와 나아갈 방향 (2026-10-06)

**한계**: 지금 pick up은 **어느 블록이 어떤 색이고 어디에 있는지 이미 아는 상태**에서 그 위치로 이동한다.
- 색: task 설정(`tasks.py`)에서 대상 물체 이름(`red_block_1`)을 받는다. 화면에서 빨간색을 찾는 것이 아니다.
- 좌표: 시뮬레이터 정답 좌표(`get_geom_state()["pos"]`, MuJoCo `body_xpos`)를 읽는다.
- 카메라 영상(`agentview_image`)은 화면 표시에만 쓰이고 pick up 판단에는 쓰이지 않는다.

**나아갈 방향**: 색과 좌표 정보 없이 **카메라 영상만으로 블록의 색과 좌표를 판단**하고 pick up을 수행한다.
실제 Mirobot 환경에는 정답 좌표가 없으므로 이 단계가 꼭 필요하다.


<a name="doc-rgb-blocks-pickup--8-다음-단계"></a>

### 8. 다음 단계

- [x] 뷰어로 기본 pick up 동작 확인 — red / green / blue 모두 정상 (2026-10-06)
- [x] README / AGENTS.md 갱신: `--pickup` 실행법, `Up` Goal, 시작 goal 해석 (2026-10-06)
- [ ] 아직 확인하지 않은 범위 (기본 pick up을 다듬은 뒤 진행)
      - 위치: 현재 region 밖, 로봇에서 먼 곳
      - 블록 회전(yaw) — 지금은 0°로 고정, 그리퍼 방향도 고정
      - 블록끼리 가까운 배치
      - 시뮬레이터 정답 좌표 대신 실제 단계에서 블록 위치를 얻는 방법
- [ ] 좌표·자세 획득 → Mirobot 변환 → 실물: 이번 주 진행은 [../CHECKLIST.md](#doc-checklist) 3–5절에서 관리한다
- [ ] 이해 높이기: ③ LIBERO Tabletop, ④ Simulator 작동, 7차원 action 구조 설명

---

<a name="doc-rgb-blocks-readme"></a>

## RGB 정육면체 시뮬레이터


> **절차** · 확인 2026-10-08
> RGB 블록 장면과 색상별 Task를 선택해 localhost에서 초기 배치와 Panda pick up을 확인한다.


<a name="doc-rgb-blocks-readme--1-실행"></a>

### 1. 실행


<a name="doc-rgb-blocks-readme--11--서버에서-실행"></a>

#### 1.1. <SERVER_HOST> 서버에서 실행

OASYS의 Bash 터미널에서 실행한다:

```bash
bash <USER_PATH>/UROP/docs/W6/rgb_blocks/run_browser.sh
```

서버는 옵션 없이 한 번만 실행한다. 무엇을 볼지는 **브라우저 위쪽 설정 줄**에서 고르고 "불러오기"를 누른다.

| 설정 | 선택 |
| --- | --- |
| task | `scene`(세 블록), `red`, `green`, `blue` — 어떤 BDDL을 쓸지 정한다 |
| 동작 | 배치 확인(Panda 정지, 60 step) · pick up · 손 뻗기(블록 위, 손끝이 Mirobot 기준 작업대 위 30 mm) |
| 시나리오 | pick up일 때만. `adjacent`는 한쪽, `sandwich`는 양쪽에 이웃 블록을 면 사이 20 mm로 붙인다([scenarios.py](rgb_blocks/scenarios.py)) |
| seed | 블록 배치. 같은 seed는 같은 장면이다 |

`scene`은 지정한 블록이 없어서 배치 확인만 할 수 있다. task를 바꾸면 환경을 새로 만든다(약 1초).
색상 Task에서도 Red/Green/Blue 블록이 모두 테이블에 있고, 선택한 블록이 관심 대상이다.
`scene`의 Goal은 배치 조건이라 시작부터 `True`다. 색상 Task의 Goal은 `(Up <color>_block_1)`이라
블록을 들어 올리기 전에는 `False`가 정상이다.

episode가 끝나면 마지막 장면에서 멈추고 기다린다. 영상 아래 조작판에서 다음을 할 수 있다.

| 조작 | 동작 |
| --- | --- |
| ⏸ / ▶ (Space) | 일시정지·재생. 일시정지하면 시뮬레이션도 멈춘다(계산 중이던 한 step은 끝까지 진행된다) |
| ◀ 1 / 1 ▶ (← →) | 한 step 뒤로·앞으로. 가장 최근 장면에서 앞으로 가면 시뮬레이션이 한 step 진행한다 |
| 슬라이더, ⏮ ⏭ | 지금 episode의 지나간 장면을 다시 본다. 재생하면 그 지점부터 이어서 보여 준다 |
| "다음 seed" | 같은 설정으로 seed만 1 올려 다시 시작한다 |
| "끝나면 자동으로 다음 seed" | 켜면 episode가 끝날 때마다 다음 seed로 넘어간다 |

지나간 장면은 지금 episode의 것만 메모리에 둔다. 파일로 저장하지 않는다.

`--task`·`--mode`·`--scenario`·`--seed`는 처음 열 때의 설정이다. 실행 중 설정은 브라우저에서 바꾼다.

설계와 검증 기록은 [PICKUP.md](#doc-rgb-blocks-pickup)에 있다.


<a name="doc-rgb-blocks-readme--12-로컬에서-실행-windows"></a>

#### 1.2. 로컬에서 실행 (Windows)

로컬 저장소 루트(`mirobot-vla`)의 **PowerShell**에서 실행한다.
W5의 `libero` 환경이 없다면 [NewTaskBDDL.md](../W5/README.md#doc-newtaskbddl)의 3–5장을 먼저 진행한다.

처음 한 번 설치 경로를 저장한다.

```powershell
.\docs\W6\rgb_blocks\run_local.cmd -Setup
```

경로를 찾지 못하거나 설치 위치를 옮겼다면 `-Setup`에 `-PythonPath`(실제 `python.exe` 경로)와
`-ConfigDirectory`(`config.yaml`이 있는 폴더)를 지정한다.

이후에는 다음 명령으로 실행한다.

```powershell
.\docs\W6\rgb_blocks\run_local.cmd
```

브라우저에서 http://localhost:8766을 연다. 화면과 조작은 1.1과 같고, 로컬 실행에는 포트 전달이 필요 없다.
`8766`이 <SERVER_HOST> 포트 전달이나 다른 프로그램에서 사용 중이면 다음처럼 실행하고 http://localhost:8767을 연다.

```powershell
.\docs\W6\rgb_blocks\run_local.cmd -Port 8767
```

OpenCV 배치 확인 창은 `-OpenCV`, 창 없는 검증은 6절의 `-Headless`를 사용한다. 종료 방법은 3절에 있다.


<a name="doc-rgb-blocks-readme--2--화면을-로컬-브라우저로-보기"></a>

### 2. <SERVER_HOST> 화면을 로컬 브라우저로 보기

VS Code 하단 PORTS에서 포트 전달을 눌러 `8766`을 추가한다.
로컬 PC 브라우저에서 http://localhost:8766을 연다.


<a name="doc-rgb-blocks-readme--3-종료-및-conda-환경-해제"></a>

### 3. 종료 및 Conda 환경 해제


<a name="doc-rgb-blocks-readme--31-실행기-종료"></a>

#### 3.1. 실행기 종료

<SERVER_HOST>·로컬 서버는 실행한 터미널에서 `Ctrl+C`로 종료한다. 브라우저 탭만 닫으면 서버는 계속 실행된다.
다른 터미널에서 종료하려면:

```bash
bash <USER_PATH>/UROP/docs/W6/rgb_blocks/run_browser.sh --stop
```

```powershell
.\docs\W6\rgb_blocks\run_local.cmd -Stop
# 다른 포트로 실행한 경우:
.\docs\W6\rgb_blocks\run_local.cmd -Stop -Port 8767
```

`-OpenCV` 창은 `q`, `Q`, `Esc` 또는 창 닫기로 종료하며,
`-Headless` 검증은 지정한 step이 끝나면 자동 종료된다.


<a name="doc-rgb-blocks-readme--32-직접-활성화한-conda-환경-해제"></a>

#### 3.2. 직접 활성화한 Conda 환경 해제

실행기는 원래 터미널의 Conda 환경을 바꾸지 않는다.
`conda activate libero`를 직접 실행한 경우에만 종료 후 같은 터미널에서 해제한다.

```shell
conda deactivate
```


<a name="doc-rgb-blocks-readme--4-블록-크기"></a>

### 4. 블록 크기

[objects.py](rgb_blocks/objects.py)의 `BLOCK_SIZE_MM = 40.0` 값을 수정한다(mm).
서버를 종료하고 다시 실행해야 적용된다.
세 블록은 Mirobot 작업 영역(파지점 X 150~260, Y ±100 mm)을 시뮬로 옮긴 영역 하나에 무작위로 놓이고, 색 순서도 seed마다 바뀐다
([../CHECKLIST.md](#doc-checklist) 2절). 이 영역에는 최대 60 mm까지 쓸 수 있다.


<a name="doc-rgb-blocks-readme--5-파일"></a>

### 5. 파일

| 파일 | 역할 |
| --- | --- |
| [objects.py](rgb_blocks/objects.py), [assets/](rgb_blocks/assets/) | RGB 정육면체 모델과 크기·등록 |
| [tabletop.bddl](rgb_blocks/tabletop.bddl) | 기본 `scene`의 물체·초기 배치·배치 Goal |
| [tasks.py](rgb_blocks/tasks.py), [tasks/](rgb_blocks/tasks/) | 색상별 Task 선택과 BDDL 지시문·관심 대상·`Up` Goal |
| [pickup.py](rgb_blocks/pickup.py), [PICKUP.md](#doc-rgb-blocks-pickup) | Panda OSC_POSE pick up action과 성공 판정, 진행 기록 |
| [scenarios.py](rgb_blocks/scenarios.py) | 블록이 가까이 붙은 시작 배치 (`--scenario`) |
| [browser_viewer.py](rgb_blocks/browser_viewer.py), [run_browser.sh](rgb_blocks/run_browser.sh) | localhost 실시간 화면과 Bash 실행 진입점 |
| [run_local.cmd](rgb_blocks/run_local.cmd), [run_local.ps1](rgb_blocks/run_local.ps1) | Windows 초기 설정·기본 브라우저 서버 실행/종료·OpenCV/Headless 확인 |
| [test_rgb_blocks.py](rgb_blocks/test_rgb_blocks.py) | 환경 초기화·배치·크기·관측 확인 |


<a name="doc-rgb-blocks-readme--6-환경-확인"></a>

### 6. 환경 확인

로컬 노트북은 1.2의 초기 설정 후 저장소 루트에서 창 없이 확인한다.

```powershell
.\docs\W6\rgb_blocks\run_local.cmd -Headless -Steps 60 -Size 512 -Seed 0
.\docs\W6\rgb_blocks\run_local.cmd -Task blue -Headless -Steps 60 -Size 512 -Seed 0
```

OASYS에서 `libero` 환경을 활성화하고 창 없이 확인한다.

```bash
source <USER_PATH>/miniforge3/etc/profile.d/conda.sh
conda activate libero
python -B <USER_PATH>/UROP/docs/W6/rgb_blocks/test_rgb_blocks.py --headless --steps 60 --size 512 --seed 0
python -B <USER_PATH>/UROP/docs/W6/rgb_blocks/test_rgb_blocks.py --task blue --headless --steps 60 --size 512 --seed 0
conda deactivate
```

이 검증은 초기 조건과 RGB 세 블록의 크기·관측을 확인하고 이동 없는 Action으로 60 step 진행한다.
색상 Task에서는 시작 Goal이 `False`인지도 확인한다.

Panda pick up은 창 없이 다음처럼 확인한다. 성공하면 exit 0으로 끝난다.

```bash
python -B <USER_PATH>/UROP/docs/W6/rgb_blocks/pickup.py --task red --seed 0
```

`--mode reach`는 블록을 집지 않고 블록 위에서 멈춘다. 이때 손끝은 Mirobot 기준 작업대 위 30 mm에 온다.
`--log`를 주면 손 좌표 JSONL(`panda-poses/1`)을 `data/pickup/`에 남긴다. 형식과 분업은 [../DIVISION.md](#doc-division)에 있다.
Mirobot 변환과 검사는 저장소 루트에서 `cosmos-policy/.venv`로 실행한다. conda를 끈 셸에서 실행한다.

```bash
python -B <USER_PATH>/UROP/docs/W6/rgb_blocks/pickup.py --task green --mode reach --seed 0 --log
cd <USER_PATH>/UROP
conda deactivate
cosmos-policy/.venv/bin/python -m tools.poses_to_gcode --poses data/pickup/<기록>.jsonl --scale 0.663 --gripper --out trajectories/<이름>.gcode
cosmos-policy/.venv/bin/python -m tools.run_gcode trajectories/<이름>.gcode --dry-run
```
`--size`는 카메라 해상도이며 블록 크기는 `BLOCK_SIZE_MM`으로 조절한다.
