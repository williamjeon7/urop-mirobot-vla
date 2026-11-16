import time, serial
def rd(s, secs):
    t0=time.time(); out=b""
    while time.time()-t0<secs: out+=s.read(500)
    return out.decode(errors="replace").strip()
for baud in (115200, 38400, 9600, 57600):
    s = serial.Serial("COM6", baud, timeout=0.3)
    s.dtr=False; time.sleep(0.3); s.dtr=True; time.sleep(0.1); s.dtr=False
    boot = rd(s, 8)
    print(baud, "boot:", repr(boot[-60:]), flush=True)
    for cmd in (b"?\r\n", b"$X\r\n", b"M50\r\n", b"?\r\n", b"$H\r\n"):
        s.write(cmd); r = rd(s, 4 if cmd != b"$H\r\n" else 40)
        print("  ", cmd.strip(), "->", repr(r[:200]), flush=True)
        if r and cmd == b"?\r\n" and "<" in r: break
    s.close()
