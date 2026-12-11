# Sözlü Hazırlık — Hafta 12 (Raporlama: Ders Yükü ve İlerleme Raporu)

> Önce bir kez çalıştır: `python -m unittest tests.test_rapor -v` (11 test). Canlı sitede **Rapor** sayfasını aç.
> Demo için "Tamamlanan dersler" bölümüne 3-4 ders gir (bir tanesi FF, sonra aynı dersi başka dönemde CC olarak gir).

**Tek cümlelik özet:** Rapor sayfası öğrencinin bu dönemki ders yükünü (AKTS, saat, gün gün yük) ve mezuniyete ne kadar
yaklaştığını (geçilen AKTS, GNO) hesaplıyor, bunları grafikle gösteriyor, sorun varsa bildirim veriyor ve CSV olarak indirtiyor.

---

## 1) Ders yükünü nasıl hesapladın?
`backend/rapor.py` → `yuk_ozeti()` (satır 45). Ders Programım'daki şubelerden:
- **Günlük yük:** her şubenin süresi (bitiş − başlangıç, dakika) kendi gününe eklenir.
- **Haftalık ders saati:** tüm sürelerin toplamı ÷ 60.
- **AKTS ve kredi:** her ders **bir kez** sayılır; bir dersin iki oturumu olsa da AKTS'si iki kez eklenmez.
- **Tahmini iş yükü = AKTS × 25 saat ÷ 14 hafta.** Bologna sisteminde 1 AKTS yaklaşık 25 saat emek demek
  (ders + ödev + kendi çalışma). Dönem 14 hafta.

**Elle örnek:** 11 AKTS → 11 × 25 ÷ 14 = **19,6 saat/hafta**. Ekranda 4 saat ders görünür ama gerçek iş yükü 19,6 saattir.

## 2) İlerlemeyi nasıl gösterdin?
`ilerleme_hesapla()` (satır 91), veri: `TamamlananDers` tablosu (öğrenci geçmiş derslerini giriyor).
- **Mezuniyet % = geçilen AKTS ÷ 120 × 100** (önlisans: 4 dönem × 30 AKTS).
- **Bu dönemle birlikte %:** bu dönemi geçerse ulaşacağı yüzde; çubukta açık mavi kısım.
- **Kalan dönem:** kalan AKTS ÷ 30, yukarı yuvarlanır.
- **GNO = Σ(not katsayısı × AKTS) ÷ Σ AKTS** (AA=4, BA=3,5 … DD=1, FD=0,5, FF=0).

**Elle örnek:** BIL101 AA (6 AKTS), MAT101 CC (4), FIZ101 FF (5)
→ Geçilen: 6 + 4 = **10 AKTS** (FF geçilmiş sayılmaz) → 10 ÷ 120 = **%8,3**
→ GNO = (4·6 + 2·4 + 0·5) ÷ 15 = 32 ÷ 15 = **2,13**

👉 Göster: Rapor sayfasındaki yeşil/mavi ilerleme çubuğu ve altındaki dönem tablosu.

## 3) Hangi metrikleri neden seçtin?
| Metrik | Neden |
|---|---|
| Bu dönem AKTS / 30 | Dönem sınırı kuralı; sınıra yaklaşınca uyarı |
| Haftalık ders saati | Öğrencinin okulda geçirdiği süre |
| Tahmini iş yükü | Ders saati tek başına yanıltıcı; asıl yükü AKTS gösterir |
| En yoğun gün / boş günler | Haftanın dengesi; 6 saati aşan gün yorucu |
| Mezuniyet % ve kalan dönem | Öğrencinin en çok merak ettiği soru: "Ne zaman mezun olurum?" |
| GNO | 2,00 altı koşullu geçişi etkiler; uyarı veriyor |

Sınır değerleri dosyanın başında sabit (satır 27–33), değiştirmek kolay.

## 4) Görseli hangi veriden ürettin?
- **Günlük yük grafiği:** `yuk_ozeti()`'nin `gun_dk` sözlüğünden (gün → dakika). Grafiği sunucu **SVG** olarak çiziyor
  (`backend/sayfalar.py`, `RAPOR` şablonu, satır 866). Çubuk yüksekliği = dakika ÷ ölçek. Ölçek en az 8 saat, böylece
  1 saatlik gün devasa görünmüyor (**yanıltıcı görsel** önlendi). Kırmızı kesik çizgi = 6 saat sınırı; sınırı aşan gün kırmızı.
- **İlerleme çubuğu:** `ilerleme_hesapla()`'nın `yuzde` ve `planli_yuzde` değerlerinden.
- **Dönem tablosu:** toplulaştırma sorgusu → `SELECT Donem, COUNT(*), SUM(AKTS) … GROUP BY Donem` (`app.py` satır 944).
- Sayfa ve CSV **aynı fonksiyondan** (`rapor_verisi`, `app.py` satır 934) beslendiği için ikisi hep aynı sayıları gösterir.

## 5) Yanlış/eksik veri sonucu nasıl etkiler?
Yanlış veri yanlış rapor demek; bu yüzden üç önlem var:
1. **Girişte reddetme** — `not_kaydi_dogrula()` (satır 73): AKTS 1–30 olmalı, harf notu listede olmalı, kod ve dönem boş
   olamaz. Örneğin AKTS 0 girilirse kayıt hiç oluşmaz. Veritabanında da `CHECK` kısıtları var (`sema.py` satır 111).
2. **Tutarlılık** — Ders katalogdaysa AKTS **katalogdan** alınır (`app.py` satır 979). Öğrenci MAT101'i 29 AKTS diye giremez.
   Aynı ders aynı dönemde iki kez girilemez.
3. **Sessizce yok saymama** — Tekrar alınan derste yalnızca son not sayılır. Eski kayıt silinmez; tabloda soluk görünür,
   "sayılmadı (tekrar alındı)" yazar ve bir bildirim çıkar. Hiç ders girilmemişse GNO "—" gösterilir, 0 değil.

**Örnek:** FIZ101 FF girip sonra CC girmezsem mezuniyet %'si düşük kalır ve "FIZ101 dersinden kaldınız" uyarısı çıkar.
Program kaydedilmemişse "Programınız kaydedilmemiş" uyarısı çıkar; çakışma varsa rapordaki saatlerin gerçekte
uygulanamayacağı yazar.

---

## Hocaya gösterim sırası (5–6 dakika)
1. **Canlı site → Rapor** (1 dk): özet metni, 4 kutu (AKTS, ders saati, iş yükü, mezuniyet), günlük yük grafiği.
2. **Bildirimler** (30 sn): "kaydedilmemiş", "kaldınız", "tekrar alınan" uyarıları.
3. **Yanlış veri** (1 dk): AKTS'ye 0 yazıp Ekle → kırmızı hata; aynı dersi aynı döneme tekrar ekle → "zaten kayıtlı".
4. **CSV olarak indir** ve **🖨 PDF olarak kaydet** (30 sn): CSV'yi Excel'de aç; PDF'te menü/düğme yok, başta öğrenci adı ve rapor tarihi var.
5. **VS Code → `backend/rapor.py`** (1,5 dk): satır 27–38 (sabitler, not katsayıları), 45 (`yuk_ozeti`), 91 (`ilerleme_hesapla`).
6. **Terminal** (30 sn): `python -m unittest discover tests -v` → 63 test OK.

## Sık yapılan hatalar → bende nasıl önlendi
- **Yanıltıcı görsel** → grafik ölçeği en az 8 saat, eksen etiketli, 0'dan başlıyor.
- **Yanlış toplulaştırma** → AKTS'de her ders bir kez; tekrar alınan derste son not; `GROUP BY Donem`.
- **Eksik veriyi göz ardı etmek** → giriş doğrulaması, "sayılmadı" etiketi, GNO yoksa "—".

## Yapay zekâ bu hafta nerede?
Ders paketi yapay zekâyı "özet metni ve görselleştirme seçenekleri" için öneriyor. Grafik türünü (günlük yük için çubuk,
ilerleme için yığılmış çubuk) ve özet cümlesinin kalıbını yapay zekâyla tartıştım. Çalışma anında özet metnini **kod**
üretiyor (`ozet_metni()`, satır 151): aynı veriye her zaman aynı metin, sayı uydurma riski yok.
