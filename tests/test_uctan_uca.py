"""Hafta 13 - Uçtan uca test: bir öğrencinin uygulamadaki tüm yolculuğu tek senaryoda.

Kayıt → giriş → ders ekleme (çakışma uyarısı + zorla ekleme + çıkarma) → kaydetme → paylaşım →
takvim (.ics) → seçmeli öneri (yapay zekâ anahtarı yok → kural tabanlı yedek) → alternatif karşılaştırma
→ ders yükü raporu → CSV → çıkış. Her adım bir önceki adımın sonucunu kullanır.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from yardimci import uygulama, metin, sube_id, sorgu  # noqa: E402


class UctanUcaTest(unittest.TestCase):
    def test_ogrenci_yolculugu(self):
        uygulama._basarisiz_girisler.clear()
        c = uygulama.app.test_client()
        # 1) Kayıt ve giriş
        self.assertEqual(c.post("/kayit", data={"kullanici_adi": "yolcu", "eposta": "yolcu@ornek.test",
                                                "parola": "gizli123"}).status_code, 302)
        self.assertEqual(c.post("/giris", data={"kullanici_adi": "yolcu", "parola": "gizli123"}).status_code, 302)
        self.assertIn("Panel", metin(c.get("/panel")))

        # 2) Ders ekle; çakışan dersi önce uyarı, sonra zorla ekle, sonra çıkar
        c.post(f"/program/ekle/{sube_id('BIL101', 'Pazartesi')}")                 # Pzt 09-11
        r = c.post(f"/program/ekle/{sube_id('MAT101', 'Pazartesi')}")             # Pzt 10-12 → çakışır
        self.assertIn("Çakışma", metin(r))
        c.post(f"/program/ekle/{sube_id('MAT101', 'Pazartesi')}", data={"zorla": "1"})   # "Yine de ekle"
        self.assertIn("çakışma var", metin(c.post("/program/kaydet", follow_redirects=True)).lower())
        kayit = sorgu("SELECT ProgramDersleri.Id FROM ProgramDersleri JOIN Sube ON Sube.Id = SubeId "
                      "JOIN Ders ON Ders.Id = Sube.DersId JOIN Program ON Program.Id = ProgramId "
                      "JOIN Ogrenci ON Ogrenci.Id = Program.OgrenciId JOIN Kullanici ON Kullanici.Id = Ogrenci.KullaniciId "
                      "WHERE DersKodu = 'MAT101' AND KullaniciAdi = 'yolcu'")[0][0]
        c.post(f"/program/sil/{kayit}")
        c.post(f"/program/ekle/{sube_id('MAT101', 'Salı')}")                       # çakışmasız şube

        # 3) Kaydet ve paylaş (giriş yapmamış biri görebilmeli)
        c.post("/program/kaydet")
        kod = sorgu("SELECT PaylasimKodu FROM Program JOIN Ogrenci ON Ogrenci.Id = Program.OgrenciId "
                    "JOIN Kullanici ON Kullanici.Id = Ogrenci.KullaniciId WHERE KullaniciAdi = 'yolcu'")[0][0]
        self.assertTrue(kod)
        self.assertIn("MAT101", metin(uygulama.app.test_client().get(f"/paylas/{kod}")))

        # 4) Takvim: .ics dosyası haftalık tekrar eden etkinlikler içerir
        ics = c.get("/takvim/program.ics").get_data(as_text=True)
        self.assertIn("BEGIN:VCALENDAR", ics)
        self.assertEqual(ics.count("BEGIN:VEVENT"), 2)
        self.assertIn("RRULE:FREQ=WEEKLY", ics)

        # 5) Seçmeli öneri: yapay zekâ anahtarı yok → kural tabanlı yedek, yine de öneri gelir
        c.post("/oneri", data={"islem": "profil", "ilgi": ["Yazılım"], "ort0": "3.5"})
        r = c.post("/oneri", data={"islem": "oneri"}, follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("kural tabanlı", metin(r).lower())
        self.assertIn("SEC302", metin(r))          # Yazılım alanındaki seçmeli, programla çakışmıyor

        # 6) Karşılaştırma: mevcut program + 1 alternatif, en iyi işaretli
        c.post("/karsilastir/yeni", data={"ad": "Hafif plan", "sube": [str(sube_id("ING101"))]})
        t = metin(c.get("/karsilastir"))
        self.assertIn("Hafif plan", t)
        self.assertIn("En iyi", t)

        # 7) Rapor ve CSV: aynı sayılar (11 AKTS = BIL101 5 + MAT101 6)
        c.post("/rapor/ders-ekle", data={"kod": "TAR101", "akts": "4", "harf": "BB", "donem": "2025-Güz"})
        t = metin(c.get("/rapor"))
        self.assertIn("11 / 30", t)
        self.assertIn("4 / 120 AKTS", t)
        csv = c.get("/rapor.csv").get_data(as_text=True)
        self.assertIn("AKTS;11", csv)
        self.assertIn("Geçilen AKTS;4", csv)

        # 8) Çıkış: korumalı sayfalar kapanır
        c.get("/cikis")
        self.assertEqual(c.get("/rapor").status_code, 302)


if __name__ == "__main__":
    unittest.main()
