# W2 Mirobot과 LIBERO의 관측, 액션과 기록 형식

[주차별 문서](../README.md#주차별-문서), [프로젝트 요약](../PROJECT_SUMMARY.md)

LIBERO 관측과 액션을 Mirobot 기록 형식에 대응시키고, 저장과 재생 절차를 정함

## 목차

- [W2 확인 목록](#doc-checklist)
- [LIBERO 입출력 규약](#doc-w2-진행사항)

---

<a name="doc-checklist"></a>

## W2 확인 목록

- 확인일: 2026-09-17, 기준 코드: `cosmos-policy@18a2acc`
- 9/7 미팅 의견 세 항목의 작업 목록
- LIBERO 규약: [W2_진행사항.md](#doc-w2-%EC%A7%84%ED%96%89%EC%82%AC%ED%95%AD)


<a name="doc-checklist--0-아직-확인되지-않은-주장"></a>

### 0. 아직 확인되지 않은 주장

사실처럼 발표하면 안 되는 것

| 주장 | 상태 |
|---|---|
| 형식만 맞춰서는 안 되고 재학습이 필요 | **추론.** zero-shot 을 시도한 적 없다 |
| 의견의 의도가 "수집 규격 선행 조사" | **추론.** 교수님이 그렇게 말한 적 없다 → 미팅 확인 |
| ~~그리퍼 `S` 가 방향·속도다~~ | **반증 (9/13 실물).** 닫힌 상태에서 `M4 S50` 한 번 → 중간에서 멈춘다. `S` 는 **위치(개도) 명령** — 4절 |
| Panda 7관절 / 컨트롤러가 OSC | **repo 에서 확인 안 함.** `libero` 패키지가 clone 에 없다 |
| `replay_with_viewer.py` 는 pillow+프레임만 있으면 된다 | **추정.** 본문을 안 읽었다 |
| 보고 Z 가 명령보다 ≈0.28mm 낮은 것이 실제 위치 오차 | **모름.** 보고값만 봤다. 외부 측정 안 함 — 4절 |
| 느린 `?` 응답(≈70ms)은 받은 시각보다 이전 위치 | **추정.** 보간 잔차 3건 — 4절 |
| 포트를 열어도 보드가 리셋되지 않는다 | **추정.** boot 줄 없음, 호밍 상태 유지 — 4절 |

확인된 것은 각 절에 `file:line` 으로 근거를 달아 둠

---


<a name="doc-checklist--1-의견-①--libero-입출력-규약과-mirobot-변환"></a>

### 1. 의견 ①: LIBERO 입출력 규약과 Mirobot 변환

- 과제: Mirobot 관측을 정책에 넣으려면 어떤 형식이어야 하는지 확인
- 산출물: ① 변환 명세, ② 수집 때 남겨야 할 필드 목록 (계획서 §6 대조)

> 원문: "LIBERO 에서 롤아웃별로 나오는 정보 확인 — 이미지와 롤아웃 샘플이 어떻게 관리되고 있는지"

LIBERO 규약 정리: [W2_진행사항.md](#doc-w2-%EC%A7%84%ED%96%89%EC%82%AC%ED%95%AD). 요약:

| | LIBERO |
|---|---|
| 정책 입력 | `primary_image`·`wrist_image` (256,256,3) uint8 + `proprio` (9,) |
| 정책 출력 | 액션 7차원 Cartesian 델타. 16개씩 청크 |
| 전처리 | **없음.** 원본 uint8 그대로. 224 축소는 정책 내부 |
| 정규화 | **min·max** → `[-1,+1]` |
| 이미지 방향 | `flip_images=True` — 상하 반전된 것으로 학습 |

---


<a name="doc-checklist--1-1-변환-명세"></a>

#### 1-1. 변환 명세

- 정책에 Cartesian 과 관절각 중 무엇을 줄지는 의견 ③ 에서 다룸
- LIBERO proprio 9차원에는 관절각 슬롯이 없으므로, 규약을 지키는 한 아래 변환은 모두 필수

이미지

| 단계 | 지금 (`robot/camera_bridge.py`) | 필요 |
|---|---|---|
| 1 | JPEG 바이트 (`:82`) | 생 numpy 배열 — `:78`~`:82` 사이에 갈래 |
| 2 | 1280×720 16:9 (`:201-202`) | 정사각형 — **결정 필요** |
| 3 | — | 256×256 |
| 4 | **BGR** | **RGB** — `cvtColor` 가 없다 |
| 5 | — | 상하 반전 (`flip_images=True`) |

- 손목 카메라 없음. `camera_bridge.py` 는 카메라 하나만 엶
- 4번(BGR을 RGB로 변환)을 빠뜨리면 빨간 큐브가 파랗게 들어가는데 에러가 나지 않음. 태스크가 `"pick up the red cube"` 이므로 치명적

proprio 9차원: Mirobot 이 주는 것은 `query_robot_status()` (`serial_bridge.py:99`)

| idx | LIBERO | Mirobot | 상태 |
|---|---|---|---|
| 0,1 | `gripper_qpos` 2개 (대칭) | `Pump PWM` (명령 개도, 9/13) | ❌ **로봇은 주는데 파싱 안 함** |
| 2,3,4 | `eef_pos` **meter** | `mpos[0:3]` **mm** (`:180`) | `/1000` + 원점 정렬 |
| 5~8 | `eef_quat` (w,x,y,z) | `RxRyRz` **오일러각** (extrinsic XYZ, 9/13) | ❌ **파싱에서 버려짐** |

- 위치: LIBERO `z=0.702` 대 우리 demo_0 `z=0.177`. `gcode.py` 의 `+54mm` 와 같은 종류
- 자세: `serial_bridge.py:180` 이 6개 중 XYZ 3개만 취함. 파싱부터 복구 필요
- 그리퍼: 1-2 참조

정규화: `libero_dataset_statistics.json` 을 그대로 쓰면 안 되며, 우리 데이터의 min/max 로 새로 만듦

| | 항목 |
|---|---|
| 기계적 | mm→m, BGR→RGB, 리사이즈, 오일러(extrinsic XYZ)→쿼터니언 |
| **결정 필요** | 종횡비, 그리퍼 규약, 좌표계 원점 |
| 코드 추가 | 손목 카메라, 그리퍼 파싱, `RxRyRz` 복구, 관절 순서 재배열, 생 배열 경로 |


<a name="doc-checklist--1-2-그리퍼--위치-명령이다-913-정정"></a>

#### 1-2. 그리퍼: 위치 명령임 (9/13 정정)

- 처음에는 수동 조작 관찰로 `S` 가 방향·속도라고 추정함. `inverse_kinematics.py` 에서 키를 누르고 있으면 점점 더 열리고 닫히는데, 코드는 `M4 S40`/`S60` 두 값만 보냄(`:95-101`)
- 9/13 실물에서 반증됨 (4절)

| 확인 (9/13) | |
|---|---|
| `S` 의 의미 | **목표 개도.** `M4 S30` 활짝, `S50` 중간에서 멈춤, `S70` 완전히 닫힘 — 한 번 명령으로 간다 |
| 코드 기본값 | `S40`(열기)·`S60`(닫기) (`common/gcode.py:15-16`) 은 **양 끝이 아니다** |
| `ok` | 5ms — 동작 완료가 아니라 수신 시점 |
| 읽을 수 있는 값 | `?` 의 `Pump PWM` = 마지막 `S` 값. **명령값**이지 개도 실측이 아니다 |

키를 누르는 동안 점점 움직인 것은 서보가 목표 개도까지 가는 과정을 본 것으로 보임 (추정)

우리 태스크에는 큰 문제가 아님
- 강체 블록 pick-place 에서 파지 실패는 위치·접근 각도·미끄러짐 문제이며, 몇 mm 더 조인다고 잡히지 않음
- LIBERO 도 실질적으로 이진. 우리 데모 액션의 그리퍼 성분이 `[-1, +1]` 두 값뿐이고 상태 qpos 도 2값(`0.0`/`0.012`)뿐
- 따라서 `gcode.py:40` 의 부호 이진화로 정보가 손실되지 않음

남는 문제 둘

1. 닫기 값: 한 번 명령이면 가므로 반복 횟수는 문제가 아님. 다만 `S60` 이 완전히 닫힌 값이 아니어서
   큐브를 쥐기에 충분한지 모름. 4절 "데모 재생 파지" 참고
2. 실측 개도 없음: `gripper` 가 늘 `None`(`serial_bridge.py:108,143`)인 원인은 로봇이 아니라
   파서가 `Pump PWM` 을 버리기 때문. 다만 그 값도 명령값이라 "닫으라 했는데 막혀서 덜 닫혔다" 는 proprio 로
   감지할 수 없음. 이미지로 판단해야 함 (Failure Detection)

- proprio 그리퍼 2칸을 무엇으로 채울지(이진 / 명령 개도 / 실측 센서)는 4절 "결정해야 할 것"
- `Angle(ABCDXYZ)` 의 7번째 값은 그리퍼가 아니라 J3 (4절)


<a name="doc-checklist--1-3-타임스탬프와-동기화"></a>

#### 1-3. 타임스탬프와 동기화

시뮬은 스텝이 곧 시간이라 필요 없음. 실물은 카메라와 로봇이 비동기

| | 타임스탬프 | |
|---|---|---|
| 카메라 | 있음 | `camera_bridge.py:90` |
| 로봇 상태 | **없음** | `query_robot_status()` dict 에 시각 필드 없음 |

- 소스에서 찍음. 서버에서 찍으면 SSH 역터널 왕복이 섞임. 둘 다 같은 노트북이라 시계가 같음
- 절대 시각은 `time.time()`, 간격은 `time.perf_counter()` 로 남김. Windows 에서는 `monotonic()`·`time()` 이
  15.625ms 해상도라(`GetTickCount64`, 9/13 확인) 간격에 못 씀. 30Hz 한 프레임(33ms)이 틱 2개.
  `perf_counter` 는 기준점이 프로세스 간에 보장되지 않으므로 카메라·로봇을 다른 프로세스에서 찍으면 확인 필요
- `?` 는 보낸 시각과 받은 시각을 둘 다 남김. 느린 응답은 받은 시각보다 12~23ms 이전 위치 (추정, 4절)
- 정렬은 최근접 이웃 또는 보간. 이동 중 위치가 응답마다 갱신되고 운동이 부드러워 보간 가능 (4절).
  어느 쪽이든 원본 타임스탬프를 남겨야 나중에 바꿀 수 있음

수집 주파수의 상한: 실측 (9/13, 4절)

| | `?` 왕복 | 상한 |
|---|---|---|
| 정지 | median 39.9ms, 0.6s 마다 한 번 ≈70ms | ≈25Hz (70ms 포함 ≈14Hz) |
| 이동 중 | median ≈50ms, 최대 90ms | ≈20Hz |
| 지금 브리지 | 상태 줄을 받고도 `STATUS_READ_TIMEOUT_S=1.0` 을 다 기다림 (`serial_bridge.py:116`) | ≤1Hz |

- 계획서 `:299` 의 "관절각 30Hz 캡처" 는 `?` 폴링으로는 불가능. 10Hz 는 여유 있음
- 로봇은 조회하지 않는 사이에도 움직임. `G0` 의 `ok` 는 수신 즉시 오고(9/13), 그 사이 조회하면
  이동 중인 위치가 나옴. 계획서의 명령값/실측값 분리 요구가 여기와 맞물림


<a name="doc-checklist--1-4-그래서-무엇을-남겨야-하나"></a>

#### 1-4. 무엇을 남겨야 하나

초안. `regenerate_libero_dataset.py` 를 제대로 읽으면 더 정확해질 수 있음

기준 둘: ① 위 변환을 할 수 있어야 하고, ② 아직 안 정해진 것(액션 표현 §7,
크롭 방식, 제어 주파수)을 나중에 바꿀 수 있어야 함. 그래서 정책 입력보다 넓게 남김

| 필드 | 형태 | LIBERO 대응 | 왜 |
|---|---|---|---|
| `primary_images` | (T,H,W,3) uint8 | 있음 | **원본 해상도로** |
| `wrist_images` | (T,H,W,3) uint8 | 있음 | **원본 해상도로** |
| `ee_pose` | (T,6) | `ee_states` | Cartesian 7차원 액션·proprio 의 재료 |
| `joint_states` | (T,6) | `joint_states` | 관절각 안의 재료. §7 미결이라 **둘 다**. `[J1..J6]` 로 재배열해 저장 (4절) |
| `joint_commands` | (T,6) | ❌ | 실측과의 차이가 실패 신호 |
| `gripper_state` | (T,?) | `gripper_states` | 표현 미정 (1-2) |
| `actions` | (T,7) | `actions` | 학습 타깃 |
| `timestamps` | 스트림별 | ❌ | 실물은 비동기 |
| `task_description` | str | attribute | |
| `success` | bool | attribute | |
| 에피소드 메타 | 배치, 대상 색 | △ 시뮬 전용 | **직접 기록** |

`proprio` 9차원은 저장하지 않아도 됨. `gripper_state` + `ee_pose` 에서
조립되는 파생값 (LIBERO 도 `:334` 에서 매 스텝 조립)

계획서 §6 대조: 네 개가 빠짐

| 계획서 §6 | LIBERO | |
|---|---|---|
| 관절각 6개 | ✅ | |
| — **명령/실측 분리** | ❌ | **추가** |
| EE pose 6자유도 | ✅ | |
| 그리퍼 상태 | ✅ | 기구가 달라 표현 결정 필요 |
| **타임스탬프** | ❌ | **추가** |
| 카메라 **원본 해상도** | △ 256 렌더본만 | **원본 보관** |
| 태스크 지시문 | ✅ | |
| 에피소드 메타 | △ 성공만 | 배치·색 **직접 기록** |

1. 타임스탬프: 없으면 사후 정렬이 불가능
2. 명령/실측 분리: 실물은 명령과 도달이 다르고 그 차이가 실패 신호임.
   9/13: 정상 동작에서도 보고 Z 가 명령보다 ≈0.28mm 낮음. 차이의 기준선이 0 이 아님
3. 원본 해상도: 없으면 16:9→1:1 변환 방식을 되돌릴 수 없음
4. 물체 배치·대상 색: `initial_state` 는 시뮬 상태 벡터라 대응물이 없음

넷 다 시뮬에는 필요 없지만 실물에는 필요한 것. 형식 변환만으로는 부족하다는
근거이고, `계획서:325`("필드 하나가 빠지면 재수집 외에 복구 불가")가 가리키는 내용


<a name="doc-checklist--2-의견-②--우리-재생시뮬-코드의-동작-상태-파악"></a>

### 2. 의견 ②: 우리 재생·시뮬 코드의 동작 상태 파악

- 과제: `robot/` · `server/` 스크립트가 각각 무엇을 하고 지금 도는지 확인
- 산출물: 파일별 동작 여부와 빠진 것

> 원문: "시뮬 코드 확인"

대상은 LIBERO 가 아닌 우리 저장소 코드


<a name="doc-checklist--2-1-범위와-커버리지"></a>

#### 2-1. 범위와 커버리지

- 범위는 상태 정리까지. 복구는 하지 않음
- 본문까지 읽은 것은 `replay_demo0.py` 와 `replay_hdf5.py` 두 개. 9/13 에 `bridge_client.py` 전문과 `replay_network.py` 루프를 추가로 읽음

| 파일 | 줄 | 상태 | 어디까지 봤나 |
|---|---|---|---|
| `robot/replay_demo0.py` | 123 | 동작 | **전문** + 드라이런 |
| `robot/replay_hdf5.py` | 169 | 데이터 없음 | **전문** + 실증 |
| `robot/replay_serial.py` | 170 | 동작 | 루프만 (비교로) |
| `server/replay_network.py` | 132 | 동작 | 루프·인자 (9/13) |
| `server/bridge_client.py` | — | 동작 | **전문** (9/13) |
| `server/replay_with_viewer.py` | 290 | 프레임 없음 | 기본 경로만 |
| `server/replay_with_mujoco.py` | **716** | **미동작** | docstring·import만 |

"무엇이 빠졌나" 는 import 한 줄로 판정되므로, 본문을 다 읽지 않아도 산출물의 결론은 바뀌지 않음

W3 로 넘길 것

- `bridge_client.py` + `replay_network.py`: 앞으로 쓸 코드. Cosmos Policy 는 서버에서 돌아야 하므로
  closed-loop 을 만들 때 여기에 카메라를 얹음. 9/13 에 읽어 보니 G-code 한 줄마다 `__OK__` 를 기다리는
  스텝 단위 왕복이라 청크 실행 구조가 없음 (4절 코드 변경)
- `replay_with_viewer.py`: "pillow + 프레임만 있으면 돈다" 는 추정이며 확인하지 않음
- `replay_with_mujoco.py`: 데이터가 없어 어차피 못 돌림. 복구는 범위 밖


<a name="doc-checklist--2-2-지금-코드는-전부-open-loop-다"></a>

#### 2-2. 지금 코드는 전부 open-loop

| | 뜻 |
|---|---|
| **open-loop** | 정해진 계획을 그대로 실행. **관측을 보지 않는다** |
| **closed-loop** | 관측 → 판단 → 행동 → 관측. 피드백이 다음 행동을 바꾼다 |

- 재생 스크립트는 미리 녹화된 좌표를 순서대로 보냄. 카메라 코드가 아예 없음.
  물체가 어디 있든, 파지에 실패하든 똑같은 좌표를 똑같은 순서로 보냄
- `send_gcode` 가 응답을 읽지만(`replay_serial.py:53-63`) `ok` 를 기다리는 것은
  핸드셰이킹. "다음 명령 보내도 되나" 를 묻는 것이고 현재 위치를 묻지 않음.
  9/13 실물에서 `G0` 의 `ok` 는 수신 즉시 왔으므로 도착을 기다리는 것도 아님
- Cosmos Policy 는 closed-loop 이되 16스텝 단위로 띄엄띄엄 닫힘
  (`num_open_loop_steps=16`). 매 스텝 닫는 편이 낫지만 2B 추론이 느려 절충한 것

| | 현재 재생 | Cosmos Policy |
|---|---|---|
| 동작이 결정되는 시점 | **녹화 당시** | **실행 중 매 청크** |
| 물체가 움직이면 | 무시 | 새 위치에 반응 |

- 목표는 open-loop 에서 closed-loop 으로 전환
- open-loop 도 쓸모가 있음. 매번 똑같이 움직이므로 로봇 자체가
  정상인지 가리는 진단 도구가 되고, 이 궤적들이 파인튜닝 학습 데이터가 됨


<a name="doc-checklist--2-3-경로가-둘이다--택일이다"></a>

#### 2-3. 경로 둘 중 하나를 고름

```
[경로 A] 노트북에서 직접 — replay_demo0.py / replay_serial.py
  replay_demo0.py ──serial.Serial(COM7)──▶ Mirobot
        (노트북 안에서 끝. 서버도 네트워크도 없음)

[경로 B] 서버에서 브리지 경유 — replay_network.py
  replay_network.py ──TCP:8765──▶ serial_bridge.py ──시리얼──▶ Mirobot
      (서버)                          (노트북)
```

| | 경로 A | 경로 B |
|---|---|---|
| 통신 | `serial.Serial(...)` (`:82`) | `BridgeClient` (`:32`) |
| 어디서 | **노트북** | **서버** |
| 짝 | 혼자 돎 | **노트북에 `serial_bridge.py` 필요** |
| 창 개수 | 1 | **3** (브리지 + 역터널 + 작업) |

- A: 네트워크를 다 빼고 로봇만 시험하는 진단 도구
- B: 실제 운영. Cosmos Policy 를 돌릴 때는 B
- 두 경로 모두 `common/gcode.py` 를 써서 같은 G-code 를 만듦


<a name="doc-checklist--2-4-demospy-와-hdf5"></a>

#### 2-4. `demos.py` 와 HDF5

재생 루프는 사실상 동일. 같은 `common/gcode.py` 함수, 같은 홈 시퀀스,
그리퍼를 바뀔 때만 보내는 것도 같음. 다른 것은 데이터 출처뿐

| | `replay_demo0.py` | `replay_hdf5.py` |
|---|---|---|
| 데이터 출처 | `common/demos.py` (코드에 내장) | 외부 HDF5 |
| 상태 키 | `states` | `robot_states` (레이아웃 동일) |
| 태스크 문장 | `schema.TASK_INSTRUCTION` **상수** | `/data` **attribute** |
| 길이 검증 | 없음 | 있음 (`:79-80`) |
| `--port` 기본 | `COM7` | **`/dev/ttyUSB0`** — Windows 전용인데 Linux 경로 |
| 이미지 | 애초에 없음 | 있어도 **안 읽음** |
| 재생 루프 | 동일 | 동일 |

`replay_hdf5.py` 는 데이터가 없을 뿐 고장나지 않았음.
`tools/demos_to_hdf5.py` 로 만들어 넣으면 G-code 가 한 줄도 다르지 않음(10줄 대조)

```bash
python -m tools.demos_to_hdf5                                    # data/demos.hdf5 (113 KB)
python -m robot.replay_hdf5 --hdf5 data/demos.hdf5 --max-steps 5
```

`replay_demo0.py` 를 읽고 눈에 띈 것:

| | |
|---|---|
| `--port` 기본 `COM7` | 문서(`SETUP_LINUX.md`)는 COM3, 로봇 노트북 실제는 **COM4** (9/13) — **셋 다 어긋난다** |
| 앞 8스텝 동일 좌표 | 데모 시작이 정지 구간. LIBERO `NUM_STEPS_WAIT=10` 과 대응 |
| `time.sleep(2)` (`:83`) | 보드 리셋 대기 관용구이나 주석이 없다. 9/13 에는 포트를 열어도 리셋되지 않는 것으로 보였다 (*추정*, 4절) |


<a name="doc-checklist--2-5-앞으로는-hdf5-를-쓴다"></a>

#### 2-5. 앞으로는 HDF5 사용

이유 둘
1. `demos.py` 로는 이미지를 담을 수 없음. VLA 는 입력이 사실상 이미지
2. cosmos-policy 가 HDF5 를 씀. 다른 형식을 고르면 변환 계층이 생김

| | 크기 | 저장소에 올릴 만한가 |
|---|---|---|
| `demos.py` (현재, 커밋됨) | 289 KB | 가능 |
| 같은 데이터 HDF5 | **113 KB** — 더 작다 | 가능 |
| + 이미지, 태스크당 150개 (`계획서:321`) | **275 MB** | 불가 |
| 태스크 3개 | **0.83 GB** | 권장치 초과 |

- `.gitignore` 가 `*.hdf5` 를 막는 것은 이미지가 들어갈 나중을 위한 규칙
- LeRobot(parquet + mp4)이 비디오 코덱 압축으로 용량은 낫지만, cosmos-policy 에 넣으려면 결국 HDF5 로 바꿔야 함
- 약점: 쓰다 죽으면 파일이 깨짐. 에피소드당 파일 하나로 쪼갬 (LIBERO 방식)


<a name="doc-checklist--2-6-빠진-것--한-곳으로-수렴한다"></a>

#### 2-6. 빠진 것은 한 경로에 몰려 있음

대부분이 `cosmos-policy/artifacts/mirobot/` 을 가리키는데 그 경로가 통째로 없음

| 빠진 것 | 필요한 곳 |
|---|---|
| `cosmos_policy.experiments.robot.mirobot` 패키지 | `replay_with_mujoco.py:41-42` |
| └ `MirobotCosmosEnv` (시뮬 환경 래퍼) | |
| └ `WRIST_UNDER_V1_XML_PATH` (**MuJoCo 모델 XML**) | |
| `artifacts/.../wrist_under_v1_pick_place/` 렌더 PNG | `replay_with_viewer.py:48-51` |
| └ `..._SCENE1_demos.hdf5` (**수집된 데모**) | `replay_hdf5.py` 기본 경로 |
| 손목 카메라 | 하드웨어 + `camera_bridge.py` |

- `cosmos_policy/experiments/robot/` 에는 `aloha/ libero/ robocasa/` 만 있음.
  `mirobot/` 은 업스트림에 없으므로 clone 해도 복구되지 않음
- `wrist_under_v1_pick_place` / `WRIST_UNDER_V1_XML_PATH` / `..._SCENE1_demos.hdf5` 세 이름이 맞물림.
  누군가 만들어 돌렸던 파이프라인이고 산출물만 없는 것.
  서버(OASYS) 확인이 먼저이며, 있으면 다시 만들 필요 없이 가져오면 됨
- 716줄의 정체는 디지털 트윈. docstring:
  *"For every command sent to the real robot, it applies the same Cartesian target to
  the MuJoCo Mirobot through IK and serves the live render"*.
- 핵심 공백: closed-loop 경로가 아예 없음. 카메라, 정책, 로봇을
  잇는 파일이 없음. `camera_bridge.py` 는 브라우저용 MJPEG 만 내보내고 재생 스크립트와
  연결되어 있지 않음
- 쓰는 쪽 코드가 없음. 읽는 코드(`replay_hdf5.py`)는 있는데 로봇에서 수집해 HDF5 로
  만드는 코드가 없음. `tools/demos_to_hdf5.py` 는 기존 데이터를 옮겨 담을 뿐
- 데이터 전송 절차가 문서에 없음. 데이터는 노트북에서만 생성되고 서버에서
  소비됨. 두 번 만들 수 없으므로 한 번 만들고 옮겨야 함.
  `cosmos-policy` 는 `VENDORED.md`, 모델은 `MODELS.md` 가 있지만 데이터셋 문서는 없음.
  `ssh -p <SSH_PORT>` 이 이미 열려 있으니 `rsync` 가 현실적

W2 는 상태 정리까지만 함. 이유 셋:
1. 빠진 것이 코드 몇 줄 수준을 넘어 파이프라인 하나임
2. 서버에 남아 있을 가능성이 큼. 있으면 다시 만들 이유가 없음
3. `replay_with_mujoco.py` 는 디지털 트윈이고 학습 경로가 아님. 없어도 수집과
   파인튜닝은 진행됨

교수님이 복구를 의도하셨을 수 있으므로 다음 미팅에서 확인(6절)


<a name="doc-checklist--3-의견-③--액션을-cartesian-space-에-둘-것인가-joint-space-에-둘-것인가"></a>

### 3. 의견 ③: 액션을 Cartesian space 에 둘 것인가 joint space 에 둘 것인가

- 과제: 정책이 내보낼 액션을 Cartesian space(end-effector 의 위치·자세)에 둘지, joint space(관절각)에 둘지 결정
- 산출물: 결정과 근거, `../plan/운영기준.md` §7 에 기록. 데모 수집 형식을 바꾸므로 의견 ①과 묶여 있음

> 원문: "LIBERO 를 쓴다면 FK 와 IK 를 비교해서 어느 쪽을 쓰는 것이 맞을지 판단"

용어
- end-effector(EE): 팔 끝 도구, 우리는 그리퍼
- Cartesian space: x·y·z 좌표계(= task space), joint space: 관절 각도
- 선택지 이름은 Cartesian / joint 로 부름. 9/14 미팅에서 "EE" 만으로는 통하지 않았음


<a name="doc-checklist--3-1-왜-질문을-바꿔-적었나"></a>

#### 3-1. 왜 질문을 바꿔 적었나

FK 와 IK 는 서로의 역연산이고 파이프라인의 다른 자리에 있어서 둘 중 하나를 고르는 대상이 아님

```
[joint 출력]      정책 ──▶ J1..J6 ──▶ 로봇          변환 없음
[Cartesian 출력]  정책 ──▶ x,y,z ──▶ [IK] ──▶ 로봇   펌웨어가 푼다
```

- FK 는 관측을 만들 때 쓰임. 로봇이 아는 것은 관절 엔코더 값이고,
  proprio 의 `eef_pos`/`eef_quat` 는 거기서 FK 로 계산한 결과
- 액션 공간을 무엇으로 정하든 FK 는 항상 필요

| | 액션 = joint | 액션 = Cartesian |
|---|---|---|
| 액션 → 로봇 | 변환 없음 | **IK** (펌웨어) |
| 관측 만들기 | **FK** | **FK** |

- Mirobot 은 둘 다 펌웨어가 해 줌. `serial_bridge.py:184` 가 관절각을,
  `:180` 이 `Cartesian(XYZ RxRyRz)`(= FK 결과)을 읽음. 우리가 계산할 것은 없음.
  다만 파서가 관절각 순서를 섞어 담고 자세 3개를 버림 (4절 코드 변경)
- 실제 선택지는 정책의 출력을 어느 공간에 둘 것인가이며, IK 사용 여부는 그 결과로 정해짐


<a name="doc-checklist--3-2-전제--proprio-에는-관절각-자리가-없다"></a>

#### 3-2. 전제: proprio 에는 관절각 자리가 없음

```
LIBERO proprio 9차원 = [gripper 2, eef_pos 3, eef_quat 4]
                                   └──── 전부 EE ────┘
```

- 액션 공간 선택과 무관하게 관측은 EE 형식. LIBERO 도 `joint_states` 를
  데이터셋에 저장은 하되 정책에는 주지 않음(`regenerate_libero_dataset.py:232`)
- 따라서 joint 액션을 고르면 입력과 출력의 공간이 어긋남

| | 입력 (proprio) | 출력 (액션) | |
|---|---|---|---|
| **Cartesian 액션** | EE 좌표 | Cartesian 델타 | **같은 공간** |
| **joint 액션** | EE 좌표 | 관절 각도 | **다른 공간** |

모델이 "손끝이 여기 있다(EE)" 에서 "J3 를 몇 도 돌려라(관절)" 로 내부에서 변환해야
함. 비선형이고 로봇 구조에 의존해 데이터가 적으면 배우기 어려움


<a name="doc-checklist--3-3-장단점"></a>

#### 3-3. 장단점

Cartesian space

| 장점 | |
|---|---|
| **사전학습 헤드를 그대로 쓴다** | Cosmos Policy 가 이미 Cartesian 델타를 내도록 학습됨 |
| 입력과 같은 공간 | 변환 학습 부담이 없다 |
| 로봇 구조와 무관 | Panda(7관절) → Mirobot(6축) 이식이 성립하는 **유일한 접점** |
| 카메라 관측과 공간 정렬 | 이미지에서 오른쪽이면 x 를 늘린다 |
| 사람이 읽을 수 있다 | `x +2cm` 가 `J3 +7도` 보다 낫다 |

| 단점 | |
|---|---|
| IK 가 블랙박스 | 펌웨어가 어떤 해를 고르는지 모른다 |
| 특이점 근처 불연속 | 손끝은 조금 움직였는데 관절이 크게 꺾이는 구간 |
| 도달 불가 좌표를 명령할 수 있다 | 작업 공간 밖이면 거부되거나 이상 동작 |

joint space

| 장점 | |
|---|---|
| IK 문제가 없다 | 명령이 곧 실행 |
| 항상 유효 | 관절 범위 안이면 반드시 도달 |
| 연속적 | 특이점 없음 |
| 명령과 실측이 같은 공간 | 차이를 바로 비교 |

| 단점 | |
|---|---|
| **사전학습을 못 쓴다** | Panda 7관절 헤드가 Mirobot 6관절과 안 맞는다. 출력층을 새로 학습해야 하고 **사전학습 이득이 크게 준다** |
| **입력과 공간이 다르다** | 3-2 참조 |
| 관절-시각 대응 학습 부담 | 비선형, 로봇 구조 의존 |
| 전이 불가 | 로봇을 바꾸면 처음부터 |


<a name="doc-checklist--3-4-잠정-결론--cartesian"></a>

#### 3-4. 잠정 결론: Cartesian

- 결정 근거는 사전학습. 데모 150개(`계획서:312`)로 밑바닥부터 학습하는 것은
  불가능하므로 `Cosmos-Policy-LIBERO-Predict2-2B` 를 파인튜닝함. 그 모델의 액션
  헤드가 Cartesian 델타로 학습돼 있음
- joint space 를 고르면 ① 액션 헤드를 새로 학습해 사전학습 이득을 잃고,
  ② 입력(EE)과 출력(관절)의 공간 불일치를 추가로 배워야 함. 150개로 둘 다 감당하기 어려움
- 즉 Cosmos Policy 를 쓴다는 전제가 사실상 Cartesian 을 강제함
- 자세도 씀 (9/14 미팅 결정). task 에 그리퍼 자세가 바뀌는 동작이 들어감
  (`../meetings/2026-09-14.md`). 아래 3-5 는 결정 전의 논거


<a name="doc-checklist--3-5-결정-시한과-비용"></a>

#### 3-5. 결정 시한과 비용

- `common/demos.py` 는 학습 데이터로 쓸 수 없음. 이미지가 없으므로 VLA 학습에 못 쓰고,
  로봇이 움직이는지 확인하는 테스트 픽스처임. 계획서도 텔레옵 계열을
  *"W1~W2 에 동작 확인·작업공간 탐색·좌표 수집 용도로는 유용하다"* 로만 평가함
- 실제 데이터는 아직 모으지 않음

| | |
|---|---|
| 1차 수집 | **W6~W7**, 태스크당 50개 총 150개 (`계획서:312`) |
| 방식 | **스크립트 궤적 생성** — 리셋 지그로 물체 좌표를 알고 있으므로 코드로 생성 |

궤적을 코드로 만들므로 자세를 넣을지 말지는 스크립트 작성 방식에 달림

```python
pose = (x[t], y[t], z[t], 0, 0, 0)          # 자세 고정
pose = (x[t], y[t], z[t], rx[t], ry[t], rz[t])   # 자세도 변화
```

- 두 방식의 비용은 같음. 수집을 시작하기 전에 정하기만 하면 됨
- `계획서:325` 의 *"W3 말까지 확정. 필드 하나가 빠지면 재수집 외에 복구 불가"* 와 같은 이야기.
  수집 전에 정하면 비용이 없고, 수집 후에 바꾸면 재수집해야 함


<a name="doc-checklist--3-6-joint-space-가-살아나는-경우"></a>

#### 3-6. joint space 를 다시 검토할 경우

joint space 는 대비책으로 남김. 실물 실험에서 아래가 나오면 재검토

| 증상 | 의미 |
|---|---|
| 직선 궤적 중 관절각 급변 | **특이점.** Cartesian 명령이 위험 |
| 목표 자세가 J5 범위(`-180°~+40°`) 밖 | 자세를 그 값으로 유지할 수 없다 |
| 같은 EE 좌표에 매번 다른 자세로 감 | IK 해가 불안정 |

9/13 실물 (4절): 홈 근처 직선 `x +60mm`·`z −60mm` 에서 첫째·둘째 증상 없음. 스텝(5mm)당 관절 변화 최대 5.2°,
J5 `−20.6° ~ +6.9°`. 셋째(IK 해 불안정)는 시험 안 함. 앞으로 뻗을수록 스텝당 관절 변화가 2.7°에서 5.2°로 커지는 점은 지켜볼 것

계획서 `:391` 의 *"튀는 구간 있으면 관절각으로 전환"* 이 이 경우. Cartesian 이 기본이고 joint 는 대비책


<a name="doc-checklist--3-7-남은-확인"></a>

#### 3-7. 남은 확인

- [ ] LIBERO 컨트롤러가 OSC 인지 IK 솔버인지: `libero` 패키지가 clone 에 없어
      robosuite 설정을 볼 수 없음. 액션이 6+1 인 것으로 보아 `OSC_POSE` 가 유력
- [ ] `common/gcode.py` 가 IK 를 신경 쓰지 않는 이유 확인
- [ ] 쿼터니언이 우리 demo 는 `x=1`(x축 180°), LIBERO 샘플은 `w≈1`(회전 없음).
      top-down 이라 실제로 뒤집힌 것인지, `wxyz`/`xyzw` 순서 버그인지.
      `gcode.py` 가 쿼터니언을 안 읽으므로 우리 코드로는 확인할 수 없음.
      Mirobot 쪽은 9/13 확인: RxRyRz 는 extrinsic XYZ, top-down 홈 = `(0,0,0)`(항등). 남은 것은
      LIBERO(robosuite) 프레임에서 `x=1` 이 top-down 인지이며, `libero` 패키지가 없어 여기서는 못 봄.
      9/15: LIBERO 는 `xyzw` 로 보임 (`W2_진행사항.md` 1절 주의). 그러면 우리 demo `x=1`(wxyz)과 LIBERO `[5]≈1`(xyzw)은
      같은 x축 180° 자세를 다른 순서로 적은 것. 실물 Mirobot 은 top-down 이 항등이라 프레임 회전은 여전히 필요

실물 실험과 최종 결정: 4절

---


<a name="doc-checklist--4-추후-고려사항"></a>

### 4. 추후 고려사항

의견 ①②③ 에서 나온 미결 항목. 정해지면 해당 절과 `../plan/운영기준.md` §7 에 반영


<a name="doc-checklist--결정해야-할-것"></a>

#### 결정해야 할 것

관측 변환 (의견 ①)

- 그리퍼 proprio 2칸: 이진값으로 근사할 것인가, 다른 방법이 있는가.
  LIBERO 는 `robot0_gripper_qpos` = 손가락 관절 위치 실측(meter, 부호 반대 대칭, 예 `0.038723 / -0.038722`,
  `W2_진행사항.md:50`)이라 큐브를 쥐면 큐브 폭에서 멈춘 값이 들어감. Mirobot 은 `S` 가 개도라 선택지가 셋 (9/13)

  | 방법 | 값 | 필요한 것 | 한계 |
  |---|---|---|---|
  | A. 이진 명령 | 열림/닫힘 2값 | 없음 | 중간 `S` 표현 불가 |
  | B. 명령 개도 (`S`→mm) | 연속, `[+w/2, −w/2]` | `S` 별 손가락 간격 대응표 (스윕 + 자) | 큐브에 막혀도 "닫힘" 값 |
  | C. 실측 개도 | 연속, LIBERO 와 같은 의미 | 서보 피드백·전류 센서 또는 이미지 추정 | Mirobot 이 안 준다 |

  A·B 모두 쥐었는지는 알 수 없으므로 파지 실패는 이미지로 판단. 단위는 우리 min·max 로 정규화하므로 맞출 필요 없고
  형식(2칸 대칭)과 방향(클수록 열림)만 맞춤
- 닫기 `S` 값: 위치 명령이라 한 번이면 가므로 반복 횟수·유지 시간은 문제가 아님. `S60` 은 완전히 닫힌 값이
  아니므로 파지 시험 후 큐브 폭에 맞춰 정함
- 좌표계 원점 정렬(오프셋을 어떻게 구할 것인가): 미정
- 종횡비 16:9 에서 1:1 로(크롭 / 왜곡 / 레터박스): 미정
- 쿼터니언 순서 `wxyz` 확인 (라이브러리에 따라 `xyzw`): Mirobot RxRyRz 는 extrinsic XYZ (9/13).
  scipy 라면 `Rotation.from_euler("xyz", [rx, ry, rz], degrees=True)`(소문자 = extrinsic), `as_quat()` 은 `xyzw`.
  라이브러리 규칙이며 실측은 아님. LIBERO 프레임 정렬을 더 곱할지는 3-7
- 손목 카메라를 어떻게 붙일 것인가 (하드웨어 + `camera_bridge.py` 확장): 미정
- 타임스탬프 정렬 방식(최근접 이웃 / 보간): 보간 가능 (9/13, 1-3). `?` 는 `t_send`·`t_recv` 둘 다 기록
- 목표 수집 주파수: 로봇 상태 상한 ≈25Hz(정지)·≈20Hz(이동)·≈14Hz(70ms 포함) (9/13). 계획서 30Hz 는 불가.
  카메라 30fps 와 로봇 상태를 다른 주파수로 받고 타임스탬프로 정렬할지 정해야 함
- 학습 스텝(격자) 주기: 로봇 보고는 불규칙해도 되지만 학습·제어 스텝은 일정해야 함. 액션이 스텝당
  델타라 Δx=5mm 가 100ms 면 50mm/s, 70ms 면 71mm/s 가 됨. 원본 타임스탬프 + 보간으로 격자를 만들면 주기는
  나중에 바꿀 수 있음. 위 상한은 맞출 값이 아닌 예산 (10Hz 격자면 스텝당 2~3 샘플)
- closed-loop 지연: 서버 경유 = 네트워크 왕복(미측정, `운영기준.md:59`) + 브리지(지금 `__STATUS__` +1.0s)
  + 로봇(40/70ms). 수집은 노트북에서 기록하므로 롤아웃에만 걸림. 청크로 흡수하려면 노트북 쪽 청크 실행기가
  필요하고 청크가 길수록 open-loop 구간이 길어짐. 청크 길이가 문서마다 다름: 계획서 `:83` 50스텝 vs
  1-1·`W2_진행사항.md:133` 16스텝. 네트워크 왕복은 서버에서 `__PING__` 100회로 로봇 없이 잼(브리지가 시리얼 없이 응답)

액션 표현 (의견 ③)

- Cartesian 7차원으로 감 (잠정). joint 7차원은 실물에서 특이점·J5 범위 문제가 드러나면 되살릴 대비책 (3-4, 3-6).
  9/13 홈 근처 직선 x+60·z−60 에서 튐 없음, J5 범위 안. 돌아갈 근거는 아직 없음.
  남은 위험: 작업 반경 끝(앞으로 뻗을수록 관절 민감도 증가), Z 보고 오프셋 되먹임
- 자세(`Δrx Δry Δrz`)를 데모에 넣을 것인가: 넣음 (9/14 미팅). 어떤 동작에서 자세가 바뀌게 할지는 미정
- 계획서 §6 과 `운영기준.md` §7 도 `Cartesian 7차원 / joint 7차원` 으로 정정함(`f62e905`, 9/15 에 이름을 EE 에서 Cartesian 으로). 계획서 `:391` 에 남아 있던
  "잠정 권고: EE 4차원" 도 9/13 에 지움. Cartesian 4차원은 사전학습 헤드를 깨뜨리고 작업 공간을 좁혀 후보에서 뺌.
  실물 확인 후 확정되면 `운영기준.md` §7 에 기록

시뮬 코드 (의견 ②)

- `replay_with_mujoco.py` 복구가 과제인가, 상태 정리가 과제인가: 미팅에서 확인


<a name="doc-checklist--코드-변경이-필요한-것"></a>

#### 코드 변경이 필요한 것

수집을 시작하려면 손봐야 하는 것. 시점은 W3~

| 파일 | 무엇 | 왜 |
|---|---|---|
| `serial_bridge.py:180-182` | `RxRyRz` 파싱 (3개 → 6개) | proprio `eef_quat` 4칸의 재료. 로봇은 6개를 준다 (9/13) |
| `serial_bridge.py:108,143` | 그리퍼 — `Pump PWM` 파싱 | `gripper` 가 늘 `None`. 로봇은 마지막 `M4 S` 값을 준다 (9/13) |
| `serial_bridge.py:184-186` | `joint` 7개를 `[J4,J5,J6,D,J1,J2,J3]` 로 읽어 `[J1..J6]` + `D` 로 재배열 | 지금은 섞인 순서로 담긴다. 소비하는 코드는 아직 없지만 수집이 그대로 쓰면 `joint_states` 가 틀린다 (9/13) |
| `serial_bridge.py:116` | 상태 줄을 받으면 바로 반환 | 지금 1.0s 를 다 기다려 ≤1Hz. 로봇은 ≈25Hz (9/13) |
| `serial_bridge.py` | 타임스탬프 (`t_send`·`t_recv`) | 카메라와 동기화 (1-3) |
| 수집 코드 전반 | 간격은 `time.perf_counter()` | Windows `monotonic()` 은 15.6ms 해상도 (1-3) |
| (신규) 수집·실행 코드 | 다음 `G0` 은 **직전 명령 좌표 + Δ** 로 만든다 | 보고 Z 가 명령보다 ≈0.28mm 낮아, 보고값을 되먹이면 명령마다 내려간다. 16스텝이면 ≈4.5mm (9/13) |
| (신규) 노트북 청크 실행기 | 서버에서 청크를 받아 스텝 주기로 로컬 실행 | `replay_network.py` 는 스텝마다 서버 왕복. 명령은 큐로 쌓이므로(관절 모드, 9/13) 실행보다 빨리 보내면 지연이 누적된다 |
| `camera_bridge.py:78~82` | 생 numpy 배열 경로 | 지금은 JPEG 만 내보낸다 |
| `camera_bridge.py` | BGR → RGB, 256×256 | `cvtColor` 가 없다 |
| `camera_bridge.py` | 손목 카메라 | 카메라 하나만 연다 |
| (신규) | HDF5 **수집** 스크립트 | 읽는 코드만 있고 쓰는 코드가 없다 |

- 지금 proprio 9칸 중 3칸(`eef_pos`)만 채워짐. 앞의 두 항목이 나머지 6칸
- 설계 결정 하나: 카메라(8890)와 로봇(8765)이 별도 채널. 수집 단계에서는
  타임스탬프로 사후 정렬하면 되지만, closed-loop 에서는 소스에서 묶는 편이
  정확함. 지금 프로토콜은 텍스트 한 줄 기반이라 이미지를 실을 수 없음.
  정책이 생긴 뒤(W8~) 결정


<a name="doc-checklist--실물에서-확인할-것"></a>

#### 실물에서 확인할 것

로봇을 연결해야 답이 나오는 항목. 여기 답에 따라 위 결정이 달라짐

- 측정 환경: 2026-09-13, 로봇 노트북 COM4 (CH340), `python -m tools.probe_mirobot --port COM4`
- 원자료 `data/probe/*.jsonl` 은 gitignore 대상이라 아래 발췌가 커밋에 남는 근거. 발췌의 좌표는 그 명령 시점 값

`?` 응답 형식

```
호밍 전  <Idle,Angle(ABCDXYZ):120.000,21.000,119.997,0.000,-29.990,0.000,30.000,Cartesian coordinate(XYZ RxRyRz):169.318,-75.051,181.996,10.211,-126.358,52.839,Pump PWM:0,Valve PWM:0,Motion_MODE:0>
홈       <Idle,Angle(ABCDXYZ):0.000,0.000,0.000,0.000,0.000,0.000,0.000,Cartesian coordinate(XYZ RxRyRz):198.670,0.000,230.720,0.000,0.000,0.000,Pump PWM:0,Valve PWM:0,Motion_MODE:1>
```

| 필드 | 값 개수 | 의미 (9/13) | 현재 파서 (`serial_bridge.py`) |
|---|---|---|---|
| `Angle(ABCDXYZ)` | 7 | `[J4, J5, J6, D, J1, J2, J3]` — 아래 "관절 순서" | 7개 그대로 `joint` (`:184-186`) |
| `Cartesian coordinate(XYZ RxRyRz)` | 6 | 플랜지 위치 mm + 자세 (extrinsic XYZ) | 앞 3개만 `mpos` (`:180-182`) |
| `Pump PWM` | 1 | 마지막 `M4 S` 값 (그리퍼 명령) | 버림 |
| `Valve PWM` | 1 | 그리퍼 조작 중 변화 없음 | 버림 |
| `Motion_MODE` | 1 | `1` = Cartesian(`M20`), `0` = 관절(`M21`) | 버림 |

- `?` 한 번에 상태 줄 1줄, 뒤에 `ok` 없음
  - 9/17 에는 한 번에 2줄 온 적이 있고, 늦게 온 줄이 다음 명령 응답에 잘린 채 섞임. [W3 작업 목록](../W3/README.md#doc-checklist) 8절
- 홈 = 관절 전부 `0`, `(198.67, 0, 230.72)`, RxRyRz `(0,0,0)`. 그리퍼가 아래를 향한 자세(눈)가 자세각 0.
  홈 XYZ 가 공개 링크 길이 합과 맞음(X `29.69+168.98`, Z `127+108+20−24.29`). 따라서 좌표 기준점은 그리퍼 끝이 아닌 플랜지
- `home` (`$22=1` `$H` `M20` `G90`) 전부 `ok`. `$H` 의 `ok` 는 11.47s 뒤 완료 시점. `M20` 의 `ok` 는 직전 이동이
  끝나길 기다림 (이동 직후 0.22~0.64s, 정지 상태 13.8ms)
- 포트를 열 때 boot 줄이 없었고 이전 호밍 상태가 유지됨. 포트 열기로 리셋되지 않는 것으로 보임 (추정).
  코드의 `time.sleep(2)  # 포트를 열면 보드가 리셋된다` 전제와 다름. 호밍 전 `Motion_MODE:0` 인 이유는 미확인

그리퍼

- [x] `M4 S50` 같은 중간값이 중간 개도를 만드는가, 방향만 바뀌는가
      : 만듦 (눈). 닫힌 상태에서 `M4 S50` 을 보내면 중간에서 멈춤. `S30` 활짝, `S70` 완전히 닫힘. 즉 `S` 는 위치(개도)
      명령. `S` 와 mm 의 대응표는 없음
- [x] 명령을 한 번만 보내면 어디까지 움직이는가 (기계적 스톱까지? 조금만?)
      : 그 `S` 의 개도까지 한 번에 감 (눈). 범위는 40~60 보다 넓음. 코드 기본값 `S40`·`S60` 은 양 끝이 아님
- [x] `?` 응답 원문에 그리퍼 관련 필드가 있는가
      : `Pump PWM` 이 마지막 `M4 S` 값을 보고함. 이름에 gripper 가 든 필드는 없고 `Valve PWM` 은 그대로

      ```
      M4 S40  ok 5ms   Pump PWM 0 → 40    다른 필드 변화 없음 (Angle 7개 포함)
      M4 S60  ok 5ms   Pump PWM 40 → 60
      ```

      명령값이며 개도 실측은 아님. `ok` 는 수신 시점
- [ ] 데모 재생(`replay_serial.py`) 시 파지가 실제로 되는가
      : 다음에 확인. `S60` 이 완전히 닫힌 값이 아니라 확인 필요. 드라이런으로 본 demo_0: step 18~22 에
      `(208.13, −35.70, 103.04)` 로 내려가 step 23 에서 `M4 S60`, step 58 에서 엶 (좌표는 플랜지 기준)

관절 순서

- [x] `Angle(ABCDXYZ)` 의 7번째 값이 무엇인가: Mirobot 은 6축인데 7개를 보고함 (`serial_bridge.py:184`)
      : J3. 라벨이 적힌 그대로 `[J4, J5, J6, D, J1, J2, J3]`. G-code 관절 글자와 같음 (X,Y,Z = J1~J3, A,B,C = J4~J6)

      ```
      joint (M21 관절 모드, 한 축 +5° 후 되돌림)
      X +5 → Angle[4] +5.002 | Y +17.322  X −0.756  Rz +5   198.67·sin5° = 17.31 → 베이스 J1
      Z +5 → Angle[6] +5.000 | Z −14.713  X −1.039  Ry +5   ≈169·sin5°   = 14.7  → 팔꿈치 J3
      A +5 → Angle[0] +5.000 | Y +2.116   Z +0.093  Rx +5   24.29·sin5°  = 2.12  → 손목 회전 J4
      B +5 → Angle[1] +5.000 | X −2.116   Z +0.093  Ry +5   24.29·sin5°  = 2.12  → 손목 꺾임 J5
      C +5 → Angle[2] +5.000 | 위치 불변            Rz +5                         → 공구 축 J6
      다섯 번 모두 복귀 잔차 0
      ```

      - Y(J2) 는 직접 안 돌림. `moving` 89행 내내 `|J2+J3+J5| ≤ 0.012°` (J2·J3 는 ±17.8° 변화). top-down 을
        유지하려고 손목이 팔 기울기를 상쇄하는 관계라 간접 확인. 코드 순서(앞이 J1)로 읽으면 성립하지 않음.
        9/17: 기울인 자세에서 `J2+J3+J5 = Ry` 가 0.001° 이내로 성립. J2 부호 규약도 J3·J5 와 같음 ([W3 작업 목록](../W3/README.md#doc-checklist) 8절)
      - D 는 팔 관절이 아님. 모든 상태 줄에서 `0.000`. 외부 축(레일·컨베이어) 자리로 추정
      - 홈에서 부호: J1+ 이면 Y+·Rz+, J3+ 이면 팔뚝 내려감·Ry+, J4+ 이면 Rx+, J5+ 이면 플랜지 뒤로·Ry+, J6+ 이면 Rz+
      - 그리퍼 조작 중 Angle 7개는 불변. 7번째가 그리퍼라는 초기 가설은 반증됨

타이밍

- [x] `__STATUS__` 왕복 시간 실측 (100회 반복), 수집 주파수 상한
      : ≈25Hz (`timing 100`, 홈 정지, 시리얼 `?` 직접. 브리지·TCP 미포함)

      ```
      응답 100/100 | min 39.4 / median 39.9 / p95 68.5 / max 72.3 ms
      35-45ms 94회 | 65-75ms 6회 — 느린 응답 13, 27, 42, 56, 71, 85번째 (14~15회마다, ≈0.6s 주기)
      ```

      - 느린 쪽이 주기적이라 펌웨어 내부 주기 작업으로 보임 (추정). 전송만 ≈15ms(175B @115200, 계산), 나머지 ≈25ms 가 보드
      - 이동 중에는 median ≈50ms (≈20Hz), 최대 90ms
      - 지금 브리지는 1.0s 를 다 기다려 ≤1Hz (`serial_bridge.py:116`, 코드)
- [x] 로봇이 이동 중에도 실시간 위치를 보고하는가, 정지 상태만 보고하는가
      : 보고함 (`moving 30`: 홈에서 `G0 X228.67` 후 복귀, `ok` 를 기다리지 않고 `?` 폴링)

      ```
        t_ms  state      X       Z      J5      J2      J3
          65  Idle   198.67  230.72   0.000   0.000   0.000
         106  Run    198.69  230.74   0.000   0.009  -0.016
         582  Run    211.42  231.68   0.591   6.894  -7.484   ← Z 최대 +0.96mm
         657  Run    213.94  231.66   0.705   8.268  -8.969   ← 느린 응답 (간격 75ms)
        1196  Idle   228.67  230.44   1.398  16.426 -17.828
      ok +66ms (복귀 +57ms) | ? 89회, 무응답 0 | 중간 X 19종
      ```

      - `G0` 의 `ok` 는 수신 시점. ≤66ms, 이동은 ≈0.1s 시작 ~ ≈1.15s 끝. 30mm 를 가감속 후 등속 ≈49mm/s
      - `G0` 경로는 Cartesian 직선이 아님 (Z +0.96mm). 관절 보간인지 추적 오차인지는 미확인 (`G1` 비교 안 함).
        RxRyRz 는 내내 0
      - 느린 응답은 받은 시각보다 이전 위치로 보임 (추정). 등속 구간 보간 잔차가 느린 응답 3건에서
        23.2 / 19.9 / 11.6ms (보통 응답 median ≈0, 흔들림 −19~+12ms). 49mm/s 에서 20ms ≈ 1mm
- [ ] 이동 중 새 `G0` 를 보내면 쌓이는가(큐), 덮어쓰는가, 무시하는가
      : 관절 모드 상대 이동은 큐. Cartesian 절대 `G0` 은 미확인 (프로브 명령 필요). `send` 여러 줄을 한 번에
      붙여 넣은 기록:

      ```
      t=0.000 M21 | 0.011 G91 | 0.017 G0 B10 | 0.024 G0 C10 | ≈0.18 ? → Run, J5 0.489°, J6 0.000
      t=1.634 G0 C-10 | 1.647 G0 B-10 | 1.655 G90 | 1.661 M20 | 이후 ? → Idle, 출발점과 동일
      ```

      - 7ms 뒤 들어온 C10 이 B10 을 덮어쓰지 않고 기다림. 무시(J6 −10 에 남음)도 중단(J5 어긋남)도 아님
      - 실행보다 빨리 보내면 밀려서 지연이 쌓임. 버퍼 크기, 가득 찼을 때 `ok` 가 늦어지는지는 미확인

좌표

- [x] `Cartesian coordinate(XYZ RxRyRz)` 응답에 실제로 6개 값이 오는가
      : 옴 (위 원문). 파서가 앞 3개만 담으므로 `serial_bridge.py:180` 파싱만 고치면 EE 자세 확보
- [x] RxRyRz 의 오일러 규약
      : extrinsic XYZ, `R = Rz(rz)·Ry(ry)·Rx(rx)` (`euler`: 관절 모드에서 J5 +10°, 정지, J6 +10°, 정지 후 기록)

      ```
      tilt  J5 +10          RxRyRz (0.000, 10.007, 0.000)   ΔX −4.216 ΔZ +0.370 (24.29mm 반경과 일치)
      spin  J5 +10, J6 +10  RxRyRz (1.755, 9.853, 10.151)   위치 불변
      물리 회전 Ry(10)·Rz(10)(공구 축) 의 기대값  extrinsic (1.754, 9.847, 10.151) 행렬 오차 0.0002
                                              intrinsic (0.000, 10.000, 10.000) 행렬 오차 0.0443
      ```

      J6 이 월드 z 로 돈다고 가정하면 intrinsic 이 크기는 맞지만 Rx 부호가 반대(−1.754). 보고값을 설명하는 조합은 extrinsic 하나
- [ ] 쿼터니언 `x=1` 이 실제 자세인가 순서 버그인가 (3-2 참조)
      : Mirobot 쪽은 정해짐 (extrinsic XYZ, top-down 홈 = 항등). 우리 demo 의 `x=1`(x축 180°) 과 기준 프레임이
      다르므로 변환에 프레임 회전이 더 필요할 수 있음. LIBERO(robosuite) 프레임에서 `x=1` 이 top-down 인지는 3-7
- [x] 계획서 지정 W2 절차: 직선 궤적을 EE 좌표로 명령하며 관절각 로깅.
      튀는 구간이 있으면 관절각으로 전환 (`계획서:391`)
      : 튀는 구간 없음 (눈으로도 없음). `line x 60 5`, `line z -60 5`: 홈 근처 Y=0, 5mm × 12스텝, 스텝마다 정지 후 기록

      ```
      x +60 (X 198.67→258.67, Z≈230.2)  스텝당 max|Δ관절| 2.70 → 5.20° (J3) 점점 증가   끝 J2 36.10  J3 −43.02  J5 +6.91
      z −60 (Z 230.18→170.18, X 198.67)  스텝당 max|Δ관절| 1.68 ~ 1.95° 일정          끝 J2  2.00  J3  18.61  J5 −20.60
      에러 0 | |J2+J3+J5| ≤ 0.010°, RxRyRz = (0,0,0), J1·J4·J6 = 0 | 경고 기준 10°/스텝
      ```

      - 앞으로 뻗을수록 같은 5mm 에 관절이 더 돎. 작업 반경 끝(계획서 315mm)에서는 커질 수 있음. X 258.67 너머는 안 봄
      - 스텝 사이 경로는 `G0` 이라 직선이 아님. 이 시험은 정지점의 IK 만 확인함
- [x] top-down 자세가 J5 범위(-180°~+40°) 안인지 (`계획서` §5 "파지 자세"), 홈 근처 x+60·z−60 구간 한정
      - 9/14 이후: task 에 자세 변화가 들어가므로(`../meetings/2026-09-14.md`) top-down 한정인 이 결과로는
        부족함. 기울인 자세로 재측정 필요. 9/17 홈에서 `B ±15°` 측정, [W3 작업 목록](../W3/README.md#doc-checklist) 8절
      : 범위 안. 홈(J5 0°)과 `line` 두 경로에서 top-down 유지 중 J5 −20.60° ~ +6.91°, `+40°` 까지 33° 여유.
      앞으로 뻗으면 J5 가 +, 내려가면 − 로 감. 테이블 높이에서 집는 동작은 상한에서 멀어짐 (추세로 본 추정).
      상한에 가까워지는 앞·위 쪽과 범위 값 자체(계획서 값, 펌웨어에서 안 읽음)는 미확인
- 보고 Z 가 명령보다 ≈0.28mm 낮음 (체크 항목 외 발견)
      : `line z` 13스텝 오차 −0.26 ~ −0.30mm, `line x` 도 같음. X 오차 ≤0.01mm. 프로브가 보고 좌표를 다음 명령의
      시작점으로 쓰자 Z 가 `230.72 → 230.449 → 230.178 → 229.894` 로 명령마다 내려감. 실제로 낮게 가는지 보고만
      낮은지는 외부 측정을 안 해서 모름. 보고값에 Δ 를 더해 명령하면 누적됨 (코드 변경 표 참고).
      9/17: 같은 `Z230.72` 를 되풀이해 보내면 230.439 ~ 230.449 에 서고 쌓이지 않음. 누적은 보고값을 출발점으로 쓸 때만 발생

---


<a name="doc-checklist--5-덮고-답해보기"></a>

### 5. 덮고 답해보기

1. 롤아웃 하나가 남기는 것은 무엇인가? 우리는 무엇을 남겨야 하나?

   LIBERO
   - 롤아웃 하나 = HDF5 파일 하나. 성공 여부는 파일명에 들어감
   - 평가 롤아웃은 `primary_images`·`wrist_images` (T,256,256,3) uint8, `proprio` (T,9),
     `actions` (T,7) 에 `success`·`task_description` attribute 가 붙음
   - 데이터셋 생성 쪽은 훨씬 넓음: `joint_states`·`ee_states`·`gripper_states`·`rewards`·`dones`.
     `joint_states` 는 저장하되 정책에는 안 줌. `initial_state` 는 초기 배치를 재현하는 입력

   우리
   - 기준 둘: ① 정책 입력으로 변환할 수 있어야 하고 ② 미결(액션 표현·크롭·
     주파수)을 나중에 바꿀 수 있어야 함. 그래서 정책 입력보다 넓게 남김
   - 원본 해상도 이미지 2, `ee_pose`, `joint_states`, `joint_commands`, `gripper_state`,
     `actions`, 스트림별 `timestamps`, 지시문, 성공, 에피소드 메타. `proprio` 는 파생값이라
     저장하지 않음
   - LIBERO 대비 추가 넷: 타임스탬프, 명령/실측 분리, 원본 해상도, 물체 배치·색.
     넷 다 시뮬에는 불필요하고 실물에는 필요하며, 빠지면 재수집 외에 복구할 수 없음

2. 우리 시뮬 코드는 지금 어떤 상태인가?

   - 전부 open-loop 재생. 카메라, 정책, 로봇을 잇는 closed-loop 경로가 없음
   - 경로는 A(노트북 직접 시리얼, 진단용)와 B(서버에서 TCP 브리지를 거쳐 시리얼, 운영용)이고
     둘 다 `common/gcode.py` 를 씀. Cosmos Policy 를 붙일 때는 B
   - `replay_demo0`·`replay_serial`·`replay_network` 는 동작. `replay_hdf5` 는 데이터가 없을 뿐이며,
     변환해 넣으면 G-code 가 같음
   - `replay_with_mujoco`(716줄 디지털 트윈)는 미동작. `artifacts/mirobot/`(패키지·MuJoCo
     XML·렌더·데모)이 통째로 없고 업스트림에도 없음. 서버 확인이 먼저
   - 그 밖에 없는 것: HDF5 수집(쓰기) 코드, 노트북에서 서버로 데이터 전송 절차, 손목 카메라
   - W2 는 상태 정리까지이고, 본문까지 읽은 파일은 둘뿐

3. 왜 joint 대신 Cartesian 7차원인가? Cartesian 4차원은 왜 뺐나?

   - FK/IK 는 역연산이고 둘 다 쓰임. 실제 질문은 정책 출력의 공간
   - Cartesian 7차원을 고른 이유는 사전학습. 데모 150개로는 밑바닥 학습이 불가능해
     `Cosmos-Policy-LIBERO` 를 파인튜닝하는데, 그 헤드가 Cartesian 델타 7차원임.
     proprio 9차원도 전부 end-effector 값이라 입출력이 같은 공간
   - joint 를 고르면 ① 헤드 재학습(Panda 7관절 ≠ Mirobot 6축) ② 입출력 공간 불일치를
     동시에 떠안음. 즉 Cosmos Policy 라는 전제가 Cartesian 을 강제함
   - joint 는 대비책. 특이점·J5 범위·IK 해 불안정이 드러나면 재검토

   Cartesian 4차원(xyz + 그리퍼, 자세 고정)을 뺀 이유
   1. 출력 차원을 바꾸면 헤드를 새로 만들어야 하므로, Cartesian 을 고른 이유가 사라짐
   2. "차원 절반이라 유리" 는 밑바닥 학습의 논리. 자세를 안 쓸 거면 7차원을 유지하고
      회전 델타 0 인 데모를 학습시키면 됨
   3. 6축에 자세를 강제하면 IK 해가 줄어 작업 공간이 좁아짐. J5 위험은 차원 축소 대신 클램핑으로 대응

   자세를 넣을지는 액션 차원이 아닌 수집 스크립트 문제이고 비용이 같음. 9/14 미팅에서 넣기로 함


---


<a name="doc-checklist--6-다음-미팅에-가져갈-질문"></a>

### 6. 다음 미팅에 가져갈 질문

- [x] "시뮬 코드 확인" 이 `replay_with_mujoco.py` 복구를 뜻하는지, 상태 정리인지
- [x] "수집 규격 선행 조사" 라는 해석이 맞는지
- [x] 계획서의 액션 표현을 `EE 4차원` 에서 `EE 7차원` 으로 정정한 것 공유.
      4차원은 사전학습 헤드를 깨뜨리고 자세 고정이 작업 공간을 좁힘
      - 위 셋은 9/14 미팅에서 질문했고, 답은 이번 주 의견으로 이어짐 (`../meetings/2026-09-14.md`).
        용어는 `Cartesian 7차원` 으로 바꿈
- [ ] 수집 주파수: 계획서 `:299` 의 "관절각 30Hz 캡처" 는 `?` 폴링 상한(≈25Hz, 주기적 70ms 포함 ≈14Hz)을 넘음 (9/13 실측).
      카메라 30fps 와 로봇 상태를 다른 주파수로 받고 타임스탬프로 정렬하는 것으로 바꿔도 되는지
      - 9/14 "timestep 은 아직 고려하지 않아도 된다" 에 따라 보류
- [ ] 청크 길이: 계획서 `:83` 50스텝(25 실행) vs `W2_진행사항.md:133` 16스텝. 어느 쪽 기준으로 네트워크 지연 예산을 잡나
      - 지연 예산은 timing 문제라 9/14 timestep 보류에 포함된 것으로 해석
- [ ] 그리퍼 proprio: `S` 가 위치 명령으로 확인됨(9/13). 이진(A) / 명령 개도(B) / 실측 센서(C) 중 무엇으로 갈지 (4절 표)
- [ ] W2 미완: 네트워크 왕복(`운영기준.md:59`) 미측정. 서버에서 `__PING__` 으로 잴 수 있음
- [ ] 

---


<a name="doc-checklist--관련-문서"></a>

### 관련 문서

- [W2_진행사항.md](#doc-w2-%EC%A7%84%ED%96%89%EC%82%AC%ED%95%AD): 관측/액션 구조, 우리 스키마와의 대응
- [../meetings/2026-09-07.md](../meetings/2026-09-07.md): 원래 의견
- [../plan/UROP_프로젝트_계획.md](../plan/UROP_%ED%94%84%EB%A1%9C%EC%A0%9D%ED%8A%B8_%EA%B3%84%ED%9A%8D.md) §6: 수집 규격, 액션 표현 미결
- [../plan/운영기준.md](../plan/%EC%9A%B4%EC%98%81%EA%B8%B0%EC%A4%80.md) §7: 결정해야 할 항목
- [../VENDORED.md](../VENDORED.md): cosmos-policy clone

---

<a name="doc-w2-진행사항"></a>

## LIBERO 입출력 규약

- 확인일: 2026-09-15, 기준 코드: `cosmos-policy@18a2acc`
- LIBERO 가 주고받고 남기는 것, 우리 스키마(`common/schema.py`)와의 대응. 우리 Mirobot 스키마는 LIBERO 규약을 이식한 것
- 변환 방법: [CHECKLIST.md](#doc-checklist)
- 경로는 모두 `cosmos-policy/cosmos_policy/experiments/robot/libero/` 아래.
  `cosmos-policy` 는 별도 clone 필요 (약 20MB, `../VENDORED.md` 참조)
- 실물 운영 시 루프에는 LIBERO 도 MuJoCo 도 없고 Cosmos Policy 만 돎. LIBERO 에서 가져오는 것은 규약이며, 정책이 그 규약으로 학습됐으므로 우리도 지킴

---


<a name="doc-w2-진행사항--1-정책-입력--관측"></a>

### 1. 정책 입력: 관측

`prepare_observation()` (`run_libero_eval.py:324`) 이 만듦. 키는 3개뿐

| 키 | 형태 | dtype | 원본 obs 키 |
|---|---|---|---|
| `primary_image` | (256, 256, 3) | uint8 | `agentview_image` — 3인칭 고정 |
| `wrist_image` | (256, 256, 3) | uint8 | `robot0_eye_in_hand_image` — 손목 1인칭 |
| `proprio` | (9,) | float64 | 아래 3개를 `np.concatenate` |


<a name="doc-w2-진행사항--proprio-9차원--우리-state-와-구성이-같다-쿼터니언-순서는-아래-주의"></a>

#### proprio 9차원: 우리 STATE 와 구성이 같음 (쿼터니언 순서는 아래 주의)

```python
# LIBERO   run_libero_eval.py:334        매 스텝 조립된다. 시뮬이 9차원을 주는 것이 아니다
np.concatenate((obs["robot0_gripper_qpos"],  # 2
                obs["robot0_eef_pos"],       # 3  meter, MuJoCo world frame
                obs["robot0_eef_quat"]))     # 4  norm=1. 순서는 (x,y,z,w) 로 보인다 — 아래 주의

# 우리     common/schema.py
[gripper_left_qpos, gripper_right_qpos,           # 2
 eef_pos_x, eef_pos_y, eef_pos_z,                 # 3
 eef_quat_w, eef_quat_x, eef_quat_y, eef_quat_z]  # 4
```

주의: 쿼터니언 순서가 우리와 다를 수 있음 (2026-09-15 발견, robosuite 소스로는 미확인)
- 이전에는 LIBERO 도 `(w,x,y,z)` 라고 적었음. 그런데 `regenerate_libero_dataset.py:237` 이
  `robot0_eef_quat` 를 `quat2axisangle` 에 넣고, 이 함수는 `(x,y,z,w)` 를 받음(`libero_utils.py:294`)
- 그러면 LIBERO 는 `xyzw`, 우리(`schema.py`, MuJoCo 방식)는 `wxyz`. 아래 샘플 `[5]≈1` 도 `xyzw` 로
  읽으면 x축 180°(top-down)가 되어 우리 demo_0 의 `x=1` 과 같은 자세

`sample_libero_10_observation.pkl` 실측값:

```
gripper  [0]  0.038723   [1] -0.038722          ← 부호만 반대인 대칭
eef_pos  [2] -0.046149   [3] -0.003568   [4] 0.702046
eef_quat [5]  0.999637   [6] -0.000455   [7] -0.026944   [8] -0.000121
```


<a name="doc-w2-진행사항--전처리를-하지-않는다"></a>

#### 전처리 없음

- `get_libero_image()` (`libero_utils.py:45`) 는 `obs` 에서 꺼내 그대로 반환하고
  `flip_images=True` 일 때만 `np.flipud` 를 적용. docstring 의 "preprocesses it" 과
  `prepare_observation(obs, resize_size, ...)` 의 `resize_size` 인자는 둘 다 동작하지
  않음. 리사이즈 코드를 떼어낸 잔재
- 해상도가 둘: 시뮬 렌더링 256(`env_img_res`, `:246`), 정책 입력 224
  (`MODEL_IMAGE_SIZES["cosmos"]`, `robot_utils.py:41`). 256에서 224로 축소는 정책 내부에서
  함. `:246` 주석: *"not policy input resolution"*
- 따라서 원본 크기 uint8 을 그대로 넘기면 됨
- `flip_images` 는 평가 시 `True` (`PolicyEvalConfig.flip_images`, `:201`).
  함수 시그니처의 `False`(`:324`)는 쓰이지 않음. 호출부가 `cfg.flip_images` 를
  넘김(`:408`). 즉 상하 반전된 이미지로 학습·평가됨


<a name="doc-w2-진행사항--정규화는-minmax-다"></a>

#### 정규화는 min·max

- 로드 `load_dataset_stats()` (`cosmos_utils.py:233`), 호출 `:824`
- 적용 `cosmos_utils.py:637-645`(액션 역정규화), `:664-675`(proprio 정규화)
- 스위치 `run_libero_eval.py:936`

```python
rescaled = 2 * ((arr - curr_min) / (curr_max - curr_min)) - 1          # :670  proprio
actions  = 0.5 * (actions + 1) * (actions_max - actions_min) + actions_min  # :645  액션
```

- mean·std 나 분위수는 쓰지 않음. 키는 `actions_min/max`, `proprio_min/max`
- 모델은 `[-1, +1]` 공간에서만 동작. 실제 단위 환산은 전적으로
  `libero_dataset_statistics.json` 에 의존

---


<a name="doc-w2-진행사항--2-정책-출력--액션"></a>

### 2. 정책 출력: 액션

```python
[Δx, Δy, Δz, Δrx, Δry, Δrz, gripper]       # libero_utils.py:42 의 dummy = [0,0,0,0,0,0,-1]
```

- 절대 좌표가 아닌 델타
- 관절 제어가 아님. Panda 는 7관절인데 액션이 6+1. 관절 제어였다면
  7+1=8 이 나왔을 것. 관절 변환은 robosuite 컨트롤러(OSC 계열)가 내부에서 함
- 그리퍼는 부호로 판정. `common/gcode.py:43` 이 `action[6] < 0` 이면 열기
- 액션 외에 미래 이미지 1~2장과 value 도 출력. 미래 이미지는
  `generated_images` 에서 특정 인덱스만 뽑은 것(`cosmos_utils.py:758`)이며 16장이 아님.
  용도는 계획 선택(value 최대, `:578-592`)과 사후 영상뿐이고, 실행 중 실제와 비교하는
  코드는 없음
- Failure Detection 재료가 될 수 있음. 예측 미래와 실제 프레임이 둘 다 저장되므로
  비교하면 계획대로 가고 있지 않음을 잡을 수 있음. 단 개수가 달라(청크당 1 대 매 스텝)
  시간축 정렬이 필요


<a name="doc-w2-진행사항--fk--ik-판단에-관한-메모"></a>

#### FK / IK 판단에 관한 메모

- 우리 쪽도 같은 계열. `common/gcode.py` 의 `state_to_gcode()` 가 EEF 좌표를
  `G0 X.. Y.. Z..` 로 내보내고 Mirobot 펌웨어가 IK 를 풂
- 쟁점은 Cartesian space 를 유지할지, joint space 로 내려갈지. `../plan/운영기준.md` §7 참조

---


<a name="doc-w2-진행사항--3-시간-구조"></a>

### 3. 시간 구조

`run_episode()` (`run_libero_eval.py:340-648`) 의 루프

| | 주기 | 근거 |
|---|---|---|
| 이미지 추출·누적 | **매 스텝** | `:408-409` 무조건 실행 |
| 정책 호출 | **16스텝에 한 번** | `:419` 큐가 빌 때만. `num_open_loop_steps=16` (`:216`) |
| 액션 실행 | 매 스텝 | `:598` 큐에서 popleft |

- 처음 `NUM_STEPS_WAIT = 10` 스텝은 물체 안정화용 더미 액션이고 누적되지 않음
  (`:402-405`, `continue`). 실물에는 없는 구간
- 16스텝 동안은 open-loop. 어긋나도 보정하지 않고 다음 청크에서 실제 관측으로
  리셋됨. 오차가 청크를 넘어 누적되지는 않지만 청크 안에서는 최대 16스텝치를
  감수함

---


<a name="doc-w2-진행사항--4-무엇이-남는가"></a>

### 4. 무엇이 남는가

저장 코드가 두 종류

| | `run_libero_eval.py` | `regenerate_libero_dataset.py` |
|---|---|---|
| 언제 | 학습된 **정책을 평가**할 때 | **데이터셋을 만들** 때 |
| 입력 | 정책 | 사람이 수집한 원본 demo |
| 우리와의 관계 | 정책이 생긴 뒤 | **지금 우리가 하려는 일** |


<a name="doc-w2-진행사항--a-평가-롤아웃"></a>

#### (a) 평가 롤아웃

출력 경로가 둘

| | MP4 영상 | HDF5 데이터 |
|---|---|---|
| 함수 | `save_rollout_video()` (`libero_utils.py:61`) | `_save_episode_data()` (`:750`) |
| 조건 | 항상 | **`data_collection=True` 일 때만** |
| 위치 | `./rollouts/<날짜>/` | `<local_log_dir>/rollout_data/` |
| 용도 | 사람이 눈으로 확인 | 학습 데이터 |

파일 하나 = 롤아웃 하나. 파일명에 성공 여부가 들어가 열지 않고 가를 수 있음

```
episode_data--suite=<>--<날짜시각>--task=<id>--ep=<n>--success=<T/F>--<note>.hdf5
```

| `collected_data` 키 | shape | 저장 형태 |
|---|---|---|
| `primary_images` | (T, 256, 256, 3) uint8 | dataset |
| `wrist_images` | (T, 256, 256, 3) uint8 | dataset |
| `proprio` | (T, 9) float64 | dataset |
| `actions` | (T, 7) | dataset |
| `success` | bool | **attribute** (`:768`) |
| `task_description` | str | **attribute** (`:770`) |
| `future_primary_images` | (T', ...) | 조건부 (`:628-634`) |
| `future_wrist_images` | (T', ...) | 조건부 (`:636-642`) |

이미지 판정은 키 이름 대신 모양으로 함 (`:759`):

```python
is_image = v.ndim == 4 and v.shape[-1] == 3 and v.dtype == np.uint8
```

- `jpeg_compress=True` 면 키가 `<이름>_jpeg`, shape 이 `(T,)` 가변길이 바이트열이 됨.
  손실 압축(품질 95)이라 원본 픽셀값이 보존되지 않음
- 성공·실패를 모두 저장: *"captures ALL episodes regardless of success/failure"*


<a name="doc-w2-진행사항--b-데이터셋-생성--우리가-흉내낼-쪽"></a>

#### (b) 데이터셋 생성: 우리가 따라 할 쪽

`regenerate_libero_dataset.py:309-335` 이 남기는 필드 (12개+):

```
obs_grp:  gripper_states, joint_states, ee_states, ee_pos, ee_ori,
          agentview_rgb, eye_in_hand_rgb   (+ _jpeg 압축본)
ep_grp:   actions, states, robot_states, rewards, dones
```

- 정책 입력(3개)보다 훨씬 넓음. 특히 `joint_states`(`obs["robot0_joint_pos"]`, `:232`)
  는 저장하되 정책에는 주지 않음. 관절각을 의도적으로 입력에서 뺀 설계이며,
  `../plan/운영기준.md` §7 의 근거가 됨

- [ ] 이 파일(21KB)을 제대로 읽을 것. 지금은 grep 수준
- [ ] `states` / `robot_states` 가 각각 무엇인지

---


<a name="doc-w2-진행사항--5-metainfo--저장이-아니라-입력이다"></a>

### 5. metainfo: 시작할 때 읽는 입력

```python
{
  "put_both_the_alphabet_soup_and_the_tomato_sauce_in_the_basket": {
      "demo_0":  {"success": True,  "initial_state": [...]},
      "demo_3":  {"success": False, "initial_state": [...]},
  },
  ...   # 태스크 10개
}
```

- 롤아웃이 시작할 때 읽는 기존 데이터셋의 라벨. 롤아웃이 만들어내는 값은 아님
- `load_initial_states()` (`:308-321`) 에서 `env.set_init_state()` (`:361`) 로 전달.
  목적은 같은 초기 배치를 재현해 공정하게 비교하는 것
- 실패한 demo 도 라벨이 붙어 있음. Failure Detection 쪽 재료
- 시드가 고정 초기 상태를 써도 물체 위치에 영향을 준다는 주석이 `libero_utils.py:36`
  에 있음. 재현성이 완전하지 않음
- `success` 가 두 종류. metainfo 의 것은 사람이 수집한 demo 의 성공 여부,
  HDF5 attribute 의 것은 이번 롤아웃의 성공 여부

---


<a name="doc-w2-진행사항--관련-문서"></a>

### 관련 문서

- [CHECKLIST.md](#doc-checklist): 이 주 작업 목록, Mirobot 변환 명세
- [../plan/운영기준.md](../plan/%EC%9A%B4%EC%98%81%EA%B8%B0%EC%A4%80.md) §7: 액션 표현 결정
