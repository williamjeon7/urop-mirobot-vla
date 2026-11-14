# WSL Ubuntu 안에서 source 해서 쓰는 공통 환경. run.sh / smoke.sh 가 읽는다.
export PATH=/root/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/lib/wsl/lib
# transformer-engine 가 libnvrtc 를 CUDA_HOME 에서 찾는다. 시스템 CUDA 가 없어 pip 패키지 위치를 준다.
export CUDA_HOME=/root/cosmos-venv/lib/python3.10/site-packages/nvidia/cuda_nvrtc
export HF_HUB_CACHE=/root/hf/hub HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export CUDA_VISIBLE_DEVICES=0
export NO_PROXY=127.0.0.1,localhost
