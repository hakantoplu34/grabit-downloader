#!/bin/bash
# GrabIt — üst bar deneme sürümü. Kurulu GrabIt'in program dosyalarını değiştirir.
#   Kur:      curl -fsSL https://raw.githubusercontent.com/hakantoplu34/grabit-downloader/deneme-ust-bar/deneme.sh | bash
#   Geri al:  curl -fsSL https://raw.githubusercontent.com/hakantoplu34/grabit-downloader/deneme-ust-bar/deneme.sh | bash -s geri
RAW="https://raw.githubusercontent.com/hakantoplu34/grabit-downloader/${GRABIT_REF:-deneme-ust-bar}/src"
SUP="$HOME/Library/Application Support/GrabIt"
fail() { printf "\n  [HATA] %s\n\n" "$1"; exit 1; }
[ "$(uname)" = "Darwin" ] || fail "Bu deneme sadece Mac için."
APP="/Applications/GrabIt Downloader.app"; [ -d "$APP" ] || APP="$HOME/Applications/GrabIt Downloader.app"
[ -d "$APP" ] && [ -f "$SUP/app/grabit.py" ] || fail "Kurulu GrabIt bulunamadı. Önce GrabIt'i normal şekilde kurup bir kez aç."

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
if [ "$1" != "geri" ]; then
  printf "\n  Deneme sürümü indiriliyor…\n"
  curl -fsSL --retry 3 -o "$TMP/grabit.py" "$RAW/grabit.py" && curl -fsSL --retry 3 -o "$TMP/ustbar.py" "$RAW/web/ustbar.py" \
    || fail "İndirilemedi. İnternet bağlantını kontrol et."
fi
for p in 7777 7778 7779 7780; do
  if curl -s --max-time 1 "http://127.0.0.1:$p/api/status" 2>/dev/null | grep -q '"ytdlp"'; then
    printf "  Açık olan GrabIt kapatılıyor (yarım indirmeler devam ettirilebilir)…\n"
    curl -s --max-time 2 -H "Content-Type: application/json" -d '{}' "http://127.0.0.1:$p/api/quit" >/dev/null 2>&1
    sleep 2
  fi
done
if [ "$1" = "geri" ]; then
  rm -rf "$SUP/app"                      # uygulama açılınca kendi içindeki kararlı sürümü geri koyar
  rm -f "$HOME/Library/LaunchAgents/local.grabit.app.plist"
  printf "\n  Kararlı sürüme dönüldü.\n\n"
else
  cp "$TMP/ustbar.py" "$SUP/app/web/ustbar.py" && cp "$TMP/grabit.py" "$SUP/app/grabit.py" || fail "Dosyalar yerleştirilemedi."
  printf "\n  Hazır! Üst barda ok simgesini göreceksin. Link kopyala, ⌥⌘G'ye bas.\n\n"
fi
open "$APP"
