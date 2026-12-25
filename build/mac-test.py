"""Üst bar denemesi (GitHub macOS makinesi): simge, kısayol, gizleme, bildirim, çıkış."""
import json, os, subprocess as sp, sys, time, traceback, urllib.request as U
from pathlib import Path
import Quartz
KURULU = len(sys.argv) > 1   # kurulu uygulamayı dene
from AppKit import NSWorkspace
OUT = Path("test-out"); OUT.mkdir(exist_ok=True)
B = "http://127.0.0.1:7777"; bad = []
def api(p, d=None):
    r = U.Request(B + p, data=None if d is None else json.dumps(d).encode(), headers={"Content-Type": "application/json"})
    return json.loads(U.urlopen(r, timeout=20).read())
def shot(n): sp.run(["screencapture", "-x", str(OUT / f"{n}.png")])
def check(n, ok, info=""):
    print("OK  " if ok else "HATA", n, info, flush=True)
    if not ok: bad.append(n)
def wait(f, t=60):
    e = time.time() + t
    while time.time() < e:
        try:
            v = f()
            if v: return v
        except Exception: pass
        time.sleep(.5)
def wins(pid, layer0=True):
    l = Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenOnly, 0)
    return [dict(w["kCGWindowBounds"]) | {"layer": w["kCGWindowLayer"]} for w in l if w["kCGWindowOwnerPID"] == pid and (w["kCGWindowLayer"] == 0) == layer0]
def key(code, flags):
    for d in (True, False):
        e = Quartz.CGEventCreateKeyboardEvent(None, code, d); Quartz.CGEventSetFlags(e, flags)
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, e); time.sleep(.08)
def click(x, y):
    for t in (Quartz.kCGEventMouseMoved, Quartz.kCGEventLeftMouseDown, Quartz.kCGEventLeftMouseUp):
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, Quartz.CGEventCreateMouseEvent(None, t, (x, y), 0)); time.sleep(.12)
def clip(t): sp.run(["pbcopy"], input=t.encode())
def launch():
    p = sp.Popen([sys.executable, "-u", "src/grabit.py"], stdout=open(OUT / "app.log", "a"), stderr=sp.STDOUT)
    check("sunucu acildi", wait(lambda: api("/api/status"))); time.sleep(5); return p
CMD, OPT = Quartz.kCGEventFlagMaskCommand, Quartz.kCGEventFlagMaskAlternate
if KURULU:
    v = wait(lambda: api("/api/status")["version"], 60); check("deneme surumu acik", v == "1.3.9", str(v)); time.sleep(6)
    pid = int(sp.run(["lsof", "-ti", "tcp:7777", "-sTCP:LISTEN"], capture_output=True, text=True).stdout.split()[0])
    check("pencere ve simge", bool(wins(pid)) and bool(wins(pid, False))); shot("k1-kurulu")
    key(13, CMD); time.sleep(2); check("cmd+W gizler", not wins(pid))
    clip("https://www.pinterest.com/pin/227361481185872376/"); key(5, CMD | OPT)
    d = wait(lambda: [x for x in api("/api/jobs")["jobs"] if x["status"] in ("done", "error")], 120)
    check("indi", bool(d) and d[0]["status"] == "done", str(d and d[0]["error"])); time.sleep(.8); shot("k2-indi")
    sp.run(["open", "/Applications/GrabIt Downloader.app"]); time.sleep(5); check("uygulamaya basinca pencere gelir", bool(wins(pid)))
    # oturum acilisini taklit et
    api("/api/quit", {}); time.sleep(3)
    sys.path.insert(0, "src/web"); import ustbar, plistlib
    check("acilista baslat", ustbar.set_login(True) and ustbar.login_enabled())
    sp.run(plistlib.loads(ustbar.LOGIN_PLIST.read_bytes())["ProgramArguments"]); check("oturum acilisi", wait(lambda: api("/api/status"), 60)); time.sleep(6)
    pid = int(sp.run(["lsof", "-ti", "tcp:7777", "-sTCP:LISTEN"], capture_output=True, text=True).stdout.split()[0])
    check("penceresiz, simgeyle acildi", not wins(pid) and bool(wins(pid, False))); shot("k3-oturum"); ustbar.set_login(False); check("kapatilir", not ustbar.login_enabled())
    print("SONUC", "TEMIZ" if not bad else bad); sys.exit(bool(bad))
p = launch(); shot("1-acilis")
log = (OUT / "app.log").read_text(); check("simge kuruldu", "Üst bar simgesi hazır" in log); check("kisayol alindi", "alınamadı" not in log and "kurulamadı" not in log)
print("pencereler", wins(p.pid), wins(p.pid, False))
check("pencere gorunur", len(wins(p.pid)) >= 1)
w = wins(p.pid)[0]; click(w["X"] + 20, w["Y"] + 14); time.sleep(3); shot("2-kirmizi-dugme")
check("kirmizi dugme gizler, program yasar", not wins(p.pid) and p.poll() is None)
clip("bu link degil"); key(5, CMD | OPT); time.sleep(3); shot("3-link-yok"); check("linksiz is eklenmez", not api("/api/jobs")["jobs"])
clip("bak: https://www.pinterest.com/pin/227361481185872376/"); key(5, CMD | OPT)
j = wait(lambda: api("/api/jobs")["jobs"], 10); check("kisayol indirme baslatti", bool(j)); shot("4-iniyor")
d = wait(lambda: [x for x in api("/api/jobs")["jobs"] if x["status"] in ("done", "error")], 120)
check("indirme bitti", bool(d) and d[0]["status"] == "done", str(d and (d[0]["title"], d[0]["error"], d[0]["note"]))); time.sleep(.8); shot("5-bitti")
sp.run([sys.executable, "-c", "pass"])
bar = wins(p.pid, False)
print("ust bar", bar)
if bar:
    s = [b for b in bar if b["Y"] < 5] or bar; click(s[0]["X"] + s[0]["Width"] / 2, s[0]["Y"] + 12); time.sleep(2); shot("6-menu"); key(53, 0); time.sleep(1)
check("odak istegi", api("/api/focus", {})["window"]); time.sleep(2); check("pencere geri geldi", len(wins(p.pid)) >= 1); shot("7-geri")
key(13, CMD); time.sleep(2); check("cmd+W gizler", not wins(p.pid) and p.poll() is None)
api("/api/quit", {}); time.sleep(3); check("cikis", p.poll() is not None)
m = Path.home() / ".grabit" / "gizli-ac"; m.touch(); p = launch(); check("gizli acilis", not wins(p.pid) and p.poll() is None and not m.exists()); shot("8-gizli")
api("/api/focus", {}); time.sleep(2); check("gizliden acilir", len(wins(p.pid)) >= 1)
key(12, CMD); time.sleep(4); check("cmd+Q kapatir", p.poll() is not None)
if p.poll() is None: p.kill()
print((OUT / "app.log").read_text()); print("SONUC", "TEMIZ" if not bad else bad); sys.exit(bool(bad))
