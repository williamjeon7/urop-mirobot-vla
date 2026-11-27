# 외부 저장소 (vendored)

> **절차** · 확인 2026-09-09 · 기준 `cosmos-policy@18a2acc`, `RosForMirobot@8a60a4c`
> `.gitignore` 로 빠져 있어 clone 에 따라오지 않는 외부 저장소를 받는 법.

아래 두 저장소는 **버전관리에서 제외**되어 있다 (`.gitignore`). 각자 자체 `.git` 을
가진 외부 클론이라 그대로 커밋하면 URL 도 없는 깨진 gitlink 가 된다.

**즉 `mirobot-vla` 를 clone 해도 이 폴더들은 따라오지 않는다.** 필요하면 아래 절차로
직접 받는다. 위치는 **repo 최상위**다 (서버면 `~/UROP`, 노트북이면 `C:\mirobot-vla`).

## cosmos-policy

NVIDIA VLA 정책 학습 코드.

2026-11-05 이 서버에서는 문서를 `cosmos-policy/docs/upstream/`, 공용 가중치를
`cosmos-policy/models/`, 주차별 작업을 `cosmos-policy/W10/`으로 정리했다.
아래 clone 명령은 원래 업스트림 구조를 받는다. 서버의 현재 구조와 학습 안내는 로컬
`cosmos-policy/README.md`, `cosmos-policy/W10/TRAINING.md`를 본다.

```bash
git clone https://github.com/NVlabs/cosmos-policy.git
git -C cosmos-policy checkout 18a2acc
```

### 받아지는 크기는 약 20MB 다

`cosmos-policy` 하면 13GB 를 떠올리기 쉬운데, 그건 **서버에서 uv 로 만든 `.venv`** 이고
clone 에는 포함되지 않는다.

| | 크기 | clone 에 포함 |
|---|---|---|
| 소스 | 17MB | ✅ |
| `.git` | 3MB | ✅ |
| `.venv` | 13GB | ❌ 각 환경에서 직접 생성 |
| 모델 가중치 | 24GB | ❌ HF 캐시. `docs/MODELS.md` 참조 |

### 개인 노트북에서도 받을 만하다

코드를 **읽는** 목적이라면 노트북에 받아도 부담이 없고, 모델도 필요 없다.
LIBERO 쪽에는 설치 없이 바로 열리는 자료가 들어 있다:

| 파일 | 크기 | 내용 |
|---|---|---|
| `.../libero/sample_libero_10_observation.pkl` | 384KB | 관측 1개 통째로 — `primary_image` (256,256,3) uint8, `wrist_image` (256,256,3), `proprio` (9,) |
| `.../libero/libero_*_metainfo.json` | 5.2MB | 태스크별 demo 목록, 성공/실패 라벨, `initial_state` |

`pickle` + `numpy` + `json` 만 있으면 되고 LIBERO 나 mujoco 설치도 필요 없다.

시뮬레이션을 **실행**까지 하려면 그때 `libero_requirements.txt` (robosuite 1.4.1,
mujoco 3.3.2, bddl 등) 가 필요하다. 리눅스 기준으로 만들어진 스택이라 윈도우에서는
마찰이 있을 수 있으니, 실행은 서버에서 하는 편이 빠르다.

환경 구성은 해당 repo 의 `SETUP.md` 참조 (uv 로 `.venv` 생성, Python 3.10).
검증 시점(2026-09-08) 기준 로컬 수정 0개.

이 코드가 쓰는 **모델 가중치는 또 별개**다. `docs/MODELS.md` 참조.

### 서버에서 고친 곳 (2026-11-26)

OASYS 의 `cosmos-policy` 에서 `cosmos_policy/_src/imaginaire/utils/checkpoint_db.py` 의 `get_checkpoint_by_hf` 한 곳을 고쳤다.

실험 설정(`cosmos_policy/config/experiment/cosmos_policy_experiment_configs.py` 148, 404줄)은 불러올 때 Predict2 기본 가중치 `model-480p-16fps.pt` 와 ALOHA 가중치를 Hugging Face 캐시에서 찾는다. 우리 학습과 추론은 이 자리를 자기 `.pt` 로 바꾸므로 두 파일을 읽지 않는다. 그런데 오프라인(`HF_HUB_OFFLINE=1`)에서 캐시에 없으면 찾는 단계에서 `LocalEntryNotFoundError` 로 멈췄다. 서버는 11/25 정리 때 두 파일(각 3.91 GB)을 지웠고, [TUTORIAL.md](TUTORIAL.md) 2절도 LIBERO 가중치와 `tokenizer.pth` 만 받는다.

고친 뒤에는 오프라인이고 캐시에 없으면 경고를 남기고 `hf://` 주소를 그대로 돌려준다. 온라인이면 원래대로 받는다. 파일을 실제로 읽는 실행은 읽는 시점에 그 주소와 함께 실패한다. 이 폴더는 우리 저장소가 추적하지 않아서, 새로 clone 하면 이 수정이 없다. 바꾼 내용은 `git -C cosmos-policy diff cosmos_policy/_src/imaginaire/utils/checkpoint_db.py` 로 본다.

> **주의** — `server/replay_with_mujoco.py` 는 `cosmos_policy.experiments.robot.mirobot`
> 을 import 하지만 이 모듈은 **업스트림에 없다** (`experiments/robot/` 에는 `aloha`,
> `libero`, `robocasa` 뿐). 재배치 전 이 파일들이 참조하던 `cosmos-policy_tj/` 경로도
> 존재하지 않는다. 즉 이 스크립트를 살리려면 위 clone 만으로는 부족하고 Mirobot 용
> 포크 코드가 따로 필요하다. `docs/SETUP_LINUX.md` 참고.
>
> 재배치 때 이 파일의 `sys.path.insert` 는 제거했다. `cosmos_policy` 는 설치된 패키지로
> 가져온다.

## RosForMirobot-master

WLKATA 공식 ROS 패키지 (URDF, MoveIt, Gazebo). 참고용이며 실행 경로에는 들어가지 않는다.

```bash
git clone https://github.com/wlkata/RosForMirobot-master.git
git -C RosForMirobot-master checkout 8a60a4c
```

검증 시점 기준 로컬 수정 0개.
