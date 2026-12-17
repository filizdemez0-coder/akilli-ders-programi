# Final Savunma Demosu — v1.0.0 (yaklaşık 10 dakika)

**Canlı adres:** https://akilli-ders-programi.onrender.com · **Sürüm:** 1.0.0 (`v1.0.0` etiketi)
**Yerel yedek:** `python backend\app.py` → http://127.0.0.1:5000 (internet yoksa)

Önceki haftaların ayrıntılı demo adımları için bkz. `docs/HAFTALIK_GELISIM.md` ve `docs/SOZLU_HAZIRLIK*.md`.

---

## Demodan 15 dakika önce (prova listesi)
- [ ] Canlı siteyi aç → `/saglik` → `"surum":"1.0.0"`. Ücretsiz Render 15 dk boşta uyur; ilk açılış 30–60 sn sürebilir.
- [ ] **Veriyi hazırla:** her güncellemede canlı veritabanı sıfırlanır. `ogrenci` / `123456` ile gir:
  - Ders Programım: **BIL101 Pazartesi**, **FIZ101 Perşembe**, **ING101** ekle → **Programı kaydet** (MAT101'i ekleme: demoda çakışmayı onunla göstereceksin)
  - Seçmeli Önerisi: Yazılım ve Veri ilgi alanı, ortalamalar → **Profili kaydet**
  - Rapor → Tamamlanan dersler: TAR101 4 AKTS BB 2025-Güz · MAT101 FF 2025-Güz · TUR101 3 AKTS AA 2025-Bahar · MAT101 CC 2026-Bahar
- [ ] İkinci sekmede `admin` girişi hazır olsun (AI günlüğü ve katalog için).
- [ ] VS Code açık: `backend/cakisma.py`, `backend/oneri.py`, terminal proje klasöründe.
- [ ] Telefon ya da tarayıcı mobil görünümü (F12 → telefon simgesi) hazır.

## Demo (10 dakika) — "bir öğrencinin dönemi" hikâyesi

| Dk | Adım | Ne gösterilir | Ne söylenir | Modül |
|---|---|---|---|---|
| 0–1 | Panel | Özet, haftalık ızgara, kısayollar | "Öğrenci dönem programını çakışmasız kurar, alternatifleri karşılaştırır, yükünü izler, seçmeli ders önerisi alır." | Genel |
| 1–2 | Ders Programım → **MAT101 Pazartesi** ekle | Çakışma uyarısı: *kısmi, 10:00–11:00, 60 dk* | "Eklemeden önce uyarıyorum; algoritma iki aralığın örtüşmesine bakıyor, bitiş saati hariç." | Çakışma (H7) |
| 2–3 | **Vazgeç** → katalogda 30 AKTS'ye yaklaş | AKTS sayacı; sınır aşılırsa ret | "İş kuralları sunucuda: 30 AKTS, aynı dersin iki şubesi olmaz, çakışmalı program kaydedilmez." | Program (H6) |
| 3–4 | **Takvim** → .ics indir; Resmî tatiller kartı | Haftalık tekrar eden dersler; 29 Ekim çıkarıldı (ya da "API kullanılamıyor" yedek yolu) | "Harici API çökse bile takvim oluşuyor; anahtar kodda değil ortam değişkeninde." | Takvim (H9) |
| 4–5,5 | **Seçmeli Önerisi** → **Öneri al** → admin sekmesinde **AI Günlüğü** | 3 öneri + gerekçe; "kodla doğrulandı" rozeti; istem ve ham yanıt | "Yapay zekâ seçiyor ve gerekçe yazıyor, kod her öneriyi doğruluyor. Kişisel veri gönderilmiyor, her istek günlükte." | Yapay zekâ (H10) |
| 5,5–6,5 | **Karşılaştır** → alternatif oluştur | ★ En iyi, "Geçersiz" rozeti, açıklama cümlesi | "Altı ölçüt, açık bir formül; geçersiz program puanlanmıyor. Asıl program yap tek işlemde." | Karşılaştırma (H11) |
| 6,5–7,5 | **Rapor** → grafik, ilerleme, bildirimler → **PDF olarak kaydet** | Günlük yük grafiği, %10,8 mezuniyet, GNO 2,77, "sayılmadı (tekrar alındı)" | "Tekrar alınan derste son not sayılıyor; yanlış veri girişte reddediliyor. CSV ve PDF var." | Rapor (H12) |
| 7,5–8,5 | VS Code terminal: `python -m unittest discover tests -v` | **87 test OK** | "Birim, entegrasyon, uçtan uca ve tüm sayfaları gezen duman testi. Kapsam %93. Bu yolla 3 gerçek hata buldum." | Test (H13) |
| 8,5–9,5 | Telefon görünümü + **Tab** tuşu; GitHub README | Menü iki satır; "İçeriğe geç"; README kurulum | "README'deki adımları boş bir klasörde denedim. Depoda gizli anahtar yok, testle kontrol ediliyor." | Dokümantasyon (H14) |
| 9,5–10 | `/saglik` → `1.0.0`; GitHub etiketleri | v0.8.0 → v1.0.0 | Kapanış cümlesi ↓ | Sürüm (H15) |

**Kapanış:** "Sekiz modül tek uygulamada birlikte çalışıyor ve hepsi testlerle doğrulanıyor. Yapay zekâyı iki yerde kullandım:
uygulamanın içinde öneri için, sonucu kodla doğrulayarak; geliştirmede ise kod ve belge taslağı için, her çıktıyı çalıştırıp
kontrol ederek. Final sürüm v1.0.0 olarak etiketlendi."

## Bir şey ters giderse (yedek plan)
| Sorun | Ne yapılır / ne söylenir |
|---|---|
| Site açılmıyor / çok yavaş | Yerelde `python backend\app.py` → http://127.0.0.1:5000. "Ücretsiz sunucu uyuyordu." |
| Gemini yanıt vermiyor | "Kural tabanlı öneri" rozeti çıkar → "İşte hata yönetimi: AI çökse de öğrenci öneri alıyor; nedeni AI günlüğünde." |
| Tatil API'si "kullanılamıyor" | "Anahtar yenilenmiş; uygulama çökmedi, takvim tatilsiz oluştu. Yedek yol tasarımı bu." |
| Canlıdaki veriler silinmiş | "Ücretsiz planda disk kalıcı değil (README'de yazıyor)." Prova listesindeki verileri 1 dakikada yeniden gir. |
| Bir test kırmızı | Hata mesajını oku, `docs/HATA_KAYITLARI.md`'deki ayıklama adımlarını anlat. |
