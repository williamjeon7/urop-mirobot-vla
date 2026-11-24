#!/usr/bin/env bash
# W13 사본 (11/23 팀원 B): tools/run_mirobot_policy.sh 와 같고, 마지막 줄만 공용 server/run_policy.py 대신
# 이 폴더의 run_policy.py (집기 자동 판정을 끄고 사람이 판단하는 사본)를 부른다.
# GPU server entry point. Defaults to a command preview; --execute sends motion.
set -euo pipefail
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
TASK_REPO="$(cd -- "$HERE/../../.." && pwd)"
cd "$TASK_REPO"
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-${MIROBOT_GPU:-2}}"
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export MUJOCO_GL="${MUJOCO_GL:-egl}"
# 이 파일을 스크립트로 실행하므로 server.*, common.* 를 저장소 뿌리에서 찾게 한다.
export PYTHONPATH="$TASK_REPO${PYTHONPATH:+:$PYTHONPATH}"
exec "$TASK_REPO/cosmos-policy/.venv/bin/python" "$HERE/run_policy.py" "$@"
