# Mirobot_data — 실물 Mirobot 녹화 원본과 수집 방법

2026-11-04부터 새로 수집하는 실물 녹화를 주차 문서(`docs/W*`)와 분리해 여기에 모은다. 이전 녹화(`docs/W9/data/raw/layoutblue1–10` 등)는 옮기지 않는다.

W10은 사람이 키보드로 조작해 찍었다. **W11(11/10)부터는 자동으로 찍는다** — 프로그램이 첫 손목 사진으로 블록을 재고, 사람이 누르던 것과 같은 키를 대신 누른다 (4번).
자동 수집의 설계·결정·시험 기록은 [docs/W11/AUTO_COLLECT.md](../docs/W11/README.md#doc-auto-collect).
**D405 두 대(손목 + 외부 고정)로 찍을 때(11/10부터, `T<번호>_<색>`)는 [W11/multicamera_dataset.md](W11/multicamera_dataset.md).**

모든 명령은 노트북 PowerShell의 `C:\mirobot-vla`에서 실행한다.

## 폴더 규칙

```text
Mirobot_data/
  W10/                 수집한 주차 — 사람 조작 (L01–L30)
    L01_red/           배치 L01에서 빨강을 집은 녹화
    L01_green/
    L01_blue/
    L02_red/
    ...
  W11/                 자동 수집 (L31부터) — git 제외, OASYS로 직접 보냄 (7번)
    L31_red/           카메라 한 대 (L31–L36)
    ...
    T1_red/            카메라 두 대 — 시행 T1에서 빨강 (T1부터 따로 센다, 4번)
    ...
  trash/               쓰지 않기로 한 녹화 (git 제외)
```

- **주차** — 녹화한 주. 정확한 시각은 각 폴더 `metadata.json`의 `recorded_at`(노트북 현지 시각)에 남는다.
- **배치 번호** — 블록 세 개를 놓은 장면 하나. W10은 `L01`–`L30`, W11은 `L31`부터. 주차가 바뀌어도 번호는 이어서 매기고 다시 쓰지 않는다.
- **색** — 그 녹화에서 실제로 집은 블록(`--color`).
- 평가에 쓸 배치는 여기 녹화에 쓰지 않은 것으로 따로 정한다.
- **`trash/<주차>/`** (`Mirobot_data/trash/`) — 쓰지 않기로 한 녹화를 지우지 않고 옮겨 두는 곳 (노트북에만, git 제외). 11/04 오전 시험 녹화(L01, L02 일부)와, 정렬 기준을 통과하지 못해 다시 찍은 W10 녹화 5개의 처음 녹화,
  11/10 미리보기를 켜고 찍은 자동 수집 시험 녹화(L31 세 색)가 여기 있다.

## 수집 방법

### 1. 장치 확인

D405와 Mirobot USB를 노트북에 연결하고, RealSense Viewer와 다른 로봇 조작 프로그램은 닫는다.

카메라 한 대(손목):

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.devices --robot-port COM6 --camera-serial 262422272124 --check
```

`robot_found`와 `camera_found`가 둘 다 `true`여야 한다.

카메라 두 대(손목 + 외부):

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.devices --robot-port COM6
```

`realsense_cameras`에 `262422272124`(손목)와 `262422270733`(외부)이 둘 다 있고(`usb_type_descriptor` 3.x), `robot_found`가 `true`여야 한다.

로봇 포트는 11/10부터 `COM6`이다 (그 전 W10·L31–L36은 `COM3`). USB를 꽂는 자리에 따라 바뀔 수 있으니, `robot_serial_ports`의 `device`가 다르면 이후 명령의 `--port`를 그 값으로 바꾼다.

### 2. 호밍 — 기계를 처음 켰을 때 반드시

**Mirobot 전원을 켠 뒤에는 녹화 전에 반드시 한 번 호밍한다.** 관절 위치를 끝 스위치로 다시 맞추는 과정이다. 녹화 명령은 호밍하지 않고 초기 자세로만 움직이므로, 호밍을 건너뛰면 위치가 틀어진 채로 녹화된다.

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.home_robot --port COM6
```

- 팔이 크게 움직이므로 주변을 비운다. 녹화 프로그램이 켜져 있을 때는 실행하지 않는다 (같은 포트).
- 마지막에 `Homed; at the initial pose`가 나오면 끝. 팔은 녹화 시작 자세에 멈춘다.
- **다시 호밍할 때:** 어딘가 부딪혔을 때, 로봇이 Alarm 상태가 됐을 때, 시작 화면이 평소와 다르게 틀어져 보일 때.

### 3. 배치 준비 (배치마다)

1. 블록 세 개를 **반듯하게**(회전 없이) 놓는다. 시작 자세의 손목 화면에 셋 다 보여야 하고, 배치마다 위치를 바꾼다. 색마다 왼쪽·가운데·오른쪽, 가까운 쪽·먼 쪽을 고르게 돌린다 (색을 자리로 외우는 지름길을 막기 위해).
2. **자동 수집(W11)에서는 블록 좌표를 재거나 적지 않는다.** 프로그램이 녹화마다 시작 자세의 손목 사진으로 잰다. 대신 아래를 지킨다.
   - 블록은 매트 **세로 18–27 cm, 가로 −10~+14 cm** 안에 둔다 — 자동 측정과 경로 식을 W10에서 확인한 범위다. 밖이면 경고가 나온다
   - 블록이 10° 넘게 돌아가 있으면 경고가 나온다. 자동 경로는 손목을 돌리지 않는다
   - **케이블이나 블록과 같은 색 물건을 손목 카메라 시야에 두지 않는다.** 시야 아래쪽 케이블이 초록으로 잡혀 측정이 멈춘 적이 있다
   - 카메라 장착이나 매트 위치를 바꾸면 자동 측정이 오류 없이 틀린다. 바꿨으면 녹화 전에 알린다 (`common/block_layout.py` 다시 맞춤)
3. W10(사람 조작): **L21부터(11/05) 블록 좌표 측정과 위에서 찍는 사진은 생략했다.** 배치 모습은 각 녹화의 D405 첫 프레임 `rgb/00000000.png`(녹화 시작 순간의 시작 자세 화면)으로 남는다. L01–L08은 좌표·사진, L09–L20은 좌표만 기록되어 있다. L21–L30은 미리 정한 좌표에 블록을 놓았으므로 그 좌표를 계획값으로 적었다.

### 4. 자동 녹화 — W11부터 (빨강 → 초록 → 파랑)

**`--preview`(미리보기 창)는 붙이지 않는다** — 켜면 카메라 저장이 초당 6–7장으로 떨어져 정렬 기준을 못 맞출 때가 있다 (끄면 15장, [AUTO_COLLECT.md](../docs/W11/README.md#doc-auto-collect) 7-4).
색 이름은 명령 안 세 곳(`--color`, `pickup-<색>-s2.jsonl`, `pickup-<색>-s2-e5.gcode`)이 같아야 하므로, 다른 색 명령을 고쳐 쓰지 말고 그 색의 명령을 복사한다.

#### 카메라 두 대 — `T<번호>_<색>` (11/10부터)

손목 카메라와 외부 고정 카메라를 같은 스위치로 함께 녹화한다. **폴더 이름(`T11_red` 등)은 프로그램이 정하므로 시행이 바뀌어도 명령을 고치지 않는다** (`--trial-root`). 녹화는 F8 대신 로봇이 처음 움직이는 순간 시작한다(`--start-on-motion`).
두 카메라 수집 절차 전체(외부 카메라 화면 확인, 번호 자동 맞춤, 시행별 블록 위치)는 [W11/multicamera_dataset.md](W11/multicamera_dataset.md).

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

- 사진·기록은 카메라마다 `wrist_camera/`, `external_camera/` 폴더에 따로 저장되고, 확인용 영상도 `wrist_camera.mp4`, `external_camera.mp4` 두 개가 생긴다. 끝나면 터미널에 두 MP4의 `N frames` 줄이 나온다.
- 한 카메라라도 프레임을 못 받으면 녹화 전체가 오류로 멈춘다. RealSense Viewer나 `live.py`가 외부 카메라를 열고 있으면 안 된다.
- 같은 시행의 다른 색이면 `T11 already has red; the blocks must be placed as in T11`이 나온다 — 블록이 그 시행 배치 그대로인지 본다.

#### 카메라 한 대 — `L<번호>_<색>` (L31–L36)

**배치가 바뀔 때는 맨 끝 `--out Mirobot_data/W11/L31_<색>`에서 `L31`만 그 배치 번호로 바꾼다.** 앞부분은 고치지 않는다. 폴더가 이미 있으면 시작 전에 멈춘다 (L31–L35 세 색, L36 파랑은 이미 있다).

red:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --teleop --auto --color red --seed 2 --reference docs/W6/poses/pickup-red-s2.jsonl --mapping-gcode trajectories/2026_10_11-w6-pickup-red-s2-e5.gcode --color-profile docs/W9/data/calibration/classic_mini.json --initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0 --port COM6 --serial 262422272124 --execute --out Mirobot_data/W11/L31_red
```

green:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --teleop --auto --color green --seed 2 --reference docs/W6/poses/pickup-green-s2.jsonl --mapping-gcode trajectories/2026_10_11-w6-pickup-green-s2-e5.gcode --color-profile docs/W9/data/calibration/classic_mini.json --initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0 --port COM6 --serial 262422272124 --execute --out Mirobot_data/W11/L31_green
```

blue:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --teleop --auto --color blue --seed 2 --reference docs/W6/poses/pickup-blue-s2.jsonl --mapping-gcode trajectories/2026_10_11-w6-pickup-blue-s2-e5.gcode --color-profile docs/W9/data/calibration/classic_mini.json --initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0 --port COM6 --serial 262422272124 --execute --out Mirobot_data/W11/L31_blue
```

**`--execute`를 빼면 경로만 출력한다** — 로봇에는 위치를 묻는 `?`만 보내고 움직이지 않으며, 폴더도 만들지 않는다. 새 배치에서 측정이 맞는지 먼저 볼 때 쓴다.

진행 순서 (명령 하나 = 녹화 하나, 30–40초):

1. 로봇이 초기 자세로 가고 집게를 연다(S40).
2. 1초 뒤 손목 사진으로 세 블록을 재고, 터미널에 측정 좌표(매트 가로, 세로 cm)와 경로를 출력한 뒤 **기다린다.**
   출력된 좌표가 실제 블록 자리와 맞는지 보고 **터미널에서** 입력한다.

   | 입력 | 동작 |
   | --- | --- |
   | `Enter` | 실행 |
   | `r` + `Enter` | 다시 측정 (블록을 고쳐 놓은 뒤) |
   | `q` + `Enter` | 취소 — 로봇은 움직이지 않고 끝난다 |

   측정이 실패하면(블록이 안 보임, 같은 색이 둘, 초기 자세가 아님) Enter로 실행할 수 없다. 출력보다 먼저 눌러 둔 Enter는 버린다.
3. 녹화 시작 → Y 이동 → X 이동 → 아래로(Z 70.72) → 집게 닫기 → 위로. 5 mm씩, W10 사람 시연과 같은 순서·간격이다. 첫 위로 명령 3초 뒤 녹화가 자동으로 끝난다.
4. 녹화 뒤: 같은 자리에서 Z 70.72까지 다시 내려 **블록을 매트에 내려놓고** 연다 → 1초 뒤 위로 올려 초기 자세 → 저장하고 `review.mp4`를 만든다.
   블록은 대개 제자리에 돌아가지만 1 cm쯤 밀릴 수 있다. 다음 녹화가 다시 재므로 그대로 다음 색을 찍어도 된다. 크게 밀렸으면 고쳐 놓는다.

| 키 | 동작 |
| --- | --- |
| `Esc` (어느 창에서든) | 정지 — 다음 칸을 보내지 않는다. 이미 보낸 5 mm 한 칸은 끝까지 간다. 그 녹화는 실패로 남는다 |
| `F10` | 지금 녹화를 지우고 초기 자세로. 터미널에서 다시 물은 뒤 같은 폴더에서 처음부터 찍는다 |
| `Ctrl+C` (터미널) | 프로그램 중단 |

주의:

- 자동 녹화 중에는 **`Esc`·`F10` 말고 다른 키는 로봇으로 가지 않는다.** (사람 조작과 다르다.)
- 처음 보는 배치·처음 시험 때는 비상시 로봇 전원을 끌 수 있게 옆에 있는다.
- 녹화 중에는 같은 노트북에서 무거운 작업(정렬, 영상 변환 등)을 돌리지 않는다 — 카메라 저장이 느려질 수 있다.
- 취소(`q`)나 측정 실패로 끝나면 녹화 없는 폴더가 남는다. 다시 찍기 전에 `trash/<주차>/`로 옮긴다 (아래 5번의 규칙과 같다). 그래서 새 배치는 `--execute` 없이 경로만 먼저 출력해 보면 좋다.
- 같은 배치 세 색을 다 찍은 뒤 블록을 다음 배치로 옮긴다.

### 5. 사람 조작(수동) 녹화 — W10 방식 (빨강 → 초록 → 파랑)

키보드로 직접 찍는 방식이다. W10 녹화는 모두 이렇게 찍었고, 지금도 쓸 수 있다 (자동 녹화가 안 될 때, 사람 시연이 따로 필요할 때 등).
W11 이후에 쓸 때는 `--out`을 그 주차·배치(예: `Mirobot_data/W11/L32_red`)로 바꾼다.
미리보기(`--preview`)가 카메라 저장을 늦출 수 있으니(4번), 녹화 뒤 정렬이 통과하는지 확인한다.

색마다 아래 명령을 그대로 쓴다. **배치가 바뀔 때는 맨 끝 `--out Mirobot_data/W10/L01_<색>`에서 `L01`만 그 배치 번호로 바꾼다** (예: `W10/L02_red`). 주차가 바뀌면 `W10`도 바꾼다. 앞부분은 고치지 않는다.

red:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --teleop --color red --seed 2 --reference docs/W6/poses/pickup-red-s2.jsonl --mapping-gcode trajectories/2026_10_11-w6-pickup-red-s2-e5.gcode --color-profile docs/W9/data/calibration/classic_mini.json --initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0 --port COM6 --serial 262422272124 --execute --preview --out Mirobot_data/W10/L01_red
```

green:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --teleop --color green --seed 2 --reference docs/W6/poses/pickup-green-s2.jsonl --mapping-gcode trajectories/2026_10_11-w6-pickup-green-s2-e5.gcode --color-profile docs/W9/data/calibration/classic_mini.json --initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0 --port COM6 --serial 262422272124 --execute --preview --out Mirobot_data/W10/L01_green
```

blue:

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.capture --teleop --color blue --seed 2 --reference docs/W6/poses/pickup-blue-s2.jsonl --mapping-gcode trajectories/2026_10_11-w6-pickup-blue-s2-e5.gcode --color-profile docs/W9/data/calibration/classic_mini.json --initial-s 40 --open-s 40 --closed-s 60 --gripper-seconds 1.0 --port COM6 --serial 262422272124 --execute --preview --out Mirobot_data/W10/L01_blue
```

색 이름은 명령 안 네 곳(`--color`, `pickup-<색>-s2.jsonl`, `pickup-<색>-s2-e5.gcode`, 폴더 이름)이 같아야 하므로, 다른 색 명령을 고쳐 쓰지 말고 그 색의 명령을 복사한다.

조작 순서:

1. 미리보기 창에 `READY`가 뜰 때까지 기다린다.
2. `←`로 집게를 연다 → `F8`(또는 START REC 버튼)로 녹화 시작.
3. 키보드로 해당 색 블록에 접근해 `→`로 잡고 `↑`로 들어 올린다.
4. **집게를 닫은 뒤 첫 `↑` 명령부터 3초 후 녹화가 자동으로 끝난다.** 먼저 끝내려면 `F9`.
5. `q`로 종료 — 초기 자세로 돌아간 뒤 저장하고 확인용 MP4를 만든다.
6. 집은 블록을 잰 자리로 되돌려 놓고 다음 색을 찍는다.

| 키·버튼 | 동작 |
| --- | --- |
| `w` / `s` | 앞(로봇에서 멀어지는 쪽) / 뒤, 한 번에 5 mm |
| `a` / `d` | 로봇 기준 왼쪽 / 오른쪽 |
| `↑` / `↓` | 위 / 아래 |
| `←` / `→` | 집게 열기 S40 / 닫기 S60 |
| `1/2`, `4/5`, `7/8` | A, B, C 회전 5° |
| `F8` / `F9` | 녹화 시작 / 수동 종료 (미리보기 창 버튼도 같음) |
| `F10` / RESET 버튼 | 지금 시도를 지우고 위로 올린 뒤 초기 자세로 복귀. 같은 폴더에서 F8로 처음부터 다시 찍는다 |
| `v` / `g` / `f` | (선택) 결과 기록: 성공 / 잡았지만 못 듦 / 실패 |
| `q` | 종료·초기 자세 복귀·저장 |

주의:

- **키 입력은 어느 창이 앞에 있든 로봇으로 간다.** 녹화 중에는 다른 창(채팅 등)에 타이핑하지 않는다.
- 터미널에 출력되는 키 설명은 a·d / w·s가 바뀌어 있다. 위 표가 실제 동작이다.
- 미리보기의 `Esc`나 `Ctrl+C`는 녹화만 멈추고 이미 보낸 이동은 멈추지 않는다. 비상시에는 로봇 전원을 끈다.
- 조작 실수는 `F10`(RESET)으로 같은 폴더에서 다시 찍는다. 그때까지 찍힌 프레임은 지워지고, 다시 찍은 녹화가 0번 프레임부터 저장된다.
- **이미 저장된 녹화가 잘못됐으면**(집기 실패, 정렬 검사 미통과 등) `_1`·`_2` 같은 새 이름을 쓰지 않는다. 그 폴더를 `trash/<주차>/`로 옮긴 뒤 같은 명령·같은 이름으로 다시 찍는다. 폴더가 남아 있으면 녹화 명령이 시작 전에 멈추고 덮어쓰지 않는다. `trash`에 이미 같은 이름이 있으면 옮길 때 뒤에 `_old2`처럼 붙인다.
- 녹화가 끝난 뒤에는 팔을 더 움직이지 말고 바로 `q`를 누른다. 끝난 뒤의 오류도 녹화 전체를 실패로 만든다.

### 6. 녹화 뒤 기록

- **W11 자동 수집** — `layout.json`은 녹화할 때 자동으로 생긴다 (측정 좌표, `real_success: null`). 배치마다 세 녹화의 `review.mp4`를 보고 **색별 집기 성공 여부**를 넘기면 `real_success`를 채우고 정렬한다.
- **W10 사람 조작** — 배치마다 색별 집기 성공 여부를 넘기면, 세 폴더에 `layout.json`을 넣고 정렬한다 (L21–L30은 정해 둔 좌표를 계획값으로, 아래 "블록 좌표와 `layout.json`").

정렬은 0.05초 단위, 70 ms 기준이다 (카메라 실제 저장이 W10 초당 10–12장, W11 미리보기 없이 15장이라 기본 40 ms로는 실패한다). 녹화를 다 찍은 뒤에 돌린다.

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.prepare Mirobot_data/W11/L31_red --max-frame-ms 70
```

### 7. 서버로 전송

**W11부터: git에 올리지 않고 OASYS로 직접 보낸다** (11/10). 배치 하나(세 색)를 찍고 정렬한 뒤 보낸다.

```powershell
docs/W9/.venv/Scripts/python.exe tools/send_to_oasys.py Mirobot_data/W11/L31_red Mirobot_data/W11/L31_green Mirobot_data/W11/L31_blue
```

- <SERVER_HOST> `~/UROP/` 아래 같은 경로(`Mirobot_data/W11/L31_red` …)로 간다. 노트북의 `~/.ssh/config` `<SERVER_HOST>` 설정과 키를 쓴다
- 보낸 뒤 서버에서 파일마다 SHA-256을 비교해 `sent and verified`를 출력한다. 하나라도 다르면 오류로 멈춘다
- 서버에 이미 있는 폴더는 건너뛴다. 성공 여부(`real_success`)를 적은 뒤처럼 고쳐서 다시 보낼 때만 `--overwrite`
- 왜: 저장소 LFS가 이미 12.3 GiB로 GitHub Free·Pro 한도(저장 10 GiB, 한 달 내려받기 10 GiB)를 넘었고, 자동 녹화는 하나에 약 100 MB다. `.gitignore`가 `Mirobot_data/W11/` 이후 주차를 git에서 뺀다

**W10(사람 조작)은 git으로 올렸다.** 배치 5개(녹화 15개)마다 올렸고, PNG·MP4·NPZ·JPG는 Git LFS로 올라갔다 (`.gitattributes`).

```powershell
git add -- Mirobot_data
git diff --cached --stat
git commit -m "Mirobot_data W10 L01–L05"
git push
```

`git diff --cached --stat`에 이번 배치 폴더만 있는지 확인한 뒤 커밋한다.

## 블록 좌표와 `layout.json`

블록 좌표는 매트에 인쇄된 숫자로 읽는다.

- **가로**: 매트 아래쪽 눈금. 0 = 로봇 정면 중심선, + = 로봇 기준 왼쪽
- **세로**: 매트 왼쪽 눈금. 로봇 베이스 중심에서 앞으로의 거리. 먼 쪽 경계선이 30

`layout.json`은 서버 좌표계(`paper_top_border_zero_Xup_Yleft_cm`: 먼 쪽 경계선과 0 중심선의 교점이 원점, +X 로봇에서 멀어지는 쪽, +Y 로봇 기준 왼쪽)로 적는다. 변환은 **X = 세로 − 30, Y = 가로**이고 로봇 베이스 중심은 (−30, 0)이다. 읽은 숫자도 `blocks_mat_cm`에 그대로 남긴다.

```json
{
  "layout_id": "L01", "target": "red", "unit": "cm",
  "blocks": {"red": [-6.0, 0.0], "green": [-7.0, -13.5], "blue": [-12.0, -10.5]},
  "blocks_mat_cm": {"red": [0.0, 24.0], "green": [-13.5, 23.0], "blue": [-10.5, 18.0]},
  "yaw_deg": {"red": 0, "green": 0, "blue": 0},
  "photo": "layout.jpg", "estimated": false, "source": "measured",
  "coordinate_frame": {"id": "paper_top_border_zero_Xup_Yleft_cm", "robot_base_center_cm": [-30, 0]},
  "real_success": true
}
```

위 숫자는 형식 예시다. 같은 배치의 세 녹화는 `layout_id`·`blocks`·사진이 같고 `target`·`real_success`만 다르다.

**L21부터(11/05)** 좌표를 재지 않고 위에서 찍는 사진도 없다. 배치 모습은 `photo`가 가리키는 D405 첫 프레임에서 확인한다. L21–L30은 미리 정한 좌표에 블록을 놓았으므로 그 좌표를 적고 `source`를 `"planned"`(재지 않은 계획값)로 둔다.

```json
{
  "layout_id": "L21", "target": "red", "unit": "cm",
  "blocks": {"red": [-5.0, 8.0], "green": [-12.0, 6.0], "blue": [-8.0, -7.0]},
  "blocks_mat_cm": {"red": [8.0, 25.0], "green": [6.0, 18.0], "blue": [-7.0, 22.0]},
  "yaw_deg": {"red": 0, "green": 0, "blue": 0},
  "photo": "rgb/00000000.png", "estimated": false, "source": "planned",
  "coordinate_frame": {"id": "paper_top_border_zero_Xup_Yleft_cm", "robot_base_center_cm": [-30, 0]},
  "real_success": true
}
```

좌표를 정하지 않고 놓은 배치라면 `blocks`·`blocks_mat_cm`·`yaw_deg`·`coordinate_frame`을 `null`, `source`를 `"not_measured"`로 둔다.

**W11 자동 수집(L31부터)** 은 녹화할 때 프로그램이 `layout.json`을 쓴다. 좌표계·`blocks`·`blocks_mat_cm`은 위와 같고, 값은 그 녹화 시작 직전 손목 사진으로 잰 것이다
(`source: "auto_wrist_camera_initial_pose"`, `estimated: true`). 블록을 집었다 내려놓으면 조금 밀릴 수 있어서, 같은 배치 세 녹화의 `blocks`가 조금씩 다를 수 있다.
`real_success`는 영상을 본 뒤 채운다. W10의 `yaw_deg`(0으로 놓았다는 기록) 대신 잰 기울기 `yaw_mod_90_deg`가 있다.

```json
{
  "layout_id": "L31", "target": "red", "unit": "cm",
  "blocks": {"red": [-9.29, -11.0], "green": [-6.09, -1.11], "blue": [-9.08, 3.9]},
  "blocks_mat_cm": {"red": [-11.0, 20.71], "green": [-1.11, 23.91], "blue": [3.9, 20.92]},
  "yaw_mod_90_deg": {"red": 87.9, "green": 88.5, "blue": 89.9},
  "photo": "rgb/00000000.png", "measured_photo": "auto_layout.png",
  "estimated": true, "source": "auto_wrist_camera_initial_pose",
  "coordinate_frame": {"id": "paper_top_border_zero_Xup_Yleft_cm", "robot_base_center_cm": [-30, 0]},
  "real_success": null, "measured_at": "2026-11-10T11:06:57+09:00",
  "auto_measurement": {"paper_xy_cm": "...", "fit_rms_px": "...", "errors": {}, "estimation": "..."},
  "auto_plan": {"target_mm": [198.67, -115.0, 70.72], "segments": [["d", 23, "start"], ["down", 32, "to_down"], ["right", 1, "down_to_close"]], "...": "..."}
}
```

## 폴더 안 파일

| 파일 | 내용 |
| --- | --- |
| `rgb/*.png` | 손목 D405 원본 프레임 (색 보정 전) — 학습 데이터의 원천 |
| `frames.jsonl` | 프레임마다 받은 시각·카메라 프레임 번호 |
| `robot.jsonl` | 로봇 상태(위치·`?` 응답 원문)·명령·F8/자동 종료/RESET 표시. W11은 `auto_measure`·`auto_plan`·`auto_place`(측정·계획·내려놓기)도 있다 |
| `metadata.json` | 카메라 설정, 색, `recorded_at`, 호밍 여부, 버린 시도 수. W11은 `teleop_recording_mode: auto_virtual_keyboard`와 `auto_collect`(식·멈춤 시간·계획) |
| `auto_layout.png` | (W11) 블록을 잰 녹화 시작 직전 손목 사진 (원본) |
| `capture_result.json` | 녹화 종료 이유 (자동 종료·F9·실패·시간 초과) |
| `reference.jsonl`, `source.gcode`, `color_profile.json` | 좌표 변환 기준과 색 보정 |
| `review.mp4` | 확인용 영상 (학습에 쓰지 않음). `...review.mp4: N frames` 줄과 프롬프트가 나올 때까지 기다려야 만들어진다 (W10은 `q` 뒤, W11은 자동) |
| `layout.json`, `layout.jpg` | 배치 번호·블록 좌표·집기 성공 여부. 좌표는 L01–L20 실측, L21–L30 계획값, L31부터 자동 측정(녹화 때 생김). 위에서 찍은 사진(`layout.jpg`)은 L01–L08에만 있다 |
| `aligned.npz`, `alignment_report.json` | 0.05초 정렬 결과 (정렬 뒤 추가) |

녹화 설정(D405 팔뚝 장착, 640×480·30 fps 요청, `classic_mini.json`, 집게 S40/S60·1.0 s)은 영상1–10과 같다. 바꾸면 그 전 녹화와 섞어 학습할 수 없다.

## 문제가 생기면

| 증상 | 조치 |
| --- | --- |
| `Expected one D405, found 0` | D405 USB가 빠졌다. 다시 꽂고 1번 장치 확인. 팔이 움직이며 케이블이 당겨지지 않게 정리 |
| `robot_found: false` | 로봇 USB·전원 확인. COM 번호가 바뀌었으면 `--port` 변경 |
| 시작 화면이 평소와 다름 | 부딪혀 위치가 밀렸을 수 있다. 2번 호밍 후 다시 녹화 |
| (자동) `블록 측정 실패 … expected one block, found 2` | 같은 색으로 보이는 것이 시야에 더 있다 (케이블 등). 치운 뒤 `r` |
| (자동) `… found 0` | 블록이 가려졌거나 시야 밖. 고쳐 놓은 뒤 `r` |
| (자동) `robot not at calibrated initial pose` | 팔이 초기 자세가 아니다. `q`로 끝내고 2번 호밍 |
| (자동) `… already exists; move it to trash` | 같은 이름 폴더가 있다. `trash/<주차>/`로 옮긴 뒤 다시 실행 |
| (자동) 측정 출력 뒤 아무 키도 안 먹는다 | 입력은 **명령을 실행한 터미널**에서만 받는다. 터미널을 클릭한 뒤 `Enter` |
| 정렬에서 `Camera frame too far from grid` | 카메라 저장이 느렸다. `--preview`를 켜고 찍었으면 빼고 다시 찍는다 |
