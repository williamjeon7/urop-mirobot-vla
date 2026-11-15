# 2차 최적화 설정 (tune_batch.sh 가 source 한다). 기본(b32): 배율 2, denoising 3, 시간 제한 250 s, 칸 16, 첫 잡기 감시 켬.
# 외부 사진 보정 값 "4.0 -7.6 -1.14" 는 11/15 아침 check_external_align.py 로 잰 어긋남 (보정 후 dx -0.2, dy -0.2 px, -0.2°).
ALIGN_1115="4.0 -7.6 -1.14"
config() {
  unset EXTRA_OPTS MIROBOT_EXTERNAL_ALIGN NO_WATCH
  case "$1" in
    C0) ;;                                                            # 지금 설정 그대로 (기준)
    C1) export MIROBOT_EXTERNAL_ALIGN="$ALIGN_1115" ;;               # 외부 사진을 학습 때 화면에 맞춤
    *) return 1 ;;
  esac
}
