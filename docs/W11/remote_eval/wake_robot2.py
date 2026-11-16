import sys, time, serial
s = serial.Serial("COM6", 115200, timeout=0.3)
def rd(secs):
    t0=time.time(); out=b""
    while time.time()-t0<secs: out+=s.read(500)
    t=out.decode(errors="replace").strip(); print(repr(t[:400]), flush=True); return t
s.dtr=False; s.rts=False; time.sleep(0.5); s.dtr=True; s.rts=True; time.sleep(0.2); s.dtr=False; s.rts=False
rd(5)
for cmd in (b"\r\n", b"?\r\n", b"$X\r\n", b"?\r\n", b"$$\r\n"):
    s.write(cmd); rd(2)
s.close()
