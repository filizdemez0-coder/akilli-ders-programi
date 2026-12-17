# Sözlü Hazırlık — Hafta 13 (Test ve Hata Ayıklama)

> Önce bir kez çalıştır: `python -m unittest discover tests -v` → **83 test, OK** (Hafta 13 sonunda 79; Hafta 14'te 4 arayüz testi eklendi).
> Kapsam: `pip install -r requirements-dev.txt` (bir kez) → `python -m coverage run -m unittest discover tests` → `python -m coverage report`.

**Tek cümlelik özet:** Testleri birim, entegrasyon ve uçtan uca olarak üç katmana ayırdım. Kritik iş kurallarının sınır
değerlerini test ettim, uç durumları deneyerek 3 gerçek hata buldum, her birini adım adım ayıklayıp düzelttim ve geri
gelmesin diye regresyon testi yazdım.

---

## 1) Birim ve entegrasyon testi farkı nedir?
| | Birim testi | Entegrasyon testi |
|---|---|---|
| Neyi sınar | **Tek bir fonksiyonu** tek başına | **Birden çok parçanın birlikte** çalışmasını (rota + veritabanı + modül) |
| Bağımlılık | Veritabanı, ağ, tarayıcı yok | Geçici veritabanı, Flask test istemcisi |
| Hız | Çok hızlı | Daha yavaş |
| Bozulunca söylediği | Tam olarak hangi fonksiyon bozuk | Parçalar arasında bir şey bozuk |

**Benim projemden örnek:**
- Birim: `tests/test_cakisma.py` → `test_kismi_cakisma` (satır 30): iki ders (biri diğerinden 1 saat sonra başlıyor) verilir,
  `ortusme_dakikasi(a, b)` = **60** dk mı diye bakılır. Yalnızca bir fonksiyon; veritabanı da sayfa da yok.
- Entegrasyon: `tests/test_sinir_ve_hata.py` → `test_tam_30_akts_kabul_fazlasi_ret` (satır 33): öğrenci giriş yapar, gerçek
  rotaya istek atar, veritabanına yazılır, AKTS kuralı uygulanır, sayfadaki mesaj kontrol edilir.
- Uçtan uca: `tests/test_uctan_uca.py` → bir öğrencinin kayıttan çıkışa kadar tüm yolculuğu.

**Test piramidi:** 50 birim (taban, en çok) → 28 entegrasyon → 1 uçtan uca (tepe, en az). Ucuz ve hızlı testler çok,
pahalı testler az. 👉 Göster: `docs/TEST_RAPORU.md` tablosu.

## 2) Hangi senaryoları test ettin, neden?
"Yalnızca mutlu yol" hatasına düşmemek için üç tür senaryo:
1. **Kritik iş kuralları** — yanlış çalışırsa öğrenci geçersiz program yapar: AKTS ≤ 30, aynı dersin iki şubesi olmaz,
   çakışma, boş program kaydedilmez, en fazla 4 alternatif.
2. **Güvenlik** — yanlış çalışırsa başkasının verisine erişilir: giriş yapmadan korumalı sayfalar (302), öğrenci yönetici
   sayfası (403), başkasının kaydını silme (403), 5 hatalı giriş (429).
3. **Hata senaryoları** — dış dünya bozulunca uygulama çökmemeli: Calendarific/Gemini anahtarı yok, 429, zaman aşımı,
   bozuk JSON; formda "nan", 5.0, "dört" gibi bozuk sayılar.

👉 Göster: `docs/TEST_RAPORU.md` → "Kritik akışlar ve iş kuralları → testleri" tablosu.

## 3) Bir sınır durumu (edge case) örnekle.
**Örnek 1: tam 30 AKTS** (`test_tam_30_akts_kabul_fazlasi_ret`, satır 33). Kural "en fazla 30". Sınırın iki yanını test ettim:
15 + 15 = **30 → kabul** (tam sınır), 30 + 3 = **33 → ret**. Kodda `>` yerine `>=` yazılsaydı 30 AKTS reddedilirdi; bu test
o hatayı yakalar.

**Örnek 2: ardışık dersler** (`test_ardisik_dersler_cakismaz`, satır 41). 08:00–09:00 ile 09:00–10:00. Bitiş saati hariç
olduğu için **çakışmaz**. `<` yerine `<=` yazılsaydı arka arkaya iki ders çakışıyor sayılırdı.

**Örnek 3: kayıt sınırları** (`test_kayit_dogrulamasi`, satır 72): 2 karakterli kullanıcı adı ret, 3 karakter kabul;
5 karakterli parola ret, 6 karakter kabul.

## 4) Bulduğun bir hatayı nasıl ayıkladın?
**H-13-2: "Asıl program yap" 500 hatası veriyordu.** (`docs/HATA_KAYITLARI.md`)
1. **Yeniden ürettim:** Ders ekle → "Önceki program" adında alternatif oluştur → "Plan" oluştur → Plan için Asıl program yap → 500.
2. **Hata mesajını okudum:** `sqlite3.IntegrityError: UNIQUE constraint failed: AlternatifProgram.OgrenciId, AlternatifProgram.Ad`,
   `app.py` → `alternatif_uygula`.
3. **Kök nedeni buldum:** Eski program alternatif olarak saklanırken sabit bir adla yazılıyordu. Aynı öğrencinin aynı adda başka
   alternatifi olunca veritabanının "aynı ad iki kez olamaz" kuralı devreye giriyordu ve kod bu hatayı yakalamıyordu.
4. **Önce testi yazdım** (`test_regresyon_H13_2…`, satır 126): kırmızı, yani başarısız oldu.
5. **Düzelttim:** `bos_alternatif_adi()` (`app.py` satır 816) ilk boş adı seçiyor: "Önceki program", doluysa "Önceki program (2)".
6. **Tekrar çalıştırdım:** test yeşil, tüm testler yeşil (başka bir yeri bozmadım).

**Kanıt:** Düzeltmeyi geri alınca 3 regresyon testinin üçü de başarısız oluyor, geri koyunca geçiyor.
Diğer iki hata: kullanıcı adı "ali" / "ALI" (H-13-3) ve özet metnindeki "0'ini" Türkçe ek hatası (H-13-1).

## 5) Neden %100 kapsam hedeflenmez?
- **Kapsam doğruluğu ölçmez:** "Bu satır en az bir kez çalıştı" der, "doğru sonuç verdi" demez. Sonucu kontrol etmeyen bir
  test de kapsamı artırır.
- **Azalan getiri:** Son %8'in çoğu yalnızca canlıda (HTTPS vekil ayarı, rastgele anahtar) ya da gerçek harici API'de çalışan
  satırlar. Bunları test etmek yavaş, kırılgan ve internete bağımlı testler gerektirir.
- **Öncelik kritik yerlerde:** Sınır değerleri ve hata senaryoları, %100 satır kapsamından daha çok hata yakalar.
  Benim bulduğum 3 hatanın hiçbiri kapsam yüzdesine bakarak bulunmadı; uç durumları denerken bulundu.

Bende kapsam **%92**. 👉 Göster: `docs/TEST_RAPORU.md` → "Kod kapsamı" tablosu ve kapsanmayan satırların nedeni.

---

## Hocaya gösterim sırası (5 dakika)
1. **Terminal** (1 dk): `python -m unittest discover tests -v` → testler tek tek akar, en sonda `Ran 83 tests … OK`.
2. **Kapsam** (30 sn): `python -m coverage report` → modül modül yüzde, TOPLAM %92.
3. **`docs/TEST_RAPORU.md`** (1 dk): test piramidi tablosu ve kritik kurallar → test eşleşmesi.
4. **`docs/HATA_KAYITLARI.md`** (1,5 dk): H-13-2'nin 6 adımlı ayıklaması.
5. **VS Code** (1 dk): `tests/test_sinir_ve_hata.py` satır 33 (sınır testi), satır 126 (regresyon testi);
   `backend/app.py` satır 816 (düzeltme).

**İsteğe bağlı canlı gösterim:** `backend/app.py` satır 816'daki fonksiyonun içindeki `while` satırını geçici olarak silin
→ testleri çalıştırın → regresyon testi kırmızı olur → geri alın → yeşil.

## Sık yapılan hatalar → bende nasıl önlendi
- **Yalnızca mutlu yolu test etmek** → sınır, hata, güvenlik testleri (`test_sinir_ve_hata.py`, 15 test).
- **Testleri sona bırakmak** → test her haftanın parçasıydı (Hafta 7'den beri); bu hafta eksikler kapsamla bulundu.
- **Hataları belgelememek** → `docs/HATA_KAYITLARI.md` + kodda `# Hafta 13 düzeltmesi (H-13-x)` notu.

## Yapay zekâ bu hafta nerede?
Ders paketine uygun olarak yapay zekâdan test senaryosu ve sınır durumu önerisi aldım. Önerileri **kendim çalıştırıp
doğruladım**: 3 gerçek hata buldum. Her testin bir hatayı gerçekten yakaladığını, düzeltmeyi geri alıp testin kırıldığını
görerek kontrol ettim.
