"""gpu_log_b16_b32.sh 가 남긴 CSV 를 batch·GPU 별 최대·평균으로 요약한다 (표준 라이브러리만).

    python3 docs/W11/gpu_stats_b16_b32.py [csv]
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

CSV = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "data/gpu_b16_b32.csv"
MEM_TOTAL_MIB, POWER_LIMIT_W = 24564, 450  # RTX 4090

rows = list(csv.DictReader(open(CSV)))
g = defaultdict(lambda: defaultdict(list))
times = defaultdict(list)
for r in rows:
    key = (int(r["batch"]), int(r["gpu"]))
    for k in ("memory_used_mib", "power_w", "util_pct"):
        g[key][k].append(float(r[k]))
    times[int(r["batch"])].append(r["time"])

print(f"기록: {CSV.name}, {len(rows)} 줄. GPU 메모리 전체 {MEM_TOTAL_MIB} MiB, 전력 한도 {POWER_LIMIT_W} W")
print("| batch | GPU | 기록 구간 | 샘플 수 | 메모리 최대 (GiB) | 메모리 평균 (GiB) | 전력 최대 (W) | 전력 평균 (W) | 사용률 평균 (%) |")
print("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
for (b, i) in sorted(g):
    d = g[(b, i)]
    m, p, u = d["memory_used_mib"], d["power_w"], d["util_pct"]
    span = f"{min(times[b])[5:16]} – {max(times[b])[5:16]}"
    print(f"| {b} | {i} | {span} | {len(m)} | {max(m)/1024:.1f} | {sum(m)/len(m)/1024:.1f} "
          f"| {max(p):.0f} | {sum(p)/len(p):.0f} | {sum(u)/len(u):.0f} |")
