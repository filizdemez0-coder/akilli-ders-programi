# Test Sonuç Raporu (Hafta 13 · v0.13.0 — final güncellemesi v1.0.0)

**Final (v1.0.0, 17.12.2026): 87 / 87 test geçti · kod kapsamı %93**

Hafta 13 sonunda: 79 / 79 test, kapsam %92. Sonra eklenenler: Hafta 14 `test_arayuz.py` (4 test: erişilebilirlik, yönetici parolası,
depoda gizli anahtar yok), Hafta 15 `test_final.py` (4 duman testi: öğrenci, yönetici ve ziyaretçi için tüm sayfalar ve
sayfalardaki tüm iç bağlantılar 404/500 vermeden açılıyor).

```
python -m unittest discover tests -v        # tüm testler
python -m coverage run -m unittest discover tests && python -m coverage report -m   # kapsam
```

## Test piramidi

| Katman | Sayı | Dosyalar | Ne sınar | Hız |
|---|---|---|---|---|
| **Birim** | 50 | `test_cakisma` (8), `test_karsilastirma` (10), `test_oneri` (12), `test_rapor` (11), `test_takvim` (9) | Tek fonksiyon; veritabanı, ağ, tarayıcı yok | Çok hızlı |
| **Entegrasyon** | 28 | `test_entegrasyon` (13), `test_sinir_ve_hata` (15) | Rota + veritabanı + modüller birlikte (Flask test istemcisi, geçici veritabanı) | Hızlı |
| **Uçtan uca** | 1 | `test_uctan_uca` | Bir öğrencinin tüm yolculuğu: kayıt → program → kaydet → paylaş → takvim → öneri → karşılaştır → rapor → CSV → çıkış | Yavaş |

Piramit mantığı: hızlı ve ucuz birim testleri en çok, yavaş uçtan uca test en az. Birim testi *nerede* bozulduğunu söyler,
entegrasyon/uçtan uca test *parçaların birlikte* çalıştığını gösterir.

## Kritik akışlar ve iş kuralları → testleri

| Akış / kural | Test |
|---|---|
| Kayıt doğrulaması (3 karakter, 6 karakter parola, @) — sınırın altı ve tam sınır | `test_kayit_dogrulamasi` |
| Hatalı giriş kilidi (5 deneme → 429) | `test_hatali_giris_kilidi` |
| Giriş yapmadan korumalı sayfalar (302) · rol (403) · sahiplik (403) | `test_giris_yapmadan_korumali_sayfalar`, `test_rol_kontrolu`, `test_sahiplik_kontrolu` |
| K1 olmayan şube (404) · K2 aynı dersin iki şubesi · K3 **tam 30 AKTS kabul, 33 ret** | `test_olmayan_sube_404`, `test_ayni_dersin_iki_subesi`, `test_tam_30_akts_kabul_fazlasi_ret` |
| K4 çakışma · **ardışık dersler (08–09 / 09–10) çakışmaz** · K5 boş program kaydedilemez | `test_cakisma.py`, `test_ardisik_dersler_cakismaz`, `test_bos_program_kaydedilemez_ve_paylasilamaz` |
| Katalog: kod uzunluğu, AKTS 1–15, aynı hoca aynı saatte iki derste olamaz, bitiş < başlangıç | `KatalogDogrulamaTestleri` (3 test) |
| Takvim: haftalık tekrar, tatil çıkarma, API anahtarı yok / 429 / zaman aşımı / bozuk yanıt | `test_takvim.py` |
| Öneri: uydurma ders, yanlış şube, bozuk JSON, API hatası → yedek | `test_oneri.py` |
| Karşılaştırma: geçersiz program puanlanmaz, en fazla 4 alternatif | `test_karsilastirma.py`, `test_en_fazla_4_alternatif` |
| Rapor: AKTS bir kez, tekrar alınan ders, FF, hatalı veri reddi, CSV | `test_rapor.py`, `test_ders_yuku_ve_ilerleme_raporu` |
| Bozuk sayısal girdi ("nan", 5.0, "dört") çökertmez | `test_bozuk_sayisal_girdi_coktürmez` |
| Bulunan hataların geri gelmemesi | 3 regresyon testi (bkz. `docs/HATA_KAYITLARI.md`) |

## Kod kapsamı (coverage) — final v1.0.0, 87 test

| Modül | Satır | Kapsam | Kapsanmayanlar neden? |
|---|---|---|---|
| `app.py` | 681 | %94 | Canlı ortama özel satırlar (ProxyFix, rastgele anahtar), nadir veritabanı hataları |
| `cakisma.py` | 64 | %97 | Biçim hatası dalları |
| `karsilastirma.py` | 64 | %100 | — |
| `rapor.py` | 102 | %97 | Bazı bildirim dalları |
| `oneri.py` | 207 | %91 | Gerçek Gemini ağ çağrısı (testte taklit ediliyor) |
| `takvim.py` | 135 | %90 | Gerçek Calendarific ağ çağrısı |
| `sayfalar.py` | 20 | %100 | — |
| `sema.py` | 61 | %89 | Eski veritabanlarını yükseltme dalları |
| `db_manager.py` | 28 | %46 | Hafta 3'ten kalan, artık rotalarca kullanılmayan yardımcı CRUD fonksiyonları |
| **Toplam** | **1362** | **%93** | |

**Neden %100 hedeflenmedi?** Kapsam "hangi satır çalıştı"yı ölçer, "doğru mu çalıştı"yı değil; %100 kapsamlı bir test
paketi bile yanlış bir sonucu kontrol etmeyebilir. Kalan satırların çoğu yalnızca canlı ortamda ya da gerçek harici
API'yle çalışıyor; bunları test etmek için harici servislere bağımlı, yavaş ve kırılgan testler gerekirdi. Bu yüzden
önce **kritik iş kurallarını, sınır değerlerini ve hata senaryolarını** test ettim.

## Bu hafta eklenenler
- `tests/test_sinir_ve_hata.py` (15 test): sınır değerleri, hatalı girdiler, yetki, katalog doğrulaması, 3 regresyon testi.
- `tests/test_uctan_uca.py` (1 test): tüm öğrenci yolculuğu.
- `tests/yardimci.py`: testlerin ortak hazırlığı (geçici veritabanı, harici API anahtarlarının kaldırılması).
- 3 hata bulundu ve düzeltildi (H-13-1, H-13-2, H-13-3). Düzeltmeler geri alındığında 3 regresyon testinin de başarısız
  olduğu doğrulandı (testler hatayı gerçekten yakalıyor).
