# 넓은 범위 학습 데이터 자동 수집 (T31부터)

> 2026-11-15 · 로봇 노트북에서 사람 없이 돌린다 · 스크립트 [docs/W11/collect_wide.ps1](../../docs/W11/collect_wide.ps1) · 범위 [WORKSPACE_RANGE.md](WORKSPACE_RANGE.md)

T1–T30(W10 범위 안에서 모은 첫 두 카메라 데이터)에 이어서, 팔이 닿는 넓은 범위에 블록을 놓고 학습 데이터를 모은다.
사람이 블록을 놓지 않는다. 배치 하나마다 로봇이 블록 세 개를 정해 둔 자리로 옮기고(`rearrange.py`), 빨강 → 초록 → 파랑 순서로 하나씩 집는 장면을 두 카메라로 찍는다.
녹화 방식(폴더 구조, 녹화 시작·끝 조건, `layout.json`, 정렬, 전송)은 T1–T30과 같다. [multicamera_dataset.md](multicamera_dataset.md)를 그대로 따른다.

## 한 배치에서 일어나는 일

| 순서 | 무엇을 | 어떻게 |
| --- | --- | --- |
| 1 | 브리지 켜기 | 예약 작업 `MirobotBridge`를 다시 시작하고, `/health`가 오류 없이 답할 때까지 기다린다 (최대 120초) |
| 2 | 블록 배치 | `docs/W11/remote_eval/rearrange.py`(넓은 범위 모드 `WIDE=1`)가 손목 사진으로 블록을 재고, 정한 자리에서 1.5 cm·10° 넘게 벗어난 블록을 옮긴다. 마지막 줄이 `REARRANGED <배치>`여야 다음으로 간다 |
| 3 | 브리지 끄기 | 녹화 프로그램이 로봇 포트(COM6)와 카메라 두 대를 직접 열어야 해서 브리지를 끈다 |
| 4 | 빨강·초록·파랑 녹화 | `capture.py --auto --wide --yes`를 색마다 한 번씩 돌린다. 폴더는 `T31_red`, `T31_green`, `T31_blue`처럼 프로그램이 다음 빈 번호로 정한다 |

### 실패를 어떻게 다루나 (11/16)

| 상황 | 하는 일 |
| --- | --- |
| 재배치(`rearrange.py`) 실패 | 브리지를 다시 켜고 호밍한 뒤 다시 한다. 될 때까지 반복한다 (사용자 11/16) |
| 재배치에서 블록을 집기 전 | Z 150.72에서 손목 사진의 블록이 손가락 바로 아래(사진 (330, 195))에 오도록 X·Y를 고친 뒤에만 내려간다. 그리퍼로 블록을 치지 않게 하려는 것이다 |
| 베이스 쪽(X 140 안쪽) 블록 | 손목을 B 15° 기울이고 X를 +12 mm 옮겨 집는다 |
| 녹화가 블록을 놓침 | 녹화가 끝날 때마다 `docs/W11/check_grasp.py`가 손목 마지막 사진 3장을 본다. 손가락 사이에 그 색이 5000 px 넘게 보이지 않으면 녹화를 `Mirobot_data/trash/W11`로 옮기고(`grasp_missed`), 블록을 다시 맞춘 뒤 그 색을 다시 찍는다 |
| capture 오류 | 녹화 폴더를 버리고 블록을 다시 맞춘 뒤 다시 찍는다. 한 색이 10번 실패하면 그 색은 넘어간다(`color_given_up`) |

학습에는 `capture_ok` 녹화만 남는다. 버린 녹화는 지우지 않고 trash에 둔다.

배치가 모두 끝나거나 중간에 멈추면 브리지를 다시 켜 둔다. 그래서 GPU 노트북은 수집이 끝난 뒤 바로 다시 브리지를 쓸 수 있다.

### 넓은 범위 경로 (`--wide`)

예전 자동 경로는 초기 높이(Z 230.72)에서 옆으로 움직여서, 베이스 축에서 수평 277 mm까지만 갔다. `--wide`는 그보다 먼 블록도 집는다.

| 블록 자리 | 녹화되는 동작 | 녹화 뒤 |
| --- | --- | --- |
| 경로의 두 꺾이는 점이 277 mm 안 | 예전과 똑같다: Y → X → 내리기 32칸 → 닫기 → 올리기 | 같은 자리에 내려놓고 열기 → Z 230.72 → 초기 자세 |
| 277 mm 밖 | 먼저 16칸 내려 Z 150.72 → Y → X → 나머지 16칸 내리기 → 닫기 → 올리기 (Z 150.72까지만) | 내려놓고 열기 → Z 150.72 → X를 198.67로 → Y를 0으로 → Z 230.72 → 초기 자세 |

- 5 mm씩 움직이는 사람 시연 키 순서와 간격은 그대로다. 먼 블록만 앞에 내리기 16칸이 붙는다.
- Z 150.72는 팔이 가장 멀리 닿는 높이다(반경 301 mm, [docs/W11/README.md#doc-reach-limit](../../docs/W11/README.md#doc-reach-limit)). 2 mm 여유를 두고 299 mm까지만 쓴다. 먼 곳에서 Z 230.72로 바로 올리면 로봇이 거부해서, 올리기도 Z 150.72에서 멈추고 돌아올 때도 그 높이에서 안쪽으로 먼저 들어온다.
- 돌아오는 길은 녹화가 끝난 뒤라 학습 데이터에 들어가지 않는다. 녹화 도중 F10(RESET)으로 돌아갈 때도 같은 길로 간다.

### 집을 수 있는 범위 (11/15 실측)

| 항목 | 값 | 근거 |
| --- | --- | --- |
| 닫는 자리의 수평 반경 | 280 mm 이하 | 블록을 실제로 놓아 보니 모든 방향에서 284–286 mm까지 놓이고 288–290 mm는 거부됐다 (`Error,A102,Soft limit:Y`) |
| X (로봇 앞뒤) | 145 ~ 280 mm | 앞쪽 안쪽 한계는 반경 140 mm. 베이스 옆은 축 방향 키 경로로 돌아갈 수 없다 |
| Y (로봇 좌우) | −220 ~ +140 mm | −쪽은 경로가 꺾이는 점 (198.67, Y)가 Z 150.72의 도달 반경 299 mm 안이어야 한다. +쪽은 매트 가로 14 너머에서 로봇 케이블이 블록을 끌었다 |

값은 `docs/W9/d405/auto_pick.py`의 `WIDE_GRASP_REACH_MM`, `WIDE_LIMITS_MM`에 있고, 자세한 측정은 [WORKSPACE_RANGE.md](WORKSPACE_RANGE.md)에 있다.
손목 카메라 화면 밖(가로 −17.6 너머, 세로 27.5 너머)에 놓인 블록은 외부 카메라로 잰다(`capture --wide`가 외부 카메라 프레임을 같이 받아 `common/block_layout.fill_from_external`로 채운다. `layout.json`의 `auto_measurement.external_filled`에 어느 색을 채웠는지 남는다).
범위 밖 블록은 측정 단계에서 막고 로봇은 초기 자세에서 움직이지 않는다.

### 돌아간 블록

블록이 30° 넘게 돌아가 있으면 재배치가 바로 세우지 못한다. 손목 C는 브리지에서 ±30°로 막혀 있고, 손가락 끝에 홈이 있어 블록을 대각선으로 쥔 채 그대로 옮긴다. 대신 C 0으로도 돌아간 블록이 잘 집힌다(손목 사진으로 확인). 그래서 수집에서는 재배치가 자리만 맞추고 각도는 그대로 둔다(`C_SIGN=0`, `YAW_OK_DEG=45`). 각 녹화의 블록 각도는 `layout.json`의 `yaw_mod_90_deg`에 남는다.

## 준비

1. GPU 노트북이 로봇을 쓰고 있지 않은지 확인한다. 최적화·범위 확인·평가가 돌고 있으면 그쪽을 먼저 끝낸다. 이 스크립트는 브리지를 끄고 켠다.
2. 로봇 전원이 켜져 있고, 호밍한 뒤 Alarm이 아닌 상태여야 한다. 전원을 새로 켰으면 먼저 호밍한다 ([multicamera_dataset.md](multicamera_dataset.md) 2번).
3. 매트 위에 빨·초·파 블록이 하나씩, 손목 카메라에 다 보이게 놓여 있어야 한다. 자리는 상관없다. 첫 배치에서 로봇이 옮긴다.
4. 케이블이나 블록과 같은 색 물건을 손목 카메라 시야에 두지 않는다.
5. `git pull`로 최신 배치 파일 `docs/W11/data/train_layouts_wide.json`(T31–T72, 42 배치)을 받는다.

## 명령

로봇 노트북 PowerShell, 저장소 폴더(`C:\mirobot-vla`)에서 실행한다.

먼저 경로만 계산해 본다. 로봇·브리지·카메라는 건드리지 않는다.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File docs\W11\collect_wide.ps1 -DryRun T31 T32 T33
powershell -NoProfile -ExecutionPolicy Bypass -File docs\W11\collect_wide.ps1 -DryRun -All
```

색마다 닫는 X·Y와 `보통 경로` / `Z 150.72 로 내려가 옆으로`가 나온다. 마지막 줄이 `CHECK_OK`여야 한다. `CHECK_FAIL`이면 그 배치는 실제 수집에서도 시작하지 않는다.

실제 수집:

```powershell
# 배치 몇 개만
powershell -NoProfile -ExecutionPolicy Bypass -File docs\W11\collect_wide.ps1 T31 T32 T33
# 배치 파일 전체 (끝난 것은 건너뛴다)
powershell -NoProfile -ExecutionPolicy Bypass -File docs\W11\collect_wide.ps1 -All
```

| 옵션 | 뜻 |
| --- | --- |
| `T31 T32 …` | 찍을 배치 이름 (배치 파일의 이름). 적은 순서대로 찍는다. 실제 녹화 폴더 번호는 빈 번호부터 붙고 기록에 남는다 |
| `-All` | 배치 파일 전체 |
| `-DryRun` | 경로만 계산 |
| `-LeaveBridgeOff` | 끝나면 브리지를 켜지 않고 둔다 |
| `-Port COM6` | 로봇 포트가 바뀌었을 때 |
| `-LayoutsJson <파일>` | 다른 배치 파일 (형식 `{"layouts": {"T31": {"red": [가로, 세로], …}}}`) |

GPU 노트북에서 SSH로 돌려도 된다(`ssh robot "cd C:\mirobot-vla; powershell -NoProfile -ExecutionPolicy Bypass -File docs\W11\collect_wide.ps1 T31"`). 다만 SSH 창이 끊기면 스크립트도 멈추므로, 오래 돌릴 때는 로봇 노트북 화면에서 직접 실행하는 편이 안전하다.

한 배치에 블록 옮기기 몇 분 + 녹화 세 번(한 번 30–60초)이 걸린다.

### 끝난 배치 건너뛰기

녹화가 끝날 때마다 `Mirobot_data/W11/collect_wide_log.jsonl`에 한 줄씩 남긴다(git에 안 올라간다).

| `event` | 뜻 |
| --- | --- |
| `rearranged` | 블록 배치 성공 |
| `capture_ok` | 한 색 녹화 성공 (`layout`, `color`, `trial`) |
| `layout_done` | 배치 하나의 세 색 끝 |
| `rearrange_failed`, `capture_failed`, `stopped` | 멈춘 이유 |

다시 실행하면 `capture_ok`가 있는 배치·색은 건너뛴다. 세 색 중 일부만 끝난 배치는 블록을 다시 그 배치로 옮긴 뒤 남은 색만 찍는다. 같은 시행 번호(`T<n>`)의 빈 색으로 들어간다.

## 진행 지켜보기

GPU 노트북의 감시 창(http://127.0.0.1:8894, 휴대폰은 Tailscale로 `http://<GPU Tailscale IP>:8894`)에서 수집 내내 두 카메라를 볼 수 있다.

- 블록을 옮기는 동안은 브리지가 켜져 있어서, 평소처럼 3초마다 손목 · 외부 사진과 로봇 위치가 나온다.
- 녹화하는 동안은 브리지가 꺼진다. 그때는 감시 창이 SSH로 로봇 노트북의 가장 최근 녹화 폴더에서 마지막 손목 · 외부 사진과 `collect_wide_log.jsonl` 마지막 줄을 받아 보여 준다. 상태 줄에 `수집 녹화 중 (브리지 꺼짐)`과 폴더 이름(`T31_red` 등)이 뜬다. 사진은 몇 초 늦다.
- 녹화 직전 블록을 재는 몇 초 동안은 새 사진이 없어서 직전 사진이 남아 있다.

## 멈추는 법

| 방법 | 효과 |
| --- | --- |
| `Esc` (로봇 노트북 화면, 녹화 중) | 다음 5 mm 칸을 보내지 않는다. 이미 보낸 한 칸은 끝까지 간다. 그 녹화는 실패로 남고 스크립트도 멈춘다 |
| `Ctrl+C` (스크립트 창) | 스크립트를 멈춘다. 브리지는 다시 켜 둔다 |
| 로봇 전원 끄기 | 비상시. 다시 켜면 호밍부터 한다 |

SSH로 돌릴 때는 `Esc`·`F10` 키를 받을 화면이 없을 수 있다. 그때는 `Ctrl+C`나 로봇 전원으로 멈춘다.

## 문제가 생겼을 때

스크립트는 문제가 생기면 그 자리에서 멈춘다. 다음 배치로 넘어가지 않는다.

| 증상 | 조치 |
| --- | --- |
| `CHECK_FAIL … 배치` | 배치 파일에 집을 수 없는 자리가 있다. 최종 범위로 다시 뽑은 파일을 받거나, 그 배치를 빼고 실행한다 |
| `블록 배치 실패` | `rearrange.py`가 블록을 정한 자리에 못 놓았다(블록이 안 보임, 1.5 cm·10° 안으로 못 맞춤 등). 출력에 이유가 있다. 매트를 보고 블록을 손목 카메라에 보이게 놓은 뒤 다시 실행 |
| `브리지가 120초 안에 정상으로 켜지지 않음` | `브리지 폴더의 bridge.log`를 본다. 카메라 USB, 로봇 전원, Alarm(호밍 필요) 확인 |
| `capture 실패` | 녹화 폴더는 `Mirobot_data/trash/W11/T<n>_<색>_wide_failed_<시각>`으로 옮겨 두었다(다음 번호가 밀리지 않게). 출력의 오류를 보고 고친 뒤 다시 실행하면 그 색부터 찍는다 |
| `측정이 6번 실패해 취소한다` | 손목 사진에서 블록을 못 쟀다(같은 색이 둘, 가려짐 등). 로봇은 움직이지 않았다. 시야를 정리하고 다시 실행 |
| `T<n> 로 저장됐다 (T31 보다 작음)` | T1–T30 중에 빈 번호가 있다. `Mirobot_data/W11`의 T1–T30 폴더를 확인한 뒤 다시 실행 |
| 녹화 중 팔이 멈추고 로봇이 Alarm | 호밍한 뒤, 그 녹화 폴더를 `trash/W11/`로 옮기고 다시 실행 |

## 수집 뒤 할 일

[multicamera_dataset.md](multicamera_dataset.md) 6·7번과 같다.

1. 시행마다 세 녹화의 영상(`external_camera/external_camera.mp4`가 보기 쉽다)을 보고 `layout.json`의 `real_success`를 채운다. 학습에는 성공한 녹화만 쓴다.
2. 정렬: `docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.prepare Mirobot_data/W11/T31_red --max-frame-ms 70` (녹화마다)
3. OASYS로 전송: `docs/W9/.venv/Scripts/python.exe tools/send_to_oasys.py Mirobot_data/W11/T31_red Mirobot_data/W11/T31_green Mirobot_data/W11/T31_blue`
4. 서버에서 HDF5로 변환할 때 T1–T30과 같이 넣는다 (`--views two_view`).

먼 블록 녹화는 `layout.json`의 `auto_plan`에 `pre_down_steps: 16`이 있고, `metadata.json`의 `auto_collect.wide.far_path`가 `true`다. 학습 결과를 범위별로 나눠 볼 때 쓴다.

## 코드 (11/15)

| 파일 | 바뀐 점 |
| --- | --- |
| `docs/W9/d405/auto_pick.py` | `plan_pick(..., wide=True)`: 넓은 범위 한계와 먼 블록 경로(`pre_down_steps`). `ask_unattended()`(`--yes`). `--wide` 없이는 예전과 같다 |
| `docs/W9/d405/teleop.py` | `far_return`: 반경 277 mm 밖에서 초기 자세로 돌아갈 때 Z 150.72에서 X → Y 순서로 먼저 들어온다 |
| `docs/W9/d405/capture.py` | `--wide`, `--yes` (둘 다 `--auto`에서만) |
| `docs/W9/d405/test_auto_pick.py` | 넓은 범위 시험 10개: 277 mm 안은 예전과 같은 키, 밖은 내리기 16 → Y → X → 내리기 16 → 닫기, 녹화 뒤·RESET 복귀 순서, 280 mm 밖 거부, `--yes` |
| `docs/W11/collect_wide.ps1` | 이 문서의 수집 스크립트 |
| `docs/W11/collect_wide_check.py` | 배치 파일 경로 검사 (`-DryRun`, 실제 수집 전에도 돈다) |

시험 (11/15, 장비 없음): `docs/W9/.venv/Scripts/python.exe -m unittest docs.W9.d405.test_auto_pick -v` 23개 통과. 실물 시험은 아직 안 했다. 로봇을 넘겨받은 뒤 한 배치(3회)로 확인한다.
