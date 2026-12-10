# Sözlü Hazırlık — Hafta 11 (İleri Modül: Program Karşılaştırma)

> Her cevapta ilgili dosyayı VS Code'da açıp satırı göster. Önce bir kez çalıştır:
> `python -m unittest tests.test_karsilastirma -v` (10 test) ve canlı sitede **Karşılaştır** sayfasını aç.

**Tek cümlelik özet:** Öğrenci mevcut programını en fazla 4 alternatifle yan yana karşılaştırıyor. Kod her program için
6 ölçüt hesaplıyor, kurallara uymayan programları "Geçersiz" sayıyor, geçerli olanları bir formülle puanlıyor ve en yüksek
puanlıyı **★ En iyi** olarak işaretliyor.

---

## 1) Alternatifleri neye göre karşılaştırdın?
`backend/karsilastirma.py` → `olcutleri_hesapla()` (satır 62). Her program için 6 ölçüt:

| Ölçüt | Nasıl hesaplanıyor | Neden |
|---|---|---|
| Toplam AKTS | Her ders **bir kez** sayılır | 30 AKTS sınırı (iş kuralı) |
| Çakışma sayısı | Hafta 7'deki `program_cakismalari()` | Çakışan program uygulanamaz |
| Ders sayısı | Farklı ders sayısı | Bilgi amaçlı |
| İlgi uyumu | İlgi alanıma giren ders sayısı (Hafta 10 profili) | Öğrencinin tercihi |
| Boş gün | Pzt–Cum arasında hiç dersi olmayan gün | Çalışma / iş için boş gün |
| En yoğun gün | Tek günde toplam ders süresi (dk) | Yük dengesi |

**Hocaya söyle:** "Ölçütleri öğrencinin gerçekten dikkat ettiği şeylerden seçtim: kurallar (AKTS, çakışma), ilgi alanım ve
haftanın ne kadar dengeli olduğu."

## 2) En iyi programı nasıl işaretledin?
`puanla()` (satır 97) ve `karsilastir()` (satır 103).
1. Önce **geçerlilik**: geçersiz programa puan verilmez, en iyi seçilemez.
2. Geçerli olanlara puan: **puan = 3 × ilgi uyumu + 2 × boş gün − en yoğun gün (dk) ÷ 120**
3. Puana göre sıralanır; birinci **★ En iyi** olur. Eşitlikte AKTS'si az olan, o da eşitse adı alfabetik önce olan öne geçer.
4. `en_iyi_aciklamasi()` (satır 126) nedenini cümleyle yazar → **açıklanabilirlik**.

**Elle hesaplanmış örnek** (ilgi alanı: Yazılım):

| Program | Dersler | İlgi | Boş gün | En yoğun | Puan |
|---|---|---|---|---|---|
| Mevcut | BIL101 Pzt 09–11 | 1 | 4 | 120 dk | 3·1 + 2·4 − 120/120 = **10** ★ |
| Plan B | FIZ101 Per 09–11, ING101 Pzt 11–12 | 0 | 3 | 120 dk | 0 + 6 − 1 = **5** |
| Çakışan | BIL101 Pzt 09–11, MAT101 Pzt 10–12 | — | — | — | **Geçersiz** (1 çakışma) |

**Neden bu ağırlıklar?** İlgi alanı en önemli tercih olduğu için 3, boş gün 2; yoğun gün ceza olarak küçük tutuldu
(2 saatlik fark = 1 puan). Ağırlıklar dosyanın başında sabit (satır 30–32), değiştirmek kolay.
**Neden yapay zekâ değil formül?** Karşılaştırma bir hesaplama; formül her seferinde aynı sonucu verir ve açıklanabilir.

## 3) Bu modülün verisini nasıl modelledin?
`backend/sema.py` satır 92–106, ER diyagramı `database/er_diyagrami.png`.
- `AlternatifProgram` (Id, OgrenciId, Ad, Olusturma) → **Ogrenci 1 ── N AlternatifProgram**
- `AlternatifDersleri` (Id, AlternatifId, SubeId) → **AlternatifProgram N ── N Sube** (köprü tablo, `ProgramDersleri` gibi)
- `UNIQUE (OgrenciId, Ad)`: aynı ad iki kez olamaz; `UNIQUE (AlternatifId, SubeId)`: aynı şube iki kez eklenemez.
- `ON DELETE CASCADE`: alternatif silinince dersleri de silinir.
- **Asıl program (`Program`) hiç değişmiyor**; alternatifler ayrı tabloda. Öğrenci denemeler yaparken programını bozmaz.

## 4) Bu modülde hangi iş kuralını neden koydun?
`backend/app.py` satır 780 civarındaki P1–P5 yorumu ve `gecerlilik_hatalari()` (karsilastirma.py satır 82).

| Kural | Nerede | Neden |
|---|---|---|
| P1 Ad 1–40 karakter, tekil | app.py 844 | Tabloda karışıklık olmasın |
| P2 En fazla 4 alternatif | app.py 848 | Tablo okunaklı kalsın |
| P3 Boş alternatif / olmayan şube reddedilir | app.py 850 | Anlamsız kayıt oluşmasın |
| P4 Sahiplik → 403 | `alternatif_getir()` 791 | Başkasının alternatifini Id değiştirerek silemesin |
| P5 Yalnızca geçerli alternatif uygulanır | app.py 901 | Çakışmalı / 30 AKTS üstü program asıl program olmasın |
| Aynı dersin iki şubesi olamaz | `ayni_ders_hatasi()` 50 | AKTS çift sayılır, mantıksız program |

**En önemlisi P5:** Kural hem arayüzde (düğme gizli) hem sunucuda kontrol ediliyor. Adres elle çağrılsa bile reddediliyor.
**"Asıl program yap"** (`alternatif_uygula`, satır 890): `with conn:` (satır 907) ile **tek transaction**. Yarıda kalırsa
hiçbir şey değişmez; eski program silinmez, "Önceki program" adıyla alternatif olarak saklanır.

## 5) Bu modülü diğer modüllerle nasıl entegre ettin?
| Modül | Bağlantı |
|---|---|
| Hafta 7 Çakışma tespiti | `olcutleri_hesapla()` içinde `program_cakismalari()` kullanılıyor, kod tekrar yazılmadı |
| Hafta 6 Program oluşturucu | Aynı `AKTS_UST_SINIR = 30`; "Asıl program yap" `ProgramDersleri` tablosuna yazıyor |
| Hafta 10 Öneri | İlgi alanları öneri sayfasındaki profilden (`ogrenci_profili()`) geliyor |
| Hafta 5 Kullanıcı / rol | `@giris_gerekli` + sahiplik kontrolü |
| Katalog yönetimi | Yönetici şube silince şube alternatiflerden de çıkarılıyor (app.py 611) |

**Kanıt:** `tests/test_entegrasyon.py` → `test_program_karsilastirma_akisi` (satır 207): kayıt → ders ekle → 2 alternatif →
tekrar ad reddi → çakışmalı alternatif uygulanamaz → geçerli alternatif uygulanır → başka öğrenci 403 alır.

---

## Hocaya gösterim sırası (5–6 dakika)
1. **Canlı site → Karşılaştır** (1 dk): Tabloyu göster; ★ En iyi, "Geçersiz" rozeti ve alttaki açıklama cümlesi.
2. **Yeni alternatif** (1 dk): Ad ver, 2 şube işaretle → tabloda yeni satır. Çakışan iki şube seçip "Geçersiz" olduğunu göster.
3. **Asıl program yap** (1 dk): Geçerli alternatifi uygula → Ders Programım'da yeni dersler; Karşılaştır'da "Önceki program".
4. **VS Code → `backend/karsilastirma.py`** (1,5 dk): satır 30–32 (ağırlıklar), 62 (ölçütler), 82 (kurallar), 97 (puan).
5. **`backend/app.py` satır 890–915** (1 dk): P4 sahiplik, P5 geçerlilik, `with conn:` transaction.
6. **Terminal** (30 sn): `python -m unittest discover tests -v` → 51 test OK.

**Demo için hazırlık:** Öneri sayfasında en az bir ilgi alanı seçili olsun (yoksa "ilgi uyumu" hep 0 çıkar).
Sınavdan önce eski demo alternatiflerini silin (en fazla 4 alternatif kuralı).

## Sık yapılan hatalar → bende nasıl önlendi
- **Doğrulamayı atlamak** → `gecerlilik_hatalari()`, P5 sunucuda da kontrol.
- **Erişim/sahiplik kontrolünü unutmak** → `alternatif_getir()` + 403 testi.
- **İlişkili kayıtları yönetmemek** → `ON DELETE CASCADE`, şube silmede alternatiflerden çıkarma, transaction.
