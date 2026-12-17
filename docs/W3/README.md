# W3 좌표계와 회전 변환, 실물 궤적 검증

[주차별 문서](../README.md#주차별-문서), [프로젝트 요약](../PROJECT_SUMMARY.md)

좌표와 회전의 변환 규약을 정한 뒤 Panda와 Mirobot 사이에서 양방향으로 검증했음

## 목차

- [W3 작업 목록](#doc-checklist)
- [명령을 주면 무슨 일이 일어나나 Panda(LIBERO) vs Mirobot](#doc-control)
- [값이 어떻게 바뀌나 Mirobot ↔ LIBERO 변환 파이프라인](#doc-conversion)
- [LIBERO 좌표계 확인 ③ 측정 기록](#doc-libero-axes)
- [회전 표현과 변환 Mirobot ↔ LIBERO](#doc-rotation)
- [1. ROTATION.md](#doc-w3-notes)

---

<a name="doc-checklist"></a>

## W3 작업 목록


- 확인일: 2026-09-21, 기준 코드: `cosmos-policy@18a2acc`, 실물 측정: 9/13·9/17·9/20·9/21
- 9/14 미팅 의견의 작업 목록. 의견 원문과 결정: [../meetings/2026-09-14.md](../meetings/2026-09-14.md)


<a name="doc-checklist--0-이번-주-목표"></a>

### 0. 이번 주 목표

Mirobot 과 LIBERO(Panda) 사이에서 proprio 를 서로 바꿔 넣어도 같은 행동이 나오는지 보여줌

다음 미팅에서 보여줄 것:

| 방향 | 순서 |
|---|---|
| Mirobot → LIBERO | Mirobot 실물 동작 → 같은 궤적을 따라간 Panda 영상 |
| LIBERO → Mirobot | LIBERO demo 의 Panda 영상 → 변환한 궤적으로 Mirobot 실물 동작 |

조건

- 시간은 보지 않음. 속도·주기는 무시하고 정지점(waypoint)을 순서대로 지나가면 됨
- 판단은 눈으로: Mirobot 에 카메라가 아직 없음
- 궤적에 자세 변화가 들어가야 함. top-down 만으로는 쿼터니언이 상수라 변환이 맞는지 드러나지 않음

- 범위 밖: timestep(동기화·수집 주파수·청크 지연), 그리퍼 proprio 방식, 네트워크 왕복, 카메라, 학습


<a name="doc-checklist--지금-어디까지-왔나-921"></a>

#### 지금 어디까지 왔나 (9/21)

두 방향 다 검증이 끝났음. 남은 것은 촬영과 부수 조사뿐임

| | 무엇으로 | 결과 |
|---|---|---|
| **(가) Mirobot → Panda** | `2026_09_21-mirobot-origin.gcode` 16 waypoint, 9/21 실물 | 16/16 도착, 거부된 줄 0, **0.306mm**. 눈으로 방향 일치 → **`F` 확정** |
| **(나) LIBERO → Mirobot** | `2026_09_17-compound-relative.gcode` 7 waypoint, 9/20 실물 | 7/7 도착, 왕복 끝에서 끝 **2.09mm · 0.35°** |

| 남은 것 | |
|---|---|
| 촬영 | 두 궤적 휴대폰 영상 (8절 할 일 3·6): 미팅 자료 |
| 부수 조사 | 기울인 J5, IK 해 안정 (8절 4·5): 5-1 과 무관, 5-2 재생·수집에 쓰인다 |
| **결정** | 손끝이냐 플랜지냐 (`ΔL = 42mm`): 10절 둘째 질문으로 교수님께 |
| 미룸 | 데이터셋 branch 와 궤적 축소 방법 (5-2 아래, 7절): 미팅 뒤 |


<a name="doc-checklist--1-순서"></a>

### 1. 순서

```
① OASYS 에 LIBERO 환경 ─────────┐   가장 먼저. 오래 걸릴 수 있다
② 오일러각 → 쿼터니언 ──────────┤   ①과 서로 기다리지 않으므로 같이 진행
                                 ▼
③ LIBERO 시뮬에서 Panda 움직여 보기 — 축·순서·프레임 확인 → ② 완성
                                 ▼
④ 두 방향 재생   5-1 Mirobot → LIBERO   5-2 LIBERO → Mirobot
                                 ▼
⑤ 미팅 준비
```

- 규칙: 실행은 장비가 있는 곳에서 함. 코드와 문서는 git 으로 옮김
`*.mp4` 와 `data/` 는 gitignore 라 scp 로 옮김

---


<a name="doc-checklist--2-①--에-libero-시뮬-환경"></a>

### 2. ① OASYS 에 LIBERO 시뮬 환경

- 산출물: 서버에서 LIBERO 환경을 만들고 dummy action 으로 몇 스텝 돌린 MP4 한 개.
- 어디서: OASYS (mujoco·LIBERO·GPU 렌더링이 서버에만 있음)

알고 있는 것

| | | 근거 |
|---|---|---|
| 공식 방식 | Docker 컨테이너 안에서 `uv sync --extra cu128 --group libero --python 3.10` | `cosmos-policy/docs/upstream/LIBERO.md:25`, `cosmos-policy/docs/upstream/SETUP.md` |
| LIBERO·robosuite | 위 명령에 안 들어 있다. `pip install -e LIBERO`, `pip install -e robosuite` 로 따로 | `cosmos-policy/pyproject_simplified.toml:75-77` |
| 버전 | robosuite 1.4.1, mujoco 3.3.2, bddl | `../VENDORED.md:45` |
| 화면 없는 렌더링 | Docker 이미지에 `libegl1-mesa-dev` 가 들어 있다 → EGL | `cosmos-policy/docker/Dockerfile:32` |
| 지금 서버 | conda `urop` 에는 시뮬 패키지가 없다. Cosmos Policy 체크포인트는 HF 캐시에 있다 | `../SETUP_LINUX.md:108-112`, `../MODELS.md:78` |

절차

- [x] 서버에 무엇이 있는지 봄
  ```bash
  nvidia-smi                                   # GPU
  docker --version && docker images | grep -i cosmos   # Docker 사용 가능 여부, 이미지 존재
  ls <cosmos-policy clone 경로>/.venv          # uv 환경이 이미 있나
  ```
  결과: (9/15) GPU RTX 4090 × 4 (24GB). Docker 없음 (podman·apptainer 도 없고 docker 그룹 권한도 없다).
  uv 0.12.5 있음. `~/UROP/cosmos-policy/.venv` 가 이미 있다 (9/7 생성, 13GB, Python 3.10.21).
  서버에 EGL 라이브러리(`libEGL_nvidia`)가 있음. LIBERO demo 데이터(hdf5)는 서버에 없음
- [x] 설치 경로: Docker(공식) / Docker 없이 uv 직접. 결과: uv 직접, 9/7 에 만든 `.venv` 를 그대로 씀
  conda 는 끄고 켬. `uv run`·`uv sync` 는 쓰지 않음. lock 에 맞춰 다시 동기화하므로
  `--extra cu128 --group libero` 를 빠뜨리면 libero 패키지가 지워질 수 있음
  ```bash
  conda deactivate                          # (base)/(urop) 이 없어질 때까지
  cd ~/UROP && source cosmos-policy/.venv/bin/activate   # 프롬프트에 (cosmos-policy)
  ```
- [x] LIBERO·robosuite 설치. 결과: 새로 설치하지 않았음. 이미 들어 있음. libero 0.1.1 (pypi), robosuite 1.4.0, mujoco 3.3.2,
  bddl 1.0.1, torch 2.7.0+cu128, scipy 1.15.3. robosuite 는 위 표의 1.4.1 이 아니라 `uv.lock` 대로 1.4.0: ③ 액션 크기는 1.4.0 기준
- [x] import 확인 (`MUJOCO_GL=egl` 은 mujoco 화면 없는 렌더링의 일반적인 설정)
  ```bash
  MUJOCO_GL=egl python -c "from libero.libero.envs import OffScreenRenderEnv; print('ok')"
  ```
  결과: ok (약 20초). `mujoco.GLContext` 생성도 됨. 끝에 `c.free()` 를 안 부르면 종료 때
  `Exception ignored in GLContext.__del__ ... EGLError` 가 찍히는데 해제 순서 문제일 뿐 결과와 무관
- [x] 환경 하나 만들고 dummy action 20스텝 → MP4
  - 환경 생성 `get_libero_env()` (`libero_utils.py:30`), dummy action `[0,0,0,0,0,0,-1]` (`:42`)
  - 영상 저장 `save_rollout_video()` (`:61`): `./rollouts/<날짜>/` 에 30fps
  - 렌더 이미지는 상하가 뒤집혀 나옴. `np.flipud` 후 저장
    (`cosmos-policy/docs/upstream/README.md:57`, `regenerate_libero_dataset.py:242`)

  결과: `rollouts/2026_09_15/11_52_14--dummy--libero_10_0--20steps.mp4`: 256×256, 21프레임(초기 1 + 20), 0.7초.
  `flipud` 후 똑바로 섬. 스크립트 `tools/libero_dummy_mp4.py` (`libero_utils` 는 torch·wandb 를 끌고 와서 쓰지 않고 같은 절차를 옮겼다)
  ```bash
  cd ~/UROP && python -m tools.libero_dummy_mp4        # --suite --task --steps --res --out
  ```
  - 태스크 `libero_10[0]` "put both the alphabet soup and the tomato sauce in the basket"
  - 첫 관측 `eef_pos [-0.0375, -0.0054, 0.713]`, `eef_quat [0.9998, -0.0122, 0.0146, -0.0012]`.
    dummy 20스텝 뒤 z 가 약 1cm 내려감
  - 영상은 `agentview` 만 저장. 관측에는 `robot0_eye_in_hand_image` (256×256) 도 있음

막힌 것 / 걸린 시간: 설치 0 (이미 있었다). 확인부터 직접 실행한 MP4 까지 약 30분 (11:20 → 11:52).
- 에셋 자동 다운로드: pypi libero 는 `~/.libero/config.yaml` 의 `assets` 를 보지 않고 패키지 안 `assets/` 만 찾음
  없으면 HF `jadechoghari/libero-assets` 에서 408MB 를 `~/.cache/libero/assets` 로 받는다 (`libero/libero/__init__.py:68-97`).
  첫 테스트 실행에서 승인 없이 받아졌음. 내용은 서버의 openpi 복사본(`~/LIBERO/openpi/third_party/libero`, 공식 LIBERO)과 같음
  이후 실행은 `Local assets not found. Downloading...` 을 찍지만 바로 `Assets already downloaded` 로 넘어감
- `python -m tools.…` 는 `~/UROP` 에서 실행해야 한다 (`cosmos-policy/` 안에서는 `No module named 'tools'`)

---


<a name="doc-checklist--3-②-오일러각--쿼터니언"></a>

### 3. ② 오일러각 → 쿼터니언

- 산출물: Mirobot `RxRyRz` ↔ LIBERO `eef_quat` 변환 함수와 확인용 테스트.
- 어디서: 아무 데나 (장비가 필요 없는 순수 코드). scipy 는 서버 `.venv` 에만 있다 (테스트 대조용).

표현·규약·근거는 [ROTATION.md](#doc-rotation) 에 있음(회전 세 가지 표현, 파이프라인 자리별 대응, 바꿔야 할 네 층: 표현·단위·저장 순서·기준 프레임)

절차

- [x] 변환 코드 위치 (`common/` 에 두면 노트북·서버 양쪽에서 쓴다). 결과: `common/rotation.py` (9/16). 세 기계 모두 import 됨
- [x] 라이브러리: scipy 는 저장소에도 서버 `urop` env 에도 없음. scipy 추가 / numpy 로 직접
  - scipy 라면 `Rotation.from_euler("xyz", ..., degrees=True)`: 소문자가 extrinsic. `as_quat()` 은 `xyzw`
  결과: 표준 라이브러리만. numpy 도 안 씀. `requirements/robot.txt` 에 numpy 가 없고(opencv 를 통해 딸려올 뿐),
  숫자 3~4개라 이득도 없음. scipy 는 테스트 대조용으로만 (T12, 서버 `.venv`)
- [x] 프레임 회전을 뺀 1·3·4 단계 먼저 작성. 결과: 함수 12개. 목록은 [CONVERSION.md](#doc-conversion) 4절 (규약은 [ROTATION.md](#doc-rotation))
- [x] 테스트: 답을 이미 아는 경우로
  - `(0,0,0)` → 항등
  - 9/13 `euler` 측정값 재현 ([W2 확인 목록](../W2/README.md#doc-checklist) 4절 "RxRyRz 의 오일러 규약")
  - 왕복: 오일러 → 쿼터니언 → 오일러 가 원래 값
  - 부호: 180° 근처에서 조금씩 도는 궤적에서 부호가 튀지 않는지

  결과: `tests/test_rotation.py` 12개 통과 (`python -m tests.test_rotation`). 설계 T1~T13 은 그 파일 주석에 있음
  규약을 잡는 것은 T3(extrinsic·intrinsic 44.90° 차이)·T4(9/13 실측 재현)·T6(순서)·T12(scipy 500개 `1e-9` 일치)임
  왕복(T5)만으로는 못 잡음. 양방향이 같은 규약으로 틀리면 통과함
- [x] ③ 결과로 프레임 회전 추가. 결과: `mirobot_to_libero_quat` / `libero_to_mirobot_quat`, `FRAME_F` = x축 180° (9/17).
  T13 추가: 홈, 왕복, LIBERO 실측 자세가 Mirobot `Ry +3.28` 로 읽히는지, 월드 축 +10° 가 세 축 모두 부호 그대로 옮겨지는지. 13개 통과

---


<a name="doc-checklist--4-③-libero-시뮬에서-panda-움직여-보기"></a>

### 4. ③ LIBERO 시뮬에서 Panda 움직여 보기

- 산출물: LIBERO 좌표계 확인 표. ②의 프레임 회전과 ④의 추종 루프가 여기에 달려 있음
- 어디서: OASYS (시뮬 실행). 스크립트도 여기서 쓰고 커밋함
- 기록: 측정 결과는 [LIBERO_AXES.md](#doc-libero-axes) 에 모음

알고 있는 것

| | | 근거 |
|---|---|---|
| 관측 | `robot0_eef_pos`(m), `robot0_eef_quat`, `robot0_joint_pos`, `agentview_image` | `run_libero_eval.py:334`, `regenerate_libero_dataset.py:223-243` |
| 액션 | `[Δx, Δy, Δz, Δrx, Δry, Δrz, gripper]` 델타. 컨트롤러는 **OSC_POSE 확정**, 회전은 axis-angle | `env_wrapper.py:17,47`, `osc.py:250` (9/16) |
| 그리퍼 | `-1` 이 열림 | `libero_utils.py:42` |

절차: 시험마다 환경을 리셋함

- [x] 첫 관측의 `robot0_eef_quat`: top-down 이면 `xyzw` 기준 `[±1, 0, 0, 0]` 근처인가
  결과: 그렇다 (9/17). 세 관측 모두 x축 약 180°, 그리퍼가 아래를 봄. 장면마다 1~3° 기울어 있음. [LIBERO_AXES.md](#doc-libero-axes) 1절
- [x] 위치 축: 한 성분만 `+` 로 몇 스텝

  | 액션 | `eef_pos` 에서 커진 축 | agentview 영상에서 방향 |
  |---|---|---|
  | `Δx +` | x (+115mm / 20스텝) | 카메라 쪽으로 다가옴: 로봇 **앞** |
  | `Δy +` | y (+125mm) | 화면 오른쪽: 로봇 기준 **왼쪽** (agentview 는 로봇을 마주 봐서 좌우가 바뀐다) |
  | `Δz +` | z (+123mm) | 화면 위: **위** |

  결과: 액션 축 = 월드 축, 부호도 같다 (9/17). 곁가지 10% 이하, 자세 변화 0.24° 이하: [LIBERO_AXES.md](#doc-libero-axes) 2절

- [x] 회전 축: 한 성분만 `+` 로 몇 스텝

  | 액션 | `eef_quat` 에서 변한 성분 | 그리퍼가 기우는 방향 |
  |---|---|---|
  | `Δrx +` | 월드 x축 둘레 +27.5° (0.2 × 20스텝) | 로봇 기준 **왼쪽**(`+y`)을 향해 기움: frontview 에서 반시계 |
  | `Δry +` | 월드 y축 둘레 +24.2° | **뒤**(`−x`, 베이스 쪽)를 향해 기움: sideview 에서 반시계 |
  | `Δrz +` | 월드 z축 둘레 +25.3° | 수평 유지, 위에서 보아 **반시계**: birdview |

  결과: 회전 3칸 = 월드 축 둘레 오른손 회전 (9/17, 영상 확인). 손끝(파지점)은 제자리이고 그 위의 손이 돔
  실제 회전은 목표 오프셋의 23~25%: [LIBERO_AXES.md](#doc-libero-axes) 3절

- [x] 액션 크기: `1.0` 한 스텝이 몇 m·몇 rad 인가 (robosuite OSC 기본값은 0.05m·0.5rad 로 알려져 있으나 미확인)
  결과: 확인 (9/16, 서버 소스). LIBERO 는 robosuite 기본 `OSC_POSE` 를 그대로 쓴다 (`env_wrapper.py:17,47`).
  `controllers/config/osc_pose.json` 의 `output_max = [0.05, 0.05, 0.05, 0.5, 0.5, 0.5]`, 입력은 `[-1, 1]` 로 잘림
  결과: 액션 1.0 = 0.05m / 0.5rad (28.6°). `"control_delta": true` 라 현재 자세 기준 변화량임
  회전 3개는 axis-angle 로 읽는다 (`osc.py:250`).
  실측 (9/17): 이 값은 한 스텝의 목표 오프셋임. 실제 이동은 그 약 26% (액션 0.5 에서 스텝당 6.4~6.7mm): [LIBERO_AXES.md](#doc-libero-axes) 2절
- [x] Mirobot 축과 대응: Mirobot 은 홈에서 앞이 X+, J1+ 방향이 Y+ ([W2 확인 목록](../W2/README.md#doc-checklist) 4절 "관절 순서")

  | Mirobot | LIBERO |
  |---|---|
  | X | x (부호 같음): 앞 |
  | Y | y (부호 같음): 로봇 기준 왼쪽. Mirobot 쪽은 9/17 실물에서 눈으로 확인 (8절) |
  | Z | z (부호 같음): 위 |

  결과: 두 월드 좌표계는 평행이동만 다르다 (9/17). 프레임 회전 후보 중 왼쪽 곱(pre)은 탈락 쪽: [LIBERO_AXES.md](#doc-libero-axes) 4절

- [x] 프레임 회전 결정: ②에 반영
  결과: 확정 (9/17), 오른쪽 곱(post), `F = x축 180°`. 회전 세 축 모두 Mirobot 9/13 기록과 부호가 맞고, pre 는 y·z 에서 뒤집힘
  실물 2건도 이 결론 쪽임. Mirobot `Y+` 는 왼쪽, 그리퍼 조는 홈에서 좌우(`Y`)로 벌어져 Panda 와 같으므로 공구 축 90° 추가 없음 (8절).
  근거는 [LIBERO_AXES.md](#doc-libero-axes) 4절. ② 코드 반영은 3절 마지막 항목
- [x] LIBERO eef 위치의 기준점: 그리퍼 끝인가 플랜지인가. Mirobot 은 플랜지라 자세를 바꾸면 위치 차이가 생김
  결과: 위치와 자세의 기준이 서로 다르다 (9/16, 서버 소스).
  - `eef_pos` = `grip_site` = 손가락 사이 파지점 (`single_arm.py:213,305`). 이 site 는 손(플랜지) 프레임에서 z + 0.097m (`panda_gripper.xml:20-21`)
  - `eef_quat` = `right_hand` 바디의 자세 (`single_arm.py:309`) = 플랜지 프레임
  - Mirobot 은 위치·자세 둘 다 플랜지임. 그래서 자세를 기울이면 파지점이 플랜지 둘레로 원호를 그림
    반지름은 Mirobot 의 플랜지→파지점 길이 = 55mm (9/21 실측, 8절). Panda 는 97mm 이니 `ΔL = 42mm` 임
    결과: 5-1 위치 변환에서 오프셋 보정이 필요하다 (보정 없이 맞추면 자세를 바꿀 때마다 위치가 어긋난다).
    길이를 쟀으니 이제 할 수 있고, 무엇을 맞출지 고르는 문제만 남았음. [CONTROL.md](#doc-control) 2-1절, 10절 둘째 질문

---


<a name="doc-checklist--5-④-두-방향-재생"></a>

### 5. ④ 두 방향 재생

- 어디서: 실물은 로봇 노트북, 시뮬은 OASYS. 기기 사이를 오가는 것은 waypoint 목록(작다)과 MP4(scp).

- 공통: 시간을 보지 않으므로 waypoint 단위로 재생함. 한 waypoint 에 도달(정지)한 것을 확인하고 다음으로 감


<a name="doc-checklist--5-1-mirobot--libero"></a>

#### 5-1. Mirobot → LIBERO

- 어디서: Mirobot 실물 = 로봇 노트북, Panda 추종·영상 = OASYS.

```
waypoint (Mirobot mm·°) ──▶ Mirobot 실물   G0 X Y Z A B C
        │
        └── 변환 ──▶ LIBERO (m·xyzw) ──▶ Panda 추종 ──▶ MP4
```

두 갈래로 씀


<a name="doc-checklist--가-왕복-검증--5-2-로-보낸-궤적을-실물-보고값으로-되돌린다-920-데이터-있음"></a>

##### (가) 왕복 검증: 5-2 로 보낸 궤적을 실물 보고값으로 되돌린다 (9/20 데이터 있음)

```
LIBERO 원본 자세 ──변환──▶ Mirobot G0 ──실물──▶ `?` 보고값 ──역변환──▶ Panda 추종 ──▶ MP4
  (5-2 로 만든 것)           (9/20 실행)                        (여기부터)
```

출발점과 도착점이 같은 궤적이라 원본 영상이 그대로 비교 대상이 됨. 새 궤적을 만들 필요가 없음

- 왕복 검증을 하는 이유: Mirobot 에 카메라가 없음. "실물이 의도한 자리로 갔나" 를 보려면 보통 밖에서 재야 하는데(카메라·모션캡처·자) 그런 도구가 없어 로봇 자신의 보고값만으로 확인할 방법이 필요했음
- 나갔다 돌아온 숫자가 원본과 같으면 사이의 층이 모두 맞았다는 뜻이다: 단위(mm↔m), 원점(홈↔Panda 시작), 기준점(플랜지냐 파지점이냐, 97mm), 파일 반올림(소수점 2자리), 실물이 실제로 도착하는가

- 실제로 잡은 것: `Z` 가 매번 일정하게 −0.27mm 어긋나 있음. 무작위였으면 노이즈로 묻혔겠지만 상수라서 "보고 방식의 문제" 로 특정할 수 있었음. 나머지가 깨끗해서(x·y 0.07mm, 자세 0.05°) 남은 어긋남은 그 하나뿐임

- 한계: 나갈 때 `⊗ F`, 들어올 때 `⊗ F⁻¹` 이라 `F` 가 틀려도 상쇄돼 그대로 돌아온다(아래 표). 그래서 (나) 를 따로 두고 둘이 역할을 나눔

| | 무엇을 잡나 | 어떻게 판정 |
|---|---|---|
| **(가) 왕복** | **배관**: 단위·원점·기준점·반올림·실물 실행 | 숫자 (0.30mm) |
| **(나) 한 방향** | **규약**: `F`, 축 대응 | 눈 (방향이 맞나) |

| | |
|---|---|
| 잡는 것 | 실물 추종 오차, 위치 변환(원점·단위·스케일), 플랜지 ↔ 파지점 오프셋, 파일 반올림 |
| **못 잡는 것** | **프레임 회전 `F`**: 나갈 때 곱하고 들어올 때 나눠 상쇄된다. 3절(②) 테스트의 *"왕복(T5)만으로는 못 잡는다. 양방향이 같은 규약으로 틀리면 통과한다"* 와 같은 함정이다. `F` 는 (나) 로 잡는다 |

- [x] 실물 보고값 뽑기. 결과: `trajectories/2026_09_20-compound-measured.jsonl`·`.gcode` (9/20).
  `python -m tools.roundtrip_check extract --run-log data/probe/20260920_105128.jsonl --gcode trajectories/2026_09_17-compound-relative.gcode --out trajectories/2026_09_20-compound-measured.jsonl`
- [x] 숫자 대조: 되돌린 자세와 원본 롤아웃을 waypoint 마다 비교 (플랜지·파지점 mm, 자세 °)
  `python -m tools.roundtrip_check compare --measured trajectories/2026_09_20-compound-measured.jsonl --rollout data/compound/2026_09_17-10_44_39.jsonl`
  결과: 최대 플랜지 0.30mm · 자세 0.05° · 파지점 0.30mm (9/20). waypoint 7개 모두 0.3mm 안임
  오차의 거의 전부가 Z 가 일정하게 −0.25 ~ −0.29mm 인 것: 4절에 적힌 Mirobot 보고 Z 의 상수 오프셋임
  x·y 는 0.07mm 이하, 자세는 0.05° 이하. 위치 변환·단위·원점·플랜지 오프셋·파일 반올림이 모두 맞음
- [x] 영상 (9/21): 이 파일은 orientation relative 다. 9/17 에 변환할 때 Panda 시작 기울기 3.3° 를
  일부러 빼고 "시작 자세로부터의 회전" 만 적었고, Mirobot 은 홈(`0 0 0`)에서 그걸 실행했으므로 `?` 값도 같은 뜻임
  되돌릴 때도 그 회전을 Panda 의 실제 시작 자세 위에 얹어야 함. absolute 로 다시 뽑는 것이 아니라 `--orientation relative` 로 읽음
  `python -m tools.libero_follow --gcode trajectories/2026_09_20-compound-measured.gcode --orientation relative`
  결과: waypoint 7개 전부 도착, 최대 1.90mm · 0.34° (137스텝). `rollouts/2026_09_21/follow/09_45_06--follow.mp4`
  - 비교 영상: `rollouts/2026_09_21/compare/09_45_53--compare-agentview-waypoint.mp4`.
    왼쪽 9/17 LIBERO 원본, 오른쪽 Mirobot 실물을 거쳐 돌아온 것. waypoint 로 맞추고 먼저 끝난 쪽은 그 자리에서 기다림
    `python -m tools.compare_rollouts --left rollouts/2026_09_17/compound/10_44_39--compound.mp4 --left-log data/compound/2026_09_17-10_44_39.jsonl --right rollouts/2026_09_21/follow/09_45_06--follow.mp4 --right-log data/follow/2026_09_21-09_45_06.jsonl --camera agentview`
  - 결과: 눈으로 거의 같다 (9/21). 숫자와 영상이 같은 말을 함


<a name="doc-checklist--두-숫자를-이어-붙이면--끝에서-끝-921"></a>

###### 두 숫자를 이어 붙이면: 끝에서 끝 (9/21)

여기서 "왕복" 은 숫자가 도는 것이고, 그리퍼·관절이 돌거나 Panda 가 갔다가 돌아오는 것은 아님. 9/17 의 Panda 자세와, 실물 Mirobot 을 거쳐 되돌아온 숫자로
9/21 에 다시 세운 Panda 자세를 비교함

```
9/17  LIBERO 에서 Panda 가 있던 자세 X                    원본 (기록해 둠)
         │ 변환 (mm, 원점, 플랜지, 오일러)
         ▼
      Mirobot G-code
         │ 9/20 실물 Mirobot 이 거기로 가서 `?` 로 보고      ← 여기 실물이 끼어 있는 것이 핵심
         ▼
      실물이 실제로 있던 자세 (Mirobot 숫자)
         │ 역변환
         ▼
9/21  Panda 를 그 자세 X′ 로 보냈다
```

위의 0.30mm 와 1.90mm 는 재는 대상이 다름. 이어 붙여야 `|X − X′|` 가 나옴

```
원본 자세 X  ──①──▶  되돌아온 목표 자세  ──②──▶  Panda 가 실제로 선 자세 X′
              0.30mm                     ≤1.90mm
```

| | 크기 | 정체 |
|---|---|---|
| ① 변환·실물 실행 | **0.30mm · 0.05°** | **진짜 오차.** 거의 전부가 Mirobot 보고 `Z` 의 상수 −0.27mm |
| ② 추종 잔차 | **≤1.90mm · 0.34°** | **우리가 정한 멈춤 기준.** 루프는 2mm 안에 들면 거기서 선다 |
| **끝에서 끝** `\|X − X′\|` | **파지점 2.09mm · 플랜지 2.49mm · 자세 0.35°** | 위 둘이 겹친 것 |

2.09mm 는 *원본* 대비이고 2mm 기준은 *목표* 대비(최대 1.90mm 로 지켰다)라 기준선이 다름. 2.09mm 가 기준을 넘은 것은 아님

끝에서 끝 오차의 대부분은 ②, 즉 우리가 고른 멈춤 기준에서 옴. 같은 궤적을 도착 기준만 조여 다시 돌려 확인했음

| 도착 기준 | 끝에서 끝 (파지점) | 자세 | 스텝 |
|---|---|---|---|
| 2mm · 1° (기본) | 2.09mm | 0.35° | 137 |
| **0.5mm · 0.2°** | **0.69mm** | **0.13°** | 160 |

`python -m tools.libero_follow --gcode trajectories/2026_09_20-compound-measured.gcode --orientation relative --pos-tol 0.5 --rot-tol 0.2`
결과: `rollouts/2026_09_21/follow/15_50_06--follow.mp4`, 기록 `data/follow/2026_09_21-15_50_06.jsonl`

기준을 4배 조이니 오차는 3배 줄고 스텝은 17% 늘었음. 기본을 2mm 로 둔 이유: 이번 주 판정이
"눈으로 같은 궤적인가" 라서 0.5mm 와 2mm 가 화면에서 구별되지 않음. 숫자를 보여야 할 자리에서는 조여서 다시 뽑으면 됨


<a name="doc-checklist--나-축별-시험--f-를-실제로-잡는다"></a>

##### (나) 축별 시험: `F` 를 실제로 잡는다

Mirobot 에서 출발하는 궤적이라 `F` 를 한 번만 통과함. 틀리면 영상에서 방향이 어긋나 보임

- [x] 시험 궤적: 홈 근처에서 한 축씩 크게. 작은 각도부터 늘림
  결과: `trajectories/2026_09_21-mirobot-origin.gcode` (9/21), waypoint 16개. 각도는 절대값임

  | # | 동작 | Mirobot waypoint (X Y Z Rx Ry Rz) |
  |---|---|---|
  | 1 | 홈 | `198.67 0 230.72 0 0 0` (9/13) |
  | 2 | Rx 만 | `198.67 0 230.72 20 0 0` |
  | 3 | Ry 만 | `198.67 0 230.72 0 20 0` |
  | 4 | Rz 만 | `198.67 0 230.72 0 0 25` |
  | 5 | 위치 이동 + 자세 | 블록 → 그릇 흉내 9개: 다가가 내려가 들고, 왼쪽으로 건너가며 돌려 놓고 물러난다 |

  각도: Rx 20° · Ry 20° · Rz 25°, 2·3·4 사이마다 홈으로 돌아온다 (한 번에 한 축만 보이게).
  5 의 최대는 `Rx 15 Ry 10 Rz 25`, 수평 거리 최대 243mm, Z 최저 172mm:
  도달 한계(~315mm)와 J5(+40°) 에 여유를 두고 잡았음
- [x] 실물에서 먼저: `G0` 의 `A B C` 가 `?` 보고 `RxRyRz` 와 같은 값·같은 규약인가. 한 축씩 명령하고 보고값과 비교
  `A`·`B`·`C` 모두 같다 (9/17): 8절
  - 명령 형식 `G0 X.. Y.. Z.. A.. B.. C..` (`common/gcode.py:35`)
  - 정지 확인은 프로브 방식 (`tools/probe_mirobot.py` 의 `wait_settled`)
- [x] 위치 변환: mm → m 과 원점. *제안*: Mirobot 홈을 Panda 초기 eef 위치에 맞추고 변위만 옮김
  그대로 했음. Mirobot 홈 ↔ Panda 시작 플랜지 `(-0.2062, 0.0133, 1.2735) m` 을 짝짓고 변위만 옮김
  (`common/workspace.py` 의 `mirobot_to_libero_xyz_m`). 파지점이 아니라 플랜지끼리 맞춤
- [x] 자세 변환: ②의 함수 → `mirobot_to_libero_quat` (`q ⊗ F`). Mirobot 각도가 절대값이라
  `libero_follow --orientation absolute` 로 읽음. 그래서 첫 waypoint 에서 Panda 시작 기울기 3.3° 가 먼저 펴짐
- [x] Panda 추종 루프: Mirobot 에서 온 목표 자세를 Panda 가 찾아가게 하는 것 ([CONTROL.md](#doc-control) 3절 ③).
  waypoint 마다 `(목표 − 현재)` 를 액션 크기(③)로 나누고 방향을 유지한 채 크기만 `1` 이하로 줄여,
  가까워질 때까지 반복. 매 스텝 이미지 저장. 자세 오차는 쿼터니언 차이를 axis-angle 로
  - 수렴 기준: 위치 2mm · 자세 1° 안에 들고, 한 스텝 이동이 0.3mm·0.05° 이하면 도착 (9/20).
    오차만 보면 지나가는 중일 수 있어 "멈췄나" 를 같이 봄. waypoint 하나에 최대 60스텝
  결과: 만들었다 (9/20). 계산은 `common/servo.py` (테스트 6개), 루프는 `tools/libero_follow.py`.
    목표는 플랜지 자세로 주고 컨트롤러에 넣기 전에 파지점으로 바꾼다 (`common/workspace.py` 의 `flange_to_grip`)
  - 검증 (9/20): 우리 복합 동작의 waypoint 7개를 다시 따라가게 했음. 전부 도착, waypoint 당 11~33스텝,
    남은 오차 최대 1.90mm · 0.34°. Mirobot G-code 로 바꿨다가 되돌린 목표로도 같은 결과:
    LIBERO → Mirobot 좌표 → LIBERO 왕복이 2.34mm · 0.34° 안에서 맞음
    relative 파일로 하면 자세가 일정하게 3.3° 어긋나는데, 시작 기울기를 일부러 지운 만큼임
- [x] MP4. 결과: `rollouts/2026_09_21/follow/09_22_46--follow.mp4` (9/21). 329스텝 32.9s, waypoint 16개 전부 도착,
  남은 오차 최대 1.95mm · 0.33°. 기록은 `data/follow/2026_09_21-09_22_46.jsonl`
  `python -m tools.libero_follow --gcode trajectories/2026_09_21-mirobot-origin.gcode --orientation absolute`
- [x] 실물 실행: 로봇이 없어 G-code 대로 갔다고 가정하고 Panda 영상을 먼저 뽑았었다 (9/21 오전).
  결과: 가정이 성립한다 (9/21 오후). `--auto` 로 16/16 도착, 거부된 줄 0, 에러 0.
  명령 대비 위치 최대 0.306mm · 자세 최대 0.015°: 9/20 수준(0.30mm)이라 위 영상을 그대로 씀
  로그 `data/gcode_run/20260921_152344--2026_09_21-mirobot-origin.jsonl`
  - 위치 차이는 전부 `Z` 의 −0.26 ~ −0.31mm 다 (X·Y 는 0.09mm 이내). 각도와 무관한 상수 오프셋: 8절 곁가지 항목
  - 정지까지 0.38 ~ 1.8초. J5 는 `axis-B`(`B20`) 부근이 최대이고 `+40°` 와 멂
  - 눈으로: `axis-A`(왼쪽 기울기) · `axis-B`(뒤로 기울기) · `axis-C`(위에서 보아 반시계)와 블록 흉내 9줄이
    Panda 영상과 같은 방향으로 보였다 (육안, 서버 영상의 2×2 격자와 비교).
    `F` 를 한 번만 통과하는 궤적이라, 틀렸다면 회전각의 2배로 어긋나 보였을 자리다 ([ROTATION.md](#doc-rotation) 6절)
- [x] `--stream` 실행: 멈추지 않고 이어서 보내며 `?` 로 계속 기록 (첫 실물 실행, 9/21)
  결과: 16줄 전송 1.63초, 전체 동작 9.87초 (`--auto` 는 30초 넘음: 차이는 waypoint 마다 정지를 확인하는 시간이다).
  에러 0. 로그 `data/gcode_run/20260921_153522--2026_09_21-mirobot-origin.jsonl`
  - 모서리 깎임 ≤ 1.35mm (`descend`). 나머지는 0.10 ~ 0.92mm, 자세는 전 구간 0.2° 이내
    버퍼가 이어 붙여도 waypoint 를 사실상 밟음. `G1 F` 나 촘촘한 waypoint 로 바꿀 이유가 없음
  - J5 −6.61 ~ +19.32°, 상태는 `Run` 88 / `Idle` 4
  - 기록이 9.3Hz 로 찍혔다 (설정 20Hz). 영상·모서리 확인에는 문제없지만, 이 기록을 시뮬과 스텝 단위로
    맞추려면 모자람
    결과: 원인은 `run_stream` 의 페이싱 버그였다 (9/21 서버에서 고침). "마지막 샘플 + 50ms" 까지 자고 나서
    `?` 왕복(T)을 했으므로 주기가 `max(50ms, T)` 가 아니라 `50ms + T` 였음. 9.3Hz(107ms) 에서 역산하면 `T ≈ 57ms`.
    고정 격자 `t0 + k·50ms` 로 바꾸고, 샘플마다 하던 로그 `flush` 도 끝에 한 번 쓰도록 뺐음
    가짜 장치 검증: 왕복 45ms 면 19.9Hz(간격 49~51ms), 왕복 57ms 면 정확히 10.0Hz 로 칸을 건너뛰며 경고를 띄움
    (끌리지 않는다). 다음 실물 실행에서 실제로 몇 Hz 가 나오는지 확인할 것: 끝에 간격 min/중앙/max 를 찍어 줌
    T 가 정말 57ms 면 20Hz 는 못 맞추고 10Hz 가 상한이다 (9/13 `move_and_poll` 은 77Hz 를 냈으니 더 빠를 여지는 있다)
  - 휴대폰 영상은 안 찍었음. 다음에 이 줄과 5-2 의 9/17 궤적을 이어서 찍음


<a name="doc-checklist--5-2-libero--mirobot"></a>

#### 5-2. LIBERO → Mirobot

- 어디서: demo 내려받기·변환·영상 = OASYS, 실행 = 로봇 노트북.

```
LIBERO demo (ee_pos m, ee_ori axis-angle) ──▶ waypoint 추출 ──▶ 변환·축소 ──▶ Mirobot G0
     │
     └── agentview 이미지 ──▶ Panda MP4   (시뮬 없이 데이터셋 이미지로)
```

진행 방식: 데이터셋 대신 시뮬에서 만든 복합 동작으로 먼저 (9/17 결정)

데이터셋 demo 대신 우리가 LIBERO 에서 만든 복합 동작을 Mirobot 으로 옮김. 데이터셋 다운로드가 필요 없고,
동작 크기를 Mirobot 도달 범위와 J5 한계에 맞춰 정할 수 있음. 데이터셋 demo 는 이것이 되고 나서 봄

| | 궤적 | 만드는 방식 | 상태 |
|---|---|---|---|
| **1차** | 구간 3개, 플랜지 60·60·40mm + 회전 15~20°, waypoint 7개 | **고정 액션을 N번**: "여기로 가라" 가 아니라 "이 방향으로 10스텝". 결과를 받아 적는다 | **9/20 실물 실행 완료** (아래) |
| **2차 (미팅용)** | 구간 5~6개, 블록 → 그릇 흉내 | **추종 루프(A)로 설계**: 목표 자세를 먼저 정하고 Panda 가 거기로 간다 ([CONTROL.md](#doc-control) 3절 ③) | **안 만들기로 (9/21)**: 아래 |

2차를 접은 이유 (9/21): 미팅 산출물 두 개가 1차와 5-1 (나) 로 이미 덮임

| 미팅 산출물 | 무엇으로 | 상태 |
|---|---|---|
| (가) Mirobot 실물 → Panda 영상 | **5-1 (나)** `2026_09_21-mirobot-origin.gcode` (16개) | Panda 영상 ✓, 실물 실행 대기 |
| (나) LIBERO 영상 → Mirobot 실물 | **5-2 1차** (9/17 복합 동작, 9/20 실물) | 숫자 ✓, **휴대폰 영상 없음** |

1차가 조건을 만족함. 회전 세 축이 다 들어가고(최대 기울기 16.59°), 실물에서 7/7 도착·에러 0,
시간·속도는 이번 주 범위 밖임. 2차가 더 주는 것은 "블록 → 그릇" 처럼 알아볼 수 있는 동작뿐인데
그건 5-1 (나) 궤적에 이미 넣었음. 양쪽에 다 넣을 이유가 없음

(나) 에 빠진 것은 영상임. 9/20 에는 숫자만 받고 찍지 않았음
새 궤적을 만드는 대신 1차 G-code 를 `--stream` 으로 다시 돌리며 찍는다 (8절 로봇 할 일 6번).

1차 실물 실행 (9/20): `trajectories/2026_09_17-compound-relative.gcode` 의 7줄을 프로브로 한 줄씩 보내고
줄마다 `?` 로 확인했음. 로그 `data/probe/20260920_105128.jsonl`.

- 7개 전부 도착, 에러 0, 매번 `Idle`. 명령 대비 위치 0.30mm·자세 0.04° 이내
  (Z 는 늘 −0.25 ~ −0.29mm 낮음. [W2 확인 목록](../W2/README.md#doc-checklist) 4절의 상수 오프셋)
- J5 최대 +21.34° (`seg2-end`: 앞으로 뻗은 채 뒤로 기운 자세). `+40°` 까지 18.7° 여유라 이 궤적은 J5 문제가 없음
  `2026_09_17-compound-absolute.gcode` 는 시작 기울기 3.3° 가 더해져 약 24.6° 로 추정됨
- 눈으로 본 세 구간의 방향이 Panda 영상과 같음. 구간 3 에서 `y` 액션이 없는데도 팔이 오른쪽으로 27.0mm 되돌아오는데,
  Panda 는 파지점을 중심으로 돌고 우리는 플랜지끼리 맞췄기 때문임. `97 × sin16.59° = 27.7mm` 와 맞음
  ([CONTROL.md](#doc-control) 2-1절: 손끝 보정이 왜 필요한지 표로 정리). 5-1 위치 보정이 필요하다는 근거가 실물 숫자로 생겼음
- 보고값은 `trajectories/2026_09_20-compound-measured.jsonl`·`.gcode` 로 뽑아 뒀음(5-1 (가) 왕복 검증의 입력)

1차가 고정 액션 방식인데도 되는 이유: Mirobot 에 보내는 것은 명령이 아니라 Panda 가 실제로 있었던 자세임
2차에서 A 방법을 쓰면 원하는 자세를 바로 지정할 수 있고, 같은 목표 자세 목록을 양쪽 로봇에 줄 수 있음

알고 있는 것

| | | 근거 |
|---|---|---|
| demo 출처 | HF 데이터셋 `nvidia/LIBERO-Cosmos-Policy` (학습용, 크기 미확인) | `cosmos-policy/docs/upstream/LIBERO.md:32` |
| 에피소드 구조 | `demo_i/obs/ee_pos`(m), `ee_ori`(**axis-angle**), `joint_states`, `agentview_rgb` 또는 `agentview_rgb_jpeg`. `robot_states` = `[gripper 2, pos 3, quat 4]` | `regenerate_libero_dataset.py:307-333`: 실제 파일로 확인 필요 |
| 이미지 방향 | 데이터셋 이미지는 상하 반전을 **이미 바로잡아** 저장한다 | `:241-246` |

절차

- [ ] 데이터셋 전체가 아니라 에피소드 하나만: 서버에 이미 있는지 먼저, 없으면 파일 목록을 보고 일부만 받음
- [ ] demo 고르기: 자세 변화가 큰 demo (`ee_ori` 변화 폭으로)
- [ ] waypoint 추출: 수백 스텝을 몇십 개로. 간격
- [ ] 크기 축소: Panda 궤적이 Mirobot 도달 범위(약 315mm)를 넘음. 비율 축소 / 범위 안 구간만 / 기타
- [ ] 자세 변환: axis-angle → 회전 → 프레임 회전의 역 → extrinsic XYZ 오일러(°)
- [ ] J5 범위 `-180° ~ +40°`: 넘는 waypoint 를 표시하고 클램핑
  - 참고 (9/17): J4 = 0 이면 `J5 = Ry − (J2 + J3)` 로 계산됨. 8절. `Rx` 가 들어간 waypoint 에는 그대로 못 씀
- [ ] Panda MP4: 데이터셋 이미지를 그대로 이어 붙임
- [ ] Mirobot 실행

---


<a name="doc-checklist--6-⑤-미팅-준비"></a>

### 6. ⑤ 미팅 준비

- 어디서: 발표할 노트북 (MP4 와 궤적 파일을 모아 둠)

- [ ] Panda MP4 두 개 (5-1, 5-2) 를 노트북에 받아 두기

  | 방향 | Panda 영상 | Mirobot 명령 파일 |
  |---|---|---|
  | **(가)** Mirobot → Panda | `rollouts/2026_09_21/follow/09_22_46--follow.mp4` | `trajectories/2026_09_21-mirobot-origin.gcode` |
  | **(나)** LIBERO → Mirobot | `rollouts/2026_09_17/compound/10_44_39--compound.mp4` | `trajectories/2026_09_17-compound-relative.gcode` |
  | (덤) 왕복 비교 | `rollouts/2026_09_21/compare/09_45_53--compare-agentview-waypoint.mp4` | — |

- [x] 영상 시점 (9/21). 결과: 하나를 고르지 않고 2×2 격자 그대로 보여줌. 위 두 영상이 이미 네 시점이고
  칸마다 카메라 이름이 찍혀 있음. 보는 자리에 맞는 칸을 그 자리에서 짚으면 됨

  | Mirobot 을 보는 자리 | 맞는 칸 | 주의 |
  |---|---|---|
  | 로봇을 **마주 보고** (팔이 나를 향해 뻗음) | `agentview` (왼위) · `frontview` (오른위) | **좌우가 뒤집혀 보인다**. 로봇의 왼쪽이 화면 오른쪽 (③ 표) |
  | 로봇의 **왼쪽 옆** | `sideview` (왼아래) | 로봇 앞(`+x`)이 화면 왼쪽, 베이스가 화면 오른쪽 |
  | **위에서** | `birdview` (오른아래) | 로봇이 화면 위쪽, `+x` 가 화면 아래 |

  왕복 비교 영상만 단일 시점(`agentview`)임. 두 개를 나란히 놓느라 그랬음
  다른 시점이 필요하면 `tools/compare_rollouts.py --camera` 로 몇 초 만에 다시 뽑는다 (시뮬을 다시 안 돌린다)

- [ ] Mirobot 궤적 두 개를 명령 파일로 저장: 미팅에서 한 번에 실행
  결과: 위 표의 `.gcode` 두 개. 둘 다 `trajectories/` 에 있고 `tools/run_gcode.py` 로 돔
- [ ] Mirobot 동작 휴대폰 백업 영상: (가) 는 `2026_09_21-mirobot-origin.gcode`, (나) 는 `2026_09_17-compound-relative.gcode`. 둘 다 `--stream` 으로
- [ ] 로봇 노트북·케이블·COM 포트 (9/13 은 COM4)

---


<a name="doc-checklist--7-주중에-정할-것"></a>

### 7. 주중에 정할 것

- 블록 → 그릇 task 에서 어떤 동작에서 자세가 바뀌게 할지
  결과: 정함 (9/21). 옮길 때 돌리고(`C 25`), 놓을 때 기울인다(`A 15`, `B 10→5`).
  `trajectories/2026_09_21-mirobot-origin.gcode` 의 `carry`~`place`
- LIBERO → Mirobot 궤적 축소 방법 (5-2)
  결과: 못 정했음. 미팅 뒤로 미룸. 데이터셋 demo 를 쓸 때만 필요한데 (Panda 궤적이 Mirobot 도달 범위 약 315mm 를 넘는다),
  이번 주는 우리가 만든 동작을 써서 처음부터 범위 안이었음. 후보는 비율 축소 / 범위 안 구간만 / 기타: 미팅 질문감이기도 함
- 변환 코드 위치·라이브러리 (②)
  결과: 정함. `common/` 에 두고 표준 라이브러리만 쓴다 (`rotation.py`, `workspace.py`, `servo.py`).
  검증용으로만 scipy 를 테스트 안에서 쓴다 (`tests/test_rotation.py` T12)
- Mirobot 원점을 LIBERO 에 맞추는 방법 (5-1)
  결과: 정함. Mirobot 홈 `(198.67, 0, 230.72)` ↔ Panda 시작 플랜지 를 짝짓고 변위만 옮김
  파지점이 아니라 플랜지끼리다 ([CONTROL.md](#doc-control) 2-1절). 축은 그대로, 스케일 1.0: `common/workspace.py`


<a name="doc-checklist--8-실물에서-확인할-것"></a>

### 8. 실물에서 확인할 것


<a name="doc-checklist--로봇을-쓸-수-있게-되면--한자리에서-할-일-921-기준"></a>

#### 로봇을 쓸 수 있게 되면: 한자리에서 할 일 (9/21 기준)

로봇이 없는 동안 쌓인 것들임. 순서대로 하면 한 번 연결로 끝남

| | 할 일 | 어디 | 9/21 |
|---|---|---|---|
| 1 | **플랜지 → 파지점 길이** 재기: (A) 자로, (B) `B0`↔`B30` 원호로 검산 | 아래 8절 | 완료: **55mm** (자로만) |
| 2 | `trajectories/2026_09_21-mirobot-origin.gcode` **`--auto` 실행**: 거부되는 줄이 있나, `?` 가 명령값과 얼마나 다른가 | [5-1 (나)](#doc-checklist--%EB%82%98-%EC%B6%95%EB%B3%84-%EC%8B%9C%ED%97%98--f-%EB%A5%BC-%EC%8B%A4%EC%A0%9C%EB%A1%9C-%EC%9E%A1%EB%8A%94%EB%8B%A4) | 완료: 16/16, **0.306mm** |
| 3 | 같은 파일 **`--stream` 실행**: 멈추지 않는 동작, 휴대폰 영상. 모서리가 얼마나 깎이는지도 여기서 처음 본다 | 5-1 (나) | 완료: 숫자 (**모서리 ≤1.35mm**) / **촬영 남음** |
| 4 | **기울인 자세에서 J5 범위**: `line` 을 기울인 채 다시 | 아래 8절 | 남음 |
| 5 | **IK 해 안정**: 같은 자세를 다른 출발점에서 | 아래 8절 | 남음 |
| 3b | `--stream` 을 **한 번 더**: 페이싱 버그를 고쳤으니 실제 Hz 확인 (촬영과 같이 하면 된다) | 5-1 (나) | 남음 |
| 6 | `trajectories/2026_09_17-compound-relative.gcode` 를 **`--stream` 으로 다시 돌리며 휴대폰으로 찍기**: 미팅 (나) 방향의 Mirobot 영상 | [5-2](#doc-checklist--5-2-libero--mirobot) | 남음 |

1·2 는 서로 독립이고, 3 은 2 에서 거부되는 줄이 없는 것을 본 뒤에 함
2 의 결과에 따라 Panda 영상(`rollouts/2026_09_21/follow/09_22_46--follow.mp4`) 을 다시 뽑을지가 갈림
차이가 9/20 수준(0.30mm)이면 그대로 씀

9/21 마무리: 1·2·3(숫자)까지 하고 로봇을 놓았음. Mirobot → Panda(5-1) 검증은 이것으로 닫혔음
남은 것은 촬영(3·6)과, 5-1 과는 별개인 4·5 다. 4·5 는 5-2 재생과 수집 액션 표현([W2 확인 목록](../W2/README.md#doc-checklist) 3-6)에 쓰임

9/17 실물: 로봇 노트북, `tools/probe_mirobot.py`, Cartesian 모드 `G0` 절대좌표, 홈 근처.
로그 `data/probe/20260917_110955.jsonl` (홈·`Y+`·그리퍼·`A`), `data/probe/20260917_112310.jsonl` (`B`·`C`: 프로브를 다시 켜고 `home`).
`20260917_112310.jsonl` 22·23줄의 `B15`·`A15` 는 `raw` 없이 보낸 것이라 아래에 옮기지 않았음
발췌는 `Angle(ABCDXYZ)` = `[J4, J5, J6, D, J1, J2, J3]` 와 `Cartesian coordinate(XYZ RxRyRz)` 두 필드만 옮겼음

- [x] Mirobot `Y+` 가 로봇 기준 왼쪽인가: [LIBERO_AXES.md](#doc-libero-axes) 4절, `F` 확정 조건 1
  결과: 왼쪽 (눈). `G0 X198.67 Y30 Z230.72 A0 B0 C0` 을 로봇 뒤에서 `X+` 쪽을 보며 확인했음
  J1 +8.594° (`atan(30/198.67)` = 8.59°, 위에서 보아 반시계), J6 −8.591° 로 `Rz = 0` 을 유지함

  ```
  홈    Angle 0.000,0.000,0.000,0.000,0.000,0.000,0.000     Cartesian 198.670,0.000,230.720,0.000,0.000,0.000
  Y30   Angle 0.000,-0.091,-8.591,0.000,8.594,1.181,-1.094  Cartesian 198.672,30.024,230.439,0.000,0.000,0.000
  Y0    Angle 0.000,-0.091,0.000,0.000,0.000,-0.018,0.109   Cartesian 198.668,0.000,230.449,0.000,0.000,0.000
  ```
- [x] 그리퍼 조가 홈에서 벌어지는 방향: [LIBERO_AXES.md](#doc-libero-axes) 4절, `F` 확정 조건 2
  결과: 좌우(`Y`) (눈). Panda 와 같아 `F` 에 공구 축 90° 가 붙지 않음
  `grip M4 S40` 열림, `grip M4 S60` 닫힘. `?` 에서 바뀐 필드는 `Pump PWM` 뿐 (`0 → 40`, `40 → 60`), Angle 불변
- [x] `G0` 의 `A B C` = 보고 `RxRyRz` 인가 (5-1)
  결과: `A`·`B`·`C` 모두 같음. 순서·부호 일치 (9/17).
  `A10` 에서 J4 +10.000, 플랜지 위치를 붙잡느라 J1 −1.212, J6 +1.227. `B` 는 아래 항목.
  `C20` 은 J6 만 +20.000 이고 나머지 관절과 플랜지 위치는 홈 줄과 소수점까지 같음. top-down 에서 J6 축이 플랜지를 지나므로 보정할 것이 없음

  ```
  A10   Angle 10.000,-0.011,1.227,0.000,-1.212,-0.018,0.234  Cartesian 198.670,0.014,230.449,10.002,0.000,0.000
  A0    복귀 — 위 Y0 줄과 같음
  C20   Angle 0.000,-0.091,20.000,0.000,0.000,-0.018,0.109   Cartesian 198.668,0.000,230.449,0.000,0.000,20.000
  C0    복귀 — 위 Y0 줄과 같음
  ```
- [ ] 기울인 자세에서 J5 범위: 9/13 은 top-down 만 봤음. 자세를 기울인 채 `line` 을 다시 돌린다 (`tools/probe_mirobot.py`)
  결과: 홈에서 `B` 만 ±15° (9/17): 에러 0, 8회 모두 `Idle`. 기울인 채 `line` 은 아직이지만,
  뻗음 + 기울기가 겹친 자리는 9/20 복합 동작 실행에서 봤다 (아래 마지막 항목, 5-2)

  ```
  B       J5       J2       J3   J2+J3+J5   보고 Ry   플랜지 X / Z
  +5    4.886    1.089   -0.969     5.006     5.006   198.645 / 230.439
  +10   9.807    2.178   -1.984    10.001    10.000   198.625 / 230.440
  +15  14.681    3.241   -2.922    15.000    15.000   198.599 / 230.435
  0    -0.091   -0.018    0.109     0.000     0.000   198.668 / 230.449
  -5   -5.114   -1.133    1.250    -4.997    -4.996   198.690 / 230.446
  -10 -10.193   -2.244    2.438    -9.999    -9.999   198.724 / 230.435
  -15 -15.306   -3.355    3.656   -15.005   -15.005   198.739 / 230.473
  0    위 0 줄과 같음
  J1·J4·J6 은 8회 모두 0.000
  ```

  - `J5 = Ry − (J2 + J3)`: J4 = 0 일 때 8회 모두 0.001° 이내. J2 도 J3·J5 와 같은 부호 규약임
    ([W2 확인 목록](../W2/README.md#doc-checklist) 4절에서 간접으로만 봤던 것). `Rx` 가 들어가 J4 ≠ 0 이면 이 식은 그대로 성립하지 않음
  - J5 는 기울기와 거의 1:1: `B +15` 에서 +14.68°. J2+J3 가 `B` 부호와 상관없이 +0.1 ~ +0.3 으로 올라 `+` 쪽을 조금 덜 씀
  - 9/13 `x +60` 의 J2+J3 = −6.92 에 대면 그 자리에서 `Ry` 상한은 약 +33° 다 (*합쳐서 재지 않은 추정*)
  - 9/20 복합 동작 (5-2): 겹친 자리에서도 같은 식이 성립함. 다만 `J4` 가 커질수록 어긋난다:
    J4 0.00 → 0.00°, J4 −1.83 → 0.11°, J4 +3.75 → 0.76°, J4 +13.39 → 4.51°.
    5-2 에서 J5 를 미리 계산해 클램핑할 때 `Rx` 가 큰 waypoint 에는 이 식을 쓸 수 없음
    그 궤적의 J5 최대는 +21.34° 였다 (`Ry` 14.80 + 뻗은 몫)
  - 범위 `-180° ~ +40°` 는 제조사 매뉴얼(WLKATA Mirobot User Manual V1.1, 4.2절 표)과 같음. 펌웨어 설정은 여전히 안 읽었음
- [ ] IK 해 안정: 같은 좌표·자세를 다른 출발점에서 여러 번 명령했을 때 관절각이 같은가 ([W2 확인 목록](../W2/README.md#doc-checklist) 3-6 셋째 증상)
- [x] 자세만 바꿀 때 플랜지 위치가 유지되는가: Cartesian 모드 `G0` 으로 `A B C` 만 바꿔서
  결과: 유지된다 (9/17). `A10` 0.02mm, `B ±15` X 0.07mm·Z 0.03mm 이내, `C20` 변화 없음. 복귀하면 이전 줄과 한 글자도 다르지 않음
  플랜지가 제자리이므로 파지점은 원호를 그림. 4절 "LIBERO eef 위치의 기준점"
- [x] 플랜지 → 파지점 길이: 5-1 오프셋 보정의 반지름 (Panda 는 97mm, 4절)
  결과: 55mm (9/21, 자로). Panda 보다 42mm 짧음
  - 보류 해제 (9/21): 손목 카메라를 플랜지 위쪽에 다는 것으로 정했음. 마운트가 플랜지와 그리퍼 사이에
    두께를 더하지 않으므로, 카메라 없이 지금 재도 값이 그대로임. (사이에 끼우는 형태였다면 그 두께만큼 늘어난다)
  - 문헌으로는 못 구함. 제조사 스펙·매뉴얼·`RosForMirobot` URDF(`Link6` 에서 끝남)에 그리퍼 길이가 없음
    공개된 것은 서보 그리퍼 개폐 범위 0~30mm 뿐임. 자로 재는 수밖에 없음
  - (A) 자로: 홈 자세(`A0 B0 C0`)에서 플랜지 면부터 집게 사이 무는 점까지의 수직 거리.
    "무는 점" 은 집게 접촉면의 세로 중앙으로 본다 (끝단으로 보면 몇 mm 커짐. 어느 쪽인지만 기록하면 된다).
    집게 벌림 정도는 축 방향 거리라 영향이 없음
  - (B) 원호로 검산: Cartesian `G0` 로 자세만 바꾸면 플랜지가 0.07mm 안에서 제자리다 (아래 항목, 9/17).
    그러면 집게 끝이 플랜지 둘레로 원호를 그리므로 이동량에서 반지름이 나옴
    `B0` 과 `B30` 에서 집게 끝을 표시하고 수평 거리 `d` 를 재면 `r = d / sin30° = 2d`.
    `d` 의 오차가 2배로 커지므로 각도는 클수록 좋고, 홈에서 `B30` 은 J5 30° 라 한계(+40°) 에 여유가 있음
  - 둘이 몇 mm 안에서 맞으면 확정. 크게 어긋나면 보고되는 플랜지 점이 면 위가 아니라는 뜻이니 (B) 를 씀
보정에 들어가는 값이 반지름이기 때문임
  - (A) 결과: 집게 끝까지 60mm, 무는 자리까지 55mm (9/21, 자. `M4 S70` 으로 닫은 상태, 무는 자리는 끝에서 5mm 위).
    같은 값을 두 번 쟀음. 눈금 단위로 읽어 ±5mm 로 봄
  - (B) `d`: 안 함, `r`: (A) 의 55mm 를 씀
  - (B) 를 건너뛴 이유: 자세만 바꿔도 IK 가 팔꿈치·손목을 크게 움직여 플랜지를 붙잡음. 안 움직이는 것은
    플랜지 한 점뿐이라, 공중에 뜬 집게 끝을 눈으로 찍어 표시하는 일이 실제로는 어려웠다 (시차도 붙는다)
  - 더 정확히 재야 하면: 책상에 종이를 깔고 집게 끝이 닿을 때까지 `Z` 를 내려 그때의 보고 `Z` 를 읽음
    로봇의 `Z = 0` 이 책상면인지(5-2 테이블 충돌 판단에 필요)도 같이 나옴. 그리퍼를 책상에 대는 일이라 따로 잡음
- 체크 항목 외 발견 (9/17)
  - `?` 한 번에 상태 줄이 2줄 온 적이 있다 (27.9ms·43.6ms, 내용 같음). [W2 확인 목록](../W2/README.md#doc-checklist) 4절 기록은 1줄.
    늦게 온 줄이 다음 명령 `M4 S60` 의 응답에 잘린 채 `ok` 앞에 섞였다 (`CDXYZ):0.000,-0.091,...`). 브리지 파싱에 영향이 있는지는 안 봤음
  - `Z230.72` 를 되풀이해 보내면 230.439 ~ 230.449 에 서고 쌓이지 않음. [W2 확인 목록](../W2/README.md#doc-checklist) 4절 "보고 Z 가 명령보다 ≈0.28mm 낮다" 의
    누적은 보고값을 다음 명령의 출발점으로 쓸 때만 생김

---


<a name="doc-checklist--9-덮고-답해보기"></a>

### 9. 덮고 답해보기

1. Mirobot 의 `RxRyRz` 를 LIBERO proprio 에 넣으려면 무엇을 몇 단계로 바꾸나?


2. 왜 top-down 궤적만으로는 이번 주 검증이 안 되나?


3. LIBERO → Mirobot 방향이 Mirobot → LIBERO 보다 어려운 이유는?


---


<a name="doc-checklist--10-다음-미팅에-가져갈-질문"></a>

### 10. 다음 미팅에 가져갈 질문

- [ ] 같은 액션이 두 로봇에서 다르게 움직임. 정책 출력을 Mirobot 에 옮길 때 액션의 의미를 어떻게 맞출까? (9/17)

  | | 액션 `x = 0.5` 를 한 번 받으면 |
  |---|---|
  | LIBERO Panda | 25mm 앞을 **목표로 잡고**, 한 스텝에 **약 6.5mm** 감 (스프링-댐퍼) |
  | Mirobot | `현재 + 25mm` 로 `G0` 를 보내면 **25mm 를 다 가서 멈춤** (위치 제어) |

  - LIBERO 데모와 Cosmos Policy 의 액션에는 "목표를 앞에 두면 조금씩 따라간다" 는 Panda 컨트롤러 특성이 섞여 있음
    그대로 옮기면 Mirobot 은 한 스텝에 약 4배 크게 움직임. [LIBERO_AXES.md](#doc-libero-axes) 2절
  - 두 로봇이 명령을 받아 움직이는 방식 비교는 [CONTROL.md](#doc-control)
  - 후보: 액션 스케일 조정 / timestep·제어 주기로 맞추기 / Mirobot 데이터로 재학습. timestep·학습은 이번 주 범위 밖이라 방향만 묻음
  - 이번 주 두 방향 재생에는 영향이 없음. LIBERO → Mirobot 은 Panda 의 실제 결과를 기록해 보내고,
    Mirobot → LIBERO 는 closed-loop 추종으로 도착을 확인함

- [ ] 회전 중심이 다름. proprio 를 바꿔 낄 때 손끝을 맞춰야 하나, 플랜지를 맞춰야 하나? (9/21)

  | | 회전 중심 | 위치 보고 |
  |---|---|---|
  | Panda | **파지점** (플랜지에서 97mm) | 파지점 (`eef_pos` = `grip_site`) |
  | Mirobot | **플랜지** (Cartesian `G0`) | 플랜지 |

  - 지금은 플랜지끼리 맞춤. 그러면 플랜지 경로는 정확히 같고 손끝이 `ΔL` 만큼 어긋남
    (`ΔL` = 두 로봇의 플랜지→파지점 길이 차). 표와 계산은 [CONTROL.md](#doc-control) 2-1절
  - 9/20 실물 숫자: 16.59° 기울일 때 팔이 27.0mm 되돌아왔다 (`97 × sin16.59° = 27.7mm`)
  - 손끝을 맞춰야 할 이유: LIBERO proprio 자체가 손끝 좌표임. 바꿔 낄 그 숫자가 손끝임
  - 플랜지를 맞춰야 할 이유: 손목 카메라가 플랜지에 매달림. 그림을 맞추려면 이쪽임
  - Mirobot 의 플랜지→파지점 길이는 재면 된다 (8절, 보류 해제됨). 재고 나면 둘 중 고를 수 있게 되는데,
    무엇을 기준으로 골라야 하는지를 묻음

---


<a name="doc-checklist--관련-문서"></a>

### 관련 문서

- [../meetings/2026-09-14.md](../meetings/2026-09-14.md): 의견 원문과 결정
- [../W2/CHECKLIST.md](../W2/README.md#doc-checklist): 9/13 실물 측정(4절), Cartesian 을 고른 근거(3절)
- [../W2/W2_진행사항.md](../W2/README.md#doc-w2-%EC%A7%84%ED%96%89%EC%82%AC%ED%95%AD): LIBERO 관측/액션 규약
- [CONTROL.md](#doc-control): 두 로봇이 명령을 받아 움직이는 방식
- [../plan/UROP_프로젝트_계획.md](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md): §5 파지 자세, §6 액션 표현
- `cosmos-policy/docs/upstream/LIBERO.md`, `cosmos-policy/docs/upstream/SETUP.md`: 환경 구성

---

<a name="doc-control"></a>

## 명령을 주면 무슨 일이 일어나나 Panda(LIBERO) vs Mirobot


- 확인일: 2026-09-21, 갱신: 2026-09-30(2절 끝·2-1절, 파지점 기준으로 정함), 기준: robosuite 1.4.0 소스, 9/17 LIBERO 측정, 9/17·9/20·9/21 Mirobot 실물
- 측정값: [LIBERO_AXES.md](#doc-libero-axes), 작업: [CHECKLIST.md](#doc-checklist)

둘 다 "손을 어디에 둘지" 를 받는다(Cartesian). 다른 것은 그 목표까지 어떻게 가느냐임


<a name="doc-control--1-한-스텝에-일어나는-일"></a>

### 1. 한 스텝에 일어나는 일

```
Panda (LIBERO)
  받는 것    [Δx Δy Δz Δrx Δry Δrz gripper]    변화량. 1.0 = 0.05m / 0.5rad
     ▼
  목표       목표 = 현재 + 변화량               control_utils.py:135, 177
     ▼
  힘         150 × (목표 − 현재) − 24.5 × 속도   가상의 스프링 + 댐퍼, osc.py:158,319
     ▼
  관절 토크  그 힘을 내는 토크 + 중력 보상       osc.py:345
     ▼
  물리       0.05초 진행 → 목표의 약 25% 만 간다

Mirobot
  받는 것    G0 X Y Z A B C                     절대 좌표 (G90 · M20)
     ▼
  IK         그 자세를 만드는 관절 각도          펌웨어
     ▼
  스텝 모터  그 각도까지 회전 → 도착해서 멈춘다
```


<a name="doc-control--2-비교"></a>

### 2. 비교

| | Panda (LIBERO) | Mirobot |
|---|---|---|
| 명령 형식 | **변화량** (현재 기준): `"control_delta": true` | **절대 좌표** (`G90`·`M20`) |
| 명령 단위 | 단위 없는 `[-1, 1]`, 컨트롤러가 m·rad 로 | mm 와 도 |
| 내부 처리 | 목표와의 차이 → **힘** → 관절 토크 | **IK** → 관절 각도 → 스텝 모터 |
| 한 스텝 뒤 | 목표의 **약 25%** (위치 26%, 회전 23~25%) | **도착**해서 멈춘다 |
| 도착 확인 | 관측을 다시 읽어 오차를 본다 | `?` 로 `Idle` 인지 본다 |
| 막히면 | 힘이 걸린 채 멈춘다 (밀고 있다) | 모터가 계속 돌려다 스텝을 잃을 수 있다 |
| **위치를 어디로 보고하나** | **파지점**: 손가락 사이 (`eef_pos` = `grip_site`). 플랜지에서 공구 축으로 97mm | **플랜지**: 홈 좌표가 링크 길이 합과 맞는다 ([W2 확인 목록](../W2/README.md#doc-checklist) 4절) |
| 회전 중심 | **파지점**(`grip_site`): 손끝이 제자리 | **플랜지**: Cartesian `G0` 로 자세만 바꿀 때 (9/17 실측) |
| 명령하지 않은 축 | 10% 이하로 따라 움직인다 | 자세만 바꾸면 위치 0.07mm 이내 유지 (9/17) |

플랜지 는 팔 끝에서 공구를 붙이는 면이고, 파지점 은 그리퍼 손가락 사이의 무는 점임. 두 로봇이 서로 다른 점의
좌표를 말하므로, 우리 변환은 각자의 길이로 파지점까지 내려 파지점 ↔ 파지점 으로 맞추고, Mirobot 에 줄 때 플랜지로 다시
올린다 (`common/workspace.py`, 9/30 부터: 2-1절). 9/28 까지의 궤적·기록은 플랜지 ↔ 플랜지 로 만들었고, 머리말에
`; point …` 표시가 없는 파일은 그렇게 읽음. Panda 롤아웃에서 `eef_pos`(파지점) 외에 `flange_pos`(`robot0_right_hand`) 를
따로 기록하는 것은 그 계산이 플랜지 자세에서 출발하기 때문임

추종 루프의 도착 판정도 파지점으로 잰다 (`tools/libero_follow.py`: `robot0_eef_pos` 와 파지점 목표를 댄다).
액션 계산은 OSC 가 파지점을 움직이니 파지점일 수밖에 없고, 판정은 같은 오차 함수를 쓰며 따라왔음. 9/28 까지는 변환(플랜지)과
판정(파지점)이 서로 다른 점을 써서 ④ 그림에서 플랜지 잔차가 2mm 선을 넘었음. 9/30 부터는 둘 다 파지점임

측정값과 근거는 [LIBERO_AXES.md](#doc-libero-axes) 2·3절, Mirobot 쪽은 [CHECKLIST.md](#doc-checklist) 8절, ③ "LIBERO eef 위치의 기준점".


<a name="doc-control--2-1-무엇끼리-맞추나--파지점으로-정했다-930"></a>

#### 2-1. 무엇끼리 맞추나: 파지점으로 정했다 (9/30)

"손끝 보정" 이라고 불렀지만 실제로는 무엇끼리 맞출지 고르는 문제임

1. 두 로봇은 서로 다른 점을 보고함. Panda 는 파지점, Mirobot 은 플랜지 (위 표)
2. 그것 자체는 환산으로 처리했음. 같은 종류의 점끼리 비교하도록 양쪽을 맞춰 놓았음. 실물 왕복 0.30mm 가 그 증거임
3. 남는 것은 그리퍼 길이 차이 하나임. 아래 `ΔL`. 자세까지 맞추면 플랜지와 손끝은 같은 막대의 양 끝이라,
   한쪽을 맞추면 다른 쪽이 `ΔL` 만큼 밀림. 어느 쪽을 정확히 재현할지 골라야 함
4. 파지점으로 정했음. 9/30 교수님 회신 ([../meetings/2026-09-28/Professor reply.md](../meetings/2026-09-28/Professor%20reply.md))

플랜지 자세를 양쪽이 똑같이 맞춰도 손끝은 어긋남. 각 로봇의 손끝은 자기 플랜지에서 공구 축으로 `L` 만큼 떨어져 있음

```
손끝 = 플랜지 + R · (0, 0, L)              L = 그 로봇의 플랜지 → 파지점 길이
어긋남 = R · (0, 0, 1) · (L_panda − L_mirobot) = R · (0,0,1) · ΔL
```

크기는 `ΔL` 로 일정하고 방향만 공구 축을 따라 돔. 그래서 top-down 에서는 높이 차로만 보이고,
`θ` 만큼 기울일수록 수평 성분 `ΔL · sin θ` 가 자람

`ΔL = 97 − 55 = 42mm` (9/21 실측). `L_panda` 97mm (`panda_gripper.xml:20-21`),
`L_mirobot` 55mm (자로, ±5mm: [CHECKLIST.md](#doc-checklist) 8절). Mirobot 그리퍼가 42mm 짧음

같은 플랜지 자세에서 Mirobot 손끝이 Panda 손끝보다 공구 축으로 42mm 덜 나감
top-down 이면 Mirobot 손끝이 42mm 위에 있음. Panda 가 책상 위 블록을 문 자세를 그대로 옮기면
Mirobot 집게는 블록 42mm 위에서 닫힘

9/21 궤적(`2026_09_21-mirobot-origin.gcode`)에서 계산한 갈라짐: 크기는 내내 42mm 고 수평 몫만 바뀜

| waypoint | 수직에서 기운 각 | 수평 차이 | 수직 차이 |
|---|---|---|---|
| `home*`, `axis-C`, `retreat` | 0° | 0.0mm | **42.0mm** |
| `approach`~`carry` (`B10`) | 10° | 7.3mm | 41.4mm |
| `place` (`A15 B5 C25`) | 15.8° | 11.4mm | 40.4mm |
| `tilt-down` (`A15 B10 C25`) | 18.0° | 13.0mm | 40.0mm |
| `axis-A`(`A20`) · `axis-B`(`B20`) | 20° | **14.4mm** | 39.5mm |

무엇끼리 맞추면 무엇이 맞나

| 맞추는 점 | 플랜지 경로 | 손끝 경로 | 필요한 값 | 지금 |
|---|---|---|---|---|
| **플랜지 ↔ 플랜지** | **정확히 같다** | **42mm** 어긋난다 | 없음 | **9/28 까지**: 9/20~21 왕복 0.30mm, W4 ④ 98 waypoint 가 이것 |
| **파지점 ↔ 파지점** | 42mm 어긋난다 | **정확히 같다** | Mirobot `L` = 55mm | **9/30 부터 이것**: 교수님 회신. `common/workspace.py` 기본값 |

9/21 전까지 플랜지끼리 맞춘 것은 `L` 값이 없어서였음. Mirobot 은 플랜지만 보고하므로
`L` 없이는 손끝 좌표를 계산할 수 없었음. 잰 값이 생겨 둘 중 고르는 문제가 되었고 ([CHECKLIST.md](#doc-checklist) 10절
둘째 질문, W4 ANSWER ①), 9/30 회신으로 파지점으로 정했음

W3 산출물은 영향받지 않았음. 판정 기준이 "같은 궤적으로 보이는가"(눈)였고, 플랜지·손목 경로는
정확히 같았음. 42mm 는 집게가 실제로 무는 단계에서 문제가 됨. 그래서 그리퍼(W4 ⑤)가 이것에 막혀 있었음

파지점 기준의 대가: `L` 의 ±5mm. Mirobot `L = 55mm` 는 자로 잰 값이고 ±5mm 다. 파지점끼리 맞추면 이 값이
변환식에 들어가는데, 그 크기가 지금까지 보고한 잔차(0.30mm, 2.09mm)보다 큼. 왕복 검증으로는 안 보임
나갈 때와 들어올 때 같은 `L` 을 써서 상쇄된다(`F` 와 같은 구조). 상수 오프셋이라 누적은 아니고,
캘리퍼스로 다시 재서 줄인다 ([../W5/CHECKLIST.md](../W5/README.md#doc-checklist) 7절).

손끝을 맞춰야 하는 이유

| | |
|---|---|
| **LIBERO proprio 가 손끝이다** | `eef_pos` = `grip_site` = 파지점. 이 프로젝트가 하려는 것이 **proprio 를 바꿔 끼우는 것**인데, 바꿔 낄 그 숫자가 손끝 좌표다. 손끝이 안 맞으면 바꿔 끼운 숫자의 의미가 달라진다 |
| **과제가 손끝으로 정의된다** | 무는 곳·놓는 곳이 손끝이다. 플랜지가 맞아도 손끝이 벗어나면 물지 못한다 |
| **top-down 만 보면 안 드러난다** | 수평 어긋남이 `ΔL · sin θ` 라 기울이지 않으면 0 이다. **회전이 든 궤적에서만** 보인다. 이번 주 궤적에 회전을 넣은 이유와 같다 |
| **손목 카메라가 보는 것이 파지점이다** (9/30 회신) | 손목 영상이 정책에 주는 정보는 "손가락 사이 어디에 물체가 있나" 다. 플랜지로 맞추면 Panda 가 블록을 문 순간에도 Mirobot 화면의 블록은 손가락 42mm 아래에 있다 |

정정: "맞바꿈" 은 성립하지 않음. 9/21 에는 "손목 카메라는 플랜지에 매달리므로, 그림을 맞추는 데는 플랜지끼리
맞추는 쪽이 유리하다" 고 적었고, W4 ANSWER ① 4절에도 플랜지 쪽 이유로 이것을 들었음. 틀렸음
카메라는 플랜지·파지점과 같은 강체에 붙어 있어 "플랜지에 매달린다" 는 것이 플랜지를 특별하게 만들지 않고,
두 로봇은 카메라 장착 위치와 그리퍼가 달라 어느 쪽으로 맞춰도 같은 그림은 안 나옴
(원래 괄호에 적어 둔 그대로다). 남는 것은 위 표의 이유들이고, 모두 파지점 쪽임

9/20 실물에서 드러난 모습: 구간 3 에서 `y` 명령이 없는데 팔이 오른쪽으로 27.0mm 되돌아왔음
Panda 가 파지점을 중심으로 16.59° 돌 때 플랜지가 `97 × sin16.59° = 27.7mm` 휘는데, 우리가 그 플랜지 경로를
그대로 옮겼기 때문임. 플랜지 경로는 충실히 옮겼지만, 옮긴 점이 과제와 상관없는 점이었음
([CHECKLIST.md](#doc-checklist) 5-2). 파지점 기준에서는 이 움직임이 사라지지 않고 Mirobot 플랜지가 55mm 로 그리는
15.7mm 짜리 호로 바뀜. 정확히 재현되는 점이 과제가 정의된 점으로 옮겨갈 뿐이다 (`tests/test_workspace.py` 가 이 숫자를 고정한다).


<a name="doc-control--3-panda-를-목표-자세까지-가게-하려면"></a>

### 3. Panda 를 목표 자세까지 가게 하려면

액션은 변화량이라 "여기로 가라" 가 없음. 세 가지를 시뮬에서 재 봤음. 액션 `0.5`(목표 오프셋 25mm)로 x 방향, 9/20.

| 방식 | 2스텝 | 10스텝 | 20스텝 | 40스텝 |
|---|---|---|---|---|
| **① 한 번 주고 기다리기** | 4.3mm | 5.8mm | — | **5.9mm 에서 선다** |
| **② 같은 값을 계속 주기** | 6.7mm | 50.9mm | 115.1mm | 240.2mm (계속 간다) |
| **③ 목표를 고정하고 매 스텝 `(목표 − 현재)/0.05` 로 다시 계산** | 2.4mm | **25.6mm** | 25.8mm | 25.0mm |

- ①이 25mm 에 못 가는 이유: 목표는 매 스텝 `현재 + 액션` 으로 다시 계산됨. 액션을 0 으로 주는 순간
  목표가 "지금 이 자리" 가 되어 당기는 힘이 사라짐. 25mm 라는 목표는 액션을 준 그 한 스텝에만 있었음
- ②는 도달이라는 개념이 없음. 목표가 매 스텝 앞으로 다시 놓여 당근을 쫓듯 계속 감. 멈추려면 액션을 0 으로 줘야 함
- ③이 우리가 쓸 방식임. 9스텝 만에 1mm 안에 들고, 최대 2mm 넘었다가 섬. 액션이 `0.50 → 0.22 → 0.01` 로 저절로 줄어듦
  여러 축이 섞이면 방향을 유지한 채 크기만 줄여야 함. robosuite 는 성분마다 `[-1, 1]` 로 자르므로 (`base_controller.py:120`)


<a name="doc-control--남들은-어떻게-하나"></a>

#### 남들은 어떻게 하나

| 목적 | 방식 |
|---|---|
| 데모 수집 (LIBERO) | 사람이 **SpaceMouse 로 20Hz 텔레오퍼레이션**: 사람이 루프 안에 있다 |
| 정책 평가 | 정책이 관측을 보고 델타를 내면 그대로 `env.step`. 도착 판정 없음 |
| 정해진 자세열 재생 (MimicGen) | **절대 목표를 추적하며 20Hz 로 델타 액션으로 바꾸는 컨트롤러**: ③과 같다. 구간 시작에 보간을 덧붙인다 |

robosuite 에는 `controllers/interpolators/linear_interpolator.py` 와 절대 모드(`control_delta: false`)도 있지만,
LIBERO 설정은 `"interpolation": null` 이고 절대 모드는 문제 보고가 있다 (robosuite 이슈 #139·#562).

③(절대 목표 → 매 스텝 델타)은 표준임. 다만 남들은 정해진 시간에 다음 목표로 넘어가고,
우리는 도착을 확인한 뒤 넘어감. 이번 주가 시간을 보지 않기 때문이다 ([CHECKLIST.md](#doc-checklist) 0절).


<a name="doc-control--4-우리-작업에-주는-영향"></a>

### 4. 우리 작업에 주는 영향

| 방향 | 영향 |
|---|---|
| **LIBERO → Mirobot** (5-2) | **없다.** 명령이 아니라 Panda 가 *실제로 있었던* 자세를 기록해 절대 좌표로 보낸다 |
| **Mirobot → LIBERO** (5-1) | **있다.** Panda 는 목표에 한 번에 닿지 않으므로, 매 스텝 현재를 다시 읽어 목표를 다시 거는 closed-loop 로 간다 |
| 정책을 Mirobot 에 연결 (범위 밖) | **문제가 된다.** 정책은 Panda 컨트롤러 특성이 섞인 변화량을 낸다. 그대로 Mirobot 에 주면 한 스텝에 약 4배 크게 움직인다 → [CHECKLIST.md](#doc-checklist) 10절 미팅 질문 |


<a name="doc-control--5-왜-이렇게-다른가"></a>

### 5. 왜 이렇게 다른가

- Panda 는 사람과 같이 쓰는 로봇이라, 부딪혔을 때 힘이 제한되도록 임피던스 제어를 씀. 목표를 스프링으로 당기는 방식이라
  경로가 부드럽고, 막히면 밀면서 멈춤. LIBERO 데모와 Cosmos Policy 의 액션에는 이 특성이 이미 섞여 있음
- Mirobot 은 교육용 스텝 모터 팔이라, 정해진 각도로 가는 위치 제어임. 힘을 느끼지 못하고 되먹임도 없음
  대신 목표에 정확히 서고, 같은 명령이면 같은 자리에 섬


<a name="doc-control--관련-문서"></a>

### 관련 문서

- [LIBERO_AXES.md](#doc-libero-axes) 2·3절: 실제 이동이 목표의 몇 %인지 측정
- [CHECKLIST.md](#doc-checklist) 8절: Mirobot 실물 확인, 10절: 미팅 질문
- [../meetings/2026-09-28/Professor reply.md](../meetings/2026-09-28/Professor%20reply.md): 파지점으로 정한 회신 (9/30)
- [ROTATION.md](#doc-rotation): 자세를 적는 방법과 변환

---

<a name="doc-conversion"></a>

## 값이 어떻게 바뀌나 Mirobot ↔ LIBERO 변환 파이프라인


- 확인일: 2026-09-23, 갱신: 2026-09-30(기준점을 파지점으로: 2·3절 표시, 4절, 6절), 기준: 9/17 LIBERO 측정, 9/17·9/20 Mirobot 실물
- 관련: 회전 규약 [ROTATION.md](#doc-rotation), 축·측정값 [LIBERO_AXES.md](#doc-libero-axes), 제어 방식 차이 [CONTROL.md](#doc-control), 작업 [CHECKLIST.md](#doc-checklist)


<a name="doc-conversion--1-무엇을-바꾸고-무엇을-안-바꾸나"></a>

### 1. 무엇을 바꾸고 무엇을 안 바꾸나

| | 바꾼다 | 어떻게 |
|---|---|---|
| **자세** | ✓ | 표현(오일러 ↔ 쿼터니언), 저장 순서(`wxyz`/`xyzw`), 기준 프레임 `F` |
| **위치** | ✓ | 단위(m ↔ mm), 원점(기준점 짝), 기준점(플랜지 ↔ 파지점), 스케일 |
| **축 방향** | ✗ | 두 월드 축이 같다. `X↔x`(앞) `Y↔y`(왼쪽) `Z↔z`(위), 부호도 같다 |
| **시간·속도** | ✗ | 이번 주는 정지점 순서만 본다 |


<a name="doc-conversion--2-libero--mirobot-5-2"></a>

### 2. LIBERO → Mirobot (5-2)

`seg1-end` waypoint 하나를 끝까지 따라간 예다 (9/17 복합 동작).

```
① 기록                 flange_pos (-0.1464, +0.0137, +1.2651) m        LIBERO 월드, 플랜지
                       flange_quat_xyzw (0.9874, -0.0004, -0.1583, -0.0002)
                                  ▼
② 저장 순서            wxyz (-0.0002, 0.9874, -0.0004, -0.1583)        quat_xyzw_to_wxyz
                                  ▼
③ 프레임 회전 F⁻¹      (0.9874, 0.0002, 0.1583, -0.0004)               libero_to_mirobot_quat  = q ⊗ F⁻¹
                                  ▼
④ 오일러 (extrinsic XYZ, 도)   A 0.01  B 18.22  C -0.04                quat_to_euler_xyz_deg
                       (relative 모드면 시작 자세를 먼저 빼서 B 14.94)

① 위치 변위            (-0.1464) - (-0.2062) = +0.0598 m  →  +59.81 mm  시작 플랜지 기준
                                  ▼
② Mirobot 홈에 더하기  198.67 + 59.81 = 258.48 mm                      libero_to_mirobot_xyz_mm
                                  ▼
③ G-code               G0 X258.48 Y0.43 Z222.31 A0.01 B14.94 C-0.06
```

- 기준점 짝: "Panda 시작 플랜지 ↔ Mirobot 홈 `(198.67, 0, 230.72)`". 절대 좌표가 아니라 변위를 옮김
- 어느 점끼리: 위 예(9/17 파일)는 플랜지 ↔ 플랜지 다. 9/30 부터 기본은 파지점 ↔ 파지점: 양쪽을 각자의 길이
  (Panda 97mm, Mirobot 55mm)로 파지점까지 내려 변위를 옮기고, G0 에는 Mirobot 플랜지로 올려 적음. 짝은
  "Panda 시작 파지점 ↔ Mirobot 홈 파지점 `(198.67, 0, 175.72)`". 파일 머리말에 `; point grip` 이 붙고, 표시가 없는
  옛 파일은 플랜지로 읽는다 ([CONTROL.md](#doc-control) 2-1절)
- `F` = x축 180°, 오른쪽 곱: Mirobot 은 top-down 을 `(0,0,0)`, LIBERO 는 x축 180° 로 적는다 ([LIBERO_AXES.md](#doc-libero-axes) 4절)
- absolute / relative: 기록된 자세를 그대로 옮길지(absolute), 시작 자세를 `(0,0,0)` 으로 두고 움직임만 옮길지(relative).
  relative 는 Panda 시작의 3.3° 기울기를 지움


<a name="doc-conversion--3-mirobot--libero-5-1"></a>

### 3. Mirobot → LIBERO (5-1)

역순임. 다만 LIBERO 는 "가라" 가 아니라 변화량을 받으므로 추종 루프가 붙음

```
Mirobot G0 / ? 보고값   X Y Z (mm), A B C (도)
        ▼
오일러 → 쿼터니언        euler_xyz_deg_to_quat            extrinsic XYZ = qz ⊗ qy ⊗ qx
        ▼
프레임 회전 F           mirobot_to_libero_quat  = q ⊗ F
        ▼
위치                    mirobot_to_libero_flange_m       홈 기준 변위 → m → Panda 시작에 더함
                                                         (9/30 부터 파지점끼리 — 더한 뒤 Panda 플랜지로 올린다)
        ▼
플랜지 → 파지점          flange_to_grip                   컨트롤러가 움직이는 점이 파지점이라 97mm 내려 목표를 잡는다
        ▼
추종 루프                servo_action = (목표 − 현재) / (0.05m, 0.5rad), 방향 유지하며 크기만 ≤ 1
        ▼
도착 판정                위치 2mm·자세 1° 안 + 한 스텝 이동 0.3mm·0.05° 이하
```


<a name="doc-conversion--3-1-시작-자세를-어떻게-다룰까--relative-와-absolute"></a>

### 3-1. 시작 자세를 어떻게 다룰까: relative 와 absolute

문제: LIBERO Panda 의 시작 자세는 정확한 top-down 이 아니고, task·초기 상태마다 1.5°~6.8° 씩 다름
([LIBERO_AXES.md](#doc-libero-axes) 1절 "왜 기울어져 있나"). Mirobot 은 홈에서 `RxRyRz = (0,0,0)` 으로 딱 떨어짐
둘을 어떻게 짝지을지 정해야 함

두 버전을 다 만들어 봤음. `--orientation` 으로 고른다 (쓰는 쪽·읽는 쪽 둘 다 같은 값이어야 한다).

| | 내보낼 때 (`libero_to_mirobot_gcode.py:61-63`) | 읽어올 때 (`libero_follow.py:74`) | Mirobot `(0,0,0)` 이 뜻하는 것 |
|---|---|---|---|
| **absolute** | `q_mirobot = q_libero ⊗ F⁻¹` | `q_libero = q_mirobot ⊗ F` | **정확한 top-down** |
| **relative** | `q_mirobot = q_libero ⊗ q_시작⁻¹` | `q_libero = q_mirobot ⊗ q_시작` | **그 판의 Panda 시작 자세** (기운 채로) |

이름이 거꾸로 읽힘. 맞춰 주는 쪽은 `absolute` 다. "relative = 기준을 맞춘다" 로 읽히기 쉬운데 반대임
relative 는 시작 기울기를 파일에서 지우는 것이라 Mirobot 이 홈에 그대로 있으면 되고, 맞추는 동작이 없음
absolute 는 Mirobot 이 실제로 그만큼 기울여 Panda 시작 자세를 따라감. 두 파일의 첫 줄이 그 차이임

```
relative   G0 X198.67 Y0.00 Z230.72 A0.00  B-0.00 C0.00     홈 그대로
absolute   G0 X198.67 Y0.00 Z230.72 A-0.01 B 3.28 C0.02     3.28° 기울여 맞춤
           (둘째 줄도 B 4.01 vs B 7.29 — 궤적 전체가 3.28° 씩 옮겨가 있다)
```

| 이름 | 무엇에 상대적/절대적인가 |
|---|---|
| **relative** | **Panda 시작 자세**에 상대적 → 시작이 정의상 0, Mirobot 은 홈에 그대로 |
| **absolute** | **월드 top-down**(`F` 규약)에 절대적 → Panda 가 기울어 있으면 Mirobot 도 기울인다 |


<a name="doc-conversion--결과"></a>

#### 결과

- 왕복 오차는 둘 다 0 임. 같은 값으로 나눴다 곱하므로 대수적으로 정확히 상쇄됨
  실측 왕복 자세 오차 0.05° 가 그 증거다 (9/20~21, [CHECKLIST.md](#doc-checklist) 5-1 (가)).
  시작 기울기는 무시한 것이 아니고, 빼 뒀다가 도로 얹음
- relative 는 대신 절대 대응이 옮겨감. Mirobot 홈을 "기운 Panda 시작 자세" 와 짝지으므로,
  실물 Mirobot 의 절대 자세가 Panda 와 내내 3.28° 다르다 (그날 판의 기울기만큼).
  손끝으로 치면 `97 × sin3.28° = 5.6mm`. 눈으로는 안 보이지만 0 은 아님
- relative 파일은 그 판에 묶임. "그날 그 시작 자세로부터의 회전" 이라, task 나 초기 상태를 바꾸면 뜻이 달라짐
  absolute 는 Mirobot 절대 자세라 어디서 읽든 같음
- 쓰는 쪽과 읽는 쪽이 어긋나면 궤적 전체가 시작 기울기만큼 일정하게 치우친다 (모양은 맞고 통째로 기운다).
  커지는 오차가 아님

| 파일 | 방식 | 실물 |
|---|---|---|
| `2026_09_17-compound-relative.gcode` | relative | **9/20 실행**: 7/7 도착, J5 최대 21.34° |
| `2026_09_17-compound-absolute.gcode` | absolute | 미실행. 시작이 `B 3.28`, J5 약 24.6° 로 추정 |
| `2026_09_21-mirobot-origin.gcode` | absolute | 미실행 (5-1 (나)) |


<a name="doc-conversion--정한-것-921--absolute-를-기본으로-한다"></a>

#### 정한 것 (9/21): absolute 를 기본으로 한다

근거는 하나: 시작 자세가 판마다 다르다 ([LIBERO_AXES.md](#doc-libero-axes) 1절). relative 는 그 판에 묶여 판이 바뀌면
같은 숫자의 뜻이 달라지고, absolute 는 어디서 읽어도 같음
대가는 모든 waypoint 의 `B` 에 시작 기울기(이 판은 3.28°)가 얹혀 J5 가 그만큼 올라가는 것인데,
9/20 relative 실행에서 J5 최대 21.34° 였으므로 absolute 여도 한계까지 여유가 있다고 본다 (한계값은 아래 주의).

경위: 9/17 에는 두 방식을 구현만 해 두었고 선택 근거는 없었음. 9/20 실물에서 relative 파일을 먼저 돌렸고,
absolute 의 대가는 9/21 에 따져 본 것임. 9/17 relative 파일은 실물에서 돈 기록이 있어 그대로 둠

주의: J5 한계값이 두 곳에서 다름. W2 는 계획서 기준 `−180° ~ +40°`, 공식 ROS 패키지 URDF 는 `−205° ~ +36°`.
+36° 라면 21.34° 에서 여유는 14.7° 다. 실물에서 어느 쪽인지 확인 전임


<a name="doc-conversion--4-코드-지도"></a>

### 4. 코드 지도

| 파일 | 맡는 것 |
|---|---|
| `common/rotation.py` | 표현·저장 순서·프레임 회전: 함수는 아래 표 |
| `common/workspace.py` | 위치. `libero_to_mirobot_xyz_mm`, `mirobot_to_libero_xyz_m`, `flange_to_grip`, `grip_to_flange`, `MIROBOT_HOME_MM`. 9/30: 점까지 고르는 `libero_to_mirobot_flange_mm` / `mirobot_to_libero_flange_m` (`point`), `mirobot_flange_to_grip_mm`, `MIROBOT_HOME_GRIP_MM`, 머리말 `; point …` |
| `common/servo.py` | 목표 → 액션. `servo_action`, `pose_gap`, `reached`, `fit_to_unit` |
| `tools/libero_compound_rollout.py` | Panda 복합 동작을 만들고 기록 (LIBERO → Mirobot 의 입력) |
| `tools/libero_to_mirobot_gcode.py` | waypoint → G-code, 되돌려 검산 |
| `tools/run_gcode.py` | G-code 를 Mirobot 에 한 줄씩, 정지 확인, `?` 기록 |
| `tools/roundtrip_check.py` | 실물 보고값을 뽑고 LIBERO 로 되돌려 원본과 비교 |
| `tools/libero_follow.py` | 목표 목록을 Panda 가 따라감 (5-1) |


<a name="doc-conversion--commonrotationpy-의-함수"></a>

#### `common/rotation.py` 의 함수

표준 라이브러리만 쓴다 ([CHECKLIST.md](#doc-checklist) 3절 ②). 비고의 절 번호는 [ROTATION.md](#doc-rotation) 의 절이고, 규약과 근거도 거기 있음

| 함수 | 입력 → 출력 | 비고 |
|---|---|---|
| `euler_xyz_deg_to_quat(rx, ry, rz)` | Mirobot 오일러(도) → `wxyz` | `qz ⊗ qy ⊗ qx` (4절) |
| `quat_to_euler_xyz_deg(q)` | `wxyz` → 오일러(도) | 짐벌락이면 `rx = 0` 으로 몰아준다 (4절) |
| `quat_wxyz_to_xyzw(q)` / `quat_xyzw_to_wxyz(q)` | 저장 순서 변환 | LIBERO 출입구 (5절) |
| `axis_angle_to_quat(vec)` / `quat_to_axis_angle(q)` | axis-angle(rad) ↔ `wxyz` | 짧은 쪽 관례 (8절). robosuite 는 최대 360° |
| `enforce_sign_continuity(quats, q_prev=None)` | 궤적 → 부호 맞춘 궤적 | 직전과 내적 < 0 이면 뒤집기 (7절) |
| `quat_error_axis_angle(q_current, q_target)` | 두 자세 → axis-angle(rad) | **OSC_POSE 액션의 회전 3칸.** 부호를 함수 안에서 맞춘다 (7절) |
| `mirobot_to_libero_quat(q)` / `libero_to_mirobot_quat(q)` | 프레임 회전 | `q ⊗ F` / `q ⊗ F⁻¹`, `FRAME_F` = x축 180° (6절, 9/17 확정) |
| `quat_mul(a, b)` · `quat_conj(q)` · `quat_normalize(q)` · `quat_from_axis_deg(axis, deg)` · `quat_to_matrix(q)` | 보조 | `quat_mul(a, b)` = "b 먼저, a 나중" |


<a name="doc-conversion--두-방향에서-쓰는-순서"></a>

#### 두 방향에서 쓰는 순서

```python
# 5-1  Mirobot → LIBERO
q = euler_xyz_deg_to_quat(rx, ry, rz)          # 도 → wxyz
q = mirobot_to_libero_quat(q)                   # q ⊗ F
proprio_quat = quat_wxyz_to_xyzw(q)             # LIBERO 로
traj = enforce_sign_continuity(traj)            # 궤적 전체에 한 번
action[3:6] = quat_error_axis_angle(q_cur, q_target)   # 추종 루프

# 5-2  LIBERO → Mirobot
q = axis_angle_to_quat(ee_ori)                  # 데이터셋 ee_ori
q = libero_to_mirobot_quat(q)                   # q ⊗ F⁻¹
rx, ry, rz = quat_to_euler_xyz_deg(q)           # G0 A B C
```


<a name="doc-conversion--테스트"></a>

#### 테스트

`tests/test_rotation.py`(13), `tests/test_workspace.py`(11: 9/30 파지점 기준 7개 추가), `tests/test_servo.py`(6). 저장소 최상위에서 `-m` 으로 돌림

```bash
cd ~/UROP && python -m tests.test_rotation
```

설계(T1~T13)와 각 항목이 무엇을 잡는지는 그 파일 주석에 있음
통과 기록은 [CHECKLIST.md](#doc-checklist) 3절 ②. scipy 대조(T12)는 scipy 가 있는 환경(서버 `.venv`)에서만 돔


<a name="doc-conversion--5-어디까지-맞는지-확인됐나"></a>

### 5. 어디까지 맞는지 확인됐나


<a name="doc-conversion--숫자를-어떻게-재나--먼저-이것부터"></a>

#### 숫자를 어떻게 재나: 먼저 이것부터

아래 표의 `mm` 과 `°` 는 전부 같은 방식으로 낸 것임

| | 어떻게 | 코드 |
|---|---|---|
| **위치** | 두 점 사이 **3D 직선거리** `√(Δx²+Δy²+Δz²)`. 축별 값은 원인을 찾을 때만 따로 본다 | `math.dist(...)` |
| **자세** | **두 자세를 겹치는 데 필요한 최소 회전각** (쿼터니언 사이 axis-angle 크기). 오일러 `A B C` 를 각각 뺀 것이 아니다. 짐벌락·부호 뒤집힘에 흔들리지 않게 | `angle_deg(q_a, q_b)` |
| **어느 점** | **플랜지와 파지점을 따로** 낸다 | `e_pos` / `e_grip` |
| **집계** | **waypoint 중 최대값.** 평균이 아니다. 최악이 가려지지 않게 | `max(worst, e)` |

파지점 오차가 플랜지보다 큰 만큼이 자세 오차가 97mm 아래에서 증폭된 몫이다 ([CONTROL.md](#doc-control) 2절).
9/20 은 자세 오차가 0.05° 로 작아 둘이 거의 같게 나왔다 (플랜지 0.30mm, 파지점 0.30mm).

즉 "0.30mm · 0.05°" 는 *waypoint 7개 중 가장 나쁜 곳에서 플랜지가 0.30mm 떨어져 있었고,
자세가 0.05° 돌아가 있었다* 는 뜻임


<a name="doc-conversion--구간별-현황"></a>

#### 구간별 현황

| 구간 | 확인 | 결과 |
|---|---|---|
| 변환 → 역변환 (계산만) | G-code 도구의 검산 | 위치 **0.007mm** · 자세 **0.006°** (파일 반올림 몫) |
| LIBERO → Mirobot 좌표 → LIBERO (시뮬) | `libero_follow --gcode` 로 되따라감 | **2.34mm · 0.34°** → [CHECKLIST.md](#doc-checklist) 5-1 |
| **실물 왕복** (숫자만 왕복, 로봇은 돌지 않음): 변환 → Mirobot 실행 → 보고값 → 역변환 | `roundtrip_check compare` (9/20) | **0.30mm · 0.05°** → [CHECKLIST.md](#doc-checklist) 5-1 (가) |
| 같은 왕복의 **끝에서 끝**: 원본 Panda 자세 vs 되돌아와 다시 세운 Panda 자세 | 위 + 추종 잔차 (9/21) | **2.09mm · 0.35°** (도착 기준을 0.5mm 로 조이면 **0.69mm**) → 5-1 (가) |
| **Mirobot → LIBERO 한 방향**: 명령대로 실물이 가는가 | `run_gcode --auto`, 16 waypoint (9/21) | **16/16 도착, 거부된 줄 0, 0.306mm · 0.015°** → 5-1 (나) |
| **멈추지 않는 실행**: 버퍼가 이어 붙일 때 모서리가 깎이는 양 | `run_gcode --stream` (9/21) | **≤1.35mm · 0.2°** → 5-1 (나) |
| 프레임 회전 `F` | ① Mirobot 실물 `A15`·`B15`·`C20` 방향 (9/17) ② **Mirobot 출발 16-waypoint 궤적을 실물에서 돌려 Panda 영상과 눈으로 대 봄 (9/21)** | 둘 다 같은 쪽 → [LIBERO_AXES.md](#doc-libero-axes) 4절 · [ROTATION.md](#doc-rotation) 6절 |

왕복은 `F` 를 잡지 못함. `F` 는 한 방향 궤적으로만 잡힘. 왜인지는 [CHECKLIST.md](#doc-checklist) 5-1 (가)·(나).
그 한 방향 시험이 9/21 에 끝나면서 이번 주 검증은 닫혔음


<a name="doc-conversion--6-아직-남은-어긋남"></a>

### 6. 아직 남은 어긋남

| | 내용 | 어디에 |
|---|---|---|
| **회전 중심** | Panda 는 파지점, Mirobot(Cartesian `G0`)은 플랜지를 중심으로 돈다. 플랜지끼리 맞추면 손끝이 `ΔL` 만큼 어긋난다. **9/30 부터 파지점끼리** 맞추므로 정확히 재현되는 점이 손끝으로 옮겨갔다 | [CONTROL.md](#doc-control) **2-1절** · 실물 숫자는 [CHECKLIST.md](#doc-checklist) 5-2 |
| **Mirobot 플랜지 → 파지점 길이** | **55mm 로 쟀다 (9/21, 자, ±5mm).** `ΔL = 42mm`. **9/30 회신으로 파지점끼리 맞추기로 해서 이 ±5mm 가 변환식에 들어간다**. 왕복으로는 안 보인다(같은 값으로 나갔다 들어온다). 캘리퍼스로 다시 잰다 | [CONTROL.md](#doc-control) 2-1절 · [../W5/CHECKLIST.md](../W5/README.md#doc-checklist) 7절 |
| **보고 Z 상수 오프셋** | 명령보다 ≈0.28mm 낮게 보고한다. **실제로 그만큼 낮게 간 것으로 본다**. 아래 | 숫자는 [CHECKLIST.md](#doc-checklist) 5-1·5-2, 발견은 [../W2/CHECKLIST.md](../W2/README.md#doc-checklist) 4절 |
| ~~**절대/상대 혼동**~~ | **해결 (9/21).** 쓴 방식대로 읽으면 된다 (`--orientation relative`). 앞으로는 판에 묶이지 않는 **absolute 를 기본**으로 한다 | 위 **3-1절** |


<a name="doc-conversion--보고-z-를-어떻게-다루기로-했나-923"></a>

#### 보고 Z 를 어떻게 다루기로 했나 (9/23)

로봇이 주는 숫자는 명령값과 보고값 둘뿐이고, 둘 다 로봇이 준 것이라 실제 위치를 말해 주지 않음
가르려면 밖에서 재야 하는데 자로는 0.28mm 를 가를 수 없다 (분해능 0.5mm). 그래서 정했음

- 보고값을 실제 위치로 봄. 즉 실제로 0.28mm 낮게 간 것으로 간주함. 불리한 쪽으로 잡는 보수적 선택임
  따라서 왕복 0.30mm 는 진짜 위치 오차이고, 그 대부분이 이 상수 오프셋임
- 0.28mm 를 빼서 숫자를 고치지 않음. 실제 오차라고 보기로 한 이상, 빼는 것은 오차를 숫자에서 지우는 일임
- 단 제어에서는 보고값을 되먹이지 않음. 다음 `G0` 은 직전 명령 좌표 + Δ 로 만듦
  보고값을 출발점으로 쓰면 명령마다 0.28mm 씩 쌓인다 (9/13, 16스텝에 4.5mm: [../W2/CHECKLIST.md](../W2/README.md#doc-checklist) 4절).
  위치 해석에는 쓰되 제어 입력으로는 쓰지 않는다는 뜻임

이 처리는 가정임. `0.01mm` 급 도구(다이얼 게이지, 버니어 캘리퍼스)가 생기면 다시 봄
큰 거리를 움직이거나 되먹여 누적시켜도 갈리지 않음. 상수 오프셋은 양 끝에서 똑같이 빠져 이동량은 정확히 나옴

---

<a name="doc-libero-axes"></a>

## LIBERO 좌표계 확인 ③ 측정 기록


- 측정일: 2026-09-16 ~ 09-21, 1절 출처 확인: 09-23, 기준: `cosmos-policy@18a2acc`, robosuite 1.4.0, `libero_90[7]`, Mirobot 실물 9/17·9/21
- 관련: 작업 목록 [CHECKLIST.md](#doc-checklist) ③, 회전 규약 [ROTATION.md](#doc-rotation), 두 로봇의 명령 방식 비교 [CONTROL.md](#doc-control)

Panda 에 액션 한 성분만 넣고 eef 가 어떻게 움직이는지 봄. 목적은 둘임
Mirobot 과 축을 맞추는 것, 그리고 ROTATION.md 6절의 프레임 회전 `F` 를 정하는 것.


<a name="doc-libero-axes--0-시험-조건"></a>

### 0. 시험 조건

| | |
|---|---|
| 장면 | `libero_90` 의 `KITCHEN_SCENE1_open_the_top_drawer_of_the_cabinet`: 물체 2개 + 캐비닛. 테이블 윗면 z ≈ 0.90m |
| 로봇·컨트롤러 | `MountedPanda`, `OSC_POSE` 기본 설정 (`control_delta: true`, 액션 1.0 = 목표 오프셋 0.05m / 0.5rad) |
| 순서 | `set_init_state` → dummy 30스텝 안정 → 한 성분만 20스텝 |
| 도구 | `python -m tools.libero_axis_probe --axis <x·y·z·rx·ry·rz> --value <값>` |
| 남는 것 | 영상 `rollouts/<날짜>/axis_probe/`, 스텝별 원본 값 `data/axis_probe/*.jsonl` (둘 다 gitignore) |
| 영상 | 2×2 격자: agentview(정면·가까움) · frontview(정면·멀리) / sideview(옆) · birdview(위) |

- 시뮬은 결정적임. 같은 명령을 두 번 돌리면 소수점까지 같다 (`Δz +0.5` 를 9/16·9/17 두 번: 둘 다 +123.4mm)
- 로봇 베이스는 모든 장면에서 평행이동만 함. `(−0.16 − 테이블길이/2, 0, 0)`, 회전 없음 (`mounted_panda.py:41-48`).
  로봇은 어느 장면에서든 월드 `+x` 를 봄. 축 결과는 장면과 무관하고 원점만 달라짐


<a name="doc-libero-axes--1-첫-관측-eef_quat--top-down-인가"></a>

### 1. 첫 관측 `eef_quat`: top-down 인가

그렇음. 세 관측 모두 x축 둘레 약 180° 이고 그리퍼가 아래를 봄

| 관측 | 원본 `xyzw` | axis-angle | eef z축 방향 (월드) | x축 180° 와의 차이 |
|---|---|---|---|---|
| `libero_10[0]` 첫 관측 (9/15, ①) | `(0.9998, −0.0122, 0.0146, −0.0012)` | 179.86° | `(0.029, 0.002, −1.000)` | y 1.7°, z 1.4° |
| `libero_90[7]` `set_init_state` 직후 | `(0.9995, 0.0033, −0.0293, −0.0067)` | 179.23° | `(−0.059, 0.013, −0.998)` | y 3.4° |
| `libero_90[7]` 안정 30스텝 뒤 | `(0.9996, 0.0002, −0.0286, 0.0001)` | 179.99° | `(−0.057, 0.000, −0.998)` | **y 3.3°** |

- `xyzw` 로 `[1, 0, 0, 0]` 근처임. CHECKLIST ③ 의 판정 기준 그대로
- eef z축 방향은 회전행렬의 3열임. top-down 이면 `(0, 0, −1)`: 그리퍼가 바닥을 봄
- 정확히 수직은 아님. `libero_90[7]` 은 월드 y축 둘레로 3.3° 기울어, 그리퍼 끝이 로봇 베이스 쪽(`−x`)을
  조금 향한다 (z축 방향의 x 성분 −0.057)
- 안정 30스텝 동안 자세 변화는 0.78° 이하: 안정 단계가 자세를 바꾸지 않음


<a name="doc-libero-axes--왜-기울어져-있나-921"></a>

#### 왜 기울어져 있나 (9/21)

두 층이 겹친 것임. 둘 다 시뮬에서 직접 확인했고, 9/23 에 소스로 출처를 확인했음

| 층 | 값 | 출처 |
|---|---|---|
| **LIBERO 가 정한 Panda 준비 관절각** `init_qpos` = `[0, −0.161, 0, −2.4446, 0, 2.2268, 0.7854]` | 그대로 순기구학만 돌리면 **3.25°** | LIBERO `envs/robots/mounted_panda.py` (주석 없음). robosuite 가 아니다 |
| **초기 상태마다의 흔들림**: reset 때 관절마다 **가우시안 노이즈 σ = 0.02 rad**. 그 상태를 `init_state`(51칸 **저장된 시뮬 상태**: 시간 + 관절 7 + 그리퍼 2 + 물체)로 저장해 둔 것 | 합쳐서 **1.5° ~ 6.8°**. 두 초기 상태의 관절 편차 **RMS 0.018 rad**: 노이즈 크기와 맞는다 | robosuite 1.4.0 `robots/robot.py` 가 `initialization_noise="default"` 를 `{"magnitude": 0.02, "type": "gaussian"}` 로 바꾸고, LIBERO `bddl_base_domain.py` 가 `"default"` 를 넘긴다 |

3.25° 는 관절값에서 바로 나옴. 관절 1·3·5 가 0 이면 팔이 한 평면에서 접혀 그리퍼 기울기가 `q2 − q4 − q6` 이 되는데,
`−0.161 + 2.4446 − 2.2268 = 0.0568 rad = 3.25°` 다. 같은 식으로 robosuite 기본 Panda 는 −7.29°, Franka 공식 `ready` 자세는 0° 임

- `init_qpos` 는 top-down 을 목표로 역산한 값이 아닌, 정해 둔 준비 자세임. 팔을 테이블 위 적당한 높이·거리에 두는 것이 목적이라 수직일 이유가 없음
- 노이즈는 물체 배치에 더해 로봇 시작 자세까지 흔들어, 출발 자세가 약간 달라도 정책이 흔들리지 않는지(강건성)를 보려는 것으로 읽음. 궤적 암기 방지가 목적은 아니라고 봄. 물체 배치가 이미 판마다 달라 궤적을 통째로 외울 수는 없음
  (LIBERO 논문이 task 를 "초기 상태 분포 + 목표" 로 정의한다, 2.2절). 두 "이유" 는 코드·논문에 명시된 문장이 아니라 해석임
[../PAPERS.md](../PAPERS.md) 참조: LIBERO 논문에 로봇 초기 자세 이야기는 없음

```
기본값     [ 0.0000, -0.1610,  0.0000, -2.4446,  0.0000,  2.2268,  0.7854]  → 3.25°
초기상태 0 [ 0.0245, -0.1789,  0.0123, -2.4505,  0.0218,  2.2133,  0.8022]  → 3.46°
초기상태 1 [-0.0083, -0.1716,  0.0069, -2.4019,  0.0161,  2.2121,  0.7893]  → 1.50°
```

task·초기 상태마다 다름. `libero_90` KITCHEN_SCENE1 은 3.46 / 1.50 / 1.51°,
`libero_10[0]` 은 2.19 / 6.82 / 2.36°, `libero_10[3]` 은 6.28 / 3.81 / 4.40°.
그러니 어떤 고정된 수로 적어 두면 안 됨. 코드는 실행할 때 실제 시작 자세를 읽음
(`tools/libero_follow.py` 의 `read_pose(obs)`).
- axis-angle 의 축이 `−x` 로 나오는 것은 `common/rotation.py` 가 짧은 쪽(≤180°)을 고르기 때문임
  `+x` 둘레 180.14° 와 같은 자세다 (ROTATION.md 5절)

ROTATION.md 6절의 전제 "LIBERO top-down = x축 180°" 가 맞음. `F` 를 정할 때 이 값을 기준으로 씀
기준 자세 자체가 몇 도 기울어 있는 것을 ④ 에서 어떻게 다룰지는 정해졌음
[CONVERSION.md](#doc-conversion) 3-1절 (relative 와 absolute 두 버전을 만들어 보고 absolute 로 간다).


<a name="doc-libero-axes--2-위치-축--δx-δy-δz"></a>

### 2. 위치 축: `Δx` `Δy` `Δz`

액션 축 = 월드 축이고 부호도 같음. LIBERO 월드는 `+x` 앞(베이스에서 멀어짐), `+y` 로봇 기준 왼쪽, `+z` 위: 오른손 좌표계임

액션 0.5 × 20스텝. 합계는 안정 30스텝이 끝난 자리에서부터 잼

| 시험 | 합계 Δx | Δy | Δz (mm) | 스텝당 (마지막 10스텝) | 곁가지 | 회전 x / y / z (°) |
|---|---|---|---|---|---|---|
| `Δx +0.5` | **+115.1** | +0.3 | −11.0 | +6.42 | 10% | 0.03 / −0.19 / 0.01 |
| `Δx −0.5` | **−116.8** | −0.3 | +6.6 | −6.56 | 6% | −0.01 / −0.02 / −0.02 |
| `Δy +0.5` | −4.2 | **+125.2** | −2.1 | +6.54 | 3% | 0.05 / −0.15 / 0.06 |
| `Δy −0.5` | −3.4 | **−125.4** | −1.5 | −6.55 | 3% | −0.02 / −0.15 / −0.04 |
| `Δz +0.5` | −6.6 | +0.2 | **+123.4** | +6.43 | 5% | −0.02 / −0.24 / −0.02 |
| `Δz −0.5` | −0.7 | −0.4 | **−126.9** | −6.67 | 1% | 0.04 / −0.11 / 0.04 |

곁가지 = 명령하지 않은 축 중 가장 큰 이동 ÷ 주 이동.


<a name="doc-libero-axes--영상에서-보이는-방향"></a>

#### 영상에서 보이는 방향

| 액션 | agentview (정면) | sideview (옆) | birdview (위) | 로봇 기준 |
|---|---|---|---|---|
| `Δx +` | 카메라 쪽으로 다가옴 (화면 아래·커짐) | 화면 왼쪽 | 화면 아래 | **앞** |
| `Δy +` | 화면 오른쪽 | 카메라 쪽 | 화면 오른쪽 | **왼쪽** |
| `Δz +` | 화면 위 (프레임 밖으로) | 화면 위 | 거의 그대로 | **위** |

- agentview 는 로봇을 마주 봄. 그래서 로봇의 왼쪽이 화면 오른쪽에 나옴. 거울처럼 좌우가 바뀜
  ⑤ 에서 영상 시점을 미팅 자리의 Mirobot 과 맞출 때 이 점을 씀
- sideview 카메라는 월드 `y = +1.28`, birdview 는 로봇이 화면 위쪽에 있고 `+x` 가 화면 아래임


<a name="doc-libero-axes--읽을-것"></a>

#### 읽을 것

- 명령한 축만 크게, 부호대로 움직임. 곁가지는 10% 이하이고 가장 큰 것이 `Δx +` 때 z −11mm 임
  같은 현상이 robosuite 이슈 #218 에 보고돼 있음. 이 해상도에서 11mm 는 3픽셀쯤이라 영상으로는 안 보임
- 위치만 움직이면 자세는 0.24° 이하로만 변함. 위치와 자세가 따로 놀아서 축을 하나씩 시험하는 방식이 성립함
- 실제 이동은 목표 오프셋의 약 26% 다. 액션 0.5 는 "25mm 를 가라" 가 아니라 "현재에서 25mm 앞을 목표로 잡아라" 임
  (`robosuite/utils/control_utils.py:135`: `goal = current + delta`). 컨트롤러는 목표와 손 사이에 스프링(`kp = 150`)과
  댐퍼(`kd = 2√kp ≈ 24.5`)를 건 것과 같아서, 목표를 쫓는 속도가 한 스텝(0.05초)에 약 6.5mm 로 계산되고 실측과 맞음
- 기록과 영상은 같은 시뮬 상태에서 나옴. `eef_pos` 는 `sim.data.site_xpos` 를 그대로 읽은 값이다 (`single_arm.py:305`)

④ 추종 루프는 "변화량을 한 번 넣으면 도착한다" 를 전제할 수 없음. 매 스텝 현재 위치를 다시 읽어 목표를
`(waypoint − 현재) / 0.05m` 로 다시 잡는 closed-loop 로 간다 ([CHECKLIST.md](#doc-checklist) 5-1).



<a name="doc-libero-axes--3-회전-축--δrx-δry-δrz"></a>

### 3. 회전 축: `Δrx` `Δry` `Δrz`

액션의 회전 3칸 = 월드 x·y·z 축 둘레 회전이고 부호는 오른손 규칙 그대로임. 공구 축이 아니라 월드 축 기준임
(robosuite 가 델타를 왼쪽에 곱함. `control_utils.py:177`).

액션 0.2 × 20스텝 (한 스텝 목표 0.1rad = 5.73°). 회전은 월드 프레임 axis-angle 로 잼

| 시험 | 회전 x / y / z (°) | 스텝당 (마지막 10스텝) | 위치 변화 x / y / z (mm) | 그리퍼 방향(eef z축) 시작 → 끝 |
|---|---|---|---|---|
| `Δrx +0.2` | **+27.54** / −1.44 / +0.27 | +1.43° (25%) | −2.8 / +6.1 / −1.5 | `(−0.06, 0.00, −1.00)` → `(−0.03, +0.46, −0.89)` |
| `Δrx −0.2` | **−27.46** / −1.72 / −0.22 | −1.42° (25%) | −3.9 / −6.4 / −2.5 | → `(−0.03, −0.46, −0.89)` |
| `Δry +0.2` | −0.07 / **+24.21** / −0.08 | +1.32° (23%) | −15.9 / +0.1 / −9.8 | → `(−0.46, 0.00, −0.89)` |
| `Δry −0.2` | +0.02 / **−24.46** / +0.16 | −1.34° (23%) | +12.8 / −0.6 / +12.7 | → `(+0.36, 0.00, −0.93)` |
| `Δrz +0.2` | +0.47 / +0.14 / **+25.34** | +1.31° (23%) | +0.1 / +1.8 / +0.1 | 그대로. eef x축이 `(+1.00, 0, −0.06)` → `(+0.90, +0.43, −0.06)` |
| `Δrz −0.2` | −0.45 / +0.16 / **−25.36** | −1.31° (23%) | +0.3 / −2.3 / +0.2 | 그대로. eef x축 → `(+0.90, −0.43, −0.06)` |


<a name="doc-libero-axes--영상에서-보이는-모습-917-눈으로-확인"></a>

#### 영상에서 보이는 모습 (9/17 눈으로 확인)

손끝(파지점)은 거의 제자리이고 그 위의 손이 돔. 컨트롤러가 파지점을 회전 중심으로 쓰기 때문임
(`controller.eef_name = gripper0_grip_site`). 그래서 "그리퍼가 어느 쪽을 향하게 되나" 로 읽음
손끝이 그쪽으로 움직이는 것이 아님

| 액션 | 보는 카메라 (그 축의 `+` 쪽에 있다) | 손 블록 | 그리퍼가 향하게 되는 쪽 |
|---|---|---|---|
| `Δrx +` | frontview: `+x` 쪽에서 로봇을 마주 봄 | 화면에서 **반시계** 약 27° | 로봇 기준 **왼쪽** (`+y`) |
| `Δry +` | sideview: `+y` 쪽 | 화면에서 **반시계**, 손가락이 화면 오른쪽 아래(베이스 쪽) | **뒤** (`−x`) |
| `Δrz +` | birdview: `+z` 쪽 (위) | 화면에서 **반시계**, 수평 유지 | 아래 그대로, 위에서 보아 반시계로 돈다 |

- 세 카메라 모두 해당 축의 `+` 쪽에서 보고 있어서, 양의 회전이 전부 반시계로 보임. 오른손 규칙 그대로임
- `Δrx +` 때 frontview 에서 손 블록 위의 원통(링크 6)이 카메라 쪽으로 크게 넘어감. Panda 는 관절이 7개라
  손을 돌릴 때 위쪽 링크도 자세를 바꿈. 축 판단은 손 블록으로 함
- 계산으로도 같음. 아래를 보는 그리퍼 방향 `(0, 0, −1)` 에 오른손 회전을 걸면 `Rx(θ)` 는 `(0, sinθ, −cosθ)`,
  `Ry(θ)` 는 `(−sinθ, 0, −cosθ)`. 기록된 그리퍼 z축 방향과 맞음


<a name="doc-libero-axes--읽을-것-1"></a>

#### 읽을 것

- 실제 회전도 목표 오프셋의 약 23~25% 다. 위치(26%)와 같은 스프링-댐퍼 특성
- 회전하는 동안 위치도 조금 움직임. 최대 `Δry +` 때 16mm. 컨트롤러의 기준점은 `grip_site`(파지점) 인데
  (`controller.eef_name = gripper0_grip_site`), 손목을 크게 꺾으면 그 점이 정확히 고정되지 않음. ④ 추종 루프는
  위치도 매 스텝 다시 맞추므로 문제되지 않음
- Panda 손가락은 시작 자세에서 월드 `y`(좌우)로 벌어짐. 두 손가락 끝 사이 벡터가 `(0, −96, 0)`mm (시뮬에서 직접 잼)


<a name="doc-libero-axes--4-mirobot-축-대응과-프레임-회전-f"></a>

### 4. Mirobot 축 대응과 프레임 회전 `F`


<a name="doc-libero-axes--위치-축-대응-917"></a>

#### 위치 축 대응 (9/17)

| 방향 | LIBERO (2절) | Mirobot (9/13 실측, `../W2/CHECKLIST.md:688`) |
|---|---|---|
| 앞 | `+x` | `X+`: 홈에서 앞 |
| 왼쪽 | `+y` | `Y+`: J1+ 5° 에서 `Y +17.3` 과 `Rz +5` 가 같은 부호. **9/17 눈으로 확인** |
| 위 | `+z` | `Z+`: J3+ 로 팔뚝이 내려가면 `Z −14.7` |

`X↔x`, `Y↔y`, `Z↔z`, 부호도 같음. 두 월드 좌표계는 평행이동만 다르고 회전은 없음

- Mirobot 의 "`Y+` = 왼쪽" 은 J1 을 위에서 보아 반시계(`Rz+`)로 돌렸을 때 `Y` 가 늘었다는 기록과 오른손 규칙에서
  유도한 값이었음. 9/17 실물에서 눈으로 확인했음. `G0 ... Y30` 이 로봇 기준 왼쪽으로 갔다 ([CHECKLIST.md](#doc-checklist) 8절)
- 원점은 다름. Mirobot 은 베이스 기준, LIBERO 는 월드 기준이고 베이스가 `(−0.16 − 테이블길이/2, 0, 0)` 에 있음
  원점 맞추기는 [CHECKLIST.md](#doc-checklist) 5-1


<a name="doc-libero-axes--위치-축이-f-에-주는-의미"></a>

#### 위치 축이 `F` 에 주는 의미

ROTATION.md 6절의 일반형은 `q_libero = W ⊗ q_mirobot ⊗ T` 다 (`W` 월드 정렬, `T` 공구 정렬).

- 월드 축이 같으므로 `W` 는 항등임. 6절의 두 후보 중 왼쪽 곱(pre, 월드 축이 돌아가 있음) 은 탈락 쪽임
- 남는 것은 오른쪽 곱(post): 공구 좌표축만 돌아가 있는 경우임
- `T` 가 x축 180° 인지 y축 180° 인지는 두 로봇에서 손가락이 벌어지는 방향을 어느 축으로 정의했느냐에 달려 있음
  위치 축으로는 가릴 수 없고 3절 회전 축 시험이 필요함


<a name="doc-libero-axes--회전-축-대응-917"></a>

#### 회전 축 대응 (9/17)

Mirobot 쪽은 9/13 관절 프로브 기록이다 (`../W2/CHECKLIST.md:676-681`). 보고 위치는 손목 중심에서 24.29mm 아래의 플랜지임

| 회전 | LIBERO: 그리퍼가 향하는 쪽 (3절) | Mirobot: 플랜지 (9/13) |
|---|---|---|
| `Rx +` | `+y` | J4 +5° → `Rx +5`, **`Y +2.116`** (= 24.29·sin5°) |
| `Ry +` | `−x` (뒤) | J5 +5° → `Ry +5`, **`X −2.116`** ("플랜지 뒤로") |
| `Rz +` | 위에서 보아 반시계 | J6 +5° → `Rz +5` 위치 불변 / J1 +5° → `Rz +5`, `Y +17.3` |

회전 중심은 두 로봇이 다르지만 방향은 같음. 중심 차이와 그 여파는 [CONTROL.md](#doc-control) 2-1절, 실물 확인은
[CHECKLIST.md](#doc-checklist) 8절. 위 표의 플랜지 이동(`Y +2.116` 등)은 9/13 관절 모드에서 관절 하나만 돌린 결과라
손목 중심으로 돈 것임. 축 대응에는 방향만 씀

같은 월드 축, 같은 부호, 같은 방향으로 기움. 두 로봇 모두 "아래를 보는 공구에 월드 축 둘레 오른손 회전" 임


<a name="doc-libero-axes--두-후보를-데이터에-대-보기"></a>

#### 두 후보를 데이터에 대 보기

LIBERO 에서 잰 자세를 `F = x축 180°` 로 되돌려 Mirobot `RxRyRz` 로 읽었음
post 는 `q_mirobot = q_libero ⊗ F⁻¹`, pre 는 `q_mirobot = F⁻¹ ⊗ q_libero`.

| LIBERO 에서 잰 것 | post 로 읽으면 | pre 로 읽으면 | Mirobot 에서 같은 기울기의 부호 |
|---|---|---|---|
| 시작 자세 (그리퍼가 뒤로 3.3° 기움) | `(0.0, +3.3, 0.0)` | `(0.0, −3.3, 0.0)` | 뒤로 = **`Ry +`** |
| `Δrx +0.2` 의 변화 | `Rx +27.6` | `Rx +27.6` | `+y` 를 향해 기움 = **`Rx +`** |
| `Δry +0.2` 의 변화 | `Ry +24.2` | `Ry −24.2` | 뒤를 향해 기움 = **`Ry +`** |
| `Δrz +0.2` 의 변화 | `Rz +25.3` | `Rz −25.3` | 반시계 = **`Rz +`** |

- post 는 네 줄 모두 맞고, pre 는 y·z 에서 부호가 뒤집힘. ROTATION.md 6절의 예측(홈에서는 같고 `Ry`·`Rz` 에서
  갈린다)과 같음. x축 180° 로 켤레를 취하면 x 회전은 그대로, y·z 회전은 부호가 바뀌기 때문임
- 위치 축 결과(월드 축이 같다)와도 일관됨


<a name="doc-libero-axes--결론--확정-917"></a>

#### 결론: 확정 (9/17)

`q_libero = q_mirobot ⊗ F`, `F = x축 180°` (오른쪽 곱, post).
Mirobot 의 월드 축 회전이 LIBERO 에서도 같은 월드 축 회전으로 옮겨지고, 둘 사이에는 공구 좌표축의 고정 회전만 있음

확정 근거: 실물 두 가지 (9/17, [CHECKLIST.md](#doc-checklist) 8절)

1. Mirobot `Y+` 는 로봇 기준 왼쪽이다 (눈). J1 부호에서 유도한 값과 같아 좌표계 손잡이가 같고 위 표가 그대로 섬
2. Mirobot 그리퍼 조는 홈에서 좌우(`Y`)로 벌어진다 (눈): Panda 도 좌우(`y`). "Mirobot 홈 = LIBERO 시작 자세" 대응에서
   조의 방향까지 맞으므로 `F` 에 공구 축 둘레 90° 는 붙지 않음


<a name="doc-libero-axes--앞으로-채울-것"></a>

### 앞으로 채울 것

없음. 마지막 미결이던 4절 프레임 회전 `F` 는 확정됐다 (9/17): 9/21 Mirobot 출발 궤적 실물 실행에서
한 번 더 확인했다 ([CHECKLIST.md](#doc-checklist) 5-1 (나)).

---

<a name="doc-rotation"></a>

## 회전 표현과 변환 Mirobot ↔ LIBERO


- 확인일: 2026-09-21, 기준 코드: `cosmos-policy@18a2acc`, 9/13·9/17·9/21 Mirobot 실측
- 작업 목록: [CHECKLIST.md](#doc-checklist) ②

위치는 `x y z` 뿐이라 단위와 원점만 맞추면 됨. 자세는 적는 방법이 여러 가지이고
우리 파이프라인에 그 셋이 전부 나옴. 그래서 변환이 필요함


<a name="doc-rotation--1-회전을-적는-세-가지-방법"></a>

### 1. 회전을 적는 세 가지 방법

| | 개수 | 장점 | 단점 |
|---|---|---|---|
| **오일러각** `Rx Ry Rz` | 3 | 사람이 읽을 수 있다. "10° 기울였다" 가 보인다 | **순서 규약이 12가지**, 짐벌락 |
| **쿼터니언** `w x y z` | 4 (norm=1) | 규약 문제도 짐벌락도 없다. 합성·보간이 안정적 | 사람이 못 읽는다, `q = −q`, **저장 순서가 둘**(`wxyz`/`xyzw`) |
| **axis-angle** | 3 | 짐벌락 없이 3개. **델타를 적기 좋다** | 180° 근처에서 같은 자세를 두 가지로 적을 수 있다 |

- 오일러각: x·y·z 축 둘레로 차례로 돌린 각도. 어느 축부터 도는지, 돌아간 축을 기준으로
  다시 도는지에 따라 규약이 갈림. 같은 숫자 `(10, 20, 30)` 이 규약에 따라 다른 자세다 (4절)
- 쿼터니언: 4개짜리 단위 벡터. 회전을 곱으로 합칠 수 있고 특이한 자세가 없음
- axis-angle: `축 단위벡터 × 각도(rad)`. 예: `(0, 0, 1.57)` 은 z축 둘레로 90°


<a name="doc-rotation--2-우리-파이프라인의-어디에-무엇이-있나"></a>

### 2. 우리 파이프라인의 어디에 무엇이 있나

| 자리 | 표현 | 근거 |
|---|---|---|
| Mirobot 보고 `Cartesian(XYZ RxRyRz)` | **오일러각** (도) | `robot/serial_bridge.py:180` |
| Mirobot 명령 `G0 ... A B C` | **오일러각** (도) | `common/gcode.py:35` |
| LIBERO 정책 입력 `proprio` 의 `eef_quat` | **쿼터니언** (`xyzw` **확정**, 5절) | `robosuite/robots/single_arm.py:309` |
| 우리 STATE 벡터 5~8 칸 | **쿼터니언** (`wxyz`) | `common/schema.py:27` |
| LIBERO 데이터셋 `ee_ori` | **axis-angle** | `regenerate_libero_dataset.py:237, 313` |
| 정책 출력 액션 `Δrx Δry Δrz` | **axis-angle 델타** (**확정**, 5절 끝) | `robosuite/controllers/osc.py:250` |

셋을 서로 직접 잇는 함수를 6개 만들면 금방 엉킴. 쿼터니언을 가운데 두고 양쪽만 만듦

```
오일러각 (Mirobot)   ─┐                 ┌─ 쿼터니언 xyzw (LIBERO proprio)
                      ├─ 쿼터니언 wxyz ─┤
axis-angle (데이터셋) ─┘                 └─ 오일러각 (Mirobot 명령)
```


<a name="doc-rotation--3-바꿔야-할-것은-네-층이다"></a>

### 3. 바꿔야 할 것은 네 층이다

"오일러 → 쿼터니언" 은 첫 층일 뿐임. 나머지 세 층이 조용히 틀리기 쉬움

| 층 | 무엇 | 틀리면 |
|---|---|---|
| 1. 표현 | 오일러각 ↔ 쿼터니언 ↔ axis-angle | 자세가 아예 엉뚱해진다 |
| 2. 단위·규약 | 도/rad, extrinsic XYZ 순서 (4절) | 축이 섞이거나 부호가 반대로 |
| 3. 저장 순서 | `wxyz` ↔ `xyzw` (5절) | 값은 그럴듯한데 자세가 다르다 |
| 4. 기준 프레임 | Mirobot top-down = `(0,0,0)`, LIBERO top-down = x축 180° (6절) | 전체가 180° 돌아간 채로 나온다 |

4층이 특히 눈에 안 띔. 두 로봇이 "회전 없음" 으로 삼는 기준 자세가 서로 다름
그리퍼가 똑같이 아래를 봐도 Mirobot 은 `(0,0,0)` 으로, LIBERO 는 x축 180° 로 적음
표현 변환이 완벽해도 프레임을 안 맞추면 Panda 가 뒤집힌 채 움직임

> 위치는 이 네 층과 무관함. mm → m 과 원점만 맞추면 됨. 다만 원점이 서로 다름
> Mirobot 홈은 베이스 기준 `(198.67, 0, 230.72)mm`, LIBERO 샘플은 월드(바닥) 기준
> `(−0.046, −0.004, 0.702)m`. 원점 맞추기는 [CHECKLIST.md](#doc-checklist) 5-1.


<a name="doc-rotation--4-extrinsic-xyz--mirobot-의-오일러각-규약"></a>

### 4. extrinsic XYZ: Mirobot 의 오일러각 규약

오일러각 규약은 12가짐. 축 순서 6가지(XYZ, XZY, YXZ, YZX, ZXY, ZYX) × 기준축 2가지.
그래서 `(10, 20, 30)` 이라는 숫자만으로는 자세가 정해지지 않음

| | 어느 축 둘레로 도나 |
|---|---|
| **extrinsic** (고정축) | 세 번 다 **월드에 박힌** x·y·z 축. 앞의 회전과 무관하게 축은 그대로 |
| **intrinsic** (몸체축) | **방금 돌아간 물체를 따라간** 축. 물체가 기울면 다음 회전축도 같이 기운다 |

나중에 적용하는 회전이 왼쪽에 붙음

```
extrinsic XYZ :  R = Rz(rz) · Ry(ry) · Rx(rx)     ← Mirobot
intrinsic XYZ :  R = Rx(rx) · Ry(ry) · Rz(rz)
```

> 같은 회전을 두 이름으로 부름. `extrinsic XYZ`(고정축 x→y→z)와 `intrinsic ZYX`(몸체축 z→y→x)는
> 완전히 같다 (수치 확인 차이 `5.6e-17`). 고정축은 새 회전이 왼쪽에, 몸체축은 오른쪽에 붙어서
> 순서를 뒤집으면 같은 곱 `Rz·Ry·Rx` 가 됨. scipy 라면 `from_euler("xyz", ...)`(소문자 = extrinsic)와
> `from_euler("ZYX", [rz, ry, rx])`(대문자 = intrinsic)가 같은 값임

규약을 틀리면 45° 어긋남. 같은 숫자 `(30, 40, 50)` 을 두 규약으로 읽으면 자세가 44.90°,
그리퍼가 가리키는 방향이 28.83° 차이 남. 영상에서 바로 보이는 크기임


<a name="doc-rotation--913-에-어떻게-가려냈나"></a>

#### 9/13 에 어떻게 가려냈나

J5 를 10° 기울이고(y축), 이어서 J6 를 10° 돌렸다(기울어진 공구축). [W2 확인 목록](../W2/README.md#doc-checklist) 4절.

| | `RxRyRz` |
|---|---|
| Mirobot 이 보고한 값 | `(1.755, 9.853, 10.151)` |
| **extrinsic XYZ** 의 예측 | `(1.754, 9.847, 10.151)`: 소수 셋째 자리까지 일치 |
| **intrinsic XYZ** 의 예측 | `(0, 10, 10)` |

결정적인 것은 첫 값임. x축 둘레로는 돌린 적이 없음. intrinsic 이면 `Rx = 0` 이어야 하는데
로봇은 `1.755` 를 보고했음. 10° 기울인 뒤의 공구축은 더 이상 월드 z축이 아니고, 그 회전을
고정축만으로 적으려면 x 성분이 조금 필요함. extrinsic 이라는 증거임

보고값을 물리 회전 `Ry(10)·Rz(10)` 과 맞춰 본 행렬 오차도 같음. extrinsic `0.0001`, intrinsic `0.0302`.


<a name="doc-rotation--코드에-남길-것"></a>

#### 코드에 남길 것

- `R = Rz(rz) · Ry(ry) · Rx(rx)`, 단위는 도. 쿼터니언으로 쓰면 `qz ⊗ qy ⊗ qx`
- 짐벌락은 `ry = ±90°` 에서 생김. `rx` 와 `rz` 가 한 자유도로 합쳐져 값이 여러 가지가 됨
  자세를 크게 기울이는 task 로 가기로 했으므로(9/14) 이 경우를 따로 처리함


<a name="doc-rotation--5-wxyz-vs-xyzw--조용히-틀리는-층"></a>

### 5. `wxyz` vs `xyzw`: 조용히 틀리는 층

쿼터니언 네 숫자는 `w = cos(θ/2)`, `(x, y, z) = 축 · sin(θ/2)` 다. `w` 자리를 틀리면
"회전량" 과 "축" 이 통째로 뒤바뀐다.

| 순서 | 쓰는 곳 |
|---|---|
| **`wxyz`** (스칼라 먼저) | 수학 관례, MuJoCo, Eigen: 우리 `common/schema.py:27` |
| **`xyzw`** (스칼라 마지막) | robosuite, scipy `as_quat()`, ROS: LIBERO |


<a name="doc-rotation--왜-늦게-발견되나"></a>

#### 왜 늦게 발견되나

같은 네 숫자를 두 순서로 읽어 본 결과임

| 값 | `wxyz` 로 읽으면 | `xyzw` 로 읽으면 | norm |
|---|---|---|---|
| LIBERO 샘플 `proprio[5:9]` | 3.09°, 축 `−y` | **180.01°, 축 `+x`** | 둘 다 1.0000 |
| OASYS 첫 관측 (9/15, ① 절) | 2.18° | **180.14°, 축 `+x`** | 둘 다 1.0000 |
| 우리 `demo_0 states[5:9]` | **180.00°, 축 `x`** | 180.00°, 축 `y` | 둘 다 1.0000 |

- norm 은 어느 쪽으로 읽어도 1 임. "유효한 쿼터니언인가" 검사로는 못 잡음
- 각도가 같아도 안심할 수 없음. `demo_0` 은 180° 로 같은데 축이 `x`/`y` 로 갈림
- 표의 각도는 `w` 부호를 그대로 둔 값임. `common/rotation.py` 는 짧은 쪽(≤180°)으로 돌려주므로
  같은 자세가 `180.14°, +x` 대신 `179.86°, −x` 로 나온다 (7절)


<a name="doc-rotation--판정"></a>

#### 판정

LIBERO 는 `xyzw`. 근거 둘.

1. `regenerate_libero_dataset.py:237` 이 `robot0_eef_quat` 를 `T.quat2axisangle` 에 그대로 넘기는데,
   그 함수는 `(x,y,z,w)` 를 받음. `libero_utils.py:294` 주석과 `quat[3]` 을 `w` 로 쓰는 본문
2. 두 읽기는 177° 차이라 하나는 그리퍼가 위를, 하나는 아래를 향함. LIBERO 는 테이블 위 물체를
   집는 태스크라 아래를 향하는 `xyzw` 읽기가 맞음

우리는 `wxyz`. `common/schema.py:27`, 그리고 `server/replay_with_mujoco.py:521` 이 이 값을
MuJoCo(=`wxyz`) 쿼터니언으로 넘김

자세는 둘 다 x축 180°(top-down)인데 적는 순서가 다름. `../W2/W2_진행사항.md` 1절에
"순서까지 같다" 고 적혀 있던 것이 틀렸음

확정됨 (9/16, 서버에서 robosuite 소스 확인). 시뮬을 돌릴 필요도 없었음. 관측값을 만드는 줄이
순서를 명시함

| 근거 | |
|---|---|
| `robots/single_arm.py:309` | `T.convert_quat(sim.data.get_body_xquat(eef), to="xyzw")`: MuJoCo 의 `wxyz` 를 **`xyzw` 로 바꿔서** 내보낸다 |
| `utils/transform_utils.py:317` | `mat2quat` 이 `(x,y,z,w)` 를 돌려준다고 docstring 에 적혀 있다 |
| `utils/transform_utils.py:490` | `quat2axisangle` 이 `(x,y,z,w)` 를 받는다. 5절 앞의 판정과 일치 |


<a name="doc-rotation--액션의-회전-3개는-쿼터니언이-아니다"></a>

#### 액션의 회전 3개는 쿼터니언이 아니다

같은 확인에서 나온 것임. LIBERO 는 robosuite 기본 컨트롤러 `OSC_POSE` 를 그대로 쓰고
(`libero/libero/envs/env_wrapper.py:17,47`), 그 컨트롤러는 액션의 회전 3개를 axis-angle 로 읽음
`T.quat2mat(T.axisangle2quat(delta[3:6]))` (`controllers/osc.py:250`).

Panda 에 보내는 명령에는 쿼터니언이 없음. 그래도 쿼터니언이 필요한 이유는 두 가짐
(1) proprio 의 `eef_quat` 은 쿼터니언임. 이번 주 검증 대상이 그것임
(2) 델타를 만들려면 "목표(Mirobot 오일러)" 와 "현재(LIBERO 쿼터니언)" 를 같은 형식에서 빼야 함

```
Mirobot 오일러 ──▶ 쿼터니언(목표) ─┐
                                   ├─▶ 상대 회전 ──▶ axis-angle ──▶ action
LIBERO eef_quat (현재) ────────────┘
```


<a name="doc-rotation--코드에-남길-것-1"></a>

#### 코드에 남길 것

- 맨 쿼터니언을 돌려쓰지 않음. 함수와 변수 이름에 순서를 박음
  `quat_wxyz_to_xyzw()`, `q_libero_xyzw` 처럼. 이름이 없으면 6개월 뒤에 또 틀림
- 모듈 안에서는 한 순서(`wxyz`)로만 다루고, 바깥으로 나갈 때만 바꾼다 (2절)


<a name="doc-rotation--6-기준-프레임--두-로봇의-회전-없음-이-다르다"></a>

### 6. 기준 프레임: 두 로봇의 "회전 없음" 이 다르다

앞의 세 층은 *같은 자세를 어떻게 적느냐* 였음. 이 층은 다름. 그리퍼가 똑같이 아래를 봐도
Mirobot 은 `(0,0,0)`(항등), LIBERO 는 x축 180° 로 적는다. 그래서 고정 회전 `F` 를 하나 더 곱해야 함

```
q_libero = q_mirobot ⊗ F     (오른쪽 곱, post) — 그리퍼(공구) 좌표축이 서로 돌아가 있다
q_libero = F ⊗ q_mirobot     (왼쪽 곱,  pre)  — 월드 좌표축이 서로 돌아가 있다
```


<a name="doc-rotation--홈-자세-하나로는-어느-쪽인지-못-정한다"></a>

#### 홈 자세 하나로는 어느 쪽인지 못 정한다

`F` 를 x축 180° 로 두고 두 방식을 비교한 결과임

| Mirobot 자세 | post `q ⊗ F` | pre `F ⊗ q` | 차이 |
|---|---|---|---|
| 홈 `(0,0,0)` | 180°, 축 `[1, 0, 0]` | 180°, 축 `[1, 0, 0]` | **0.00°** |
| `Ry +10°` | 180°, 축 `[0.996, 0, −0.087]` | 180°, 축 `[0.996, 0, +0.087]` | **20.00°** |
| `Rz +30°` | 180°, 축 `[0.966, +0.259, 0]` | 180°, 축 `[0.966, −0.259, 0]` | **60.00°** |

- 홈에서는 차이가 정확히 0: "Mirobot 항등 = LIBERO x180" 만으로는 곱하는 쪽이 정해지지 않음
- 자세가 커질수록 틀렸을 때 오차가 회전각의 2배로 벌어진다 (부호가 뒤집히기 때문)

> 이것이 "궤적에 자세 변화가 들어가야 한다" 는 조건의 이유임. top-down 만 재생하면 틀린 쪽을
> 골라도 영상이 똑같이 나와 검증이 되지 않음. 30° 돌리는 동작을 넣으면 틀렸을 때 60° 어긋나
> 눈에 보임. 9/14 미팅의 "관절 움직임도 있는 task" 와 [CHECKLIST.md](#doc-checklist) 0절 조건이 여기서 맞물림


<a name="doc-rotation--가정-하나--f-가-하나가-아닐-수-있다"></a>

#### 가정 하나: `F` 가 하나가 아닐 수 있다

일반형은 `q_libero = W ⊗ q_mirobot ⊗ T` 다 (`W` 월드 정렬, `T` 공구 정렬).
홈 자세 하나로는 둘의 곱만 알 수 있고, 분리하려면 자세를 바꿔 가며 비교해야 함


<a name="doc-rotation--어떻게-정하나--③"></a>

#### 어떻게 정하나 (③)

| 방법 | 내용 |
|---|---|
| 축 대응표 | LIBERO 에서 `Δrx`·`Δry`·`Δrz` 를 하나씩 넣어 그리퍼가 기우는 방향을 보고 Mirobot 의 `Rx+`·`Ry+`·`Rz+` 와 맞춘다 |
| 두 후보 재생 | 10° 기울인 자세를 post/pre 두 가지로 변환해 Panda 에 넣는다. 20° 차이는 눈으로 구분된다 |

결론: 확정 (9/17), 오른쪽 곱(post), `F = x축 180°`. LIBERO 회전 축 시험에서 `Ry`·`Rz` 부호가 post 로만 맞았고,
실물에서 Mirobot `Y+` = 왼쪽, 그리퍼 조 좌우(Panda 와 같음)를 확인해 공구 축 90° 도 더 붙지 않음. 근거는 [LIBERO_AXES.md](#doc-libero-axes) 4절

9/21 에 한 번 더 확인했음. Mirobot 에서 출발하는 16-waypoint 궤적(`A20`·`B20`·`C25` 를 한 축씩 + 복합 동작)을
실물에서 돌리고 Panda 영상과 눈으로 대 봤더니 모든 방향이 같았음. 이 궤적은 `F` 를 한 번만 통과하므로
(왕복처럼 상쇄되지 않는다) 틀렸다면 위 표대로 회전각의 2배(`C25` 에서 50°)로 어긋나 보였을 자리임
[CHECKLIST.md](#doc-checklist) 5-1 (나)


<a name="doc-rotation--7-부호-연속성--q-와-q-는-같은-자세다"></a>

### 7. 부호 연속성: `q` 와 `−q` 는 같은 자세다

쿼터니언은 축 `n` 과 각도 `θ` 를 절반 각도로 적음. `q = [cos(θ/2), n·sin(θ/2)]`.
`−q` 를 같은 규칙으로 읽으면 축은 `−n`, 각도는 `360° − θ` 다. 반대 축으로 나머지만큼 도는 것이라
도착하는 자세가 같음. 회전행렬로 가는 식은 성분 둘씩의 곱으로만 되어 있어 부호가 상쇄됨
`R(q) = R(−q)`. 회전 하나에 쿼터니언이 정확히 두 개 있음

쿼터니언을 회전으로 바꿔 쓰는 쪽은 부호를 못 느낌. Mirobot 에 보낼 오일러각, MuJoCo 자세,
렌더링 모두 같음. 궤적 전체를 통째로 뒤집어도 로봇은 똑같이 움직임


<a name="doc-rotation--그런데-숫자로는-가장-멀다"></a>

#### 그런데 숫자로는 가장 멀다

| 자세 차이 `Δθ` | 숫자 거리 `‖q₁ − q₂‖` |
|---|---|
| 1° | 0.0087 |
| 90° | 0.765 |
| 180° | 1.414 |
| **0° 인데 부호만 반대** | **2.000** ← 가장 먼 값 |

- 숫자 거리: 네 숫자를 4차원의 점으로 보고 잰 직선거리. `‖q₁ − q₂‖ = 2·sin(Δθ/4)`
- 자세 거리: `Δθ = 2·arccos(|q₁ · q₂|)`. 내적의 절댓값이 `q = −q` 를 흡수함
- 정책 입력·보간·오차 계산은 자세가 아니라 이 숫자를 봄. 그래서 자세가 안 변해도 숫자가 튀면 문제가 됨


<a name="doc-rotation--w--0-규칙이-우리한테는-최악이다"></a>

#### `w ≥ 0` 규칙이 우리한테는 최악이다

x축 둘레 176°→184° 를 1°씩 지나가며 재었다 (9/16). 자세가 1° 씩 변하므로 정상값은 0.009 임

| 규칙 | 최대 튐 | 어디서 |
|---|---|---|
| 그대로 | 0.009 | — |
| **A. `w ≥ 0` 으로 맞추기** | **2.000** | 180° 를 넘는 스텝 |
| **B. 직전과 내적이 음수면 뒤집기** | 0.009 | — |

top-down 이 x축 180° 라 `w = cos(90°) ≈ 0` 임. `w` 가 0 근처에서 진동하므로 A 를 쓰면 스텝마다 뒤집힘

A 는 "기준 자세 = 항등" 인 경우일 뿐임. 어떤 기준을 쓰든 작업 자세가 기준에서 90° 근처면
내적이 0 근처라 흔들림. 우리 작업 영역이 하필 항등에서 180° 떨어져 있어서 A 가 최악이 됨


<a name="doc-rotation--결정"></a>

#### 결정

1. 궤적 안: 규칙 B. `dot(q_i, q_{i−1}) < 0` 이면 뒤집음
2. 첫 값: 계산된 그대로 둠. 궤적 바깥과 비교되지 않으면 부호는 행동을 바꾸지 않음
3. 오차 계산: 오차 함수가 스스로 맞춤. `dot(q_target, q_cur) < 0` 이면 목표를 뒤집고 오차를 구함
   안 하면 10° 돌면 될 것을 350° 돌라고 함. 행동이 실제로 달라지는 유일한 자리임
4. 기준 자세로 맞추기(canonicalize)는 데이터셋을 만들 때. 에피소드 여러 개를 모아 정규화 통계를 낼 때
   부호가 섞이면 평균·표준편차가 망가짐. 이번 주 범위 밖

부호가 문제되는 자리는 쿼터니언을 그대로 내보낼 때(proprio)와 오차를 계산할 때뿐임
LIBERO → Mirobot 방향(5-2)은 쿼터니언을 오일러각으로 바꿔 보내므로 부호와 무관함


<a name="doc-rotation--규칙-b-의-한계--waypoint-간격"></a>

#### 규칙 B 의 한계: waypoint 간격

내적 규칙은 두 후보 중 가까운 쪽을 고를 뿐임. 이웃한 두 자세가 실제로 90° 이상 차이 나면
어느 쪽이 실제로 지나간 길인지 알 수 없음. `+z` 로 200° 돈 것과 `−z` 로 160° 돈 것이 구분되지 않음
waypoint 사이 자세 변화를 90° 이하로 유지한다 ([CHECKLIST.md](#doc-checklist) 5-2 의 추출 간격과 묶여 있다).


<a name="doc-rotation--코드에-남길-것-2"></a>

#### 코드에 남길 것

- `enforce_sign_continuity(quats, q_prev=None)`: 궤적에 B 를 적용. `q_prev` 를 주면 첫 값도 거기에 맞춘다 (이어서 재생할 때)
- 부호 맞추기는 오차 함수 안에서 함. 호출하는 쪽이 기억해야 하는 규칙으로 두지 않음
- 테스트: 176°→184° 스윕에서 최대 튐이 0.01 이하


<a name="doc-rotation--8-규약을-코드로-옮길-때"></a>

### 8. 규약을 코드로 옮길 때

함수 목록·모듈 역할·테스트는 [CONVERSION.md](#doc-conversion) 4절 "코드 지도" 에 있음
라이브러리를 표준 라이브러리로만 정한 근거는 [CHECKLIST.md](#doc-checklist) 3절 ②.

절마다의 주의사항은 각 절 끝의 "코드에 남길 것" 에 있음. 4절(extrinsic XYZ·짐벌락), 5절(이름에 순서를 박는다),
7절(부호 연속성·오차 함수). 모듈 전체에 걸리는 것은 둘임

- 모듈 안에서는 언제나 `wxyz`. `xyzw` 는 LIBERO 로 나갈 때만, 그것도 이름에 순서를 박은 함수로 (5절)
- axis-angle 은 항상 짧은 쪽(≤180°) 으로 돌려준다 (1·7절)


<a name="doc-rotation--앞으로-채울-것"></a>

### 앞으로 채울 것

없음. 마지막 미결이던 6절 기준 프레임은 확정됐음. 9/17 축 대응([LIBERO_AXES.md](#doc-libero-axes) 4절),
9/21 Mirobot 출발 궤적 실물 확인([CHECKLIST.md](#doc-checklist) 5-1 (나)).


<a name="doc-rotation--관련-문서"></a>

### 관련 문서

- [CHECKLIST.md](#doc-checklist) ②: 이 변환을 만드는 작업 목록
- [../W2/W2_진행사항.md](../W2/README.md#doc-w2-%EC%A7%84%ED%96%89%EC%82%AC%ED%95%AD) 1절: LIBERO proprio 구성과 쿼터니언 순서 주의
- [../W2/CHECKLIST.md](../W2/README.md#doc-checklist) 4절 "좌표": Mirobot `RxRyRz` 9/13 실측

---

<a name="doc-w3-notes"></a>

## 1. ROTATION.md

[GitHub 저장소](https://github.com/williamjeon7/urop-mirobot-vla)

[Notion 정리본](https://aluminum-print-c83.notion.site/3-3e14291bfc4d804aa2e1c693bdaaaff1?pvs=74)



<a name="doc-w3-notes--1-회전을-적는-3가지-방법"></a>

### 1. 회전을 적는 3가지 방법

1. 오일러각 $R_x, R_y, R_z$

$x,y,z$축 둘레를 차례로 돌린 각도, 어느 축부터 도는지, 돌아간 축을 기준으로 다시 도는지에 따라 규약이 갈림. (4번 참고)

장점: 사람이 읽을 수 있음. ex) 20° 기울렸음

단점: 순서 규약이 12가지, 짐벌락

순서 규약이 12가지인 이유: Euler angle에서 연속해서 같은 축을 돌리는 경우 제외

$(x,y,z)$에서 $xxy$ 이런 식으로 회전하면 $xx$는 한 번의 $x$ 회전으로 합칠 수 있기 때문임

Tait-Bryan angles: 세 축을 모두 한 번씩 사용

$XYZ, XZY, YXZ,YZX,ZXY,ZYX$ → 6가지

Proper Euler angles: 첫 번째 축과 세 번째 축이 같음

$XYX, XZX, YXY,YZY, ZXZ,ZYZ$ → 6가지

gimbal lock: Euler angle로 회전을 표현할 때 특정 자세에서 회전축 두 개가 겹쳐서, 서로 다른 회전을 구분할 수 없게 되는 현상

2. 쿼터니언 `wxyz`

4개짜리 단위 벡터, 회전을 곱으로 합칠 수 있고 특이한 자세가 없음

장점: 규약 문제, gimbal lock X, 합성과 보간이 안정적

단점: 사람이 못 읽음.  $q = -q$, 저장 순서가 둘 (5, 7번 참고)

- Position: 어디에 있는가 → $(x, y, z)$

- Orientation: 어떤 방향으로 놓여 있는가 → 회전 상태

3. axis-angle $n_x, n_y, n_z$

축 단위벡터 × 각도(rad), 어느 축을 기준으로 몇 도 돌렸는지 표현

장점: gimbal lock X, 델타를 적기 쉬움

단점: 180° 근처에서 같은 자세를 두 가지로 적을 수 있음

델타를 적기 쉽다 → 미분하여 현재 자세에서 얼마나 조금 더 회전할 지 표현하기 편함

180° 근처에서 같은 자세를 두 가지로 적을 수 있다 → $r = \theta n$에서  $\pi n, -\pi n$이 같은 실제 rotation을 나타냄, z축으로 +180° 도는 것과 z축으로 -180° 도는 결과가 동일

---


<a name="doc-w3-notes--2-파이프라인-분석-코드-어디에"></a>

### 2. 파이프라인 분석 (코드 어디에?)

1. Mirobot 보고 Cartesian(`XYZ RxRyRz`)  : 오일러각 (도)

robot/serial_bridge.py:180 참고

```python
cartesian = `re.search`(
    r"Cartesian coordinate\(XYZ RxRyRz\):([^,]+),([^,]+),([^,]+)",
    body,
)
if cartesian:
    parsed["mpos"] = [float(cartesian.group(i)) for i in range(1, 4)]
```

`re.search` : 해당 패턴이 처음 등장하는 위치를 찾는 함수

r : raw string, 정규표현식에서 `\(` 같은 백슬래시를 Python이 먼저 처리하지 않게 함.

`Cartesian coordinate\(XYZ RxRyRz\):` 문자열에서 정확히 `Cartesian coordinate(XYZ RxRyRz):`를 찾음. `\(`, `\)`로 실제 괄호를 찾음

`([^,]+)` : 쉼표가 나오기 전까지의 문자를 전부 가져옴

`[...]`: 대괄호 안의 문자 조건

`^,` : 쉼표 `,`가 아닌 문자

`+` : 1개 이상

Mirobot 응답 문자열에서 `Cartesian coordinate(XYZ RxRyRz):`를 찾고, 그 뒤에 있는 쉼표 구분 값 중 앞의 3개를 추출하는 코드임

---

2. Mirobot 명령 `G0 ... A B C` : 오일러각 (도)

common/gcode.py:35

```python
return f"G0 X{x_mm:.2f} Y{y_mm:.2f} Z{z_mm:.2f} A{a:.2f} B{b:.2f} C{c:.2f}"
```

`X{x_mm:.2f}` → X 위치

`Y{y_mm:.2f}` → Y 위치

`Z{z_mm:.2f}` → Z 위치

`A{a:.2f}` → 첫 번째 회전값

`B{b:.2f}` → 두 번째 회전값

`C{c:.2f}` → 세 번째 회전값

G0: G-code에서 목표 위치로 빠르게 이동하는 명령

현재 계산된 위치 X,Y,Z와 자세 A,B,C 값을 Mirobot이 이해할 수 있는 G-code 명령 문자열로 변환해서 반환함

---

3. LIBERO 정책 입력 proprio의 eef_quat

https://github.com/ARISE-Initiative/robosuite/blob/v1.4.1/robosuite/robots/single_arm.py

```python
@sensor(modality=modality)
`def eef_quat(obs_cache):`
    return T.convert_quat(
        self.sim.data.get_body_xquat(self.robot_model.eef_name),
        to="xyzw",
    )
```

`def eef_quat(obs_cache):` end-effector quaternion을 반환하는 함수

obs_cache : robosuite observable 시스템에서 다른  sensor 값을 참조할 때 사용하는 cache

self.sim.data : MuJoCo simulation state

self.robot_model.eef_name : 로봇의 end-effector body 이름

`get_body_xquat( … )` : 현재 simulation에서 end-effector body의 orientation quaternion을 가져옴

`T.convert_quat( … , to="xyzw")` : quaternion의 저장 순서 변환

MuJoCo는 기본적으로 wxyz 반환 → xyzw로 quaternion의 저장 순서를 바꿈

Why? LIBERO의 eef_quat observation은 xyzw 순서이기 때문에 맞춰줘야 함

---

4. LIBERO 데이터셋 ee_ori

https://github.com/openvla/openvla/blob/main/experiments/robot/libero/regenerate_libero_dataset.py

```python
`ee_states.append`(
    `np.hstack`(
        (
            obs["robot0_eef_pos"],
            T.quat2axisangle(obs["robot0_eef_quat"]),
        )
    )
)
```

`ee_states.append` : 매 timestep마다 현재 end-effector 상태를 하나씩 쌓음

`np.hstack`: 여러 배열을 가로 방향으로 이어붙이는 함수

obs["robot0_eef_pos"] : 현재 robot0의 end-effector position→ [ $x,y,z$ ] 형태

T.quat2axisangle(…) : LIBERO quaternion $[x,y,z,w]$ 형태를 axis-angle 3차원 벡터로 변환

각 timestep에서 LIBERO의 end-effector 위치 `robot0_eef_pos`와 quaternion 자세 `robot0_eef_quat`을 가져옴. 자세 quaternion은 `quat2axisangle()`을 통해 axis-angle로 변환하고, position 3차원과 orientation 3차원을 ``np.hstack`()`으로 합쳐 6차원 `ee_state`로 저장

```python
obs_grp.create_dataset("ee_states", data=np.stack(ee_states, axis=0))
obs_grp.create_dataset("ee_pos", data=np.stack(ee_states, axis=0)[:, :3])
obs_grp.create_dataset("ee_ori", data=np.stack(ee_states, axis=0)[:, 3:])
```

`np.stack(ee_states, axis = 0)` : 매 timestep마다 저장했던 $[x,y,z,rx,ry,rz]$ 형태의 벡터들을 세로로 쌓음

ex) 3 timestep

[

[x1, y1, z1, rx1, ry1, rz1],

[x2, y2, z2, rx2, ry2, rz2],

[x3, y3, z3, rx3, ry3, rz3]

]

[:, 3:] : 모든 행에서 3번째 인덱스 이후만 사용, rx ~ rz → orientation 부분만 추출

`obs_grp.create_dataset("ee_ori" , data=…)` : rx ~rz의 데이터를 HDF5 파일 안에 ee_ori라는 이름으로 저장

지금까지 `ee_states`에 쌓아둔 6차원 end-effector 상태에서 뒤의 3개 orientation 값만 잘라서, HDF5 안에 `ee_ori`라는 이름으로 저장하는 코드

---

5. 정책 출력 액션 $\Delta r_x,\ \Delta r_y,\ \Delta r_z$ : axis-angle 델타

https://github.com/ARISE-Initiative/robosuite/blob/v1.4.1/robosuite/controllers/osc.py

```python
T.quat2mat(T.axisangle2quat(`delta[3:6]`))
```

delta의 회전 부분 3개를 axis-angle로 보고, 그걸 quaternion으로 바꾼 다음 최종적으로 회전행렬로 변환하는 코드

`delta[3:6]` : delta = [dx, dy, dz, drx, dry, drz]에서 axis-angle rotation delta [drx, dry, drz]만 사용

`T.axisangle2quat(…)` : axis-angle 벡터를 quaternion으로 변환 , $\Delta r \rightarrow \Delta q$

`T.quat2mat(…)`: quaternion을 3×3 회전행렬으로 변환

```text
`delta[3:6]`
→ axis-angle
→ quaternion
→ 3×3 rotation matrix
```

셋을 서로 직접 잇는 함수를 6개 만들면 엉키기 쉬워서 퀴터니언을 가운데 두고 양쪽만 만듦

```text
Mirobot Euler
      │
      ▼
Quaternion (wxyz)
      ▲
      │
LIBERO axis-angle / Quaternion (xyzw)
```

표현끼리 직접 변환 함수를 전부 따로 만들기보다, 내부에서는 Quaternion(`wxyz`)을 중심 표현으로 사용하고 입출력 경계에서 필요한 표현으로 바꿈

---


<a name="doc-w3-notes--3-고려해야-할-4가지-layer-층"></a>

### 3. 고려해야 할 4가지 layer 층

1. 표현

오일러각 ↔ 쿼터니언 ↔ axis-angle

2. 단위 규약

도/rad, extrinsic XYZ 순서 (4번)

3. 저장 순서

`wxyz`  ↔ `xyzw` (5번)

4. 기준 프레임

Mirobot top-down = $(0,0,0)$, LIBERO top-down = x축 180° (6번)


<a name="doc-w3-notes--4-extrinsic-xyz---mirobot의-오일러각-규약"></a>

### 4. extrinsic XYZ - Mirobot의 오일러각 규약

오일러각 규약은 12가지

→축 순서 6가지(XYZ, XZY, YXZ, YZX, ZXY, ZYX) × 기준축 2가지

1. extrinsic(고정축): 회전축이 월드 좌표계에 고정, 월드 고정축 기준 회전

새로운 회전은 왼쪽에 붙음

Why?

현재 자세 : $p_{\text{world}} = R\,p_{\text{body}}$

월드 축 기준으로 새로운 회전 $Q$만큼 더 돌린다고 하면,

$p'_{\text{world}} = Q\,p_{\text{world}}$

원래 식에 대입

$p'_{\text{world}} = Q(R\,p_{\text{body}})$이므로 새로운 회전 $Q$가 왼쪽에 붙음

2. intrinsic(몸체축): 회전축이 물체와 같이 움직임, 몸체축 기준 회전

새로운 회전은 오른쪽에 붙음

Why?

현재 자세 :  $p_{\text{world}} = R\,p_{\text{body}}$

로컬 축 기준으로 새로운 회전 $Q$를 한다고 하면,

$p'_{\text{body}} = Q\,p_{\text{body}}$

현재 자세 $R$로 월드 좌표로 옮기면

$p'_{\text{world}} = R(Q\,p_{\text{body}})$이므로 새로운 회전 $Q$가 오른쪽에 붙음

따라서 extrinsic XYZ = intrinsic ZYX는 같은 회전임

수식

extrinsic XYZ: $R = R_z(r_z)\,R_y(r_y)\,R_x(r_x)$ ← Mirobot

쿼터니언으로 표현: $q_z \otimes q_y \otimes q_x$

intrinsic XYZ: $R = R_x(r_x)\,R_y(r_y)\,R_z(r_z)$

- World: 로봇 전체 작업공간의 기준 좌표계

- gimbal lock: $r_y = \pm 90^\circ$에서 생김

Why?

$R = R_z(r_z)R_y(r_y)R_x(r_x)$를 회전행렬로 나타내면

$$
R =
\begin{bmatrix}
\cos r_z \cos r_y &
\cos r_z \sin r_y \sin r_x - \sin r_z \cos r_x &
\cos r_z \sin r_y \cos r_x + \sin r_z \sin r_x \\
\sin r_z \cos r_y &
\sin r_z \sin r_y \sin r_x + \cos r_z \cos r_x &
\sin r_z \sin r_y \cos r_x - \cos r_z \sin r_x \\
-\sin r_y &
\cos r_y \sin r_x &
\cos r_y \cos r_x
\end{bmatrix}
$$

짐벌락은 $r_y = \pm 90^\circ$에서 생김. 특히 $r_y = +90^\circ$이면

$$
R =
\begin{bmatrix}
0 & \sin(r_x-r_z) & \cos(r_x-r_z) \\
0 & \cos(r_x-r_z) & -\sin(r_x-r_z) \\
-1 & 0 & 0
\end{bmatrix}
$$

가 됨. 따라서 $r_x$와 $r_z$가 각각 따로 나타나는 것이 아니라 $r_x-r_z$의 조합으로만 나타나므로 두 값을 독립적으로 구분할 수 없음

짐벌락에서는 실제 회전 자유도가 사라지는 것이 아니라, Euler angle 표현에서 두 축을 독립적으로 구분하지 못하게 됨

---


<a name="doc-w3-notes--5-wxyz-vs-xyzw"></a>

### 5. `wxyz` vs `xyzw`

$w = \cos(\theta/2)$, $(x,y,z) = \text{axis}\cdot\sin(\theta/2)$

$w$ 자리를 잘못 쓰면 "회전량"과 "축"이 통째로 뒤바꿔서 유의해야 함

norm은 어느 쪽으로 읽어도 1임. 쿼터니언은 단위 쿼터니언으로 정규화를 해서 사용하기 때문임. 따라서 norm으로 유효한 쿼터니언인지 검증 불가능함

| 값 | `wxyz`로 읽으면 | `xyzw`로 읽으면 | norm |
|---|---|---|---|
| LIBERO 샘플 `proprio[5:9]` | 3.09°, 축 `−y` | **180.01°, 축 `+x`** | 둘 다 1.0000 |
| OASYS 첫 관측 | 2.18° | **180.14°, 축 `+x`** | 둘 다 1.0000 |
| `demo_0 states[5:9]` | **180.00°, 축 `x`** | 180.00°, 축 `y` | 둘 다 1.0000 |

같은 네 숫자를 순서만 다르게 해석해도 norm은 그대로 1이므로, norm만 확인해서는 저장 순서 오류를 잡을 수 없음

LIBERO에서는 `xyzw` 순서로 쓰는 데 Mirobot(우리 실험)에서 `wxyz` 순서로 쓰는 이유

1. 수식과 대응이 직관적

Quaternion은 보통 $q=(w,x,y,z)$ 형태로 정의

내부도 `wxyz`로 두면 수학식과 코드 변수의 의미를 바로 대응시키기 쉬움

2. MuJoCo 계열과 잘 맞음

MuJoCo의 body quaternion처럼 `wxyz` 계열 표현을 사용하는 시스템이 있음

따라서 여러 변환 과정에서 내부 기준을 `wxyz`로 두면 중간 계산을 정리하기 편함

3. 내부 규약을 하나로 통일하기 위함

`wxyz`와 `xyzw`를 코드 곳곳에서 섞어 쓰면 에러 없이 잘못된 회전으로 해석 가능

내부는 `wxyz`로 고정하고, LIBERO와 데이터를 주고받을 때만 `xyzw` ↔ `wxyz` 변환을 수행

목표

Mirobot 오일러 ──▶ 쿼터니언(목표) ─┐

                                                                   ├─▶ 상대 회전 ──▶ axis-angle ──▶ action

LIBERO eef_quat (현재) ───────── ┘

---


<a name="doc-w3-notes--6-기준-프레임---mirobot-libero"></a>

### 6. 기준 프레임 - Mirobot, LIBERO

Mirobot과 LIBERO가 같은 실제 자세를 서로 다른 기준축으로 표현하기 때문에 고정 Frame $F$를 곱해 보정해줌.  즉 Mirobot에서 표현한 자세 $q_M$에, Mirobot Tool Frame과 LIBERO Tool Frame 사이의 고정된 180° 차이 F를 추가해서 LIBERO 기준 자세로 바꿈

ex) 그리퍼가 똑같이 아래를 봐도 Mirobot은 (0, 0, 0) (항등), LIBERO는 x축 $180^\circ$ 로 적음

$q_{\text{libero}} = q_{\text{mirobot}} \otimes F$     (오른쪽 곱, post): 그리퍼(공구) 좌표축이 서로 돌아가 있음

현재 Mirobot 자세에 대해 공구/몸체 좌표계 기준으로 추가 회전을 적용

$q_{\text{libero}} = F \otimes q_{\text{mirobot}}$     (왼쪽 곱,  pre): 월드 좌표축이 서로 돌아가 있음

월드 좌표계 기준으로 전체 자세를 먼저 회전

- $\otimes$ : 회전은 위치처럼 더하는 게 아니라 회전의 합성으로 처리 → 곱셈 사용

---

홈 자세 하나 ($F$ 하나로는) 어느 방향인지 못 정함

$F$를 x축 $180^\circ$로 두고 두 방식을 비교

| Mirobot 자세 | post $q \otimes F$ | pre $F \otimes q$ | 차이 |
|---|---|---|---|
| 홈 `(0,0,0)` | 180°, 축 `[1, 0, 0]` | 180°, 축 `[1, 0, 0]` | **0.00°** |
| `Ry +10°` | 180°, 축 `[0.996, 0, -0.087]` | 180°, 축 `[0.996, 0, +0.087]` | **20.00°** |
| `Rz +30°` | 180°, 축 `[0.966, +0.259, 0]` | 180°, 축 `[0.966, -0.259, 0]` | **60.00°** |

자세가 커질수록 틀렸을 때 오차가 회전각의 2배로 벌어짐. (부호가 뒤집히기 때문)

따라서 궤적에 자세 변화가 필요함

일반형 $q_{\text{libero}} = W \otimes q_{\text{mirobot}} \otimes T$ ($W$: 월드 정렬, $T$: 공구 정렬) 사용

홈 자세 하나로는 둘의 곱만 알 수 있고, 분리하려면 자세를 바꿔 가며 비교가 필요

비교하는 방법

| 방법 | 확인 내용 |
|---|---|
| 축 대응표 | LIBERO에서 `Δrx`, `Δry`, `Δrz`를 하나씩 넣어 그리퍼가 기우는 방향을 보고 Mirobot의 `Rx+`, `Ry+`, `Rz+`와 비교 |
| 두 후보 재생 | 같은 기울어진 자세를 post / pre 두 방식으로 변환해 Panda에서 비교 |

---


<a name="doc-w3-notes--7-부호-연속성---q와--q는-같은-자세"></a>

### 7. 부호 연속성 - $q$와 $-q$는 같은 자세

Quaternion은 부호가 반대여도 같은 실제 자세를 나타낼 수 있음

$R(q) = R(-q)$

즉 `q`와 `-q`는 숫자는 다르지만 로봇이 바라보는 실제 Orientation은 같음

문제는 trajectory에서 실제 자세는 부드럽게 변하고 있는데 Quaternion 부호가 갑자기 바뀌면, 값 자체는 크게 튄 것처럼 보일 수 있다는 점임. 이런 불연속은 Policy 입력이나 Orientation 오차 계산에서 문제가 될 수 있음

실제 Orientation 차이는 다음 식으로 계산함

$\Delta\theta = 2\arccos\!\left(\left|q_1 \cdot q_2\right|\right)$

내적에 절댓값을 사용하는 이유도 `q`와 `-q`를 같은 자세로 보기 위해서임

우리 환경에서는 `w ≥ 0`으로 부호를 고정하는 방식은 사용하지 않았음. Top-Down 자세가 X축 약 180° 회전 근처라서:

$w = \cos(90^\circ) \approx 0$

이 되고, 작은 노이즈만 있어도 `w`의 부호가 쉽게 바뀔 수 있기 때문임

그래서 이전 Quaternion과 현재 Quaternion을 직접 비교해서 부호를 맞춤

$\operatorname{dot}(q_i, q_{i-1}) < 0$

이면 현재 Quaternion의 부호를 뒤집음

$q_i \leftarrow -q_i$

이렇게 해도 실제 Orientation은 변하지 않고, 이전 값과 더 가까운 Quaternion 표현을 사용하게 되므로 trajectory가 연속적으로 유지됨

Orientation 오차를 계산할 때도 같은 방식으로 현재 Quaternion과 목표 Quaternion의 내적을 확인하고, 내적이 음수이면 목표 Quaternion의 부호를 먼저 뒤집은 뒤 오차를 계산함

다만 이 방법은 두 Waypoint 사이의 회전 변화가 너무 크면 실제 회전 방향을 판단하기 어렵기 때문에, 실험에서는 Waypoint 사이 자세 변화를 가능하면 90° 이하로 유지함


<a name="doc-w3-notes--핵심"></a>

#### 핵심

- `q`와 `-q`는 같은 실제 자세임

- 실제 자세는 같아도 Quaternion 숫자는 갑자기 반전될 수 있음

- `w ≥ 0` 방식은 180° 근처 자세에서 불안정할 수 있음

- 따라서 이전 Quaternion과의 내적을 이용해 부호를 맞춤

- $\operatorname{dot}(q_i, q_{i-1}) < 0$이면 $q_i \leftarrow -q_i$로 처리함

---


<a name="doc-w3-notes--2-controlmd"></a>

### 2. CONTROL.md


<a name="doc-w3-notes--1-한-스텝-정리"></a>

### 1. 한 스텝 정리

```text
Panda (LIBERO)
Delta Action
→ 현재 자세를 기준으로 목표 생성
→ 목표와 현재의 차이로 힘 계산
→ 관절 토크 생성
→ 한 스텝 동안 목표의 일부만 이동

Mirobot
G0 X Y Z A B C
→ IK
→ 목표 관절 각도 계산
→ 스텝 모터 구동
→ 지정한 목표에 도착한 뒤 정지
```

---


<a name="doc-w3-notes--2-비교"></a>

### 2. 비교

| 항목 | Panda (LIBERO) | Mirobot |
|---|---|---|
| 명령 방식 | 현재 자세를 기준으로 한 **변화량(delta)** 을 받음 (`control_delta = true`) | **절대 좌표**를 받음 (`G90`, `M20`) |
| 명령 단위 | 입력은 `[-1, 1]` 범위의 정규화 값이며, 컨트롤러에서 m·rad 단위로 변환 | 위치는 mm, 회전은 degree |
| 내부 처리 | 목표 자세 계산 → 힘 계산 → 관절 토크 생성 | IK 계산 → 관절 각도 계산 → 스텝 모터 구동 |
| 한 스텝 뒤 | 목표까지 한 번에 가지 않고 약 25% 정도 이동 | 지정한 목표 위치까지 이동한 뒤 정지 |
| 도착 확인 | Observation을 다시 읽어 현재 자세와 목표 자세의 오차를 확인 | **상태 조회 명령 `?`를 보내 `Idle` 상태인지 확인** |
| 움직임이 막히면 | 목표 방향으로 힘이 계속 걸린 상태로 멈춤 | 모터는 계속 움직이려 하기 때문에 스텝 손실이 발생할 수 있음 |
| 위치 기준점 | **파지점(`grip_site`)** 기준. `eef_pos`가 손가락 사이 파지점을 나타냄 | **플랜지** 기준. Home 좌표가 로봇 링크 길이 합과 일치 |
| 회전 중심 | **파지점(`grip_site`)** 기준으로 회전 | **플랜지** 기준으로 회전 |
| 명령하지 않은 축 | 다른 축도 약 10% 이하로 함께 움직일 수 있음 | 자세만 변경했을 때 위치 변화가 약 0.07 mm 이내 |

- 플랜지: 팔 끝에서 공구를 붙이는 면임

- 파지점: 그리퍼 손가락 사이의 무는 점

Panda 로봇과 Mirobot의 좌표는 파지점, 플랜지로 다르므로 변환할 때는 플랜지 ↔ 플랜지로 맞춤

```text
Panda
플랜지 ── 약 97 mm ── 파지점(grip_site)

Mirobot
플랜지 ── L_M(미측정) ── 파지점
```

현재는 두 로봇의 플랜지 ↔ 플랜지를 기준으로 trajectory를 맞추고, 파지점까지 맞추려면 Mirobot의 `L_M`을 추가로 측정해야 함

---


<a name="doc-w3-notes--3-손끝-보정이-왜-필요한가"></a>

### 3. 손끝 보정이 왜 필요한가

Panda와 Mirobot은 Cartesian 좌표에서 위치의 기준점이 서로 다름

Panda(LIBERO)의 `eef_pos`는 그리퍼 손가락 사이의 파지점(`grip_site`)을 나타냄

즉 실제로 물체를 집는 손끝 위치를 End-Effector 위치로 사용함

반면 Mirobot의 Cartesian 좌표는 플랜지를 기준으로 함

플랜지는 로봇 팔 끝에서 그리퍼가 장착되는 면으로, 실제 물체를 잡는 지점보다 뒤쪽에 있음

Panda에서는 플랜지에서 파지점까지 공구 축 방향으로 약 97 mm의 거리가 있음

따라서 Panda의 `eef_pos`와 Mirobot의 Cartesian 좌표를 그대로 맞추면, 숫자가 같아도 실제 그리퍼의 위치는 서로 맞지 않음

이 때문에 현재 변환에서는 Panda의 `eef_pos`만 사용하는 것이 아니라, Panda 플랜지 위치인 `robot0_right_hand`를 `flange_pos`로 따로 기록함

즉 현재 변환 기준은:

`Panda 플랜지 ↔ Mirobot 플랜지`

로 맞춤

또한 두 로봇은 회전 중심도 다름

- Panda: 파지점(`grip_site`)을 중심으로 회전

- Mirobot: 플랜지를 중심으로 회전

따라서 두 로봇의 플랜지 위치와 자세를 동일하게 맞추더라도, 자세를 기울이면 실제 손끝이 지나가는 궤적은 서로 달라질 수 있음

현재 방식에서는 Mirobot이 Panda의 플랜지가 이동한 경로를 따라가게 되고, 그리퍼 손끝의 궤적까지 완전히 같아지는 것은 아님

실제로 파지점까지 정확하게 맞추려면 Mirobot에서도:

`플랜지 → 파지점`

사이의 길이, 즉 Mirobot의 tool offset을 알아야 함

현재 Mirobot의 정확한 플랜지-파지점 길이는 아직 측정하지 않았기 때문에 우선 플랜지 기준으로 변환하고 있으며, 이후 손끝 위치까지 맞추려면 이 길이를 측정해서 추가 보정해야 함


<a name="doc-w3-notes--파지점--파지점-보정-방법"></a>

#### 파지점 ↔ 파지점 보정 방법

현재는 Panda와 Mirobot의 플랜지 위치를 서로 맞추고 있음

하지만 실제 물체를 집는 위치까지 맞추려면 각 로봇의 플랜지에서 파지점까지의 tool offset을 고려해야 함

Panda는 플랜지에서 파지점까지의 거리가 약 97 mm이고, Mirobot도 플랜지에서 파지점까지의 길이 $L_M$을 측정하면 같은 방식으로 보정할 수 있음

플랜지 위치를 $p_{\text{flange}}$, 현재 자세의 공구축 방향을 $z_{\text{tool}}$이라고 하면 파지점 위치는:

$$
p_{\text{grip}} = p_{\text{flange}} + z_{\text{tool}} \times L
$$

로 계산함

여기서 $z_{\text{tool}}$은 현재 Quaternion을 회전행렬로 바꿨을 때 공구의 Z축 방향임

즉 로봇이 기울어지면 단순히 World Z 방향으로 길이를 더하는 것이 아니라, 현재 기울어진 공구축 방향으로 $L$만큼 이동해야 함

Panda: (플랜지 ↔ 파지점 97mm)

$$
p_{\text{grip},P} = p_{\text{flange},P} + z_P \times 0.097
$$

Mirobot:

$$
p_{\text{grip},M} = p_{\text{flange},M} + z_M \times L_M
$$

이렇게 두 로봇의 파지점 위치를 각각 계산한 뒤:

$$
p_{\text{grip},P} \leftrightarrow p_{\text{grip},M}
$$

이 서로 같도록 Mirobot의 플랜지 목표를 역으로 계산하면 됨

Mirobot의 목표 플랜지 위치는:

$$
p_{\text{flange},M} = p_{\text{grip,target}} - z_M \times L_M
$$

이 됨

즉 전체 과정은:

```text
Panda 파지점 목표

→ Mirobot에서 같은 파지점 목표 설정

→ Mirobot 공구축 방향으로 L_M만큼 뒤로 이동

→ 실제로 명령할 Mirobot 플랜지 위치 계산
```

---


<a name="doc-w3-notes--4-panda를-목표-자세까지-보내는-방법"></a>

### 4. Panda를 목표 자세까지 보내는 방법

Panda의 Action은 절대 좌표가 아니라 현재 자세를 기준으로 한 변화량(delta)임. 그래서 Mirobot처럼 목표 좌표를 한 번 보내고 기다리는 방식만으로는 원하는 위치까지 보낼 수 없음

시뮬레이션에서 x 방향으로 `0.5`의 Action을 주고, 아래 세 가지 방법을 비교했음. `0.5`는 목표 오프셋 25 mm에 해당함. (Panda의 위치 Action은 정규화된 값, 1.0이 0.05m에 대응)

| 방식 | 결과 |
|---|---|
| 한 번 주고 기다리기 | 약 5.9 mm에서 멈춤 |
| 같은 Action을 계속 주기 | 멈추지 않고 계속 이동 |
| 목표를 고정하고 매 스텝 다시 계산 | 약 25 mm에서 정지 |


<a name="doc-w3-notes--①-한-번-주고-기다리기"></a>

#### ① 한 번 주고 기다리기

Panda의 목표는 매 스텝 현재 위치 + Action으로 다시 계산됨

$$
\text{현재} + \text{액션}
$$

처음 `0.5`를 입력하면 Panda는 현재 위치보다 25 mm 앞을 목표로 잡음. 하지만 한 스텝 동안 실제로는 목표까지 전부 이동하지 못함. 이후 Action을 `0`으로 바꾸면 25 mm 앞의 기존 목표가 유지되는 것이 아니라, 그때의 현재 위치가 새로운 목표가 됨. 따라서 더 이상 앞으로 이동하려는 힘이 생기지 않고 남아 있던 움직임이 감쇠되면서 약 5.9 mm 이동한 지점에서 멈춤

즉 Panda에서는 Delta Action을 한 번 주는 것만으로 절대 목표까지 이동시킬 수 없음


<a name="doc-w3-notes--②-같은-action을-계속-주기"></a>

#### ② 같은 Action을 계속 주기

반대로 매 스텝 `0.5`를 계속 주면 목표가 현재 위치보다 계속 앞에 새로 만들어짐

실험에서는 10스텝에 50.9 mm, 20스텝에 115.1 mm, 40스텝에 240.2 mm까지 이동했음

따라서 이 방식에는 특정 위치에 도착한다는 개념이 없음. 같은 Action을 계속 주면 목표도 계속 앞쪽으로 이동하므로 로봇도 계속 움직임


<a name="doc-w3-notes--③-목표를-고정하고-매-스텝-다시-계산"></a>

#### ③ 목표를 고정하고 매 스텝 다시 계산

우리가 사용할 방식임

최종 목표 위치는 고정하고, 매 스텝 현재 위치를 다시 읽은 뒤 남은 거리를 이용해 Action을 계산함

$$
\frac{\text{목표} - \text{현재}}{0.05}
$$

목표에 가까워질수록 Action도 자연스럽게 작아짐

`0.50 → 0.22 → 0.01`

실험에서는 약 9스텝 만에 목표 1 mm 안쪽까지 들어왔고, 최대 약 2 mm 정도 초과한 뒤 목표 근처에서 멈췄음

여러 축을 동시에 움직일 때는 Action의 각 성분을 따로 잘라내면 원래 이동 방향이 달라질 수 있으므로 방향은 유지하면서 전체 크기만 줄이는 방식이 필요함

LIBERO 데모를 만들 때는 사람이 SpaceMouse를 계속 움직이면서 Panda를 직접 조종함

사람이 로봇의 움직임을 보고,

"조금 더 오른쪽", "조금 더 앞으로"처럼 계속 다음 입력을 주기 때문에

사람이 직접 로봇의 움직임을 보면서 수정하는 구조임

반면 Policy 평가에서는 사람이 조종하지 않음

Policy가 현재 로봇의 상태와 카메라 영상을 보고

"다음 순간에는 이만큼 움직여라"라는 Delta Action을 출력함

그 Action을 `env.step()`에 넣으면 시뮬레이터에서 Panda가 한 스텝 움직이고,

새로운 상태가 다시 Policy에 들어감

즉:

사람이 조종할 때:

현재 상태 확인 → 사람이 SpaceMouse 조작 → Panda 이동 → 사람이 다시 확인

Policy 평가할 때:

현재 관측 → Policy가 Action 출력 → `env.step()` → Panda 이동 → 새로운 관측

MimicGen처럼 정해진 자세열을 재생하는 경우에도, 우리 방식과 마찬가지로 절대 목표를 계속 추적하면서 20 Hz로 Delta Action으로 변환함

따라서 이번 실험에서는 ③번 방식을 사용하되, 정해진 시간이 지나면 다음 목표로 넘어가는 것이 아니라 현재 목표에 도착했는지 확인한 뒤 다음 목표로 넘어감

---


<a name="doc-w3-notes--5-우리-작업에-주는-영향"></a>

### 5. 우리 작업에 주는 영향

Panda와 Mirobot의 제어 방식 차이는 trajectory를 어느 방향으로 옮기는지에 따라 영향이 다름

| 방향 | 영향 |
|---|---|
| LIBERO → Mirobot | 영향 없음 |
| Mirobot → LIBERO | Closed-loop 필요 |
| Policy → Mirobot | 별도 고려 필요 |


<a name="doc-w3-notes--1-libero--mirobot"></a>

#### 1. LIBERO → Mirobot

이 방향에서는 큰 문제가 없음

우리가 Mirobot으로 보내는 것은 Panda에 입력했던 Delta Action이 아니라 Panda가 실제로 있었던 자세임

즉 시뮬레이션에서 Panda가 실제로 이동한 위치와 자세를 기록한 뒤, 이를 Mirobot의 절대 좌표로 변환함

따라서 Panda가 한 스텝에서 목표의 약 25%만 이동하는 특성은 이미 기록된 실제 자세에 반영되어 있음


<a name="doc-w3-notes--2-mirobot--libero"></a>

#### 2. Mirobot → LIBERO

이 방향에서는 Panda의 제어 특성을 고려해야 함

Mirobot은 절대 좌표를 주면 목표까지 이동하고 멈추지만, Panda는 한 번의 Delta Action만으로 목표까지 가지 않음

따라서 매 스텝:

1. Panda의 현재 자세를 다시 읽고

2. 현재와 목표의 차이를 계산하고

3. Delta Action을 다시 만든 뒤

4. `env.step()`을 실행함

이 과정을 목표에 도착할 때까지 반복해야 함

즉 현재 상태를 계속 확인하면서 목표를 추적하는 Closed-loop 제어가 필요함


<a name="doc-w3-notes--3-policy--mirobot"></a>

#### 3. Policy → Mirobot

이 부분은 현재 범위 밖이지만, 이후 실제 로봇에 Policy를 연결할 때 중요함

Policy의 Action에는 Panda Controller의 특성이 이미 포함되어 있음. Panda는 한 스텝에서 목표의 약 25%만 움직이기 때문에, 이 변화량을 그대로 Mirobot에 적용하면 Mirobot이 한 스텝에 약 4배 크게 움직일 수 있음

따라서 Policy를 Mirobot에 직접 연결하려면 Panda와 Mirobot의 움직임 차이를 추가로 고려해야 함

---


<a name="doc-w3-notes--6-왜-이렇게-다른가"></a>

### 6. 왜 이렇게 다른가

Panda와 Mirobot의 제어 방식이 다른 이유는 로봇의 목적과 하드웨어가 다르기 때문임


<a name="doc-w3-notes--1-panda"></a>

#### 1. Panda

Panda는 사람과 같이 사용하는 로봇이라, 충돌했을 때 힘이 제한될 수 있도록 임피던스 제어를 사용함

목표를 가상의 스프링으로 당기는 것처럼 움직이기 때문에, 한 번에 목표로 이동하는 것이 아니라 여러 스텝에 걸쳐 부드럽게 접근함

장애물에 막히면 목표 방향으로 힘이 걸린 상태에서 멈출 수 있음

LIBERO 데모와 Cosmos Policy의 Action에는 이러한 Panda Controller의 특성이 이미 포함되어 있음


<a name="doc-w3-notes--2-mirobot"></a>

#### 2. Mirobot

Mirobot은 교육용 스텝 모터 로봇으로 위치 제어를 사용함

절대 좌표를 받으면 IK를 통해 필요한 관절 각도를 계산하고, 스텝 모터를 해당 각도까지 움직인 뒤 멈춤

Panda와 달리 힘을 느끼지 못하고 되먹임도 없음. 따라서 장애물에 걸리더라도 모터는 목표 각도까지 움직이려고 하며, 이 과정에서 스텝을 잃을 수 있음

대신 목표 위치까지 이동하고 멈추며, 같은 명령을 주면 같은 위치에 서는 방식임

Panda는 목표를 힘으로 따라가고 Mirobot은 정해진 위치까지 이동하므로, 두 로봇의 trajectory를 변환할 때는 좌표와 함께 제어 방식의 차이도 고려해야 함

---


<a name="doc-w3-notes--3-conversionmd--mirobot--libero-좌표-변환-정리"></a>

### 3. CONVERSION.md → Mirobot ↔ LIBERO 좌표 변환 정리

Mirobot과 LIBERO는 같은 로봇 자세를 서로 다른 방식으로 표현함

그래서 trajectory를 한쪽에서 다른 쪽으로 옮기려면 좌표 숫자와 함께 회전 표현 방식, Quaternion 순서, 기준 프레임, 위치 단위와 기준점을 같이 맞춰줘야 함

---


<a name="doc-w3-notes--1-변환할-때-맞춰야-하는-것"></a>

### 1. 변환할 때 맞춰야 하는 것

두 로봇 사이에서 실제로 변환해야 하는 부분은 크게 위치와 자세임

| 항목 | 변환 여부 | 내용 |
|---|---|---|
| 자세 | O | Euler ↔ Quaternion, `wxyz` ↔ `xyzw`, 기준 프레임 `F` 변환 |
| 위치 | O | m ↔ mm, 시작 위치 정렬, 플랜지 ↔ 파지점 차이 처리 |
| 축 방향 | X | 두 로봇의 World 축 방향은 동일 |
| 시간·속도 | X | 현재는 waypoint의 위치와 자세를 중심으로 비교 |

두 환경의 World 축 방향은 같음

- `X ↔ x`: 앞

- `Y ↔ y`: 왼쪽

- `Z ↔ z`: 위

따라서 위치를 옮길 때 축 자체를 바꾸거나 부호를 반대로 만들 필요는 없음

- Waypoint: 로봇이 trajectory를 따라가면서 순서대로 도달해야 하는 중간 목표 자세

---


<a name="doc-w3-notes--2-libero-자세를-mirobot으로-옮기기"></a>

### 2. LIBERO 자세를 Mirobot으로 옮기기

LIBERO에서 기록한 Panda의 waypoint를 실제 Mirobot이 실행할 수 있는 G-code로 변환하는 과정임

전체적으로는 회전 변환 → 위치 변환 → G-code 생성 순서로 진행됨


<a name="doc-w3-notes--회전-변환"></a>

#### 회전 변환

LIBERO에서 저장된 Quaternion은 `xyzw` 순서임

먼저 이를 내부에서 사용하는 `wxyz` 순서로 바꿈

```text
LIBERO Quaternion (xyzw)

→ wxyz

→ 기준 프레임 변환

→ Euler angle

→ Mirobot A B C
```

LIBERO와 Mirobot은 같은 top-down 자세를 서로 다르게 표현하기 때문에 프레임 차이도 보정해야 함

LIBERO → Mirobot 방향에서는 다음 변환을 사용함

$$
q \otimes F^{-1}
$$

여기서 `F`는 x축 180° 회전임

Mirobot에서는 top-down 자세가 `(0, 0, 0)`이지만, LIBERO에서는 같은 자세가 x축 180° 회전으로 표현되기 때문에 이 차이를 없애주는 것임

이후 Quaternion을 Mirobot이 사용하는 extrinsic XYZ Euler angle로 바꿔 `A B C` 값으로 사용함


<a name="doc-w3-notes--absolute와-relative"></a>

#### absolute와 relative

회전을 옮기는 방법은 두 가지가 있음

- absolute: LIBERO에서 기록된 실제 자세를 그대로 사용

- relative: 처음 자세를 기준으로 이후에 변한 회전만 사용

relative를 사용하면 Panda가 처음부터 가지고 있던 약 3.3°의 기울기는 제외하고, trajectory 중 실제로 발생한 회전 변화만 Mirobot에 전달할 수 있음


<a name="doc-w3-notes--위치-변환"></a>

#### 위치 변환

두 로봇은 절대 좌표의 원점이 다르기 때문에 좌표값 자체를 그대로 대응시키지 않음

대신 시작점에서 얼마나 이동했는지를 구한 다음 그 변위만 Mirobot에 옮김

예를 들어 Panda 플랜지 위치가:

```text
-0.2062 m → -0.1464 m
```

로 바뀌었다면 이동량은:

```text
(-0.1464) - (-0.2062) = +0.0598 m → +59.81 mm
```

임

이 값을 Mirobot Home 위치에 더하면:

```text
198.67 + 59.81 = 258.48 mm
```

가 됨

즉 기준은:

```text
Panda 시작 플랜지 ↔ Mirobot Home
```

으로 잡고, 각 로봇의 절대 좌표가 아니라 시작점에서의 이동량을 맞추는 방식임

최종적으로 위치와 회전을 합치면 다음과 같은 G-code가 만들어짐

```text
G0 X258.48 Y0.43 Z222.31 A0.01 B14.94 C-0.06
```

---


<a name="doc-w3-notes--3-mirobot-자세를-libero로-옮기기"></a>

### 3. Mirobot 자세를 LIBERO로 옮기기

반대 방향은 앞의 과정을 거의 역순으로 진행함

다만 Mirobot은 절대 좌표를 입력하면 그 위치까지 이동하지만, Panda는 Delta Action을 받기 때문에 좌표를 변환한 뒤 목표를 따라가는 과정이 추가로 필요함

```text
Mirobot X Y Z / A B C

→ Euler → Quaternion

→ 기준 프레임 변환

→ 위치 변환

→ 플랜지 → 파지점

→ Delta Action 계산

→ 목표까지 반복
```


<a name="doc-w3-notes--회전-변환-1"></a>

#### 회전 변환

Mirobot의 `A B C`는 extrinsic XYZ Euler angle이므로 먼저 Quaternion으로 변환함

$$
q_z \otimes q_y \otimes q_x
$$

그다음 Mirobot 기준 자세를 LIBERO 기준으로 바꿈

$$
q \otimes F
$$

LIBERO → Mirobot에서 `F⁻¹`을 사용했다면, 반대 방향에서는 `F`를 사용함


<a name="doc-w3-notes--위치-변환-1"></a>

#### 위치 변환

Mirobot에서는 현재 위치에서 Home 위치를 빼서 이동량을 구함

그 값을 mm에서 m로 바꾸고 Panda의 시작 플랜지 위치에 더함

```text
Mirobot 현재 위치

→ Home 기준 이동량

→ mm → m

→ Panda 시작 플랜지에 더함
```

즉 이 방향에서도 마찬가지로 절대 좌표 자체보다 시작점에서 얼마나 움직였는지를 기준으로 변환함

관절 각도나 링크 길이가 아니라 End-Effector가 작업 공간에서 얼마나 이동했는지는 맞추는 것임


<a name="doc-w3-notes--플랜지와-파지점-차이"></a>

#### 플랜지와 파지점 차이

Mirobot의 Cartesian 좌표는 플랜지를 기준으로 하지만, Panda에서 실제로 제어하는 위치는 파지점임

그래서 `flange_to_grip`을 사용해 Panda 플랜지 위치를 파지점 기준으로 바꿔줘야 함

현재 Panda에서는 플랜지와 파지점 사이에 97 mm의 차이가 있음


<a name="doc-w3-notes--panda를-목표까지-이동시키기"></a>

#### Panda를 목표까지 이동시키기

Panda는 절대 목표를 한 번 보내서 움직이는 방식이 아니기 때문에 매 스텝 현재 자세를 다시 확인하면서 Action을 계산함

```text
servo_action = (목표 − 현재) / (0.05m, 0.5rad)
```

Action이 너무 커질 경우 각 축을 각각 잘라내지 않고 이동 방향은 유지하면서 전체 크기만 줄임

그리고 다음 조건을 만족하면 해당 waypoint에 도착했다고 판단함

```text
위치 오차: 2 mm 이내

자세 오차: 1° 이내

한 스텝 이동량:

위치 0.3 mm 이하

자세 0.05° 이하
```

즉 목표 근처에 들어온 것뿐 아니라 실제로 움직임이 거의 멈췄는지까지 확인한 후 다음 waypoint로 넘어감

---


<a name="doc-w3-notes--4-코드에서는-어디서-처리하나"></a>

### 4. 코드에서는 어디서 처리하나

변환 과정은 역할에 따라 여러 파일로 나눠져 있음

| 파일 | 역할 |
|---|---|
| `common/rotation.py` | Euler, Quaternion, axis-angle 변환과 프레임 변환 |
| `common/workspace.py` | 위치 변환, Home 좌표, 플랜지 ↔ 파지점 변환 |
| `common/servo.py` | Panda의 Delta Action 계산과 도착 여부 판단 |
| `tools/libero_compound_rollout.py` | LIBERO에서 waypoint 기록 |
| `tools/libero_to_mirobot_gcode.py` | LIBERO waypoint를 Mirobot G-code로 변환 |
| `tools/run_gcode.py` | 실제 Mirobot에서 G-code 실행 |
| `tools/roundtrip_check.py` | Mirobot 결과를 다시 LIBERO로 변환해 비교 |
| `tools/libero_follow.py` | 변환된 목표를 Panda가 따라가도록 실행 |


<a name="doc-w3-notes--회전-관련-함수"></a>

#### 회전 관련 함수

`common/rotation.py`에서는 회전 표현을 서로 바꾸거나 두 로봇의 프레임 차이를 처리함

| 함수 | 역할 |
|---|---|
| `euler_xyz_deg_to_quat()` | Mirobot Euler → Quaternion |
| `quat_to_euler_xyz_deg()` | Quaternion → Mirobot Euler |
| `quat_wxyz_to_xyzw()` / `quat_xyzw_to_wxyz()` | Quaternion 저장 순서 변경 |
| `axis_angle_to_quat()` / `quat_to_axis_angle()` | axis-angle ↔ Quaternion |
| `enforce_sign_continuity()` | Quaternion 부호가 갑자기 뒤집히는 현상 방지 |
| `quat_error_axis_angle()` | 현재 자세와 목표 자세의 회전 차이 계산 |
| `mirobot_to_libero_quat()` / `libero_to_mirobot_quat()` | Mirobot ↔ LIBERO 프레임 변환 |

Mirobot → LIBERO:

$$
q \otimes F
$$

LIBERO → Mirobot:

$$
q \otimes F^{-1}
$$

정리하면:

- `rotation.py`: 자세 표현과 기준 프레임 처리

- `workspace.py`: 위치와 기준점 처리

- `servo.py`: Panda가 실제 목표를 따라가도록 제어

로 역할이 나뉨

---


<a name="doc-w3-notes--5-변환이-제대로-되는지-확인한-결과"></a>

### 5. 변환이 제대로 되는지 확인한 결과

변환 결과는 계산뿐 아니라 실제 Mirobot까지 포함해서 확인했음

| 확인 방법 | 결과 |
|---|---|
| 변환 → 역변환 | 위치 **0.007 mm**, 자세 **0.006°** |
| LIBERO → Mirobot 좌표 → LIBERO | **2.34 mm, 0.34°** |
| 실제 Mirobot 실행 → LIBERO 역변환 | **0.30 mm, 0.05°** |
| 프레임 회전 `F` 확인 | Mirobot `A15`, `B15`, `C20`과 LIBERO의 회전 방향이 일치 |

계산상 변환을 다시 역변환했을 때는 거의 원래 값으로 돌아왔음

실제 Mirobot을 움직인 뒤 그 값을 다시 LIBERO로 변환했을 때도 위치 0.30 mm, 자세 0.05° 정도의 차이로 돌아오는 것을 확인했음

다만 왕복 오차가 작다고 해서 프레임 변환 `F`까지 맞다고 볼 수는 없음

잘못된 변환을 적용하고 역변환에서도 같은 규칙으로 되돌리면 결과적으로 원래 값으로 돌아올 수도 있기 때문임

그래서 `F`는 왕복 오차와 별개로 실제 Mirobot의 `A`, `B`, `C` 회전 방향을 LIBERO와 직접 비교해서 확인했음

---


<a name="doc-w3-notes--6-아직-확인하거나-보정해야-할-부분"></a>

### 6. 아직 확인하거나 보정해야 할 부분

현재 좌표와 회전 변환은 동작하지만 Panda와 Mirobot의 구조 자체가 다르기 때문에 몇 가지 차이는 남아 있음

| 항목 | 남은 내용 |
|---|---|
| 회전 중심 | Panda는 파지점, Mirobot은 플랜지 중심으로 회전 |
| Mirobot 플랜지 → 파지점 길이 | 아직 측정하지 않음 |
| Mirobot Z 보고값 | 명령한 Z보다 낮게 보고되는 현상 확인 필요 |
| absolute / relative | 파일과 실행 옵션 사이에서 기준을 맞춰야 함 |

이 중 우선 확인할 것은 실제 파지점의 위치임

현재는 Panda와 Mirobot의 플랜지를 기준으로 trajectory를 대응시키고 있음

하지만 두 로봇에서 실제 물체를 잡는 손끝까지 같은 위치로 맞추려면 Mirobot의 플랜지에서 파지점까지의 길이를 직접 측정해서 추가로 보정해야 함

또 Mirobot에서 명령한 Z와 보고되는 Z 사이에 차이가 있는데, 이것이 실제 위치 차이인지 단순히 내부 보고값의 차이인지는 아직 확인하지 못했음

- Z: 로봇 플랜지의 수직 높이 좌표(mm)

현재까지는 회전 표현 변환, 좌표 변환, 실제 Mirobot 실행, 다시 LIBERO로 돌아오는 왕복 변환까지 확인한 상태이고, 이후에는 실제 손끝 위치와 물리적인 오차를 추가로 확인하면 됨
