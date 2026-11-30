# 카메라 두 대 자동 녹화: `T<번호>_<색>` 데이터셋

2026-11-10부터 D405 두 대(손목 + 외부 고정)와 Mirobot을 한 노트북(`<로봇 노트북>`)에 연결해 자동으로 찍는다.
프로그램이 녹화 직전 손목 사진으로 블록을 재고, 사람이 W10에서 누르던 것과 같은 키를 대신 누른다. 사람은 블록을 놓고, 측정 결과를 보고 `Enter`만 누른다. 좌표는 입력하지 않는다.

이 문서만 보고 수집할 수 있게 [Mirobot_data/README.md](../README.md)의 필요한 내용을 모두 옮겨 적었다. 카메라 한 대 수집(`L<번호>`, W10·W11 초반)은 README를 본다.
자동 녹화의 설계·결정·시험 기록은 [docs/W11/README.md#doc-auto-collect](../../docs/W11/README.md#doc-auto-collect).

모든 명령은 노트북 PowerShell의 `C:\mirobot-vla`에서 실행한다.

## 장치

| 장치 | 시리얼·포트 | 역할 | 색 보정 프로필 |
| --- | --- | --- | --- |
| D405 손목(팔뚝 장착) | `262422272124` | 학습 영상(eye-in-hand), 녹화 시작 전 블록 측정 | `docs/W9/data/calibration/classic_mini.json` |
| D405 외부 고정 | `262422270733` | 로봇·매트 전체가 보이는 3인칭 영상 | `docs/W9/data/calibration/classic_mini_270733.json` |
| Mirobot | `COM6` (CH340, 11/10 확인) | 로봇 | |

- 두 카메라와 로봇은 한 프로그램, 한 시계(`perf_counter_ns`)로 기록한다. 그래서 세 기록을 같은 0.05초 칸에 맞출 수 있다. 카메라를 다른 노트북에 꽂으면 이렇게 맞출 수 없다.
- 두 카메라 설정은 같다: 640×480, 30 fps 요청, 노출 33 ms·게인 16·WB 5200·감마 340·채도 56·대비 45로 고정. 노출이 33 ms라 실제 저장은 둘 다 초당 15장이다. 해상도가 요청과 다르면 녹화를 시작하지 않는다. 확인용 MP4 두 개도 같은 fps로 만든다.
- 해상도를 바꾸지 않는다. 색 보정 프로필과 자동 블록 측정이 640×480에 맞춰져 있고, W10·L31 이후 녹화도 모두 640×480이다. 학습 입력은 가운데 정사각형을 256×256으로 줄인 것이라 더 높여도 학습 영상은 같다.
- 카메라 둘 다 USB 3(`usb_type_descriptor` 3.2)이어야 한다.
- 로봇 COM 번호는 USB를 꽂는 자리에 따라 바뀔 수 있다. 아래 1번에서 `robot_serial_ports`의 `device`를 보고 명령의 `--port`를 바꾼다.

## 폴더 규칙

```text
Mirobot_data/W11/
  multicamera_dataset.md      이 문서 (W11 에서 git 에 올라가는 것은 .md 뿐)
  L31_red/ ...                카메라 한 대 자동 수집 (README)
  T1_red/                     카메라 두 대: 시행 T1 에서 빨강을 집은 녹화
  T1_green/
  T1_blue/
  T2_red/
  ...
  renumber_history.jsonl      번호를 당긴 기록 (5번)
Mirobot_data/trash/W11/       쓰지 않기로 한 녹화 (git 제외, 노트북에만)
```

- `T<번호>`: 시행(trial) 하나 = 블록 세 개를 놓은 장면 하나. `L<번호>`(배치)와 같은 뜻이지만, 두 카메라 녹화는 `T1`부터 따로 센다. 번호는 다시 쓰지 않는다(지운 경우는 5번).
- 색: 그 녹화에서 실제로 집은 블록(`--color`). 같은 시행의 세 녹화(`T1_red`, `T1_green`, `T1_blue`)는 같은 배치다.
- 폴더 이름은 프로그램이 정한다 (`--trial-root`). `--out`으로 이름을 적지 않는다.
- 정확한 녹화 시각은 각 폴더 `metadata.json`의 `recorded_at`(노트북 현지 시각)에 남는다.
- 평가에 쓸 배치는 여기 녹화에 쓰지 않은 것으로 따로 정한다.

### 녹화 폴더 하나의 구조

```text
T1_red/
  wrist_camera/               손목 D405 (262422272124) — 이 카메라 파일은 모두 여기
    rgb/00000000.png ...      원본 프레임 (색 보정 전) — 학습 데이터의 원천
    frames.jsonl              프레임마다 받은 시각 t_s, 카메라 프레임 번호
    camera.json               이 카메라의 시리얼·역할·내부 파라미터·고정한 카메라 설정
    color_profile.json        이 카메라의 색 보정 프로필
    wrist_camera.mp4          확인용 영상 (색 보정 적용, 학습에 쓰지 않음)
    auto_layout.png           녹화 직전 블록을 잰 손목 사진 (원본)
  external_camera/            외부 고정 D405 (262422270733) — 이 카메라 파일은 모두 여기
    rgb/  frames.jsonl  camera.json  color_profile.json
    external_camera.mp4
  metadata.json               녹화 전체: 시계 기준 clock_ns, 색, 집게 설정, cameras(카메라별 폴더·시리얼·영상)
  robot.jsonl                 로봇 상태·명령·녹화 시작/끝·자동 측정(auto_measure)·계획(auto_plan)·내려놓기(auto_place)
  capture_result.json         녹화 종료 이유 (정상·시간 초과·실패)
  layout.json                 배치 번호·자동 측정 좌표·집기 성공 여부 (아래 "layout.json")
  reference.jsonl, source.gcode 좌표 변환 기준
  aligned.npz, alignment_report.json   0.05초 정렬 결과 (정렬 뒤 추가, 두 카메라 공통)
```

- 카메라 하나에서 나온 파일은 그 카메라 폴더에, 녹화 전체에 해당하는 파일(로봇 기록, 배치, 정렬 결과, 설정)만 맨 위에 둔다.
- 두 `frames.jsonl`의 `t_s`는 같은 시계(`metadata.json`의 `clock_ns`부터 잰 초)라 바로 비교할 수 있다. `robot.jsonl`의 `t_s`도 같은 시계다.
- 두 카메라의 PNG 번호는 각자 0부터 센다. 같은 번호가 같은 순간은 아니다. 맞출 때는 번호가 아니라 `t_s`를 쓴다 (`aligned.npz`가 그 대응표).
- `metadata.json` 맨 위의 `serial`·`intrinsics`·`locked_camera_options`는 손목 카메라 값이다 (카메라 한 대 녹화와 같은 자리). 외부 카메라 값은 `external_camera/camera.json`에 있다.
- 녹화 설정(D405 위치, 640×480·30 fps 요청, 색 보정 프로필, 집게 S40/S60·1.0초)을 바꾸면 그 전 녹화와 섞어 학습할 수 없다.

## 수집 방법

### 1. 장치 확인

D405 두 대와 Mirobot USB를 노트북에 연결하고, RealSense Viewer와 다른 녹화·로봇 조작 프로그램은 닫는다.

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.devices --robot-port COM6
```

`realsense_cameras`에 `262422272124`와 `262422270733`이 둘 다 있고(`usb_type_descriptor` 3.x), `robot_found`가 `true`여야 한다.

외부 카메라 화면 확인(저장 안 함, 로봇 안 움직임, `q`로 종료):

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.live --serial 262422270733 --color-profile docs/W9/data/calibration/classic_mini_270733.json
```

로봇 전체와 매트의 블록 놓는 범위가 화면에 들어오는지 본다. 외부 카메라 위치·각도는 수집 기간 동안 바꾸지 않는다. 확인한 뒤 창을 닫는다 (녹화와 같은 카메라를 동시에 열 수 없다).

### 2. 호밍: 기계를 처음 켰을 때 반드시

Mirobot 전원을 켠 뒤에는 녹화 전에 반드시 한 번 호밍한다. 관절 위치를 끝 스위치로 다시 맞추는 과정이다. 녹화 명령은 호밍하지 않고 초기 자세로만 움직이므로, 호밍을 건너뛰면 위치가 틀어진 채로 녹화된다.
전원을 켠 직후 로봇은 `Alarm` 상태라 호밍 전에는 녹화 명령이 `No Idle status from the robot`으로 멈춘다.

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.home_robot --port COM6
```

- 팔이 크게 움직이므로 주변을 비운다. 녹화 프로그램이 켜져 있을 때는 실행하지 않는다 (같은 포트).
- 마지막에 `Homed; at the initial pose`가 나오면 끝. 팔은 녹화 시작 자세(X 198.67, Y 0, Z 230.72)에 멈춘다.
- 다시 호밍할 때: 어딘가 부딪혔을 때, 로봇이 Alarm 상태가 됐을 때, 시작 화면이 평소와 다르게 틀어져 보일 때.

### 3. 블록 배치 (시행마다)

1. 블록 세 개를 반듯하게(회전 없이) 놓는다. 시작 자세의 손목 화면에 셋 다 보여야 하고, 시행마다 위치를 바꾼다. 색마다 왼쪽·가운데·오른쪽, 가까운 쪽·먼 쪽을 고르게 돌린다 (색을 자리로 외우는 지름길을 막기 위해).
2. 좌표를 재거나 적거나 입력하지 않는다. 프로그램이 녹화마다 시작 자세의 손목 사진으로 잰다. 대신 아래를 지킨다.
   - 블록은 매트 세로 18–27 cm, 가로 −10~+14 cm 안에 둔다. 자동 측정과 경로 식을 W10에서 확인한 범위다. 밖이면 경고가 나온다
   - 먼 쪽 양 끝은 팔이 닿지 않는다: 세로 26이면 가로 −10~+11, 세로 25면 −12~+13까지만 된다. 자동 경로는 맨 위 높이(Z 230.72)에서 먼저 옆으로 가는데, 그 높이에서는 베이스 축에서 수평 277 mm 넘게 못 간다(11/10 실측 [docs/W11/README.md#doc-reach-limit](../../docs/W11/README.md#doc-reach-limit), T9 초록 (13, 26)에서 팔이 멈췄다). 넘으면 측정 단계에서 `beyond the 277 mm` 오류로 실행을 막는다
   - 블록이 10° 넘게 돌아가 있으면 경고가 나온다. 자동 경로는 손목을 돌리지 않는다
   - 케이블이나 블록과 같은 색 물건을 손목 카메라 시야에 두지 않는다. 시야 아래쪽 케이블이 초록으로 잡혀 측정이 멈춘 적이 있다
   - 외부 카메라 시야에서 블록이 로봇 팔이나 케이블에 가려지지 않게 놓는다
   - 손목 카메라 장착이나 매트 위치를 바꾸면 자동 측정이 오류 없이 틀린다. 바꿨으면 녹화 전에 알린다 (`common/block_layout.py` 다시 맞춤)
3. 같은 시행 세 색을 다 찍은 뒤 블록을 다음 시행 배치로 옮긴다.

매트 좌표 읽는 법(측정 출력과 `layout.json`을 볼 때):

- 가로: 매트 아래쪽 눈금. 0 = 로봇 정면 중심선, + = 로봇 기준 왼쪽
- 세로: 매트 왼쪽 눈금. 로봇 베이스 중심에서 앞으로의 거리. 먼 쪽 경계선이 30

### 4. 자동 녹화 (빨강 → 초록 → 파랑)

색마다 아래 명령을 그대로 쓴다. 폴더 이름(`T<번호>_<색>`)은 프로그램이 정하므로 시행이 바뀌어도 명령을 고치지 않는다.
색 이름은 명령 안 세 곳(`--color`, `pickup-<색>-s2.jsonl`, `pickup-<색>-s2-e5.gcode`)이 같아야 하므로, 다른 색 명령을 고쳐 쓰지 말고 그 색의 명령을 복사한다.

red:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --teleop --auto --start-on-motion --color red --seed 2 --reference docs/W6/poses/pickup-red-s2.jsonl --mapping-gcode trajectories/2026_10_11-w6-pickup-red-s2-e5.gcode --color-profile docs/W9/data/calibration/classic_mini.json --external-serial 262422270733 --external-color-profile docs/W9/data/calibration/classic_mini_270733.json --initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0 --port COM6 --serial 262422272124 --execute --trial-root Mirobot_data/W11
```

green:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --teleop --auto --start-on-motion --color green --seed 2 --reference docs/W6/poses/pickup-green-s2.jsonl --mapping-gcode trajectories/2026_10_11-w6-pickup-green-s2-e5.gcode --color-profile docs/W9/data/calibration/classic_mini.json --external-serial 262422270733 --external-color-profile docs/W9/data/calibration/classic_mini_270733.json --initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0 --port COM6 --serial 262422272124 --execute --trial-root Mirobot_data/W11
```

blue:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --teleop --auto --start-on-motion --color blue --seed 2 --reference docs/W6/poses/pickup-blue-s2.jsonl --mapping-gcode trajectories/2026_10_11-w6-pickup-blue-s2-e5.gcode --color-profile docs/W9/data/calibration/classic_mini.json --external-serial 262422270733 --external-color-profile docs/W9/data/calibration/classic_mini_270733.json --initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0 --port COM6 --serial 262422272124 --execute --trial-root Mirobot_data/W11
```

옵션 뜻:

| 옵션 | 뜻 |
| --- | --- |
| `--teleop --auto` | 사람 조작 스크립트(`robot/inverse_kinematics.py`)를 그대로 쓰고, 키만 프로그램이 누른다 |
| `--start-on-motion` | F8 대신 로봇이 처음 움직이는 순간 녹화 시작 (아래 "녹화 시작·끝 조건") |
| `--serial 262422272124` | 손목 카메라. 블록 측정과 `metadata.json` 맨 위 값은 이 카메라 |
| `--external-serial 262422270733` | 외부 카메라를 같이 녹화. 이게 있으면 카메라별 폴더(`wrist_camera/`, `external_camera/`)로 저장 |
| `--color-profile`, `--external-color-profile` | 카메라별 색 보정. 카메라 설정(노출·화이트밸런스 등)을 이 값으로 고정하고 폴더에 복사. 원본 PNG는 보정하지 않는다 |
| `--initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0` | 집게 열림 S40, 닫힘 S60, 움직이는 시간 1초 (W10과 같음) |
| `--port COM6` | 이 노트북의 로봇 포트 |
| `--execute` | 실제로 움직이고 녹화한다. 빼면 경로만 출력 (아래) |
| `--trial-root Mirobot_data/W11` | 다음 빈 `T<번호>_<색>` 폴더를 만들어 녹화 (5번) |

`--execute`를 빼면 경로만 출력한다. 로봇에는 위치를 묻는 `?`만 보내고 움직이지 않으며, 폴더도 만들지 않는다. 이번에 쓸 폴더 이름(`trial: --execute would record ...T2_red`)과 측정 좌표·경로를 보여 준다. 새 시행에서 측정이 맞는지 먼저 볼 때 쓴다.
`--preview`(미리보기 창)는 붙이지 않는다. 켜면 카메라 저장이 초당 6–7장으로 떨어져 정렬 기준을 못 맞출 때가 있다 ([AUTO_COLLECT.md](../../docs/W11/README.md#doc-auto-collect) 7-4). 미리보기는 손목 카메라만 보여 준다.

진행 순서 (명령 하나 = 녹화 하나, 30–40초):

1. 두 카메라를 켜고 설정을 고정한다(몇 초). 터미널에 `trial: T1_red (new trial T1)`처럼 이번 폴더가 나온다.
   같은 시행의 다른 색이면 `T1 already has red; the blocks must be placed as in T1`이 나온다. 블록이 그 시행 배치 그대로인지 본다.
2. 로봇이 초기 자세로 가고 집게를 연다(S40).
3. 1초 뒤 손목 사진으로 세 블록을 재고, 터미널에 측정 좌표(매트 가로, 세로 cm)와 경로를 출력한 뒤 기다린다.
   출력된 좌표가 실제 블록 자리와 맞는지 보고 터미널에서 입력한다.

   | 입력 | 동작 |
   | --- | --- |
   | `Enter` | 실행 |
   | `r` + `Enter` | 다시 측정 (블록을 고쳐 놓은 뒤) |
   | `q` + `Enter` | 취소: 로봇은 움직이지 않고 끝난다 |

   측정이 실패하면(블록이 안 보임, 같은 색이 둘, 초기 자세가 아님) Enter로 실행할 수 없다. 출력보다 먼저 눌러 둔 Enter는 버린다.
4. 첫 이동 명령 직전에 두 카메라 녹화 시작 → Y 이동 → X 이동 → 아래로(Z 70.72) → 집게 닫기 → 위로. 5 mm씩, W10 사람 시연과 같은 순서·간격이다. 첫 위로 명령 3초 뒤 녹화가 자동으로 끝난다.
5. 녹화 뒤: 같은 자리에서 Z 70.72까지 다시 내려 블록을 매트에 내려놓고 연다 → 1초 뒤 위로 올려 초기 자세 → 저장하고 카메라마다 확인용 MP4를 만든다.
   터미널에 `...wrist_camera.mp4: N frames`와 `...external_camera.mp4: N frames`가 나오고 프롬프트가 돌아오면 끝이다.
   블록은 대개 제자리에 돌아가지만 1 cm쯤 밀릴 수 있다. 다음 녹화가 다시 재므로 그대로 다음 색을 찍어도 된다. 크게 밀렸으면 고쳐 놓는다.

#### 녹화 시작·끝 조건

| | 조건 | 기록 |
| --- | --- | --- |
| 시작 | 초기 자세에서 블록을 재고 `Enter`를 누른 뒤, 로봇에 첫 이동 명령(G0)을 보내기 직전. 두 카메라가 모두 첫 프레임을 저장한 뒤에 그 명령을 보낸다. 집게 열기(M4 S40)와 위치 묻기(`?`)는 움직임으로 치지 않는다 | `robot.jsonl` `capture_start` (`trigger: "motion"`, 첫 명령 `cmd`) |
| 끝 (정상) | 집게를 닫은(M4 S60) 뒤 첫 위로(Z+) 명령부터 3초. 카메라 한 대 녹화와 똑같다 | `capture_end` `status: "normal"` |
| 끝 (시간 초과) | 닫은 뒤 15초 안에 위로 명령이 없음 / 녹화 시작 뒤 120초 | `status: "timeout"` |
| 끝 (실패) | 닫은 뒤 다시 엶, 로봇 Alarm·오류, `Esc` | `status: "task_failed"` / `"abnormal"` |

- 두 카메라는 같은 스위치 하나로 켜지고 꺼진다. 한 카메라만 녹화되는 경우는 없다. 한 카메라라도 프레임을 못 받으면 녹화 전체가 오류로 멈춘다.
- 사람이 키보드로 조작할 때(`--auto` 없이 `--teleop --start-on-motion`)도 같은 규칙이다. 첫 `w/a/s/d/↑/↓`에서 녹화가 시작되고, F8은 누르지 않아도 된다.

#### 키

| 키 | 동작 |
| --- | --- |
| `Esc` (어느 창에서든) | 정지: 다음 칸을 보내지 않는다. 이미 보낸 5 mm 한 칸은 끝까지 간다. 그 녹화는 실패로 남는다 |
| `F10` | 지금 녹화(두 카메라 모두)를 지우고 초기 자세로. 터미널에서 다시 물은 뒤 같은 폴더에서 처음부터 찍는다. 초기 자세로 돌아가는 이동은 녹화를 시작시키지 않는다 |
| `Ctrl+C` (터미널) | 프로그램 중단 |

주의:

- 자동 녹화 중에는 `Esc`·`F10` 말고 다른 키는 로봇으로 가지 않는다.
- 처음 보는 배치·처음 시험 때는 비상시 로봇 전원을 끌 수 있게 옆에 있는다.
- 녹화 중에는 같은 노트북에서 무거운 작업(정렬, 영상 변환, 파일 복사 등)을 돌리지 않는다. 두 카메라 저장이 느려질 수 있다.
- 취소(`q`)나 측정 실패로 끝나면 녹화 없는 폴더가 남는다. `trash/W11/`로 옮긴다 (5번). 그래서 새 시행은 `--execute` 없이 경로만 먼저 출력해 보면 좋다.
- 터미널에 `UnicodeEncodeError: 'cp949' codec ...`가 나오면 그 창에서 `$env:PYTHONIOENCODING='utf-8'`을 한 번 실행하고 다시 한다.

### 5. 잘못 찍은 녹화와 번호 자동 맞춤

이미 저장된 녹화가 잘못됐으면(집기 실패, 정렬 검사 미통과 등) 지우지 말고 그 폴더를 `Mirobot_data/trash/W11/`로 옮긴다. `trash`에 이미 같은 이름이 있으면 옮길 때 뒤에 `_old2`처럼 붙인다. `_1`·`_2` 같은 새 이름으로 다시 찍지 않는다.
`T<번호>_<색>` 폴더가 빠지면 번호는 프로그램이 알아서 맞춘다.

| 옮긴(지운) 것 | 다음 녹화 때 일어나는 일 |
| --- | --- |
| 한 시행의 한 색만 (예: `T2_red`) | 같은 색을 다시 찍으면 빈 번호를 채워 `T2_red`로 저장한다. 블록을 T2 배치 그대로 다시 놓고 찍는다 (`T2 already has green, blue` 안내가 나온다) |
| 한 시행의 세 색 모두 (예: `T2_*`) | 녹화 시작 전에 뒤 번호를 하나씩 당긴다: `T3_*` → `T2_*`, `T4_*` → `T3_*` … 터미널에 `renumber: T3_red -> T2_red`가 나온다 |

- 당길 때 옮겨진 폴더의 `layout.json` `layout_id`도 새 번호로 고친다. 옮긴 내역은 `Mirobot_data/W11/renumber_history.jsonl`에 남는다.
- 녹화 없이 번호만 맞추려면:

  ```powershell
  docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture_storage Mirobot_data/W11
  ```

- `T<번호>_<색>` 꼴이 아닌 폴더(`L31_red`, `T1_red_old` 등)는 건드리지 않는다.
- 탐색기·영상 플레이어·터미널이 그 폴더를 열고 있으면 이름을 바꿀 수 없어 `Cannot rename ...`으로 멈춘다. 닫고 다시 실행한다.
- OASYS로 이미 보낸 시행의 번호가 바뀌면 서버 쪽 이름과 달라진다. 보낸 뒤에는 시행 전체를 옮기지 말고, 한 색만 다시 찍는다 (번호가 그대로 유지된다).

### 6. 녹화 뒤 기록과 정렬

`layout.json`은 녹화할 때 자동으로 생긴다 (측정 좌표, `real_success: null`). 시행마다 세 녹화의 영상을 보고 색별 집기 성공 여부를 정해 `real_success`를 `true`/`false`로 채운다.
영상은 `wrist_camera/wrist_camera.mp4`와 `external_camera/external_camera.mp4` 두 개이고, 성공 여부는 외부 카메라 영상으로 보는 것이 쉽다. 학습에는 성공한 녹화만 쓴다 (D9).

정렬은 0.05초 단위, 70 ms 기준이다 (카메라 실제 저장이 초당 15장이라 기본 40 ms로는 실패한다). 녹화를 다 찍은 뒤에 돌린다. 두 카메라 폴더를 알아서 찾는다.

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.prepare Mirobot_data/W11/T1_red --max-frame-ms 70
```

- 정렬 칸은 로봇·손목·외부 세 기록이 모두 있는 구간으로 정한다. 두 카메라 모두 칸마다 가장 가까운 프레임이 70 ms 안에 있어야 통과한다.
- `aligned.npz`: `frame_indices`(손목, 예전과 같은 이름)와 `external_frame_indices`·`external_frame_error_s`(외부), 로봇 위치·자세·집게
- `alignment_report.json`: 손목 항목은 예전과 같은 이름이고, 외부는 `external_max_frame_error_ms`, `external_repeated_frames`, `external_skipped_camera_frame_numbers`. `input_sha256`에 `wrist_camera/frames.jsonl`, `external_camera/frames.jsonl`과 두 색 보정 파일이 들어간다
- 정렬 뒤에 `metadata.json` 등 입력 파일을 고치면 다시 정렬한다 (해시가 달라져 내보내기가 거부한다). `layout.json`의 `real_success`를 채우는 것은 상관없다

확인용 영상이 지워졌을 때 다시 만들기 (각 카메라 폴더에 같은 fps로 만든다. 이미 있으면 멈춘다):

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.preview Mirobot_data/W11/T1_red
```

### 7. 서버로 전송

git에 올리지 않고 OASYS로 직접 보낸다. 시행 하나(세 색)를 찍고 정렬한 뒤 보낸다. 하위 폴더(`wrist_camera/`, `external_camera/`)까지 통째로 간다.

```powershell
docs/W9/.venv/Scripts/python.exe tools/send_to_oasys.py Mirobot_data/W11/T1_red Mirobot_data/W11/T1_green Mirobot_data/W11/T1_blue
```

- OASYS `~/UROP/` 아래 같은 경로(`Mirobot_data/W11/T1_red` …)로 간다. 노트북의 `~/.ssh/config` `OASYS` 설정과 키를 쓴다
- 보낸 뒤 서버에서 파일마다 SHA-256을 비교해 `sent and verified`를 출력한다. 하나라도 다르면 오류로 멈춘다
- 서버에 이미 있는 폴더는 건너뛴다. 성공 여부(`real_success`)를 적은 뒤처럼 고쳐서 다시 보낼 때만 `--overwrite`
- 왜: 저장소 LFS가 이미 GitHub 한도(10 GiB)를 넘었다. 두 카메라 녹화는 하나에 약 160 MB(PNG 카메라마다 약 78 MB)다. `.gitignore`가 `Mirobot_data/W11/` 안에서 `.md` 문서만 git에 남긴다

## `layout.json`

녹화할 때 프로그램이 쓴다. 좌표는 그 녹화 시작 직전 손목 사진으로 잰 값이다.
좌표계는 서버 좌표계(`paper_top_border_zero_Xup_Yleft_cm`: 먼 쪽 경계선과 0 중심선의 교점이 원점, +X 로봇에서 멀어지는 쪽, +Y 로봇 기준 왼쪽)이고, 변환은 X = 세로 − 30, Y = 가로, 로봇 베이스 중심은 (−30, 0)이다. 매트 눈금으로 읽은 값은 `blocks_mat_cm`에 (가로, 세로)로 남는다.

```json
{
  "layout_id": "T1", "target": "red", "unit": "cm",
  "blocks": {"red": [-10.2, -2.8], "green": [-8.4, -11.0], "blue": [-11.0, 5.0]},
  "blocks_mat_cm": {"red": [-2.8, 19.8], "green": [-11.0, 21.6], "blue": [5.0, 19.0]},
  "yaw_mod_90_deg": {"red": 1.2, "green": 0.8, "blue": 0.5},
  "photo": "wrist_camera/rgb/00000000.png", "measured_photo": "wrist_camera/auto_layout.png",
  "estimated": true, "source": "auto_wrist_camera_initial_pose",
  "coordinate_frame": {"id": "paper_top_border_zero_Xup_Yleft_cm", "robot_base_center_cm": [-30, 0]},
  "real_success": null, "measured_at": "2026-11-10T19:12:03+09:00",
  "auto_measurement": {"paper_xy_cm": "...", "fit_rms_px": "...", "errors": {}, "estimation": "..."},
  "auto_plan": {"target_mm": [193.67, -30.0, 70.72], "segments": [["d", 6, "start"], ["s", 1, "y_to_x"], ["down", 32, "to_down"], ["right", 1, "down_to_close"]], "...": "..."}
}
```

위 숫자는 형식 예시다(T1 측정값 기준, 일부 생략).

- 같은 시행 세 녹화는 `layout_id`가 같고 `target`·`real_success`가 다르다. 블록을 집었다 내려놓으면 조금 밀릴 수 있어서 세 녹화의 `blocks`가 조금씩 다를 수 있다.
- `source: "auto_wrist_camera_initial_pose"`, `estimated: true` = 사람이 잰 값이 아니라 프로그램 측정값이라는 뜻.
- `yaw_mod_90_deg`는 잰 기울기(0 또는 90에 가까우면 반듯함).
- `real_success`는 영상을 본 뒤 채운다 (6번).

## 학습 데이터로 쓸 때

- 11/11 서버에서 두 카메라 내보내기를 넣었다. `build_real_dataset.py --views two_view` 를 주면 `agentview_rgb` = 외부 카메라(색 보정 → ROI 400, x 140–540 · y 40–440 → 256×256), `eye_in_hand_rgb` = 손목(가운데 480×480 → 256×256). 정렬 대응표 `external_frame_indices` 를 쓴다. 옵션을 빼면 예전처럼 손목 전용(외부 자리에 손목 영상 복사)이다. 절차·결과: [../../docs/W11/README.md#doc-hdf5-convert](../../docs/W11/README.md#doc-hdf5-convert)
- 외부 카메라 화면에서 블록은 원본 약 16×19 px, ROI 400 으로 줄이면 약 10×12 px 다 (11/11 측정, 처음 어림한 15–20 px 보다 크다). 자르기 비교: [../../docs/W11/README.md#doc-external-crop](../../docs/W11/README.md#doc-external-crop)

## 문제가 생기면

| 증상 | 조치 |
| --- | --- |
| `Expected one D405, found 0` / `External D405 ... not connected` | 그 카메라 USB가 빠졌다. 다시 꽂고 1번 장치 확인. 팔이 움직이며 케이블이 당겨지지 않게 정리 |
| `robot_found: false` | 로봇 USB·전원 확인. COM 번호가 바뀌었으면 명령의 `--port` 변경 |
| `No Idle status from the robot` / 녹화가 초기 자세에서 안 움직임 | 로봇이 Alarm(전원 켠 직후 등)이다. 2번 호밍 |
| 시작 화면이 평소와 다름 | 부딪혀 위치가 밀렸을 수 있다. 2번 호밍 후 다시 녹화 |
| `--external-serial needs --serial ...` | 두 대일 때는 `--serial 262422272124`(손목)를 꼭 쓴다. 두 시리얼이 같으면 안 된다 |
| `Colour profile ... differs from D405 ...` | 프로필과 카메라가 바뀌었다. 손목=`classic_mini.json`, 외부=`classic_mini_270733.json` |
| `... delivers WxH, not 640x480` | 카메라가 요청한 해상도를 못 냈다. USB 3 포트인지 확인 |
| `external D405 did not save a frame after recording started` | 외부 카메라가 프레임을 못 보냈다. USB 3 포트인지 보고, 카메라 리셋([Calibrite ColorChecker Classic Mini로 D405 색 보정하기](../../docs/W9/README.md#doc-colorchecker-mini) 부록 B) 후 다시 |
| `블록 측정 실패 … expected one block, found 2` | 같은 색으로 보이는 것이 손목 시야에 더 있다 (케이블 등). 치운 뒤 `r` |
| `블록 측정 실패 … found 0` | 블록이 가려졌거나 시야 밖. 고쳐 놓은 뒤 `r` |
| `robot not at calibrated initial pose` | 팔이 초기 자세가 아니다. `q`로 끝내고 2번 호밍 |
| `... beyond the 277 mm the arm reaches at that height` | 블록이 먼 쪽 끝이라 팔이 닿지 않는다. 로봇 쪽이나 가운데 쪽으로 옮긴 뒤 `r` (3번) |
| 녹화 중 팔이 옆으로 가다 멈추고 프로그램이 끝남 (로봇은 Idle) | 로봇이 닿지 않는 위치 명령을 거부했다. 2번 호밍으로 초기 자세에 돌린 뒤, 블록을 안쪽으로 옮겨 다시 찍는다. 그 녹화 폴더는 `trash/W11/`로 |
| 측정 출력 뒤 아무 키도 안 먹는다 | 입력은 명령을 실행한 터미널에서만 받는다. 터미널을 클릭한 뒤 `Enter` |
| `Cannot rename T3_red -> T2_red` | 그 폴더를 연 창을 닫고 다시 실행 |
| `UnicodeEncodeError: 'cp949'` | `$env:PYTHONIOENCODING='utf-8'` 실행 후 다시 |
| 정렬에서 `Camera frame too far from grid` | 한 카메라 저장이 느렸다. `--preview`나 무거운 작업을 같이 돌리지 않았는지 확인하고, 그 녹화를 `trash/W11/`로 옮긴 뒤 다시 찍는다 |

## 코드

| 파일 | 바뀐 점 (11/10) |
| --- | --- |
| `docs/W9/d405/capture.py` | `--external-serial`, `--external-color-profile`, `--start-on-motion`, `--trial-root`. 카메라마다 스레드 하나, 녹화 스위치는 하나. 두 카메라 해상도 검사, MP4 같은 fps |
| `docs/W9/d405/teleop.py` | `start_on_motion`: 초기 자세 뒤 첫 이동 명령 직전에 녹화 시작. 끝 조건은 그대로 |
| `docs/W9/d405/auto_pick.py` | 맨 위 높이 수평 277 mm 도달 검사(`TOP_REACH_MM`). `start_on_motion`이면 F8을 누르지 않는다. `T<번호>`도 `layout_id`로 읽는다. 두 카메라면 `auto_layout.png`를 `wrist_camera/`에 |
| `docs/W9/d405/capture_storage.py` | `wrist_dir`/`external_dir`, `T<번호>` 예약·빈 번호 채우기·당기기(`python -m docs.W9.d405.capture_storage <폴더>`) |
| `docs/W9/d405/prepare.py` | 두 카메라를 같은 칸에 정렬 |
| `docs/W9/d405/preview.py` | 카메라 폴더마다 MP4, 두 카메라 같은 fps |
| `docs/W9/d405/export_real_hdf5.py`, `export_hdf5.py`, `tools/inventory_recordings.py` | 카메라별 폴더 읽기 (`T<번호>` 이름도) |
| `docs/W9/d405/test_multicamera.py` | 번호 규칙, 폴더 찾기, 움직임으로 시작·RESET (가짜 로봇) |

시험 (11/10): 단위 시험 66개 통과(하드웨어 없음, 3개 건너뜀). 실제 D405 두 대 + 가짜 로봇으로 자동 녹화 전체를 돌려 폴더 구조, MP4 두 개, 두 카메라 정렬(최대 오차 손목 39 ms, 외부 35 ms)을 확인했다.

실물 첫 녹화 `T1_red` (11/10): 호밍 뒤 자동 녹화. 첫 이동 명령 직전 시작(`trigger: motion`), 첫 올리기 3.02초 뒤 정상 종료, 녹화 12.3초.
두 카메라 각 185장(640×480, 초당 15장, 빠진 프레임 0), 정렬 244칸(최대 오차 손목 41 ms, 외부 30 ms). 마지막 프레임에서 빨강 블록을 들고 있다.
처음에는 MP4·`auto_layout.png`를 맨 위에 저장했다가 같은 날 카메라 폴더 안으로 옮기기로 바꿨고, `T1_red`도 옮긴 뒤 다시 정렬했다. MP4는 두 카메라 같은 fps(15.01)로 다시 만들었다.

## 녹화 현황: T1–T10 프레임 수 (2026-11-10)

카메라별 `frames.jsonl` 줄 수 (`rgb/` PNG 장수와 모두 같음). 손목 / 외부.

| 시행 | 빨강 | 초록 | 파랑 | 시행 합계 |
| --- | --- | --- | --- | --- |
| T1 | 235 / 234 | 212 / 211 | 212 / 212 | 659 / 657 |
| T2 | 176 / 176 | 210 / 210 | 233 / 233 | 619 / 619 |
| T3 | 187 / 187 | 254 / 254 | 223 / 223 | 664 / 664 |
| T4 | 247 / 246 | 221 / 221 | 204 / 204 | 672 / 671 |
| T5 | 203 / 202 | 233 / 234 | 202 / 201 | 638 / 637 |
| T6 | 245 / 245 | 185 / 186 | 202 / 201 | 632 / 632 |
| T7 | 227 / 227 | 209 / 209 | 185 / 185 | 621 / 621 |
| T8 | 197 / 197 | 199 / 199 | 233 / 233 | 629 / 629 |
| T9 | 245 / 244 | 245 / 245 | 197 / 197 | 687 / 686 |
| T10 | 239 / 238 | 240 / 239 | 213 / 213 | 692 / 690 |
| 전체 (30개) | | | | 6513 / 6506 |

- 녹화 하나 176–254장 (초당 15장, 약 12–17초). 30개 모두 정상 종료(`complete: true`, `termination_status: normal`).
- 두 카메라 차이는 녹화마다 0–1장이다. 같은 스위치로 켜고 끄지만 프레임을 받는 순간이 카메라마다 조금 달라서 생긴다. 정렬은 번호가 아니라 `t_s`로 맞추므로 문제없다.
- T9 세 녹화는 모두 초록을 (10.9, 23.9)로 옮긴 뒤 찍은 것이다. 처음 놓은 (13, 26)은 팔이 닿지 않아 초록 녹화가 도중에 끝났고, 그 녹화는 남기지 않았다 (위 "블록 배치"의 도달 범위, [docs/W11/README.md#doc-reach-limit](../../docs/W11/README.md#doc-reach-limit)).
- 정렬과 성공 판정은 11/11에 T1–T30 전체를 했다 (아래 "판정·정렬: T1–T30").

## 녹화 현황: T1–T30 블록 위치 (2026-11-10, T11–T30은 11/11)

매트 cm (가로, 세로) = 종이 좌표 (Y, X). 각 색은 그 색 녹화의 자동 측정값(`<시행>_<색>/layout.json`의 `blocks_mat_cm`)을 정수로 반올림했다.
같은 시행 세 녹화의 측정 차이는 최대 1.0 cm(T3)이고, T11–T30은 0.2 cm 이하다. 추가 학습 때 어느 자리가 이미 있고 어느 자리가 비었는지 보는 용도다.
T17 초록, T27 빨강, T28 초록은 미리 정한 좌표보다 세로 5 cm 먼 쪽에 놓였다 (정한 값 (6, 21), (5, 19), (7, 20)). 로봇이 측정값으로 가서 집었으므로 표의 측정값이 실제 위치다.

| 시행 | 빨강 | 초록 | 파랑 |
| --- | --- | --- | --- |
| T1 | (−9, 24) | (3, 26) | (9, 20) |
| T2 | (1, 22) | (−7, 19) | (9, 24) |
| T3 | (4, 20) | (11, 26) | (−6, 25) |
| T4 | (12, 25) | (−7, 23) | (3, 25) |
| T5 | (2, 25) | (12, 19) | (−6, 20) |
| T6 | (10, 26) | (4, 20) | (−3, 24) |
| T7 | (12, 20) | (−7, 21) | (2, 19) |
| T8 | (−5, 20) | (1, 26) | (12, 19) |
| T9 | (−9, 26) | (11, 24) | (−1, 24) |
| T10 | (−9, 25) | (13, 21) | (5, 25) |
| T11 | (−8, 21) | (2, 23) | (13, 23) |
| T12 | (−2, 19) | (8, 25) | (−9, 22) |
| T13 | (7, 25) | (−9, 26) | (−1, 21) |
| T14 | (8, 19) | (−1, 22) | (−9, 25) |
| T15 | (9, 22) | (0, 19) | (−9, 19) |
| T16 | (3, 24) | (−6, 20) | (10, 20) |
| T17 | (−5, 25) | (6, 26) | (−1, 19) |
| T18 | (11, 21) | (−3, 24) | (5, 26) |
| T19 | (−7, 19) | (9, 23) | (1, 22) |
| T20 | (6, 26) | (−2, 19) | (−8, 24) |
| T21 | (0, 23) | (12, 24) | (−6, 19) |
| T22 | (−9, 22) | (5, 25) | (10, 19) |
| T23 | (8, 23) | (−5, 26) | (1, 19) |
| T24 | (−3, 20) | (10, 19) | (4, 25) |
| T25 | (13, 24) | (−8, 23) | (3, 21) |
| T26 | (−6, 23) | (1, 20) | (9, 25) |
| T27 | (5, 24) | (−4, 22) | (11, 23) |
| T28 | (−1, 26) | (7, 25) | (−7, 21) |
| T29 | (10, 23) | (−9, 25) | (2, 24) |
| T30 | (−4, 19) | (4, 26) | (12, 21) |

색별 자리 분포, T1–T30 (오른쪽 = 가로 −3 이하, 가운데 = −2~5, 왼쪽 = 6 이상, 가까운 쪽 = 세로 22 이하):

| 색 | 오른쪽 | 가운데 | 왼쪽 | 가까운 쪽 |
| --- | --- | --- | --- | --- |
| 빨강 | 11 | 8 | 11 | 13 |
| 초록 | 10 | 10 | 10 | 12 |
| 파랑 | 9 | 12 | 9 | 16 |

## 판정·정렬: T1–T30 (2026-11-11)

- 수집 끝: T1–T30 × 세 색 = 녹화 90개.
- `real_success`: 90개 모두 `true` (영상으로 확인, 모두 집기 성공).
- 정렬: 90개 모두 `prepare --max-frame-ms 70` 통과. 25,511칸 (녹화 하나 230–340칸). 최대 프레임 오차 손목 56.5 ms, 외부 47.2 ms. 로봇 기록 최대 간격 124 ms (기준 150 ms).
- `python -m tools.inventory_recordings Mirobot_data/W11`: ready 90개 (색마다 30개). L31–L36은 판정·정렬하지 않아 ready가 아니다.
- 11/11 OASYS로 전송 시작 (7번 `send_to_oasys.py`). 90개 17.65 GB, Wi‑Fi에서 잰 속도 초당 2.8 MB, 약 2시간.
- 서버에서 HDF5를 만들기 전에 서버 저장소를 이 문서가 들어간 커밋 이후로 받는다 (`git pull --ff-only`). 11/11 서버 저장소(`afcd4270`)에는 카메라 폴더(`wrist_camera/`)를 읽는 코드가 없다. 그다음 `cosmos-policy/.venv/bin/python -m tools.build_real_dataset Mirobot_data/W11 --views two_view --out data/hdf5_w11`. `--views two_view` 를 빼면 손목 전용이 나온다. 11/11 서버에서 90개를 손목 + 외부 두 카메라로 만들었다. `data/hdf5_w11/`, 결과는 [../../docs/W11/README.md#doc-hdf5-convert](../../docs/W11/README.md#doc-hdf5-convert) 4절.
