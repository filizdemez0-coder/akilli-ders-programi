"""Hafta 14 - Arayüz, erişilebilirlik ve dağıtım hazırlığı testleri.

- Her sayfadaki form alanlarının ekran okuyucunun okuyabileceği bir etiketi var mı (label for/id, label içinde ya da aria-label)?
- Menüde etkin sayfa aria-current ile işaretli mi, "İçeriğe geç" bağlantısı var mı?
- YONETICI_PAROLASI tanımlıyken varsayılan yönetici parolası geçersiz mi ve ipucu gizleniyor mu?
"""
import os
import sqlite3
import sys
import tempfile
import unittest
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(__file__))
from yardimci import uygulama, istemci_ve_ogrenci, yonetici_istemcisi  # noqa: E402
from werkzeug.security import check_password_hash  # noqa: E402


class EtiketDenetcisi(HTMLParser):
    def __init__(self):
        super().__init__()
        self.label_derinligi, self.for_idler, self.alanlar = 0, set(), []

    def handle_starttag(self, etiket, nitelikler):
        n = dict(nitelikler)
        if etiket == "label":
            self.label_derinligi += 1
            if n.get("for"):
                self.for_idler.add(n["for"])
        elif etiket in ("input", "select", "textarea") and n.get("type") not in ("hidden", "submit"):
            self.alanlar.append((n.get("name") or n.get("id"), n.get("id"), bool(n.get("aria-label")),
                                 self.label_derinligi > 0))

    def handle_endtag(self, etiket):
        if etiket == "label":
            self.label_derinligi -= 1

    def etiketsizler(self):
        return [ad for ad, kimlik, aria, icinde in self.alanlar
                if not (aria or icinde or (kimlik and kimlik in self.for_idler))]


def etiketsiz_alanlar(html):
    d = EtiketDenetcisi()
    d.feed(html)
    return d.etiketsizler()


class ErisilebilirlikTestleri(unittest.TestCase):
    def test_tum_form_alanlari_etiketli(self):
        c = istemci_ve_ogrenci("erisim")
        c.post("/program/ekle/1")
        c.post("/program/kaydet")
        y = yonetici_istemcisi()
        kamu = uygulama.app.test_client()
        for istemci, adres in ((kamu, "/giris"), (kamu, "/kayit"), (c, "/panel"), (c, "/dersler"), (c, "/oneri"),
                               (c, "/karsilastir"), (c, "/rapor"), (c, "/takvim"), (y, "/yonetici/katalog")):
            with self.subTest(adres=adres):
                self.assertEqual(etiketsiz_alanlar(istemci.get(adres).get_data(as_text=True)), [])

    def test_menu_aria_current_ve_icerige_gec(self):
        html = istemci_ve_ogrenci("menu").get("/rapor").get_data(as_text=True)
        self.assertIn('href="#icerik"', html)
        self.assertIn('id="icerik"', html)
        self.assertRegex(html, r'href="/rapor" class="aktif" aria-current="page"')
        self.assertNotRegex(html, r'href="/panel" class="[^"]*" aria-current')


class DagitimHazirligiTestleri(unittest.TestCase):
    def test_yonetici_parolasi_ortam_degiskeninden(self):
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
        from init_db import veritabanini_kur
        yol = os.path.join(tempfile.mkdtemp(), "kurulum.db")
        os.environ["YONETICI_PAROLASI"] = "Guclu-Parola-2026"
        try:
            veritabanini_kur(yol)
            ipucu = uygulama.app.test_client().get("/giris").get_data(as_text=True)
        finally:
            del os.environ["YONETICI_PAROLASI"]
        conn = sqlite3.connect(yol)
        ozet = conn.execute("SELECT ParolaHash FROM Kullanici WHERE KullaniciAdi = 'admin'").fetchone()[0]
        conn.close()
        self.assertTrue(check_password_hash(ozet, "Guclu-Parola-2026"))
        self.assertFalse(check_password_hash(ozet, "admin123"))
        self.assertNotIn("admin123", ipucu)
        self.assertIn("admin123", uygulama.app.test_client().get("/giris").get_data(as_text=True))   # varsayılan kurulum

    def test_depoda_gizli_anahtar_yok(self):
        kok = os.path.join(os.path.dirname(__file__), "..")
        supheli = ("AIza", "sk-ant-", "BEGIN PRIVATE KEY")
        for klasor, _, dosyalar in os.walk(kok):
            if any(p in klasor for p in (".git", ".venv", "__pycache__", "node_modules")):
                continue
            for ad in dosyalar:
                if ad.endswith((".py", ".md", ".yaml", ".txt", ".toml", ".json", ".example", ".cfg")):
                    with open(os.path.join(klasor, ad), encoding="utf-8", errors="ignore") as f:
                        icerik = f.read()
                    for s in supheli:
                        with self.subTest(dosya=ad, kalip=s):
                            self.assertNotIn(s, icerik.replace('"AIza", "sk-ant-", "BEGIN PRIVATE KEY"', ""))


if __name__ == "__main__":
    unittest.main()
