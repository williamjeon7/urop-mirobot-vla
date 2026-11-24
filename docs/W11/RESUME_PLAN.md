# 다시 시작할 때 (11/16 새벽 멈춘 상태에서)

사용자가 "진행해"라고 하면 이 순서대로 한다. 펌웨어 리밋($20 · $21)은 끄지 않는다.

## 멈춘 상태

- 로봇 모터 컨트롤러가 응답하지 않는다 (01:41 `Error,A101,Hard limit:Y` 뒤). USB(ESP32)만 살아 있다. 사람이 로봇 전원을 껐다 켜야 한다.
- **소프트 리밋이 꺼져 있다 ($20=0).** 전원을 켠 뒤 가장 먼저 켠다.
- 블록: 파랑은 베이스 바로 옆(로봇 X 59, Y 98, 팔이 닿지 않음), 빨강은 +Y 끝 파란 케이블 옆(X 145, Y 238 근처), 초록은 매트 가운데.
- 수집: T31–T36 녹화(성공 15 · 놓침 3)는 `Mirobot_data/trash/W11/wide_run1_20261116_0111`에 있다. T31부터 처음부터 다시 모은다.
- 브리지 사본의 `bridge_x_min.txt`는 0 (범위 측정용). 모든 작업이 끝나면 지운다.
- 예약 작업: MirobotBridge(브리지), MirobotCollect(수집, 대기), MirobotWake(깨우기 반복, 꺼 둠).

## 순서

**모든 단계 전에** [../../Mirobot_data/W11/CAMERA_LIGHTING.md](../../Mirobot_data/W11/CAMERA_LIGHTING.md)의 카메라 밝기 규칙을 지킨다(T1–T30 수집 · b32 추론 기준, 차이가 크면 보정, 보정해도 남으면 멈춤, 학습 뒤에도 같음).

| 순서 | 할 일 | 명령 · 파일 |
| --- | --- | --- |
| 0 | 로봇 전원 재시작(사람) 뒤 호밍 · `$20=1` 확인 · 브리지 켜기 | 로봇 노트북: `docs/W11/remote_eval/restore_limits.py` (브리지를 끈 뒤). `LIMITS ['$20=1', '$21=1']` 이 나와야 한다. 그다음 `Start-ScheduledTask MirobotBridge` |
| 1 | 블록을 매트 가운데로 | 파랑 · 빨강. 손으로 옮기는 게 가장 빠르다. 로봇으로 할 때는 펌웨어 리밋 안에서만 (`rearrange.py`의 정렬 · 기울여 집기) |
| 2 | 오른쪽(+Y) 범위 재측정 | GPU 노트북 WSL: `Mirobot_data/W11/tune2/verify_plusY.sh` (초록으로, 케이블 확인 켬). 결과 `docs/W11/data/place_range_plusY.csv` |
| 3 | 그림 · 문서 | `docs/W11/plot_workspace_range.py` → `docs/W11/data/workspace_range.png`, `Mirobot_data/W11/WORKSPACE_RANGE.md` |
| 4 | 최적화 배치 H 12–18개 | `docs/W11/plan_tune_layouts_wide.py` (개수 늘리기), 수집 범위 안쪽 1–2 cm |
| 5 | 새 범위 최적화 (지금 b32 체크포인트) | `docs/W11/remote_eval/tune_batch.sh`, `WIDE=1 LAYOUTS="H1 …"`. 정책 밖 원인 실패가 0 이 될 때까지, 결과 `Mirobot_data/W11/OPTIMIZATION.md` |
| 6 | T31부터 수집 | 배치 다시 뽑기 `docs/W11/plan_train_layouts_wide.py` → `collect_wide_check.py` → 로봇 노트북 `Start-ScheduledTask MirobotCollect` (`collect_wide.ps1 -All`). 재배치는 될 때까지, 녹화마다 `check_grasp.py`로 확인해 놓친 건 버리고 다시 찍는다 |
| 7 | 재학습 | <SERVER_HOST> 서버 접속이 될 때. T31 이후 데이터로 |
| 8 | 정리 | `bridge_x_min.txt` 지우기, `$20=1` 다시 확인, 두 노트북 커밋 · push (민감 정보 제외) |

## 아직 커밋하지 않은 변경 (GPU 노트북)

`git status`로 확인한다. 범위 그림 · 측정 스크립트(시험 색 · 케이블 확인 · 호밍 방식), `rearrange.py`(정렬 · 기울여 집기), `collect_wide.ps1`(재시도 · 집기 확인), `check_grasp.py`, `force_pick.py`(쓰지 않는다), 복구 스크립트, 이 문서.
