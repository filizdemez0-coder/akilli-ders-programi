"""Hafta 15 - Final sürüm duman (smoke) testi: tüm modüller birlikte ayakta mı?

Öğrenci, yönetici ve giriş yapmamış ziyaretçi için uygulamadaki her sayfayı açar ve sayfalardaki
tüm iç bağlantıları (menü, kısayollar, düğmeler) takip eder. Hiçbir bağlantı 404 ya da 500 vermemeli.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from yardimci import uygulama, istemci_ve_ogrenci, yonetici_istemcisi, sube_id, sorgu  # noqa: E402

ATLA = ("/cikis",)   # oturumu kapatır; ayrıca test ediliyor


def ic_baglantilar(html):
    return {h.split("#")[0] for h in re.findall(r'href="(/[^"]*)"', html)} - {""}


def tara(test, istemci, baslangic, beklenen=(200,)):
    """Başlangıç sayfalarından erişilebilen tüm iç bağlantıları gezer; durum kodlarını kontrol eder."""
    gorulen, kuyruk = set(), list(baslangic)
    while kuyruk:
        adres = kuyruk.pop()
        if adres in gorulen or adres.startswith(ATLA):
            continue
        gorulen.add(adres)
        yanit = istemci.get(adres)
        with test.subTest(adres=adres):
            test.assertIn(yanit.status_code, beklenen + (302,), adres)
        if yanit.status_code == 200 and "text/html" in yanit.content_type:
            kuyruk.extend(ic_baglantilar(yanit.get_data(as_text=True)) - gorulen)
    return gorulen


class FinalDumanTesti(unittest.TestCase):
    def test_saglik_ve_surum(self):
        veri = uygulama.app.test_client().get("/saglik").get_json()
        self.assertEqual(veri["durum"], "ok")
        self.assertEqual(veri["surum"], uygulama.SURUM)
        self.assertRegex(uygulama.SURUM, r"^1\.\d+\.\d+$")        # final sürüm: 1.x.y

    def test_ogrenci_tum_sayfalar(self):
        c = istemci_ve_ogrenci("final")
        c.post(f"/program/ekle/{sube_id('BIL101', 'Pazartesi')}")
        c.post("/program/kaydet")
        c.post("/rapor/ders-ekle", data={"kod": "TAR101", "akts": "4", "harf": "BB", "donem": "2025-Güz"})
        c.post("/karsilastir/yeni", data={"ad": "Alternatif", "sube": [str(sube_id("ING101"))]})
        gorulen = tara(self, c, ["/panel"])
        for sayfa in ("/panel", "/dersler", "/takvim", "/oneri", "/karsilastir", "/rapor", "/rapor.csv",
                      "/takvim/program.ics"):
            self.assertIn(sayfa, gorulen, f"{sayfa} menüden/kısayoldan erişilemiyor")
        kod = sorgu("SELECT PaylasimKodu FROM Program JOIN Ogrenci ON Ogrenci.Id = Program.OgrenciId "
                    "JOIN Kullanici ON Kullanici.Id = Ogrenci.KullaniciId WHERE KullaniciAdi = 'final'")[0][0]
        self.assertIn(f"/paylas/{kod}", gorulen)

    def test_yonetici_tum_sayfalar(self):
        gorulen = tara(self, yonetici_istemcisi(), ["/panel"])
        self.assertIn("/yonetici/katalog", gorulen)
        self.assertIn("/yonetici/ai-gunlugu", gorulen)

    def test_ziyaretci_sayfalari(self):
        gorulen = tara(self, uygulama.app.test_client(), ["/"])
        self.assertTrue({"/giris", "/kayit"} <= gorulen)


if __name__ == "__main__":
    unittest.main()
