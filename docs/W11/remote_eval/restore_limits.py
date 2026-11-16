"""소프트 리밋을 다시 켜고($20=1) 호밍한 뒤 설정을 확인한다 (force_pick 뒤 알람에서 복구, 11/16)."""
import sys, time
import serial
s = serial.Serial(sys.argv[1] if len(sys.argv) > 1 else "COM6", 115200, timeout=0.3)
time.sleep(2); s.reset_input_buffer()
def tx(cmd, secs):
    s.write((cmd + "\n").encode()); print(">", cmd, flush=True)
    t0 = time.time(); out = []
    while time.time() - t0 < secs:
        l = s.readline().decode(errors="replace").strip()
        if l:
            out.append(l); print("  ", l, flush=True)
    return out
tx("$H", 60)
tx("$20=1", 3)
lines = tx("$$", 4)
s.write(b"?\n"); time.sleep(0.5); print(s.read(300).decode(errors="replace"))
print("LIMITS", [l for l in lines if l.startswith("$20") or l.startswith("$21")], flush=True)
s.close()
