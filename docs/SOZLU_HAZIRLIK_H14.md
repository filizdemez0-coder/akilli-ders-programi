# Sözlü Hazırlık — Hafta 14 (Dokümantasyon, Arayüz İyileştirme ve Dağıtım Hazırlığı)

> Ders paketinde bu haftanın ilk sorusu görünüyor ("README'de hangi bölümler olmalı?"). Diğer sorular haftanın
> kontrol kriterlerine göre hazırlandı; tablonun devamı gelince güncellenebilir.

**Tek cümlelik özet:** README'yi biri projeyi hiç bilmeden kurup çalıştırabilsin diye yeniden yazdım ve adımları temiz bir
klasörde denedim. Mimariyi ve 26 rotayı teknik dokümana yazdım. Gizli bilgilerin depoda olmadığını doğruladım. Telefon
görünümünü ve erişilebilirliği düzelttim.

---

## 1) README'de hangi bölümler olmalı?
Benim README'mde, okuyanın sorusu sırasıyla:
1. **Ne?** Proje adı, bir paragraf açıklama, canlı adres, sürüm.
2. **Ne yapıyor?** Özellikler tablosu (modül → ne yapar → sayfa).
3. **Nasıl kurarım?** Gerekenler (Python 3.12, Git), Windows ve macOS komutları, örnek hesaplar.
4. **Nasıl yapılandırırım?** Ortam değişkenleri tablosu (zorunlu mu, ne işe yarar). Değerler yok, yalnızca adlar.
5. **Nasıl test ederim?** Test ve kapsam komutları.
6. **Nerede ne var?** Proje yapısı (her dosya bir satır).
7. **Nasıl yayına alırım?** Render adımları.
8. **Güvenlik özeti** ve diğer belgelere bağlantılar.

👉 Göster: GitHub'da depo ana sayfası (README orada görünür) ya da VS Code'da `README.md` → **Ctrl+Shift+V** (önizleme).
**Not:** Haftalık geçmişi README'den çıkarıp `docs/HAFTALIK_GELISIM.md`'ye taşıdım; README kısa ve işe yarar kalsın diye.

## 2) Kurulum adımlarını nasıl doğruladın? ("README ile proje kurulabiliyor")
Kendi bilgisayarımdaki hazır ortam yanıltıcı olabilir: orada her şey zaten kurulu. Bu yüzden:
1. Projeyi **boş bir klasöre** kopyaladım; veritabanı dosyası yok, sanal ortam yok.
2. README'deki komutları **birebir** uyguladım: `venv` oluştur → `pip install -r requirements.txt` → `python backend/app.py`.
3. Kontrol ettim: `/saglik` → `"durum":"ok","surum":"0.14.0"`; veritabanı ilk açılışta kendiliğinden oluştu;
   `ogrenci` / `123456` ile giriş yapıldı; Rapor sayfası açıldı; o klasörde 83 test geçti.

👉 Göster: Canlıda `https://akilli-ders-programi.onrender.com/saglik`.

## 3) Gizli anahtarları nasıl yönettin? ("Gizli anahtar depoda yok")
- Anahtarlar (`GEMINI_API_KEY`, `TATIL_API_ANAHTARI`, `GIZLI_ANAHTAR`) **yalnızca ortam değişkeninde**: canlıda Render →
  Environment, kodda `os.environ.get(...)`.
- `.env.example` dosyası yalnızca değişken **adlarını** içeriyor; `.env` `.gitignore`'da.
- **Depo geçmişini taradım** (tüm commit'ler): API anahtarı yok. `tests/test_arayuz.py` → `test_depoda_gizli_anahtar_yok`
  bunu her test çalışmasında kontrol ediyor.
- **Bulduğum bir sorun:** `database/proje.db` depoya gönderilmişti ve içinde test hesaplarının parola özetleri vardı. Depodan
  çıkardım ve `.gitignore`'a ekledim; uygulama veritabanını ilk açılışta kendisi oluşturuyor.
- **Yönetici parolası:** Varsayılan `admin123` kodda ve giriş sayfasında yazılı. Canlıda `YONETICI_PAROLASI` tanımlanırsa
  yönetici parolası oradan alınıyor ve sayfadaki ipucu gizleniyor.

👉 Göster: `.env.example`, `.gitignore`, `render.yaml` (`sync: false` = değer depoda değil), `init_db.py` satır 118.

## 4) Hangi arayüz/kullanılabilirlik iyileştirmelerini yaptın?
| Sorun (nasıl buldum) | Düzeltme |
|---|---|
| Telefonda üst menüde yalnızca 2 sayfa görünüyordu; Rapor, Karşılaştır, Takvim ekran dışındaydı (375 px ekran görüntüsü) | Menü telefonda iki satıra iniyor, hepsi görünüyor |
| 44 form alanının ekran okuyucunun okuyabileceği etiketi yoktu (otomatik denetim) | `label for`/`id` ve `aria-label` ile bağlandı; test her sayfayı denetliyor |
| Klavyeyle gezerken odak belirsizdi | Belirgin mavi odak çerçevesi (`:focus-visible`) |
| Klavye kullanıcısı her sayfada menüyü baştan geçmek zorundaydı | "İçeriğe geç" bağlantısı (Tab'a ilk basışta görünür) |
| Etkin sayfa yalnızca renkle belli oluyordu | `aria-current="page"` |
| Yeni modüllere panelden ulaşmak zordu | Panele Karşılaştır, Rapor, Takvim kısayolları |

👉 Göster: Canlı sitede telefon görünümü (tarayıcıda F12 → telefon simgesi) ve sayfadayken **Tab** tuşu.

## 5) Projeyi dağıtıma nasıl hazırladın / mimariyi nasıl belgeledin?
- **Dağıtım:** `render.yaml` (Python sürümü, kurulum ve başlatma komutu, sağlık kontrolü `/saglik`), `Procfile`, `requirements.txt`
  (sürümleri sabit), `.python-version`. Canlıda gunicorn çalışıyor, Flask'ın geliştirme sunucusu değil.
- **Mimari:** `docs/TEKNIK_DOKUMANTASYON.md` → katman diyagramı, modül tablosu, **26 rotanın API tablosu**
  (yöntem, adres, kim erişebilir), veri modeli, hata yönetimi, güvenlik, bilinen sınırlamalar.
- **Bilinen sınırlama:** Render ücretsiz planda disk kalıcı değil; her dağıtımda veritabanı örnek verilerle yeniden kuruluyor.
  Bunu README'ye yazdım.

---

## Hocaya gösterim sırası (5 dakika)
1. **GitHub depo sayfası** (1 dk): README → özellikler, kurulum, ortam değişkenleri tablosu.
2. **Canlı site** (1,5 dk): `/saglik` → sürüm 0.14.0; telefon görünümünde menü; Tab ile "İçeriğe geç"; Panel kısayolları.
3. **`docs/TEKNIK_DOKUMANTASYON.md`** (1 dk): mimari diyagram ve rota tablosu.
4. **Gizli anahtar** (1 dk): `.env.example`, `.gitignore`, Render → Environment (değerler gizli).
5. **Terminal** (30 sn): `python -m unittest discover tests -v` → 83 test OK.

## Yapay zekâ bu hafta nerede?
Ders paketine uygun olarak README ve teknik doküman taslağını yapay zekâyla hazırladım. İçeriği **doğruladım**: README
adımlarını boş bir klasörde birebir uyguladım; rota tablosunu koddaki 26 rotayla karşılaştırdım; "tüm alanlar etiketli"
cümlesini yazmadan önce otomatik denetim yaptım. Denetim 44 eksik buldu, önce bunları düzelttim.
