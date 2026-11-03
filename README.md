# GrabIt Downloader

Link yapıştır, videoyu indir. YouTube, Instagram, TikTok, Pinterest, Facebook, X (Twitter), Vimeo ve 1000+ siteden 4K/8K ve saatlerce süren videoları indirir. İndirme sınırı yok; durdurulan indirme kaldığı yerden devam eder.

## Mac kurulumu

Terminal'i aç (⌘ + Boşluk → "Terminal"), şu satırı yapıştırıp Enter'a bas:

```bash
curl -fsSL https://raw.githubusercontent.com/hakantoplu34/grabit-downloader/main/kur.sh | bash
```

Uygulama Uygulamalar klasörüne kurulur ve açılır. Güvenlik uyarısı çıkmaz, ayrıca bir şey yapman gerekmez. İlk açılışta gerekli bileşenler kendiliğinden kurulur (yaklaşık 150 MB, 1-3 dakika). Homebrew ya da Python gerekmez.

**Güncellemek** için aynı satırı tekrar çalıştır. Ayarların ve indirme geçmişin korunur.

## Windows kurulumu

1. [GrabIt-Downloader-Setup.exe](https://github.com/hakantoplu34/grabit-downloader/releases/latest/download/GrabIt-Downloader-Setup.exe) dosyasını indirip çalıştır.
2. "Windows bilgisayarınızı korudu" uyarısı çıkarsa **Ek bilgi → Yine de çalıştır**.
3. Kurulum bitince GrabIt Downloader açılır. Python, ffmpeg ve deno ilk açılışta kendiliğinden kurulur. Sonra Başlat menüsünden ya da masaüstü kısayolundan açabilirsin.

Tüm dosyalar: [Releases](https://github.com/hakantoplu34/grabit-downloader/releases/latest)

## Kullanım

- Linki yapıştır, kaliteyi seç (En iyi / 4K / 1080p / Uyumlu MP4 / MP3), **İndir**'e bas.
- Birden fazla link için her satıra bir link yapıştır.
- Instagram, Facebook ya da yaş sınırlı videolar için **Ayarlar → Tarayıcı çerezlerini kullan** seçeneğinden giriş yaptığın tarayıcıyı seç.
- Videolar **her yerde açılan MP4** olarak kaydedilir: Mac (QuickTime, Fotoğraflar), iPhone, Adobe Premiere/Media Encoder ve Windows. Site VP9/AV1 verdiyse (YouTube 4K, Instagram) indirme bitince H.264/HEVC'ye çevrilir; Mac'te ekran kartıyla yapıldığı için hızlıdır. İstersen **Ayarlar → Dosya formatı**'ndan kapatabilirsin.
- Daha önce indirilmiş MKV/WebM dosyaları için listedeki **MKV'leri MP4'e çevir** düğmesini kullan.
- Program yeni sürümleri **kendisi indirir**. Hazır olunca üstte "Yeni sürüm hazır" yazar: **Şimdi güncelle**'ye basabilir ya da bir sonraki açılışta otomatik kurulmasını bekleyebilirsin.
- İndirme motoru (yt-dlp) her gün kendiliğinden güncellenir. Bir sitede indirme bozulursa uygulamayı kapatıp tekrar açmak çoğu zaman yeter.

## Kaldırma (Mac)

`GrabIt Downloader` uygulamasını çöpe at, sonra Finder'da ⇧⌘G ile şu iki klasörü de sil:
`~/Library/Application Support/GrabIt` ve `~/.grabit`

## Klasörler

| Klasör | İçerik |
|---|---|
| `src/` | Program (`grabit.py`), arayüz (`web/`), Windows ve Mac başlatıcıları |
| `mac/` | Mac uygulama paketi (`GrabIt Downloader.app`) |
| `kur.sh` | Mac tek satır kurulum betiği |
| `indir/` | Hazır Mac ve Windows paketleri |
| `paketle.py` | `indir/` içindeki zip'leri üretir |
| `build/` | Mac .dmg ve Windows Setup.exe derleme dosyaları, [imzalama rehberi](build/IMZALAMA.md) |
| `.github/workflows/` | Yeni sürüm etiketiyle otomatik derleme ve yayınlama |

Kişisel kullanım içindir. İndirdiğin içeriklerin haklarına ve sitelerin kullanım koşullarına dikkat et.

---

HAKAN TOPLU 2026
