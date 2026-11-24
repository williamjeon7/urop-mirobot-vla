# W11 두 카메라 모델을 실물 Mirobot 에서 돌리기 — 바꾼 것과 실행 순서

> **절차** · 확인 2026-11-13 · 기준 체크포인트 `w11_t01_t30_two_view_b16_3000/iter_000003000`, 데이터 `data/hdf5_w11`
> W10 실물 실행 도구([../W10/DEPLOY_MIROBOT.md](../W10/DEPLOY_MIROBOT.md))는 손목 카메라 전용이었다. W11 모델은 손목 + 외부 D405 로 학습했으므로 실행 때도 외부 사진을 학습과 같게 넣어야 한다. 바꾼 코드, 확인한 것, 15회 평가까지의 순서.

**지금 상태 (11/13)** — 코드와 테스트는 끝났고, 노트북 갱신 · 두 카메라 연결 확인(3-1 · 3-2)도 통과했다. 외부 카메라는 수집 때보다 약 10 px 어긋나 있어 사용자가 눈으로 다시 맞췄다 (2-1 · 2-2). 손목 화면의 케이블은 정리가 필요하다. GPU 가 필요한 단계(배율 측정, 오프라인 추론 확인, 실물 15회)는 GPU 4장을 다른 계정(`public`)의 vLLM 서버가 모두 쓰고 있어(장마다 23.7 GB) 아직 못 한다. 1장 확보 협의가 필요하다. GPU 없이 되는 노트북 갱신과 연결 확인(3-1, 3-2)은 지금 할 수 있다.

## 1. 바꾼 것

데이터 흐름: 노트북 연결 프로그램이 손목 · 외부 D405 원본 사진(PNG)과 로봇 자세를 보낸다 → 서버가 학습과 같은 전처리 → 모델 → G-code → 노트북 → 로봇.

| 파일 | 바꾼 것 |
| --- | --- |
| `robot/policy_bridge.py` (노트북) | `--external-color-profile <파일>` 을 주면 그 파일의 시리얼(`262422270733`)인 외부 D405 를 같은 센서 설정으로 열고, `/observation` 에 `external` (원본 PNG · 시각) 을 싣는다. `/health` 에 외부 카메라 상태. 안 주면 예전과 같다 (손목만) |
| `start_mirobot_windows.ps1` (노트북) | 꾸러미에 `data/hdf5_w11/external_color_profile.json` 이 있으면 위 옵션을 붙여 연결 프로그램을 띄운다 |
| `tools/package_policy_robot.py` | 노트북 꾸러미에 외부 카메라 색 보정 파일을 넣는다 |
| `data/hdf5_w11/external_color_profile.json` (새 파일) | W11 녹화의 외부 카메라 색 보정. 녹화 90개 모두 같은 파일(해시 하나)이라 하나를 복사했다 |
| `server/policy_client.py` | 외부 PNG 를 풀고, 손목과 같은 기준(나이 0.5 초, 로봇 자세와 시각 차 0.15 초)으로 늦은 사진을 거부한다 |
| `tools/policy_obs.py` | `external_from_rgb`: 색 보정 → ROI (140, 40)–(540, 440) → 256×256 INTER_AREA. 학습 변환기 `export_real_hdf5.external_image` 와 같은 계산 |
| `server/run_policy.py` | `--data-dir` 의 `build_summary.json` 으로 관측 모드를 정한다 (`data/hdf5_w11` → two_view). two_view 면 외부 카메라 신원 · 센서 설정을 확인하고, 손목 사진과 **같은 관측**의 외부 사진을 전처리해 모델에 넘긴다. 실행 기록에 `external_*.png` 도 남긴다. `--offline-smoke` 는 two_view 면 T1 HDF5 를 쓴다 (`--offline-episode` 로 바꿈) |
| `server/policy_runtime.py` | 두 카메라 설정(`state_t=9`, 조건 4칸, 33장)으로 모델을 만들고, 외부 사진을 공식 `get_action` 에 넘긴다 (어제, [MOTION_SCALE.md](MOTION_SCALE.md) 4절) |

손목 쪽은 그대로다. 손목 색 보정과 좌표 기준(`--reference Mirobot_data/W10/L01_red`)은 W11 녹화와 같다 (11/12 확인).

## 2. 확인한 것 (로봇 · GPU 없이)

| 확인 | 결과 |
| --- | --- |
| 실행용 외부 전처리 = 학습 HDF5 외부 영상 | T1 빨강 · T15 초록 · T30 파랑의 처음 · 가운데 · 끝 9프레임을 원본 PNG 에서 다시 만들어 비교 → **픽셀 최대 차이 0** |
| 새 테스트 `tests/test_two_view_runtime.py` 11개 | 통과 — 관측 모드 읽기, 연결 프로그램 ↔ 서버 외부 사진 왕복, 늦은 외부 사진 거부, two_view 인데 외부 사진이 없거나 다른 카메라면 멈춤, 손목 전용은 예전 그대로, 학습 HDF5 와 같은 전처리 |
| 전체 테스트 | 255 통과, 1 실패 — `test_run_mirobot_local.py` 미리보기 영상 옵션. 11/12 수정 전부터 있던 실패이고 이번 변경과 관계없다 |
| 노트북 꾸러미 | 127개 파일, 외부 카메라 색 보정 · 고친 코드 포함 |

### 2-1. 실물 연결 확인 (11/13, 3-1 · 3-2 실행)

노트북 코드를 갱신하고 `--check --data-dir data/hdf5_w11` 을 돌렸다 (사용자). `OK` 로 끝났다 — 외부 D405 `262422270733` 이 열렸고 센서 설정이 학습 때와 같으며, 두 사진의 나이 0.031 초 · 로봇 자세와 시각 차 −0.031 초, 통신 왕복 0.275 초, 로봇 Idle 초기 자세 (X 198.668, Y 0, Z 230.449), 그리퍼 열림.

같은 연결로 사진을 받아(읽기만, 명령 없음) 학습 첫 장면과 비교했다 — [data/external_check_20261113.png](data/external_check_20261113.png) (위: 외부 전처리 결과, 아래: 손목. 왼쪽부터 지금 · T1 빨강 · T15 초록 첫 장면).

| 확인 | 결과 |
| --- | --- |
| **외부 카메라 위치** | 지금 영상이 학습 때보다 256 px 기준 dx −6.4 · dy −0.9 px (원본 약 −10 · −1 px) 어긋나 있다. 세 번 재도 같았다 (위상 상관, 응답 0.43). 학습 장면끼리는 T1–T30 모두 0.2 px 안이라, 수집 뒤 카메라가 움직인 것으로 본다. 원본 10 px 는 블록(원본 약 16×19 px)의 반쯤, 매트 위 약 1 cm (어림) |
| 수집 90개의 외부 카메라 | 90개 첫 장면(256×256)을 90개 평균과 비교 — 어긋남 평균 0.13 · 최대 0.56 px (T12 빨강). 녹화끼리 가장 큰 차이 1.06 px (T1 빨강 vs T11 파랑). 0.5 px 를 넘은 것은 T11 파랑 · T12 파랑 · T12 빨강뿐. 수집 동안 카메라는 거의 그대로였고, 지금 어긋남(약 6 px)은 그 6배 넘는다. 맞추기 허용 ±1 px 의 근거 |
| **손목 카메라 앞 케이블** | 검은 케이블이 손목 화면 왼쪽 아래를 가로지른다. 학습 첫 장면에서는 가장자리에만 보였다. 평가 전에 정리해야 한다 (11/10 L31 에서 케이블이 초록으로 잡혀 블록 측정이 실패한 적 있음) |

### 2-2. 외부 카메라 다시 맞추기 (11/13, 사용자 결정 A)

2-1 의 어긋남을 소프트웨어로 보정(ROI 옮기기)하지 않고 카메라를 손으로 학습 때 자리로 되돌리기로 했다 (사용자). 학습과 같은 화면 · 같은 전처리를 지키기 위해서다.

도구 `tools/align_external_camera.py` — 1초마다 노트북 연결 프로그램에서 외부 사진을 받아(GET 만, 로봇 명령 없음) 학습 전처리를 한 뒤, 기준 화면과 비교해 어긋남과 고칠 방향을 찍는다.

- 기준 화면: `data/hdf5_w11` 90개 녹화 첫 장면(외부, 256×256)의 평균. 블록은 자리가 달라 흐려지고 고정 배경이 남는다. 첫 장면은 모두 초기 자세라 맞추는 동안 로봇은 초기 자세에 둔다
- 어긋남: 가로 · 세로는 위상 상관(`cv2.phaseCorrelate`), 회전은 ECC(회전 + 이동). 허용 ±1 px (256 기준 — 학습 녹화끼리는 0.2 px 안), 회전 ±0.3°
- 방향 부호는 가짜 사진으로 확인했다: 내용을 오른쪽 5 · 아래 3 px 옮기면 dx +5.0 · dy +3.1 → "오른쪽으로 돌리기 · 아래로 숙이기", 반시계 1° 돌리면 회전 −1.00 → "반시계로 돌리기". 처음 짠 회전 방향이 거꾸로여서 고쳤다
- 겹친 그림 `outputs/align_external_latest.png` (왼쪽 기준 · 가운데 지금 · 오른쪽 선 겹침: 빨강 = 기준, 초록 = 지금, 노랑 = 겹침)
- 11/13 처음 값: dx −6.1, dy −1.2 px, 회전 −0.25° → 카메라를 왼쪽으로 조금, 위로 아주 조금. D405 컬러 가로 시야(약 87°, 제조사 값)로 어림하면 원본 1 px ≈ 0.14° 라 왼쪽으로 약 1.3° 다

```bash
cosmos-policy/.venv/bin/python -m tools.align_external_camera     # Ctrl+C 로 끝
```

**노트북에서 눈으로 맞추기 (사용자 요청, 11/13)** — 숫자만 보고는 감이 안 잡혀, 실시간 화면에 기준 윤곽을 겹쳐 보는 `tools/align_external_view.py` 를 만들었다.
노트북에서 외부 D405 를 직접 열어(연결 프로그램은 꺼야 한다) 학습 때 화면의 윤곽선(하늘색)을 겹치고, ROI(노랑), 어긋남과 돌릴 방향을 창 위쪽(영어)과 터미널(한국어)에 띄운다.
기준 사진 `docs/W11/data/external_reference.png` 는 90개 녹화 첫 장면 원본(640×480)의 평균이다 (`data/` 아래 PNG 는 LFS 라 `docs/W11/data` 에 둔다). cv2 · numpy · pyrealsense2 만 쓰므로 노트북 저장소 클론에서 pull 하거나 다음 설치 꾸러미로 받는다.
가짜 화면 시험: 기준을 오른쪽 10 · 위 2 px 옮기면 dx +10.0 · dy −1.9 → "turn camera RIGHT / tilt camera UP", 같으면 "ALIGNED".

**결과 (11/13):** 사용자가 노트북에서 `align_external_view.py` 의 하늘색 윤곽선에 맞춰 카메라를 조정했다. 숫자 확인(어긋남 재측정)은 하지 않기로 했다 (사용자). 평가 중 외부 사진은 실행 기록 `external_*.png` 로 남으니 필요하면 나중에 잴 수 있다.

```powershell
cd C:\mirobot-vla; git pull
& "$HOME\mirobot-policy\urop\Scripts\python.exe" tools\align_external_view.py      # q / Esc 끝, b 반투명 겹치기, e 윤곽선
```

## 3. 실행 순서

### 3-1. 노트북 코드 갱신 (GPU 불필요)

[../W10/DEPLOY_MIROBOT.md](../W10/DEPLOY_MIROBOT.md) 1절과 같다. 설치 명령이 그 시점의 서버 코드를 보내고, 기존 SSH 키는 그대로 둔다.

```bash
# <SERVER_HOST>
cd <USER_PATH>/UROP
bash tools/connect_windows.sh        # 출력되는 irm ... | iex 한 줄을 Windows PowerShell 에 붙여 넣는다
```

손목 · 외부 D405 와 Mirobot 이 모두 노트북에 USB 로 연결돼 있어야 한다. Windows 창에 `External D405: ...external_color_profile.json` 이 나오면 외부 카메라 옵션이 붙은 것이다.

### 3-2. 두 카메라 연결 확인 (GPU 불필요, 로봇 안 움직임)

```bash
bash tools/run_mirobot_local.sh --check --data-dir data/hdf5_w11
```

모델을 불러오지 않는다. 외부 카메라 시리얼 · 센서 설정 · 시각과 외부 전처리까지 확인하고 `Bridge, latest RGB, Cartesian state and preprocessing: OK` 로 끝나야 한다. `two_view policy needs an external camera frame` 이 나오면 노트북 연결 프로그램이 외부 카메라 없이 떠 있는 것이다 (3-1 다시).

### 3-3. 위치 배율 측정 (GPU 1장)

[MOTION_SCALE.md](MOTION_SCALE.md) 4절 명령. 결과로 `--motion-scale` 을 정한다.

### 3-4. 오프라인 추론 확인 (GPU 1장, 로봇 없음)

```bash
CUDA_VISIBLE_DEVICES=<빈 GPU> bash tools/run_mirobot_policy.sh --offline-smoke --color red \
  --checkpoint outputs/cosmos_policy/w9_mirobot/w11_t01_t30_two_view_b16_3000/checkpoints/iter_000003000 \
  --data-dir data/hdf5_w11 --no-save
```

T1 빨강 HDF5 의 첫 장면으로 한 번 추론해 action 16개와 G-code 미리보기를 낸다. `Loaded trained policy` 와 키 불일치 없음이 나와야 한다.

### 3-5. 실물 15회 (GPU 1장, 로봇 움직임 — 사람이 직접 실행)

E*n* 배치([EVAL_LAYOUTS.md](EVAL_LAYOUTS.md) 4절 표)로 블록을 놓고 색마다 한 번씩. 시행 폴더 `Mirobot_data/W11/I<n><색>`.

```bash
CUDA_VISIBLE_DEVICES=<빈 GPU> bash tools/run_mirobot_local.sh --color red --execute --until-pickup \
  --open-loop-steps 16 --motion-scale <3-3 에서 정한 값> --max-step-mm 24 --pickup-timeout 600 \
  --checkpoint outputs/cosmos_policy/w9_mirobot/w11_t01_t30_two_view_b16_3000/checkpoints/iter_000003000 \
  --data-dir data/hdf5_w11 --output-root Mirobot_data/W11
```

`tools/run_mirobot_policy.sh` 는 `CUDA_VISIBLE_DEVICES` 가 없으면 GPU 2번을 쓴다. 판정은 시행 폴더 `ground_truth.json` (`tools.annotate_mirobot_result`, DEPLOY_MIROBOT.md 4-1절).

## 4. 정한 것

| 항목 | 정한 것 | 누가·언제 |
| --- | --- | --- |
| 외부 카메라 색 보정 파일 위치 | `data/hdf5_w11/external_color_profile.json` — 정규화 통계 · T5 와 같은 폴더라 `--data-dir` 하나로 셋을 읽고, git · 노트북 꾸러미에 넣을 수 있다 (`Mirobot_data/W11` 은 git 에서 빠져 있다) | Claude 임의 판단, 11/13 |
| 관측 모드 정하는 법 | `--data-dir` 의 `build_summary.json` `views` (없으면 W10 손목 전용) — 따로 옵션을 두지 않는다 | Claude 임의 판단, 11/13 |
| 노트북 실행 스크립트 | 꾸러미에 외부 색 보정 파일이 있으면 늘 외부 카메라를 연다. 외부 카메라가 빠져 있으면 연결 프로그램이 시작하지 못한다 | Claude 임의 판단, 11/13 |
| 외부 카메라 영상(MP4) | 저장하지 않는다 — 추론용 사진만 보낸다. 실행 기록의 `external_*.png` 는 남는다 | Claude 임의 판단, 11/13. 판정에 외부 영상이 필요하면 다시 정한다 |
