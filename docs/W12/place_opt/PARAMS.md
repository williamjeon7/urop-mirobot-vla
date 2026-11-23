# PLACE 최적화 파라미터 전체 목록

> **기록** · 확인 2026-11-22 · 기준 `server/run_policy.py` (`add_argument`), `server/policy_runtime.py` (`PolicyConfig`), `common/policy_io.py`, `tools/policy_obs.py`, `robot/policy_bridge.py`
> 실행 쪽에서 바꿀 수 있는 값을 모두 찾아, 배정표에 넣은 것 · 고정한 것 · 넣을 수 없는 것으로 나눴다. 배정표는 `place_opt.py` 의 `LEVELS`.

## 배정표에 넣은 것 (체크포인트마다 28회에 고르게 섞음)

| 항목 | 옵션 | 후보 | 출발값 (W11 b32) |
| --- | --- | --- | --- |
| chunk 실행 길이 | `--open-loop-steps` | 16, 8, 4 | 16 |
| denoising step | `--denoising-steps` | 3, 5, 10 | 3 |
| 위치 배율 | `--motion-scale` | 1.5, 2.0, 2.5 | 2.0 |
| z 배율 (x · y 배율에 곱함) | `--motion-scale-xyz` | ×1.0, ×1.25 | ×1.0 |
| 제어 간격 | `--step-interval` | 0.05, 0.08 s | 0.05 |
| 그리퍼 닫힘 경계 (action[6]) | `MIROBOT_GRIPPER_THRESHOLD` (11/22 추가) | 0.0, 0.3 | 0.0 |
| 표본 seed | `--seed` (11/22 추가, `PolicyConfig.seed`) | 1, 2, 3 | 1 |
| 체크포인트 | | 1000, 2000, 3000 (시간대로 나눔) | |

seed 와 z 배율은 11/22 20:55 사용자 지적("모든 파라미터")으로 1000 step 3회째부터 넣었다. 앞 시행은 seed 1, z ×1.0 으로 같은 표에 남긴다.

## 고정한 것 (학습 조건 또는 안전)

| 항목 | 값 | 이유 |
| --- | --- | --- |
| 관측 모드 · 통계 · T5 | two_view, `data/hdf5_w12_place` 의 것 | 학습과 같아야 한다 |
| 카메라 노출 · 화이트밸런스 · 색 보정 | 브리지 프로파일 + `camera_exposure.json` (서버에도 같은 파일) | 학습 때 수집과 같은 파일. run_policy 가 다르면 시작하지 않는다 |
| 외부 사진 자르기 | `tools/policy_obs.py` 고정 ROI | 학습 전처리와 같다 |
| `--max-step-mm` 24, `--reach-by-height`, `--max-radius` 301, `--max-angle` 30 | W11 평가와 같다 | 안전 클램프. 느슨하게 바꾸지 않는다 (사용자) |
| `--arrival-tolerance-mm` 2 · `-deg` 1, `--max-state-change-mm` 2 | 기본 | 로봇이 따라오지 못한 것을 잡는 안전 검사 |
| `--rotate` 0 | 기본 | 손목 카메라 방향은 학습과 같다 |
| `--sample-index` | 쓰지 않음 | 오프라인 점검 전용 |
| 외부 사진 위치 보정 `MIROBOT_EXTERNAL_ALIGN` | 끔 | W11 의 보정값은 11/15 카메라 자리 기준이다. 지금 자리와의 어긋남을 재지 않고 넣으면 근거 없는 값이 된다 |
| 펌웨어 리밋 `$20` `$21` | 켬 | 사용자 지시 |

## 넣을 수 없는 것

| 항목 | 이유 |
| --- | --- |
| best-of-N (가치로 여러 표본 중 고르기) | `server/policy_runtime.py` 는 표본 하나만 만들고 가치를 쓰지 않는다. 또 이 PLACE 학습은 시연만 썼다(`demonstration_sampling_prob 1.0`, 실패 롤아웃 없음). 실패를 본 적 없는 가치 예측으로는 표본을 가를 근거가 약하고, N 배 추론 시간이 든다(한 번 약 1.8 s). 그래서 이번 밤에는 넣지 않았다 |
| 스무딩 · 보간 | 실행 코드에 없다. 행동은 한 칸씩 그대로 보낸다 |
| 로봇 속도(이송 속도) | 브리지가 G0 로 보내고 속도 옵션이 없다 |
