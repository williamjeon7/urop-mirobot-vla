# Mirobot VLA

WLKATA Mirobot에 지정한 색의 블록을 집고 정해진 위치에 놓도록 NVIDIA Cosmos Policy를 파인튜닝한 학부 연구 프로젝트다. 실물 정책은 카메라 RGB 영상, 지시문, 로봇 상태를 받아 동작을 예측한다. Panda 좌표계에서 예측한 동작은 Mirobot이 실행할 절대 좌표 명령으로 바꾼다. [정책과 좌표 변환](docs/W5/README.md#doc-pipeline)

## 실물 평가

| 주차 | 과제 및 모델 | 평가 결과 |
| --- | --- | --- |
| W10 | 손목 카메라 집기, ck4000 | 6/15 (40%) |
| W11 | 두 카메라 집기, b16 ck3000 | 1/45 (2%) |
| W11 | 두 카메라 집기, b32 ck3000 | 20/45 (44%) |
| W12 | 노랑 블록을 섞은 두 카메라 놓기, 대표 모델 ck3000 | 놓기 1/12 (8%), 집기 6/12 (50%) |

W10은 시행 도중 이동 한계 처리 규칙을 바꿨다. W11 집기는 독립 배치에서 평가했다. [W10 집기](docs/W10/README.md#doc-experimentresult), [W11 집기](Mirobot_data/W11/EVAL_BASELINE.md)

대표 체크포인트는 `w12_from_w11b32_place60_b32_3000`의 3,000스텝이다. W11 b32에서 이어 놓기 시연 60개로 학습했다. W12 놓기는 이 모델로 뺀 색 3가지, 목표 색 2가지, 배치 2개를 조합한 12회를 돌렸다. 실행 설정은 모두 한 번에 16동작, 디노이징 3, 위치 배율 2이고 성공은 사람이 보고 판정했다. [W12 놓기 평가](docs/W12/README.md#doc-place-eval-2026-11-23)

같은 시연 60개로 따로 학습한 `place_t01_t20_b32_lr3e-5_3000`의 2,000스텝 모델은 실행 설정 13가지를 한 번씩 시험하는 동안 6번 집고 4번 놓았다. 회마다 설정이 달라 성공률로 보지 않는다. 고른 설정의 반복 평가는 하지 못했다. [놓기 실행 설정 시험](docs/W12/README.md#doc-place-opt)

## 하드웨어

- WLKATA Mirobot 6축 로봇팔과 그리퍼
- Intel RealSense D405 손목 카메라. W11부터 D405 한 대를 외부 고정 카메라로 추가했다.
- 로봇과 카메라를 연결하는 Windows 노트북, 정책 학습과 추론을 실행하는 Linux GPU 서버. W10과 W11 학습은 작업당 RTX 4090 두 장을 사용했다. [학습 설정](docs/W11/README.md#doc-trainingbatch)

## 설치

프로젝트는 Python 3.10을 사용한다. 저장소 루트에서 로봇 노트북과 GPU 서버에 필요한 의존성을 설치한다.

Windows PowerShell

```powershell
py -3.10 -m venv urop
.\urop\Scripts\Activate.ps1
python -m pip install -r requirements/robot.txt
python -m pip install -e .
```

Linux

```bash
python3.10 -m venv urop
source urop/bin/activate
python -m pip install -r requirements/server.txt
python -m pip install -e .
```

Cosmos Policy와 관련 시뮬레이터는 [외부 저장소 설치](docs/VENDORED.md)를, 출발 가중치는 [모델 준비](docs/MODELS.md)를 따른다.

로봇이나 GPU 없이 데모 명령을 확인하려면 `python -m server.replay_network --demo 0 --max-steps 5`를 실행한다. 저장된 궤적에서 처음 다섯 스텝의 G-code를 출력한다.

## 수집과 실행

Hugging Face 의 데이터로 학습하고 실물에서 평가하는 순서는 [학습 · 평가 튜토리얼](docs/TUTORIAL.md)에 처음부터 끝까지 있다. 학습은 `scripts/train.sh`, 평가는 `scripts/eval.sh` 로 한다.

1. 로봇 노트북에서 `docs.W9.d405.capture`로 영상과 로봇 상태를 기록한다. W11부터 손목과 외부 영상의 프레임을 함께 저장한다. 촬영 장치 설정과 배치별 기록 규칙은 [두 카메라 수집 절차](Mirobot_data/W11/multicamera_dataset.md)에 있다.
2. 학습 서버에서 `tools.build_real_dataset`의 `--views two_view`로 두 카메라 시연을 변환한다. HDF5에서 `agentview_rgb`는 외부 영상이고 `eye_in_hand_rgb`는 손목 영상이다. 로더로 확인한 뒤 `docs.W9.d405.train`으로 파인튜닝한다. [HDF5 변환](docs/W11/README.md#doc-hdf5-convert), [학습 실행](docs/W11/README.md#doc-trainingbatch)
3. 체크포인트와 대응하는 데이터로 `python -m server.run_policy --offline-smoke`를 실행하면 녹화된 관측 한 건에서 명령을 미리 볼 수 있다. 실물 연결은 브리지와 카메라가 준비된 뒤 실행 절차를 따른다. `--task place`는 놓기 지시문을 사용하고 실물 실행에서 집기와 놓기 진행을 확인한다. [두 카메라 집기 실행](docs/W11/README.md#doc-run-two-view), [놓기 실행](docs/W12/README.md#doc-place-commands)

## 데이터와 모델

Hugging Face에 W10~W12 학습용 HDF5와 실험별 체크포인트를 둔다. 데이터 카드에서 시연 범위와 준비 파일을, 모델 카드에서 실행에 쓰는 체크포인트와 실물 평가 결과를 확인한다. [데이터 저장소](https://huggingface.co/datasets/MinsuKim-AI/mirobot-vla-training-data), [모델 저장소](https://huggingface.co/MinsuKim-AI/mirobot-vla-models)

학습이나 오프라인 추론을 재현할 때는 정책과 같은 실험의 `hdf5_*_full.tar`를 내려받아 저장소의 `data/` 아래에 푼다. 변환 결과를 받으면 해당 디렉터리를 `--data-dir`에 지정한다.

```bash
python -m server.run_policy --checkpoint "$CHECKPOINT" --data-dir "$DATA_DIR" \
  --color red --offline-smoke --offline-episode "$EPISODE"
```

`CHECKPOINT`는 받은 `model_consolidated.pt`의 경로, `DATA_DIR`는 변환 결과 폴더, `EPISODE`는 그 안에 있는 시연 ID다.

## 저장소 구조

| 위치 | 내용 |
| --- | --- |
| `common/` | 관측과 액션 스키마, G-code 변환, 통신 규약 |
| `robot/` | 카메라와 시리얼 브리지, 데모 재생 |
| `server/` | 정책 추론, 로봇 명령 검증과 브리지 클라이언트 |
| `tools/` | 녹화 점검, 데이터 변환과 실험 실행 도구 |
| `Mirobot_data/` | 실물 수집과 평가 기록 |
| `docs/` | 주차별 작업 기록과 실험 절차 |
| `tests/` | 제어, 데이터 변환, 추론 경로 테스트 |

## 문서

- [학습 · 평가 튜토리얼](docs/TUTORIAL.md)
- [프로젝트 주차별 요약](docs/PROJECT_SUMMARY.md)
- [문서 색인](docs/README.md)
- [Linux 실행 환경](docs/SETUP_LINUX.md)
- [W10 실물 배포 절차](docs/W10/README.md#doc-deploy-mirobot)
- [구현 설명](explain/)

## 참고 프로젝트

- 출발 가중치와 정책 학습 방식은 Cosmos Policy를 사용했다. [Cosmos Policy](https://github.com/NVlabs/cosmos-policy)
- Panda 시연과 탁상 장면은 LIBERO에서 만들었다. [LIBERO](https://github.com/Lifelong-Robot-Learning/LIBERO)
- VLA 파인튜닝과 로봇 학습 파이프라인을 비교할 때 OpenVLA-OFT와 LeRobot을 참고했다. [OpenVLA-OFT](https://github.com/moojink/openvla-oft), [LeRobot](https://github.com/huggingface/lerobot)

## 라이선스

이 프로젝트의 코드는 MIT 라이선스를 따른다. 파인튜닝한 체크포인트에는 NVIDIA의 비상업적 연구·교육용 라이선스가 적용된다. [코드 라이선스](LICENSE), [NVIDIA 모델 라이선스](https://github.com/NVlabs/HMAR/blob/main/LICENSE), [LIBERO 참고 코드](docs/W5/custom_task_validation/reference_code/)

## 연락처

| 이름 | 메일 |
| --- | --- |
| 전석환 | williamjeon77@naver.com (개인), williamjeon7@kookmin.ac.kr (학교) |
| 김민수 | rlaalstn06260@naver.com (개인), rlaalstn06260@kookmin.ac.kr (학교)|
