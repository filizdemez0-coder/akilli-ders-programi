# Sürüm Notları (CHANGELOG)

Bu proje **anlamsal sürümleme** (Semantic Versioning, `MAJOR.MINOR.PATCH`) kullanır:

- **MAJOR** (1.x.x): geriye uyumsuz büyük değişiklik. Proje henüz geliştirme aşamasında olduğu için `0`.
- **MINOR** (x.8.x): yeni özellik / modül eklendiğinde artar. Ders haftasıyla eşleştirildi (Hafta 8 → `0.8`).
- **PATCH** (x.x.1): yalnızca hata düzeltmesi yapıldığında artar.

Ara sürümler Git etiketiyle (tag) işaretlenir: `git tag -a v0.8.0 -m "..."`.
Uygulamanın çalışan sürümü `/saglik` adresinde ve sayfa altında görünür.

---

## [1.0.0] — 2026-12-17 · Final sürüm (Hafta 15)
- **Son entegrasyon doğrulaması:** `tests/test_final.py` (4 duman testi). Öğrenci, yönetici ve giriş yapmamış ziyaretçi için
  uygulamadaki her sayfa açılıyor ve sayfalardaki tüm iç bağlantılar (menü, kısayollar, düğmeler, CSV, .ics, paylaşım) takip
  ediliyor; hiçbiri 404/500 vermiyor. Toplam 87 test, kapsam %93.
- **Final dokümantasyon:** teknik dokümana mimari kararların artı/eksileri, ölçeklendirme yol haritası ve sürüm geçmişi eklendi;
  demo senaryosu 10 dakikalık final savunmasına göre yeniden yazıldı (`docs/DEMO_SENARYOSU.md`); final sözlü hazırlık
  (`docs/SOZLU_HAZIRLIK_H15.md`).
- Sürüm `1.0.0` olarak etiketlendi (`v1.0.0`). Kodda işlev değişikliği yapılmadı ("son gün büyük değişiklik yapma").

## [0.14.0] — 2026-12-11 · Dokümantasyon, arayüz iyileştirme ve dağıtım hazırlığı
- **README yeniden yazıldı:** özellikler, Windows/macOS kurulumu, ortam değişkenleri tablosu, testler, proje yapısı, dağıtım,
  güvenlik özeti. Haftalık notlar `docs/HAFTALIK_GELISIM.md`'ye taşındı. Kurulum adımları temiz bir klasörde birebir denendi.
- **Teknik dokümantasyon** (`docs/TEKNIK_DOKUMANTASYON.md`): mimari diyagramı, katmanlar, modüller, 26 rotanın HTTP API tablosu,
  veri modeli, hata yönetimi, güvenlik, erişilebilirlik, dağıtım.
- **Ortam değişkenleri:** `.env.example` (değer içermez). Yeni `YONETICI_PAROLASI`: canlıda ilk kurulumda yönetici parolası
  ortam değişkeninden alınır; tanımlıysa giriş sayfasındaki `admin123` ipucu gizlenir.
- **Gizli bilgi:** depo geçmişi API anahtarı için tarandı (yok). `database/proje.db` (test hesaplarının parola özetleri) depodan
  çıkarıldı ve `.gitignore`'a eklendi; uygulama veritabanını ilk açılışta kendisi oluşturur.
- **Arayüz/erişilebilirlik:** telefonda üst menü iki satıra iner (önceden Rapor, Karşılaştır, Takvim ekran dışında kalıyordu);
  44 form alanı etikete bağlandı (`label for`/`aria-label`); "İçeriğe geç" bağlantısı; menüde `aria-current`; belirgin klavye
  odağı (`:focus-visible`); `prefers-reduced-motion`. Panele Karşılaştır, Rapor ve Takvim kısayolları eklendi.
- 4 yeni test (`tests/test_arayuz.py`): etiket denetimi, menü erişilebilirliği, yönetici parolası, depoda gizli anahtar yok. Toplam 83.

## [0.13.0] — 2026-12-11 · Test ve hata ayıklama
- Kod kapsamı ölçüldü (`coverage`, `.coveragerc`, `requirements-dev.txt`): %91 → %92.
- `tests/test_sinir_ve_hata.py` (15 test): tam 30 AKTS kabul / 33 ret, ardışık dersler çakışmaz, aynı dersin iki şubesi,
  olmayan şube (404), boş program, giriş yapmadan erişim, kayıt sınırları, katalog doğrulaması, en fazla 4 alternatif, bozuk sayısal girdi.
- `tests/test_uctan_uca.py`: kayıt → program → çakışma → kaydet → paylaş → takvim → öneri → karşılaştır → rapor → CSV → çıkış.
- **Düzeltilen hatalar** (ayrıntı: `docs/HATA_KAYITLARI.md`):
  - H-13-2: "Önceki program" adında alternatif varken **Asıl program yap** 500 hatası veriyordu (UNIQUE ad çakışması) → boş ad seçiliyor.
  - H-13-3: "ali" kayıtlıyken "ALI" kaydolabiliyordu → kullanıcı adı büyük/küçük harf duyarsız tekil.
  - H-13-1: Rapor özetinde yanlış Türkçe ek ("0'ini", "4'ini") → cümle yeniden yazıldı.
- Her hata için regresyon testi; düzeltmeler geri alındığında 3 testin de başarısız olduğu doğrulandı.
- `docs/TEST_RAPORU.md` (test piramidi, kapsam tablosu), `docs/HATA_KAYITLARI.md` (bilinen/düzeltilen hata listesi). Toplam 79 test.

## [0.12.1] — 2026-12-11 · Rapor PDF olarak kaydedilebiliyor
- Rapor sayfasına **🖨 PDF olarak kaydet** düğmesi eklendi (tarayıcının yazdırma → "PDF olarak kaydet" özelliği; ek kütüphane yok).
- Yazdırma görünümü (`@media print`): menü, bildirim mesajları, formlar, düğmeler ve alt bilgi gizlenir; A4 sayfa, grafik renkleri korunur,
  kartlar sayfa arasında bölünmez. PDF'in başına öğrenci adı, rapor tarihi ve sürüm yazılır.

## [0.12.0] — 2026-12-11 · Raporlama: Ders yükü ve ilerleme raporu
- Yeni sayfa **Rapor** (`/rapor`): bu dönemin ders yükü, mezuniyet ilerlemesi, bildirimler ve kısa özet metni.
- Ders yükü (`backend/rapor.py`): gün gün ders dakikası, haftalık ders saati, AKTS/kredi (her ders bir kez),
  tahmini haftalık iş yükü (AKTS × 25 saat ÷ 14 hafta), en yoğun gün, boş günler, 6 saati aşan yoğun günler, günler arası fark.
- Grafik: günlük yük çubuk grafiği (sunucuda üretilen SVG, 6 saat sınır çizgisi) ve mezuniyet ilerleme çubuğu.
- Mezuniyet ilerlemesi: yeni `TamamlananDers` tablosu (Ogrenci 1─N). Geçilen AKTS / 120, bu dönemle tahmini ilerleme,
  kalan dönem, AKTS ağırlıklı GNO; tekrar alınan derste yalnızca son not sayılır; FD/FF/DZ geçilmiş sayılmaz.
  Toplulaştırma sorgusu (`GROUP BY Donem`) ile dönem tablosu.
- Bildirimler: AKTS sınırı/yakınlığı, çakışma, yoğun gün, dengesiz hafta, kaydedilmemiş program, düşük GNO, kalınan ders.
- Eksik/yanlış veri: ders kodu, AKTS (1–30), harf notu ve dönem doğrulanıyor; katalogdaki derste AKTS katalogdan alınıyor;
  aynı ders aynı dönemde iki kez girilemiyor; sahiplik kontrolü (403).
- Dışa aktarma: `/rapor.csv` (Türkçe Excel için `;` ayırıcı, UTF-8 BOM, formül enjeksiyonuna karşı koruma).
- 11 birim + 1 entegrasyon testi (toplam 63).

## [0.11.0] — 2026-12-10 · İleri modül: Program karşılaştırma
- Yeni sayfa **Karşılaştır** (`/karsilastir`): öğrenci mevcut programını en fazla 4 alternatif programla yan yana karşılaştırır.
- Alternatif program modeli: `AlternatifProgram` (Ogrenci 1─N) ve `AlternatifDersleri` (AlternatifProgram N─N Sube) tabloları.
  Asıl program değişmez; alternatif katalogdan şube işaretlenerek ya da mevcut program kopyalanarak oluşturulur.
- Karşılaştırma ölçütleri (`backend/karsilastirma.py`): toplam AKTS, çakışma sayısı, ders sayısı, ilgi alanı uyumu, boş gün,
  en yoğun günün süresi. Puan = 3 × ilgi uyumu + 2 × boş gün − en yoğun gün (dk) ÷ 120; en yüksek puanlı geçerli program
  **★ En iyi** olarak işaretlenir ve nedeni yazılır.
- İş kuralları: çakışmalı, AKTS sınırını aşan, aynı dersin iki şubesini içeren ya da boş program geçersizdir ve puanlanmaz;
  ad 1–40 karakter ve tekil; yalnızca sahibi görebilir/silebilir/uygulayabilir (403); yalnızca geçerli alternatif
  **asıl program yap** ile uygulanır, eski program kaybolmasın diye alternatif olarak saklanır (tek işlemde).
- Yönetici şube silince şube alternatiflerden de çıkarılır.
- 10 birim + 1 entegrasyon testi (toplam 51).

## [0.10.2] — 2026-11-20 · Gemini: yedek model ve hata ayrıntısı
- Canlıda `gemini-3.8-flash` ücretsiz katmanda art arda HTTP 503 (yoğun) ve zaman aşımı verdi → modeller sırayla deneniyor:
  birincisi 503/429/404/zaman aşımı verirse daha hafif `gemini-3.5-flash-lite` (ücretsiz) çağrılıyor. Anahtar hatası gibi
  kalıcı hatalarda ikinci model boşuna denenmiyor. Zaman aşımı model başına 20 sn.
- Google'ın hata metni (ör. `UNAVAILABLE: The model is overloaded`) AI günlüğüne yazılıyor; günlükte hangi modelin yanıt verdiği görünüyor.
- Geçersiz anahtar tespiti Google'ın gerçek hata gövdesiyle (`details[].reason = API_KEY_INVALID`) doğrulandı. 1 yeni test (toplam 40).

## [0.10.1] — 2026-11-20 · Yapay zekâ sağlayıcısı: Claude → Google Gemini (ücretsiz)
- Claude API ücretli olduğu (kredi yüklenemediği) için öneri modeli **Google Gemini API**'ye (`gemini-3.8-flash`, ücretsiz kota) taşındı.
  İstem, JSON şeması, çıktı doğrulama ve kural tabanlı yedek değişmedi; yalnızca model çağrısı (`gemini_cagir`) değişti.
- REST `generateContent` + `responseMimeType`/`responseJsonSchema`; anahtar `GEMINI_API_KEY`, `x-goog-api-key` başlığında.
  400 (`API_KEY_INVALID`), 401/403, 404 (model), 429 (ücretsiz kota), zaman aşımı, engellenen yanıt (`blockReason`),
  yarım kalan yanıt (`MAX_TOKENS`) ayrı ayrı yönetilir. `anthropic` paketi bağımlılıklardan çıkarıldı (ek paket gerekmez).
- Kural tabanlı gerekçelerde `capitalize()` ilk harf dışındakileri küçültüyordu ("Web ve mobil", "salı") → yalnızca ilk harf büyütülüyor.
- 3 yeni birim testi (toplam 39).

## [0.10.0] — 2026-11-20 · Yapay zekâ bileşeni: seçmeli ders önerisi (Git etiketi: `v0.10.0`, 0.9.0 ile birlikte yayımlandı)
### Eklenenler
- `backend/oneri.py`: kural tabanlı ön eleme → Claude API (`claude-opus-5-5`, JSON şeması ile yapılandırılmış çıktı; 0.10.1'de Gemini'ye taşındı)
  → kodla çıktı doğrulama → hata/geçersiz çıktıda kural tabanlı yedek öneri. Sayfa: `/oneri`.
- Öğrenci profili: ilgi alanları + alan not ortalamaları (`Ogrenci.IlgiAlanlari`, `AlanBasarisi` tablosu).
- `Ders.Secmeli`, `Ders.Alan` sütunları; yönetici ders eklerken tür ve alan seçer; katalogda "Seçmeli" etiketi.
- 7 örnek seçmeli ders (bazı şubeleri bilerek zorunlu derslerle çakışır).
- AI günlüğü (`AiGunlugu` tablosu, `/yonetici/ai-gunlugu`): istem, ham yanıt, doğrulama sonucu.
- Öğrenci başına 15 sn öneri sınırı; `ANTHROPIC_API_KEY` ortam değişkeni; `anthropic==2.6.0`.
- 8 birim + 3 entegrasyon testi (model yanıtı taklit edilir).

### Düzeltilen hatalar
- Örnek veriler her açılışta tamamlandığı için yöneticinin sildiği örnek dersler yeniden başlatmada geri geliyordu
  → örnek veri paketleri `Ayar.OrnekVeriSurumu` ile izleniyor, her paket yalnızca bir kez ekleniyor (regresyon testi eklendi).
- Canlıda `GIZLI_ANAHTAR` tanımlanmazsa uygulama depodaki bilinen anahtarla açılıyordu → `CANLI_ORTAM=1` iken anahtar yoksa açılışta rastgele güçlü bir anahtar üretiliyor.
- Kullanılmayan, eski şemalı `frontend/init_db.py` kopyası kaldırıldı (tek kurulum betiği: `init_db.py`).

## [0.9.0] — 2026-11-20 · Harici API entegrasyonu: takvim
- `backend/takvim.py`: programı iCalendar (`.ics`, RFC 5545) olarak dışa aktarma; haftalık tekrar (`RRULE`), saat dilimi,
  RFC kaçış ve 75 bayt satır katlama. Sayfa: `/takvim`, indirme: `/takvim/program.ics`.
- Kaydedilmiş program için takvim aboneliği: `/paylas/<kod>/takvim.ics` (Google Takvim "URL ile ekle").
- Calendarific resmî tatil API'si: derse denk gelen tatiller `EXDATE` ile çıkarılır. Anahtar `TATIL_API_ANAHTARI`
  ortam değişkeninde; 5 sn zaman aşımı; 401/403/429/bağlantı/bozuk JSON hataları ayrı ayrı yönetilir; 24 saat önbellek,
  429'da `Retry-After` kadar bekleme. API çalışmazsa takvim yine oluşturulur ve kullanıcı uyarılır.
- gunicorn zaman aşımı 60 → 90 sn (harici API çağrıları için pay). 9 birim + 1 entegrasyon testi.

## [0.8.0] — 2026-11-12 · Vize ara sürümü (Git etiketi: `v0.8.0`)

### Entegrasyon
- Tüm veritabanı bağlantıları tek veri erişim katmanından (`backend/db_manager.py`) açılıyor; veritabanı yolu tek yerde tanımlı.
- Uçtan uca entegrasyon testleri eklendi (`tests/test_entegrasyon.py`, 7 test): boş veritabanından açılış → kayıt/giriş →
  katalogdan ders ekleme → çakışma uyarısı → kaydetme engeli → çakışan dersi kaldırma → kaydet → paylaş;
  sahiplik (403), rol kontrolü (403), hatalı giriş kilidi (429), yönetici katalog kuralları. Toplam 15 test.
- Sürüm numarası uygulamaya eklendi (`SURUM`), `/saglik` yanıtında ve sayfa altında gösteriliyor.
- Demo senaryosu (`docs/DEMO_SENARYOSU.md`) ve sözlü sınav hazırlık notları (`docs/SOZLU_HAZIRLIK.md`) eklendi.

### Düzeltilen hatalar
- `db_manager.py` göreli yol (`database/proje.db`) kullandığı için proje kökü dışından çalıştırılınca
  `unable to open database file` hatası veriyordu → mutlak yol + `VERITABANI_YOLU` desteği.
- Hatalı giriş denemelerinde sınır yoktu (kaba kuvvet saldırısına açık) → aynı kullanıcı adı + IP için
  5 dakikada 5 hatalı denemede 5 dakika kilit (HTTP 429).
- Kayıtta kullanıcı adının başındaki/sonundaki boşluklar da kaydediliyordu ("  ayse  " olarak kayıt olan
  "ayse" ile giriş yapamıyordu) → boşluklar atılıyor, kullanıcı adında boşluğa izin verilmiyor, e-posta küçük harfe çevriliyor.
- Giriş yapmış kullanıcı `/giris` ve `/kayit` sayfalarını yeniden görebiliyordu → panele yönlendiriliyor.
- `with sqlite3.connect(...)` bağlantıyı kapatmadığı için uygulama açılışında ve her `/saglik` isteğinde
  bir bağlantı açık kalıyordu (testlerde `ResourceWarning`) → bağlantılar açıkça kapatılıyor.
- Panelde AKTS doluluk çubuğu sınırı aşan değerlerde taşabiliyordu → en fazla %100.

## [0.7.0] — 2026-11-01 · Çakışma tespiti + canlı dağıtım
- Zaman aralığı modeli (`Sube.BitisSaati`), çakışma algoritması (`backend/cakisma.py`), tam/kapsayan/kısmi çakışma,
  uyarı ekranı, çakışma varken kaydetme engeli, 8 birim testi.
- Render'a dağıtım: `requirements.txt`, `Procfile`, `render.yaml`, ortam değişkenleri, `/saglik`.
  Canlı adres: https://akilli-ders-programi.onrender.com
- Arayüz yenilendi (`backend/sayfalar.py`). Commit'ler: `b28897d`, `6b9bc13`.

## [0.6.0] — 2026-10-30 · Ders kataloğu ve program oluşturucu
- Katalog, program seçim akışı, iş kuralları K1–K6, sahiplik kontrolü, kaydet/paylaş, yönetici katalog yönetimi,
  şema güncelleme modülü (`sema.py`). Hafta 3–5 eksikleri (`.gitignore`, ER, mimari şema, oturum süresi). Commit: `b37ea6e`.

## [0.5.0] — 2026-10-22 · Kullanıcı yönetimi ve kimlik doğrulama
- Kayıt/giriş, parola hash, oturum, öğrenci/yönetici rolleri. Commit: `cd546b8`.

## [0.4.0] — 2026-10-16 · Veritabanı ve veri erişim katmanı
- Tablolar, ilişkiler, kısıtlar, sentetik veri, CRUD. Commit'ler: `e4b12c9`, `c765c17`.

## [0.3.0] — 2026-10-15 · Kurulum, mimari ve ER modeli
- Proje iskeleti, README, ER diyagramı.
