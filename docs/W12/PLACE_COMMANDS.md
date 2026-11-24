# PLACE 명령 (<SERVER_HOST> 서버에서 실행, 최적 파라미터)

최적 파라미터 ([PLACE_OPT.md](PLACE_OPT.md)): 팀원 A 놓기 모델 ck2000 · chunk 8 · denoising 10 · 배율 1.5 · z ×1.0 · 제어 간격 0.05 · 그리퍼 경계 0.0 · seed 2

```bash
# 1. 준비 — 브리지 "fault": "" 확인, 빈 GPU 확인
cd <USER_PATH>/UROP
curl -s --noproxy 127.0.0.1 http://127.0.0.1:8891/health | head -c 200; echo
nvidia-smi --query-gpu=index,memory.used --format=csv

# 2. 한 회 — COLOR 만 바꾼다 (red | green | blue). 로봇이 움직인다
COLOR=green; GPU=1
CUDA_VISIBLE_DEVICES=$GPU MIROBOT_GPU=$GPU NO_BROWSER=1 MIROBOT_GRIPPER_THRESHOLD=0.0 MIROBOT_XY_OFFSET="0 6" \
MIROBOT_MAX_RTT_S=10 MIROBOT_RETRY_BUDGET_S=60 \
bash tools/run_mirobot_local.sh --remote --execute --task place --color $COLOR \
  --checkpoint <USER_PATH>/wac_cosmos/place_hp/outputs/cosmos_policy/w9_mirobot/place_t01_t20_b32_lr3e-5_3000/checkpoints/iter_000002000/model_consolidated.pt \
  --data-dir data/place_opt_runtime \
  --open-loop-steps 8 --denoising-steps 10 --motion-scale 1.5 --seed 2 --step-interval 0.05 \
  --max-step-mm 24 --reach-by-height --max-radius 301 \
  --max-steps 1600 --after-release-steps 16 --place-pick-timeout 600 --place-total-timeout 1200 \
  --live-view-port 0 --output-root Mirobot_data/W12/place_best

# 3. Ctrl-c 로 끊은 뒤 초기 자세로
bash docs/W12/place_return.sh

# 4. 결과 (가장 최근 시행)
head -40 "$(ls -dt Mirobot_data/W12/place_best/I* | head -1)/policy/summary.json"

# 5. 브리지가 안 되면
ssh robot "Stop-ScheduledTask MirobotBridge; Start-ScheduledTask MirobotBridge"
```
