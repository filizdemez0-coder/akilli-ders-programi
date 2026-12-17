# Hata Kayıtları (Bilinen ve Düzeltilen Hatalar)

Her hata için: **belirti → yeniden üretme adımları → kök neden → düzeltme → regresyon testi**.
Regresyon testi, hatanın ileride geri gelmesini önleyen ve düzeltmeden ÖNCE başarısız olan testtir.

| No | Hafta | Hata | Önem | Durum | Regresyon testi |
|---|---|---|---|---|---|
| H-13-1 | 13 | Rapor özetinde yanlış Türkçe ek ("0'ini", "4'ini") | Düşük | ✅ Düzeltildi | `test_regresyon_H13_1_ozet_metni_ek_hatasi` |
| H-13-2 | 13 | "Asıl program yap" ad çakışmasında 500 hatası | **Yüksek** | ✅ Düzeltildi | `test_regresyon_H13_2_onceki_program_adi_cakismasi` |
| H-13-3 | 13 | "ali" varken "ALI" kaydolabiliyor | Orta (güvenlik) | ✅ Düzeltildi | `test_regresyon_H13_3_buyuk_kucuk_harf_ayni_kullanici_adi` |
| H-10-1 | 10 | Yöneticinin sildiği örnek dersler yeniden başlatınca geri geliyordu | Orta | ✅ Düzeltildi | `test_entegrasyon.py` (örnek veri sürümü) |
| H-10-2 | 10 | Canlıda `GIZLI_ANAHTAR` yoksa herkesin bildiği anahtar kullanılıyordu | **Yüksek** (güvenlik) | ✅ Düzeltildi | — (açılışta rastgele anahtar) |
| H-10-3 | 10 | Gemini yoğunken (503) öneri hep yedeğe düşüyordu | Orta | ✅ Düzeltildi | `test_oneri.py` (yedek model) |
| H-8-1 | 8 | Göreli veritabanı yolu: proje kökü dışından `unable to open database file` | Yüksek | ✅ Düzeltildi | tüm entegrasyon testleri geçici yolla çalışır |
| H-8-2 | 8 | Hatalı girişte sınır yok (kaba kuvvet) | **Yüksek** (güvenlik) | ✅ Düzeltildi | `test_hatali_giris_kilidi` |
| H-8-3 | 8 | "  ayse  " boşluklu kayıt, "ayse" ile giriş yapılamıyor | Orta | ✅ Düzeltildi | `test_kayit_dogrulamasi` |
| H-8-4 | 8 | Bağlantılar kapanmıyor (`ResourceWarning`), `database is locked` | Orta | ✅ Düzeltildi | testler uyarısız çalışır |
| H-6-1 | 6 | Öğrenci kaydında `FOREIGN KEY constraint failed` | Yüksek | ✅ Düzeltildi | `test_kayit_giris_cikis` |
| B-1 | 9 | Takvim: Calendarific anahtarı yenilenince "API kullanılamıyor" | — (yapılandırma) | ⏳ Açık | Kod doğru çalışıyor (yedek yol); Render'da anahtar güncellenmeli |

---

## H-13-2 · "Asıl program yap" bazı durumlarda 500 hatası veriyor (adım adım ayıklama)

**Belirti:** Karşılaştır sayfasında "Asıl program yap"a basınca sayfa yerine *Internal Server Error (500)* çıkıyor.

**1. Yeniden üretme** (hatayı her seferinde tekrar oluşturabilmek ayıklamanın ilk adımı):
1. Ders Programım'a bir ders ekle (ör. BIL101).
2. Karşılaştır → "Önceki program" adında bir alternatif oluştur.
3. "Plan" adında ikinci bir alternatif oluştur.
4. "Plan" için **Asıl program yap** → 500.

**2. Hata mesajını oku** (sunucu çıktısı / test çıktısı):
```
File "backend/app.py", line 921, in alternatif_uygula
    conn.execute("UPDATE AlternatifProgram SET Ad = ? WHERE Id = ?", (f"Önceki program #{alternatif_id}"...
sqlite3.IntegrityError: UNIQUE constraint failed: AlternatifProgram.OgrenciId, AlternatifProgram.Ad
```

**3. Kök neden:** Asıl program yapılırken eski program, uygulanan alternatifin kaydına `Önceki program #<id>` adıyla yazılıyordu.
`AlternatifProgram` tablosunda `UNIQUE (OgrenciId, Ad)` kuralı var. Öğrencinin aynı adda başka bir alternatifi varsa
veritabanı güncellemeyi reddediyor, kod bu hatayı yakalamadığı için 500 dönüyordu. Sabit bir ad üretmek, adın
kullanıcı tarafından da seçilebileceğini gözden kaçırıyordu.

**4. Düzeltme:** `bos_alternatif_adi()` fonksiyonu öğrencinin kullandığı adlara bakıp ilk boş adı seçiyor:
"Önceki program", doluysa "Önceki program (2)", "(3)"… İşlem zaten tek transaction içinde olduğu için yarıda kalma riski yok.

**5. Regresyon testi:** `test_regresyon_H13_2_onceki_program_adi_cakismasi` — düzeltmeden önce 500 ile başarısız oldu,
düzeltmeden sonra geçiyor; iki alternatifin adlarının "Önceki program" ve "Önceki program (2)" olduğunu da kontrol ediyor.

## H-13-1 · Rapor özetinde yanlış Türkçe ek

**Belirti:** "Mezuniyet için 120 AKTS'nin **0'ini** tamamladınız" (doğrusu 0'ını), "**4'ini**" (doğrusu 4'ünü).
**Yeniden üretme:** Rapor sayfasına hiç ders girmeden ya da 4 AKTS'lik ders girerek bak.
**Kök neden:** Ek ("'ini") sabit yazılmıştı; Türkçede ek sayının okunuşuna göre değişir (ünlü uyumu).
**Düzeltme:** Cümle, sayıdan sonra ek gerektirmeyecek biçimde yeniden yazıldı: "gereken 120 AKTS'den 4 AKTS tamamlandı".
**Regresyon testi:** `test_regresyon_H13_1_ozet_metni_ek_hatasi`.

## H-13-3 · Büyük/küçük harf farkıyla aynı kullanıcı adı

**Belirti:** "ali" kayıtlıyken biri "ALI" ya da "Ali" adıyla yeni hesap açabiliyor; iki hesap ekranda aynı kişi gibi görünüyor
(kimliğe bürünme riski).
**Yeniden üretme:** `ali` ile kayıt ol → çıkış → `ALI` ile kayıt ol → kabul ediliyor.
**Kök neden:** SQLite'ta `UNIQUE` kısıtı büyük/küçük harfe duyarlı; e-posta küçük harfe çevriliyordu ama kullanıcı adı çevrilmiyordu.
**Düzeltme:** Kayıtta `lower(KullaniciAdi) = lower(?)` ile kontrol. Mevcut hesaplar ve giriş davranışı değişmedi.
**Regresyon testi:** `test_regresyon_H13_3_buyuk_kucuk_harf_ayni_kullanici_adi`.

## Ayıklama yöntemim (genel)
1. **Yeniden üret:** Hatayı her seferinde çıkaran en kısa adımları bul.
2. **Mesajı oku:** Traceback'teki son satır (hata türü) ve kendi kodumdaki satır numarası.
3. **Daralt:** Hatayı tek bir fonksiyona indir; gerekirse `print()` ya da Flask test istemcisiyle tek isteği tekrar et.
4. **Önce testi yaz:** Hatayı gösteren testi yaz, başarısız olduğunu gör (kırmızı).
5. **Düzelt ve tekrar çalıştır:** Test geçsin (yeşil), **tüm** testler de geçsin (başka bir yeri bozmadım).
6. **Kaydet:** Bu dosyaya ve koda (`# Hafta 13 düzeltmesi (H-13-x)`) not düş.
