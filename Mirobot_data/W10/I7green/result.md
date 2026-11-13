# I7green 실험 결과

- 지시문: pick up the green block on the table
- 실행 상태: failed
- 집기 최종 판정: 미판정
- 종료·판정 근거: 실행 중단: [Errno 5] Input/output error
- 초기 Mirobot XYZABC (mm, deg): [198.668, 0.0, 230.449, 0.0, 0.0, 0.0]
- 추론 횟수: 19
- 완료 동작 수: 302
- 실행 시간 (모델 준비 포함, s): 545.3128551407717
- 집기 실행 시간 (s): 529.4055972169153

## 초기 블록 배치

매트 인쇄 눈금 [x=세로, y=가로] cm. 직접 적은 값이 있으면 그 값을, 없으면 자동 측정값을 쓴다. 자동 측정은 실행 뒤 초기 자세 손목 사진으로 계산한다 (W10 검증 평균 오차 약 0.2 cm). 직접 적는 칸은 layout.json 의 manual.paper_xy_cm.

| 색 | 사용 값 | 출처 | 자동 측정 | 직접 적은 값 |
| --- | --- | --- | --- | --- |
| red | [np.float64(19.39), np.float64(2.02)] | auto | [np.float64(19.39), np.float64(2.02)] | None |
| green | [np.float64(21.74), np.float64(-8.09)] | auto | [np.float64(21.74), np.float64(-8.09)] | None |
| blue | [np.float64(13.51), np.float64(-12.85)] | auto | [np.float64(13.51), np.float64(-12.85)] | None |

자동 측정 문제: 없음. 직접−자동 차이(cm): 없음.

가장 가까운 학습 배치: {'layout_id': 'L24', 'max_block_distance_cm': 8.271} (세 블록 중 가장 먼 거리, cm).

## 실패 탐지 평가용 정보

- 시간축 길이 T (추론 횟수): 19, 추론마다 실행 action 수: 16, chunk 길이: 16
- 특징 저장 상태: ['captured']
- 실패 유형: None, 실패 시작 추론 번호: None, 분할: unassigned

## 판정

위에서부터 처음 입력된 판정을 최종으로 쓴다. 사람의 최종 판정은 `tools.annotate_mirobot_result` 로 넣는다.

| 판정 | 결과 | 실패 유형 | 근거 |
| --- | --- | --- | --- |
| 사람의 최종 판정 | 미입력 |  |  |
| 영상 검토 판정 (Claude) | 미입력 |  |  |
| 자동 판정 | 미입력 |  |  |

## 검토 상태

ground_truth.json의 최종 성공·실패 및 이유는 영상 검토 후 입력한다. 정상 종료나 자동 집기 후보를 사람의 정답으로 사용하지 않는다. SAFE/Hide-and-Seek 점수와 AUROC 등은 탐지기·정답이 확보되기 전에는 미측정이다.
