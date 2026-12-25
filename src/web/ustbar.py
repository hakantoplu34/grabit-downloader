"""
GrabIt — Mac üst bar (menü çubuğu) simgesi ve ⌥⌘G kısayolu.

Bu dosya sadece Mac'te yüklenir. web/ içinde durur çünkü eski sürümlerin güncelleyicisi
kök klasöre yeni dosya eklemiyor, web/ altını ise olduğu gibi kopyalıyor. Bir sorun çıkarsa program simgesiz, eskisi gibi çalışır.
Gerekli paketler (pyobjc) uygulama penceresiyle birlikte zaten kuruludur.
"""
from __future__ import annotations

import ctypes
import ctypes.util
import plistlib
import subprocess
import threading
import time
from pathlib import Path

import objc
from AppKit import (NSApplication, NSEvent, NSImage, NSMenu, NSMenuItem, NSStatusBar,
                    NSVariableStatusItemLength)
from Foundation import NSAppleEventManager, NSObject, NSProcessInfo, NSTimer
from PyObjCTools import AppHelper

HOTKEY_KEYCODE = 5                       # G
HOTKEY_MODS = 0x0100 | 0x0800            # ⌘ + ⌥ (Carbon cmdKey | optionKey)
QUALITY_MENU = ("best", "2160", "1080", "720", "compat", "mp3")
LOGIN_PLIST = Path.home() / "Library" / "LaunchAgents" / "local.grabit.app.plist"
HIDDEN_MARK = Path.home() / ".grabit" / "gizli-ac"
CLOSE_MARK = Path.home() / ".grabit" / "ustbar-bilgi"

_keep: list = []        # Objective-C nesneleri çöp toplayıcıya gitmesin
_quick: set = set()     # simge/kısayolla başlatılan, bitince bildirim verilecek işler
_flash = ["", 0.0]      # simgenin yanında kısa süre görünen yazı (bildirimler kapalıysa da anlaşılsın)
ACTIVE = False


def flash(text: str, seconds: float = 4):
    _flash[:] = [text, time.time() + seconds]


def notify(title: str, text: str):
    try:
        subprocess.Popen(["osascript", "-e", "on run a", "-e",
                          "display notification (item 2 of a) with title (item 1 of a)", "-e", "end run",
                          title, text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def short(text: str, n: int = 44) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


# --- Bilgisayar açılınca başlat ----------------------------------------------------

def app_bundle() -> Path | None:
    for base in (Path("/Applications"), Path.home() / "Applications"):
        p = base / "GrabIt Downloader.app"
        if p.is_dir():
            return p
    return None


def login_enabled() -> bool:
    return LOGIN_PLIST.exists()


def set_login(on: bool) -> bool:
    if not on:
        LOGIN_PLIST.unlink(missing_ok=True)
        return True
    app = app_bundle()
    if app is None:
        return False
    LOGIN_PLIST.parent.mkdir(parents=True, exist_ok=True)
    # İşaret dosyası: program bu açılışta penceresiz, sadece üst barda başlar
    LOGIN_PLIST.write_bytes(plistlib.dumps({
        "Label": "local.grabit.app",
        "ProgramArguments": ["/bin/sh", "-c", 'touch "$1"; exec /usr/bin/open -g "$2"', "sh",
                             str(HIDDEN_MARK), str(app)],
        "RunAtLoad": True,
    }))
    return True


def take_hidden_start() -> bool:
    """Bu açılış oturum açılışından mı geldi? (işaret tek kullanımlık)"""
    try:
        fresh = time.time() - HIDDEN_MARK.stat().st_mtime < 600
        HIDDEN_MARK.unlink()
        return fresh
    except OSError:
        return False


# --- Panodaki linki indir -------------------------------------------------------------

def quick_download(core):
    urls = list(dict.fromkeys(core.URL_RE.findall(core.read_clipboard())))[:20]
    if not urls:
        flash("link yok")
        notify("Kopyalanmış link yok", "Önce videonun linkini kopyala, sonra tekrar dene.")
        return
    busy = {j["url"] for j in core.MANAGER.list() if j["status"] in ("queued", "running")}
    new = [u for u in urls if u not in busy]
    if not new:
        flash("zaten iniyor")
        notify("Zaten iniyor", "Bu link indirme listesinde.")
        return
    quality = core.get_settings()["default_quality"]
    for u in new:
        _quick.add(core.MANAGER.add(u, quality).id)
    notify("İndirme başladı", f"{len(new)} video sırada" if len(new) > 1 else short(new[0], 70))


def _watch(core):
    """Biten işler için bildirim."""
    while True:
        time.sleep(1)
        for jid in list(_quick):
            j = core.MANAGER.get(jid)
            if j is None or j.status == "stopped":
                _quick.discard(jid)
            elif j.status == "done":
                _quick.discard(jid)
                flash("✓ indi")
                notify("İndirildi", short(j.title, 90))
            elif j.status == "error":
                _quick.discard(jid)
                flash("✕ inmedi", 8)
                notify("İndirilemedi", short(j.error or j.title, 140))


# --- Menü ----------------------------------------------------------------------------------

class GrabItUstBar(NSObject):
    def initWithCore_(self, core):
        self = objc.super(GrabItUstBar, self).init()
        if self is None:
            return None
        self.core = core
        self.last_title = None
        return self

    @objc.python_method
    def build(self):
        self.item = NSStatusBar.systemStatusBar().statusItemWithLength_(NSVariableStatusItemLength)
        b = self.item.button()
        img = NSImage.imageWithSystemSymbolName_accessibilityDescription_("arrow.down.circle.fill", "GrabIt")
        if img is not None:
            img.setTemplate_(True)      # açık/koyu üst barda kendiliğinden uyum sağlar
            b.setImage_(img)
            b.setImagePosition_(2)      # simge solda, yüzde sağda
        else:
            b.setTitle_("GrabIt")
        b.setToolTip_("GrabIt: kopyaladığın linki indir (⌥⌘G)")
        self.menu = NSMenu.alloc().init()
        self.menu.setAutoenablesItems_(False)
        self.menu.setDelegate_(self)
        self.item.setMenu_(self.menu)
        self.timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            1.0, self, b"tick:", None, True)
        # Program açıkken Dock/Launchpad simgesine basılınca pencereyi geri getir
        NSAppleEventManager.sharedAppleEventManager().setEventHandler_andSelector_forEventClass_andEventID_(
            self, b"reopen:reply:", int.from_bytes(b"aevt", "big"), int.from_bytes(b"rapp", "big"))

    @objc.python_method
    def add(self, menu, title, action=None, enabled=True, state=False, value=None, key="", mods=None):
        it = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(title, action, key)
        it.setEnabled_(enabled)
        if action:
            it.setTarget_(self)
        if mods is not None:
            it.setKeyEquivalentModifierMask_(mods)
        if value is not None:
            it.setRepresentedObject_(value)
        it.setState_(1 if state else 0)
        menu.addItem_(it)
        return it

    def menuNeedsUpdate_(self, menu):
        core, sep = self.core, NSMenuItem.separatorItem
        menu.removeAllItems()
        self.add(menu, "Kopyalanan linki indir", b"download:", key="g", mods=(1 << 20) | (1 << 19))
        menu.addItem_(sep())
        jobs = [j for j in core.MANAGER.list() if j["status"] in ("running", "queued")]
        if not jobs:
            self.add(menu, "Süren indirme yok", enabled=False)
        for j in jobs[:6]:
            pct = f"%{int(j['percent'])}" if j["status"] == "running" else "sırada"
            self.add(menu, f"{pct}   {short(j['title'])}", b"openWindow:")
        if len(jobs) > 6:
            self.add(menu, f"ve {len(jobs) - 6} indirme daha", b"openWindow:")
        menu.addItem_(sep())
        current = core.get_settings()["default_quality"]
        sub = NSMenu.alloc().init()
        sub.setAutoenablesItems_(False)
        for q in QUALITY_MENU:
            self.add(sub, core.QUALITIES[q], b"quality:", state=q == current, value=q)
        self.add(menu, "Kalite: " + core.QUALITIES.get(current, "En iyi")).setSubmenu_(sub)
        self.add(menu, "İndirilenler klasörünü aç", b"openFolder:")
        self.add(menu, "GrabIt penceresini aç", b"openWindow:")
        menu.addItem_(sep())
        if core.UPDATE["state"] == "hazir":
            self.add(menu, f"Yeni sürümü kur (v{core.UPDATE['version']})", b"update:")
        self.add(menu, "Bilgisayar açılınca başlat", b"login:", state=login_enabled())
        self.add(menu, "GrabIt'ten çık", b"quit:")

    # --- eylemler ---
    def download_(self, _):
        threading.Thread(target=quick_download, args=(self.core,), daemon=True).start()

    def quality_(self, sender):
        self.core.update_settings({"default_quality": str(sender.representedObject())})

    def openFolder_(self, _):
        d = Path(self.core.get_settings()["download_dir"])
        try:
            d.mkdir(parents=True, exist_ok=True)
            self.core.open_path(str(d))
        except OSError:
            notify("Klasör açılamadı", str(d))

    def openWindow_(self, _):
        self.core.focus_window()

    def login_(self, _):
        try:
            ok = set_login(not login_enabled())
        except OSError:
            ok = False
        if not ok:
            notify("Ayarlanamadı", "GrabIt'in Uygulamalar klasöründe olduğundan emin ol.")

    def update_(self, _):
        self.core.request_update()

    def quit_(self, _):
        self.core.quit_app()

    def reopen_reply_(self, _event, _reply):
        self.core.focus_window()

    def tick_(self, _):
        run = [j for j in self.core.MANAGER.list() if j["status"] == "running"]
        if time.time() < _flash[1]:
            title = " " + _flash[0]
        else:
            title = f" %{int(sum(j['percent'] for j in run) / len(run))}" if run else ""
        if title != self.last_title:
            self.last_title = title
            self.item.button().setTitle_(title)


# --- Genel kısayol (Carbon: erişilebilirlik izni istemez) -------------------------------------

class _HotKeyID(ctypes.Structure):
    _fields_ = [("signature", ctypes.c_uint32), ("id", ctypes.c_uint32)]


class _EventType(ctypes.Structure):
    _fields_ = [("cls", ctypes.c_uint32), ("kind", ctypes.c_uint32)]


def register_hotkey(callback) -> bool:
    carbon = ctypes.CDLL(ctypes.util.find_library("Carbon"))
    proto = ctypes.CFUNCTYPE(ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)

    def fired(_next, _event, _data):
        callback()
        return 0

    handler = proto(fired)
    carbon.GetApplicationEventTarget.restype = ctypes.c_void_p
    target = carbon.GetApplicationEventTarget()
    carbon.InstallEventHandler.argtypes = [ctypes.c_void_p, proto, ctypes.c_ulong,
                                           ctypes.POINTER(_EventType), ctypes.c_void_p, ctypes.c_void_p]
    carbon.InstallEventHandler.restype = ctypes.c_int32
    carbon.RegisterEventHotKey.argtypes = [ctypes.c_uint32, ctypes.c_uint32, _HotKeyID, ctypes.c_void_p,
                                           ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)]
    carbon.RegisterEventHotKey.restype = ctypes.c_int32
    spec = _EventType(int.from_bytes(b"keyb", "big"), 5)      # kEventHotKeyPressed
    ref = ctypes.c_void_p()
    if carbon.InstallEventHandler(target, handler, 1, ctypes.byref(spec), None, None) != 0:
        return False
    ok = carbon.RegisterEventHotKey(HOTKEY_KEYCODE, HOTKEY_MODS,
                                    _HotKeyID(int.from_bytes(b"GRAB", "big"), 1),
                                    target, 0, ctypes.byref(ref)) == 0
    _keep.extend([carbon, handler, ref])
    return ok


# --- Başlatma ------------------------------------------------------------------------------------

def start(core):
    """Pencere döngüsü başladıktan sonra çağrılır; simgeyi ana iş parçacığında kurar."""
    def setup():
        global ACTIVE
        try:
            bar = GrabItUstBar.alloc().initWithCore_(core)
            bar.build()
            _keep.append(bar)
            ACTIVE = True
        except Exception as e:  # noqa: BLE001
            print("  Üst bar simgesi kurulamadı:", e)
            core.focus_window()
            return
        try:
            if not register_hotkey(lambda: bar.download_(None)):
                print("  ⌥⌘G kısayolu alınamadı (başka bir program kullanıyor olabilir)")
        except Exception as e:  # noqa: BLE001
            print("  Kısayol kurulamadı:", e)
        _watch_cmd_w(core)
        # Pencere gizliyken macOS indirmeleri yavaşlatmasın (App Nap)
        _keep.append(NSProcessInfo.processInfo().beginActivityWithOptions_reason_(
            0x00FFFFFF & ~(1 << 20), "GrabIt indirmeleri"))
        threading.Thread(target=_watch, args=(core,), daemon=True).start()
        print("  Üst bar simgesi hazır")

    AppHelper.callAfter(setup)


def _watch_cmd_w(core):
    """⌘W sayfanın içinde kayboluyor; tuşu uygulama düzeyinde yakala."""
    def on_key(event):
        if (event.modifierFlags() & 0x1E0000) == (1 << 20) \
                and str(event.charactersIgnoringModifiers()).lower() == "w":
            hide_window(core.WINDOW)
            return None
        return event
    _keep.append(on_key)
    _keep.append(NSEvent.addLocalMonitorForEventsMatchingMask_handler_(1 << 10, on_key))


def hide_window(window):
    """Kırmızı düğme / ⌘W: pencereyi kapatmak yerine gizle."""
    def hide():
        w = window.native
        if w.styleMask() & (1 << 14):       # tam ekrandaysa önce çık
            w.toggleFullScreen_(None)
            AppHelper.callLater(1.2, lambda: w.orderOut_(None))
        else:
            w.orderOut_(None)
        NSApplication.sharedApplication().hide_(None)

    AppHelper.callAfter(hide)
    if not CLOSE_MARK.exists():
        try:
            CLOSE_MARK.touch()
        except OSError:
            pass
        notify("GrabIt üst barda çalışıyor", "İndirmeler sürer. Tamamen kapatmak için simgeden 'GrabIt'ten çık'ı seç.")
