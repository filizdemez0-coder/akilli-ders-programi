# Sözlü Hazırlık — Hafta 15 (Final Entegrasyon ve Savunma)

> Demo adımları: `docs/DEMO_SENARYOSU.md`. Mimari kararlar ve ölçeklendirme ayrıntısı: `docs/TEKNIK_DOKUMANTASYON.md` bölüm 9–10.

---

## 1) Sistemin tamamını uçtan uca anlat. (2 dakikada)

**Ne?** Öğrencinin dönem ders programını çakışmasız kurmasını, alternatifleri karşılaştırmasını, yükünü ve mezuniyet
ilerlemesini izlemesini, ilgisine göre seçmeli ders önerisi almasını sağlayan bir web uygulaması.

**Bir isteğin yolu:** Tarayıcı → **Flask** (`app.py`: rota, oturum, yetki, iş kuralları) → gerekirse **saf modüller**
(`cakisma`, `karsilastirma`, `rapor`, `oneri`, `takvim`) → **SQLite** (13 tablo) → **Jinja** ile HTML → tarayıcı.
Dışarıya iki çağrı var: **Calendarific** (resmî tatiller) ve **Gemini** (öneri); ikisi de çökerse yedek yol devreye giriyor.

**Modüller, haftalara göre:**
| Hafta | Modül | Bir cümle |
|---|---|---|
| 5 | Kullanıcı | Kayıt/giriş, parola özeti, rol, 5 hatalı girişte kilit |
| 6 | Katalog + program | Şube seç, 30 AKTS sınırı, haftalık ızgara, kaydet ve paylaş |
| 7 | Çakışma | Aralık örtüşmesi; tam / kapsayan / kısmi; eklemeden önce uyarı |
| 9 | Takvim | .ics dosyası, abonelik, resmî tatiller derse denk gelirse çıkarılıyor |
| 10 | Yapay zekâ önerisi | Gemini seçip gerekçe yazıyor, kod doğruluyor, yedek var |
| 11 | Karşılaştırma | 4 alternatif, 6 ölçüt, ★ en iyi, tek tıkla uygula |
| 12 | Rapor | Yük grafiği, mezuniyet %, GNO, bildirim, CSV/PDF |
| 13–15 | Kalite | 87 test (%93), 3 hata düzeltildi, README, erişilebilirlik, v1.0.0 |

**Sayılar:** 26 rota · 13 tablo · yaklaşık 3.450 satır uygulama kodu (backend + init_db), 1.290 satır test · 87 test · 10 sürüm etiketi (v0.8.0 … v1.0.0).
👉 Göster: `docs/TEKNIK_DOKUMANTASYON.md` bölüm 1 (diyagram), sonra demo.

## 2) Mimari kararlarının artı/eksilerini değerlendir.
| Karar | Artı | Eksi |
|---|---|---|
| Flask monolit | Basit, tek komutla çalışıyor, tek yerde hata ayıklanıyor | `app.py` 1000+ satıra çıktı; parçalar ayrı ölçeklenemiyor |
| Sunucu tarafı HTML | JavaScript çatısı yok, otomatik XSS koruması | Her işlemde sayfa yenileniyor; mobil uygulama için API yok |
| SQLite | Kurulum yok, testte geçici veritabanı | Çok eşzamanlı yazmada kilit; ücretsiz Render'da veri kalıcı değil |
| İş mantığı saf fonksiyonda | Veritabanısız test; sayfa, CSV ve test aynı kodu kullanıyor | Veri dönüştürme kodu gerekiyor |
| AI yalnızca öneride + kod doğrulaması | Uydurma öneri öğrenciye ulaşmıyor | Fazladan doğrulama kodu |

**En iyi kararım:** iş mantığını saf fonksiyonlara ayırmak; 3 hatayı bu sayede hızlıca testle yakalayıp düzelttim.
**En zayıf yönüm:** SQLite + ücretsiz Render; canlıdaki veri her güncellemede sıfırlanıyor. Bunu biliyorum ve README'ye yazdım.

## 3) Yapay zekâyı nerede, neden kullandın?
**İki ayrı yerde:**
1. **Uygulamanın içinde — seçmeli ders önerisi (Gemini).** Neden? Birden çok ölçütü (ilgi, not, gün yükü) birlikte tartıp
   öğrenciye özel, doğal bir **gerekçe** yazmak kurallarla zor. **Ama körü körüne güvenmiyorum:**
   kod önce çakışan ve AKTS'yi aşan dersleri eliyor, sonra gelen her öneriyi yeniden doğruluyor (uydurma ders, yanlış şube,
   çakışma, boş gerekçe). Hata olursa kural tabanlı yedek devreye giriyor. Kişisel veri gönderilmiyor; her istek AI günlüğünde.
2. **Geliştirmede — Claude.** Kod taslağı, test senaryosu ve uç durum önerisi, dokümantasyon taslağı, sözlü hazırlık.
   **Katkıyı nasıl sahiplendim:** Her çıktıyı çalıştırıp kontrol ettim. Örneğin yapay zekânın önerdiği uç durumları
   deneyerek 3 gerçek hata buldum; README adımlarını boş bir klasörde birebir uyguladım; her haftayı AI Kullanım Günlüğü'ne yazdım.

**Nerede bilerek kullanmadım:** Karşılaştırma ve rapor hesapları **formülle** yapılıyor. Sayı uydurma riski yok, sonuç her
seferinde aynı ve açıklanabilir.
👉 Göster: `backend/oneri.py` → `ai_yanitini_dogrula()`, admin → AI Günlüğü, `docs/AI_KULLANIM_GUNLUGU.md`.

## 4) Projeyi nasıl ölçeklendirirsin?
Bugün bir bölüm için yeterli. Bütün üniversite için sırasıyla:
1. **SQLite → PostgreSQL:** eşzamanlı yazma ve kalıcı veri. Sorgular parametreli SQL; değişiklik az.
2. **Birden çok sunucu + yük dengeleyici:** Oturum çerezde olduğu için sunucular durumsuz, kolayca çoğaltılır.
3. **Önbellek (Redis):** Katalog ve tatiller nadiren değişir; tatiller zaten 24 saat önbellekte.
4. **Yapay zekâyı arka plana almak (iş kuyruğu):** Öneri 5–20 saniye sürebilir; öğrenci beklemesin.
5. **Kodu bölmek:** `app.py`'yi Blueprint'lere ayırmak; giriş deneme sayacını bellekten Redis'e taşımak.
Kayıt haftası en yoğun dönem: önce 1 ve 2 numaralı adımlar.

## 5) Yeniden yapsan neyi farklı yapardın?
- **Baştan PostgreSQL ve kalıcı disk:** Canlı veri her güncellemede silinmezdi.
- **Testleri daha erken yazardım:** Hafta 13'te bulduğum 3 hata (ad çakışmasında 500 hatası, "ali"/"ALI", Türkçe ek)
  daha önce yakalanırdı. Testler 7. haftadan beri vardı ama sınır ve hata senaryoları geç geldi.
- **`app.py`'yi en baştan Blueprint'lere bölerdim:** Tek dosya 1000 satırı geçti.
- **CSRF belirteci ve çıkışın POST olması:** Bilinen güvenlik eksiğim; şu an yalnızca SameSite çerez koruyor.
- **Erişilebilirliği tasarımın başında düşünürdüm:** 44 etiketsiz alanı sonradan düzelttim.
- **Aynı kalsın:** İş mantığını saf fonksiyonlara ayırmak, yapay zekâ çıktısını kodla doğrulamak, her harici servise yedek yol.

---

## Olası jüri soruları (kısa cevaplar)
| Soru | Cevap |
|---|---|
| Çakışmayı nasıl buluyorsun? | Aynı gün ve `A.başlangıç < B.bitiş` ve `B.başlangıç < A.bitiş`; örtüşme = min(bitişler) − max(başlangıçlar). Bitiş hariç: 09–11 ile 11–12 çakışmaz. |
| Parolalar nasıl saklanıyor? | Açık metin değil; `werkzeug` PBKDF2-SHA256 + tuz (salt) ile özet. |
| SQL enjeksiyonu? | Bütün sorgular parametreli (`?`); kullanıcı girdisi SQL'e yapıştırılmıyor. |
| Başka öğrencinin verisine erişilebilir mi? | Hayır: her silme/uygulama sorgusu öğrenci kimliğiyle eşleşiyor, değilse 403. Testi var. |
| AI yanlış ders önerirse? | Kod listede olmayan dersi eliyor; hiç geçerli öneri kalmazsa kural tabanlı öneri gösteriliyor. |
| API anahtarı nerede? | Render → Environment; kodda ve depoda yok. Depo geçmişi tarandı, testle kontrol ediliyor. |
| Neden %100 test kapsamı değil? | Kapsam doğruluğu ölçmez; kalan satırlar canlı ortam ve gerçek harici API satırları. Öncelik kritik kurallar. |
| Sürümleri nasıl yönettin? | Anlamsal sürümleme (SemVer): her önemli aşama bir etiket (v0.8.0 … v1.0.0), CHANGELOG'da ne değiştiği yazıyor. |
| En zor kısım neydi? | Çakışma algoritmasındaki sınır durumları ve yapay zekâ çıktısının doğrulanması. |
| Bu hafta neden kod değiştirmedin? | "Son gün büyük değişiklik yapma" kuralı: yalnızca sürüm numarası ve tüm sayfaları gezen bir doğrulama testi ekledim. |

## Sık yapılan hatalar → bende nasıl önlendi
- **Son gün büyük değişiklik:** Hafta 15'te işlev değişikliği yok; yalnızca test ve belge.
- **Demoyu prova etmemek:** `docs/DEMO_SENARYOSU.md` → 15 dakikalık prova listesi ve yedek plan.
- **AI katkısını açıklayamamak:** 3. sorunun cevabı + haftalık AI Kullanım Günlükleri.
