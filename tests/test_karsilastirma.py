"""Hafta 11 - Program Karşılaştırma modülü birim testleri (veritabanı gerekmez).
Çalıştırmak için proje klasöründe:  python -m unittest discover tests -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from karsilastirma import (olcutleri_hesapla, gecerlilik_hatalari, puanla, karsilastir,  # noqa: E402
                           en_iyi_aciklamasi)


def o(ders_id, gun, bas, bit, akts=5, alan="Genel"):
    return {"SubeId": f"{ders_id}-{gun}", "DersId": ders_id, "DersKodu": f"D{ders_id}", "DersAdi": f"Ders {ders_id}",
            "AKTS": akts, "Alan": alan, "Gun": gun, "Baslangic": bas, "Bitis": bit}


class OlcutTestleri(unittest.TestCase):
    def test_olcutler(self):
        p = [o(1, "Pazartesi", "09:00", "11:00", 5, "Yazılım"),
             o(2, "Pazartesi", "13:00", "15:00", 6),
             o(3, "Salı", "09:00", "10:00", 4, "Yazılım")]
        m = olcutleri_hesapla(p, ["Yazılım"])
        self.assertEqual(m["akts"], 15)
        self.assertEqual(m["ders_sayisi"], 3)
        self.assertEqual(m["ilgi_uyumu"], 2)
        self.assertEqual(m["bos_gun"], 3)              # Çarşamba, Perşembe, Cuma
        self.assertEqual(m["en_yogun_dk"], 240)        # Pazartesi 2 + 2 saat
        self.assertEqual(m["cakisma"], 0)

    def test_bos_program(self):
        m = olcutleri_hesapla([])
        self.assertEqual((m["akts"], m["bos_gun"], m["en_yogun_dk"]), (0, 5, 0))
        self.assertEqual(gecerlilik_hatalari([], m), ["Program boş: en az bir ders seçin."])


class KuralTestleri(unittest.TestCase):
    def test_cakisma_gecersiz_yapar(self):
        p = [o(1, "Salı", "09:00", "11:00"), o(2, "Salı", "10:00", "12:00")]
        hatalar = gecerlilik_hatalari(p, olcutleri_hesapla(p))
        self.assertTrue(any("çakışma" in h for h in hatalar))

    def test_ardisik_dersler_gecerli(self):
        p = [o(1, "Salı", "09:00", "11:00"), o(2, "Salı", "11:00", "12:00")]   # bitiş hariç
        self.assertEqual(gecerlilik_hatalari(p, olcutleri_hesapla(p)), [])

    def test_akts_siniri(self):
        p = [o(i, "Pazartesi", f"{8 + 2 * i:02d}:00", f"{9 + 2 * i:02d}:00", akts=8) for i in range(4)]  # 32 AKTS
        hatalar = gecerlilik_hatalari(p, olcutleri_hesapla(p, akts_sinir=30))
        self.assertTrue(any("AKTS" in h for h in hatalar))

    def test_ayni_dersin_iki_subesi(self):
        p = [o(1, "Pazartesi", "09:00", "11:00"), o(1, "Çarşamba", "09:00", "11:00")]
        m = olcutleri_hesapla(p)
        self.assertEqual(m["akts"], 5)                 # ders bir kez sayılır
        self.assertTrue(any("D1" in h for h in gecerlilik_hatalari(p, m)))


class KarsilastirmaTestleri(unittest.TestCase):
    def test_puan_formulu(self):
        self.assertEqual(puanla({"ilgi_uyumu": 2, "bos_gun": 3, "en_yogun_dk": 240}), 3 * 2 + 2 * 3 - 2)

    def test_en_iyi_isaretlenir_gecersiz_sona(self):
        sonuc = karsilastir([
            {"kimlik": "a", "ad": "Yoğun", "oturumlar": [o(1, "Pazartesi", "09:00", "11:00"), o(2, "Salı", "09:00", "11:00"),
                                                       o(3, "Çarşamba", "09:00", "11:00")]},
            {"kimlik": "b", "ad": "Çakışmalı", "oturumlar": [o(1, "Salı", "09:00", "11:00"), o(2, "Salı", "10:00", "12:00")]},
            {"kimlik": "c", "ad": "Dengeli", "oturumlar": [o(1, "Pazartesi", "09:00", "11:00"), o(2, "Pazartesi", "13:00", "15:00"),
                                                         o(3, "Salı", "09:00", "11:00")]},
        ])
        self.assertEqual([s["kimlik"] for s in sonuc], ["c", "a", "b"])
        self.assertTrue(sonuc[0]["en_iyi"])
        self.assertEqual([s["sira"] for s in sonuc], [1, 2, None])
        self.assertIsNone(sonuc[2]["puan"])
        self.assertIn("Dengeli", en_iyi_aciklamasi(sonuc))

    def test_esitlikte_az_akts_one_gecer(self):
        sonuc = karsilastir([
            {"kimlik": 1, "ad": "A", "oturumlar": [o(1, "Pazartesi", "09:00", "11:00", akts=6)]},
            {"kimlik": 2, "ad": "B", "oturumlar": [o(2, "Pazartesi", "09:00", "11:00", akts=4)]},
        ])
        self.assertEqual(sonuc[0]["ad"], "B")

    def test_hic_gecerli_yok(self):
        sonuc = karsilastir([{"kimlik": 1, "ad": "Boş", "oturumlar": []}])
        self.assertFalse(any(s["en_iyi"] for s in sonuc))
        self.assertIn("Geçerli bir program yok", en_iyi_aciklamasi(sonuc))


if __name__ == "__main__":
    unittest.main()
