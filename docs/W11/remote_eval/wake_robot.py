"""리밋 알람 뒤 응답이 없을 때 소프트 리셋(Ctrl-X) → 상태 확인 → 호밍 → $20=1 (11/16)."""
import sys, time
import serial
s = serial.Serial(sys.argv[1] if len(sys.argv) > 1 else "COM6", 115200, timeout=0.3)
def rd(secs):
    t0 = time.time(); out = b""
    while time.time() - t0 < secs:
        out += s.read(500)
    t = out.decode(errors="replace"); print(t.strip(), flush=True); return t
time.sleep(1); print("open", flush=True); rd(2)
for attempt in range(3):
    s.write(b"\x18"); rd(3)
    s.write(b"?\n"); t = rd(1.5)
    if "<" in t:
        break
s.write(b"$H\n"); rd(60)
s.write(b"$20=1\n"); rd(2)
s.write(b"$$\n"); t = rd(3)
print("LIMITS", [l for l in t.splitlines() if l.startswith(("$20", "$21"))], flush=True)
s.write(b"?\n"); rd(1)
s.close()
