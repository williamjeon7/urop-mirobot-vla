"""두 카메라 상시 감시 창 — 정책이 돌지 않을 때도 (재배치 · 원위치 · 대기 중) 손목 · 외부 사진과 로봇 상태를 보여 준다.

usage (WSL): python3 watch_view.py [포트 8894] [episodes.jsonl]
브라우저: http://127.0.0.1:8894 (휴대폰: Tailscale 켜고 http://<GPU Tailscale IP>:8894 — tailscale serve 로 연다)
브리지(WSL 127.0.0.1:8891, 터널)에서 3초마다 /observation 을 한 번 받는다. 명령은 보내지 않는다 (읽기만).
"""
import base64
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8894
EPISODES = Path(sys.argv[2]) if len(sys.argv) > 2 else None
BRIDGE, PERIOD_S = "http://127.0.0.1:8891", 3.0
latest = {"wrist": b"", "external": b"", "status": "starting"}
lock = threading.Lock()


_last = {}   # 카메라별 (frame_number, 시각) — 3초 사이 프레임 수로 실제 FPS 를 잰다


def fps(key, frame_number):
    now = time.time()
    prev = _last.get(key)
    _last[key] = (frame_number, now)
    if prev is None or frame_number is None or prev[0] is None or now <= prev[1]:
        return "?"
    return f"{(frame_number - prev[0]) / (now - prev[1]):.1f}"


def poll():
    while True:
        try:
            with urlopen(BRIDGE + "/observation", timeout=10) as r:
                obs = json.loads(r.read())
            wrist = base64.b64decode(obs.get("image_rgb_png_base64", ""))
            ext = base64.b64decode((obs.get("external") or {}).get("image_rgb_png_base64", ""))
            status = f"{time.strftime('%H:%M:%S')}  {obs.get('state')}  " \
                     f"{[round(v, 1) for v in obs.get('cart6', [])[:3]]}  gripper {obs.get('closure')}" \
                     + f"  FPS 손목 {fps('w', obs.get('frame_number'))} 외부 {fps('e', (obs.get('external') or {}).get('frame_number'))}"                      + (f"  FAULT: {obs['fault']}" if obs.get("fault") else "")
            with lock:
                latest.update(wrist=wrist or latest["wrist"], external=ext or latest["external"], status=status)
        except Exception as exc:  # bridge busy/unreachable: try the collection recording, else keep the last pictures
            got = collect_frames()
            with lock:
                if got:
                    latest.update(wrist=got[0] or latest["wrist"], external=got[1] or latest["external"],
                                  status=f"{time.strftime('%H:%M:%S')}  수집 녹화 중 (브리지 꺼짐)  {got[2]}")
                else:
                    latest["status"] = f"{time.strftime('%H:%M:%S')}  브리지에서 못 받음: {exc}"
        time.sleep(PERIOD_S)


# 넓은 범위 수집(collect_wide.ps1) 중에는 capture 가 카메라와 로봇을 직접 쓰고 브리지는 꺼진다.
# 그때는 로봇 노트북에서 가장 최근 녹화 폴더의 마지막 손목 · 외부 사진과 수집 기록 마지막 줄을 ssh 로 받아 보여 준다.
COLLECT_PS = r"""
$r = 'C:\mirobot-vla\Mirobot_data\W11'
$t = Get-ChildItem $r -Directory -Filter 'T*_*' | Sort-Object LastWriteTime | Select-Object -Last 1
function last($d) { $f = Get-ChildItem (Join-Path $t.FullName "$d\rgb") -Filter *.png -ErrorAction SilentlyContinue |
  Sort-Object Name | Select-Object -Last 1; if ($f) { [Convert]::ToBase64String([IO.File]::ReadAllBytes($f.FullName)) } else { '' } }
$log = Get-Content (Join-Path $r 'collect_wide_log.jsonl') -Tail 1 -ErrorAction SilentlyContinue
"$($t.Name)|$(last 'wrist_camera')|$(last 'external_camera')|$log"
"""


def collect_frames():
    import subprocess
    try:
        enc = base64.b64encode(COLLECT_PS.encode("utf-16-le")).decode()  # 여러 줄 스크립트를 ssh 너머로 그대로
        out = subprocess.run(["ssh", "-o", "ConnectTimeout=8", "robot", "powershell", "-NoProfile", "-EncodedCommand",
                              enc], capture_output=True, timeout=45).stdout.decode("utf-8", "replace").strip()
        name, wrist, ext, log = (out.split("|", 3) + ["", "", "", ""])[:4]
        return base64.b64decode(wrist or ""), base64.b64decode(ext or ""), f"{name}  {log[-160:]}"
    except Exception:  # noqa: BLE001
        return None


def episodes_text():
    if not EPISODES or not EPISODES.exists():
        return "(아직 기록 없음)"
    rows = [json.loads(x) for x in EPISODES.read_text(encoding="utf-8").splitlines() if x.strip()]
    lines = [f"{(r.get('config') or ''):<4} {r['trial']:<14} {r['layout']:<4} {r['color']:<6} {r['outcome']:<13} {r.get('rollout_s')} s" for r in rows[-12:]]
    by = {}
    for r in rows:
        k = r["model"] + (f" {r['config']}" if r.get("config") else "")
        by.setdefault(k, [0, 0])[0] += 1
        by[k][1] += r["outcome"] == "success"
    head = "  ".join(f"{m}: {s}/{n} 성공" for m, (n, s) in by.items())
    return head + "\n" + "\n".join(lines)


PAGE = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mirobot 감시</title>
<style>body{margin:0;background:#111;color:#ddd;font:14px monospace}div.c{display:flex;flex-wrap:wrap;gap:4px}
img{width:calc(50% - 2px);min-width:320px;flex:1}pre{margin:6px;white-space:pre-wrap}</style>
<div class="c"><img id="w"><img id="e"></div><pre id="s"></pre><pre id="p"></pre>
<script>
async function tick(){const t=Date.now();w.src='/wrist.png?'+t;e.src='/external.png?'+t;
 try{const r=await fetch('/status');const j=await r.json();s.textContent='손목 | 외부   '+j.status;p.textContent=j.episodes}catch(x){s.textContent='감시 창 서버에 못 닿음'}}
tick();setInterval(tick,3000);
</script>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        path = self.path.split("?")[0]
        with lock:
            snap = dict(latest)
        if path == "/":
            self._send(PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif path in ("/wrist.png", "/external.png"):
            self._send(snap[path[1:-4]], "image/png")
        elif path == "/status":
            self._send(json.dumps({"status": snap["status"], "episodes": episodes_text()}, ensure_ascii=False).encode(),
                       "application/json")
        else:
            self.send_error(404)


threading.Thread(target=poll, daemon=True).start()
print(f"감시 창 http://127.0.0.1:{PORT}", flush=True)
ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
