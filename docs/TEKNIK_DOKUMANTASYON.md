# Teknik Dokümantasyon (v1.0.0 — final)

## 1. Mimari

Uygulama **katmanlı bir Flask monolitidir**: tek bir süreç, sunucu tarafında üretilen HTML (Jinja), tek bir SQLite dosyası.
İş mantığı veritabanından bağımsız **saf fonksiyonlara** ayrıldığı için doğrudan birim testiyle sınanabilir.

```mermaid
flowchart LR
  T[Tarayıcı] -- HTTP --> R[app.py<br/>rotalar · oturum · yetki · iş kuralları]
  R --> S[sayfalar.py<br/>Jinja şablonları]
  R --> M[Saf modüller<br/>cakisma · karsilastirma · rapor · oneri · takvim]
  R --> D[(SQLite<br/>db_manager · sema)]
  M -- HTTPS --> C[Calendarific API]
  M -- HTTPS --> G[Google Gemini API]
```

| Katman | Dosyalar | Sorumluluk |
|---|---|---|
| Sunum | `sayfalar.py` | HTML şablonları, ortak menü, CSS (telefon görünümü, yazdırma/PDF görünümü) |
| Uygulama | `app.py` | URL rotaları, oturum, rol/sahiplik kontrolü, form doğrulama, iş kuralları, yanıt üretme |
| İş mantığı | `cakisma.py`, `karsilastirma.py`, `rapor.py`, `oneri.py`, `takvim.py` | Hesaplama ve kurallar; veritabanı bilmez |
| Veri | `db_manager.py`, `sema.py`, `init_db.py` | Bağlantı, şema oluşturma/yükseltme, örnek veriler |

**Bir isteğin yolu (örnek: ders ekleme):** `POST /program/ekle/12` → `@giris_gerekli` oturumu kontrol eder → şube var mı (K1)
→ aynı ders var mı (K2) → AKTS ≤ 30 mu (K3) → `cakisma.yeni_oturum_cakismalari()` (K4) → çakışma varsa uyarı sayfası,
yoksa `INSERT INTO ProgramDersleri` → mesaj ile `/dersler`'e yönlendirme.

## 2. Modüller

| Modül | Temel fonksiyonlar | Not |
|---|---|---|
| `cakisma.py` | `dakikaya_cevir`, `zaman_araligi_dogrula`, `ortusme_dakikasi`, `cakisma_turu`, `yeni_oturum_cakismalari`, `program_cakismalari` | Bitiş saati hariç: 09–11 ile 11–12 çakışmaz. Program taraması sweep-line |
| `takvim.py` | `resmi_tatiller`, `donem_tatilleri`, `ders_tarihleri`, `ics_olustur` | RFC 5545 (RRULE haftalık, EXDATE tatil); API için 5 sn zaman aşımı, 24 sa önbellek, hata sonrası 5 dk bekleme |
| `oneri.py` | `adaylari_hazirla`, `istem_olustur`, `gemini_cagir`, `ai_yanitini_dogrula`, `kural_tabanli_oneri`, `oneri_uret` | Kod aday listesini önceden eler; Gemini'ye JSON şeması verilir; her öneri kodla doğrulanır; hata → kural tabanlı yedek |
| `karsilastirma.py` | `olcutleri_hesapla`, `gecerlilik_hatalari`, `puanla`, `karsilastir`, `en_iyi_aciklamasi` | Puan = 3·ilgi + 2·boş gün − yoğun gün dk/120; geçersiz program puanlanmaz |
| `rapor.py` | `yuk_ozeti`, `ilerleme_hesapla`, `not_kaydi_dogrula`, `bildirimler`, `ozet_metni`, `csv_satirlari` | İş yükü = AKTS·25/14; mezuniyet 120 AKTS; tekrar alınan derste son not |

## 3. Rotalar (HTTP API)

Tüm sayfalar HTML döndürür; `/saglik` JSON, `.ics` ve `.csv` dosya döndürür. Veriyi değiştiren her işlem **POST**'tur.

| Yöntem | Adres | Erişim | Açıklama |
|---|---|---|---|
| GET | `/saglik` | Herkes | `{"durum","surum","ders_sayisi"}` — Render sağlık kontrolü |
| GET | `/` | Herkes | Tanıtım sayfası (girişliyse panele yönlendirir) |
| GET/POST | `/kayit`, `/giris` | Herkes | Kayıt, giriş (5 hatalı denemede 5 dk kilit → 429) |
| GET | `/cikis` | Giriş | Oturumu sonlandırır |
| GET | `/panel` | Giriş | Özet, haftalık ızgara, kısayollar |
| GET | `/dersler` | Giriş | Katalog + programım |
| POST | `/program/ekle/<sube_id>` | Giriş | K1–K4; çakışmada uyarı, `zorla=1` ile yine de ekleme |
| POST | `/program/sil/<kayit_id>` | Giriş + sahip | 403 başkasının kaydı |
| POST | `/program/kaydet` | Giriş | Boş/çakışmalı program kaydedilemez; paylaşım kodu üretir |
| GET | `/paylas/<kod>` | Herkes | Kaydedilmiş programın salt okunur görünümü (yoksa 404) |
| GET | `/takvim` · `/takvim/program.ics` | Giriş | Takvim sayfası · `.ics` indirme |
| GET | `/paylas/<kod>/takvim.ics` | Herkes | Takvim aboneliği |
| GET/POST | `/oneri` | Giriş | `islem=profil` profil kaydı · `islem=oneri` öneri (15 sn bekleme) |
| GET | `/karsilastir` | Giriş | Karşılaştırma tablosu |
| POST | `/karsilastir/yeni` · `/sil/<id>` · `/uygula/<id>` | Giriş + sahip | Alternatif oluştur / sil / asıl program yap |
| GET | `/rapor` · `/rapor.csv` | Giriş | Rapor sayfası · CSV dışa aktarma |
| POST | `/rapor/ders-ekle` · `/rapor/ders-sil/<id>` | Giriş + sahip | Tamamlanan ders |
| GET/POST | `/yonetici/katalog` | Yönetici | Ders/şube ekleme-silme (öğrenciye 403) |
| GET | `/yonetici/ai-gunlugu` | Yönetici | Yapay zekâ istem/yanıt günlüğü |

## 4. Veri modeli
ER diyagramı: `database/er_diyagrami.png` (kaynak `docs/er.mmd`).

| Tablo | İlişki | Önemli kısıtlar |
|---|---|---|
| `Kullanici` | 1─1 `Ogrenci` | `KullaniciAdi`, `Eposta` UNIQUE; `ParolaHash` |
| `Ogrenci` | 1─1 `Program`, 1─N `AlternatifProgram`, 1─N `TamamlananDers`, 1─N `AlanBasarisi` | `IlgiAlanlari` |
| `Ders` | 1─N `Sube` | `DersKodu` UNIQUE; `Secmeli`, `Alan` |
| `Sube` | N─N `Program` (`ProgramDersleri`), N─N `AlternatifProgram` (`AlternatifDersleri`) | `Gun`, `Saat`, `BitisSaati` |
| `ProgramDersleri` | köprü | UNIQUE(ProgramId, SubeId) |
| `AlternatifProgram` / `AlternatifDersleri` | Hafta 11 | UNIQUE(OgrenciId, Ad); ON DELETE CASCADE |
| `TamamlananDers` | Hafta 12 | AKTS 1–30, harf notu listesi CHECK; UNIQUE(OgrenciId, DersKodu, Donem) |
| `AiGunlugu`, `Ayar` | — | Yapay zekâ kayıtları; örnek veri sürümü |

**Şema yükseltme:** `sema.sema_guncelle()` her açılışta eksik sütun/tabloyu `ALTER TABLE` / `CREATE TABLE IF NOT EXISTS`
ile ekler; mevcut veri silinmez. Örnek veri paketleri `Ayar.OrnekVeriSurumu` ile yalnızca bir kez eklenir.

## 5. Hata yönetimi
| Durum | Davranış |
|---|---|
| Form hatası | Sayfa, nedenini söyleyen mesajla tekrar gösterilir; veri kaydedilmez |
| Yetkisiz | Giriş yoksa `/giris`'e yönlendirme (302); yetki/sahiplik yoksa 403; olmayan kayıt 404 |
| Kaba kuvvet | 5 hatalı giriş → 429 |
| Calendarific hatası (anahtar yok/geçersiz, 429, zaman aşımı, bozuk JSON) | Takvim tatilsiz oluşturulur, sayfada "API kullanılamıyor" rozeti ve nedeni |
| Gemini hatası (anahtar, 429, 503, zaman aşımı, bozuk/geçersiz yanıt) | Önce yedek model, sonra kural tabanlı öneri; nedeni AI günlüğüne yazılır |
| Veritabanı kısıtı ihlali | `IntegrityError` yakalanır, kullanıcıya mesaj gösterilir |

## 6. Güvenlik
Parola özeti (`werkzeug`, PBKDF2-SHA256 + salt) · parametreli SQL · Jinja otomatik kaçış · POST-yalnızca değişiklik ·
`@giris_gerekli` / `@yonetici_gerekli` ve sahiplik sorguları · oturum 30 dk, HttpOnly, SameSite=Lax, canlıda Secure ·
`GIZLI_ANAHTAR` yoksa canlıda rastgele anahtar · `YONETICI_PAROLASI` ile canlıda varsayılan yönetici parolası devre dışı ·
API anahtarları yalnızca ortam değişkeninde (depo geçmişi tarandı, anahtar yok) · CSV formül enjeksiyonu koruması ·
yapay zekâya ad/numara/e-posta gönderilmez · kullanıcı adı büyük/küçük harf duyarsız tekil (H-13-3).
**Bilinen sınırlama:** CSRF belirteci yok (SameSite=Lax çerez kısmen korur); `/cikis` GET ile çalışır.

## 7. Erişilebilirlik ve arayüz (Hafta 14)
`lang="tr"` · "İçeriğe geç" bağlantısı · menüde `aria-current="page"` ve `aria-label` · klavye odağı için belirgin çerçeve
(`:focus-visible`) · tüm form alanlarının etiketi var · grafiklerde `role="img"` + `aria-label` ve sayısal tablo karşılığı ·
renk tek başına anlam taşımaz (rozet metni) · telefonda menü iki satıra iner (tüm sayfalar görünür) · `prefers-reduced-motion`.

## 8. Dağıtım
`render.yaml` (Blueprint): Python 3.12.7, `pip install -r requirements.txt`, gunicorn 1 işçi × 4 iş parçacığı, sağlık kontrolü
`/saglik`. Ücretsiz planda disk kalıcı değildir: her dağıtımda veritabanı `init_db.veritabanini_kur()` ile örnek verilerden
yeniden kurulur. Kalıcı veri için Render kalıcı disk ya da PostgreSQL gerekir (ileride).

## 9. Mimari kararlar (artı / eksi)

| Karar | Neden seçtim (artı) | Bedeli (eksi) | Ne zaman değiştirirdim |
|---|---|---|---|
| **Flask monolit** (tek uygulama, tek süreç) | Az kod, öğrenmesi kolay, tek komutla çalışır, tek yerde hata ayıklanır | Büyüdükçe `app.py` şişiyor (1000+ satır); parçaları ayrı ölçeklenemez | `app.py`'yi Flask *Blueprint*'lere bölerdim (öğrenci, yönetici, rapor…) |
| **Sunucu tarafı HTML (Jinja)**, ayrı ön yüz yok | JavaScript çatısı yok; sayfa hızlı açılır; otomatik XSS kaçışı | Sayfa her işlemde yeniden yüklenir; mobil uygulama için ayrı API gerekir | Mobil uygulama gerekirse JSON API eklerdim |
| **SQLite** | Kurulum yok, tek dosya, testlerde geçici veritabanı | Aynı anda çok yazmada kilitlenir; Render ücretsiz planda disk kalıcı değil | Çok kullanıcıda **PostgreSQL** |
| **İş mantığı saf fonksiyonlarda** (`cakisma`, `karsilastirma`, `rapor`) | Veritabanısız birim testi; aynı kod sayfada, CSV'de ve testte | Veriyi fonksiyona uygun biçime çevirme kodu gerekiyor | Değiştirmezdim |
| **Yapay zekâ yalnızca öneride, sonuç kodla doğrulanıyor** | Uydurma ders/çakışma öğrenciye ulaşmaz; AI çökse de öneri gelir | Ek doğrulama kodu; model her şeyi seçemez | Değiştirmezdim |
| **Karşılaştırma ve rapor için yapay zekâ değil formül** | Her seferinde aynı ve açıklanabilir sonuç; ücretsiz, hızlı | Formül ağırlıkları benim seçimim, kişiye uyarlanmıyor | Ağırlıkları öğrencinin seçmesine izin verirdim |
| **Harici API'ler isteğe bağlı** (yedek yol) | Anahtar yoksa ya da servis çökerse uygulama çalışmaya devam eder | İki yol (API + yedek) test edilmeli | Değiştirmezdim |
| **Render ücretsiz plan** | Ücretsiz, GitHub'a her gönderimde otomatik yayın | 15 dk boşta uyur; disk kalıcı değil | Ücretli plan + kalıcı disk/PostgreSQL |

## 10. Ölçeklendirme yol haritası
Bugünkü hâli bir bölüm (yüzlerce öğrenci) için yeterli. Bütün bir üniversite (on binlerce öğrenci, kayıt haftasında aynı anda) için sırasıyla:

1. **Veritabanı:** SQLite → PostgreSQL (eşzamanlı yazma, kalıcı veri, yedekleme). Sorgular zaten parametreli SQL; değişiklik az.
2. **Uygulama sunucusu:** gunicorn işçi sayısını artırmak, birden çok sunucu + yük dengeleyici. Oturum çerezde olduğu için sunucular durumsuz; ölçeklemeye hazır.
3. **Önbellek:** Katalog ve resmî tatiller nadiren değişir → Redis önbelleği (tatiller bugün de 24 saat bellekte önbellekleniyor).
4. **Ağır işleri arka plana almak:** Yapay zekâ önerisi 5–20 saniye sürebilir → iş kuyruğu (Celery/RQ); öğrenci beklemez, sonuç hazır olunca görür.
5. **Kod yapısı:** `app.py`'yi Blueprint'lere bölmek; giriş deneme sayacını bellekten Redis'e taşımak (çok sunucuda ortak sayaç).
6. **Gözlemleme:** `/saglik` zaten var; yanıt süresi ve hata oranı izleme (log toplama, uyarı).

## 11. Sürüm geçmişi (özet)
| Sürüm | Hafta | Modül |
|---|---|---|
| v0.8.0 | 8 | Vize ara sürümü: kullanıcı, katalog, program oluşturucu, çakışma tespiti |
| v0.10.x | 9–10 | Takvim (.ics + Calendarific), yapay zekâ seçmeli ders önerisi (Gemini) |
| v0.11.0 | 11 | Program karşılaştırma |
| v0.12.x | 12 | Ders yükü ve ilerleme raporu, CSV/PDF |
| v0.13.0 | 13 | Test ve hata ayıklama (3 hata düzeltildi) |
| v0.14.0 | 14 | Dokümantasyon, erişilebilirlik, dağıtım hazırlığı |
| **v1.0.0** | **15** | **Final sürüm**: son entegrasyon doğrulaması (tüm sayfalar ve bağlantılar), final dokümantasyon, savunma demosu |
