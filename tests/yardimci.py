"""Entegrasyon/uçtan uca test dosyalarının ortak hazırlığı (Hafta 13).

Uygulama ilk kez içe aktarılmadan ÖNCE geçici bir veritabanı yolu verilir; böylece testler
proje.db'ye dokunmaz ve gerçek harici API'lere (Calendarific, Gemini) gitmez.
"""
import html
import os
import re
import sys
import tempfile

if "app" not in sys.modules:
    os.environ["VERITABANI_YOLU"] = os.path.join(tempfile.mkdtemp(), "test.db")
    os.environ.pop("TATIL_API_ANAHTARI", None)
    os.environ.pop("GEMINI_API_KEY", None)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import app as uygulama  # noqa: E402,F401


def metin(yanit):
    """HTML yanıtını etiketsiz, tek boşluklu düz metne çevirir."""
    govde = re.sub(r"<(style|script)[^>]*>.*?</\1>", " ", yanit.get_data(as_text=True), flags=re.S)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", govde)))


def istemci_ve_ogrenci(ad):
    """Yeni bir öğrenci hesabı açar, giriş yapar ve test istemcisini döndürür."""
    uygulama._basarisiz_girisler.clear()
    c = uygulama.app.test_client()
    c.post("/kayit", data={"kullanici_adi": ad, "eposta": f"{ad}@ornek.test", "parola": "gizli123"})
    c.post("/giris", data={"kullanici_adi": ad, "parola": "gizli123"})
    return c


def yonetici_istemcisi():
    uygulama._basarisiz_girisler.clear()
    c = uygulama.app.test_client()
    c.post("/giris", data={"kullanici_adi": "admin", "parola": "admin123"})
    return c


def sube_id(kod, gun=None):
    with uygulama.app.app_context():
        conn = uygulama.db_baglantisi()
        sorgu = "SELECT Sube.Id FROM Sube JOIN Ders ON Ders.Id = Sube.DersId WHERE DersKodu = ?"
        satir = conn.execute(sorgu + (" AND Gun = ?" if gun else ""), (kod, gun) if gun else (kod,)).fetchone()
        return satir[0] if satir else None


def sorgu(sql, parametreler=()):
    with uygulama.app.app_context():
        return uygulama.db_baglantisi().execute(sql, parametreler).fetchall()
