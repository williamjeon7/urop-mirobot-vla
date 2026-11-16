"""컨트롤러가 다시 응답할 때까지 3분마다 깨워 본다 (로봇 노트북에서 실행, 11/16).
응답하면 $20=1 · 호밍을 확인하고 Mirobot_data/W11/robot_back.txt 를 남긴 뒤 끝낸다 (그다음 브리지는 예약 작업이 켠다)."""
import subprocess, time
from pathlib import Path
import serial
FLAG = Path(r"C:\mirobot-vla\Mirobot_data\W11\robot_back.txt")
LOG = Path(r"C:\mirobot-vla\Mirobot_data\W11\wake_loop.log")
def log(t):
    with LOG.open("a", encoding="utf-8") as f: f.write(time.strftime("%H:%M:%S ") + t + "\n")
def rd(s, secs):
    t0 = time.time(); out = b""
    while time.time() - t0 < secs: out += s.read(500)
    return out.decode(errors="replace")
attempt = 0
while True:
    attempt += 1
    try:
        s = serial.Serial("COM6", 115200, timeout=0.3)
        if attempt % 2 == 0:
            s.dtr = False; time.sleep(0.3); s.dtr = True; time.sleep(0.1); s.dtr = False
        rd(s, 10)
        got = ""
        for cmd in (b"?\r\n", b"\x18", b"?\r\n", b"$X\r\n", b"?\r\n"):
            s.write(cmd); got += rd(s, 3)
        if "<" in got or "ok" in got.lower():
            log(f"attempt {attempt}: RESPONDED {got[:120]!r}")
            s.write(b"$H\r\n"); h = rd(s, 60)
            s.write(b"$20=1\r\n"); rd(s, 2)
            s.write(b"$$\r\n"); st = rd(s, 3)
            lim = [l for l in st.splitlines() if l.startswith(("$20", "$21"))]
            log(f"homed {h[-80:]!r} limits {lim}")
            s.close()
            FLAG.write_text(f"{time.strftime('%Y-%m-%d %H:%M:%S')} limits {lim}\n", encoding="utf-8")
            subprocess.run(["schtasks", "/Run", "/TN", "MirobotBridge"])
            break
        log(f"attempt {attempt}: no response")
        s.close()
    except Exception as e:  # noqa: BLE001
        log(f"attempt {attempt}: {type(e).__name__} {e}")
    time.sleep(180)
