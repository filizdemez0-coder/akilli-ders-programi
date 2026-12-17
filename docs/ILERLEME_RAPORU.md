# Kısa İlerleme Raporu

**Proje:** P18 — Akıllı Ders Programı ve Seçmeli Ders Öneri Sistemi · **Canlı:** https://akilli-ders-programi.onrender.com

## Hafta 8 — Vize ara sürümü (`v0.8.0`, 12.11.2026)

| Modül | Durum | Kanıt |
|---|---|---|
| Kullanıcı yönetimi (kayıt, giriş, roller, kilit) | ✅ Çalışıyor | `test_kayit_giris_cikis`, `test_hatali_giris_kilidi`, `test_rol_kontrolu` |
| Veritabanı + veri erişim katmanı | ✅ Tek bağlantı noktası (`db_manager.py`), FK denetimi açık | `test_saglik_ve_bos_veritabani` |
| Ders kataloğu + program oluşturucu (K1–K6) | ✅ | `test_uctan_uca_program_akisi`, `test_sahiplik_kontrolu` |
| Çakışma tespiti | ✅ tam / kapsayan / kısmi | `tests/test_cakisma.py` (8 test) |
| Canlı dağıtım | ✅ Render + gunicorn | `/saglik` |
| Seçmeli ders önerisi | ⏳ Hafta 10'a planlandı | — |

**Uçtan uca akış:** giriş → katalog → ekleme → çakışma uyarısı → kaydetme engeli → düzeltme → kaydet → paylaş.
**Test:** 15/15 geçti (8 birim + 7 entegrasyon). **Etiket:** `v0.8.0`.

**En çok zorlanılan entegrasyon:** `Kullanici` ile `Ogrenci` arasındaki ilişki; FK denetimi açılınca ortaya çıktı ve
`Ogrenci.KullaniciId` (1–1) ile çözüldü. Ayrıntı: `docs/SOZLU_HAZIRLIK.md` §3.

**Bilinen eksikler (vize sonrası):** seçmeli ders önerisi, takvim entegrasyonu, CSRF belirteci, örnek verilerin her açılışta geri gelmesi.

## Hafta 9–10 (`v0.9.0`, `v0.10.0`, 20.11.2026)

| Hafta | Modül | Durum |
|---|---|---|
| 9 | Takvim: `.ics` dışa aktarma, abonelik bağlantısı, Calendarific resmî tatil API'si | ✅ Kod + 10 test. API anahtarı Render'a girilince tatiller etkinleşir |
| 10 | Seçmeli ders önerisi: ön eleme, Gemini API (ücretsiz), çıktı doğrulama, kural tabanlı yedek, AI günlüğü | ✅ Kod + 14 test. API anahtarı girilmezse kural tabanlı yedek çalışır |

**Düzeltilen bilinen hatalar:** örnek verilerin geri gelmesi, canlıda varsayılan gizli anahtar, eski `frontend/init_db.py`.
**Test:** 40/40 geçti.

**Sonraki adım (Hafta 11):** alternatif programları karşılaştırma modülü; CSRF belirteci; `/cikis`'in POST'a çevrilmesi.

## Hafta 11 — Program karşılaştırma (`v0.11.0`, 10.12.2026)

| Modül | Durum | Kanıt |
|---|---|---|
| Alternatif program modeli (`AlternatifProgram`, `AlternatifDersleri`) | ✅ | ER diyagramı, `backend/sema.py` |
| Karşılaştırma ölçütleri ve en iyi programın işaretlenmesi | ✅ AKTS, çakışma, ders, ilgi uyumu, boş gün, en yoğun gün | `tests/test_karsilastirma.py` (10 test) |
| İş kuralları P1–P5, sahiplik, transaction | ✅ | `test_program_karsilastirma_akisi` |
| Canlı | ✅ Sayfa altında "sürüm 0.11.0" | — |

**Test:** 51/51 geçti. **Bilinen eksik:** Takvim sayfasında tatil API anahtarı Render'da güncellenmeli ("API kullanılamıyor").
**Sonraki adım (Hafta 12):** ders yükü ve ilerleme raporu (toplulaştırma, grafik).

## Hafta 12 — Ders yükü ve ilerleme raporu (`v0.12.0`, 11.12.2026)

| Modül | Durum | Kanıt |
|---|---|---|
| Kredi/yük hesabı (AKTS, kredi, ders saati, iş yükü, günlük yük) | ✅ | `tests/test_rapor.py` |
| İlerleme göstergesi (mezuniyet %, GNO, kalan dönem) | ✅ `TamamlananDers` tablosu | `test_ders_yuku_ve_ilerleme_raporu` |
| Grafik (günlük yük SVG, ilerleme çubuğu) | ✅ | `/rapor` sayfası |
| Bildirim ve CSV dışa aktarma | ✅ | `/rapor.csv` |

**Test:** 63/63 geçti. Ek: v0.12.1'de rapor PDF olarak kaydedilebiliyor.

## Hafta 13 — Test ve hata ayıklama (`v0.13.0`, 11.12.2026)

| Kontrol kriteri | Durum | Kanıt |
|---|---|---|
| Kritik akışlar test ediliyor | ✅ 50 birim + 28 entegrasyon + 1 uçtan uca | `docs/TEST_RAPORU.md` |
| Testler geçiyor | ✅ 79/79, kapsam %92 | `python -m unittest discover tests -v` |
| Bilinen hatalar kayıtlı | ✅ 3 yeni hata bulundu, düzeltildi, regresyon testi yazıldı | `docs/HATA_KAYITLARI.md` |

## Hafta 14 — Dokümantasyon, arayüz iyileştirme ve dağıtım hazırlığı (`v0.14.0`, 11.12.2026)

| Kontrol kriteri | Durum | Kanıt |
|---|---|---|
| README ile proje kurulabiliyor | ✅ Adımlar temiz bir klasörde birebir denendi | `README.md` |
| Dokümantasyon güncel | ✅ Mimari, modüller, 26 rota, veri modeli | `docs/TEKNIK_DOKUMANTASYON.md` |
| Gizli anahtar depoda yok | ✅ Geçmiş tarandı; `proje.db` depodan çıkarıldı; otomatik test | `.env.example`, `tests/test_arayuz.py` |
| Arayüz iyileştirmeleri | ✅ Telefon menüsü, 44 alan etiketlendi, klavye odağı | `tests/test_arayuz.py` |

**Test:** 83/83 geçti.

## Hafta 15 — Final entegrasyon ve savunma (`v1.0.0`, 17.12.2026)

| Kontrol kriteri | Durum | Kanıt |
|---|---|---|
| Tüm modüller entegre ve çalışıyor | ✅ Öğrenci/yönetici/ziyaretçi için tüm sayfalar ve iç bağlantılar 404/500 vermiyor | `tests/test_final.py` |
| Dokümantasyon tam | ✅ README, teknik doküman (mimari kararlar, ölçeklendirme), test raporu, hata kayıtları, demo senaryosu | `docs/` |
| Öğrenci sistemin tamamını açıklayabiliyor | ✅ 10 dk demo + 5 soru + jüri soruları | `docs/DEMO_SENARYOSU.md`, `docs/SOZLU_HAZIRLIK_H15.md` |

**Test:** 87/87 geçti, kapsam %93. **Final sürüm:** `v1.0.0`.
