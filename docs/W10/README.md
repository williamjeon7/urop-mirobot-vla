# W10 손목 카메라 집기 학습과 실물 평가

[주차별 문서](../README.md#주차별-문서), [프로젝트 요약](../PROJECT_SUMMARY.md)

손목 카메라 시연 90개로 집기 정책을 학습하고 실물에서 평가했다.

## 목차

- [W10 작업 기록](#doc-worklog)
- [W10 녹화 → Cosmos 학습 데이터 점검](#doc-data-check)
- [학습한 W10 모델을 실제 Mirobot에서 실행하기](#doc-deploy-mirobot)
- [W10 실물 집기 실험 결과 (I1 I5)](#doc-experimentresult)
- [Cosmos Policy LIBERO 모델의 GPU 학습 환경과 데이터셋](#doc-gputraining)
- [W10 HDF5 변환 전 정렬 기준과 미통과 녹화](#doc-hdf5-alignment)
- [Mirobot demonstration 기반 Cosmos Policy 파인튜닝 및 실물 실행 실험](#doc-mirobot-experiment)
- [정책 실행 도구 학습한 정책을 실물 Mirobot 에서 돌리기](#doc-policy-run)
- [GitHub 공개 전환 계획](#doc-public-release)
- [W10 학습 진행 Mirobot 실물 데이터만으로 Cosmos Policy 파인튜닝](#doc-training)
- [W10 Cosmos Policy 파인튜닝 완료 기록](#doc-training-result)

---

<a name="doc-worklog"></a>

## W10 작업 기록


> **기록** · 확인 2026-11-09
> W10 에 한 작업의 시간 순서 목차. 항목마다 왜 · 한 것 · 대표 결과 · 자세한 문서 링크. 적는 규칙은 [../README.md](../README.md) "새 문서를 만들 때" 5절.

| 주제 문서 | 다루는 것 |
| --- | --- |
| [POLICY_RUN.md](#doc-policy-run) | 학습한 정책을 실물에서 돌리는 도구 — 관측·명령 계산 검사, action 라벨 방식(결정 대기), 오프라인 평가 |
| [MIROBOT_EXPERIMENT.md](#doc-mirobot-experiment) | Mirobot demonstration 학습과 실물 실행을 논문 실험 절 형식으로 정리한 실험 계획 |
| [HDF5_ALIGNMENT.md](#doc-hdf5-alignment) | (노트북) 녹화 60개의 정렬 기준과 미통과 5개 |
| [DATA_CHECK.md](#doc-data-check) | 녹화 → Cosmos 학습 데이터 점검, 새 녹화 때 다시 돌리는 명령 |
| [TRAINING.md](#doc-training) | 이 데이터로 학습하고 스텝별·색별로 비교하는 순서 |
| [TRAINING_RESULT.md](#doc-training-result) | 시연 90개·4,000 update 파인튜닝의 완료 근거·실행 조건·저장 산출물 |
| [DEPLOY_MIROBOT.md](#doc-deploy-mirobot) | OASYS USB 직결 또는 Windows 로봇 노트북·서버 연결 실행 절차 |
| [PUBLIC_RELEASE.md](#doc-public-release) | GitHub 공개 전환 계획 — 공개되면 보이는 범위, 찾을 것, 공개 방식 비교, 진행 묶음과 정할 것 |
| [ExperimentResult.md](#doc-experimentresult) | 실물 집기 I1–I5 결과 — 색별·회차별 성공률, motion scale 등 실행 설정, 회차마다 달랐던 X·Y·Z 한계와 종료 규칙, 시행별 기록 |
| [GPUTraining.md](#doc-gputraining) | 실험 모델의 학습 — NVIDIA LIBERO 사전학습(H100 × 64, 시연 약 2,000)과 우리 Mirobot 파인튜닝(RTX 4090 × 2, 시연 90)의 환경·데이터셋 |

---


<a name="doc-worklog--1103-1-1102-미팅-기록과-이번-주-action-plan"></a>

### 11/03 1. 11/02 미팅 기록과 이번 주 action plan

- **왜** — 교수님 의견(Mirobot 데이터만으로 먼저 파인튜닝, 정책은 Cosmos 가 아니어도 되니 end-to-end 먼저)을 할 일로 바꿔야 했다
- **한 것** — 미팅 기록과 action plan, 로봇 노트북에 줄 녹화 시작 프롬프트(색마다 30개, 배치 좌표 기록, `?` 원문 저장)
- **결과** — 사용자 결정: 실물은 색마다 30개를 처음부터 다시, 세 색이 모이면 한 번에 학습, 담당 칸은 비움
- **문서** — [../meetings/2026-11-02.md](../meetings/2026-11-02.md)


<a name="doc-worklog--1103-2-정책-실행-도구--관측명령-계산을-녹화로-검사"></a>

### 11/03 2. 정책 실행 도구 — 관측·명령 계산을 녹화로 검사

- **왜** — 학습은 끝까지 갔지만 학습한 정책을 실물에서 돌려 볼 도구가 없었다 ([../W9/FINETUNE.md](../W9/README.md#doc-finetune) 7절)
- **한 것** — `common/policy_io.py`(action → Mirobot 목표), `tools/policy_obs.py`(프레임·`?` → 정책 입력), `tools/check_policy_io.py`, 테스트 3개
- **결과** — 영상 픽셀 차 0(4,383칸), 역변환 0 mm. 그런데 학습 action 을 실물에 더하면 16개 묶음 끝이 평균 44 mm 어긋난다 — action 라벨 방식 결정 대기(A·B·C, 제안 C)
- **문서** — [POLICY_RUN.md](#doc-policy-run) 1–3절


<a name="doc-worklog--1103-3-오프라인-평가-스크립트-체크포인트-합치기"></a>

### 11/03 3. 오프라인 평가 스크립트, 체크포인트 합치기

- **왜** — 실물 전에 정책이 라벨을 따라가는지, 한 번 묻는 데 몇 초인지 알아야 실행 루프를 설계할 수 있다
- **한 것** — `tools/eval_offline.py`. 학습 체크포인트(DCP 조각)를 추론 로더가 읽는 한 파일로 합치는 단계 포함. 11/05 색별 요약 추가
- **결과** — 1차 체크포인트 합침(3.91 GB). **GPU 첫 실행 대기**
- **문서** — [POLICY_RUN.md](#doc-policy-run) 4절


<a name="doc-worklog--1104-노트북-녹화-60개와-정렬-점검"></a>

### 11/04 (노트북) 녹화 60개와 정렬 점검

- **왜** — 이번 주 목표 90개 중 1차 수집
- **한 것** — 배치 L01–L20 × 세 색, `Mirobot_data/W10/` 에 저장, 70 ms 기준 정렬
- **결과** — 55개 통과, 5개 미통과(L09_blue · L10_blue 카메라 초당 4장, L13_red · L13_blue · L19_green 한 칸이 70 ms 를 넘음)
- **문서** — [HDF5_ALIGNMENT.md](#doc-hdf5-alignment), [../../Mirobot_data/README.md](../../Mirobot_data/README.md)


<a name="doc-worklog--1105-4-학습-데이터-점검--cosmos-에-바로-넣을-수-있는가"></a>

### 11/05 4. 학습 데이터 점검 — Cosmos 에 바로 넣을 수 있는가

- **왜** — 이번 주 계획 11/5 "수집한 데이터를 Cosmos Policy 에 바로 넣을 수 있는 상태인지 확인"
- **한 것** — `tools/inventory_recordings.py`(녹화 점검), `tools/build_real_dataset.py`(점검 → 색별 변환 → 구조 검사 한 번에). 55개 HDF5, Cosmos 로더·학습 설정 `--dryrun`
- **결과** — **55개 · 17,320칸 `training_ready`** (`data/hdf5_w10/`). 변환기가 적는 허용치 기록 40 → 실제 70 ms 로 고침. 사용자 결정: 미통과 5개는 90개를 다 찍은 뒤 다시 찍는다
- **문서** — [DATA_CHECK.md](#doc-data-check)


<a name="doc-worklog--1105-5-학습-진행-안내"></a>

### 11/05 5. 학습 진행 안내

- **왜** — 데이터가 모이면 바로 학습하고 스텝별·색별로 비교할 수 있게 (사용자 요청)
- **한 것** — 정할 것 세 가지(라벨 방식, 평가용으로 뺄 배치, step 수), 데이터 최신화, 학습 명령, 비교 방법과 양식
- **결과** — 오프라인 비교는 지금 도구로 된다. **실물 성공률은 실행 루프가 있어야** 잴 수 있다
- **문서** — [TRAINING.md](#doc-training)


<a name="doc-worklog--1105-6-cosmos-policy를-공용-자원과-주차별-작업으로-정리"></a>

### 11/05 6. Cosmos Policy를 공용 자원과 주차별 작업으로 정리

- **왜** — 다음 주 W11·W12 및 실물·시뮬·혼합 데이터셋을 같은 규칙으로 추가하기 위해 (사용자 요청, 지금은 W10만)
- **한 것** — 공용 가중치 `cosmos-policy/models/`, 원래 문서 `docs/upstream/`, 과거 설정·영상 `archive/`, W10의 `datasets`·`configs`·`runs`·`evaluations`를 실물·시뮬·혼합으로 구분. 원본 90개는 링크로 연결
- **결과** — 원본 90개·27,820칸 모두 ready. 공용 모델 7개의 기본·새 캐시 오프라인 조회 통과. **데이터 변환과 학습은 실행하지 않음**, W11·W12 폴더는 아직 없음
- **문서** — 로컬 [Cosmos Policy 구조 안내](https://github.com/NVlabs/cosmos-policy), [이 프로젝트의 W10 학습 절차](#doc-training)


<a name="doc-worklog--1105-7-mirobot-학습실물-실행-실험-계획"></a>

### 11/05 7. Mirobot 학습·실물 실행 실험 계획

- **왜** — Mirobot demonstration을 Cosmos Policy에 학습시키고 실제로 실행하는 과정을 논문 실험 절 형식으로 남기기 위해 (사용자 요청)
- **한 것** — 실험 목적·장비·데이터·학습 조건, 체크포인트별 오프라인 평가 명령, 실물 실행의 잔여 구현, 평가 프로토콜·지표·결과표 작성
- **결과** — 현재 `follow` 모델을 기준으로 계획을 정리. 측정 전 결과는 빈칸으로 두고, 새 평가 횟수·판정 수치는 제안으로 명시. 문서 작성 과정에서 학습·GPU 추론·로봇 동작을 실행하지 않음
- **문서** — [MIROBOT_EXPERIMENT.md](#doc-mirobot-experiment)


<a name="doc-worklog--1106-8-파인튜닝-완료-확인"></a>

### 11/06 8. 파인튜닝 완료 확인

- **왜** — 학습 완료 여부와 저장된 결과를 확인하고 Markdown 기록으로 남기기 위해 (사용자 요청)
- **한 것** — 마지막 학습 로그, 네 체크포인트의 파일·메타데이터, latest 포인터, 해당 프로세스 종료와 GPU 메모리 반환 확인
- **결과** — 11/05 20:36:58 KST에 4,000 update 정상 완료. 마지막 배치 loss 0.0549. 오프라인 GPU 추론·실물 성공률은 미측정
- **문서** — [TRAINING_RESULT.md](#doc-training-result)


<a name="doc-worklog--1106-9--한-대에서-비밀번호-없이-로컬-실행-준비"></a>

### 11/06 9. OASYS 한 대에서 비밀번호 없이 로컬 실행 준비

- **왜** — Windows 명령을 OASYS Bash에서 실행한 문제를 해결하고, 사용자 선택에 따라 Linux 한 대에서 USB 브리지와 모델을 실행하기 위해
- **한 것** — Python 3.10 `urop/`에 USB 패키지 설치. `setup_mirobot_local.sh`, `run_mirobot_local.sh`와 실행기 추가: USB 포트 선택·권한 확인, 로컬 브리지 자동 시작·종료, 기본 미리보기, 명시적 `--execute`
- **결과** — 저장 관측으로 체크포인트 687개 키 로드·추론 1.40초·명령 4개 미리보기 완료. 관련 테스트 30개·subtest 14개 통과. 서버에서 로봇 포트·D405 모두 0개로 감지되어 실시간 실행과 실물 동작은 미확인
- **근거** — `logs/mirobot_local_smoke_20261106_HiTbdt.log`, `cosmos-policy/W10/evaluations/real/20261106_162305_405771_red_offline_smoke/`
- **문서** — [DEPLOY_MIROBOT.md](#doc-deploy-mirobot) 0절


<a name="doc-worklog--1106-10-추론-구간-자동-녹화i-번호-저장실행-전-초기화"></a>

### 11/06 10. 추론 구간 자동 녹화·I 번호 저장·실행 전 초기화

- **왜** — 사용자 요청: 추론 시작·종료에 맞춰 녹화하고 W10의 I1·I2 순서로 저장, 실제 동작 전에 초기 위치와 그리퍼 열림 준비
- **한 것** — 카메라 연속 MP4 기록과 시작/종료 API, 모델 추론 구간에 연결, `W10/I<n>/I<n>.mp4` 자동 번호, `--execute`의 호밍→S40 열기→초기 위치 도착 확인 추가. 실행 명령은 DEPLOY_MIROBOT 0절에 정리
- **결과** — 임시 I1에서 기존 원본 프레임을 공급하며 실제 모델 추론(1.39초)·명령 4개 미리보기·MP4 39프레임 디코딩 확인. 임시 파일 전부 삭제, 실제 I1 번호 미사용. USB 장치 미연결로 실물 초기화·실시간 촬영은 미확인
- **문서** — [DEPLOY_MIROBOT.md](#doc-deploy-mirobot) 0절


<a name="doc-worklog--1106-11-windows-usb를-현재-vs-code-원격-bash에서-제어"></a>

### 11/06 11. Windows USB를 현재 VS Code 원격 Bash에서 제어

- **왜** — USB는 Windows 노트북에 꽂혀 있고 실행 터미널은 원격 OASYS인 실제 배치를 확인. 서버 USB 직결 방식으로는 장치를 찾을 수 없었다
- **한 것** — Windows 연결 프로그램(키 인증만 사용, 브리지·역터널 자동 시작), 서버의 원격 브리지 자동 선택, 원격 호밍·초기 위치 준비, I 번호별 녹화 및 서버로 영상·타임스탬프 다운로드 추가. 새 ZIP 생성
- **결과** — 기존 프레임을 카메라 입력으로 공급한 임시 원격 브리지에서 실제 모델 추론·명령 4개 미리보기·MP4 41프레임의 서버 전송/재생 확인 후 테스트 파일 삭제. 실제 I1 미사용. Windows 실행 및 실제 USB 연결은 사용자가 연결 프로그램을 켜야 확인 가능
- **문서** — [DEPLOY_MIROBOT.md](#doc-deploy-mirobot) 0절


<a name="doc-worklog--1106-12-windows-한-번-실행으로-설치키-등록연결-자동화"></a>

### 11/06 12. Windows 한 번 실행으로 설치·키 등록·연결 자동화

- **왜** — Windows 파일 다운로드·공개키 수동 전달 없이 연결하도록 사용자 요청
- **한 것** — `connect_windows.sh`와 localhost 임시 연결 서버, Windows 자동 설치 bootstrap 추가. ZIP SHA256·서버 호스트 키 고정, 전용 공개키 자동 등록(기존 키 보존·포트 전달만 허용), Python·패키지 설치와 브리지 연결. VS Code 자동 포트 전달 설정
- **결과** — 테스트 61개·subtest 14개 통과. 실제 localhost 8766에서 bootstrap·ZIP 체크섬 검증 완료. Windows 실행은 연결 대기 중이며, 로봇 이동·영상 저장·I 폴더 생성은 하지 않음
- **문서** — [DEPLOY_MIROBOT.md](#doc-deploy-mirobot) 0절의 권장 연결 절차


<a name="doc-worklog--1106-13-설치재연결실험-순서로-실행-문서-정리"></a>

### 11/06 13. 설치·재연결·실험 순서로 실행 문서 정리

- **왜** — 처음 사용하는 사람이 혼자 따라 할 수 있도록 최초 1회 작업과 반복할 작업을 구분해 달라는 요청
- **한 것** — humanizer 스킬 적용. 최초 설치, 연결을 다시 여는 방법, 매 실험 명령을 구분하고 터미널·녹화 여부를 표시. 수동 대안은 줄이고 다른 연결 방식은 참고로 이동
- **결과** — 문서 링크와 Bash 문법 확인. Windows 녹화에 필요한 `tzdata`와 시간대 누락 시 조기 오류 처리를 보완해 관련 테스트 62개·subtest 14개 통과. 실제 Windows 녹화 재확인은 남아 있음
- **문서** — [DEPLOY_MIROBOT.md](#doc-deploy-mirobot)


<a name="doc-worklog--1107-14-github-공개-전환-계획"></a>

### 11/07 14. GitHub 공개 전환 계획

- **왜** — 작업을 밖에서도 볼 수 있게 저장소를 공개하려는데, 공개로 바꾸기만 하면 커밋 215개의 옛 버전과 작성자 메일(개인·학교)까지 같이 공개된다 (사용자 요청)
- **한 것** — 공개되면 보이는 범위와 지금 상태를 파일 이름·크기·커밋 정보로 조사, 찾을 것 일곱 갈래, 공개 방식 비교(이 저장소를 고쳐서 vs 새 공개 저장소), 진행 묶음과 정할 것 D1–D7
- **결과** — 제안: 지금 저장소는 비공개로 두고 정리한 사본으로 새 공개 저장소(B1), 확인 전. GitHub 문서 확인: 강제 푸시해도 옛 커밋이 캐시·PR 에 남고, LFS 는 저장소를 다시 만들어야 지워지며, 남이 받는 LFS 도 우리 전송량(Free 월 10 GiB)으로 잡힌다. 파일 내용 검사는 아직 안 함
- **문서** — [PUBLIC_RELEASE.md](#doc-public-release)


<a name="doc-worklog--1107-15-공개-방식-결정--히스토리를-다시-써서-새-공개-저장소로-d1"></a>

### 11/07 15. 공개 방식 결정 — 히스토리를 다시 써서 새 공개 저장소로 (D1)

- **왜** — 커밋 기록이 있어야 꾸준히 진행한 것과 프로젝트가 발전한 과정이 보인다 (사용자). 그런데 새 커밋으로 지우면 옛 커밋에 그대로 남는다
- **한 것** — 히스토리 다시 쓰기에서 남는 것·바뀌는 것, 발전 과정을 살리는 기준 5가지, 새 저장소 만드는 법, 이후 작업 방식(비공개에서 하고 정기 내보내기 vs 공개 저장소로 옮기기) 비교. D 를 결정 목록으로 다시 정리하고 D8(저장소 이름) 추가
- **결과** — **D1 = B2 (11/07 사용자)**. 이후 작업은 제안 ①·매주. 남은 결정 D2–D8. 묶음 4 전에 git-filter-repo 설치 승인이 필요
- **문서** — [PUBLIC_RELEASE.md](#doc-public-release) 4–6절, 10절


<a name="doc-worklog--1107-16-미팅-기록-공개-결정과-형식-통일-시작"></a>

### 11/07 16. 미팅 기록 공개 결정과 형식 통일 시작

- **왜** — 미팅 기록은 방향이 왜 바뀌었는지 보여 주는 자료라 공개하기로 했다(사용자: 숨길 독창적 아이디어가 없다). 그런데 교수님 회신 원문이 그대로 나가고, 미팅 기록 9개 중 6개가 README 양식과 달라 읽기 어렵다
- **한 것** — D3 결정 기록, 작업 브랜치 `public-release`, 미팅 기록 양식 갱신("교수님이 나에게 준 의견만 적는다" 규칙은 사용자 확인으로 팀 action plan 을 적는 것으로 바꿈), 10/05 기록을 샘플로 양식에 맞춤
- **결과** — **D3 = 전부 공개 + 회신 원문 단락만 요약(모든 옛 버전) + 형식은 새 커밋으로 통일 (11/07 사용자)**. 샘플 확인 대기. D2(알리기)·D9(이름) 미정
- **문서** — [PUBLIC_RELEASE.md](#doc-public-release) 4.3절, [../meetings/README.md](../meetings/README.md)


<a name="doc-worklog--1107-17-미팅-기록-형식-통일-동의이름-결정"></a>

### 11/07 17. 미팅 기록 형식 통일, 동의·이름 결정

- **왜** — 공개 저장소에서 누가 미팅 기록을 열어도 같은 순서로 읽히게 하려고 (10/05 샘플을 사용자가 확인한 뒤 나머지)
- **한 것** — 09-21·09-28·10-28 을 양식에 맞춤(제목·머리말·action plan 소제목, 담당 줄), 11-02 는 머리말 표시와 뒤에 붙은 11/09 action plan 제목 단계만. `2026-11-2.md` → `2026-11-02.md` 로 이름을 바꾸고 링크 10곳 수정. 보고 메일·회신 원문 첨부는 그대로. README 기록 목록을 7개로
- **결과** — **D2 = 따로 받지 않음** (공개는 미팅에서 필요해져 시작한 작업, 교수님·동료가 이미 안다), **D9 = 담당 이름 그대로 — 석환·민수** (11/07 사용자). 본문 문장은 바꾸지 않았고, 담당 줄의 성을 뺀 것만 다르다
- **문서** — [../meetings/README.md](../meetings/README.md), [PUBLIC_RELEASE.md](#doc-public-release) 4.3절·10절


<a name="doc-worklog--1107-18-남은-결정-d4d14--결정을-다-정하고-한-번에-진행"></a>

### 11/07 18. 남은 결정 D4–D14 — 결정을 다 정하고 한 번에 진행

- **왜** — 남은 작업은 결정을 모두 정한 뒤 한 번에 진행하기로 했다 (사용자). 그러려면 검사에서 나올 것의 처리 기준까지 미리 정해야 했다
- **한 것** — 결정마다 선택지별 장단점 표로 하나씩 정함: 데이터 범위, 라이선스, 도구, 갱신 주기, 저장소 이름, 작성자·메시지·README, 검사 결과 처리, 접속 정보
- **결과** — D4 작은 텍스트 + 표본 `L01` 세 색(공개판은 일반 파일), D5 MIT, D6 도구 2개, D7 일주일 주기, D8 `urop-mirobot-vla`, D10 작성자 두 명·noreply, D11 세션 링크만 지움, D12 소개 단락·연락처, D13 처리 기준(사진 내용·GPS 는 안 봄), D14 접속 정보를 로컬 설정 파일로 (모두 11/07 사용자)
- **문서** — [PUBLIC_RELEASE.md](#doc-public-release) 3절, 4.4–4.6절, 5–7절, 10절


<a name="doc-worklog--1107-19-접속-정보를-코드에서-로컬-설정-파일로-d14"></a>

### 11/07 19. 접속 정보를 코드에서 로컬 설정 파일로 (D14)

- **왜** — 공개판 코드에 서버 주소·계정·SSH 포트가 박혀 있으면 안 되고, 자리표시로만 바꾸면 공개판 코드가 돌지 않는다 (사용자 결정: 코드를 고친다)
- **한 것** — `config/connection.local.json`(Git 제외)과 예시 파일. 서버 연결 프로그램은 이 파일을 읽고, Windows 설치 스크립트가 노트북에 같은 파일을 써 두며, Windows 실행기는 인자가 없으면 이 파일을 읽는다. 실행 문서에 설정 단계
- **결과** — 테스트 15개 통과(2개 추가). 서버 설정 파일 = 예전 기본값, 설치 스크립트에 자리표시 없음. 코드에 남은 공인 주소·포트 0. **Windows 실행은 미확인** — 노트북에서 다시 설치해 연결 확인 필요
- **문서** — [PUBLIC_RELEASE.md](#doc-public-release) 4.6절, [DEPLOY_MIROBOT.md](#doc-deploy-mirobot) 1-1절


<a name="doc-worklog--1107-20-readme-소개연락처와-license-d12d5"></a>

### 11/07 20. README 소개·연락처와 LICENSE (D12·D5)

- **왜** — 공개 저장소에 처음 온 사람이 설치 안내보다 먼저 무슨 프로젝트인지 보게 하고, 연락받을 메일은 바꿀 수 있는 곳(README)에 두기로 했다
- **한 것** — README 맨 위 "소개"(무엇을·왜·주차별로 한 것·읽는 순서·공개판 안내·라이선스), 맨 아래 "연락처"(전석환 개인·학교 메일, 김민수는 비움). 원래 첫 문단은 "구조" 아래로. `LICENSE` (MIT, 2026 전석환, 김민수)
- **결과** — 비공개 README 에 넣어 공개판에도 같이 나간다. 공개판에서는 README 의 clone 주소만 공개 저장소 주소로 바꾼다 (규칙)
- **문서** — [../../README.md](../../README.md), [PUBLIC_RELEASE.md](#doc-public-release) 4.5절


<a name="doc-worklog--1107-21-공개-전-검사--토큰키-0-바꿀-것-정리"></a>

### 11/07 21. 공개 전 검사 — 토큰·키 0, 바꿀 것 정리

- **왜** — 히스토리를 다시 쓰기 전에, 공개되면 안 되는 것이 모든 커밋의 어느 파일 버전에 있는지 알아야 규칙을 만들 수 있다
- **한 것** — 도구 2개 설치(저장소 밖). gitleaks 로 히스토리 전체, 정규식으로 서로 다른 파일 버전 24,535개와 커밋 메시지, pptx·zip 안의 글자, 교수님 인용 문장, 외부 코드 라이선스
- **결과** — **토큰·비밀번호·키 0**. 서버 IP·계정·SSH 포트·동료 계정·교수님 인용 3곳·세션 링크를 규칙으로 정리(값은 저장소 밖). 처음 센 커밋 215개는 로컬 체크포인트 3개가 섞인 숫자였다(실제 212개)
- **문서** — [PUBLIC_RELEASE.md](#doc-public-release) 12절


<a name="doc-worklog--1107-22-히스토리-다시-쓰기와-확인-저장소-밖-복제본"></a>

### 11/07 22. 히스토리 다시 쓰기와 확인 (저장소 밖 복제본)

- **왜** — 정한 규칙으로 공개판 히스토리를 만들고, push 전에 빠진 것이 없는지 확인해야 한다
- **한 것** — 저장소 밖 복제본에서 git-filter-repo 로 다시 쓰기, 다시 검사, 파일 목록·링크·크기 비교, 같은 규칙으로 한 번 더 돌려 해시 비교. 매주 쓸 `export.sh`·`verify.py`
- **결과** — 커밋 216개·작성자 2명·지금 파일 2,678개·510 MB, 남으면 안 되는 문자열 0, 새로 깨진 링크 0, 두 번 돌려 같은 해시. **최종 검토와 Windows 연결 시험 대기**
- **문서** — [PUBLIC_RELEASE.md](#doc-public-release) 6절·12절


<a name="doc-worklog--1107-23-최종-검토--인용-요약-말투-지시--의견-받은-코드-출처"></a>

### 11/07 23. 최종 검토 — 인용 요약 말투, "지시" → "의견", 받은 코드 출처

- **왜** — 공개 전에 사용자가 확인할 것(요약 문장, 받은 코드, 그대로 둔 것, README)을 하나씩 정했다. 그 과정에서 교수님은 방향만 알려 주셨는데, 문서에는 결정까지 교수님이 한 것처럼 적혀 있다는 점이 드러났다
- **한 것** — 요약 문장을 의견·제안 투로, 교수님 관련 "지시" 표현을 "의견" 으로(지금 파일은 정정 커밋, 옛 버전은 규칙), W9 절차서 사본 삭제, README 두 줄
- **결과** — 결정은 모두 사용자 (11/07). 남은 것은 Windows 연결 시험, GitHub 에 올리기(사용자), `main` 합치기
- **문서** — [PUBLIC_RELEASE.md](#doc-public-release) 13절


<a name="doc-worklog--1109-24-windows-실행기가-모르는-인자를-무시하던-문제"></a>

### 11/09 24. Windows 실행기가 모르는 인자를 무시하던 문제

- **왜** — 연결 시험 1단계에서 노트북의 예전 실행기(11/06)에 `-Stop` 을 주자, 인자가 오류 없이 무시되고 연결 프로그램과 터널이 켜졌다 (로봇은 움직이지 않음, 노트북에서 바로 끔)
- **한 것** — `start_mirobot_windows.ps1` 에 `[CmdletBinding()]` — 정의되지 않은 인자가 들어오면 오류로 멈춘다
- **결과** — 새 실행기는 다음 설치 때 노트북에 들어간다. 그 전까지 노트북의 예전 실행기에는 `-Stop` 을 쓰지 않는다
- **문서** — [PUBLIC_RELEASE.md](#doc-public-release) 4.6절


<a name="doc-worklog--1109-25-windows-연결-시험--설정-파일로-연결-성공-d14"></a>

### 11/09 25. Windows 연결 시험 — 설정 파일로 연결 성공 (D14)

- **왜** — 접속 정보를 코드에서 설정 파일로 옮긴 뒤, Windows 쪽(PowerShell)은 서버에서 실행해 볼 수 없어서 `main` 에 합치기 전에 노트북에서 확인해야 했다
- **한 것** — 노트북에 새 코드로 다시 설치(서버 설치 주소는 30분 제한으로 열었다가 닫음), 실행기를 끄고 인자 없이 다시 켜기, 서버에서 `run_mirobot_local.sh --devices`. 동료의 11/08 변경(키 여러 개 등록)에 맞게 연결 테스트 하나 수정
- **결과** — 설정 파일 생김, `WINDOWS_CONNECTED`, 인자 없이 켜도 설정 파일 값으로 터널 연결, 서버에서 COM3·D405·오류 없음 확인. 로봇은 움직이지 않음
- **문서** — [PUBLIC_RELEASE.md](#doc-public-release) 4.6절·13절


<a name="doc-worklog--1109-26-main-에-합치고-공개"></a>

### 11/09 26. main 에 합치고 공개

- **왜** — 연결 시험까지 끝나 비공개 `main` 에 합치고, 정리한 공개판을 새 저장소에 올릴 차례였다
- **한 것** — `public-release` 를 `main` 에 합침(충돌 두 파일은 D14 판), 비공개 저장소에 push 하고 브랜치를 지움, 합친 `main` 으로 공개판을 다시 만들어 확인. 사용자가 `urop-mirobot-vla` 에 올리고 Public 전환, 협업자 추가, 규칙 폴더 백업
- **결과** — 공개 저장소 `github.com/williamjeon7/urop-mirobot-vla` (`main` `8f878ae`, 커밋 227개). 밖에서 확인: MIT, 기여자 두 계정 연결, 표본 사진 정상, 회신 요약. 다음 주부터 같은 규칙으로 갱신
- **문서** — [PUBLIC_RELEASE.md](#doc-public-release) 6절·13절


<a name="doc-worklog--1109-27-실물-집기-결과와-학습-환경-정리"></a>

### 11/09 27. 실물 집기 결과와 학습 환경 정리

- **왜** — 11/08–11/09 에 실물 시행 15개(I1–I5 × 세 색)가 쌓였는데, 그 사이 안전 한계·종료 규칙이 여러 번 바뀌어 결과를 한곳에서 비교할 문서가 필요했다. 실험 모델이 어떤 GPU·데이터로 학습됐는지도 함께 정리했다
- **한 것** — 15개 시행의 설정·종료 원인·판정을 모아 표로 정리, I5 영상 검토(Claude 칸)와 I2blue 검토 근거 정정, 공식 문서와 학습 설정·로그에서 두 단계 학습 환경 정리
- **결과** — 성공 6/15(40%), 실행 오류 2회를 빼면 6/13(46%). 색별 red 40%·green 60%·blue 20%. 판정은 Claude 영상 검토 기준이고 사람의 최종 판정 칸은 비어 있음
- **문서** — [ExperimentResult.md](#doc-experimentresult), [GPUTraining.md](#doc-gputraining)

---

<a name="doc-data-check"></a>

## W10 녹화 → Cosmos 학습 데이터 점검


> **기록** · 확인 2026-11-05 · 기준 `Mirobot_data/W10` L01–L20 (60개, 커밋 `15cebaee`), `cosmos-policy@18a2acc`
> 이번 주 수집한 실물 녹화를 Cosmos Policy 학습에 바로 넣을 수 있는지 서버에서 확인한 것. 단계, 결과, 남은 결정.

계획: 이번 주 세부 계획 11/5 "수집한 데이터를 Cosmos Policy 에 바로 넣을 수 있는 상태인지 확인" ([../meetings/2026-11-02.md](../meetings/2026-11-02.md) action plan 1·2번).
노트북 쪽 1차 점검(11/04): [HDF5_ALIGNMENT.md](#doc-hdf5-alignment) — 정렬 기준과 미통과 5개. 수집 방법: [../../Mirobot_data/README.md](../../Mirobot_data/README.md).


<a name="doc-data-check--0-결론"></a>

### 0. 결론

- **지금 있는 55개는 Cosmos Policy 에 바로 넣을 수 있다** — `data/hdf5_w10/` (11/05). 구조·T5 검사, 실제 Cosmos 로더(`training_ready`), 학습 설정(`--dryrun`) 모두 통과
- 55개 = 17,320칸, 빨강 19 (5,989칸) · 초록 19 (6,057칸) · 파랑 17 (5,274칸). 60개 중 5개는 정렬 기준 미통과로 뺐다 (2절)
- **미통과 5개는 90개를 다 찍은 뒤 다시 찍는다** (11/05 사용자). 새 녹화가 오면 `tools/build_real_dataset.py` 를 다시 돌린다 (6절)
- 학습 전에 정할 것 하나 — action 라벨 방식 ([POLICY_RUN.md](#doc-policy-run) 3절). 지금 HDF5 는 W9 와 같은 시뮬 따라가기 라벨이다 (5절)


<a name="doc-data-check--1-단계와-도구"></a>

### 1. 단계와 도구

녹화(노트북) → 정렬(노트북, `prepare --max-frame-ms 70`) 까지는 노트북에서 끝나 있다. 서버에서 한 것:

| 단계 | 도구 | 하는 일 |
| --- | --- | --- |
| 1. 녹화 점검 | `tools/inventory_recordings.py` (새로 만듦) | 폴더마다 완료·색 일치·PNG 수·F8 구간·`layout.json`·`real_success`·정렬 파일·입력 해시·카메라/로봇 간격을 보고 `ready` 를 고른다. 나머지 30개를 받은 뒤에도 같은 명령으로 다시 돌린다 |
| 2. HDF5 변환 | `docs/W9/d405/export_real_hdf5.py` (동료) | **색마다 따로** 돌린다 — `--target` 이 한 번에 넣은 모든 녹화에 붙고 metadata 색과 대조하지 않는다. action 라벨은 빈 탁상 시뮬 Panda 따라가기 (W9 와 같은 방식) |
| 3. T5 · 통계 | 복사 | 지시문 세 문장이 1차와 같아 `data/hdf5_mix/t5_embeddings.pkl` 을 그대로(해시 같음). 통계는 공식 LIBERO (`dataset_statistics.json`, HF 캐시 것과 같음) |
| 4. 구조 검사 | `docs/W9/d405/check_dataset.py` (동료) | 키·모양·dtype·유한값·action 범위·쿼터니언·0.05 s 간격, 파일 이름 = 지시문, T5 |
| 5. 로더 검사 | `tools/check_cosmos_dataset.py` | 학습과 같은 인자로 Cosmos `LIBERODataset` 을 만들어 샘플을 뽑는다 (실제 T5, 공식 통계) |
| 6. 학습 설정 | `docs/W9/d405/train.py --dryrun` (동료) | GPU 없이 실제 Cosmos 학습 설정을 풀어 손목 전용 값(state_t 7 등)이 맞는지 |

산출물은 `data/hdf5_w10/` — `mirobot_real/*.hdf5`(git 제외), `t5_embeddings.pkl`, `dataset_statistics.json`, 검사 결과 json.


<a name="doc-data-check--2-녹화-점검-60개"></a>

### 2. 녹화 점검 (60개)

```bash
cosmos-policy/.venv/bin/python -m tools.inventory_recordings Mirobot_data/W10    # → docs/W10/data/inventory_W10.json
```

| 항목 | 결과 |
| --- | --- |
| `ready` | **55개, 17,320칸** — 빨강 19 · 초록 19 · 파랑 17. 세 색이 다 있는 배치 16개 (L09·L10·L13·L19 빼고) |
| 60개 공통 | 완료, 폴더 색 = metadata 색 = reference, PNG 수 = `frames.jsonl`, F8 구간 하나, **`?` 원문(`raw`) 저장됨** |
| 카메라 저장 속도 | 대부분 11–12.4 fps, 정렬 최대 오차 41.8–66.3 ms (ready 55개) |
| 미통과 | 5개 — 아래 |

노트북 점검(HDF5_ALIGNMENT.md)과 숫자가 같다.

**미통과 5개.**

| 녹화 | 이유 | 들여다본 것 (11/05) |
| --- | --- | --- |
| L09_blue, L10_blue | 카메라가 초당 4장밖에 저장 못 함(정렬 오차 121–147 ms), `layout.json`·성공 기록 없음 | 다시 찍어야 한다 |
| L13_red, L13_blue, L19_green | 정렬 오차 70.4 · 70.4 · 71.4 ms — 기준 70 ms 를 **한 칸만** 넘는다 | 넘는 칸은 다가가는 도중(칸 87 · 210 · 42, 닫기 전)이고 두 번째로 큰 오차는 64.5 · 67.2 · 67.3 ms. 앞뒤를 잘라 통과시킬 수는 없다(시연 앞부분이 사라진다) |

- **결정 (11/05, 사용자)** — 90개를 다 찍은 뒤 미통과 녹화를 다시 찍는다. 블록 자리는 같은 배치 다른 색의 `layout.json` 에 있다 (L09·L10 은 파랑만 빠졌다)


<a name="doc-data-check--3-hdf5-변환-55개"></a>

### 3. HDF5 변환 (55개)

| 항목 | 결과 |
| --- | --- |
| 변환 | 55개 모두 성공 (색마다 따로, `--real-success`). 파일 이름 `MIROBOT_L01_red_SCENE1_pick_up_the_red_block_on_the_table_demo.hdf5` — `SCENE1` 뒤가 지시문 |
| 크기 | 2.7 GB (`data/hdf5_w10/mirobot_real/`, git 제외) |
| 칸 수 | 녹화당 평균 315칸 (232–397) |
| action 라벨 | 위치 칸 최대 0.256 · 평균 0.044, 회전 칸 최대 0.013, 자르기(크기 1 초과) 0칸. 집게는 녹화마다 정확히 한 번 닫힌다 (닫힌 칸 24%) |
| 시뮬 따라가기 오차 | 평균 3.04 mm, 녹화별 최대 5.8–6.7 mm, 회전 최대 0.39°. 잠정 기준 5 mm 를 49/55 개가 한 번은 넘는다 — W9 영상1–10 도 모두 넘었다 ([../W9/FOLLOW.md](../W9/README.md#doc-follow) 4절). 라벨 방식 결정(5절)과 이어진다 |
| proprio | 손가락 0.0140–0.0398 (B'), 손 자세 쿼터니언 4칸은 상수(보고 자세 A·B·C = 0) — 공식 통계로 펴므로 문제 없다 |
| 허용치 기록 | 변환기가 정렬 보고서에 키가 없어 `accepted_max_frame_ms` 를 **40** 으로 적었다 → 실제 기준 **70** 으로 고쳐 적었다(설명 속성 `accepted_max_frame_ms_note` 추가). 로더는 이 값을 읽지 않는다 |


<a name="doc-data-check--4-로더학습-설정"></a>

### 4. 로더·학습 설정

| 검사 | 결과 |
| --- | --- |
| 구조·T5 (`check_dataset`) | 55개 · 17,320칸 · 지시문 3개, 모두 T5 임베딩 있음 |
| Cosmos 로더 (`check_cosmos_dataset`) | `passed`, **`training_ready: true`**, 손목 전용, 실제 T5, 공식 통계, 정규화 값 유한, 샘플 111개 · 배치 video (2, 3, 25, 224, 224) · actions (2, 16, 7) → `data/hdf5_w10/loader_validation.json` |
| 학습 설정 (`train --dryrun`) | `passed` — 손목 전용, `state_t` 7, 조건 프레임 3, `chunk_duration` 25, `fsdp_shard_size` 2, 외부 영상 없음 → `data/hdf5_w10/training_config_validation.json` |

- `--dryrun` 은 GPU 메모리를 쓰지 않지만, 설정을 읽을 때 모델 코드가 flash-attn 을 확인해서 **CUDA 가 보여야** 한다 (`CUDA_VISIBLE_DEVICES=''` 이면 실패)
- 학습 출력 폴더 이름은 `outputs/cosmos_policy/w9_mirobot/<job>` 이다 — `train.py` 의 `job.group` 이 `w9_mirobot` 으로 고정돼 있다 (동작에는 상관없음)


<a name="doc-data-check--5-학습-전에-정할-것--action-라벨-방식"></a>

### 5. 학습 전에 정할 것 — action 라벨 방식

지금 HDF5 의 action 은 W9 와 같은 **시뮬 Panda 따라가기 라벨**이다. 이 라벨로 학습한 정책을 실물에서 돌리면 action 을 Mirobot 목표로 바꾸는 방법이 문제가 된다 —
16개 묶음을 차례로 더하면 끝 목표가 평균 44 mm 어긋난다 ([POLICY_RUN.md](#doc-policy-run) 3절, 후보 A·B·C). C(라벨을 실물 자세 차이로 다시 만들기)로 가면 **학습 전에** HDF5 를 다시 만들어야 한다.
다시 만드는 데 시뮬이 필요 없어 금방이다 (변환기의 `action_generator` 인자).


<a name="doc-data-check--6-다시-하기--새-녹화가-왔을-때"></a>

### 6. 다시 하기 — 새 녹화가 왔을 때

```bash
git pull --ff-only && git lfs pull
cosmos-policy/.venv/bin/python -m tools.build_real_dataset Mirobot_data/W10 --out data/hdf5_w10      # 점검 → 변환 → 허용치 → T5·통계 → 구조 검사
# 끝에 찍히는 두 명령: Cosmos 로더 검사, 학습 설정 --dryrun
```

- 이미 만든 HDF5 는 입력이 같으면 확인만 한다(55개 3초). 새 녹화만 만든다 (녹화당 약 45 s, 6개씩 동시에)
- 다시 찍은 녹화는 새 이름(`L13_red_2`)으로 저장된다 — 녹화 도구가 같은 이름이면 시작 전에 멈춘다. 점검 도구는 `_2` 붙은 이름도 같은 배치·색으로 읽고, 옛 `L13_red` 는 ready 가 아니라 저절로 빠진다
- ready 가 아닌데 폴더에 남은 HDF5 가 있으면 경고한다 (학습에 들어가므로 직접 확인)
- 표만 보려면 `cosmos-policy/.venv/bin/python -m tools.inventory_recordings Mirobot_data/W10`

학습 명령(GPU — tmux 에서 직접)은 1차와 같고 데이터 폴더와 이름만 바꾼다 ([../W9/FINETUNE.md](../W9/README.md#doc-finetune) 3절):

```bash
cosmos-policy/.venv/bin/python -m docs.W9.d405.train --cosmos-repo cosmos-policy --data-dir data/hdf5_w10 \
  --checkpoint "$CKPT" --gpus 2 --steps 2000 --job-name <이름> --run
```

---

<a name="doc-deploy-mirobot"></a>

## 학습한 W10 모델을 실제 Mirobot에서 실행하기


> **절차** · 확인 2026-11-07 · 기준 `w10_mirobot_l01_l30_follow_4000/iter_000004000`
> Windows 노트북에 연결한 Mirobot과 D405를 OASYS의 VS Code 터미널에서 실행한다.

처음 사용하는 경우에는 1절부터 순서대로 진행한다. 설치가 끝난 뒤에는 연결 상태에 따라 시작할 곳이 달라진다.

| 언제 | 할 일 | 읽을 곳 |
| --- | --- | --- |
| 처음 설치하거나 Windows 코드를 새로 받을 때 | 자동 설치와 SSH 키 등록 | [1. 처음 한 번 설치하기](#doc-deploy-mirobot--1-%EC%B2%98%EC%9D%8C-%ED%95%9C-%EB%B2%88-%EC%84%A4%EC%B9%98%ED%95%98%EA%B8%B0) |
| 다음날, 재부팅 후, 연결창을 닫았을 때 | Windows 연결 프로그램 다시 켜기 | [2. 실험을 시작할 때 연결하기](#doc-deploy-mirobot--2-%EC%8B%A4%ED%97%98%EC%9D%84-%EC%8B%9C%EC%9E%91%ED%95%A0-%EB%95%8C-%EC%97%B0%EA%B2%B0%ED%95%98%EA%B8%B0) |
| 연결된 상태에서 실험을 한 번 더 할 때 | 배치 확인, 색 선택, 모델 실행 | [3. 매 실험마다 실행하기](#doc-deploy-mirobot--3-%EB%A7%A4-%EC%8B%A4%ED%97%98%EB%A7%88%EB%8B%A4-%EC%8B%A4%ED%96%89%ED%95%98%EA%B8%B0) |

한 실험이 끝나도 Windows 연결 프로그램은 계속 사용할 수 있다. 색을 바꿀 때마다 설치나 키 등록을 반복할 필요는 없다.


<a name="doc-deploy-mirobot--먼저-알아둘-두-터미널"></a>

### 먼저 알아둘 두 터미널

Mirobot과 D405의 USB는 Windows 노트북에 꽂는다. 모델과 가중치는 OASYS에 둔다.
같은 VS Code 창에서 다음 두 터미널을 사용한다.

| 터미널 | 구분하는 법 | 하는 일 |
| --- | --- | --- |
| OASYS Bash | `<SERVER_USER>@OASYS:~/UROP$` | 설치 준비, 연결 확인, 모델 실행 |
| Windows 로컬 PowerShell | `PS C:\...>` | 최초 설치 명령 실행, USB 연결 프로그램 유지 |

Windows 로컬 터미널은 현재 `UROP [SSH: OASYS]` 창에서 **Ctrl+Shift+P → `Terminal: Create New Integrated Terminal (Local)`**로 연다. 시작 화면으로 돌아갈 필요는 없다. [VS Code 안내](https://code.visualstudio.com/docs/terminal/advanced#_local-terminals-in-remote-windows)

새 로컬 터미널이 Git Bash나 명령 프롬프트로 열렸다면 `powershell.exe -NoProfile`을 입력해 PowerShell로 바꾼다. `PS C:\...>`가 표시되는지 확인한다.

아래 명령은 OASYS의 `<USER_PATH>/UROP`에 코드와 학습 가중치가 준비된 환경을 기준으로 한다. 다른 서버를 처음 구성한다면 [외부 저장소 준비](../VENDORED.md)와 [모델 준비](../MODELS.md)를 먼저 확인한다.


<a name="doc-deploy-mirobot--1-처음-한-번-설치하기"></a>

### 1. 처음 한 번 설치하기


<a name="doc-deploy-mirobot--1-1-장치를-연결하고-설치-준비-명령-실행"></a>

#### 1-1. 장치를 연결하고 설치 준비 명령 실행

Mirobot 전원을 켜고 Mirobot과 D405를 Windows 노트북에 USB로 연결한다.
장치를 사용 중인 녹화 프로그램, 시리얼 모니터, 카메라 뷰어는 닫는다.

OASYS Bash에서 실행한다. 처음 한 번은 서버 접속 정보 파일부터 만든다 (Git 에 올라가지 않는 파일).

```bash
cd <USER_PATH>/UROP
cp -n config/connection.example.json config/connection.local.json   # 처음 한 번 — OASYS 주소·계정·SSH 포트를 채운다
bash tools/connect_windows.sh
```

이 명령은 필요한 서버 환경을 준비하고, Windows에서 실행할 `irm ... | iex` 한 줄을 출력한다. 이 주소는 **이 터미널에서 `Ctrl+C` 로 끌 때까지 만료 없이 몇 번이든** 쓸 수 있다. 설치할 때마다 그 시점의 서버 코드를 보낸다. 시간 제한이 필요하면 `--ttl 900` 처럼 초를 준다.
서버 접속 정보는 `config/connection.local.json` 에서 읽고, 설치하면서 Windows 의 `mirobot-policy\config\connection.local.json` 에도 같은 값을 저장한다. 그 뒤 Windows 연결 프로그램은 이 파일을 읽는다.


<a name="doc-deploy-mirobot--1-2-출력된-한-줄을-windows에서-실행"></a>

#### 1-2. 출력된 한 줄을 Windows에서 실행

같은 VS Code 창에서 Windows 로컬 PowerShell을 연다.
1-1에서 출력된 한 줄을 그대로 붙여 넣는다. 예전에 사용한 주소를 다시 쓰지 않는다.

설치 프로그램이 다음 작업을 처리한다.

- 현재 서버 코드를 Windows의 `$HOME\mirobot-policy`에 받는다.
- 전용 SSH 키를 만들고 공개키를 서버에 등록한다. 기존 키는 보존한다.
- Python 3.10, `urop` 가상환경, 로봇·카메라 패키지를 준비한다.
- USB 연결 프로그램과 SSH 역터널을 시작한다.

ZIP을 따로 내려받거나, 공개키를 복사해서 전달하거나, `pip install`을 직접 입력할 필요는 없다.
서버로 보내는 키는 로봇 연결용 포트 전달에 사용한다. 개인키는 Windows에 남는다.

로컬 PowerShell에서 연결 주소에 접속하지 못하면 VS Code의 **Ports** 탭에 `8766`이 있는지 확인한다.
없으면 **Ctrl+Shift+P → `Forward a Port` → `8766`**을 실행한다.
**Local Address**에 다른 로컬 포트가 표시되면 출력된 명령의 `127.0.0.1:8766` 부분만 그 주소에 맞춘다.


<a name="doc-deploy-mirobot--1-3-설치-완료-확인"></a>

#### 1-3. 설치 완료 확인

Windows 터미널에 `Keep this window open`이 나오면 그 터미널을 계속 켜 둔다.
OASYS에 `WINDOWS_CONNECTED`가 나오면 임시 설치 서버는 자동으로 닫힌다.
설치 과정에서는 로봇을 움직이거나 녹화하지 않는다.

이제 OASYS Bash에서 확인한다.

```bash
bash tools/run_mirobot_local.sh --devices
bash tools/run_mirobot_local.sh --check
```

`--devices`에서 `COM3`와 D405 `262422272124`가 보이고, `--check`가 다음 문장으로 끝나면 연결이 준비된 것이다.

```text
Bridge, latest RGB, Cartesian state and preprocessing: OK (no commands sent)
```

연결 확인은 모델을 불러오거나 로봇을 움직이지 않는다. 영상과 I 번호도 만들지 않는다.
전원을 켠 뒤 `Locked`나 `A106`이 나오면 5절의 초기화를 먼저 진행한다.
처음 설치한 날에는 2절을 건너뛰고 3절로 간다.


<a name="doc-deploy-mirobot--2-실험을-시작할-때-연결하기"></a>

### 2. 실험을 시작할 때 연결하기

설치 후 다음날 다시 실험하거나 Windows 연결 터미널을 닫았을 때 사용하는 절차다.
연결이 계속 살아 있으면 이 절도 건너뛴다.


<a name="doc-deploy-mirobot--2-1-windows-연결-프로그램-다시-켜기"></a>

#### 2-1. Windows 연결 프로그램 다시 켜기

Mirobot 전원과 두 USB 연결을 확인한다. 같은 VS Code 창에서 Windows 로컬 PowerShell을 열고 실행한다.

```powershell
& "$HOME\mirobot-policy\start_mirobot_windows.cmd"
```

이 프로그램은 기존 가상환경과 SSH 키를 사용한다. 시작할 때 패키지를 확인하는 `pip` 출력이 나오는 것은 정상이다.
최초 설치용 `connect_windows.sh`나 임시 `irm` 명령은 다시 실행하지 않는다.

브리지와 SSH 터널은 이 Windows 터미널에서 계속 실행한다. SSH 연결이 끊어져도 브리지는 유지하고 터널을 자동 재연결한다.
이미 연결 프로그램이 켜져 있으면 새로 하나 더 띄우지 않는다.


<a name="doc-deploy-mirobot--2-2-oasys에서-연결-확인"></a>

#### 2-2. OASYS에서 연결 확인

기존 OASYS Bash를 선택해 실행한다.

```bash
cd <USER_PATH>/UROP
bash tools/run_mirobot_local.sh --check
```

오류가 없으면 3절로 간다. `Connection refused`가 나오면 Windows 연결 프로그램의 오류부터 확인한다.
`Locked`나 `A106`이 나오면 아래 2-3으로 호밍한다.


<a name="doc-deploy-mirobot--2-3-호밍하기"></a>

#### 2-3. 호밍하기

연결 프로그램은 시작할 때 호밍하지 않는다. 전원을 켠 직후, `Locked`·`A106`이 나올 때, 손으로 로봇을 움직였을 때 실행한다.
3-3의 실제 집기 실행은 **호밍하지 않는다.** 그리퍼를 열고 초기 위치로만 간다. 그래서 그날 처음 실행하기 전, 전원을 켠 뒤, 잠겼을 때는 여기서 먼저 호밍한다.

**실제로 로봇이 움직인다.** 로봇 주변을 비우고 OASYS Bash에서 실행한다. Windows 연결 터미널은 켜 둔다.

```bash
urop/bin/python - <<'PY'
from server.policy_client import PolicyClient
result = PolicyClient("http://127.0.0.1:8891").prepare()
print("초기화 완료:", result["state"], result["cart6"])
PY
bash tools/run_mirobot_local.sh --check
```

하는 일: 호밍(`$H`) → 그리퍼 열기(`M4 S40`) → 초기 위치 `X198.67 Y0 Z230.72 A0 B0 C0` 이동과 도착 확인. 모델과 녹화는 시작하지 않는다.
`초기화 완료: Idle` 과 초기 위치 좌표가 나오면 정상이다. `fault`가 보고되면 2-1의 연결 프로그램을 다시 켠 뒤 실행한다.


<a name="doc-deploy-mirobot--3-매-실험마다-실행하기"></a>

### 3. 매 실험마다 실행하기

여기부터는 OASYS Bash만 사용한다. Windows 연결 터미널은 켜 둔 상태로 둔다.


<a name="doc-deploy-mirobot--3-1-블록과-카메라-확인"></a>

#### 3-1. 블록과 카메라 확인

카메라 장착 방향, 작업대, 공구를 시연 수집 때 조건에 맞춘다.
빨강·초록·파랑 블록을 놓고 이번에 집을 색을 정한다. 블록 좌표는 묻지 않고 실행 뒤 자동으로 잰다([블록 좌표](#doc-deploy-mirobot--%EB%B8%94%EB%A1%9D-%EC%A2%8C%ED%91%9C-%EC%8B%A4%ED%96%89-%EB%92%A4-%EC%9E%90%EB%8F%99-%EC%B8%A1%EC%A0%95--%EC%A7%81%EC%A0%91-%EC%A0%81%EB%8A%94-%EC%B9%B8)).
로봇 주변을 비운 뒤 연결을 확인한다.

```bash
bash tools/run_mirobot_local.sh --check
```

영상 저장 없이 연결만 확인하려면 여기까지 실행하면 된다.
미리보기는 저장·녹화를 하지 않는다. 아래 실제 실행(3-3)은 영상을 저장한다.


<a name="doc-deploy-mirobot--3-2-처음에는-명령-미리보기"></a>

#### 3-2. 처음에는 명령 미리보기

처음 모델을 실행하거나 배치를 바꿨다면 먼저 빨강 블록 명령을 확인한다.

```bash
bash tools/run_mirobot_local.sh --color red --max-steps 4 --no-record-video
```

모델이 명령을 계산하고 `preview:` 4줄을 출력한다. 로봇은 움직이지 않으며, 호밍이나 그리퍼 조작도 하지 않는다.
미리보기는 시행이 아니므로 **아무것도 저장하지 않고 번호(`I1red` 등)도 쓰지 않는다.** 화면 출력으로 손목 영상의 방향과 색, 명령 값이 학습 때 조건에 맞는지 확인한다.
미리보기 기록이 필요하면 `--save` 를 붙인다. 그러면 실제 실행과 같은 방식으로 다음 번호 폴더에 저장된다.

오류가 나오면 3-3을 실행하지 말고 [문제가 생겼을 때](#doc-deploy-mirobot--5-%EB%AC%B8%EC%A0%9C%EA%B0%80-%EC%83%9D%EA%B2%BC%EC%9D%84-%EB%95%8C)를 확인한다.


<a name="doc-deploy-mirobot--3-3-실제로-집기-동작-실행하기"></a>

#### 3-3. 실제로 집기 동작 실행하기

미리보기를 확인한 뒤 실행한다. 이 명령은 실제 로봇을 움직인다.
픽업을 시각적으로 확인할 때까지 action을 반복하고, 실행 영상을 MP4로 저장한다(4절).

```bash
bash tools/run_mirobot_local.sh --color red --execute --until-pickup --open-loop-steps 16 --motion-scale 3 --max-step-mm 24 --pickup-timeout 600
```

한 번 실행할 때마다 다음 순서로 진행한다.

1. 로봇이 `Idle`(멈춰 있고 잠기지 않음)인지 확인한다. **호밍은 하지 않는다.** `Locked` 등이면 움직이지 않고 멈추므로 [2-3. 호밍하기](#doc-deploy-mirobot--2-3-%ED%98%B8%EB%B0%8D%ED%95%98%EA%B8%B0) 뒤 다시 실행한다.
2. 그리퍼를 `M4 S40`으로 열고 1초 기다린다.
3. 지금 자세에서 초기 위치 `X198.67 Y0 Z230.72 A0 B0 C0`로 바로 이동해 도착(2 mm·1° 이내)을 확인한다. 브리지가 한 번에 25 mm까지만 받으므로 멀면 24 mm씩 이어서 간다. 이동 경로에 블록이나 손이 없게 한다.
4. 모델을 준비하고 관측, 추론, 한 action 이동을 반복한다.
5. 그리퍼가 닫히고 로봇이 15 mm 이상 상승한 뒤, 블록이 연속 관측에서 그리퍼 근처에 유지되면 집기로 보고 정지한다. 세 색을 모두 본다. 지시한 색이면 **성공으로 자동 기록**하고, **다른 색이면 그 자리에서 멈추고 실패로 자동 기록**한다(유형 `wrong_object`, 집은 색). `result.md` 에는 "성공 (자동 판정, 영상 확인 전)"처럼 표시된다. 자동 확인은 바닥에 놓인 블록을 들린 것으로 잘못 볼 수 있으므로, 영상을 보고 정답을 넣으면 그 값으로 바뀐다("사람의 최종 판정").
6. 정책 로그와 MP4 영상을 OASYS 시행 폴더에 저장한다. 영상을 남기지 않으려면 명령 끝에 `--no-record-video` 를 붙인다.
7. **초기 위치로 돌아간다.** 어떤 이유로 끝났든(집기·다른 색·한계·시간 초과) 먼저 제자리에서 Z 230.72 mm 까지 올린 뒤 초기 위치 `X198.67 Y0 Z230.72` 로 간다. 블록 위를 낮게 가로지르지 않기 위해서다. 그리퍼는 그대로 둔다(들고 있던 블록은 들고 온다). `Ctrl+C` 로 멈췄거나 로봇이 `Idle` 이 아니면(고장·잠김) 움직이지 않는다. 기록은 `return_to_initial.jsonl`, 결과는 `launch.json` 의 `return_to_initial`. 돌아가지 않게 하려면 `--no-return` 을 붙인다.

초기화가 실패하면 모델 동작으로 넘어가지 않는다.

**실행 중 화면 보기:** 실행을 시작하면 터미널에 `실시간 화면: http://127.0.0.1:8893` 이 나온다. 화면은 모델을 불러온 뒤부터 갱신된다. VS Code 오른쪽 아래 **Open in Browser** 알림을 누르거나, **Ports** 탭에서 `8893` 의 지구본 아이콘을 눌러 노트북 브라우저로 연다. 손목 카메라 사진과 지시 색·추론·동작 번호·단계·로봇 XYZ 가 보인다. 실행이 원래 받는 관측 사진을 그대로 보여 주므로 로봇 쪽 통신은 늘지 않고, 초당 몇 장 갱신된다(영상처럼 매끄럽지 않다). 끄려면 명령 끝에 `--live-view-port 0`.

**녹화 구간:** 호밍·초기 위치 이동·모델 준비가 끝나고 **로봇이 정책으로 처음 움직이기 직전**에 시작해서, 실행이 끝나는 순간에 멈춘다. 끝나는 경우는 집기 판정·다른 색 집기(5번), 시간 초과(600초), 안전 정지(도착 오차·위치 차이 등), `Ctrl+C` 다. 어느 경우든 그때까지의 영상이 저장되고, 끝난 이유는 `result.md` 의 "종료·판정 근거"에 적힌다.
영상 0초는 첫 이동 명령 직전이다. 실행 기록 시각과의 차이는 `result.json` 의 `failure_detection.video_start_rollout_t_s` 에 있다.
픽업 실행은 예측 chunk에서 최대 16 action을 실행한 뒤 다시 관측하고 추론한다.
XYZ 이동량은 학습 action의 2배로 적용하되 action 값은 ±1로 제한하고, 한 목표 이동은 최대 24 mm로 제한한다. 이는 Windows bridge의 25 mm hard limit보다 낮다. 픽업 판정에는 목표색 영역의 크기와 위치 안정성도 사용한다. 각 목표 도착은 확인하며, 실제/가상 위치 차이가 12 mm를 넘거나 600초 안에 픽업을 확인하지 못하면 안전 종료한다.
**X·Y·Z 범위 제한 없음 (11/09):** 서버는 자체 X·Y·Z 범위를 두지 않고 모델이 정한 위치로 보낸다. 다만 Windows 브리지가 거절하는 값은 보내면 실행이 멈추므로, 브리지가 `/health` 로 알려 주는 한계 안으로만 잘라서 계속 간다. 새 브리지(11/09 이후 설치)의 한계는 작업대 바닥 Z 60 mm, 팔이 닿는 수평 반경 280 mm, 자세각 ±30°, 한 번 이동 25 mm 뿐이다. 11/08–11/09 에 설치한 브리지는 X 145–265, Y ±175, Z 위 275 mm 범위도 검사하므로(11/09 X 범위 자동 종료의 원인), 그 브리지에서는 서버가 이 범위 안으로 자른다. 범위를 없애려면 1절 자동 설치로 Windows 코드를 갱신한다. 한 동작 이동은 `--max-step-mm`(24)·5° 로 줄인다. 실제·가상 자세 차이로 멈추는 검사는 기본으로 끈다. 자른 동작 수는 `summary.json` 의 `clamped_steps`, 원래 목표는 `events.jsonl` 의 `policy_cart6`·`clamped`, 적용한 한계는 `limits` 이벤트에 남는다.
영상 기반 판정은 조명이나 가림에 영향을 받을 수 있으므로 실행 중 로봇을 계속 지켜본다. 즉시 중단해야 하면 비상정지를 사용한다.


<a name="doc-deploy-mirobot--블록-좌표-실행-뒤-자동-측정--직접-적는-칸"></a>

##### 블록 좌표 (실행 뒤 자동 측정 + 직접 적는 칸)

정책은 손목 영상만 보고 끝까지 동작하므로(end-to-end) 실행 중에는 블록 좌표·크기·회전각을 묻지도 쓰지도 않는다. **모델에는 들어가지 않는다.**
실행이 끝나면 시행 폴더의 `layout.json` 에 세 블록 좌표를 한꺼번에 쓴다.

| 축 | 0 인 곳 | + 방향 | 범위 |
| --- | --- | --- | --- |
| x = 매트 **세로** 눈금 | 로봇 베이스 중심 | 로봇에서 멀어지는 쪽 | −9 ~ 30 cm |
| y = 매트 **가로** 눈금 | 가운데 `0` 중심선 | 로봇 기준 왼쪽 | −30 ~ 30 cm |

학습 데이터 `layout.json` 의 `blocks` 와는 x 만 다르다(`blocks` X = x − 30). 새 `layout.json` 에도 `blocks` 를 같이 적는다.

- **자동 측정 (`auto`)**: 호밍 뒤 초기 자세에서 저장한 첫 손목 사진(`policy/rgb_0000.png`)으로 계산한다. 11/02 에 같은 자세에서 맞춘 종이↔카메라 변환에, 색 윤곽을 2 cm 정육면체로 맞추는 방식이다. W10 L01–L30 첫 프레임 90개 블록으로 확인한 오차는 평균 약 0.2 cm, 최대 0.5 cm 다. 로봇이 초기 자세(X198.67 Y0 Z230.72)가 아니거나 색 블록을 하나로 찾지 못하면 그 값은 비우고 이유를 `auto.errors` 에 적는다. 카메라 장착이나 매트 위치가 바뀌면 이 변환을 다시 재야 한다.
- **직접 적는 칸 (`manual`)**: `manual.paper_xy_cm` 은 처음에 `null` 이다. 자로 잰 값을 적으면 그 색은 직접 적은 값을 쓰고, 자동 측정과의 차이를 `manual_minus_auto_cm` 에 남긴다. 파일을 직접 고쳐도 되고, 명령으로 넣어도 된다.

```bash
urop/bin/python -m tools.annotate_mirobot_result Mirobot_data/W10/I1red --block-xy red 21 -8 --block-xy green 21 0 --block-xy blue 22 8
```

`layout.json` 의 맨 위 `paper_xy_cm`·`blocks`·`source_by_color` 가 최종 사용 값과 그 출처(`manual`/`auto`/`not_measured`)다. `result.md` 에 표로 같이 나온다.

다음 실험에서 다른 색을 집으려면 블록을 다시 놓고 색만 바꿔 실행한다. 각 줄은 별도 실험이다.

```bash
bash tools/run_mirobot_local.sh --color green --execute --until-pickup --open-loop-steps 16 --motion-scale 3 --max-step-mm 24 --pickup-timeout 600
bash tools/run_mirobot_local.sh --color blue --execute --until-pickup --open-loop-steps 16 --motion-scale 3 --max-step-mm 24 --pickup-timeout 600
```

매번 그리퍼 열기와 초기 위치 이동을 자동으로 하므로 Windows 연결 프로그램을 다시 켜거나 그리퍼를 수동으로 열 필요는 없다. 호밍은 하지 않으므로 이전 실행이 블록을 든 채 끝났다면 블록을 치운 뒤 실행한다.
`--open-loop-steps`는 새 관측을 받기 전에 실행할 action 수이며 1부터 16까지 지정한다.
픽업 실행에서는 학습 chunk를 따라 최대 16 action을 사용한다. 각 이동의 도착 확인과 시각적 픽업 검사는 action마다 수행한다.
실제 속도에는 추론과 통신 시간이 포함되므로 시연의 20 Hz와 같지 않다.


<a name="doc-deploy-mirobot--용어-action-chunk-16"></a>

##### 용어: action, chunk, 16

실행 로그·`result.md`·명령 옵션에 나오는 말이다.

| 용어 | 뜻 | 이 모델에서 |
| --- | --- | --- |
| **action** | 로봇을 "지금 자세에서 조금 움직여라"는 명령 하나 | 숫자 7개. 위치 변화 3개(x·y·z), 자세 변화 3개(회전), 그리퍼 1개(열기/닫기 부호). 각 값은 −1 ~ 1 |
| **chunk (묶음)** | 모델이 **한 번 추론할 때** 내놓는 action 여러 개 | **16개.** 시연 데이터가 0.05초(20 Hz)마다 한 칸이므로, 시연 기준 약 0.8초 분량의 움직임이다 |
| **추론 (query)** | 손목 사진 + 로봇 자세 + 지시문을 넣고 chunk 하나를 받는 것 | 한 번에 약 1.4초(GPU). `result.md` 의 "추론 횟수" |
| **동작 (step)** | 로봇에 실제로 보낸 action 하나 | `result.md` 의 "완료 동작 수" |
| **`--open-loop-steps 16`** | 다시 사진을 보기 전에 chunk 에서 몇 개를 실행할지 | 16 = 받은 chunk 를 다 실행하고 새로 추론. 1이면 action 하나마다 새로 추론(느리지만 매번 화면을 봄) |
| **`--motion-scale 2`** | 위치 action 을 몇 배로 키울지 | 위치 3개만 2배(±1 로 자름). 이번 실물 실행에서는 한 동작에 약 2–3 mm 움직였다. 2는 근거를 재지 않고 정한 값이라 데이터로 다시 재는 중 → [../W11/MOTION_SCALE.md](../W11/README.md#doc-motion-scale) (11/10) |
| **`--max-step-mm 24`** | 한 동작의 최대 이동 거리 | 넘으면 안전을 위해 멈춘다 (브리지 한계 25 mm) |
| **디노이징 단계** | 모델이 chunk 를 만들 때 거치는 계산 횟수 | 5. 실패 탐지용 특징은 단계마다 저장한다 |

한 번 실행의 흐름은 다음과 같다.

```text
사진·자세 보기 → 추론 1회 → chunk(action 16개)
  → action 1: 목표 계산 → 로봇 이동 → 도착 확인 → 집기 확인
  → action 2: ...
  → action 16
→ 다시 사진·자세 보기 → 추론 2회 → ...   (집기 판정·시간 초과·안전 정지까지 반복)
```

실패 탐지(SAFE·Hide-and-Seek)에서는 **추론 1회가 시간 한 칸**이다. `result.json` 의 `failure_detection` 에서 `episode_length_queries`(T)는 추론 횟수, `exec_horizon` 은 추론마다 실행한 action 수(= `--open-loop-steps`), `pred_horizon` 은 chunk 길이(16)다.


<a name="doc-deploy-mirobot--3-4-종료하기"></a>

#### 3-4. 종료하기

한 실험이 끝나도 Windows 연결 프로그램은 계속 켜 둔다. 다음 실험은 3-1부터 반복한다.
그날 실험을 모두 마쳤을 때 Windows 로컬 PowerShell에서 아래 명령으로 종료한다.

```powershell
& "$HOME\mirobot-policy\start_mirobot_windows.cmd" -Stop
```

실행 중 OASYS에서 `Ctrl+C`를 누르면 추가 명령 전송을 멈추고 실행 로그를 마무리한다.
이미 전송된 이동은 계속될 수 있다. 즉시 정지해야 하면 로봇의 비상정지를 사용한다.
실행이 끝나면 3-3의 7번대로 초기 위치로 돌아온다(호밍은 하지 않고, 그리퍼도 열지 않는다). `Ctrl+C` 로 멈춘 경우는 돌아오지 않는다. 잡은 블록은 손으로 빼서 정리한다. 다음 실행은 시작할 때 그리퍼를 열므로, 블록을 든 채 두면 초기 위치에서 떨어진다.


<a name="doc-deploy-mirobot--4-영상과-로그-찾기"></a>

### 4. 영상과 로그 찾기

실시간 미리보기와 실제 실행 로그는 OASYS의 `Mirobot_data/W10/` 아래 번호 폴더에 저장한다.
번호는 OASYS에 남아 있는 폴더만 기준으로 정한다(아래 번호 규칙).

```text
Mirobot_data/W10/I1/
├── I1.mp4                  D405 손목 카메라 영상
├── I1_frames.jsonl          프레임 번호와 촬영 시각
├── I1_video.json            녹화 시작·종료 시각과 프레임 수
├── initialization.jsonl     초기화 기록 (--execute 실행)
└── policy/
    ├── events.jsonl         관측·예측·명령·녹화 이벤트
    ├── summary.json         성공·실패, 실행 횟수, 영상 경로
    └── wrist_0000.png       모델이 사용한 첫 입력 영상
```

정상적으로 영상을 가져오면 `OASYS 영상 저장 완료:` 뒤에 경로가 출력된다.
MP4는 녹화가 끝난 뒤 재생한다. 원본은 Windows의 `$HOME\mirobot-policy\policy_recordings\I1\`에도 남는다.
전송이 실패했을 때는 이 Windows 원본부터 확인한다.

영상은 색 보정 전 D405 RGB를 640×480, 30 fps로 인코딩한다. 모델 입력에는 학습 때의 색 보정을 적용한다.
프레임 누락이 있으면 MP4의 재생 길이와 실제 경과 시간이 다를 수 있으므로 정확한 시각은 `I1_frames.jsonl`을 본다.
영상이 없거나 실행이 멈췄다면 `policy/summary.json`의 `status`, `error`, `video_error`를 확인한다.

**번호 규칙 (11/08부터).** 시행 폴더는 색별 번호 `I1red`, `I2red`, `I1green`, ... 이고, 색마다 항상 1부터 빈 번호 없이 이어진다.
폴더를 지우면 뒤 번호가 하나씩 당겨진다(`I1red` 를 지우면 `I2red` → `I1red`). 폴더 안의 파일 이름(`I2red.mp4` 등)과 JSON·CSV 안의 이름·경로도 함께 바뀌고, 바뀐 기록은 `renumber_history.jsonl` 에 남는다.
번호 정리는 실행을 시작할 때와 끝날 때 자동으로 한다. 실행 사이에 지운 것을 바로 반영하려면 아래를 실행한다. 실행 중인 시행이 있으면 그 색은 건드리지 않는다.

```bash
urop/bin/python -m tools.renumber_trials
```

Windows 쪽 영상 원본은 원래 이름을 유지한다. 어느 이름인지는 `launch.json` 의 `bridge_recording_name` 에 있다. 같은 이름이 Windows에 이미 있으면 Windows 쪽만 다음 빈 이름으로 녹화한다.


<a name="doc-deploy-mirobot--4-1-논문-형식-결과에-쓰는-파일"></a>

#### 4-1. 논문 형식 결과에 쓰는 파일

시행 폴더에는 위 파일에 더해 아래가 생긴다.
SAFE([vla-safe/SAFE](https://github.com/vla-safe/SAFE))와 Hide-and-Seek(코드 미공개, [deeplearning-wisc/hide_and_seek](https://github.com/deeplearning-wisc/hide_and_seek))가 시행마다 쓰는 값에 맞췄다.

| 파일 | 내용 |
| --- | --- |
| `experiment.json` | 실행 인자, 체크포인트·통계·코드 해시, git 커밋, 패키지 버전 |
| `layout.json` | 세 블록 좌표. 자동 측정(`auto`), 직접 적는 칸(`manual`), 최종 사용 값(`paper_xy_cm`, 매트 눈금 x=세로 y=가로) |
| `policy/features_NNNN.npz` | 추론마다 Cosmos 마지막 디노이징 단계의 action 헤드 입력(`action_spatial_tokens`), 디노이징 단계별 평균(`action_token_mean_by_step`). 실패 탐지기 입력 |
| `policy/rgb_NNNN.png` | 관측마다 받은 원본 RGB |
| `predictions.csv`, `commands.csv`, `robot_trajectory.csv` | 추론별 action chunk, 보낸 명령, 로봇 자세 시계열 |
| `ground_truth.json` | 사람이 영상을 보고 넣는 성공·실패 정답 (아래 명령) |
| `result.json`, `result.md` | 요약. `failure_detection` 에 성공 여부(0/1), 과제(색), 시간축 길이 T(추론 횟수), 추론마다 실행한 action 수, chunk 길이, 실패 유형·시작 추론 번호, 분할, 가장 가까운 학습 배치 |

**판정은 세 칸이다** (`ground_truth.json` 의 `verdicts`). 위에서부터 처음 입력된 칸을 최종 판정으로 쓴다.

| 칸 | 누가 넣나 | 비고 |
| --- | --- | --- |
| `human` 사람의 최종 판정 | 아래 명령 (`--annotator` 생략) | 다른 칸이 무엇이든 이 값이 최종 |
| `claude_video_review` | Claude 가 영상을 보고 넣음 (`--annotator claude_video_review`) | 사람 칸을 덮어쓰지 않는다 |
| `auto` | 실행 중 자동 집기 확인(그리퍼 닫힘·상승·블록이 손가락에 맞닿아 크게 보임) | 실행이 끝나면 자동으로 채워짐 |

`result.md` 의 "판정" 표에 세 칸이 모두 나온다. 사람의 최종 판정을 넣는 법(성공):

```bash
urop/bin/python -m tools.annotate_mirobot_result Mirobot_data/W10/I1red --success yes --selected-color red --failure-type none --split test --reason "빨강을 들어 올려 끝까지 유지"
```

실패는 `--success no` 와 실패 유형, 실패가 처음 보인 시각(**영상 플레이어에 보이는 재생 시각**, 초)을 넣는다. 카메라가 초당 30장보다 적게 찍어 MP4가 실제보다 빨리 재생되므로(예: 110.6초를 55.3초로), `I1red_frames.jsonl` 의 프레임 시각으로 실제 경과 시간으로 바꿔 저장하고, 몇 번째 추론인지도 자동으로 계산한다. 유형은 Hide-and-Seek 의 분류 `drop`, `wrong_object`, `collision`, `stuck_off_track`, `goal_violation`, `other` 중 하나다. `--selected-color` 가 지시한 색과 다르면 성공으로 적을 수 없고, 실패·`wrong_object` 로 자동으로 적힌다.

```bash
urop/bin/python -m tools.annotate_mirobot_result Mirobot_data/W10/I2red --success no --selected-color green --failure-type wrong_object --failure-onset-s 42 --split test --reason "초록 블록을 집음"
```

정답이 쌓이면 시행을 SAFE 형식(시행마다 `hidden_states` (T, D), `action_vectors` (T, 16×7))으로 모으고 색별 성공률·분할별 개수·실패 유형 표를 만든다. 서버 파일만 읽고 로봇은 움직이지 않는다.

```bash
urop/bin/python -m tools.export_failure_dataset Mirobot_data/W10 --out outputs/failure_dataset
```

bACC·wACC·TWA·AUROC·탐지 시각은 `common/failure_metrics.py` 에 두 논문의 정의대로 있다(실패 = 양성).

Hide-and-Seek 탐지기는 공식 코드가 아직 없어(11/08 기준 README 만 있음) 논문 4절과 부록 B.1·B.2 대로 `server/hide_and_seek.py` 에 다시 구현했다. 논문에 값이 없어 정한 것(시간 단위 = 추론 1회, warm-up 50 epoch, 특징 표준화, 여백·가중치는 π0 값)은 파일 첫머리와 출력 `metrics.json` 의 `config` 에 적혀 있다.
정답 입력 때 `--split` 으로 `train`(성공·실패 모두), `calibration`(성공만 쓰임), `test` 를 나눠 두고, 모으기 출력 폴더로 학습·평가한다. 작은 LSTM이라 CPU로 몇 분이면 된다.

```bash
cosmos-policy/.venv/bin/python -m server.hide_and_seek --data outputs/failure_dataset --out outputs/hide_and_seek/seed0 --seed 0
# 한 색을 학습에서 빼고 unseen 으로 평가
cosmos-policy/.venv/bin/python -m server.hide_and_seek --data outputs/failure_dataset --out outputs/hide_and_seek/unseen_blue --unseen-task blue
```

결과는 `metrics.json`(α 0.15·0.20·0.25 평균 bACC·wACC·TWA, 최고 점수 AUROC)과 `scores.csv`(시행별 시간축 점수)다. 논문처럼 seed 3개 평균을 낸다.
가짜 데이터로 확인한 결과, 학습 시행이 40개일 때는 과적합으로 AUROC 0.87, 200개일 때 0.97(정답 신호를 직접 쓴 기준 0.98)이었다. 실제 시행 수가 적으면 결과 해석에 주의한다.


<a name="doc-deploy-mirobot--5-문제가-생겼을-때"></a>

### 5. 문제가 생겼을 때

| 증상 | 확인할 것 |
| --- | --- |
| Windows 설치용 주소에 접속되지 않음 | Ports 탭의 `8766`과 Local Address 확인. 설치 준비 터미널(`connect_windows.sh`)을 껐다면 다시 실행해 새 주소를 받기 |
| `connection.local.json is missing` (OASYS) | `config/connection.example.json` 을 `config/connection.local.json` 으로 복사하고 주소·계정·SSH 포트 채우기 |
| `Missing ...\config\connection.local.json` (Windows) | 11/07 이전에 설치한 Windows 코드. 1절 자동 설치를 다시 하면 이 파일이 생긴다 |
| Windows 브리지 유지 종료 | `-Stop`을 실행했거나 Windows USB 브리지 프로세스 자체가 실패했는지 확인. SSH 터널 단절만으로는 브리지가 종료되지 않으며 자동 재연결한다 |
| `Windows USB 연결 프로그램/역터널이 아직 연결되지 않았습니다` 또는 `Connection refused` | 2절의 Windows 연결 프로그램을 켜고 `--check` 실행 |
| `remote port forwarding failed` | 이전 연결 프로그램이 켜져 있는지 확인하고 중복 실행 종료 |
| `COM3` access denied | 시리얼 모니터, 녹화 프로그램, 다른 브리지 종료 |
| `Expected one D405` | USB 연결과 카메라를 사용 중인 다른 프로그램 확인 |
| `colour-profile camera setting` | 시연 때의 D405·보정 프로필과 같은지 확인 |
| `Robot must be Idle` | 로봇이 움직이고 있는지 확인하고 정지 후 다시 검사 |
| `Locked`, `A106` | 호밍·초기화 필요. [2-3. 호밍하기](#doc-deploy-mirobot--2-3-%ED%98%B8%EB%B0%8D%ED%95%98%EA%B8%B0)의 명령으로 준비한 뒤 `--check` 실행 |
| `Idle pose differs from target by more than 2 mm/deg` | 11/08 이전에 설치한 Windows 브리지가 로봇이 출발하기 전 위치를 "멈춘 위치"로 읽어 2 mm 넘는 이동을 거부한 것. 서버가 이제 그런 브리지에는 **정책 실행 중 이동**을 1.8 mm 이하로 나눠 보내고 멈춤을 직접 확인한다. 시작·복귀 이동은 빠르게 24 mm씩 한 번에 보낸다(지금까지 이 크기에서 잠긴 적은 없지만, 드물게 잠길 수 있다). 이미 이 오류가 났다면 브리지가 잠겨 있으므로 2-1로 Windows 연결 프로그램을 껐다 켠 뒤 다시 실행 |
| `stale or unsynchronized`, `Cannot reach bridge` | 관측이 늦거나 통신이 잠깐 끊긴 것. 11/08부터 **최대 15초 동안 자동으로 다시 받고**, 이동 명령은 같은 요청 번호로 다시 보낸다(브리지는 같은 번호를 두 번 실행하지 않으므로 로봇이 두 번 움직이지 않는다). 다시 시도한 횟수는 `summary.json` 의 `stale_observation_retries`·`command_retries`. 15초 넘게 계속되면 멈추므로 그때는 USB·네트워크와 Windows 연결 프로그램을 확인 |
| `Target step too large`, Z 하한, tracking gap | 시작 자세·카메라 입력·예측 명령 확인. 오류가 난 실행은 중단 |
| `Bridge /recording/names` 또는 녹화 이름 조회 오류 | preview/실행에서 `--no-record-video`를 사용하거나, Windows 코드를 갱신하려면 아래 코드 업데이트 절차를 진행 |
| CUDA out of memory | `nvidia-smi`로 여유 GPU 확인. 아래 GPU 변경 예시 사용 |
| 녹화 시작 실패, 영상 0프레임 | Windows 연결 터미널의 예외와 `summary.json` 확인. 아래 시간대 오류 항목 참고 |


<a name="doc-deploy-mirobot--전원을-켠-뒤-로봇이-잠겨-있을-때"></a>

#### 전원을 켠 뒤 로봇이 잠겨 있을 때

`Locked`나 `A106`이 나오면 모델을 실행하기 전에 [2-3. 호밍하기](#doc-deploy-mirobot--2-3-%ED%98%B8%EB%B0%8D%ED%95%98%EA%B8%B0)의 명령으로 초기화한다.


<a name="doc-deploy-mirobot--windows에서-시간대-오류가-나올-때"></a>

#### Windows에서 시간대 오류가 나올 때

Windows 터미널에 `ZoneInfoNotFoundError`나 `Asia/Seoul` 시간대 누락 오류가 나오면, 연결 프로그램을 종료한 뒤 로컬 PowerShell에서 실행한다.

```powershell
& "$HOME\mirobot-policy\urop\Scripts\python.exe" -m pip install tzdata
& "$HOME\mirobot-policy\start_mirobot_windows.cmd"
```

최신 설치 파일의 `requirements/policy_robot.txt`에는 이 패키지를 포함했다.
기존 Windows 설치에는 최신 코드를 다시 받거나 위 명령으로 패키지를 설치한 뒤 연결을 다시 시작한다.
Windows의 시간대 데이터는 [Python 문서](https://docs.python.org/3.10/library/zoneinfo.html#data-sources)를 참고한다.


<a name="doc-deploy-mirobot--코드를-수정한-뒤-windows에-반영할-때"></a>

#### 코드를 수정한 뒤 Windows에 반영할 때

Windows 연결 프로그램을 먼저 종료하고 1절의 자동 설치를 다시 진행한다.
기존 가상환경과 키는 재사용한다. OASYS와 Windows의 코드는 서로 다른 파일이므로 서버에서 수정한 것만으로 Windows 파일이 바뀌지는 않는다.
`git pull`도 해당 컴퓨터의 Git 추적 파일만 갱신한다. `dist/`의 ZIP은 Git 제외 대상이다.


<a name="doc-deploy-mirobot--6-확인한-범위"></a>

### 6. 확인한 범위

2026-11-06에 확인한 내용이다. 연결을 다시 열었다면 2절의 `--check`로 현재 상태를 확인한다.

| 항목 | 결과 |
| --- | --- |
| Windows USB 연결 | Mirobot `COM3`, D405 `262422272124` 확인 |
| 호밍·그리퍼 열기·초기 위치 준비 | 실제 장치에서 확인 |
| XYZ 끝점 탐색 | Z 66–280 mm (보고값 65.72–279.72), X 140–270 mm (Y0에서 140.01–269.99), Y ±180 mm (X200에서 −179.97–179.99) |
| 적용한 축 제한 | X 145–265 mm, Y −175–175 mm(실측 끝점에서 5 mm 여유), Z 66–275 mm(닫힌 그리퍼 기준 실측 하한). 수평 반경 280 mm도 적용 |
| 녹화 없는 Z축 왕복 | 5 mm 상승 명령에 보고 좌표 4.734 mm 상승, 복귀 오차 0.271 mm. 최종 `Idle`, `Pump PWM:40` |
| 저장 관측과 임시 카메라 입력을 사용한 모델 검사 | 모델 687개 키 로드와 추론, 임시 MP4 인코딩·전송 확인. 임시 파일 삭제 |
| 실제 카메라 모델 미리보기 `I1` | 모델 로드 후 녹화 시작 요청에서 실패. 추론 0회, 명령 0개, 영상 0프레임 |
| 학습 모델의 실물 집기 | 아직 확인하지 않음 |

`I1`의 실패 기록은 `Mirobot_data/W10/I1/policy/summary.json`에 있다.
시간대 패키지와 녹화 시작 전 검사 코드를 보완했으며, 관련 테스트 62개와 subtest 14개가 통과했다. 새 코드로 Windows 녹화를 다시 확인해야 한다.
실제 장치 왕복 검사와 모델의 집기 성공은 구분해서 판단한다.
자세한 작업 기록은 [WORKLOG.md](#doc-worklog), 학습 결과는 [TRAINING_RESULT.md](#doc-training-result), 실험 판정 기준은 [MIROBOT_EXPERIMENT.md](#doc-mirobot-experiment)에 있다.


<a name="doc-deploy-mirobot--참고-오프라인-검사와-다른-연결-방식"></a>

### 참고: 오프라인 검사와 다른 연결 방식


<a name="doc-deploy-mirobot--로봇-없이-모델만-검사"></a>

#### 로봇 없이 모델만 검사

OASYS Bash에서 실행한다. 저장 관측을 사용하므로 Windows 연결과 USB 장치는 필요 없다.
MP4와 I 번호는 만들지 않으며 로그는 `cosmos-policy/W10/evaluations/real/`에 남는다.

```bash
bash tools/run_mirobot_policy.sh --offline-smoke --color red --max-steps 4
```


<a name="doc-deploy-mirobot--gpu-변경"></a>

#### GPU 변경

기본은 물리 GPU 2번이다. 다른 GPU를 쓰려면 실행 명령 앞에 지정한다.

```bash
CUDA_VISIBLE_DEVICES=0 bash tools/run_mirobot_local.sh --color red --max-steps 4
```


<a name="doc-deploy-mirobot--usb를--본체에-직접-꽂은-경우"></a>

#### USB를 OASYS 본체에 직접 꽂은 경우

Mirobot과 D405가 실제로 OASYS에 연결된 경우에만 사용한다. Windows 연결 프로그램은 필요 없다.

```bash
cd <USER_PATH>/UROP
bash tools/setup_mirobot_local.sh
bash tools/run_mirobot_local.sh --devices
bash tools/run_mirobot_local.sh --serial-port /dev/ttyUSB0 --color red --execute --max-steps 4
```

`/dev/ttyUSB0`은 감지된 포트로 바꾼다. 자동 초기화와 녹화 방식은 3절과 같다.
서버에서 장치 접근 권한 오류가 나면 관리자가 해당 계정의 시리얼·USB 권한을 설정해야 한다.


<a name="doc-deploy-mirobot--기본-설정과-코드-위치"></a>

#### 기본 설정과 코드 위치

| 항목 | 기본값 |
| --- | --- |
| OASYS 저장소 | `<USER_PATH>/UROP` |
| 서버 SSH 접속 정보 | `config/connection.local.json` (Git 제외, 예시 `config/connection.example.json`) |
| Windows 설치 폴더 | `$HOME\mirobot-policy` |
| Python | Windows `urop`와 서버 `cosmos-policy/.venv`, 모두 3.10 |
| USB 브리지 주소 | `http://127.0.0.1:8891` |
| 로봇·카메라 | `COM3` 115200 baud, D405 `262422272124` 640×480·30 fps |
| 색 보정·좌표 기준 | `Mirobot_data/W10/L01_red/` |
| 모델 | `w10_mirobot_l01_l30_follow_4000/iter_000004000` |
| 실측 안전 좌표 범위 | X 145–265 mm, Y −175–175 mm, Z 66–275 mm, 수평 반경 280 mm 이내 |
| 동작 제한 | 한 목표 이동 최대 24 mm(bridge hard limit 25 mm), 자세각 ±30°; 모델 예측 action도 축별 좌표 범위 검사 |

실물과 가상 상태의 위치 차이가 12 mm를 넘거나 추론 중 로봇이 움직이면 실행을 중단한다.
모델은 `follow` 라벨로 학습했으며 실행 중 가상 Panda의 컨트롤러 목표를 Mirobot 명령으로 변환한다. 좌표 변환 배경은 [POLICY_RUN.md](#doc-policy-run)에 있다.

| 파일 | 역할 |
| --- | --- |
| `tools/connect_windows.sh` | 최초 설치·연결 준비 |
| `config/connection.local.json` | 서버 SSH 주소·계정·포트. Git 제외 |
| `start_mirobot_windows.cmd` | 설치 후 Windows 연결 프로그램 재시작 |
| `tools/run_mirobot_local.sh` | 실험 실행 명령 |
| `robot/policy_bridge.py` | Windows USB 통신과 녹화 |
| `server/run_policy.py` | 모델 추론과 실제 명령 실행 |
| `trajectories/policy_start.gcode` | 초기 자세와 그리퍼 열림 설정 |

---

<a name="doc-experimentresult"></a>

## W10 실물 집기 실험 결과 (I1 I5)


> **기록** · 확인 2026-11-09 · 기준 `Mirobot_data/W10/I1red`–`I5blue` 15개 시행, 체크포인트 `w10_mirobot_l01_l30_follow_4000/iter_000004000`
> 파인튜닝한 Cosmos Policy를 실제 Mirobot에서 돌린 결과. 성공률, 실행 설정(motion scale 등), 회차마다 달랐던 X·Y·Z 한계와 종료 규칙, 시행별 기록.


<a name="doc-experimentresult--1-요약"></a>

### 1. 요약

**15회 중 6회 성공(40%).** 실행 오류로 정책이 판단하기 전에 멈춘 2회(I3red, I5blue)를 빼면 13회 중 6회(46%)다.
성공 6회 중 5회가 "한계를 넘으면 잘라서 계속" 규칙이 들어간 뒤의 회차(I4, I5)에서 나왔다. I1–I3의 실패 8회 중 4회는 지금은 없어진 "바닥 아래 목표면 정지" 규칙 때문에 블록 바로 앞에서 멈춘 것이다.


<a name="doc-experimentresult--11-색별-성공률"></a>

#### 1.1. 색별 성공률

| 색 | 시행 | 성공 | 실패 | 성공률 | 실행 오류 제외 |
| --- | --- | --- | --- | --- | --- |
| red | 5 | 2 (I4, I5) | 3 | **40%** | 2/4 = 50% |
| green | 5 | 3 (I2, I4, I5) | 2 | **60%** | 3/5 = 60% |
| blue | 5 | 1 (I4) | 4 | **20%** | 1/4 = 25% |
| **전체** | **15** | **6** | **9** | **40%** | **6/13 = 46%** |


<a name="doc-experimentresult--12-회차별-성공률"></a>

#### 1.2. 회차별 성공률

| 회차 | 시각 | 성공 | 성공률 | 그 회차의 주된 종료 원인 |
| --- | --- | --- | --- | --- |
| I1 | 11/08 21:57–22:02 | 0/3 | 0% | 바닥 한계 정지 3회 (green 은 파랑 블록으로 감) |
| I2 | 11/08 22:09–22:23 | 1/3 | 33% | 성공 1, 다른 색으로 감 1, 바닥 한계 정지 1 |
| I3 | 11/08 22:30–22:50 | 0/3 | 0% | 관측 지연 정지 1, 집기 실패 1, 다른 색으로 감 1 |
| I4 | 11/08 23:00–23:21 | 3/3 | 100% | 모두 성공 |
| I5 | 11/09 14:28–14:49 | 2/3 | 67% | 성공 2, blue 는 실행 오류(6동작 만에 정지) |


<a name="doc-experimentresult--13-성공실패-확률"></a>

#### 1.3. 성공·실패 확률

| 색 | 성공 확률 | 실패 확률 | 실패 중 실행 오류 |
| --- | --- | --- | --- |
| red | 2/5 = **40%** | 3/5 = **60%** | 1 (I3red) |
| green | 3/5 = **60%** | 2/5 = **40%** | 0 |
| blue | 1/5 = **20%** | 4/5 = **80%** | 1 (I5blue) |
| **전체** | 6/15 = **40%** | 9/15 = **60%** | 2 |


<a name="doc-experimentresult--14-시스템이-성공실패를-올바르게-판단한-확률"></a>

#### 1.4. 시스템이 성공·실패를 올바르게 판단한 확률

실행이 끝날 때 시스템이 스스로 내린 판정을 영상 판정(최종)과 비교했다.
시스템 판정은 이렇게 셌다. 자동 집기 확인으로 끝나면(`pickup_confirmed`) "성공", 다른 색 집기·한계·오류로 끝나면 "실패"다.
이 판정은 정책 모델이 아니라, 실행 코드의 자동 집기 확인(그리퍼 닫힘·상승·블록 크기 등)이 내린 것이다.

| | 실제 성공 (영상) | 실제 실패 (영상) | 합계 |
| --- | --- | --- | --- |
| 시스템 "성공" | **6** (맞음) | **1** (틀림, I3green) | 7 |
| 시스템 "실패" | **0** (틀림) | **8** (맞음) | 8 |
| 합계 | 6 | 9 | 15 |

| 지표 | 값 | 뜻 |
| --- | --- | --- |
| **전체 정확도** | 14/15 = **93%** | 성공·실패를 맞게 판단한 비율 |
| 성공 판정의 정밀도 | 6/7 = **86%** | 시스템이 "성공"이라 한 것 중 실제 성공 |
| 실제 성공을 잡아낸 비율 | 6/6 = **100%** | 실제 성공 중 시스템도 "성공"이라 한 것 |
| 실제 실패를 잡아낸 비율 | 8/9 = **89%** | 실제 실패 중 시스템도 "실패"라 한 것 |
| 실패 **이유**까지 맞은 비율 | 6/8 = **75%** | "실패"라 한 8개 중 이유가 맞은 것. 다른 색 집기 2개(I2red, I3blue)는 다른 색으로 간 것은 맞지만 실제로 들지는 못함 |

- 유일하게 틀린 I3green 은, 블록을 작업대에 남긴 채 그리퍼가 열린 상태로 올라간 것을 "집었다"고 본 경우다.
- 11/08 밤에 자동 집기 확인 조건을 강화했다(블록 크기 + 그리퍼 손가락과 맞닿음, 5.1절). 이 조건으로 15개를 다시 계산하면 **15/15(100%)** 가 맞는다. 다만 이 조건은 같은 시행들을 보고 정한 것이라, 새 시행에서의 정확도는 따로 확인해야 한다. I5 는 강화한 조건으로 실행했고 3개 모두 맞았다.


<a name="doc-experimentresult--15-판정-기준"></a>

#### 1.5. 판정 기준

- **성공:** 지시한 색 블록을 그리퍼로 물고 들어 올려, 실행이 끝날 때까지 쥐고 있는 것.
- 판정은 세 칸이다: 사람의 최종 판정 > Claude 영상 검토 > 자동 판정. 위에서부터 처음 입력된 값이 최종값이다.
- **지금 표의 판정은 15개 모두 Claude 영상 검토 판정이다.** 사람의 최종 판정 칸은 15개 모두 비어 있다. 사람이 판정을 넣으면 그 값이 우선한다(`tools.annotate_mirobot_result`, [DEPLOY_MIROBOT.md](#doc-deploy-mirobot) 4-1절).
- Claude 영상 검토는 시행마다 영상의 첫 장면과 마지막 약 20초 장면을 보고, 블록이 그리퍼 사이에 물려 함께 움직이는지로 판단했다.


<a name="doc-experimentresult--2-공통-실행-설정"></a>

### 2. 공통 실행 설정

15개 시행 모두 같은 모델과 같은 실행 옵션을 썼다.

| 항목 | 값 |
| --- | --- |
| 모델 | Cosmos Policy, `Cosmos-Policy-LIBERO-Predict2-2B` 에서 Mirobot 시연 90개로 4,000 update 파인튜닝 ([GPUTraining.md](#doc-gputraining)) |
| 체크포인트 | `w10_mirobot_l01_l30_follow_4000/checkpoints/iter_000004000` |
| 지시문 | `pick up the {red, green, blue} block on the table` |
| 입력 | 손목 D405 RGB(색 보정) + 로봇 자세(proprio) + 지시문 T5 임베딩 |
| 실행 명령 | `run_mirobot_local.sh --color <색> --execute --until-pickup --open-loop-steps 16 --motion-scale 2 --max-step-mm 24 --pickup-timeout 600` |
| **motion scale** | **2.0** — 위치 action(x·y·z)만 2배, ±1에서 자름. 한 동작 평균 약 2.4 mm(시연 약 1.4 mm의 1.7배) |
| open-loop steps | 16 — 한 번 추론으로 받은 action 16개를 모두 실행한 뒤 다시 관측·추론 |
| 디노이징 단계 | 5 |
| 한 동작 최대 이동 | 24 mm, 5° |
| 집기 시간 제한 | 600초 |
| 시작 자세 | 호밍 위치와 같은 `X198.67 Y0 Z230.72 A0 B0 C0`, 그리퍼 열림 (I1 부터 호밍 없이 이동) |
| 추론 시간 | 추론 1회 약 0.35초(첫 추론 약 1.4초), RTX 4090 1개 |
| 도착 오차 | 동작마다 평균 약 0.28 mm |
| 영상 | 첫 이동 직전부터 종료까지 D405 MP4 |


<a name="doc-experimentresult--3-회차별로-달랐던-한계와-종료-규칙"></a>

### 3. 회차별로 달랐던 한계와 종료 규칙

11/08–11/09 동안 실행 도중 멈추는 문제를 고치면서 코드가 바뀌었다. 같은 체크포인트·옵션이라도 회차마다 **안전 한계와 종료 규칙**이 다르므로 결과를 비교할 때 함께 봐야 한다.

| 회차 | 서버 X·Y·Z 한계 (mm) | 한계를 넘는 목표 | Windows 브리지 | 이동 나누기 | 기타 종료 규칙 |
| --- | --- | --- | --- | --- | --- |
| I1, I2red, I2green | X 145–265, Y ±175, Z 66–275 | 10 mm 이내면 한계로 잘라 계속, **10 mm 넘으면 정지** | 11/08 이전판: 바닥 66, 반경 280, 자세각 30°, 한 번 25 mm | 없음 (한 동작 = 명령 1개) | 실제·가상 자세 차이 12 mm 넘으면 정지. 관측 지연 1회면 정지 |
| I2blue, I3red | 같음 | 같음 | 같음 | **1.8 mm 이하로 나누고 정지 확인** (브리지 2 mm 확인 버그 회피) | 같음 |
| I3green–I4blue | **X 140–270, Y ±180, Z 66–280**, 반경 280, 자세각 ±30° | **항상 한계로 잘라 계속** (정지 없음) | 같음 | 1.8 mm | 자세 차이 정지 끔. 관측 지연은 다시 받음(I4blue 부터 15초 재시도) |
| I5 | X 140–270, Y ±180, **Z 60–280** | 항상 잘라 계속 | **11/09 갱신판: 바닥 60**, 반경 280, 자세각 30°, 한 번 25 mm, **X 145–265, Y ±175, Z 위 275 검사** | **20 mm** (갱신판은 확인 버그 없음) | 관측·명령 통신 15초 재시도 |
| I5 이후 (11/09, 아직 실행 안 함) | **서버 자체 범위 없음.** 브리지가 받는 한계만 따름 | 브리지 한계로 잘라 계속 | 지금 노트북: 위 11/09 갱신판. 새 브리지 코드(갱신 대기): X·Y 범위·Z 위 한계 없음 | 20 mm | 같음 |

- **I1–I2blue 의 바닥 정지:** 모델이 Z 54–56 mm 를 목표로 내려가려 했고, 당시 바닥 66 mm 보다 10 mm 넘게 낮아 정지했다. 영상에서 넷 다 블록 바로 앞에서 그리퍼가 열린 채 멈춰 있었다. 이 규칙은 I3green 부터 "잘라서 계속"으로 바뀌었다.
- **I5 와 X 범위 정지:** I5 때 서버는 X 140–270 으로 잘랐지만 갱신된 브리지는 X 145–265 만 받았다. 그 사이 값을 목표로 하면 브리지가 거절해 실행이 멈춘다. I5 의 세 시행은 이 범위에 닿지 않았고, 이 정지가 난 실행은 기록이 남아 있지 않다. 11/09 에 서버가 브리지 한계를 읽어 따르도록 고쳤다.
- **자동 집기 확인:** I2red 부터 세 색을 모두 봐서 다른 색을 들면 실패로 멈춘다. I1–I4 실행 때는 "그리퍼 닫힘 + 15 mm 상승 + 색 영역 연속 안정"만 봤고, I5 부터 "블록이 크게(가까이) 보이고 그리퍼 손가락에 맞닿음" 조건이 추가됐다(5절).
- 실행이 끝나면 초기 위치로 돌아가는 동작은 I2red 부터 들어갔다.


<a name="doc-experimentresult--4-시행별-결과"></a>

### 4. 시행별 결과

| 시행 | 시각 | 추론 / 동작 | 집기 실행 시간 | 한계로 자른 동작 | 실행 종료 | 자동 판정 | 최종 (Claude 영상 검토) | 실패 유형 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| I1red | 11/08 21:57 | 7 / 100 | 118 s | 6 | 바닥 한계 정지 (목표 Z 55.7) | — | 실패: 빨강 앞까지 감, 그리퍼 열린 채 정지 | other |
| I1green | 21:59 | 7 / 102 | 118 s | 6 | 바닥 한계 정지 (Z 55.6) | — | 실패: **파랑** 블록 앞으로 감 | wrong_object |
| I1blue | 22:02 | 7 / 96 | 115 s | 5 | 바닥 한계 정지 (Z 55.5) | — | 실패: 파랑 앞까지 감, 열린 채 정지 | other |
| I2red | 22:09 | 8 / 121 | 142 s | 10 | 다른 색 집기로 자동 종료 | 실패 | 실패: **초록**에 다가갔으나 들지 못함, 끝에 사람 손 개입 | wrong_object |
| I2green | 22:14 | 8 / 118 | 136 s | 16 | 집기 확인 | 성공 | **성공**: 초록을 물고 끝까지 함께 움직임 | — |
| I2blue | 22:23 | 7 / 102 | 250 s | 6 | 바닥 한계 정지 (Z 54.2) | — | 실패: 파랑 앞까지 감, 열린 채 정지 | other |
| I3red | 22:30 | 5 / 68 | 191 s | 0 | 관측 지연 정지 (실행 오류) | — | 실패: 블록과 떨어진 위치, 열린 채 | other |
| I3green | 22:45 | 8 / 121 | 282 s | 16 | 집기 확인 | **성공 (오판)** | 실패: 초록 위까지 갔으나 물지 못하고 열린 채 올라감 | other |
| I3blue | 22:50 | 9 / 136 | 346 s | 14 | 다른 색 집기로 자동 종료 | 실패 (근거 오판) | 실패: **빨강** 근처로 감, 들지 못함 | wrong_object |
| I4red | 23:00 | 13 / 202 | 434 s | 13 | 집기 확인 | 성공 | **성공**: 빨강을 양쪽 그리퍼 사이에 물음 | — |
| I4green | 23:08 | 8 / 117 | 312 s | 10 | 집기 확인 | 성공 | **성공**: 초록을 물고 있음 | — |
| I4blue | 23:21 | 9 / 137 | 347 s | 29 | 집기 확인 | 성공 | **성공**: 파랑이 그리퍼 사이에 끼어 함께 움직임 | — |
| I5red | 11/09 14:28 | 8 / 117 | 338 s | 0 | 집기 확인 | 성공 | **성공**: 빨강을 물고 끝까지 함께 움직임 | — |
| I5green | 14:35 | 8 / 120 | 256 s | 9 | 집기 확인 | 성공 | **성공**: 초록을 물고 있음 | — |
| I5blue | 14:49 | 1 / 6 | 31 s | 0 | 로봇 정지 확인 15초 초과 (실행 오류) | — | 실패: 초기 위치 부근에서 거의 움직이지 않고 정지 | other |

- "한계로 자른 동작"은 모델 목표가 한계 밖이라 한계 위치로 바꿔 보낸 동작 수다(대부분 Z 바닥).
- 사람의 최종 판정 칸은 15개 모두 미입력이다.
- I5red 는 관측 지연을 113번 다시 받아서 멈추지 않고 끝까지 갔다(I5green 16번, I5blue 15번). I5 날 노트북↔서버 통신이 자주 늦었다.


<a name="doc-experimentresult--5-실패-원인"></a>

### 5. 실패 원인

| 원인 | 횟수 | 시행 | 지금 코드에서는 |
| --- | --- | --- | --- |
| 바닥 아래 목표로 정지 | 4 | I1red, I1green, I1blue, I2blue | 잘라서 계속 가므로 이 이유로 멈추지 않음 |
| 다른 색 블록으로 감 | 3 | I1green(파랑), I2red(초록), I3blue(빨강) | 모델 판단 문제. I1green 은 바닥 정지와 겹침 |
| 블록 위까지 갔으나 물지 못함 | 1 | I3green | 모델 판단 문제 |
| 실행 오류 | 2 | I3red(관측 지연), I5blue(정지 확인 15초 초과) | I3red 원인은 재시도로 해결. I5blue 원인은 아직 확인 필요 |

- I1green 은 바닥 정지와 다른 색 접근이 겹쳐서 표에 두 번 들어 있다(실패 시행은 9회).
- **언어 따르기:** 끝까지 간 시행 중 다른 색 블록으로 간 것이 3회다. 색을 구분하지 못하는 경우가 있다.


<a name="doc-experimentresult--51-자동-집기-확인의-정확도"></a>

#### 5.1. 자동 집기 확인의 정확도

| 자동 판정 | 영상 판정과 일치 | 틀린 시행 |
| --- | --- | --- |
| 성공 (`pickup_confirmed`) 7회 | 6회 | I3green — 블록을 작업대에 남긴 채 올라간 것을 성공으로 봄 |
| 다른 색 집기 (`wrong_color_pickup`) 2회 | 0회 (다른 색으로 간 것은 맞지만 들지는 못함) | I2red, I3blue |

세 오판 모두 그리퍼가 실제로는 열린 채 올라가는 동안, 작업대 위의 블록이 화면에 크게 보인 경우다.
11/08 에 "색 영역 26,000 px 이상 + 그리퍼 손가락과 800 px 이상 맞닿음" 조건을 추가했고, I1–I4 기록을 다시 돌리면 12개 모두 영상 판정과 일치했다. I5 의 자동 판정 2개도 영상과 일치했다. 다만 이 기준값은 이 시행들에서 정한 것이므로 새 시행으로 계속 확인해야 한다.


<a name="doc-experimentresult--6-블록-배치"></a>

### 6. 블록 배치

블록 좌표는 실행이 끝난 뒤 초기 자세 손목 사진에서 자동으로 잰 값이다. 매트 눈금 기준이며, x = 세로(로봇 베이스 중심 0, 앞으로 +), y = 가로(왼쪽 +), cm 단위다. W10 학습 배치로 검증한 오차는 평균 약 0.2 cm다.

| 회차 | red | green | blue | 가장 가까운 학습 배치 (세 블록 중 가장 먼 거리) |
| --- | --- | --- | --- | --- |
| I1 | (22.0, −2.0) | (21.0, 3.9) | (20.7, −7.9) | L17 (3.3 cm) |
| I2 | (20.9, 3.9) | (20.7, −8.0) | (21.8, −2.1) | L16 (3.5 cm) |
| I3 | (20.6, −8.0) | (21.7, −2.1) | (20.8, 3.9) | L13 (4.3 cm) |
| I4 | (26.7, 0.0) | (20.6, −8.9) | (19.8, 9.0) | L06 (2.1 cm) |
| I5 | (20.8, −9.1) | (20.2, 8.9) | (26.9, −0.3) | L30 (4.9 cm) |

- 같은 회차의 세 시행은 같은 배치이고 지시한 색만 다르다(측정값이 조금씩 다른 것은 측정 오차).
- I1green 은 빨강 블록이 사진에서 한 덩어리로 잡히지 않아 빨강 좌표가 비어 있다.
- 다섯 배치 모두 학습 때 쓴 배치와 정확히 같지 않은 새 배치다. 학습 배치와는 2–5 cm 차이다.


<a name="doc-experimentresult--7-주의할-점"></a>

### 7. 주의할 점

- **시행 수가 적다.** 색마다 5회라서, 시행 1회가 성공률을 20%p 바꾼다.
- **회차마다 코드가 달랐다**(3절). 특히 I1–I3 은 지금 코드라면 계속 진행됐을 시행이 4번 멈췄다. 같은 코드로 다시 모으기 전까지는 회차 간 차이를 모델 성능 차이로 해석하지 않는다.
- **최종 판정은 Claude 영상 검토다.** 사람의 최종 판정을 넣으면 수치가 바뀔 수 있다.
- **11/09 이후 코드(서버 X·Y·Z 범위 없음)로는 아직 실행하지 않았다.** 노트북 브리지를 갱신하기 전까지는 X 145–265, Y ±175, Z 60–275 mm 안에서만 움직인다.


<a name="doc-experimentresult--8-데이터-위치"></a>

### 8. 데이터 위치

| 내용 | 위치 |
| --- | --- |
| 시행 폴더 | `Mirobot_data/W10/I{1–5}{red,green,blue}/` |
| 실행 영상 | 시행 폴더의 `I*.mp4`, 프레임 시각 `I*_frames.jsonl` |
| 요약 | `result.md`, `result.json` (`failure_detection` 에 실패 탐지용 정보) |
| 판정 | `ground_truth.json` (`verdicts` 의 human·claude_video_review·auto) |
| 블록 좌표 | `layout.json` |
| 실행 설정 | `experiment.json` (실행 인자, 코드·체크포인트 해시) |
| 로그 | `policy/events.jsonl`, `robot_trajectory.csv`, `predictions.csv`, `commands.csv` |

여러 시행을 SAFE 형식으로 모으려면 `tools.export_failure_dataset` 을 쓴다([DEPLOY_MIROBOT.md](#doc-deploy-mirobot) 4-1절).


문제점(hyperparameter)
motion scale(로봇의 움직임 속도가 너무 느리다), 한 query 당 action 횟수는 몇 회가 적당할까 -> 한 query 여러 action을 생각하고 한꺼번에 smooth하게 동작이 가능하지 않을까, 타임아웃 제한(현재 600초), x,y,z축 범위 제한이 필요할까?
서버 통신 시간 15분인가 끝나면 중간에 움직이다가 action 중에 자동 종료가 되는 문제
그리퍼 부숴질거 같으면 강제종료하는 로직 구현

범위 제한을 푸니 z축 기준으로 땅바닥에 박혀 블럭을 엉뚱한 위치로 밀어버리는 문제 발생
그리퍼가 블럭에 땅바닥에 닿으면 더 못 내려가게 제한을 해야한다. (z축 기준)
그리고 블럭을 밀어버리고 다시 가서 집기에 성공하면 성공이라고 판단해야 할까?

현재까지는 x,y,z 모든 부분에 제한을 여유롭게 줬을 때의 성공률이 가장 높았다. 제한을 주면 제한된 범위에 갔을 때 자동 종료되므로 실행 종료 시간도 더 빨랐다.
매 시행마다 호밍 해야한다. 그리퍼 각도나 카메라 회전 각도가 일정하지 않는 문제점이 생긴다.

모델, 데이터셋 문제
블럭 색깔의 오탐

---

<a name="doc-gputraining"></a>

## Cosmos Policy LIBERO 모델의 GPU 학습 환경과 데이터셋


> **기록** · 확인 2026-11-09 · 기준 `nvidia/Cosmos-Policy-LIBERO-Predict2-2B`, `w10_mirobot_l01_l30_follow_4000` 학습 설정·로그
> 실물 실험([ExperimentResult.md](#doc-experimentresult))에 쓴 모델이 어떤 GPU 환경에서, 어떤 데이터셋으로 학습됐는지 정리한다.


<a name="doc-gputraining--1-요약"></a>

### 1. 요약

실험에 쓴 모델은 두 단계로 학습됐다.

| 단계 | 누가 | 출발 가중치 | 데이터 | GPU | 학습량 |
| --- | --- | --- | --- | --- | --- |
| 1. LIBERO 사전학습 | NVIDIA (공개 체크포인트) | Cosmos-Predict2-2B 영상 모델 | LIBERO 시뮬레이션 4개 스위트, 시연 약 2,000개 (Franka Panda) | H100 80GB × 64 (8노드) | 40K gradient step, 약 48시간 |
| 2. Mirobot 파인튜닝 (W10) | 우리 (OASYS 서버) | 1단계 체크포인트 `Cosmos-Policy-LIBERO-Predict2-2B.pt` | Mirobot 실물 시연 90개, 27,820 step | RTX 4090 24GB × 2 | 4,000 update, 6시간 38분 |

1단계는 직접 학습하지 않고 공개 체크포인트를 받아 썼다. 1단계 내용은 Cosmos Policy 공식 문서(`cosmos-policy/docs/upstream/README.md`, `LIBERO.md`)에 적힌 값이다.


<a name="doc-gputraining--2-1단계--nvidia-의-libero-사전학습"></a>

### 2. 1단계 — NVIDIA 의 LIBERO 사전학습


<a name="doc-gputraining--21-모델"></a>

#### 2.1. 모델

| 항목 | 내용 |
| --- | --- |
| 체크포인트 | [nvidia/Cosmos-Policy-LIBERO-Predict2-2B](https://huggingface.co/nvidia/Cosmos-Policy-LIBERO-Predict2-2B), 3.7 GB |
| 구조 | Cosmos-Predict2 2B 영상 생성 모델을 정책으로 파인튜닝한 것 ("Fine-Tuning Video Models for Visuomotor Control and Planning") |
| 함께 받는 파일 | `libero_t5_embeddings.pkl`(지시문 T5 임베딩), `libero_dataset_statistics.json`(action 정규화 통계) |
| 추론 설정 이름 | `cosmos_predict2_2b_480p_libero__inference_only` |


<a name="doc-gputraining--22-데이터셋"></a>

#### 2.2. 데이터셋

| 항목 | 내용 |
| --- | --- |
| 이름 | `nvidia/LIBERO-Cosmos-Policy` (Hugging Face dataset, NVIDIA 가 수정한 LIBERO) |
| 구성 | LIBERO-Spatial, LIBERO-Object, LIBERO-Goal, LIBERO-10(Long) 네 스위트를 **한 번에 함께** 학습 |
| 규모 | 시연 약 2,000개 (공식 문서의 "LIBERO training (2000 demos)") |
| 환경 | LIBERO 시뮬레이션, Franka Panda 팔 |

이 서버에는 1단계 데이터셋을 받지 않았다(체크포인트만 있음).


<a name="doc-gputraining--23-gpu-환경과-학습-설정"></a>

#### 2.3. GPU 환경과 학습 설정

| 항목 | 내용 |
| --- | --- |
| GPU | **H100 80GB × 64** (8노드 × 8개), gradient accumulation 없음 |
| 학습량·시간 | **40K gradient step, 약 48시간** |
| 마지막 action L1 loss | 약 0.012 (공식 권장: 약 0.010 까지) |
| 1노드 재현 방법 | H100 80GB × 8, 로컬 batch 30 × GPU 8 × gradient accumulation 8 = 유효 batch **1,920**, 30K step 이후 학습률 급감 |
| 논문 평가 환경 | Python 3.12.3(·3.10.18), PyTorch 2.7.0, H100 1개, seed 3개 평균 |

공식 문서는 학습한 GPU와 같은 종류로 추론해야 성능이 유지된다고 안내한다. 우리는 RTX 4090에서 2단계 학습과 추론을 모두 했다.


<a name="doc-gputraining--3-2단계--w10-mirobot-파인튜닝"></a>

### 3. 2단계 — W10 Mirobot 파인튜닝


<a name="doc-gputraining--31-gpu-환경--서버"></a>

#### 3.1. GPU 환경 (OASYS 서버)

| 항목 | 내용 |
| --- | --- |
| OS | Ubuntu 24.04.4 LTS, Linux 6.8.0-139 |
| CPU·메모리 | 32 스레드, 125 GB RAM |
| GPU | NVIDIA GeForce **RTX 4090 24GB × 4** 중 **2개 사용** (물리 2·3번) |
| 드라이버 | 580.173.02 |
| Python 가상환경 | `cosmos-policy/.venv`, Python 3.10.21 |
| PyTorch | 2.7.0+cu128 (CUDA 12.8, cuDNN 9.7.1) |
| transformers | 4.57.1 |
| Cosmos Policy 코드 | `cosmos-policy` 저장소 `18a2acc` (2026-01-22) |
| 분산 방식 | FSDP (shard 2), bfloat16 |


<a name="doc-gputraining--32-데이터셋"></a>

#### 3.2. 데이터셋

| 항목 | 내용 |
| --- | --- |
| 원본 | 노트북 D405 손목 카메라로 녹화한 Mirobot 실물 시연, 11/04–11/05 ([HDF5_ALIGNMENT.md](#doc-hdf5-alignment)) |
| 배치 | L01–L30 (30개 배치) × 빨강·초록·파랑 |
| 에피소드 | **90개** (색마다 30개) |
| timestep | **27,820** — red 9,244, green 9,323, blue 9,253 |
| 시간 간격 | 0.05초 (20 Hz)로 정렬 |
| 지시문 | `pick up the red/green/blue block on the table` 세 문장 |
| 형식 | LIBERO 형식 HDF5 90개 (`mirobot_real` 스위트), 4.2 GB |
| 입력 | 손목 RGB 224×224 (색 보정), proprio, 지시문 T5-XXL 임베딩 |
| action 라벨 | `follow` 방식 — 실물 자세를 가상 Panda 로 따라가게 하는 OSC_POSE action. 따라가기 오차 평균 3.1 mm, 최대 6.7 mm |
| 정규화 | action·proprio 정규화, 통계는 `dataset_statistics.json` |
| 증강 | 이미지 증강(강하게) 사용 |
| 위치 | `cosmos-policy/W10/datasets/real/mirobot_l01_l30/processed/` |


<a name="doc-gputraining--33-학습-설정"></a>

#### 3.3. 학습 설정

| 항목 | 값 |
| --- | --- |
| job | `w10_mirobot_l01_l30_follow_4000` |
| 초기 가중치 | `Cosmos-Policy-LIBERO-Predict2-2B.pt` (빠진 키·남는 키·모양 불일치 없음) |
| batch | GPU당 1, gradient accumulation 8, **유효 batch 16** |
| 학습률 | 1e-5 |
| update 수 | **4,000** (1,000마다 저장) |
| 관측 설정 | `wrist_only`, `state_t=7`, 조건 프레임 3, `chunk_duration=25` |
| action chunk | 16 |
| 시작 / 끝 | 2026-11-05 13:58:39 / 20:36:58 KST (**6시간 38분**) |
| 마지막 배치 loss | 0.0549 |
| 체크포인트 | `iter_000001000`–`iter_000004000`, 각 약 10.9 GiB |

**update 란:** 모델 가중치를 한 번 고치는 것(optimizer update, NVIDIA 문서의 "gradient step")이다. GPU 2개가 샘플을 1개씩 보고 계산한 기울기를 8번 모은 뒤 가중치를 한 번 고치므로, update 1번에 샘플 16개를 본다. 4,000 update 면 샘플을 약 64,000번 본 것으로, 학습 데이터 27,820 step 을 평균 약 2.3바퀴 돈 셈이다. NVIDIA 1단계는 update 1번에 샘플 1,920개(1노드 재현 기준)를 보고 40,000번 고쳤다.

자세한 완료 근거와 로그는 [TRAINING_RESULT.md](#doc-training-result), 학습 명령과 데이터 준비 순서는 [TRAINING.md](#doc-training)에 있다.


<a name="doc-gputraining--34-update-수에-따른-학습-loss"></a>

#### 3.4. update 수에 따른 학습 loss

학습 로그(`w10_mirobot_l01_l30_follow_4000.log`)의 배치 loss 798개를 구간별로 묶었다. 배치마다 loss 가 크게 흔들리므로 구간 평균과 중앙값으로 본다.

| update 구간 | 본 샘플 수 (구간 끝 기준) | 평균 loss | 중앙값 |
| --- | --- | --- | --- |
| 1–249 | 4,000 | 2.09 | 1.59 |
| 250–499 | 8,000 | 0.215 | 0.192 |
| 500–999 | 16,000 | 0.157 | 0.142 |
| 1,000–1,499 | 24,000 | 0.150 | 0.123 |
| 1,500–1,999 | 32,000 | 0.113 | 0.106 |
| **2,000–2,499** | 40,000 | **0.114** | **0.102** |
| 2,500–2,999 | 48,000 | 0.092 | 0.082 |
| 3,000–3,499 | 56,000 | 0.090 | 0.077 |
| **3,500–4,000** | 64,000 | **0.092** | **0.082** |

- 처음 500 update 에서 loss 가 크게 줄고(2.09 → 약 0.2), 그 뒤로 천천히 줄다가 **약 2,500–3,000 update 부터는 거의 그대로**다.
- **2,000 update 로 끝내면** 샘플 32,000개(16 × 2,000, 학습 데이터 약 1.15바퀴)를 보고, loss 약 0.11 에서 멈춘다. 4,000 update 의 약 0.09 보다 덜 맞춘 상태다. 같은 설정이라면 2,000 update 가 학습 성능이 더 좋을 이유는 없다.
- **update 를 늘린다고 계속 좋아지지도 않는다.** 3,000 이후로는 loss 가 거의 줄지 않았다.
- **학습 loss 와 실물 성공률은 다르다.** 시연이 90개뿐이라 오래 학습하면 학습 데이터를 외워(과적합) 처음 보는 배치에서 오히려 나빠질 수 있다. 실물 성공률([ExperimentResult.md](#doc-experimentresult))은 지금까지 4,000 update 체크포인트로만 쟀다.
- 1,000·2,000·3,000 update 체크포인트도 저장돼 있다(`checkpoints/iter_000001000`–`iter_000003000`). 같은 배치로 체크포인트를 바꿔 가며 실물에서 돌리면(`--checkpoint`) update 수에 따른 실제 성능을 비교할 수 있다.


<a name="doc-gputraining--4-두-단계-비교"></a>

### 4. 두 단계 비교

| 항목 | 1단계 LIBERO (NVIDIA) | 2단계 Mirobot (우리) |
| --- | --- | --- |
| 로봇 | Franka Panda (시뮬레이션) | WLKATA Mirobot (실물) |
| 카메라 | 시뮬 카메라 | D405 손목 카메라만 |
| 시연 수 | 약 2,000 | 90 |
| 과제 | LIBERO 4개 스위트의 다양한 조작 | 지시한 색 블록 집기 1종 (3문장) |
| GPU | H100 80GB × 64 | RTX 4090 24GB × 2 |
| 유효 batch | 1,920 (1노드 재현 기준) | 16 |
| 학습량 | 40K step, 약 48시간 | 4,000 update, 6.6시간 |
| 출발점 | Cosmos-Predict2 2B 영상 모델 | 1단계 체크포인트 |

2단계의 시연 수는 1단계의 약 22분의 1, 유효 batch는 약 120분의 1이다. 2단계는 LIBERO 에서 배운 표현 위에 Mirobot 손목 영상과 동작을 짧게 맞춘 파인튜닝이다.

---

<a name="doc-hdf5-alignment"></a>

## W10 HDF5 변환 전 정렬 기준과 미통과 녹화


2026-11-04 확인. 대상은 `Mirobot_data/W10/L01_red`부터 `L20_blue`까지 **20배치 × 3색 = 60개 녹화**다.


<a name="doc-hdf5-alignment--확인-결과"></a>

### 확인 결과

| 항목 | 결과 |
|---|---:|
| 녹화 폴더 | 60개 |
| 원본 `rgb/*.png` | 10,921장 |
| 정렬 및 성공 확인을 통과한 녹화 | **55개** |
| 통과한 녹화의 정렬 timestep | **17,320개** |
| 정렬 기준 미통과 | **5개** |

60개 모두 `complete: true`이며, 폴더 색·metadata 색·reference task와 seed가 일치했다. 모든 PNG를 디코딩했고, 60개 `review.mp4`도 끝까지 디코딩해 각각 `frames.jsonl` 항목 수와 일치함을 확인했다. 카메라 색 보정 프로필과 고정 옵션도 동일했다.

정렬 파일이 있는 55개는 입력 해시, 배열 구조, 유한값, 0.05초 간격을 검사하고, 현재 원본에서 다시 계산한 결과와 일치함을 확인했다.

**55개는 서버 HDF5 변환 준비 상태다.** 이 검사에서 HDF5 생성, 시뮬레이터를 통한 action 라벨 생성, 실제 Cosmos 데이터 로더·학습까지 실행한 것은 아니다.


<a name="doc-hdf5-alignment--정렬-방식과-통과-기준"></a>

### 정렬 방식과 통과 기준

정렬 코드는 [prepare.py](../W9/d405/prepare.py)다. 기존 W10 수집 기준을 적용하는 명령은 다음과 같다.

```powershell
docs/W9/.venv/Scripts/python.exe -m docs.W9.d405.prepare Mirobot_data/W10/L01_red --max-frame-ms 70
```

| 항목 | 기준 및 처리 |
|---|---|
| 녹화 완료 | 카메라와 로봇이 함께 기록된 `complete: true` 녹화 |
| 녹화 구간 | 마지막 RESET 이후의 유효한 F8 시작–종료 구간만 사용 |
| 기준 시간 | 카메라·로봇에 공통인 호스트 수신 시각 `t_s` |
| 정렬 간격 | **0.05초, 20Hz** |
| 카메라 대응 | 각 정렬 시각에 가장 가까운 기존 PNG를 선택 |
| 카메라 최대 오차 | **70ms 이하**. 정렬 시각과 선택한 사진 수신 시각의 차이이며, 초과하면 실패 |
| 로봇 기록 최대 간격 | **150ms 이하**. 학습 구간에 걸치는 로봇 상태 기록 간격이 초과하면 실패 |
| 위치·자세 | 위치는 선형 보간, quaternion 자세는 SLERP. 기록 범위 밖으로 외삽하지 않음 |
| 그리퍼 | 실제 연속 측정값이 아니라 S40/S60 명령과 설정된 1.0초 전이 시간을 사용 |
| 최소 길이 | action 16개 이상. 각 action의 다음 목표 자세를 위해 상태는 1개 더 필요 |
| 실제 집기 성공 | 정상 종료와 별개로 사람이 성공을 확인해야 함 |
| 정렬 이후 원본 변경 | 입력 해시가 달라지면 정렬을 다시 수행해야 함 |

`prepare`의 기본 카메라 허용치는 40ms다. W10에서는 실제 저장 속도를 고려해 **`--max-frame-ms 70`을 명시**했다. 40ms 기본값으로 다시 검사하면 이번 70ms 검사와 판정이 달라질 수 있다.

PNG 개수와 정렬 timestep 수는 다르다. 실제 카메라 저장 속도가 20Hz보다 낮으면 여러 timestep에서 같은 기존 PNG를 선택한다. 사진을 새로 합성하지 않으며, 같은 사진을 반복 사용해도 촬영되지 않은 순간의 정보가 복구되지는 않는다. `t_s`는 노출 순간이 아닌 호스트 수신 시각이므로 카메라·통신 지연에 따른 불확실성도 남는다.


<a name="doc-hdf5-alignment--정렬-기준을-통과하지-못한-녹화"></a>

### 정렬 기준을 통과하지 못한 녹화

| 녹화 | 실제 PNG | 실제 저장 속도 | 최대 카메라 정렬 오차 | 추가 확인 사항 |
|---|---:|---:|---:|---|
| **L09_blue** | 69장 | 약 4.0fps | **146.8ms** | `layout.json` 및 성공 확인 기록 없음 |
| **L10_blue** | 67장 | 약 4.3fps | **120.8ms** | `layout.json` 및 성공 확인 기록 없음. 추출한 집기·들기 장면에서는 파랑을 잡고 있음 |
| **L13_red** | 197장 | 약 10.2fps | **70.4ms** | 사용자 집기 성공 확인 있음 |
| **L13_blue** | 166장 | 약 9.9fps | **70.4ms** | 사용자 집기 성공 확인 있음 |
| **L19_green** | 169장 | 약 9.5fps | **71.4ms** | 사용자 집기 성공 확인 있음 |

5개 모두 현재 70ms 기준에서 실패하므로 학습 입력으로 바로 사용하면 안 된다. 원본은 보존하며, 이번 전송에도 포함한다. 실패 판정이 곧 실물 집기 실패를 뜻하지는 않는다.

L09_blue·L10_blue는 전반적인 저장 속도가 약 4fps로 낮다. L13_red·L13_blue·L19_green은 각각 정렬 시각 한 곳이 70ms를 초과했다. 이번 검사에서는 허용치를 늘리거나 구간을 잘라 통과시키지 않았다. 현재 기준을 유지하려면 해당 녹화를 다시 수집하고 재검사해야 한다.


<a name="doc-hdf5-alignment--서버에서-남은-확인"></a>

### 서버에서 남은 확인

1. 위 5개를 제외한 **55개를 빨강·초록·파랑별로 나눈다.** [export_real_hdf5.py](../W9/d405/export_real_hdf5.py)의 `--target`은 한 번 실행한 모든 녹화에 공통으로 적용되며 metadata 색과 자동 대조하지 않는다. 각 실행에는 해당 색의 녹화만 넣고, 같은 색의 `--target`과 성공 확인 `--real-success`를 명시한다.
2. LIBERO/robosuite가 준비된 서버에서 exporter를 실행해 실제 손목 RGB용 HDF5를 생성한다. exporter 내부에서 측정 자세를 따라가며 action 라벨을 생성하므로, 이 과정의 라벨 범위와 추종 오차도 확인한다.
3. [check_dataset.py](../W9/d405/check_dataset.py)와 실제 Cosmos 데이터 로더로 구조·지시문·임베딩·입력 설정을 검사한다. 학습 카메라는 기존 결정대로 손목 전용이다.

손목 전용 exporter는 배치 사진을 필수 입력으로 읽지 않으므로 `photo: null` 자체는 이 변환의 차단 사유가 아니다. 다만 누락된 사진·좌표가 복구되거나 독립 실측으로 검증된 것으로 취급해서는 안 된다.

현재 `prepare`가 만든 보고서에는 적용 허용치 `accepted_max_frame_ms`가 별도 저장되지 않는다. exporter는 이 키가 없으면 HDF5 속성에 기본값 40을 넣을 수 있으므로, 서버에서 변환할 때 **실제 검사 기준이 70ms였다는 점과 저장되는 허용치 속성이 일치하는지도 확인해야 한다.** 실제 측정 오차는 각 `alignment_report.json`의 `max_frame_error_ms`에 있다.

---

<a name="doc-mirobot-experiment"></a>

## Mirobot demonstration 기반 Cosmos Policy 파인튜닝 및 실물 실행 실험


> **설계** · 확인 2026-11-06 · 기준 `w10_mirobot_l01_l30_follow_4000`, 현재 학습·추론 코드
> Mirobot 시연 데이터로 Cosmos Policy를 파인튜닝한 뒤, 실제 Mirobot에서 언어 지시에 따른 블록 집기를 평가하는 실험 계획.

**실행 절차 업데이트(2026-11-06):** 이 계획의 `follow`용 실행 루프·브리지는 구현했고 최종 모델의 GPU 추론을 확인했다.
노트북 준비·연결·미리보기·실제 명령은 [DEPLOY_MIROBOT.md](#doc-deploy-mirobot)를 따른다. 아래 구현 전 검토 내용은 설계 당시 기록이다.

**이 문서는 논문의 실험 절 형식으로 작성한 계획이다.** 파인튜닝은 4,000 update까지 정상 완료했으며, 완료 근거와 저장 체크포인트는 [학습 완료 기록](#doc-training-result)에 있다. 오프라인 GPU 추론과 실물 정책 실행 결과는 아직 측정하지 않았다. 아래에서 새로 제안하는 평가 횟수·판정 수치는 확정값과 구분한다.

배경은 [11/02 미팅](../meetings/2026-11-02.md), 학습 재현 절차는 [90개 시연 학습 안내](#doc-training), 좌표 변환과 기존 검증 결과는 [정책 실행 도구](#doc-policy-run)를 따른다.


<a name="doc-mirobot-experiment--1-실험-목적"></a>

### 1. 실험 목적

본 실험은 Mirobot에서 수집한 demonstration으로 Cosmos Policy를 파인튜닝하고, 학습된 정책을 실제 로봇에 연결하여 언어 조건부 조작이 가능한지 확인한다. 실험 과제는 빨강·초록·파랑 블록이 함께 놓인 장면에서 지시한 색의 블록을 집어 들어 유지하는 것이다. 운반과 내려놓기는 이번 과제에 포함하지 않는다.

다음 두 질문을 구분하여 평가한다.

1. **동작 학습:** 파인튜닝된 정책이 녹화 관측으로부터 시연 action을 재현하는가?
2. **실물 실행:** 새로운 블록 배치에서 지시한 대상을 선택하고 실제로 집어 올리는가?

첫 질문은 오프라인 action 비교로, 두 번째 질문은 실제 로봇 rollout으로 평가한다. 학습 loss 감소만으로 실물 과제 성공을 판정하지 않는다.


<a name="doc-mirobot-experiment--2-실험-설정"></a>

### 2. 실험 설정


<a name="doc-mirobot-experiment--21-장비와-과제"></a>

#### 2.1. 장비와 과제

| 항목 | 설정 |
| --- | --- |
| 로봇 | WLKATA Mirobot, 그리퍼 사용 |
| 정책 입력 카메라 | 시연 수집 때와 같은 장착의 D405 손목 RGB |
| 대상 물체 | 빨강·초록·파랑 블록을 매 시행에 모두 배치 |
| 언어 지시 | 학습 데이터의 세 색 지시문을 그대로 사용 |
| 정책 입력 | 손목 영상, 실측 위치·자세와 명령 이력 기반 그리퍼 상태 추정, 지시문 임베딩 |
| 정책 출력 | 한 번의 추론에서 16개 action, 각 action은 위치·회전·그리퍼의 7차원 |
| 실행 구성 | GPU 서버에서 정책 추론·동작 번역, 로봇 연결 노트북에서 영상·상태 수집과 시리얼 통신 |
| 판정 기록 | 손목 영상과 별도로 블록의 색·들림을 확인할 수 있는 전체 장면 영상 |

정책에는 평가용 블록 좌표나 성공 판정 결과를 입력하지 않는다. 배치 좌표와 전체 장면 영상은 장면 복원 및 결과 판정에 사용한다.


<a name="doc-mirobot-experiment--22-demonstration-데이터"></a>

#### 2.2. Demonstration 데이터

학습 데이터는 L01–L30의 30개 배치에서 빨강·초록·파랑을 각각 대상으로 수집한 Mirobot demonstration 90개이며, 전체 길이는 27,820 timestep이다. 녹화된 RGB·로봇 상태·집게 기록을 시간 정렬한 뒤 Cosmos Policy가 읽는 HDF5로 변환한다.

| 항목 | 현재 실험 설정 |
| --- | --- |
| 학습 데이터 | L01–L30 × 세 색, 90개 전부 사용 |
| 처리된 데이터 | `cosmos-policy/W10/datasets/real/mirobot_l01_l30/processed/` |
| 영상 전처리 | 색 보정·설정된 회전 → 중앙 정사각 자르기 → 256×256 변환; 모델 입력 처리는 학습·추론 설정에 맞춤 |
| 로봇 상태 | 손가락 2칸, 위치 3칸, 쿼터니언 4칸의 9차원 proprio |
| 지시문 | 이번 데이터의 `t5_embeddings.pkl` 사용 |
| 정규화 | 이번 학습에서 사용한 `dataset_statistics.json`을 추론에서도 사용 |
| action 라벨 | 가상 Panda가 실측 다음 자세를 따라가도록 만든 기존 `follow` 방식 |

영상은 Mirobot 실물 시연에서 얻는다. 가상 Panda는 action 라벨을 계산하는 데 사용하며, 이번 학습에 Panda 장면의 시뮬레이션 시연을 섞지 않는다.

90개 모두 학습에 사용했으므로 같은 HDF5를 이용한 오프라인 평가는 **학습 데이터 재현 정도**를 의미한다. 새로운 배치에 대한 동작은 별도의 실물 평가로 확인한다.


<a name="doc-mirobot-experiment--23-파인튜닝-조건"></a>

#### 2.3. 파인튜닝 조건

| 항목 | 값 |
| --- | --- |
| 초기 가중치 | `Cosmos-Policy-LIBERO-Predict2-2B` |
| 학습 job | `w10_mirobot_l01_l30_follow_4000` |
| GPU | RTX 4090 2개 |
| GPU당 batch size / gradient accumulation | 1 / 8 |
| 유효 batch size | 가중치 갱신당 16개 샘플 |
| 학습률 / 최대 update 수 | `1e-5` / 4,000 |
| 저장 간격 | 1,000 update |
| 영상 조건 | 손목 영상만 사용, third-person 영상 미사용 |
| 손목 전용 모델 설정 | `state_t=7`, 조건 프레임 3, `chunk_duration=25` |

학습 명령과 데이터 검사 명령은 [W10 학습 안내](#doc-training)에 있다. 최종 실험 기록에는 코드 버전, 데이터 목록, 학습 설정 파일, 사용한 체크포인트 경로를 함께 남긴다.


<a name="doc-mirobot-experiment--3-실험-방법"></a>

### 3. 실험 방법


<a name="doc-mirobot-experiment--31-전체-절차"></a>

#### 3.1. 전체 절차

```mermaid
flowchart TD
    A["Mirobot demonstration 수집"] --> B["시간 정렬 및 HDF5 변환"]
    B --> C["Cosmos Policy 파인튜닝"]
    C --> D["체크포인트별 오프라인 평가"]
    D --> E["실시간 관측·추론·동작 번역 연결"]
    E --> F["명령 출력 시험 및 개발용 배치 시험"]
    F --> G["고정한 조건으로 새로운 배치에서 실물 평가"]
```


<a name="doc-mirobot-experiment--32-체크포인트별-오프라인-평가"></a>

#### 3.2. 체크포인트별 오프라인 평가

1,000·2,000·3,000·4,000 update 체크포인트에 동일한 녹화 관측과 추론 설정을 적용한다. 체크포인트가 완전히 저장된 뒤 DCP 가중치 조각을 하나의 `.pt` 파일로 합치고, 예측 action을 해당 시연 라벨과 비교한다.

기존 평가 코드의 추론 조건은 action 청크 16개, action denoising 5단계, `seed=1`, `randomize_seed=False`다. 모든 체크포인트에 같은 조건을 사용한다.

다음은 4,000 update의 재현 명령이다. GPU 번호는 평가 당시 비어 있는 장치로 선택한다.

```bash
cd <USER_PATH>/UROP

PYTHON="$PWD/cosmos-policy/.venv/bin/python"
DATA="$PWD/cosmos-policy/W10/datasets/real/mirobot_l01_l30/processed"
JOB=w10_mirobot_l01_l30_follow_4000
RUN="$PWD/cosmos-policy/W10/runs/real/cosmos_policy/w9_mirobot/$JOB"
FINETUNED="$RUN/checkpoints/iter_000004000"
EVAL_DIR="$PWD/cosmos-policy/W10/evaluations/real"

CUDA_VISIBLE_DEVICES='' "$PYTHON" -m tools.eval_offline \
  --ckpt "$FINETUNED" --convert-only

CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
  "$PYTHON" -m tools.eval_offline \
  --ckpt "$FINETUNED" \
  --hdf5 "$DATA/mirobot_real/*.hdf5" \
  --stats "$DATA/dataset_statistics.json" \
  --t5 "$DATA/t5_embeddings.pkl" \
  --every 16 \
  --report "$EVAL_DIR/${JOB}_4000.json"
```

다른 체크포인트는 `iter_000004000`과 결과 파일의 `4000`을 해당 update 수로 바꾸어 평가한다.

평가 스크립트의 기본값은 과거 혼합 데이터이므로 이번 `--hdf5`·`--stats`·`--t5`를 명시한다. HDF5 영상에는 전처리가 적용되어 있으므로 색 보정을 다시 적용하지 않는다. 현재 CLI와 참조 경로를 확인했으며, GPU 추론의 동작과 소요 시간은 이 절차로 처음 검증한다.


<a name="doc-mirobot-experiment--33-실물-폐루프-실행"></a>

#### 3.3. 실물 폐루프 실행

실행 시 다음 처리를 반복한다.

1. D405의 최신 RGB, Mirobot의 실측 위치·자세, 그리퍼 명령 이력에서 추정한 개폐 상태를 얻는다.
2. **실측 Mirobot 상태**로 proprio를 만들고 손목 영상·지시문과 함께 정책에 입력한다.
3. 예측 action을 라벨과 같은 규약으로 Mirobot 목표 자세·집게 명령으로 변환한다.
4. 정한 개수의 동작을 실행한 뒤 최신 관측으로 다시 추론한다.

**이번 `follow` 모델의 출력을 실물 현재 자세에 그대로 더해서 실행할 수는 없다.** 라벨은 action 적용 전 가상 Panda 자세에서 실측 다음 목표로 향하는 명령으로 만들어졌다. 이번 학습 결과를 활용하는 구현안은 가상 Panda 상태를 유지하면서, 그 현재 자세와 예측 action으로 컨트롤러 목표를 계산하고 Mirobot 좌표로 변환하는 방법이다. 이후 같은 action으로 가상 Panda 상태를 진행한다. 이 방법은 실물 루프로 구현·검증되지 않았으며, 초기 자세 맞추기와 실행 중 상태 차이를 검증해야 한다.

`env.step` 이후 가상 Panda의 도달 자세와 action이 지정하는 컨트롤러 목표를 구분한다. 전자를 실물 목표로 사용하면 시뮬레이션 추종 지연이 포함된다. 규약과 기존 데이터에서의 검증 결과는 [POLICY_RUN 3절](#doc-policy-run--3-%EA%B1%B8%EB%A6%AC%EB%8A%94-%EC%A0%90--action-%EC%9D%84-mirobot-%EB%AA%A9%ED%91%9C%EB%A1%9C-%EB%B0%94%EA%BE%B8%EB%8A%94-%EB%B2%95-%EA%B2%B0%EC%A0%95-%EB%8C%80%EA%B8%B0)에 있다.

재사용할 코드와 남은 구현은 다음과 같다.

| 처리 | 기존 부분 | 남은 구현 |
| --- | --- | --- |
| D405 입력 | [capture.py](../W9/d405/capture.py), [policy_obs.py](../../tools/policy_obs.py) | 같은 카메라 설정·색 보정을 적용하는 실시간 전송 |
| 로봇 상태 | [serial_bridge.py](../../robot/serial_bridge.py), [probe_mirobot.py](../../tools/probe_mirobot.py) | Cartesian 위치·자세 6값을 반환하는 상태 조회와 시각 관리 |
| 정책 추론 | [eval_offline.py](../../tools/eval_offline.py)의 모델 로딩·추론 | 실시간 관측을 받는 호출 경로 |
| action 번역 | [policy_io.py](../../common/policy_io.py), [action_labels.py](../W9/d405/action_labels.py) | `follow`용 가상 Panda 상태 초기화·유지·목표 변환 |
| 실물 실행 | [bridge_client.py](../../server/bridge_client.py)의 G-code 전송 | 관측부터 명령까지의 반복, 종료 조건, 시행 기록 |

기존 범용 카메라 브리지는 OpenCV/JPEG 전송이므로 학습용 D405 수집과 동일하지 않다. 기존 상태 통신도 20Hz 폐루프를 완성한 경로는 아니다. 추론·통신 시간을 측정하여 한 번에 실행할 action 수와 재관측 간격을 개발 시험에서 정하고 고정한다. 현재 실물 정책 실행을 시작하는 단일 명령은 없다.


<a name="doc-mirobot-experiment--4-실물-평가-프로토콜"></a>

### 4. 실물 평가 프로토콜


<a name="doc-mirobot-experiment--41-평가-조건과-시행-수"></a>

#### 4.1. 평가 조건과 시행 수

주 조건은 Mirobot demonstration만으로 파인튜닝한 정책이다. 첫 실물 평가에서는 4,000 update를 대상으로 하고, 체크포인트 사이의 실물 비교는 추가 실험으로 둔다.

**평가 규모 제안은 새로운 배치 10개 × 지시 색 3종 × 각 1회 = 조건당 30회다.** 배치 수와 반복 수는 미확정이며 실험 시작 전에 확정해 기록한다. 여러 체크포인트를 비교하면 같은 배치·지시 조합을 모든 조건에 적용하고 실행 순서를 교차 배치한다.

- 학습의 L01–L30과 다른 배치를 사용하며, 모든 시행에서 세 색을 동시에 놓는다.
- 제어값 조정이나 체크포인트 선택에 쓰는 개발 배치와 최종 평가 배치를 분리한다.
- 매 시행 로봇 초기 자세·그리퍼 상태·세 블록 배치를 복원한다.
- 카메라 장착, 촬영·색 보정 설정, 조명, 지시문, 추론 설정, 동작 번역·제어 조건을 고정한다.
- 개발 단계에서 바꾼 조건과 이유를 기록하고, 최종 평가 중에는 결과에 따라 조건을 바꾸지 않는다.


<a name="doc-mirobot-experiment--42-한-시행의-절차"></a>

#### 4.2. 한 시행의 절차

1. 배치 ID와 지시 색을 선택하고 배치 사진·좌표, 체크포인트, 실행 설정을 기록한다.
2. 초기 상태와 관측을 확인하고 전체 장면 영상·손목 영상·상태·명령 로그의 기록을 시작한다.
3. 첫 정책 호출 전에 시행 시작을 기록하고 폐루프 실행을 시작한다.
4. 첫 집기 판정 성립, 제한 시간, 통신 이상, 중단 조작 중 하나로 시행을 끝내고 종료 이유를 남긴다. 이 평가안에서는 색과 무관하게 첫 블록이 높이·유지 시간 조건을 만족하면 종료하며, 들어 올린 뒤 다른 색으로 재시도하지 않는다.
5. 기록 영상에서 대상 선택과 들어 올리기를 각각 판정한다.

들어 올리기는 집게로만 지지된 블록의 최하단과 탁상면 사이 수직 간격이 `Δh` 이상인 상태를 `T_hold`초 이상 유지하는 것으로 정의한다. **임시 제안값은 `Δh=20 mm`, `T_hold=2초`, 시행 제한 시간 `30초`다.** 이 값은 기존 측정값이나 합의된 조건이 아니다. 전체 장면 영상에 측면 눈금 등 높이 판정 기준을 마련하여 개발 시험에서 확인하고, 종료 규칙과 함께 최종 평가 전에 고정한다.


<a name="doc-mirobot-experiment--5-평가-지표"></a>

### 5. 평가 지표


<a name="doc-mirobot-experiment--51-오프라인-지표"></a>

#### 5.1. 오프라인 지표

| 지표 | 정의·해석 |
| --- | --- |
| 위치 action 오차 `step_mm` | 예측과 라벨의 위치 3성분 차이를 Mirobot 배율의 mm로 환산한 평균 노름 |
| 누적 위치 action 오차 `chunk_end_mm` | 16개 위치 action 차이를 합한 뒤 노름을 구한 지표 |
| 집게 일치율 `gripper_agree` | 예측과 라벨의 그리퍼 action 부호 일치율 |
| 추론 시간 | 첫 호출과 준비 이후를 나누어 한 번의 추론 시간을 기록 |
| 제로 action 기준 | 움직이지 않는 예측의 같은 위치 오차. 단순히 작은 동작을 내는 것보다 나은지 비교 |

`chunk_end_mm`는 action 공간에서의 누적 오차이며, `follow` 방식의 실물 폐루프에서 측정한 끝점 오차는 아니다. 색별·에피소드별로 집계하고 집계 가중치를 명시한다. 기존 도구의 색별 값은 에피소드별 지표를 같은 가중치로 평균한다.


<a name="doc-mirobot-experiment--52-실물-지표"></a>

#### 5.2. 실물 지표

전체 시작 시행 수를 `N`으로 두고 세 성공률을 `성공 수/N`과 백분율로 보고한다. 완료 시간은 지시 색 집기에 성공한 시행의 중앙값으로 별도 보고한다.

| 지표 | 한 시행의 성공 판정 |
| --- | --- |
| 언어 준수율 | 첫 파지 시도에서 겨냥한 블록 색이 지시 색과 일치한다. 파지에 실패해도 대상 선택을 판정한다 |
| 집기 성공률·색 불문 | 어느 블록이든 높이·유지 시간 조건을 만족한다 |
| 지시 색 집기 성공률 | 지시한 색 블록이 높이·유지 시간 조건을 만족한다 |
| 완료 시간 | 지시 색 집기 성공 시행의 시작부터 성공 조건 성립까지. 해당 성공 시행 수와 전체 시간 초과 건수를 함께 제시한다 |

언어 준수율은 대상 선택을, 지시 색 집기 성공률은 과제 완수를 평가하는 핵심 지표다. 첫 파지 시도가 없거나 대상을 판정할 수 없으면 해당 구분을 기록하고 언어 준수 성공 수에 포함하지 않는다. 시작 이후 무동작·시간 초과·통신 이상·조작자 중단도 분모 `N`에 포함한다. 잘못된 색을 들어 올리면 색 불문 집기만 성공으로 기록한다.

전체 집계와 색별 결과를 제시한다. 적은 시행에서 나온 수치 차이만으로 우열을 단정하지 않는다. 체크포인트를 비교하면 같은 배치·지시 조합별 결과를 대응시킨다.


<a name="doc-mirobot-experiment--6-결과-기록-양식"></a>

### 6. 결과 기록 양식

**아래는 작성용 표이며 수치는 미측정이다.** `—`는 미측정으로, 0%를 뜻하지 않는다.


<a name="doc-mirobot-experiment--61-체크포인트별-오프라인-결과"></a>

#### 6.1. 체크포인트별 오프라인 결과

| update | 평가 에피소드 수 | 위치 action 오차 mm ↓ | 제로 기준 mm | 누적 위치 action 오차 mm ↓ | 집게 일치율 ↑ | 추론 시간 s ↓ |
| --- | --- | --- | --- | --- | --- | --- |
| 1,000 | — | — | — | — | — | — |
| 2,000 | — | — | — | — | — | — |
| 3,000 | — | — | — | — | — | — |
| 4,000 | — | — | — | — | — | — |


<a name="doc-mirobot-experiment--62-실물-결과"></a>

#### 6.2. 실물 결과

| 모델·update | 지시 색 | 시작 시행 수 N | 언어 준수 n/N | 색 불문 집기 n/N | 지시 색 집기 n/N | 성공 시 완료 시간 s |
| --- | --- | --- | --- | --- | --- | --- |
| Mirobot FT·4,000 | red | — | — | — | — | — |
| Mirobot FT·4,000 | green | — | — | — | — | — |
| Mirobot FT·4,000 | blue | — | — | — | — | — |
| Mirobot FT·4,000 | 전체 | — | — | — | — | — |

시행별로 `trial_id`, 배치 ID, 지시문, 체크포인트, 시작·종료 시각, 설정, 첫 파지 대상, 세 가지 성공 판정, 종료 이유, 영상·관측·action·명령 로그 경로를 남긴다. 저장 위치는 `cosmos-policy/W10/evaluations/real/` 아래로 한다.


<a name="doc-mirobot-experiment--7-현재-진행-상태와-해석-범위"></a>

### 7. 현재 진행 상태와 해석 범위

| 항목 | 확인 상태 |
| --- | --- |
| 시연 90개의 데이터 준비·학습 설정 | 확인 완료 |
| 파인튜닝 | 4,000 update 정상 완료, 네 체크포인트 저장 확인. [완료 기록](#doc-training-result) |
| 오프라인 평가 | CLI·입력 경로 확인. GPU 추론 결과는 미측정 |
| 실물 폐루프 | 미구현. `follow` 번역·실시간 상태 조회·반복 실행의 구현과 검증 필요 |
| 실물 평가·성공률 | 미실시·미측정 |

이 실험에서 확인하는 것은 현재 Mirobot 데이터·세 색 블록 과제·고정한 장비 조건에서의 학습과 실물 실행이다. 다른 물체나 로봇으로의 일반화, Panda 사전학습의 효과, 다른 정책보다 우수하다는 결론은 이 한 조건만으로 내리지 않는다. 결과를 쓸 때 학습 데이터 재현·새 배치에서의 실물 실행·아직 수행하지 않은 추가 비교를 구분한다.

---

<a name="doc-policy-run"></a>

## 정책 실행 도구 학습한 정책을 실물 Mirobot 에서 돌리기


> **설계** · 확인 2026-11-05 · 기준 `cosmos-policy@18a2acc`, 옛 파랑 녹화 10개 `docs/W9/data/raw/layoutblue1–10`(11/02 `영상1–10` 에서 이름 변경), HDF5 `data/hdf5_mix/mirobot_real/`
> 학습한 정책을 실물 Mirobot 에서 end-to-end 로 돌리는 도구. 무엇을 왜 만들었는지, 녹화로 확인한 것, 남은 결정.

**2026-11-06 실행 도구 추가:** 현재 학습된 `follow` 모델은 아래 B 방식의 가상 Panda 변환기로 연결했다.
(11/10 바로잡기) 실물 실행의 `--motion-scale 2` 는 이 B 방식과 별개로 얹은 배율이다. 배율을 데이터로 다시 정하는 작업은 [../W11/MOTION_SCALE.md](../W11/README.md#doc-motion-scale).
노트북 준비부터 실제 실행까지는 **[DEPLOY_MIROBOT.md](#doc-deploy-mirobot)**를 따른다. 아래의 결정 대기·루프 미구현 기록은 이전 조사 시점의 상태다.

계획: [../meetings/2026-11-02.md](../meetings/2026-11-02.md) action plan 3번. 학습 쪽 배경: [../W9/FINETUNE.md](../W9/README.md#doc-finetune) 7절(평가 경로 — 있는 것·빠진 것).

현재 90개 시연을 학습하고 실제 로봇에서 평가하는 논문 실험 절 형식의 계획과 실행 명령은 [MIROBOT_EXPERIMENT.md](#doc-mirobot-experiment)에 정리했다. 이 문서의 수치 검증은 아래에 적은 11/03의 옛 녹화를 대상으로 한 결과다.


<a name="doc-policy-run--0-왜-무엇을"></a>

### 0. 왜, 무엇을

학습은 한 번 끝까지 갔지만(W9 1차 파인튜닝) **학습한 정책을 돌려 볼 도구가 없었다.** 교수님 의견(11/02)은 어떤 정책으로든 end-to-end 를 먼저 해 보라는 것이다.
end-to-end 한 바퀴는 이렇다.

```
D405 프레임 ─┐                          ┌─ Mirobot 목표 자세 16개 (X Y Z A B C) + 집게 M4 S..
`?` 응답 ────┼─[관측 만들기]─ 정책 ─ action 16개 ─[명령 만들기]─┘
지시문 ──────┘   policy_obs.py              policy_io.py
```

**원칙 — 관측과 명령은 학습 데이터를 만든 계산과 똑같아야 한다.** 그래서 학습 HDF5 를 만든 동료 코드(`docs/W9/d405/`)를 불러 쓰고 복사하지 않는다.
같은지는 녹화 에피소드로 잰다 — 로봇도 GPU 도 필요 없다 (2절).


<a name="doc-policy-run--1-만든-것"></a>

### 1. 만든 것

| 파일 | 하는 일 | 왜 이렇게 |
| --- | --- | --- |
| `common/policy_io.py` | action → 목표 자세(`apply_action`), LIBERO 파지점 자세 → Mirobot `X Y Z A B C`(`libero_to_mirobot_pose`), action[6] → `M4 S40/S60` | 학습 변환(`common/servo.py`, `common/proprio.py`)의 역. 표준 라이브러리만 (`common/` 규약) |
| `tools/policy_obs.py` | D405 RGB → 256×256 손목 영상(`wrist_from_rgb`), `?` 위치·자세 + 집게 명령 기록 → proprio 9칸(`MirobotFrame.proprio`) | 동료 함수(`color_calibration.apply_rgb`, `prepare.gripper_track`)와 `common/proprio.py` 를 그대로 쓴다 |
| `tools/check_policy_io.py` | 위 둘을 녹화 에피소드로 검사 → `docs/W10/data/policy_io_check.json` | 실물에 붙이기 전에 계산이 학습 데이터와 같은지 |
| `tests/test_policy_io.py` | 역변환 단위 테스트 3개 | `servo_action` ↔ `apply_action`, Mirobot ↔ LIBERO 왕복 |
| `tools/eval_offline.py` | 체크포인트 합치기(CPU) + HDF5 관측으로 정책 실행 → 예측 action vs 라벨, 추론 시간 (GPU) | 실물 전에 정책이 라벨을 따라가는지, 한 번 묻는 데 몇 초인지. 4절 |

- **좌표 기준** — 실행 때도 녹화 때와 같은 기준 파일을 쓴다: `reference.jsonl`(Panda 시작 자세)과 `source.gcode` 머리말(짝·배율 0.663·공구). 세 색 seed 2 기준 파일은 이 값이 모두 같다(11/03 확인)
- **실행 환경** — `cosmos-policy/.venv` (정책과 같은 환경. cv2·h5py·robosuite·libero 있음)


<a name="doc-policy-run--2-녹화로-확인한-것-layoutblue110-4383칸-1103"></a>

### 2. 녹화로 확인한 것 (layoutblue1–10, 4,383칸, 11/03)

```bash
cosmos-policy/.venv/bin/python -m tools.check_policy_io     # 약 5분, GPU 안 씀. 새 녹화는 --episodes 영상11 … --hdf5-dir <dir>
python3 -m tests.test_policy_io
```

| 검사 | 결과 | 뜻 |
| --- | --- | --- |
| 영상 — 녹화 PNG → `wrist_from_rgb` vs HDF5 `eye_in_hand_rgb` | **4,383칸 모두 픽셀 차 0** | 실행 때 같은 함수로 프레임을 만들면 학습 영상과 같다 |
| 역변환 — LIBERO 자세 → Mirobot `X Y Z A B C` vs 녹화 `?` 값 | **0.0000 mm**, 각도 차 0 | 정책 출력을 Mirobot 명령으로 바꾸는 좌표 계산은 맞다 |
| 손가락 2칸 | 차 최대 4e-9 | B' 손가락(0.0140) 계산이 같다 |
| proprio — 그 시각 **직전 `?` 응답 하나**로 만든 위치 vs HDF5(앞뒤 응답 보간) | 평균 0.6 · p95 1.8 · 최대 3.9 mm. 응답 나이 평균 31 · 최대 103 ms | 실행 때는 보간할 "다음 응답" 이 없다. 응답이 16–17 Hz 라 이만큼 늦은 자세가 들어간다 |
| action → 목표 — 학습 action 을 **실물** 현재 자세에 더한 목표 vs 실제 다음 자세 | 평균 2.9 · p95 4.9 · 최대 8.2 mm (움직이는 칸만 평균 3.8 mm), 회전 최대 0.48° | 3절. 한 칸(0.05 s) 이동은 평균 1.0 · 최대 3.8 mm 라 그 3–4배다 |


<a name="doc-policy-run--3-걸리는-점--action-을-mirobot-목표로-바꾸는-법-결정-대기"></a>

### 3. 걸리는 점 — action 을 Mirobot 목표로 바꾸는 법 (결정 대기)

**학습 action 의 뜻.** Mirobot 녹화의 action 은 블록 없는 시뮬 Panda 가 실물 자세를 따라가며 받은 OSC_POSE 명령이다
(`docs/W9/d405/action_labels.py`). 칸 k 의 action 은 "**시뮬 Panda 의 현재 자세**에서 실물 다음 자세로 가라" 다.

```
action[k] × 스케일(0.05 m · 0.5 rad) = 실물[k+1] − 시뮬[k]
```

시뮬은 실물을 약 0.14 s 늦게 따라간다([../W9/FOLLOW.md](../W9/README.md#doc-follow) 4-3). 그런데 **실행 때 실물에는 시뮬이 없다.**
실물 현재 자세에 action 을 더하면 `실물[k+1] + (실물[k] − 시뮬[k])` — 시뮬이 늦은 만큼 앞선 곳이 목표가 된다. 2절 "action → 목표" 의 2.9 mm 가 이 늦음과 정확히 같다(HDF5 `follow_error_mm_deg` 평균과 영상마다 일치).

**묶음으로 실행하면 쌓인다.** Cosmos LIBERO 평가는 action 16개를 다시 묻지 않고 차례로 실행한다(`num_open_loop_steps 16`).
묶음 첫 실물 자세에서 16개를 차례로 더해 가면 늦음이 16번 더해진다 — 16번째 목표의 어긋남이 **평균 44 · p95 72 · 최대 87 mm** 다
(layoutblue1–10 의 모든 칸에서 시작한 묶음, `chunk16_open_loop_mm`). 블록 한 변이 20 mm 라 이대로는 쓸 수 없다.

| 후보 | 방법 | 좋은 점 | 걸리는 점 |
| --- | --- | --- | --- |
| A. 칸마다 실물에 더하기 | 칸마다 새 `?` 응답을 받아 그 자세에 action 하나를 더한다 (시뮬 안에서 OSC 가 하는 것과 같은 모양) | 시뮬 없음, 간단 | 목표가 늘 시뮬 늦음(평균 3–4 mm)만큼 앞선다 → 시연보다 빨리 움직이려 한다. 칸마다(20 Hz) 응답·명령이 오가야 하는데 응답은 16–17 Hz |
| B. 시뮬 Panda 를 루프 안에서 같이 | 라벨을 만든 빈 탁상 Panda(`action_labels.create_translator`)에 예측 action 을 넣고, 그 시뮬의 목표 자세를 Mirobot 에 보낸다 | 라벨을 만든 계산을 그대로 거꾸로 — 녹화 데이터에서는 목표가 실물 다음 자세와 같다. 서버 환경에 robosuite·libero 가 있다 | 실행 때 MuJoCo 를 같이 돌린다. 시작 때 시뮬을 실물 자세로 맞춰야 한다(라벨 만들 때의 warmup 과 같은 방식) |
| C. 라벨을 다시 만들기 | action = 실물 자세 차이(`servo_action(실물[k], 실물[k+1])`)로 HDF5 를 다시 쓰고, 실행 때는 묶음 첫 자세에서 차례로 더한다 | 거꾸로 계산이 정확하다 — 16개를 쌓아도 어긋남 0 (`chunk16_open_loop_real_labels_mm`, 최대 6e-16 mm). 실행 때 시뮬 없음. 다시 쓰는 도구가 이미 있다(`export_real_hdf5.export_episode` 의 `action_generator` 인자) | 라벨이 약 4배 작아진다(위치 평균 0.010 vs 지금 0.042, LIBERO 통계 표준편차 0.34–0.44) — 공식 통계로 펴면 0 근처에 몰려 학습이 어려울 수 있다(확인 안 함) |

- **이 결정은 세 색 90개 학습 전에** 내려야 한다 — C 는 라벨이 바뀌어 학습 데이터부터 다르다
- 제안(임의 판단) — **C**. Mirobot 데이터만으로 학습하기로 했으니(11/02) 라벨을 시뮬 Panda 에 묶어 둘 이유가 약하고, 실행 계산이 가장 단순하고 정확하다.
  "현재 로봇 자세 기준 목표" 라는 뜻은 Panda 시뮬 라벨(로봇 = 시뮬)과도 같다. 라벨이 작은 문제는 학습 결과로 확인하고, 안 되면 B 로 간다
- 정하지 않은 것: 묶음 16개 중 몇 개를 실행하고 다시 물을지, Mirobot 에 목표를 보내는 간격(20 Hz 를 따라갈 수 있는지)


<a name="doc-policy-run--4-다음"></a>

### 4. 다음

| 할 일 | 필요한 것 | 상태 |
| --- | --- | --- |
| 오프라인 평가 — 체크포인트 + HDF5 → 예측 action vs 라벨, 정책 한 번 추론 시간 | GPU (사용자가 tmux 에서), 1차 혼합 체크포인트 `w9_mix_p90m10_2000` | `tools/eval_offline.py` 작성, 체크포인트 합침(아래). **GPU 실행 대기** |
| 실행 루프 — 카메라·`?` → 관측 → 정책 → 명령. 처음엔 명령만 출력 | 3절 결정, 통신은 기존 브리지(`robot/camera_bridge.py`, `server/bridge_client.py`) | 3절 결정 뒤 |
| 실물 연결 시험 | 노트북(카메라·로봇) — 녹화가 끝난 뒤 | |

오프라인 평가를 위해 확인한 것 (11/03, 읽기만):

- **추론 함수** — `cosmos_utils.get_action` 은 손목만(`use_third_person_image=False`)을 지원하고, 설정은 10개 남짓만 읽는다(`suite`, `use_wrist_image`, `use_proprio`, `normalize_proprio`, `unnormalize_actions`, `chunk_size`, `trained_with_image_aug`, `use_jpeg_compression` 등)
- **영상 처리를 학습과 맞추기** — 학습 로더(`datasets/libero_dataset.py`)는 HDF5 영상을 뒤집거나 JPEG 로 압축하지 않고 무작위 자르기 증강만 한다.
  그래서 추론은 `flip_images False` · `use_jpeg_compression False` · `trained_with_image_aug True`(가운데 자르기). 공식 LIBERO 평가 명령(`flip_images True`, `use_jpeg_compression True`)을 그대로 쓰면 안 된다
- **모델 설정** — 학습 때 덮어쓴 값(`state_t=7`, 조건 프레임 3, `chunk_duration=25`)을 추론에도 줘야 한다. `load_model_from_checkpoint(..., experiment_opts=[...])` 로 줄 수 있다
- **체크포인트 형식** — 학습 체크포인트는 DCP(조각 파일, `iter_*/model`, 키 687개 모두 `net.*`, EMA 없음)인데, 추론 로더는 `load_from_local = True` 로 고정돼 DCP 읽는 쪽에 닿지 않는다(`model_loader.py:217`).
  CPU 에서 `torch.distributed.checkpoint.format_utils.dcp_to_torch_save` 로 한 파일(.pt)로 합쳐 넘긴다 (메모리·디스크 여유 있음). `strict=False` 로 읽으므로 **맞은 키 수를 꼭 확인한다** — 안 맞아도 오류 없이 빈 모델이 된다

`tools/eval_offline.py` (11/03):

- **합치기** — `--convert-only` 로 `iter_*/model_consolidated.pt` 를 만든다. `w9_mix_p90m10_2000/iter_000002000` 은 합쳐 뒀다 (3.91 GB, 6 s, 키 687개 bf16)
- **불러오기** — 모델은 `cosmos_predict2_2b_480p_libero__inference_only` + 손목 전용 덮어쓰기로 만들고(`skip_load_model`), 가중치는 직접 넣어 **안 맞는 키가 있으면 멈춘다**.
  CPU 만으로는 시험 못 했다 — 모델 코드가 import 때 flash-attn 을 확인하는데 CUDA 가 보여야 통과한다
- **입력** — HDF5 의 손목 영상·`robot_states`·지시문 T5(`data/hdf5_mix/t5_embeddings.pkl`), 통계는 학습과 같은 공식 LIBERO 통계. 기본은 16칸마다 한 번 묻는다
- **지표** — 칸마다 위치 차, 묶음 끝 차(16칸 합), 회전 차, 집게 부호 일치, 추론 시간. **기준선은 "모두 0"** — 정책이 이보다 나아야 의미가 있다
- **주의** — 기본 대상 Mirobot 10개는 1차 학습에 들어간 에피소드다. 일반화가 아니라 "학습 데이터를 따라가는가 · 경로가 도는가" 를 본다

---

<a name="doc-public-release"></a>

## GitHub 공개 전환 계획


> **설계** · 확인 2026-11-09 · 기준 `main@8533472c`(사전 조사), GitHub 공식 문서 (11/07 확인)
> 비공개 저장소를 공개하기 전에 — 공개되면 무엇이 보이는지, 어떻게 공개할지(결정 D1–D14, 11/07), 무엇을 어떤 순서로 처리하는지. 결정 목록은 10절.

배경: 우리 작업을 밖에서도 볼 수 있게 저장소를 공개하려 한다 (11/07 사용자, 미팅에서 공개가 필요해졌다). 설정에서 공개로 바꾸기만 하면 지금 파일뿐 아니라
커밋 212개의 옛 버전과 작성자 메일까지 같이 공개되므로, 바꾸기 전에 찾을 것과 순서를 먼저 정했다.


<a name="doc-public-release--0-요약"></a>

### 0. 요약

- 공개되면 지금 파일만 보이는 게 아니다. 히스토리 전체(지금은 없는 경로 2,269개 포함), 작성자 이름·메일 5종(개인 메일 2·학교 메일 1), LFS 파일 2만여 개(9.45 GB), GitHub 에 있다면 Actions 기록까지 보인다 (1절)
- **결정 (11/07 사용자, 10절)**
  - 지금 저장소는 비공개로 계속 쓰고, 모든 커밋에서 민감정보를 빼거나 가린 히스토리를 **새 공개 저장소 `urop-mirobot-vla`** 에 올린다 (D1·D8). 커밋 기록으로 꾸준히 진행한 것과 프로젝트가 발전한 과정을 보여 주기 위해서다
  - 이후에도 비공개에서 작업하고 **일주일마다** 같은 규칙으로 내보낸다 (D7)
  - 원본 데이터는 작은 텍스트만 남기고, 표본 W10 `L01` 세 색만 사진까지 — 공개판에서는 LFS 가 아닌 일반 파일로 (D4)
  - 작성자는 전석환·김민수 두 명, 메일은 GitHub noreply. 라이선스는 MIT (D10·D5)
- 진행 순서는 7절. 멈추는 곳은 토큰·키가 나올 때(알림)와 최종 검토뿐이다
- **공개 (11/09, 13절)** — `github.com/williamjeon7/urop-mirobot-vla`. 다음 갱신부터 6절 명령에 지난번 공개 해시를 넣는다 (첫 공개 `8f878ae`)
- **결과 (11/07, 12절)** — 토큰·비밀번호·키는 0개. 다시 쓴 히스토리(저장소 밖)에서 IP·계정·동료 아이디·세션 링크·교수님 인용 원문이 모두 사라졌고, 같은 규칙으로 다시 돌려도 같은 해시가 나온다. 최종 검토와 Windows 연결 시험이 남았다


<a name="doc-public-release--1-공개로-바꾸면-보이는-것"></a>

### 1. 공개로 바꾸면 보이는 것

| 무엇 | 지금 (11/07) | 공개되면 |
| --- | --- | --- |
| 지금 파일 (`main`) | 23,936개 | 누구나 보고 받는다 |
| 히스토리 | 커밋 212개 (`main@8533472c`, 9/8 부터). 지금 `main` 에 없는 경로 2,269개 (지웠거나 옮긴 것). 처음엔 215개로 셌는데, Claude·Codex 도구가 남긴 로컬 체크포인트 참조의 커밋 3개가 섞여 있었다 — 이 참조들은 내보내지 않는다 | 커밋을 열면 지운 파일과 옛 내용이 그대로 보인다 |
| 커밋 정보 | 작성자 5종 — 개인 메일 2, 학교 메일 1, GitHub noreply 2. 커밋 126개의 메시지에 Claude 세션 링크 | 모든 커밋의 이름·메일·메시지 |
| Git LFS | `main` 21,885개 · 9.45 GB (히스토리 전체 22,289개) | 누구나 받는다. 받는 양은 **소유자 계정의 전송량**으로 잡힌다 |
| GitHub 쪽 | 이슈·PR·위키·릴리스·Actions 기록 — 있는지 아직 모름 (서버에 `gh` 없음) | Actions 기록과 로그도 공개된다 |

GitHub 문서에서 확인한 것 (11/07):

- 공개로 바꾸면 Actions 기록과 로그가 모두에게 보이고, 별·watcher 는 지워지고, push ruleset 은 꺼진다. 비공개 fork 는 떨어져 나가 따로 된 비공개 저장소가 된다 — [Setting repository visibility](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility)
- 히스토리를 고쳐 강제 푸시해도 옛 커밋은 **clone·fork, SHA 로 여는 캐시 화면, 그 커밋을 가리키는 PR** 에 남는다. 캐시와 PR 참조는 GitHub Support 에 요청해야 지워지는데, 토큰처럼 교체하면 해결되는 것과 민감하지 않은 정보는 지워 주지 않는다 — [Removing sensitive data from a repository](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)
- 토큰·비밀번호가 나오면 **먼저 폐기·교체**한다 (같은 문서)
- LFS 파일은 히스토리를 고쳐도 GitHub 저장 공간에 남는다. 지우려면 저장소를 지우고 다시 만들거나 Support 에 요청한다 — [Removing files from Git LFS](https://docs.github.com/en/repositories/working-with-files/managing-large-files/removing-files-from-git-large-file-storage)
- LFS 는 남이 받아도 소유자 전송량으로 잡힌다. GitHub Free 는 한 달에 전송 10 GiB·저장 10 GiB 이고, 결제 수단 없이 전송량을 넘기면 다음 달까지 **계정의 LFS 가 꺼진다** — [Git LFS billing](https://docs.github.com/en/billing/concepts/product-billing/git-lfs). `main` 의 LFS 9.45 GB 를 누가 한 번 통째로 받으면 거의 다 쓰고, 그러면 노트북 녹화를 올리고 받는 우리 작업도 막힌다 (요금제는 확인 필요)
- 프로필 기여 그래프(잔디)는 커밋 **작성일(author date)** 로 찍힌다. 작성자 메일이 그 계정에 등록된 메일이고, fork 가 아닌 저장소의 기본 브랜치이고, 그 저장소의 협업자 등일 때 — [Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)


<a name="doc-public-release--2-어디에-무엇이-있나-사전-조사"></a>

### 2. 어디에 무엇이 있나 (사전 조사)

파일 이름·크기·커밋 정보만 본 결과다 (11/07, `main@8533472c`).

| 항목 | 값 |
| --- | --- |
| 폴더별 | `Mirobot_data/` 18,000 · `docs/` 5,571 (그중 `docs/W9` 5,313) · `data/` 210 · `trajectories/` 43 · `tools/` 41 · `tests/` 24 · `robot/` 12 · 루트 11 · `common/` 10 · `server/` 9 · `requirements/` 4 · `.vscode/` 1 |
| 종류별 | PNG 20,055 · JSON 768 · JSONL 538 · Python 167 · G-code 164 · MP4 100 · NPZ 100 · Markdown 73 · JPG 47 · log 21 · GIF 20 · HDF5 10 · pptx 5 · zip 3 · pkl 3 |
| 히스토리에만 있는 경로 | `docs/W9/data/` 2,209 · `Mirobot_data/W10/L13_red` 29 (다시 찍기 전) · `mirobot_control/` 11 · `docs/W4/Mirobot_Cosmos_LIBERO_사진포함` 사진과 zip 10 · 옛 문서·pptx 몇 개 |
| 큰 파일 (LFS 아님) | HDF5 10개 50–89 MB (`docs/W9/data/hdf5/mirobot_real/`, `.gitignore` 대상인데 강제로 추가됨), pptx 최대 72 MB. `.git/objects` 955 MB |
| 안을 따로 열어야 하는 파일 | pptx 5 · zip 3 (히스토리에 1개 더) · pkl 3 |
| 깨진 항목 | 루트 `mirobot-vla` — 이 저장소의 9/8 커밋(`aec05042`)을 가리키는 gitlink. GitHub 에서는 열리지 않는 하위 모듈로 보인다 |
| 서버에 있는 도구 | `git`, `git-lfs`, `ffprobe`, Python(`urop` env). gitleaks·trufflehog·detect-secrets·git-filter-repo·bfg·`gh` 는 없다 |


<a name="doc-public-release--3-찾을-것과-처리-d13"></a>

### 3. 찾을 것과 처리 (D13)

검사에서 나오는 것은 아래처럼 처리한다 (11/07 사용자 승인). 지금 파일, 모든 옛 버전, 커밋 메시지에 똑같이 적용하고,
기준에 안 맞는 애매한 것만 최종 검토 때 목록으로 본다.

| 분류 | 나오는 것 | 처리 |
| --- | --- | --- |
| ① 접속·보안 | 토큰·비밀번호·개인 키 | 바로 알림 (폐기·교체는 사용자). 모든 커밋에서 지운다 |
| | 서버 IP·SSH 포트·계정 이름·호스트 키 | 옛 버전은 `<SERVER_IP>`·`<SSH_PORT>`·`<USER>` 같은 자리표시로. 지금 코드는 로컬 설정 파일에서 읽게 고친다 (4.6절, D14) |
| ② 사람 | 경로 속 계정 이름 (`<USER_PATH>`, `<USER_PATH> | `~` 또는 `<USER>` 로 |
| | 이름 | 그대로 (D9) |
| | 커밋 작성자 메일 | GitHub noreply 로 (4.5절, D10) |
| | 사진·영상의 내용, 사진 속 GPS | 보지 않는다 — 학교에서 학부생이 하는 프로젝트라 상관없다 (11/07 사용자). 지금 JPG 49개 중 GPS 가 든 것은 0개 |
| ③ 학교·연구 | 교수님 말 직접 인용 | 요약으로 (4.3절, D3) |
| ④ 저작권 | 외부에서 가져온 코드 | 출처와 원래 라이선스를 표시. 재배포가 안 되는 라이선스면 뺀다. 우리 것은 MIT (4.5절, D5) |
| ⑤ 데이터 | 원본 녹화 | 4.4절 (D4) |
| ⑥ 정리 | zip 3개(`gcode_run.zip`, `mirobot-policy-robot.zip`, `data/gcode_run.zip`), 깨진 gitlink `mirobot-vla`, `.aborted` 파일, pkl 3개 | 모든 커밋에서 뺀다 |
| ⑦ 그대로 두는 것 | 서버 이름(OASYS), 카메라·로봇 일련번호 | 그대로 — IP·포트·계정이 빠지면 이것만으로는 접속할 수 없다 |
| ⑧ pptx 5개 | 안의 글자 | ①·②에 걸리는 부분만 처리하고 파일은 남긴다 |
| ⑨ 커밋 메시지 | 세션 링크·세션 ID / Claude 공동 작성자 표시 | 지운다 / 남긴다 (4.5절, D11). 그 밖은 위 규칙 그대로 |

GitHub 설정(이슈·PR·Actions 등)은 B2 라 지금 저장소의 것이 공개되지 않는다. 새 저장소는 빈 상태에서 시작한다.


<a name="doc-public-release--4-공개-방식-d1--b2-로-정함"></a>

### 4. 공개 방식 (D1) — B2 로 정함

| | A. 이 저장소를 고쳐서 공개 | B1. 새 저장소, 첫 커밋 하나 | B2. 새 저장소, 히스토리를 다시 써서 |
| --- | --- | --- | --- |
| 하는 일 | 히스토리를 다시 써서 강제 푸시한 뒤 공개로 바꾼다 | 정리한 지금 파일만 커밋 하나로 올린다 | 복제본에서 모든 커밋을 고쳐 새 저장소에 올린다 |
| 커밋 기록 | 남는다 | 없다 | 남는다 (날짜·메시지·순서) |
| 옛 내용 | SHA 캐시·PR 참조에 남을 수 있다. LFS 는 저장소를 다시 만들어야 지워진다 | 갈 길이 없다 | 갈 길이 없다 — 옛 커밋은 비공개 저장소에만 있다 |
| 검사할 범위 | 모든 커밋의 모든 파일 버전, 메시지, LFS 22,289개, GitHub 이슈·PR·Actions | 올릴 파일만 | 올릴 경로의 모든 옛 버전, 메시지 |
| 설치 | git-filter-repo 2.47 이상 | 없음 | git-filter-repo |
| 이후 작업 | 공개 저장소에서만 (비공개 작업 불가) | 비공개에서. 내보낼 때마다 묶음 커밋 하나 | 비공개에서. 같은 규칙으로 이어서 내보낸다 (6절) |

**결정: B2** (11/07 사용자). 커밋 기록이 있어야 꾸준히 진행했다는 것과 프로젝트가 어떻게 발전했는지가 보인다.
A 는 옛 커밋과 LFS 가 GitHub 에 남을 수 있어서, B1 은 기록이 남지 않아서 고르지 않았다.


<a name="doc-public-release--41-히스토리-다시-쓰기"></a>

#### 4.1 히스토리 다시 쓰기

새 커밋으로 지우면 옛 커밋을 열었을 때 그대로 보인다. 다시 쓰기는 모든 커밋을 고쳐, 처음부터 없었던 히스토리를 새로 만든다.

```
새 커밋으로 지우기
  C1 (IP 있음) ── C2 (IP 있음) ── C3 (IP 지움)      → C1·C2 를 열면 IP 가 보인다

히스토리 다시 쓰기
  C1' (<SERVER_IP>) ── C2' (<SERVER_IP>) ── C3'      → 어느 커밋을 열어도 없다. 날짜·메시지·순서는 그대로
```

`git filter-repo` 를 한 번 돌리면 모든 커밋에 적용된다 — 경로 빼기, 문자열 바꾸기, 작성자 메일 바꾸기, 메시지 정리.
비어 버린 커밋도 지우지 않고 남긴다.

| 남는 것 | 바뀌는 것 |
| --- | --- |
| 커밋 수·날짜·순서, 메시지(정리한 것), 작성자 이름 | 커밋 해시 전부, 작성자 메일(→ GitHub noreply), 뺀 파일과 가린 문자열 |


<a name="doc-public-release--42-발전-과정을-살리는-기준"></a>

#### 4.2 발전 과정을 살리는 기준

사용자 요청 (11/07): 커밋 기록으로 프로젝트가 어떻게 발전했는지도 보여야 한다.

1. **빼기보다 가리기** — 파일을 통째로 빼면 그 파일이 바뀌어 온 과정이 사라진다. 코드·문서는 남기고 문자열만 바꾼다. 통째로 빼는 건 원본 데이터와 3절 ⑥ 정도로 줄인다
2. **커밋 메시지는 남긴다** — 발전 과정의 설명 자체다. 세션 링크 같은 줄만 정리한다
3. **지운 파일의 옛 버전도 남긴다** — 예: `mirobot_control/` (처음 받은 Windows 제어 코드). 외부 코드면 라이선스 확인 후 (3절 ④)
4. **자리표시는 하나로** — 같은 값은 늘 `<SERVER_IP>` 처럼 같은 이름으로 바꿔 커밋 사이의 차이가 깔끔하게 보이게
5. **데이터 커밋도 남긴다** — 녹화를 올린 커밋도 순서와 날짜가 보이게

대가: 남기는 파일이 많을수록 검사할 옛 버전이 늘어난다. 커밋 해시가 바뀌어, 문서 머리말 `기준` 줄의 커밋 해시는 공개 저장소의 해시와 안 맞는다.


<a name="doc-public-release--43-미팅-기록-d3--전부-공개-회신-원문만-요약"></a>

#### 4.3 미팅 기록 (D3) — 전부 공개, 회신 원문만 요약

결정 (11/07 사용자): 숨길 독창적 아이디어가 있는 프로젝트가 아니므로 미팅 기록은 전부 공개한다.

- **교수님 말을 직접 옮긴 원문만 요약으로 바꾼다** — 예: `meetings/2026-09-28/Professor reply.md` 의 "회신 원문" 단락. 다시 쓰기 규칙으로 **모든 옛 버전**에 같은 요약을 넣어, 9/30 커밋을 열어도 요약만 보이게 한다. 아래의 우리 판단·결정·따라온 것은 그대로. 요약 문장은 최종 검토 때 사용자가 확인한다
- 파일을 통째로 빼는 방법은 쓰지 않는다 — 우리 분석까지 빠지고, 이 파일을 가리키는 6곳(코드 주석 1곳 포함)의 링크가 옛 버전에서 깨진다
- **형식은 비공개 저장소에서 새 커밋으로 통일했다** (11/07) — 미팅 기록 9개(README 제외) 중 README 양식을 따르던 것은 3개였다. 나머지는 action plan 메모 4개, 회신 기록 1개, 보고 메일 원문 1개. 내용은 그대로 두고 형식만 바꿨으며, 머리말에 "형식 정리 날짜, 내용은 원래 그대로" 를 적었다. 처음부터 통일돼 있던 것처럼 히스토리를 다시 쓰지는 않는다 (기록이 사실과 달라진다)
- 앞으로의 미팅도 같은 양식을 쓰도록 [../meetings/README.md](../meetings/README.md) 기록 양식을 고쳤다
- 지금 아는 직접 인용은 두 곳 — `2026-09-28/Professor reply.md` 의 "회신 원문", `2026-09-21.md` 의 "보고 뒤 교수님 회신" 인용. 비공개 저장소에는 그대로 두고 공개 때 요약으로 바꾼다
- 공개 동의(D2)는 따로 받지 않는다 — 공개는 미팅에서 필요해져 시작한 작업이라 교수님·동료가 이미 안다 (11/07 사용자)


<a name="doc-public-release--44-원본-데이터-d4--작은-텍스트와-표본-l01-세-색"></a>

#### 4.4 원본 데이터 (D4) — 작은 텍스트와 표본 `L01` 세 색

결정 (11/07 사용자): 원본 녹화는 작은 텍스트만 남기고, 표본 하나만 사진까지 남긴다.

| 대상 | 공개판 |
| --- | --- |
| `Mirobot_data/`, `docs/W9/data/` 의 사진·영상·npz (LFS), HDF5·pkl·npy | 모든 커밋에서 뺀다 |
| 같은 폴더의 json·jsonl·G-code·log·csv·py·md | 남긴다 — 녹화마다 무엇을 어떤 형식으로 남겼는지 보이게 |
| 표본 `Mirobot_data/W10/L01_red` · `L01_green` · `L01_blue` (약 300 MB) | 폴더 전체를 남긴다 — 같은 배치에서 목표 색만 바꾼 세 녹화 |

- 공개판에서는 표본을 **LFS 가 아닌 일반 파일**로 넣는다 (11/07 사용자). LFS 는 남이 받을 때마다 소유자 계정 전송량(Free 월 10 GiB)이 나가고, 넘으면 계정 전체의 LFS 가 꺼져 비공개 쪽 녹화 동기화까지 막힌다. 일반 파일은 받는 양을 세지 않는다. 공개판의 `.gitattributes` 에서는 LFS 줄을 지운다
- 비공개 저장소는 지금처럼 LFS 를 쓴다
- 다른 원본 데이터는 나중에 Hugging Face 같은 곳에 따로 공개할 수 있다 (정하지 않음)


<a name="doc-public-release--45-작성자커밋-메시지readme라이선스-d10d11d12d5"></a>

#### 4.5 작성자·커밋 메시지·README·라이선스 (D10·D11·D12·D5)

**작성자 (D10)** — 5종을 두 명으로 모은다 (사용자: `<SERVER_USER>`·`williamjeon7` = 전석환, `minsu`·`MinsuKim`·`MinsuKim-AI` = 김민수). 메일은 각자의 GitHub noreply.
실제 메일이 든 대응표는 저장소 밖에 둔다.

| 지금 | 공개판 |
| --- | --- |
| `<SERVER_USER>` (개인 메일), `williamjeon7` (학교 메일) — 158개 | 전석환 `<EMAIL>` |
| `minsu` (개인 메일), `MinsuKim`·`MinsuKim-AI` (noreply) — 58개 | 김민수 `<EMAIL>` |

- noreply 는 GitHub 가 계정마다 주는 커밋 전용 주소다. 실제 메일이 안 나가면서 계정과 항상 연결돼, 각자 프로필 잔디에 원래 날짜로 찍힌다. 김민수 커밋이 김민수 프로필에 찍히려면 새 저장소 협업자로 추가한다
- 이 서버의 git 설정은 `MinsuKim-AI` 다. 11/07 공개 작업 커밋은 명령에서 작성자를 전석환 noreply 로 지정했다

**커밋 메시지 (D11)** — `Claude-Session:` 링크 127줄과 자동 저장 커밋 3개의 세션 ID 는 지운다. `Co-Authored-By: Claude` 128줄은 남긴다 —
AI 도구와 함께 작업한 것을 숨기지 않는다. 김민수는 커밋을 직접 하므로 Codex 표시는 넣지 않는다.

**README (D12)** — 맨 위에 한국어 소개 단락(무엇을·왜·지금까지·읽는 순서·공개판 안내·라이선스), 맨 아래에 연락처 칸
(전석환 개인·학교 메일, 김민수는 비움). 비공개 README 에 넣어 같이 내보낸다. 연락받을 메일은 커밋이 아니라 README 에 둔다 — 나중에 바꿀 수 있다.

**라이선스 (D5)** — MIT, `Copyright (c) 2026 전석환, 김민수`. 영문 이름 같은 세부는 나중에 고쳐도 된다.


<a name="doc-public-release--46-접속-정보-d14--코드가-로컬-설정-파일에서-읽는다"></a>

#### 4.6 접속 정보 (D14) — 코드가 로컬 설정 파일에서 읽는다

결정 (11/07 사용자): 서버 IP·포트·계정을 코드에 적지 않고, git 에 안 올라가는 로컬 설정 파일(`.gitignore` 의 `*.local.json`)에서 읽게 고친다.
자리표시만 든 예시 파일을 커밋한다. 옛 버전은 3절 ① 대로 자리표시로 바꾼다.

고친 것 (11/07):

| 파일 | 바뀐 것 |
| --- | --- |
| `config/connection.example.json` (새로) | 자리표시만 든 예시. 커밋한다 |
| `config/connection.local.json` (새로, Git 제외) | 이 서버의 실제 값. 예전 코드의 기본값과 같은지 확인했다 |
| `tools/pair_windows.py` | 기본값을 지우고 위 파일을 읽는다 (`--connection` 으로 다른 파일 지정). 파일이 없거나 값이 비면 바로 멈춘다 |
| `tools/windows_pair_bootstrap.ps1` | 설치할 때 노트북의 `mirobot-policy\config\connection.local.json` 에 같은 값을 써 둔다 |
| `start_mirobot_windows.ps1` | 기본값을 지우고, 인자가 없으면 위 파일에서 읽는다 |
| `tests/test_windows_pairing.py` | 기존 테스트에 값을 명시하고 2개 추가 (설정 파일 읽기, 예시 파일은 거부) — 15개 통과 |
| [DEPLOY_MIROBOT.md](#doc-deploy-mirobot) | 1-1절에 설정 파일 단계, 5절·기본 설정 표에 한 줄씩 |

- 설명 속 예시 명령(`robot/camera_bridge.py`, `server/replay_with_*.py` 의 LAN 주소)과 문서 속 값은 코드가 쓰는 값이 아니라서 비공개에는 그대로 두고, 공개판에서 자리표시로 바꾼다
- Windows 쪽 확인 (11/09): 노트북에서 다시 설치 → 설정 파일 생김·연결, 인자 없이 다시 켜도 연결, 서버 `--devices` 정상 (13절)


<a name="doc-public-release--5-새-공개-저장소-d8--urop-mirobot-vla"></a>

### 5. 새 공개 저장소 (D8) — `urop-mirobot-vla`

- 이름: `github.com/williamjeon7/urop-mirobot-vla` (11/07 사용자). 지금 저장소와 이름이 달라 서버·노트북·동료 clone 은 건드리지 않는다
- **사용자가** 맨 마지막(묶음 6)에 GitHub 에서 만든다. 빈 저장소로 — README·.gitignore·LICENSE 자동 생성은 끈다 (첫 커밋이 생기면 올릴 히스토리와 부딪친다)
- **fork 로 만들지 않는다** — fork 는 원래 저장소와 커밋 저장소를 같이 써서 옛 커밋이 따라갈 수 있다
- **처음엔 비공개로 만들어** push 하고, GitHub 화면에서 어떻게 보이는지 확인한 뒤 공개로 바꾼다. 옛 히스토리가 처음부터 없으니 나중에 바꿔도 안전하다
- 김민수(`MinsuKim-AI`)를 협업자로 추가한다 (잔디 조건)


<a name="doc-public-release--6-이후-작업--비공개에서-하고-일주일마다-내보낸다-d7"></a>

### 6. 이후 작업 — 비공개에서 하고 일주일마다 내보낸다 (D7)

결정 (11/07 사용자): 일주일 주기.

| | ① 비공개에서 작업, 정기적으로 내보내기 (결정) | ② 공개 저장소로 옮겨서 작업 |
| --- | --- | --- |
| 매일 작업 | 지금과 같다. IP·접속 절차·미팅 기록을 적어도 된다 | 커밋마다 민감정보가 없는지 조심해야 한다 |
| 실수했을 때 | 내보내기 전 검사에서 걸러진다 | 커밋하는 순간 공개된다. 다시 쓰기 + 강제 푸시 |
| 노트북 녹화·미팅 기록 | 지금처럼 같은 저장소 | 따로 둘 비공개 저장소나 드라이브가 필요 — 결국 둘 |
| 공개 반영 | 내보낼 때 | 바로 |

내보내기 한 번 (스크립트는 저장소 밖 `~/UROP_public_audit/export/`):

```bash
bash ~/UROP_public_audit/export/export.sh main <지난번 공개 main 해시>   # 복제 → 다시 쓰기 → 확인
cd ~/UROP_public_export/work && git push <EMAIL>:williamjeon7/urop-mirobot-vla.git main   # 사용자
```

1. 비공개 저장소를 새로 clone 한다 (작업 폴더는 건드리지 않는다)
2. 처음 공개 때와 **같은 규칙**으로 다시 쓴다 — 이미 공개한 커밋은 같은 해시로 다시 나오고, 그 뒤의 새 커밋만 늘어나므로 강제 푸시 없이 이어서 올라간다 (11/07 두 번 돌려 같은 해시 확인)
3. 확인(`verify.py`) — 남으면 안 되는 문자열, 대응표에 없는 작성자, 세션 링크, gitleaks, 95 MB 넘는 파일, 지난번 공개 `main` 이 조상인지. 하나라도 걸리면 멈춘다
4. 사용자가 push 한다

지킬 것:

- 비공개 `main` 은 강제 푸시하지 않는다 — 히스토리가 바뀌면 내보낸 결과의 해시도 바뀐다
- 규칙 파일(바꿀 문자열 목록·메일 대응표)은 실제 값이 들어 있으니 저장소 밖에 둔다 (9절)
- 새 사람·새 메일이 생기면 대응표에 먼저 넣는다. 검사에서도 걸리게 한다
- 규칙을 추가해도 이미 공개한 커밋에 걸리지 않으면 이어서 올라간다. 걸리면 그 내용은 이미 공개된 것이라 교체·강제 푸시를 따로 판단한다

내보낸 기록:

| 날짜 | 공개 `main` | 커밋 | 있었던 일 |
| --- | --- | --- | --- |
| 11/09 | `8f878ae` | 227 | 첫 공개 |
| 11/16 | `78bff66` | 255 | 공개 저장소에만 있던 동료의 README 연락처 수정(`584267b`, GitHub 화면에서 직접 고침)을 비공개에 옮기고 **공개 저장소를 한 번 강제 푸시**(README 내용은 같음). 규칙 두 가지 추가 — 점검 사진 폴더 3개(`data/camera_snapshots/`, `data/capture_rate_checks/`, `data/review_audit/`)를 원본 데이터로 빼기, README 김민수 연락처 줄은 공개(사용자, 한 번뿐인 일). 공개 전 커밋 하나의 작성자를 바로잡느라 **비공개 `main` 도 한 번 강제 푸시**(아직 공개 전이라 공개 해시와 상관없음). 이미 공개된 `8f878ae` 까지 해시 그대로 — [../W12/WORKLOG.md](../W12/README.md#doc-worklog) 1 |
| 11/30 | `012fec3` | 329 | `cleanup/hf-migration` 브랜치를 PR #1 로 비공개 `main` 에 합친 뒤(`86c0c6b0`) 내보냈다. 강제 푸시는 없었다. 11/24 정리 커밋 6개(작성자 `Codex`)는 민수가 돌린 것이라 대응표에서 김민수로 넣었다. README 이름과 연락처는 되살렸고, 표본 `L01` 사진(D4)은 지금 파일에서 빠져 옛 커밋에만 남는다. 11/25 서버 정리 때 지운 규칙과 스크립트는 작업 기록에서 되살렸고, 비공개 커밋 255개를 다시 변환해 `78bff66` 이 같은 해시로 나오는 것을 확인했다. push 뒤 새로 받은 사본에서도 `verify.py` 가 통과했다 |


<a name="doc-public-release--7-진행-순서"></a>

### 7. 진행 순서

결정을 모두 정한 뒤 한 번에 진행한다 (11/07 사용자). 작업은 **`public-release` 브랜치**에서 하고 (11/07 사용자), 다시 쓰기는 이 브랜치 끝을 기준으로 한다.
`main` 에는 최종 검토를 마친 뒤 합친다 (11/09 합치고 브랜치를 지웠다 — 이후 작업과 매주 내보내기는 `main`). 묶음마다 WORKLOG 항목을 남긴다.

| 묶음 | 하는 일 | 바뀌는 것 | 멈추는 곳 |
| --- | --- | --- | --- |
| 1. 계획 (11/07) | 공개 범위·현재 상태 조사, 찾을 것, 방식 비교, 결정 D1–D14 | 이 문서, WORKLOG, [../README.md](../README.md) 목록 | 끝남 |
| 1-1. 미팅 기록 형식 통일 (11/07) | 기록 양식 정리, 10/05 샘플 확인 뒤 나머지 (4.3절) | `docs/meetings/` | 끝남 |
| 1-2. 준비 | 접속 정보를 로컬 설정 파일로(D14), README 소개·연락처, LICENSE, 도구 설치(D6) | `public-release` 커밋, 저장소 밖 `~/UROP_public_audit/` | — |
| 2. 지금 파일 검사 | 텍스트 패턴, gitleaks, pptx·zip 안의 글자 | 없음 (읽기만) | 토큰·키가 나오면 알림만 |
| 3. 히스토리 검사 → 규칙 | 모든 커밋의 파일 버전(같은 내용은 한 번), 지운 파일, 커밋 메시지·작성자. 뺄 경로·바꿀 문자열·작성자 대응표·메시지 정리·회신 요약 | 저장소 밖 규칙 파일 | — |
| 4. 다시 쓰기 | 저장소 밖 복제본에서 규칙대로. 표본 `L01` 을 일반 파일로 | 저장소 밖 복제본 | — |
| 5. 확인 → 최종 검토 | 다시 쓴 히스토리 전체를 다시 검사, 새로 clone 해서 보기, 문서 링크. 바꾼 것·뺀 것·작성자·요약 문장·README 소개를 한 번에 보여 줌 | 없음 | **최종 검토 (사용자)** — 로봇 연결 시험 포함 |
| 6. 공개 | **사용자** — 새 저장소를 비공개로 만들어 push, 화면 확인 후 공개로 전환, 김민수 협업자 추가 (5절). `public-release` 를 `main` 에 합친다 | GitHub | — |
| 7. 공개 후 | 로그아웃한 창에서 보기, Security 탭 알림. 이후 일주일마다 내보내기 (6절) | 필요하면 규칙 수정 | — |

- 토큰·개인 키가 나오면 순서와 상관없이 바로 알린다. 폐기·교체는 사용자가 해당 사이트에서 한다 — 노트북·동료 clone 에는 옛 히스토리가 남아 있다
- 사용 한도로 끊겨도 이어서 할 수 있게, 위험한 작업은 저장소 밖 복제본에서만 하고 단계마다 저장소 밖 진행 기록에 적는다


<a name="doc-public-release--8-검사-방법"></a>

### 8. 검사 방법

`git`, `git-lfs`, Python 과 설치한 도구 두 개(D6, 11/07 사용자)로 한다. 도구는 저장소 밖에만 둔다.

| 도구 | 하는 일 | 설치 위치 |
| --- | --- | --- |
| git-filter-repo | 히스토리 다시 쓰기 | `~/UROP_public_audit/` 의 venv (`urop` env 는 안 건드림) |
| gitleaks | 토큰·키 형식을 모든 커밋에서 찾기 (정규식 검사를 한 번 더) | `~/UROP_public_audit/` |

- **텍스트** — `git cat-file --batch` 로 커밋된 내용을 꺼내고, 같은 내용은 한 번만 검사한다. 한글 경로는 `-c core.quotePath=false`
  - 패턴: IP 주소, `ssh -p`·`<SERVER_USER>@host`, `BEGIN … PRIVATE KEY`, 토큰 형식(`hf_`, `ghp_`, `github_pat_`, `sk-`, AWS `AKIA`), `WANDB_API_KEY`, `password`·`token`·`secret` 에 값을 넣은 줄, 메일, 전화번호, 절대 경로(`/mnt/hdd/home/`, `/home/`, `<USER_PATH>
- **pptx·zip** — 풀지 않고 안의 목록과 글을 읽는다. pptx 는 작성자(`docProps/core.xml`)·슬라이드 글·노트
- **커밋 메시지** — 파일과 같은 패턴으로
- 사진·영상의 내용과 위치 정보는 보지 않는다 (3절 ②). 빼기로 한 HDF5·pkl·npy 는 열지 않는다


<a name="doc-public-release--9-기록-규칙--이-문서도-공개된다"></a>

### 9. 기록 규칙 — 이 문서도 공개된다

- 찾은 실제 값(IP·메일·토큰), 파일별 목록, 다시 쓰기 규칙 파일, 복제본은 **저장소 밖** `~/UROP_public_audit/` 에만 둔다. 저장소 안에 두면 공개 저장소에 같이 들어갈 수 있다
- 이 문서와 WORKLOG 에는 분류·개수·파일 위치만 적고, 값은 `<SERVER_IP>` 처럼 가린다 (README 연락처와 noreply 주소는 공개할 값이라 그대로 적는다)
- 처리 결정은 분류마다 표로 남긴다 (누가·언제)


<a name="doc-public-release--10-결정-목록"></a>

### 10. 결정 목록

D 는 차례로 밟는 단계가 아니라 따로 정한 결정이다. 모두 11/07 사용자가 정했다.

| # | 정할 것 | 결정 | 자세히 |
| --- | --- | --- | --- |
| D1 | 공개 방식 | 히스토리를 다시 써서 새 공개 저장소로 (B2) | 4절 |
| D2 | 공개 동의 | 따로 받지 않는다 — 미팅에서 정한 일이라 교수님·동료가 이미 안다 | 4.3절 |
| D3 | 미팅 기록 | 전부 공개, 교수님 직접 인용만 요약, 형식은 새 커밋으로 통일 (끝남) | 4.3절 |
| D4 | 원본 데이터 | 작은 텍스트만 남김, 표본 W10 `L01` 세 색은 사진까지. 공개판에서는 일반 파일 | 4.4절 |
| D5 | 라이선스 | MIT, `Copyright (c) 2026 전석환, 김민수` | 4.5절 |
| D6 | 도구 설치 | git-filter-repo, gitleaks — 저장소 밖에만 | 8절 |
| D7 | 이후 작업 | 비공개에서 작업, 일주일마다 내보내기 | 6절 |
| D8 | 공개 저장소 이름 | `urop-mirobot-vla` | 5절 |
| D9 | 사람 이름 | 그대로 — 담당은 석환, 민수 | 3절 ② |
| D10 | 커밋 작성자 | 전석환·김민수 두 명, 메일은 GitHub noreply. 연락처는 README 맨 아래 (전석환 개인·학교 메일, 김민수는 비움) | 4.5절 |
| D11 | 커밋 메시지 | 세션 링크·세션 ID 는 지우고, Claude 공동 작성자 표시는 남김 | 4.5절 |
| D12 | 공개 README | 맨 위에 한국어 소개 단락, 맨 아래 연락처 | 4.5절 |
| D13 | 검사 결과 처리 | 3절 표 그대로 (사진 내용·GPS 는 보지 않음) | 3절 |
| D14 | 접속 정보 | 코드가 로컬 설정 파일에서 읽게 고친다 | 4.6절 |


<a name="doc-public-release--11-사용자만-하는-것"></a>

### 11. 사용자만 하는 것

- 새 저장소 만들기(비공개로), push, 공개 전환, 김민수 협업자 추가. 한 번 공개되면 누가 받아 갔는지 알 수 없어 되돌릴 수 없다
- 고친 접속 스크립트로 로봇 연결 시험 (D14)
- 토큰·키가 나오면 폐기와 교체
- (선택) GitHub 계정 메일 설정에서 "Keep my email addresses private" 와 "Block command line pushes that expose my email" 켜기 — 앞으로의 커밋에 개인 메일이 안 붙게


<a name="doc-public-release--12-결과-1107"></a>

### 12. 결과 (11/07)


<a name="doc-public-release--검사--다시-쓰기-전-히스토리-public-release"></a>

#### 검사 — 다시 쓰기 전 히스토리 (`public-release`)

| 항목 | 결과 → 처리 |
| --- | --- |
| 토큰·비밀번호·개인 키·SSH 키 | **0** — gitleaks 8.30.1 (커밋 197개, 118 MB) 와 정규식 검사 (파일 버전 24,535개, 커밋 메시지 216개) 모두 |
| 서버 공인 IP | 1종, 파일 버전 6개 → `<SERVER_IP>` |
| 로봇 노트북 LAN IP | 2종, 예시 명령 → `<LAPTOP_IP>` |
| 서버 계정 이름 | 경로 140개 버전, 프롬프트·SSH 대상·예전 Claude 작업 폴더 경로 → `~` / `<USER>` |
| SSH 포트 | 문서·옛 코드의 6가지 표현 → `<SSH_PORT>` |
| 동료 계정 | Windows 경로 3곳, 다른 서버 경로 1곳 → `<USER>` |
| 교수님 직접 인용 | 3개 파일 — 09-21 회신 인용, 9/30 회신 원문, `W4/CHECKLIST.md` 의 인용 7줄 → 우리 말 요약. 회신 파일을 "원문" 이라 부르던 4곳은 "요약" 으로 |
| 커밋 메시지 | 세션 링크 17종 127줄, 자동 저장 커밋의 세션 ID 3개 → 지움 |
| pptx 4종 (히스토리 포함) | 작성자 이름뿐 (D9 그대로). 슬라이드 글에 IP·메일·경로 없음 → 남김 |
| zip | `mirobot-policy-robot.zip` 안에 IP·메일·경로 → 뺌 (D13). W4 사진 zip 은 그림 7장과 md 뿐 → 남김 |
| 외부 코드 | LIBERO 참고 코드는 원래 MIT `LICENSE` 가 같이 있음 → 남김. 9/8 첫 커밋의 `mirobot_control/` 은 출처·라이선스 표시가 없음 → **최종 검토 때 확인** |
| 그대로 둔 것 | 패키지 버전 숫자(IP 모양), `127.0.0.1`, 노트북 기본 계정 이름 `user`, W&B 프로젝트 주소, 서버 이름·일련번호, LAN 대역 표기(`192.168.50.x`) |


<a name="doc-public-release--다시-쓰기--저장소-밖-urop_public_exportwork-첫-실행-커밋-216개-기준"></a>

#### 다시 쓰기 — 저장소 밖 `~/UROP_public_export/work` (첫 실행, 커밋 216개 기준)

| 항목 | 결과 |
| --- | --- |
| 커밋 | 216 그대로 (빈 커밋도 남김), 첫 커밋 날짜 9/8 그대로 |
| 작성자 | 전석환 158, 김민수 58 (모두 noreply). 커미터는 둘과 GitHub (웹 병합 20) |
| 지금 파일 | 23,939 → 2,678. 뺀 것 21,261 — 녹화 사진·영상·npz·HDF5·pkl, gitlink, zip |
| 표본 | `L01` 세 색 672개 — LFS 643개를 일반 파일로 (해시·크기 확인) |
| 크기 | 510 MB, 가장 큰 파일 72 MB (pptx). LFS 없음 (`.gitattributes` 는 LFS 줄뿐이라 모든 버전에서 빠짐) |
| 다시 검사 | 남으면 안 되는 문자열 0, 세션 링크 0, gitleaks 0, 새로 깨진 문서 링크 0 (원래 깨진 5개는 그대로) |
| 같은 결과 | 새 복제본에서 다시 돌려도 같은 해시 (`83a90ca`) |


<a name="doc-public-release--13-최종-검토-1107"></a>

### 13. 최종 검토 (11/07)

사용자가 하나씩 확인해 정했다. 최종 내보내기 결과(해시)는 저장소 밖 진행 기록에 적는다.

| # | 확인한 것 | 결정 (11/07 사용자) |
| --- | --- | --- |
| 1 | 교수님 인용 요약 문장 (3곳) | 표현을 고친다 — 의견·제안 투로, 기준점 같은 결정은 우리가 했다는 것이 드러나게 |
| 1-1 | 교수님 관련 "지시" 표현 | "의견" 으로 바꾼다. 지금 파일은 정정 커밋(10개 파일, 38줄), 옛 버전과 커밋 메시지는 다시 쓰기 규칙. 교수님은 미팅에서 방향만 알려 주셨고, 결정과 그 주의 action plan 은 석환·민수가 했다. 9/10·9/15 에 문서 양식을 만들 때 들어간 낱말이 그 뒤 문서에 퍼졌다 |
| 2 | 9/8 첫 커밋의 `mirobot_control/` | 남긴다 — 연구를 시작할 때 교수님이 참고하라고 주신 코드이고 공개를 허락하셨다. README 에 출처를 적었다 |
| 3 | 그대로 둔 것 | W4 사진 zip, 노트북 기본 계정 이름 `user`, W&B 프로젝트 주소, LAN 대역 표기, Hugging Face 계정 이름은 그대로. pull 전에 남긴 W9 절차서 사본은 새 커밋으로 지웠다 (11/03 커밋에서 다시 꺼낼 수 있다) |
| 4 | README 소개 | 두 줄 고침 — 미팅과 action plan, 출처 |
| — | Windows 연결 시험 (D14) | **성공 (11/09)** — 노트북에 새로 설치하자 설정 파일이 생기고 연결됨, 인자 없이 다시 켜도 설정 파일 값으로 터널 연결, 서버 `--devices` 에서 COM3·D405 확인. 로봇은 움직이지 않음. 예전 실행기가 `-Stop` 을 무시하던 문제는 `[CmdletBinding()]` 로 막음 |
| — | `public-release` 를 비공개 `main` 에 합치기 | **끝 (11/09)** — 병합 커밋 `20b4af6a`, 비공개 저장소에 push, `public-release` 브랜치는 서버·비공개 저장소 모두 지움. 충돌 두 파일은 `public-release` 판 (동료 11/08 커밋과 내용이 같고 D14 부분만 달랐다) |
| — | 공개 | **끝 (11/09)** — `urop-mirobot-vla` 에 공개판 `main` (`8f878ae`, 커밋 227개) push → Public. 밖에서 확인: MIT 인식, 기여자 두 계정 연결, 표본 사진은 일반 파일, 회신은 요약. 김민수 협업자 추가, 규칙 폴더 백업 (사용자) |

---

<a name="doc-training"></a>

## W10 학습 진행 Mirobot 실물 데이터만으로 Cosmos Policy 파인튜닝


> **절차** · 확인 2026-11-06 · 기준 `data/hdf5_w10` (55개 준비 당시 계획), `cosmos-policy@18a2acc`, W9 1차 파인튜닝 실측값([../W9/FINETUNE.md](../W9/README.md#doc-finetune))
> 이번 주 수집한 실물 녹화로 Cosmos Policy 를 학습하고 스텝별·색별로 비교하는 순서. 먼저 정할 것, 데이터, 학습 명령, 결과 비교에서 되는 것과 아직 안 되는 것.

배경: 11/02 미팅 — Mirobot 데이터만으로 먼저 파인튜닝, 정책은 Cosmos 가 아니어도 됨 ([../meetings/2026-11-02.md](../meetings/2026-11-02.md)).
데이터 점검: [DATA_CHECK.md](#doc-data-check). 실행 도구·action 라벨 문제: [POLICY_RUN.md](#doc-policy-run). 1차(혼합) 학습 기록: [../W9/FINETUNE.md](../W9/README.md#doc-finetune).

시연 90개를 쓰는 경로와 실행 절차는 [W10 학습 안내](#doc-training)에 있다. 서버에서 따로 관리한 안내 경로는 `cosmos-policy/W10/TRAINING.md`다.
공용 가중치는 `cosmos-policy/models/`, 주차별 데이터·설정·학습·평가는 `cosmos-policy/W10/`으로 정리했다.
이 문서 아래는 55개 준비 시점의 계획이며, 구조 정리 과정에서 학습은 실행하지 않았다.

이후 수행한 90개·4,000 update 학습은 정상 완료했다. 실제 실행 조건·완료 시각·체크포인트는 [TRAINING_RESULT.md](#doc-training-result)에 기록했다.


<a name="doc-training--0-한눈에--순서"></a>

### 0. 한눈에 — 순서

| # | 할 일 | 상태 (11/05) |
| --- | --- | --- |
| 1 | **정할 것 세 가지** — action 라벨 방식, 평가용으로 뺄 배치, step 수 (1절) | **결정 대기** |
| 2 | 데이터 최신화 — 90개 + 다시 찍은 5개를 받아 `build_real_dataset` → 로더 · `--dryrun` (2절) | 55개까지 끝 |
| 3 | 학습 — GPU 2개, tmux 에서 직접 (3절) | |
| 4 | 결과 비교 — 체크포인트(1000 step 마다)별 · 색별. 오프라인은 지금 된다, **실물 성공률은 실행 루프가 있어야** 한다 (4절) | 오프라인 도구는 GPU 첫 실행 대기 |


<a name="doc-training--1-먼저-정할-것-결정-대기"></a>

### 1. 먼저 정할 것 (결정 대기)

| 항목 | 선택지 | 제안 (임의 판단) | 왜 |
| --- | --- | --- | --- |
| **action 라벨** | 지금 HDF5 그대로(시뮬 Panda 따라가기 라벨) / C: 실물 자세 차이로 다시 만들기 | **C** | 지금 라벨로 학습하면 실물에서 action 16개 묶음을 차례로 실행할 때 끝 목표가 평균 44 mm 어긋난다 ([POLICY_RUN.md](#doc-policy-run) 3절, 후보 A·B·C). C 는 **학습 전에** HDF5 를 다시 만들어야 한다 — `build_real_dataset` 에 라벨 옵션을 더하고(약 30분) 다시 만든다(약 10분, 시뮬 불필요). 정하지 않고 학습하면 지금 라벨로 학습되고, 나중에 C 로 가면 다시 학습한다 |
| **평가용으로 뺄 배치** | 90개 모두 학습 / 배치 2–3개(× 세 색)를 빼서 오프라인 평가에만 | 배치 3개(녹화 9개) 빼기 | 학습에 쓴 녹화로 잰 오프라인 지표는 "학습 데이터를 따라 하는가" 만 보여 준다. 실물 평가는 녹화하지 않은 새 배치로 하면 되지만, 실물 실행 루프가 아직 없어서 당장은 오프라인 지표가 유일한 비교 수단이다 |
| **step 수** | 2000 / 3000 / 4000 (아래 표) | 90개면 **4000** (밤새, 체크포인트 4개) | 1차는 데이터를 약 1.8번 봤다(2000 step). 90개를 2000 step 이면 1.1번뿐이다. 체크포인트가 1000 step 마다라 4000 이면 1000·2000·3000·4000 을 비교할 수 있다 |

step 수와 데이터를 보는 횟수 (1 step = GPU 2개 × batch 1 × 누적 8 = 샘플 16개, step 당 약 5.9 s — W9 실측):

| step | 샘플 | 55개 (17,320칸) | 90개 (약 28,000칸, 추정) | 시간 (GPU 2개, 저장 포함) |
| --- | --- | --- | --- | --- |
| 1000 | 16,000 | 0.9번 | 0.6번 | 약 1시간 40분 |
| 2000 | 32,000 | 1.8번 | 1.1번 | 약 3시간 20분 |
| 3000 | 48,000 | 2.8번 | 1.7번 | 약 5시간 |
| 4000 | 64,000 | 3.7번 | 2.3번 | 약 6시간 40분 |

- 학습률은 처음 1000 step 동안 목표(1e-5)의 1e-6 배에서 1 배로 오른다 (warmup). 1000 step 체크포인트는 warmup 이 막 끝난 상태다
- 1차(혼합) loss: 처음 200 step 평균 2.56 → 1000 step 무렵 0.11 → 마지막 200 step 0.06. loss 는 성능이 아니다


<a name="doc-training--2-데이터-최신화"></a>

### 2. 데이터 최신화

```bash
cd <USER_PATH>/UROP
git pull --ff-only && git lfs pull
cosmos-policy/.venv/bin/python -m tools.build_real_dataset Mirobot_data/W10 --out data/hdf5_w10
# 끝에 찍히는 두 명령(Cosmos 로더 검사, 학습 설정 --dryrun)도 돌린다 — 둘 다 GPU 메모리를 쓰지 않는다
```

- 점검 → 색별 변환 → 허용치 기록(70 ms) → T5·통계 → 구조 검사까지 한 번에. 이미 만든 HDF5 는 확인만 한다 ([DATA_CHECK.md](#doc-data-check) 6절)
- 출력 첫 줄의 `ready` 수와 `제외` 목록을 본다. 제외된 녹화(정렬 기준 미통과 등)는 학습에 안 들어간다
- **평가용 배치를 빼기로 했으면** — 그 배치의 HDF5 를 학습 폴더 **밖**으로 옮긴다 (예: `data/hdf5_w10_heldout/mirobot_real/`). 로더가 `data/hdf5_w10/*/` 아래를 모두 읽으므로 같은 폴더 안 하위 폴더로 옮기면 학습에 들어간다


<a name="doc-training--3-학습--gpu-tmux-에서-직접"></a>

### 3. 학습 — GPU, tmux 에서 직접

GPU 는 서버에서 같이 쓰므로 `nvidia-smi` 로 빈 GPU 두 개를 고른다. 학습은 한 번에 하나만 돌릴 수 있다 (통신 포트 12341 고정).

```bash
tmux new -s w10_train
cd <USER_PATH>/UROP
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export CUDA_VISIBLE_DEVICES=0,1          # 고른 GPU 두 개
CKPT=$(cosmos-policy/.venv/bin/python -c 'from huggingface_hub import hf_hub_download; print(hf_hub_download("nvidia/Cosmos-Policy-LIBERO-Predict2-2B", "Cosmos-Policy-LIBERO-Predict2-2B.pt", local_files_only=True))')
JOB=w10_mirobot90_4000                    # 데이터·step 이 드러나게
cosmos-policy/.venv/bin/python -m docs.W9.d405.train \
  --cosmos-repo cosmos-policy --data-dir data/hdf5_w10 --checkpoint "$CKPT" \
  --gpus 2 --steps 4000 --job-name $JOB --run \
  2>&1 | tee outputs/cosmos_policy/w9_mirobot/$JOB.log
```

- `--gpus` 는 `CUDA_VISIBLE_DEVICES` 의 GPU 개수와 같아야 한다. GPU 4개는 2개보다 느렸다 (W9 실측 초당 2.0 vs 2.7 샘플)
- `HF_HUB_OFFLINE=1` 필수 — 설정을 읽을 때 다른 체크포인트도 찾는데 캐시에 있어 받지 않는다
- 체크포인트: `outputs/cosmos_policy/w9_mirobot/$JOB/checkpoints/iter_000001000` … (1000 step 마다, 한 번에 약 11 GB, 저장 약 1.5분)
- loss 보기 (5 step 마다 한 배치 값이라 들쭉날쭉 — 수백 step 추세를 본다):

```bash
grep -a -o -E "[0-9]+ : iter_speed [0-9.]+ seconds per iteration \| Loss: [0-9.]+" outputs/cosmos_policy/w9_mirobot/$JOB.log | tail
```


<a name="doc-training--4-결과-비교--스텝별--색별"></a>

### 4. 결과 비교 — 스텝별 · 색별

"스텝별" 은 체크포인트(1000·2000·… step)별로 본다는 뜻으로 읽었다 (해석).


<a name="doc-training--4-1-오프라인--지금-할-수-있다"></a>

#### 4-1. 오프라인 — 지금 할 수 있다

녹화 HDF5 의 관측을 정책에 넣어 예측 action 을 라벨과 비교한다. 로봇이 필요 없다. 도구는 [POLICY_RUN.md](#doc-policy-run) 4절 `tools/eval_offline.py`.

```bash
# 체크포인트마다: 합치기(CPU, 몇 초) → 평가(GPU 하나, tmux)
cosmos-policy/.venv/bin/python -m tools.eval_offline --ckpt outputs/cosmos_policy/w9_mirobot/$JOB/checkpoints/iter_000001000 --convert-only
CUDA_VISIBLE_DEVICES=2 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 cosmos-policy/.venv/bin/python -m tools.eval_offline \
  --ckpt outputs/cosmos_policy/w9_mirobot/$JOB/checkpoints/iter_000001000 \
  --hdf5 "data/hdf5_w10_heldout/mirobot_real/*.hdf5" --every 16 \
  2>&1 | tee outputs/cosmos_policy/w9_mirobot/${JOB}_eval_1000.log
```

- 결과 `docs/W10/data/eval_offline_<job>_<iter>.json` — 녹화별 값과 **지시문(색)별 요약**(`by_instruction`)
- 지표: 칸마다 위치 차(mm), 묶음 끝 차(16칸 합, mm), 집게 부호 일치율, 정책 한 번 추론 시간. **"모두 0" 기준선보다 작아야** 의미가 있다
- 뺀 배치가 없으면 `--hdf5` 를 학습 데이터로 준다 — 이때는 "학습 데이터를 따라 하는가" 만 본다
- 녹화 하나에 16칸마다 한 번 묻으면 약 20번이다. 추론 시간이 아직 잰 적이 없어 전체 시간은 첫 실행에서 정한다. **`eval_offline` 은 GPU 로 한 번도 돌려 보지 않았다** — 먼저 1차 체크포인트로 한 번 돌려 확인한다 (POLICY_RUN 4절 명령)


<a name="doc-training--4-2-실물-성공률--실행-루프가-있어야-한다"></a>

#### 4-2. 실물 성공률 — 실행 루프가 있어야 한다

색별 실물 성공률(집어 들었나)과 언어 준수율(지시한 색 쪽으로 손을 뻗었나 — 계획서 최소 목표 60%, 무작위 33%)은 정책을 실물에서 돌려야 잴 수 있다.
그 도구(카메라·로봇 상태 → 정책 → Mirobot 명령)는 아직 없다 — 관측·명령 계산은 녹화로 확인해 뒀고([POLICY_RUN.md](#doc-policy-run) 2절), 남은 것은 루프와 action 라벨 방식(1절)이다.

- 평가 배치는 **녹화에 쓰지 않은 새 배치**로 한다 ([../../Mirobot_data/README.md](../../Mirobot_data/README.md) 폴더 규칙)
- 색마다 같은 횟수, 같은 배치에서 세 색을 모두 시킨다 (녹화와 같은 방식)


<a name="doc-training--5-결과-정리-양식"></a>

### 5. 결과 정리 양식

| job | 데이터 (학습 / 뺀 배치) | 라벨 | step | 색 | 칸 위치 차 mm (0 기준) | 묶음 끝 차 mm (0 기준) | 집게 일치 | 추론 s | 실물 성공 | 언어 준수 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| | | | 1000 | red | | | | | | |
| | | | 1000 | green | | | | | | |
| | | | 1000 | blue | | | | | | |

---

<a name="doc-training-result"></a>

## W10 Cosmos Policy 파인튜닝 완료 기록


> **기록** · 확인 2026-11-06 · 기준 `w10_mirobot_l01_l30_follow_4000` 학습 로그·저장 체크포인트
> Mirobot 실물 demonstration 90개로 수행한 Cosmos Policy 파인튜닝의 완료 근거, 학습 조건, 산출물과 평가 범위.


<a name="doc-training-result--1-완료-결과"></a>

### 1. 완료 결과

**4,000 optimizer update를 모두 수행하고 마지막 체크포인트를 저장한 뒤 정상 종료했다.** 완료 시각은 **2026-11-05 20:36:58 (한국 시간)**이다. 11/06에 종료 로그, 저장 파일, 마지막 체크포인트 포인터와 학습 프로세스 종료를 확인했다.

| 항목 | 확인 결과 |
| --- | --- |
| 완료 update | 4,000 / 4,000 |
| 훈련 시작 로그 | 2026-11-05 13:58:39 KST |
| 완료 로그 | 2026-11-05 20:36:58 KST |
| 위 두 로그 사이 시간 | 6시간 38분 19초, 중간·최종 체크포인트 저장 포함 |
| 마지막 로그의 배치 loss | `0.0549` |
| 마지막 체크포인트 | `iter_000004000` |
| 정상 종료 메시지 | `Done with training.` |
| 검사한 실패 메시지 | Python traceback, CUDA out of memory, ChildFailedError 없음 |
| 프로세스·GPU | 해당 학습 프로세스 종료, GPU 메모리 반환 확인 |

위 완료 판정은 학습 실행과 저장의 완료를 뜻한다. 오프라인 예측 성능이나 실제 로봇의 집기 성공률은 아직 측정하지 않았다.


<a name="doc-training-result--2-학습-조건"></a>

### 2. 학습 조건

| 항목 | 실제 실행 설정 |
| --- | --- |
| job 이름 | `w10_mirobot_l01_l30_follow_4000` |
| 초기 가중치 | `Cosmos-Policy-LIBERO-Predict2-2B.pt` |
| 학습 데이터 | L01–L30 × 빨강·초록·파랑, 에피소드 90개, 27,820 timestep |
| 지시문 | `pick up the blue/green/red block on the table`의 세 문장 |
| 입력 | 손목 RGB + proprio + 지시문 T5 임베딩 |
| action 라벨 | 기존 `follow` 방식, 시뮬 Panda 기준 OSC_POSE |
| 학습 범위 | 정책 네트워크 전체를 학습(`use_lora: false`). 학습한 파라미터 1,956,413,440개(로그의 `total num parameters`, `requires_grad` 인 것만 셈) |
| 고정한 부분 | 영상 압축기 Wan2.1 VAE(원래 가중치 그대로), 지시문 T5(임베딩을 미리 계산해 사용) |
| GPU | RTX 4090 2개, 물리 장치 2·3번 |
| batch size / GPU | 1 |
| gradient accumulation | 8 |
| 유효 batch size | optimizer update당 16개 샘플 |
| 학습률 / update 수 | `1e-5` / 4,000 |
| 저장 간격 | 1,000 update |
| 관측 설정 | `wrist_only`, `state_t=7`, 조건 프레임 3, `chunk_duration=25` |

초기 LIBERO 가중치를 읽을 때 `missing_keys=[]`, `unexpected_keys=[]`, `incorrect_shapes=[]`를 확인했다. 이번 실행은 해당 가중치에서 새 optimizer 상태로 파인튜닝한 것이며, 이전 학습 상태를 이어 받은 실행은 아니다.

원본 실행 설정은 아래 `config.yaml`, 데이터 및 명령의 설명은 [학습 안내](#doc-training)와 [실험 계획](#doc-mirobot-experiment)을 참고한다.


<a name="doc-training-result--3-저장-위치와-체크포인트"></a>

### 3. 저장 위치와 체크포인트

서버 저장소 루트는 `<USER_PATH>/UROP`다. 아래 경로는 이 루트를 기준으로 한다.

```text
cosmos-policy/W10/datasets/real/mirobot_l01_l30/processed/
cosmos-policy/W10/runs/real/cosmos_policy/w9_mirobot/
├── w10_mirobot_l01_l30_follow_4000.log
└── w10_mirobot_l01_l30_follow_4000/
    ├── config.yaml
    └── checkpoints/
        ├── latest_checkpoint.txt
        ├── iter_000001000/
        ├── iter_000002000/
        ├── iter_000003000/
        └── iter_000004000/
```

| update | 저장 완료 시각, 2026-11-05 KST | 디렉터리 전체 크기 |
| --- | --- | --- |
| 1,000 | 15:38:07 | 약 10.94 GiB |
| 2,000 | 17:21:33 | 약 10.94 GiB |
| 3,000 | 18:59:04 | 약 10.94 GiB |
| 4,000 | 20:36:58 | 약 10.94 GiB |

네 체크포인트 각각에 `model/`, `optim/`, `scheduler/`, `trainer/`의 DCP 파일과 메타데이터가 있다. `latest_checkpoint.txt`의 내용은 `iter_000004000`이다. 최종 `model/`의 두 가중치 조각과 메타데이터도 확인했다. 이 확인은 저장 성공 로그와 파일 존재 검사이며, 추론 모델로 실제 로딩하는 검사는 별도다.

학습 산출물과 원본 로그는 서버에 보관한다. `cosmos-policy/` 아래의 체크포인트·대용량 데이터는 프로젝트 Git에 포함하지 않는다.


<a name="doc-training-result--4-완료-근거와-loss-해석"></a>

### 4. 완료 근거와 loss 해석

원본 로그의 종료 구간은 다음과 같다. 저장 경로는 가독성을 위해 끝부분만 표시했다.

```text
Saving last checkpoint file iter_000004000
[11-05 20:36:58] Saved checkpoint to .../checkpoints/iter_000004000
[11-05 20:36:58] 4000 : iter_speed 25.34 seconds per iteration | Loss: 0.0549
[11-05 20:36:58] Done with training.
```

마지막 배치 loss `0.0549`는 전체 데이터의 평균이나 검증 loss가 아니다. 3,805–4,000 update에서 5 update마다 기록된 배치 loss 40개를 산술평균하면 **0.0992**다. 이 값 역시 로그에 남은 배치 값의 요약이며, 별도로 수행한 평가 결과는 아니다.

일반 학습 구간의 로그 속도는 대략 5.8초/update였다. 마지막 `25.34초/update`에는 체크포인트 저장 시간이 포함되어 있으므로 일반 학습 속도로 해석하지 않는다. 학습 loss만으로 일반화 성능이나 실물 집기 성공을 판정하지 않는다.


<a name="doc-training-result--5-다음-평가"></a>

### 5. 다음 평가

2026-11-06 후속: 최종 가중치 통합·687개 키의 엄격 로드·실제 GPU 추론과 `follow` 실행 루프를 확인했다.
실물 연결은 [DEPLOY_MIROBOT.md](#doc-deploy-mirobot)의 순서대로 진행한다. 실제 집기 평가는 아직 수행하지 않았다.

1. 저장된 체크포인트를 추론용 `model_consolidated.pt`로 합치고 GPU에서 실제 로딩을 검증한다.
2. 동일한 HDF5·정규화 통계·T5 임베딩으로 예측 action과 추론 시간을 평가한다.
3. 현재 `follow` 라벨 규약에 맞는 동작 번역과 실물 실행 루프를 구현·검증한다.
4. 학습 배치와 다른 배치에서 언어 준수율과 지시 색 집기 성공률을 측정한다.

평가 명령과 판정·기록 양식은 [실험 계획 3–6절](#doc-mirobot-experiment--3-%EC%8B%A4%ED%97%98-%EB%B0%A9%EB%B2%95)에 있다. 학습 데이터 90개를 모두 사용했으므로 같은 HDF5의 오프라인 평가는 학습 데이터 재현 정도로 보고한다. 실물 실행 루프와 실물 성공률은 이번 학습 완료 확인에 포함되지 않는다.
