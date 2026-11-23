"""배정표 시행(ck1000 · ck2000 · ck3000 의 design)에서 최종 확인에 쓸 체크포인트와 설정을 고른다 (사전에 정한 기준).

기준 (사용자 11/22): 노랑이 범위 안인 시행의 최종 성공률이 주 기준, 다음 전체 성공률, 다음 놓기 수, 집기 수.
1) 체크포인트: 위 기준으로 가장 높은 것
2) 설정: 그 체크포인트의 시행에서 항목마다 값별 성공률(주효과)을 따로 보고 가장 높은 값을 고른다.
   같으면 출발 설정(W11: ol 16, dn 3, ms 2.0, si 0.05, gth 0) 값을 남긴다. 시행 수가 적어 로지스틱 회귀 대신 값별 평균을 쓴다
   (배정표가 균형이라 주효과 평균이 회귀의 주효과와 같은 순서를 준다. 회귀는 끝난 뒤 보고서에서 따로 한다).
출력: 한 줄 "<체크포인트> <설정>" (run_all.sh 가 읽는다), 근거는 final_pick.json.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3] / "Mirobot_data/W12/place_opt"
BASE = dict(ol=16, dn=3, ms=2.0, si=0.05, gth=0.0, seed=1, zs=1.0)


def key(rows):
    y = [r for r in rows if r["yellow_in"]]
    return (sum(r["success"] for r in y) / max(1, len(y)), sum(r["success"] for r in rows) / max(1, len(rows)),
            sum(r["place"] for r in rows) / max(1, len(rows)), sum(r["pick"] for r in rows) / max(1, len(rows)),
            # 마지막 동점 깨기: 성공한 시행이 빨리 끝난 쪽 (사용자 11/22 "시간도 고려")
            -(sum(r.get("place_s") or 0 for r in rows if r["success"]) / max(1, sum(r["success"] for r in rows))))


rows = {}
for ck in ("1000", "2000", "3000"):
    f = ROOT / f"ck{ck}/episodes.jsonl"
    rows[ck] = [json.loads(x) for x in f.open()] if f.exists() else []
    rows[ck] = [r for r in rows[ck] if r.get("tag") == "design"]
cks = {ck: key(r) for ck, r in rows.items() if r}
best_ck = max(cks, key=lambda c: cks[c])
cfg, effects = {}, {}
for k, base in BASE.items():
    levels = sorted({r.get(f"cfg_{k}", base) for r in rows[best_ck]})
    scores = {lv: key([r for r in rows[best_ck] if r.get(f"cfg_{k}", base) == lv]) for lv in levels}
    top = max(scores.values())
    tied = [lv for lv, sc in scores.items() if sc == top]
    cfg[k] = base if base in tied else tied[0]
    effects[k] = {str(lv): list(sc) for lv, sc in scores.items()}
text = (f"ol={int(cfg['ol'])};dn={int(cfg['dn'])};ms={cfg['ms']};si={cfg['si']};gth={cfg['gth']};"
        f"seed={int(cfg['seed'])};zs={cfg['zs']}")
(ROOT / "final_pick.json").write_text(json.dumps(dict(checkpoints={c: list(v) for c, v in cks.items()}, best=best_ck,
                                                      effects=effects, config=text), indent=1))
print(best_ck, text)
