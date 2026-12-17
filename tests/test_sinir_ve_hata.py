"""Hafta 13 - Sınır (edge case), hata ve regresyon testleri.

Yalnızca "mutlu yol"u değil; sınır değerleri (tam 30 AKTS, ardışık dersler), hatalı girdileri,
yetkisiz erişimi ve bu hafta bulunup düzeltilen hataların (H-13-1..3) tekrar etmediğini sınar.
Çalıştırma:  python -m unittest discover tests -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from yardimci import uygulama, metin, istemci_ve_ogrenci, yonetici_istemcisi, sube_id, sorgu  # noqa: E402


def katalog_dersi(yonetici, kod, akts, gun, bas, bit):
    yonetici.post("/yonetici/katalog", data={"islem": "ders_ekle", "kod": kod, "ad": f"Test {kod}",
                                              "kredi": "3", "akts": str(akts)})
    ders_id = sorgu("SELECT Id FROM Ders WHERE DersKodu = ?", (kod,))[0][0]
    yonetici.post("/yonetici/katalog", data={"islem": "sube_ekle", "ders_id": str(ders_id),
                                              "hoca": f"Hoca {kod}", "gun": gun, "bas": bas, "bit": bit})
    return sube_id(kod)


class ProgramKurallariSinirTestleri(unittest.TestCase):
    """Program oluşturucunun kritik iş kuralları (K1-K6) ve sınır değerleri."""

    @classmethod
    def setUpClass(cls):
        y = yonetici_istemcisi()
        cls.t15a = katalog_dersi(y, "SNR151", 15, "Cuma", "08:00", "09:00")
        cls.t15b = katalog_dersi(y, "SNR152", 15, "Cuma", "09:00", "10:00")   # 09:00'da başlar: bitişe bitişik

    def test_tam_30_akts_kabul_fazlasi_ret(self):
        c = istemci_ve_ogrenci("sinir30")
        c.post(f"/program/ekle/{self.t15a}")
        c.post(f"/program/ekle/{self.t15b}")                       # 15 + 15 = 30 → sınırda, kabul
        self.assertIn("SNR152", metin(c.get("/dersler")))
        r = c.post(f"/program/ekle/{sube_id('ING101')}", follow_redirects=True)   # 30 + 3 = 33 → ret
        self.assertIn("AKTS sınırı aşılıyor (33 > 30)", metin(r))

    def test_ardisik_dersler_cakismaz(self):
        # 08:00-09:00 ile 09:00-10:00: bitiş saati hariç olduğu için çakışma YOK (en klasik sınır durumu)
        c = istemci_ve_ogrenci("ardisik")
        c.post(f"/program/ekle/{self.t15a}")
        r = c.post(f"/program/ekle/{self.t15b}", follow_redirects=True)
        self.assertNotIn("Çakışma Uyarısı", metin(r))

    def test_ayni_dersin_iki_subesi(self):
        c = istemci_ve_ogrenci("ikisube")
        c.post(f"/program/ekle/{sube_id('BIL101', 'Pazartesi')}")
        r = c.post(f"/program/ekle/{sube_id('BIL101', 'Çarşamba')}", follow_redirects=True)
        self.assertIn("zaten programınızda", metin(r))

    def test_olmayan_sube_404(self):
        c = istemci_ve_ogrenci("yoksube")
        self.assertEqual(c.post("/program/ekle/999999").status_code, 404)

    def test_bos_program_kaydedilemez_ve_paylasilamaz(self):
        c = istemci_ve_ogrenci("bosprog")
        r = c.post("/program/kaydet", follow_redirects=True)
        self.assertIn("Boş program kaydedilemez", metin(r))
        self.assertEqual(c.get("/paylas/olmayan-kod").status_code, 404)


class KimlikVeYetkiTestleri(unittest.TestCase):
    def test_giris_yapmadan_korumali_sayfalar(self):
        c = uygulama.app.test_client()
        for adres in ("/panel", "/dersler", "/rapor", "/karsilastir", "/oneri", "/takvim", "/rapor.csv"):
            self.assertEqual(c.get(adres).status_code, 302, adres)     # giriş sayfasına yönlendirir
        self.assertEqual(c.get("/yonetici/katalog").status_code, 302)

    def test_kayit_dogrulamasi(self):
        c = uygulama.app.test_client()
        for kadi, eposta, parola in (("ab", "x@y.z", "gizli123"),        # 2 karakter: alt sınırın altı
                                     ("a b", "x@y.z", "gizli123"),       # boşluklu
                                     ("abc", "eposta-yok", "gizli123"),  # @ yok
                                     ("abc", "x@y.z", "12345")):         # 5 karakter parola
            r = c.post("/kayit", data={"kullanici_adi": kadi, "eposta": eposta, "parola": parola})
            self.assertEqual(r.status_code, 200, kadi)                   # form hata mesajıyla geri döner
        self.assertEqual(c.post("/kayit", data={"kullanici_adi": "abc", "eposta": "abc@y.z",
                                                "parola": "123456"}).status_code, 302)   # tam sınırlar: kabul

    def test_regresyon_H13_3_buyuk_kucuk_harf_ayni_kullanici_adi(self):
        c = uygulama.app.test_client()
        c.post("/kayit", data={"kullanici_adi": "selim", "eposta": "selim@ornek.test", "parola": "gizli123"})
        r = c.post("/kayit", data={"kullanici_adi": "SELIM", "eposta": "selim2@ornek.test", "parola": "gizli123"})
        self.assertIn("zaten kayıtlı", metin(r))
        self.assertEqual(len(sorgu("SELECT 1 FROM Kullanici WHERE lower(KullaniciAdi) = 'selim'")), 1)


class KatalogDogrulamaTestleri(unittest.TestCase):
    def test_katalog_sinir_degerleri(self):
        y = yonetici_istemcisi()
        r = y.post("/yonetici/katalog", follow_redirects=True,
                   data={"islem": "ders_ekle", "kod": "AB", "ad": "Kısa", "kredi": "3", "akts": "16"})
        t = metin(r)
        self.assertIn("Ders kodu 3-10 karakter", t)
        self.assertIn("AKTS 1-15", t)
        self.assertFalse(sorgu("SELECT 1 FROM Ders WHERE DersKodu = 'AB'"))

    def test_ayni_hoca_ayni_saatte_iki_derste_olamaz(self):
        y = yonetici_istemcisi()
        ders_id = sorgu("SELECT Id FROM Ders WHERE DersKodu = 'ING101'")[0][0]
        r = y.post("/yonetici/katalog", follow_redirects=True,
                   data={"islem": "sube_ekle", "ders_id": str(ders_id), "hoca": "Dr. Ali Veli",
                         "gun": "Pazartesi", "bas": "10:00", "bit": "11:00"})   # Ali Veli 09-11 BIL101'de
        self.assertIn("bu saatte BIL101", metin(r))

    def test_bitis_baslangictan_once_olamaz(self):
        y = yonetici_istemcisi()
        ders_id = sorgu("SELECT Id FROM Ders WHERE DersKodu = 'ING101'")[0][0]
        once = len(sorgu("SELECT 1 FROM Sube"))
        y.post("/yonetici/katalog", data={"islem": "sube_ekle", "ders_id": str(ders_id), "hoca": "Test Hoca",
                                          "gun": "Cuma", "bas": "15:00", "bit": "14:00"})
        self.assertEqual(len(sorgu("SELECT 1 FROM Sube")), once)


class KarsilastirmaVeRaporHataTestleri(unittest.TestCase):
    def test_en_fazla_4_alternatif(self):
        c = istemci_ve_ogrenci("dortalt")
        for i in range(4):
            c.post("/karsilastir/yeni", data={"ad": f"A{i}", "sube": [str(sube_id("ING101"))]})
        r = c.post("/karsilastir/yeni", data={"ad": "A4", "sube": [str(sube_id("ING101"))]}, follow_redirects=True)
        self.assertIn("En fazla 4 alternatif", metin(r))

    def test_regresyon_H13_2_onceki_program_adi_cakismasi(self):
        # Hata: "Önceki program" adında bir alternatif varken başka bir alternatif uygulanınca 500 dönüyordu
        c = istemci_ve_ogrenci("adcakisma")
        c.post(f"/program/ekle/{sube_id('BIL101', 'Pazartesi')}")
        c.post("/karsilastir/yeni", data={"ad": "Önceki program", "sube": [str(sube_id("ING101"))]})
        c.post("/karsilastir/yeni", data={"ad": "Plan", "sube": [str(sube_id("FIZ101", "Perşembe"))]})
        oid = sorgu("SELECT Id FROM Ogrenci WHERE KullaniciId = (SELECT Id FROM Kullanici WHERE KullaniciAdi = 'adcakisma')")[0][0]
        plan = sorgu("SELECT Id FROM AlternatifProgram WHERE OgrenciId = ? AND Ad = 'Plan'", (oid,))[0][0]
        r = c.post(f"/karsilastir/uygula/{plan}")
        self.assertEqual(r.status_code, 302)                        # önceden 500
        adlar = {a for (a,) in sorgu("SELECT Ad FROM AlternatifProgram WHERE OgrenciId = ?", (oid,))}
        self.assertEqual(adlar, {"Önceki program", "Önceki program (2)"})

    def test_regresyon_H13_1_ozet_metni_ek_hatasi(self):
        c = istemci_ve_ogrenci("ozetek")
        c.post("/rapor/ders-ekle", data={"kod": "TAR101", "akts": "4", "harf": "BB", "donem": "2025-Güz"})
        t = metin(c.get("/rapor"))
        self.assertIn("gereken 120 AKTS'den 4 AKTS tamamlandı", t)
        self.assertNotIn("'ini", t)

    def test_bozuk_sayisal_girdi_coktürmez(self):
        c = istemci_ve_ogrenci("bozukgirdi")
        # "nan" ve 5.0 (4'lük sistem dışında) ortalama olarak kaydedilmemeli, sayfa çökmemeli
        c.post("/oneri", data={"islem": "profil", "ilgi": ["Yazılım", "Web ve Mobil"], "ort0": "nan", "ort3": "5.0"})
        self.assertFalse(sorgu("SELECT 1 FROM AlanBasarisi WHERE Ortalama > 4 OR Ortalama != Ortalama"))
        self.assertEqual(c.get("/oneri").status_code, 200)
        self.assertEqual(c.post("/rapor/ders-ekle", data={"kod": "X1", "akts": "dört", "harf": "AA",
                                                          "donem": "2025-Güz"}).status_code, 302)
        self.assertFalse(sorgu("SELECT 1 FROM TamamlananDers WHERE DersKodu = 'X1'"))


if __name__ == "__main__":
    unittest.main()
