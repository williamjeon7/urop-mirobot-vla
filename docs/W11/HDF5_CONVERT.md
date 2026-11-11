# W11 녹화 90개 → Cosmos 학습 데이터(HDF5), 손목 + 외부 두 카메라

> **절차** · 확인 2026-11-11 · 기준 이 문서가 들어간 커밋 이후 코드 (`--views two_view`)
> 노트북에서 OASYS 로 보낸 W11 녹화 T1–T30 × 세 색(90개)을 손목 + 외부 두 카메라 Cosmos Policy 학습 데이터로 바꾸는 순서. 모든 명령은 OASYS `~/UROP` 에서 실행한다. 로봇·GPU 는 2-6 dryrun 말고는 쓰지 않는다.

이번 주(수정한 1주차) 학습은 **W11 의 90개 모두, 두 카메라**로 한다 ([../meetings/2026-11-09.md](../meetings/2026-11-09.md) 수정한 3주 계획). W10 의 90개는 섞지 않는다.

## 1. 무엇을 만드나

| 항목 | 내용 |
| --- | --- |
| 입력 | `Mirobot_data/W11/T1_red` … `T30_blue` (90개). 노트북에서 성공 판정(`real_success: true`)과 정렬(`aligned.npz`, 70 ms, 두 카메라)을 마친 녹화 ([../../Mirobot_data/W11/multicamera_dataset.md](../../Mirobot_data/W11/multicamera_dataset.md) "판정·정렬 — T1–T30") |
| 출력 | `cosmos-policy/W11/datasets/real/mirobot_t01_t30/processed/` |
| HDF5 하나 | 녹화 하나. 0.05초 칸마다 아래 값 |
| `obs/agentview_rgb` (칸, 256, 256, 3) | **외부** D405 — 색 보정 → ROI 400 (x 140–540, y 40–440) 자르기 → 256×256 ([EXTERNAL_CROP.md](EXTERNAL_CROP.md)) |
| `obs/eye_in_hand_rgb` (칸, 256, 256, 3) | **손목** D405 — 색 보정 → 가운데 480×480 → 256×256 (W10 과 같음) |
| `robot_states` (칸, 9), `actions` (칸, 7) | 로봇 자세·그리퍼, action 라벨은 W10 과 같은 `follow` 방식 (시뮬 Panda 가 실물 자세를 따라가며 받은 명령, 이 계산 때문에 녹화당 시간이 든다) |
| 그 밖 | `frame_indices`·`external_frame_indices`(칸마다 쓴 손목·외부 PNG 번호), `frame_error_s`·`external_frame_error_s`, 속성 `observation_mode: two_view`, `external_roi_xyxy: [140, 40, 540, 440]`, 원본 PNG 해시 |
| 지시문 · 통계 | 세 문장(`pick up the red/green/blue block on the table`)의 T5 임베딩, 공식 LIBERO 정규화 통계 — W10 과 같은 파일을 복사 |

- 학습 스크립트(`docs/W9/d405/train.py`)는 HDF5 속성을 보고 **두 카메라 모드(`two_view`)를 저절로 고른다** — `state_t 9`, 조건 프레임 4, `chunk_duration 33` (LIBERO 원래 두 카메라 설정). W10 손목 전용은 7·3·25 였다.
- 한 데이터 폴더에 손목 전용과 두 카메라 HDF5 를 섞으면 학습 스크립트가 멈춘다.
- **batch·update 수·학습률은 학습 명령 옵션이라 HDF5 와 상관없다.** 바꿔서 여러 번 학습해도 이 HDF5 를 그대로 쓴다. 다시 만들어야 하는 것은 카메라·자르기·action 라벨·쓰는 구간·녹화가 바뀔 때다.

## 2. 순서

### 2-1. 서버 코드 갱신 (한 번)

```bash
git pull --ff-only
```

두 카메라 변환(`--views two_view`)은 이 문서가 들어간 커밋부터 있다. 카메라별 폴더(`wrist_camera/`, `external_camera/`)를 읽는 것은 노트북 커밋 `65c024d8`(11/10)부터다. W11 녹화는 git 에 없으므로 `git lfs pull` 은 필요 없다.

### 2-2. 다 받았는지 확인

노트북 전송(`tools/send_to_oasys.py`)이 90개 모두 `sent and verified` 를 출력했는지 먼저 본다. 전송 도구는 서버에 "다 받았다"는 표시를 남기지 않고, 폴더 안 파일을 이름순으로 보내 `layout.json`·`metadata.json` 이 `wrist_camera/` 보다 먼저 도착한다. 그래서 서버에서도 두 카메라 사진 수까지 확인한다.

```bash
for n in $(seq 1 30); do for c in red green blue; do d=Mirobot_data/W11/T${n}_$c; ok=no
  if [ -f $d/layout.json ] && [ -f $d/metadata.json ] && [ -f $d/aligned.npz ] && \
     [ "$(wc -l < $d/wrist_camera/frames.jsonl)" = "$(ls $d/wrist_camera/rgb | wc -l)" ] && \
     [ "$(wc -l < $d/external_camera/frames.jsonl)" = "$(ls $d/external_camera/rgb | wc -l)" ]; then ok=yes; fi
  [ $ok = no ] && echo "아직: T${n}_$c"; done; done 2>/dev/null; echo 확인 끝
```

`아직:` 줄이 하나도 없이 `확인 끝` 만 나오면 90개 모두 받은 것이다.

### 2-3. 점검 (변환 안 함, 표만)

```bash
cosmos-policy/.venv/bin/python -m tools.inventory_recordings Mirobot_data/W11 --report docs/W11/data/inventory_W11.json
```

- 녹화마다 `ready` 인지 출력한다. 조건: 정렬 파일이 있고 입력 해시가 원본과 같음, 70 ms 안, 로봇 기록 간격 150 ms 안, 폴더 색 = `metadata` 색 = `layout.json` 색, `real_success` 가 `true`
- 마지막 줄에서 **`"ready": 90`, `"ready_by_color": {"red": 30, "green": 30, "blue": 30}`** 인지 본다
- `L31_*` 은 판정·정렬하지 않아 ready 가 아니다 — 저절로 빠진다(학습 대상 아님)
- 표의 `오차`는 **손목 카메라**만 본다. 외부 카메라 오차는 변환기가 HDF5 에 적기만 하고 막지 않으므로 따로 본다:

```bash
python3 -c "
import json, glob
r = sorted((json.load(open(p))['external_max_frame_error_ms'], p.split('/')[2]) for p in glob.glob('Mirobot_data/W11/T*_*/alignment_report.json'))
print(len(r), '개, 외부 최대 오차', round(r[-1][0], 1), 'ms', r[-1][1], '| 70 ms 넘음:', [n for e, n in r if e > 70])"
```

`70 ms 넘음: []` 이어야 한다. 넘는 녹화가 있으면 그 녹화를 빼고 변환할지 정한다.

### 2-4. 변환 (두 카메라)

```bash
cosmos-policy/.venv/bin/python -m tools.build_real_dataset Mirobot_data/W11 --views two_view \
  --out cosmos-policy/W11/datasets/real/mirobot_t01_t30/processed
```

- **`--views two_view` 를 빼면 손목 전용 HDF5 가 나온다.** 같은 출력 폴더에 이미 다른 방식으로 만든 파일이 있으면 그 녹화는 `failed` (`Existing output differs …`)로 멈춘다 — 섞이지 않게 막는 것이다
- ready 녹화만 변환한다(6개씩 동시에, CPU 만). 90개 9분 39초, 출력 8.0 GB (11/11)
- `robosuite WARNING ... private macro file` 은 무시해도 된다
- 끝에 `HDF5: {'created': 90}` 와 `구조·T5 검사 통과: 90개, …칸, 지시문 3개` 가 나와야 한다. 녹화마다 결과는 `processed/build_summary.json` (`"views": "two_view"`)
- 다시 돌리면 입력이 같은 HDF5 는 확인만 한다(`existing`, 15개 4.6초). 녹화를 다시 보냈다면(`--overwrite`) 입력이 달라져 그 녹화는 `failed` 로 멈춘다 — 그 HDF5 를 지우고 다시 돌린다
- ready 가 아닌데 출력 폴더에 남은 HDF5 가 있으면 경고한다 — 학습에 들어가므로 직접 지운다

### 2-5. 학습 로더 검사 (GPU 안 씀, 약 1분)

변환이 끝나면 찍어 주는 첫 번째 명령이다.

```bash
P=cosmos-policy/W11/datasets/real/mirobot_t01_t30/processed
CUDA_VISIBLE_DEVICES='' HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 cosmos-policy/.venv/bin/python -m tools.check_cosmos_dataset \
  --data-dir $P --statistics $P/dataset_statistics.json --t5 $P/t5_embeddings.pkl --report $P/loader_validation.json
```

`loader_validation.json` 에서 `"status": "passed"`, `"training_ready": true`, **`"observation_mode": "two_view"`**, `"batch_video_shape": [2, 3, 33, 224, 224]` 이면 학습에 넣을 수 있다. 실제 Cosmos 학습 로더(`LIBERODataset`)를 학습과 같은 인자로 만들어 샘플을 뽑아 보는 검사다.

### 2-6. 학습 설정 확인 (GPU — 사용자가 tmux 에서)

변환이 찍어 주는 두 번째 명령이다. 설정만 풀어 보고 학습은 하지 않는다. flash-attn 확인 때문에 GPU 가 보여야 한다.

```bash
CKPT=$(cosmos-policy/.venv/bin/python -c 'from huggingface_hub import hf_hub_download; print(hf_hub_download("nvidia/Cosmos-Policy-LIBERO-Predict2-2B", "Cosmos-Policy-LIBERO-Predict2-2B.pt", local_files_only=True))')
CUDA_VISIBLE_DEVICES=<빈 GPU 두 개, 예: 0,1> HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 cosmos-policy/.venv/bin/python -m docs.W9.d405.train \
  --cosmos-repo cosmos-policy --data-dir $P --checkpoint "$CKPT" --gpus 2 --batch-size 1 --accum 8 --steps 3000 \
  --job-name w11_mirobot_t01_t30_two_view_3000 --dryrun
```

- 유효 batch 16 = `--gpus 2` × `--batch-size 1` × `--accum 8` (W10 과 같음), 3,000 update (수정한 1주차 계획)
- 출력에 `Observation mode: two_view` 가 나와야 한다
- 두 카메라는 칸마다 영상 프레임이 늘어(25 → 33) GPU 메모리를 더 쓴다. 학습(`--dryrun` 대신 `--run`) 첫 몇 update 에서 메모리가 넘치지 않는지 본다 — 아직 확인하지 않았다
- `CKPT` 는 W10 과 같은 초기 가중치로, 이미 받아 둔 캐시에서만 찾는다(`local_files_only=True`, 새로 받지 않음)
- 학습 자체는 `--dryrun` 을 `--run` 으로 바꿔 tmux 에서 돌린다. 로그 남기기·체크포인트 위치·loss 보기는 [../W10/TRAINING.md](../W10/TRAINING.md) 3절과 같다 — `--data-dir $P`, `--steps 3000`, `--batch-size 1 --accum 8`, `--job-name w11_mirobot_t01_t30_two_view_3000` 만 바꾼다

## 3. 받는 중에 먼저 변환해 보기 (선택)

전송이 2시간 걸리므로 받은 것부터 바꿔 볼 수 있다. 받는 중인 폴더가 섞이지 않게, 2-2 확인을 통과한 녹화만 링크로 모은 폴더를 입력으로 쓴다.

```bash
STAGE=data/w11_stage; mkdir -p $STAGE
for d in Mirobot_data/W11/T*_*; do
  if [ -f $d/layout.json ] && [ -f $d/metadata.json ] && [ -f $d/aligned.npz ] && \
     [ "$(wc -l < $d/wrist_camera/frames.jsonl)" = "$(ls $d/wrist_camera/rgb | wc -l)" ] && \
     [ "$(wc -l < $d/external_camera/frames.jsonl)" = "$(ls $d/external_camera/rgb | wc -l)" ]; then
    ln -sfn $PWD/$d $STAGE/$(basename $d); fi; done 2>/dev/null
ls $STAGE | wc -l
cosmos-policy/.venv/bin/python -m tools.build_real_dataset $STAGE --views two_view \
  --out cosmos-policy/W11/datasets/real/mirobot_t01_t30/processed
```

다 받은 뒤 2-3·2-4 를 `Mirobot_data/W11` 로 다시 돌리면 이미 만든 것은 확인만 하고 나머지를 만든다. 링크 폴더(`data/w11_stage`)는 그 뒤 지워도 된다.

11/11 에는 전송이 끝난 뒤 2-2 부터 바로 해서 이 방법은 쓰지 않았다.

## 4. 11/11 결과

### 전체 90개 (실제 학습 데이터)

`cosmos-policy/W11/datasets/real/mirobot_t01_t30/processed/` 에 만들었다.

| 단계 | 결과 |
| --- | --- |
| 2-2 다 받았는지 | 90개 모두 두 카메라 사진 수 = 프레임 목록 수, 빈 파일 없음. 녹화마다 처음·끝·40장 간격 사진을 열어 봄 — 모두 640×480. 총 17 GB, 파일 40,140개 |
| 2-3 점검 | ready 90/90 (빨강·초록·파랑 30씩), 25,511칸, 카메라 약 15.07 fps. 손목 최대 오차 47.6 ms(T9_blue), 외부 최대 47.2 ms(T11_blue) — 모두 70 ms 안. 표: [data/inventory_W11.json](data/inventory_W11.json) |
| 2-4 변환 | `created: 90`, 구조·T5 검사 통과(25,511칸, 지시문 3개), 9분 39초, 8.0 GB. HDF5 90개 모두 `two_view`, ROI `[140, 40, 540, 440]`, 외부·손목 영상이 서로 다름(복사 아님) |
| action 라벨 | 시뮬 Panda 가 실물 자세를 따라간 오차 평균 3.41 mm, 최대 6.19 mm (W10: 3.14 · 6.69 mm) |
| 2-5 로더 | `status: passed`, `training_ready: true`, `observation_mode: two_view`, 샘플 181개, 배치 영상 (2, 3, 33, 224, 224), action (2, 16, 7), 1분 7초 |
| 2-6 dryrun | 아직 — GPU 라 사용자가 실행 |

### T1–T5 15개 시험 (변환기를 고칠 때)

다 받은 T1–T5 15개로 2-3 → 2-5 를 시험했다 (출력은 임시 폴더, 시험 뒤 지움).

| 단계 | 결과 |
| --- | --- |
| 2-3 점검 | ready 15/15, 색마다 5, 4,294칸, 카메라 15.06–15.08 fps, 최대 프레임 오차 26.6–44.7 ms |
| 2-4 변환 (`two_view`) | `created: 15`, 구조·T5 검사 통과, 88초. 다시 돌리면 `existing: 15`, 4.6초 |
| 2-5 로더 | `status: passed`, `training_ready: true`, `observation_mode: two_view`, 배치 영상 (2, 3, 33, 224, 224), action (2, 16, 7) |
| HDF5 내용 | 예: `T3_green` 336칸, `external_roi_xyxy [140, 40, 540, 440]`, 외부 프레임 최대 오차 31.5 ms. 두 사진을 눈으로 확인 — 위: 외부 ROI, 아래: 손목 |
| ROI 안에 있는지 | 마지막 2초의 들린 블록이 ROI 가장자리에서 83 px 이상 안쪽 (찾은 11개). 초록 4개는 그리퍼에 가려 색으로 못 찾음 — T3_green 그림으로 어림하면 블록은 오른쪽 끝에서 약 70 px, 그리퍼 몸체는 오른쪽 가장자리 약 10 px 까지 간다 |
| 테스트 | `docs/W9/d405/test_export_two_view.py` 4개 통과 (ROI 계산, 크기 검사, 실제 T1_blue 두 카메라·다시 돌리기, 손목 전용 유지) |

![HDF5 두 카메라 예](data/hdf5_two_view_sample.png)

`T3_green` HDF5 의 시작·중간·끝 칸. 위 `agentview_rgb`(외부 ROI 400), 아래 `eye_in_hand_rgb`(손목).

## 5. 바꾼 코드 (11/11)

| 파일 | 바꾼 것 |
| --- | --- |
| `docs/W9/d405/export_real_hdf5.py` | `views='two_view'`: `agentview_rgb` = 외부 ROI 400(`EXTERNAL_ROI`, `external_image()`), 외부 PNG 번호·오차·ROI·외부 카메라 시리얼 저장. 기본(`wrist_only`)은 예전과 같음 |
| 〃 | **고친 버그**: 카메라 두 대 녹화를 다시 돌릴 때 원본 PNG 를 `T1_red/rgb/…` 에서 찾아 멈췄다(실제는 `wrist_camera/rgb/…`). 해시 기록을 녹화 폴더 기준 경로로 바꿨다 — W10 녹화는 경로가 같아 영향 없음 |
| `tools/build_real_dataset.py` | `--views {wrist_only,two_view}` (기본 `wrist_only`), 요약에 `views`. 끝에 찍는 학습 명령이 GPU 하나(`CUDA_VISIBLE_DEVICES=3`)에 `--gpus 2` 로 맞지 않던 것을 `<빈 GPU 두 개>`·`--batch-size 1 --accum 8` 로 고침 |
| `docs/W9/d405/test_export_two_view.py` | 새 테스트 4개 |

## 6. 정한 것

| 항목 | 정한 것 | 누가·언제 |
| --- | --- | --- |
| 학습 데이터 | W11 T1–T30 90개만, **90개 모두 학습**(검증용으로 나누지 않음. 계획의 "(60/30)"은 이 나눔이 아님) | 사용자, 11/11 |
| batch | 유효 batch 16 = GPU 2개 × GPU당 1개 × 8번 모음 (W10 과 같음) | 사용자, 11/11 |
| 카메라 | 손목 + 외부 두 카메라, 외부는 ROI 400 ([EXTERNAL_CROP.md](EXTERNAL_CROP.md)) | 사용자, 11/11 |
| 출력 폴더 | `cosmos-policy/W11/datasets/real/mirobot_t01_t30/processed` — W10 학습 데이터(`cosmos-policy/W10/datasets/real/mirobot_l01_l30/processed`)와 같은 구조 | Claude 임의 판단, 11/11. 노트북 문서(`multicamera_dataset.md`)에는 `data/hdf5_w11` 로 적혀 있다 — 하나로 맞춰야 한다 |
| `--views` 기본값 | `wrist_only` 그대로 (W10 다시 만들기가 바뀌지 않게). W11 은 명령에 `--views two_view` 를 꼭 적는다 | Claude 임의 판단, 11/11 |

## 7. 아직 안 된 것

- **실물 실행 도구가 외부 카메라를 받지 않는다.** 두 카메라로 학습한 모델은 실행할 때도 외부 사진이 필요하다 — 노트북 연결 프로그램(`robot/policy_bridge.py`)이 외부 D405 를 읽고, 서버(`server/policy_runtime.py`)가 같은 색 보정·ROI 400 으로 잘라 넣어야 한다. 이게 없으면 독립 평가 15개를 할 수 없다
- 오프라인 평가(`tools/eval_offline.py`)도 손목 전용 설정이다
- 두 카메라 학습의 GPU 메모리(2-6)
