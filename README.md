# Akıllı Ders Programı ve Seçmeli Ders Öneri Sistemi

Üniversite öğrencilerinin dönemlik ders programını **çakışmasız** kurmasını, alternatif programları karşılaştırmasını,
ders yükünü ve mezuniyet ilerlemesini izlemesini ve ilgi alanlarına göre **yapay zekâ destekli seçmeli ders önerisi**
almasını sağlayan web uygulaması.

**Canlı:** https://akilli-ders-programi.onrender.com · **Sürüm:** 1.0.0 (final) · **Ders:** Bilgisayar Uygulamaları I — P18
**Öğrenci:** Filiz DEMEZ (251161022) · Bingöl Üniversitesi, Bilgisayar Programcılığı

> Ücretsiz Render planında uygulama 15 dakika kullanılmayınca uyur; ilk açılış 30–60 saniye sürebilir.

---

## Özellikler

| Modül | Ne yapar | Sayfa |
|---|---|---|
| Kullanıcı yönetimi | Kayıt, giriş, çıkış; parola özeti (PBKDF2), 30 dk oturum, 5 hatalı girişte kilit, öğrenci/yönetici rolleri | `/kayit`, `/giris` |
| Ders kataloğu ve program oluşturucu | Şube seçme, AKTS sınırı (30), aynı dersin iki şubesini engelleme, haftalık ızgara, kaydetme, paylaşım bağlantısı | `/dersler`, `/paylas/<kod>` |
| Çakışma tespiti | Tam / kapsayan / kısmi çakışma; eklemeden önce uyarı; çakışmalı program kaydedilemez | `/dersler` |
| Takvim (harici API) | `.ics` dosyası ve abonelik bağlantısı; Calendarific'ten resmî tatiller derse denk gelirse çıkarılır | `/takvim` |
| Seçmeli ders önerisi (yapay zekâ) | Google Gemini önerir ve gerekçe yazar; kod her öneriyi doğrular; hata olursa kural tabanlı yedek | `/oneri` |
| Program karşılaştırma | En fazla 4 alternatif; 6 ölçüt ve puanla en iyi programı işaretler; tek tıkla asıl program yapar | `/karsilastir` |
| Ders yükü ve ilerleme raporu | Günlük yük grafiği, iş yükü, mezuniyet %, GNO, bildirimler; CSV ve PDF dışa aktarma | `/rapor` |
| Yönetim | Ders/şube ekleme-silme (aynı hoca aynı saatte iki derste olamaz), yapay zekâ istek günlüğü | `/yonetici/katalog`, `/yonetici/ai-gunlugu` |

**Teknolojiler:** Python 3.12 · Flask 3.1 · SQLite · Jinja şablonları · HTML/CSS (SVG grafik) · gunicorn · Render ·
Calendarific API · Google Gemini API · `unittest` + `coverage`

---

## Kurulum (yerel bilgisayar)

**Gerekenler:** Python 3.12 ve Git. Harici API anahtarları **isteğe bağlıdır**; yoksa uygulama yedek yolla çalışır
(takvim tatilsiz oluşturulur, öneri kural tabanlı yapılır).

### Windows (PowerShell)
```powershell
git clone https://github.com/filizdemez0-coder/akilli-ders-programi.git
cd akilli-ders-programi
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1          # "betik çalıştırma kapalı" hatasında: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt
python backend/app.py
```

### macOS / Linux
```bash
git clone https://github.com/filizdemez0-coder/akilli-ders-programi.git
cd akilli-ders-programi
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python backend/app.py
```

Tarayıcıda **http://127.0.0.1:5000** adresini açın. Veritabanı (`database/proje.db`) yoksa ilk açılışta tablolar ve örnek
veriler kendiliğinden oluşturulur. Elle sıfırdan kurmak için: `python init_db.py`.

**Örnek hesaplar** (yalnızca yerel / varsayılan kurulum): öğrenci `ogrenci` / `123456` · yönetici `admin` / `admin123`

### Ortam değişkenleri
Değerler **koda ve depoya yazılmaz**. Yerelde terminalde tanımlanır, canlıda Render → *Environment* bölümüne girilir.
Örnek dosya: `.env.example` (gerçek değer içermez).

| Değişken | Gerekli mi | Açıklama |
|---|---|---|
| `GIZLI_ANAHTAR` | Canlıda **evet** | Oturum çerezlerini imzalar. Render otomatik üretir; canlıda yoksa her açılışta rastgele üretilir |
| `CANLI_ORTAM` | Canlıda `1` | Güvenli çerez (HTTPS), vekil sunucu ayarı, hata ayıklama kapalı |
| `YONETICI_PAROLASI` | Canlıda önerilir | İlk kurulumda yönetici parolası; tanımlıysa giriş sayfasında `admin123` ipucu gösterilmez |
| `TATIL_API_ANAHTARI` | Hayır | Calendarific resmî tatil API anahtarı |
| `GEMINI_API_KEY` | Hayır | Google AI Studio'dan ücretsiz Gemini anahtarı (seçmeli ders önerisi) |
| `GEMINI_MODEL` | Hayır | Varsayılan `gemini-3.8-flash`; yoğunlukta `gemini-3.5-flash-lite` denenir |
| `VERITABANI_YOLU` | Hayır | Veritabanı dosyasının yolu (testler geçici bir yol verir) |
| `PORT` | Hayır | Yerelde 5000; Render kendisi verir |

PowerShell'de geçici tanımlama: `$env:GEMINI_API_KEY="anahtarınız"` · macOS/Linux: `export GEMINI_API_KEY=anahtarınız`

---

## Testler

```bash
python -m unittest discover tests -v                                        # 87 test
pip install -r requirements-dev.txt                                         # kapsam aracı (bir kez)
python -m coverage run -m unittest discover tests && python -m coverage report   # kapsam %93
```
Testler geçici bir veritabanı kullanır, `proje.db`'ye dokunmaz ve gerçek API'lere gitmez.
Ayrıntılar: [`docs/TEST_RAPORU.md`](docs/TEST_RAPORU.md) · bulunan ve düzeltilen hatalar: [`docs/HATA_KAYITLARI.md`](docs/HATA_KAYITLARI.md)

---

## Proje yapısı

```
backend/
  app.py            Flask uygulaması: rotalar, oturum, yetki, iş kuralları
  sayfalar.py       Jinja HTML şablonları (ortak menü, tüm sayfalar, yazdırma görünümü)
  sema.py           Veritabanı şeması yükseltmeleri ve örnek veriler
  db_manager.py     Veritabanı yolu ve bağlantı
  cakisma.py        Zaman aralığı ve çakışma algoritması (saf fonksiyonlar)
  takvim.py         iCalendar (.ics) üretimi + Calendarific tatil API'si
  oneri.py          Seçmeli ders önerisi: aday eleme, istem, Gemini, doğrulama, yedek
  karsilastirma.py  Program karşılaştırma ölçütleri ve puanlama
  rapor.py          Ders yükü, mezuniyet ilerlemesi, bildirimler, CSV
tests/              87 test (birim, entegrasyon, uçtan uca, final duman testi) + yardimci.py
docs/               Teknik dokümantasyon, test raporu, hata kayıtları, sözlü hazırlık, diyagram kaynakları
database/           ER diyagramı (proje.db yerelde oluşur, depoya gönderilmez)
init_db.py          Veritabanını sıfırdan kurar
render.yaml, Procfile, requirements.txt, .python-version   Dağıtım ayarları
```

## Dağıtım (Render)
1. GitHub deposunu Render'a bağlayın → **New → Blueprint** → `render.yaml` okunur (Python 3.12, gunicorn, `/saglik` sağlık kontrolü).
2. *Environment* bölümüne `TATIL_API_ANAHTARI`, `GEMINI_API_KEY` ve önerilen `YONETICI_PAROLASI` değerlerini girin.
   `GIZLI_ANAHTAR` otomatik üretilir.
3. `main` dalına her `git push` sonrası Render yeni sürümü kendiliğinden yayına alır.
   Kontrol: `https://<adres>/saglik` → `{"durum": "ok", "surum": "1.0.0", ...}`

**Not:** Ücretsiz planda kalıcı disk yoktur; her yeni dağıtımda veritabanı örnek verilerle yeniden oluşturulur
(sonradan eklenen hesaplar ve dersler silinir).

## Güvenlik özeti
Parolalar özetlenerek saklanır · parametreli SQL (SQL enjeksiyonuna karşı) · Jinja otomatik kaçış (XSS'e karşı) ·
değiştiren işlemler yalnızca POST · rol ve sahiplik kontrolü (403) · giriş deneme sınırı (429) · HttpOnly/SameSite çerez ·
API anahtarları yalnızca ortam değişkeninde · CSV'de formül enjeksiyonu koruması · yapay zekâya kişisel veri gönderilmez.

## Dokümantasyon
| Belge | İçerik |
|---|---|
| [`docs/TEKNIK_DOKUMANTASYON.md`](docs/TEKNIK_DOKUMANTASYON.md) | Mimari, modüller, rotalar (API), veri modeli, hata yönetimi |
| [`docs/TEST_RAPORU.md`](docs/TEST_RAPORU.md) · [`docs/HATA_KAYITLARI.md`](docs/HATA_KAYITLARI.md) | Test piramidi, kapsam, ayıklanan hatalar |
| [`docs/HAFTALIK_GELISIM.md`](docs/HAFTALIK_GELISIM.md) · [`CHANGELOG.md`](CHANGELOG.md) | Hafta hafta yapılanlar, sürüm geçmişi |
| [`docs/AI_KULLANIM_GUNLUGU.md`](docs/AI_KULLANIM_GUNLUGU.md) | Geliştirmede yapay zekâ kullanımı |
| [`docs/DEMO_SENARYOSU.md`](docs/DEMO_SENARYOSU.md) · `docs/SOZLU_HAZIRLIK*.md` | Final savunma demosu (10 dk), sözlü sınav notları |
| `database/er_diyagrami.png` · `docs/mimari.png` | ER ve mimari diyagramları |
