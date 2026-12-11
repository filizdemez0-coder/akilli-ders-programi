"""Hafta 12 - Ders yükü ve ilerleme raporu birim testleri (veritabanı gerekmez).
Çalıştırmak için proje klasöründe:  python -m unittest discover tests -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from rapor import (yuk_ozeti, ilerleme_hesapla, not_kaydi_dogrula, bildirimler,  # noqa: E402
                   ozet_metni, csv_satirlari)


def o(ders_id, gun, bas, bit, akts=5, kredi=3):
    return {"DersId": ders_id, "DersKodu": f"D{ders_id}", "DersAdi": f"Ders {ders_id}", "AKTS": akts,
            "Kredi": kredi, "Gun": gun, "Baslangic": bas, "Bitis": bit}


def t(i, kod, akts, harf, donem="2025-Güz"):
    return {"Id": i, "DersKodu": kod, "AKTS": akts, "HarfNotu": harf, "Donem": donem}


class YukTestleri(unittest.TestCase):
    def test_gunluk_ve_toplam_yuk(self):
        y = yuk_ozeti([o(1, "Pazartesi", "09:00", "11:00"), o(1, "Çarşamba", "09:00", "10:00"),
                       o(2, "Pazartesi", "13:00", "15:30", akts=6, kredi=4)])
        self.assertEqual(y["gun_dk"]["Pazartesi"], 270)
        self.assertEqual(y["toplam_dk"], 330)
        self.assertEqual(y["haftalik_ders_saati"], 5.5)
        self.assertEqual(y["akts"], 11)                 # D1'in iki oturumu var, AKTS bir kez
        self.assertEqual(y["kredi"], 7)
        self.assertEqual(y["is_yuku_saat"], round(11 * 25 / 14, 1))
        self.assertEqual(y["en_yogun_gun"], "Pazartesi")
        self.assertEqual(y["bos_gunler"], ["Salı", "Perşembe", "Cuma"])
        self.assertEqual(y["denge_farki_dk"], 210)

    def test_bos_program(self):
        y = yuk_ozeti([])
        self.assertEqual((y["akts"], y["toplam_dk"], y["en_yogun_gun"], y["denge_farki_dk"]), (0, 0, None, 0))
        self.assertEqual(len(y["bos_gunler"]), 5)

    def test_yogun_gun(self):
        y = yuk_ozeti([o(1, "Salı", "08:00", "12:00"), o(2, "Salı", "13:00", "16:00")])   # 7 saat
        self.assertEqual(y["yogun_gunler"], ["Salı"])


class IlerlemeTestleri(unittest.TestCase):
    def test_gecilen_kalan_ve_gno(self):
        i = ilerleme_hesapla([t(1, "BIL101", 6, "AA"), t(2, "MAT101", 4, "CC"), t(3, "FIZ101", 5, "FF")], 20)
        self.assertEqual(i["gecilen_akts"], 10)        # FF geçilmiş sayılmaz
        self.assertEqual(i["kalan_akts"], 110)
        self.assertEqual(i["yuzde"], round(10 * 100 / 120, 1))
        self.assertEqual(i["planli_yuzde"], 25.0)      # (10 + 20) / 120
        self.assertEqual(i["gno"], round((4 * 6 + 2 * 4 + 0 * 5) / 15, 2))
        self.assertEqual([k["DersKodu"] for k in i["kalan_dersler"]], ["FIZ101"])
        self.assertEqual(i["tahmini_donem"], 3)         # kalan 90 AKTS / 30

    def test_tekrar_alinan_derste_son_not(self):
        i = ilerleme_hesapla([t(1, "FIZ101", 5, "FF", "2024-Güz"), t(2, "fiz101", 5, "BB", "2025-Bahar")])
        self.assertEqual(i["gecilen_akts"], 5)
        self.assertEqual(i["gno"], 3.0)
        self.assertEqual([k["Id"] for k in i["dikkate_alinmayan"]], [1])

    def test_hic_kayit_yok(self):
        i = ilerleme_hesapla([])
        self.assertIsNone(i["gno"])
        self.assertEqual((i["gecilen_akts"], i["yuzde"]), (0, 0.0))

    def test_mezuniyet_tamam(self):
        i = ilerleme_hesapla([t(n, f"D{n}", 30, "BB", f"D{n}") for n in range(4)], 30)
        self.assertEqual((i["yuzde"], i["planli_yuzde"], i["tahmini_donem"]), (100.0, 100.0, 0))


class DogrulamaVeBildirimTestleri(unittest.TestCase):
    def test_yanlis_veri_reddedilir(self):
        self.assertEqual(not_kaydi_dogrula("BIL101", 5, "BB", "2025-Güz"), [])
        hatalar = not_kaydi_dogrula("", "beş", "A+", "")
        self.assertEqual(len(hatalar), 4)
        self.assertTrue(not_kaydi_dogrula("BIL101", 0, "BB", "2025-Güz"))
        self.assertTrue(not_kaydi_dogrula("BIL101", 31, "BB", "2025-Güz"))

    def test_bildirimler(self):
        y = yuk_ozeti([o(1, "Salı", "08:00", "12:00", akts=16), o(2, "Salı", "13:00", "16:00", akts=16)])
        i = ilerleme_hesapla([t(1, "MAT101", 5, "DD")])
        metinler = " ".join(m for _, m in bildirimler(y, i, cakisma_sayisi=1, kaydedildi=False))
        for parca in ("sınır 30", "çakışma", "Salı günü 7 saat", "kaydedilmemiş", "Genel not ortalamanız 1.0"):
            self.assertIn(parca, metinler)

    def test_uyari_yoksa_basari(self):
        y = yuk_ozeti([o(1, "Pazartesi", "09:00", "11:00")])
        self.assertEqual(bildirimler(y, ilerleme_hesapla([]))[0][0], "basari")

    def test_ozet_ve_csv(self):
        y = yuk_ozeti([o(1, "Pazartesi", "09:00", "11:00")])
        i = ilerleme_hesapla([t(1, "BIL101", 6, "AA")], y["akts"])
        self.assertIn("1 ders, 5 AKTS", ozet_metni(y, i))
        satirlar = csv_satirlari(y, i, [o(1, "Pazartesi", "09:00", "11:00") | {"Baslangic": "09:00"}], [t(1, "BIL101", 6, "AA")])
        self.assertIn(["Mezuniyet", "Geçilen AKTS", 6], satirlar)


if __name__ == "__main__":
    unittest.main()
