# PLACE 최적화 이어받기

> **인계** · 2026-11-22 · 메인은 Claude 세션이다. Claude 가 토큰 한도에 걸릴 때만 Codex(6.2sol medium)가 이 문서대로 이어받는다.
> 로봇 루프는 tmux 에서 스크립트로 돈다. 이어받는 쪽은 감시하고 기록만 하며, 로봇을 직접 움직이는 명령은 쓰지 않는다.

## 지금 도는 것

| tmux | 하는 일 |
| --- | --- |
| `place_opt` | `bash docs/W12/place_opt/run_all.sh`: ck1000 → ck2000 → ck3000 배정표 28회씩, 그다음 `final_pick.py` 로 고른 설정을 05:55 까지 반복 |
| `place_tunnel` | 서버 127.0.0.1:8891 → 로봇 노트북 브리지 SSH 터널 (끊기면 5초 뒤 다시 연결) |
| `place_sup` | `supervise.sh`: `place_opt` 나 `place_tunnel` 이 없어지면 1분 안에 다시 띄운다. 11/23 05:58 또는 `FINAL_DONE` 에서 끝 |

- 추론은 서버 GPU 1 만 쓴다 (`CUDA_VISIBLE_DEVICES=1`). GPU 0 은 다른 사람 작업이다
- 체크포인트: `~/wac_cosmos/place_hp/outputs/cosmos_policy/w9_mirobot/place_t01_t20_b32_lr3e-5_3000/checkpoints/iter_00000{1,2,3}000/model_consolidated.pt`
- 시행 하나: `place_rearrange.py` 로 블록 4개 재배치 → `tools/run_mirobot_local.sh --remote --task place` → 손목 · 외부 카메라로 판정

## 보는 곳

- 시행 결과 한 줄씩: `Mirobot_data/W12/place_opt/console.log` (`→ pick` 줄), 자세한 것은 `ck<체크포인트>/episodes.jsonl`
- 복구 기록: `ck*/recover.log`, 재배치 기록: `ck*/rearrange.log`
- 로봇 노트북 `C:\mirobot-vla\outputs\place_opt\progress.csv`, `latest.jpg` (스크립트가 쓴다)
- 대시보드: https://claude.ai/artifact/6fabM7mSDhWMKc9W8n8vHQ (collection `data/place_opt/trials`, doc_id `c<ck>-t<4자리>`; 상태 `data/place_opt/status/current`)

## 판정 (사전에 정한 것, 바꾸지 않는다)

- 성공 = 목표(빨강 · 초록 · 파랑 중 하나)를 한 번에 집고, 손목 사진에서 놓을 자리(세로 25, 가로 0) 3 cm 안, 외부 카메라 4 cm 안, 다른 블록이 1.5 cm 넘게 밀리지 않고, 다른 색(노랑 포함)을 들지 않음
- 그리퍼를 닫았다가 들기 전에 다시 열면 그 자리에서 실패로 끝낸다 (`missed_first_grasp`)
- 주 기준은 노랑이 범위 안인 시행의 성공률. "100%" 는 최종 설정에서 노랑 포함 20회 연속 성공일 때만 말한다

## 문제가 생기면

- `console.log` 에 `STOP` · `멈춤` 이 찍히고 tmux `place_opt` 가 끝났으면: 원인 줄을 읽고, 브리지 문제면 `bash docs/W12/place_opt/recover.sh` (로봇이 초기 자세로 가고 호밍한다) 뒤 `tmux new -d -s place_opt "bash docs/W12/place_opt/run_all.sh"` 로 다시 띄운다. 끝난 시행은 건너뛴다
- 터널이 끊겨 health 가 안 오면 `tmux ls` 로 `place_tunnel` 이 있는지 보고, 없으면 다시 띄운다
- 펌웨어 리밋($20, $21)은 끄지 않는다. 블록이 손목 화면 밖으로 나가 재배치가 안 되면 그 장면은 건너뛴다
