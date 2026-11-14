# usage (WSL): eval_interleave.sh [배치...]
# 배치마다 b16 빨·초·파 → 같은 배치에서 b32 빨·초·파 → 다음 배치 (사용자 11/14). 끝난 회는 건너뛴다 (eval_batch.sh).
set -u
D="$(cd "$(dirname "$0")" && pwd)"
LAYOUTS=("$@"); [ ${#LAYOUTS[@]} -eq 0 ] && LAYOUTS=(E1 E2 E3 E4 E5 F1 F2 F3 F4 F5 F6 F7 F8 F9 F10)
for L in "${LAYOUTS[@]}"; do
  for M in b16 b32; do
    bash "$D/eval_batch.sh" "$M" "$L" || exit $?
  done
done
echo "INTERLEAVE_DONE"
