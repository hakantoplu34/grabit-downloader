#!/usr/bin/env python3
"""Sürüm yardımcıları (GitHub Actions'ta çalışır).

  python build/surum.py damgala
      VERSION dosyasındaki numarayı src/grabit.py içine yazar.

  python build/surum.py paket [repo]
      Otomatik güncelleme için out/GrabIt-Downloader-Guncelleme.zip ve out/surum.json üretir.
      Uygulama surum.json'u okur, yeni sürümse zip'i indirir, sha256 ile doğrular ve kurar.
"""
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows konsolu (cp1252)

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
OUT = ROOT / "out"


def version() -> str:
    v = (ROOT / "VERSION").read_text().strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", v):
        sys.exit(f"VERSION geçersiz: {v!r} (ör. 1.3.0 olmalı)")
    return v


def damgala():
    v = version()
    p = SRC / "grabit.py"
    t = p.read_text(encoding="utf-8")
    t2, n = re.subn(r'^VERSION = "[^"]*"', f'VERSION = "{v}"', t, count=1, flags=re.M)
    if n != 1:
        sys.exit("grabit.py içinde VERSION satırı bulunamadı")
    p.write_text(t2, encoding="utf-8", newline="\n")
    print(f"grabit.py sürümü → {v}")


def paket(repo: str):
    v = version()
    OUT.mkdir(exist_ok=True)
    z_path = OUT / "GrabIt-Downloader-Guncelleme.zip"
    with zipfile.ZipFile(z_path, "w", zipfile.ZIP_DEFLATED) as z:
        for name in ("grabit.py", "requirements.txt"):
            z.write(SRC / name, name)
        for f in sorted((SRC / "web").rglob("*")):
            if f.is_file() and f.name != ".DS_Store":
                z.write(f, f.relative_to(SRC).as_posix())
    sha = hashlib.sha256(z_path.read_bytes()).hexdigest()
    meta = {
        "version": v,
        "sha256": sha,
        "url": f"https://github.com/{repo}/releases/download/v{v}/{z_path.name}",
    }
    (OUT / "surum.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "damgala":
        damgala()
    elif cmd == "paket":
        paket(sys.argv[2] if len(sys.argv) > 2 else "hakantoplu34/grabit-downloader")
    else:
        sys.exit(__doc__)
