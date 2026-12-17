# 문서 규칙과 목록
UROP 최소 수행조건 Vision-sensor로 얻어진 이미지를 로봇의 행동 rollout trajectories를 모은 후 기존 VLA를 fine-tuning 하여 real-world task에서 deploy 및 실제상황에서도 vision input만으로 Task라도 달성하는것을 목표

- 확인일: 2026-11-07

---

## 목록

### 절차

| 문서 | 내용 |
|---|---|
| [SETUP_LINUX.md](SETUP_LINUX.md) | 서버→터널→노트북→로봇 3창 실행 절차, 트러블슈팅 |
| [VENDORED.md](VENDORED.md) | 외부 저장소(cosmos-policy, RosForMirobot) 받는 법 |
| [PAPERS.md](PAPERS.md) | 논문 목록과 받는 법 (LIBERO, robosuite, Cosmos Policy). PDF 는 gitignore |
| [MODELS.md](MODELS.md) | 모델 가중치 받는 법, HF 캐시 위치 |
| [W10/DEPLOY_MIROBOT.md](W10/README.md#doc-deploy-mirobot) | Mirobot 최초 설치, 재연결, 매 실험 실행과 영상 저장 |

## 주차별 문서

| 주차 | 다룬 내용 |
| --- | --- |
| [W2](W2/README.md) | LIBERO 관측과 액션을 Mirobot 기록 형식에 대응시키고, 저장과 재생 절차를 정했다. |
| [W3](W3/README.md) | 좌표와 회전의 변환 규약을 정한 뒤 Panda와 Mirobot 사이에서 양방향으로 검증했다. |
| [W4](W4/README.md) | 파지점을 기준으로 맞추고, 긴 궤적을 여러 번 실행해 오차를 비교했다. |
| [W5](W5/README.md) | 출발 정책을 선택하고, Mirobot과 비교할 LIBERO 탁상 작업과 카메라를 구성했다. |
| [W6](W6/README.md) | 색 블록에 손을 뻗고 집는 Panda 시연을 만들고, Mirobot에서 동작을 재생했다. |
| [W7](W7/README.md) | Windows에서 D405를 인식시키고 RGB 촬영 조건을 확인했다. |
| [W8](W8/README.md) | 작업 기록 없음 |
| [W9](W9/README.md) | 실물 영상과 로봇 상태를 정렬해 HDF5로 변환하고, 첫 혼합 학습을 준비했다. |
| [W10](W10/README.md) | 손목 카메라 시연 90개로 집기 정책을 학습하고 실물에서 평가했다. |
| [W11](W11/README.md) | 외부 카메라를 추가해 집기 시연을 모으고 batch 16과 32의 실물 성능을 비교했다. |
| [W12](W12/README.md) | 집기 배치를 넓히고, 놓기 모델을 학습해 노랑 방해물이 있는 장면에서 평가했다. |
| [W13](W13/README.md) | 자동 파지 판정이 실물 움직임을 일찍 끊는 사례에 대응해 현장 확인용 실행 절차를 마련했다. |

주마다 한 쪽으로 줄인 요약(목표, 결과, 기여, 관련 논문)은 [weekly/](weekly/README.md)에 있다.

## 계획과 운영 기준

| 문서 | 내용 |
|---|---|
| [plan/UROP_프로젝트_계획.md](plan/UROP_프로젝트_계획.md) | 설계 근거, 자원·정책 선택 이유 |
| [plan/운영기준.md](plan/운영기준.md) | 게이트 기준, 채점 루브릭, 흔한 함정 |

## 회의 기록

| 문서 | 내용 |
|---|---|
| [meetings/](meetings/) | 주간 미팅. 파일 하나에 미팅 하나 |

> 셋이 어긋나면 `meetings/` 가 최신. 방향은 매주 미팅에서 정해짐

---

## 문서를 갱신할 때

- 특정 주차의 작업, 실행 절차와 결과는 해당 `docs/W<주차>/README.md`에 절을 추가함. 그 주의 진행 순서와 주제별 본문은 한 파일에서 찾아볼 수 있게 목차에 연결함
- 결과를 다시 확인할 때 필요한 측정 조건, 설정, 명령과 실험표를 해당 절에 둠. 버전이나 장비가 달라질 수 있는 절차에는 확인 날짜와 기준 버전을 적음
- 여러 주차에서 참조하는 실행 환경과 모델 안내는 `docs/`에 둠. 날짜별 회의 기록은 `docs/meetings/`, 프로젝트의 기준과 계획은 `docs/plan/`에 둠
- 코드, 이미지, 원자료는 각 주차 폴더의 경로를 사용함. 파일을 옮기거나 제목을 바꾸면 다른 문서에서 연결하는 링크도 확인함
