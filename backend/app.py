from flask import Flask, request, redirect, url_for, session, render_template_string, abort, flash, g, Response
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import functools
import os
import secrets
import sys
import threading
import time
from datetime import timedelta
from werkzeug.middleware.proxy_fix import ProxyFix

from sema import sema_guncelle, ornek_veri_ekle, ALANLAR
from db_manager import DB_PATH, baglanti_al
from sayfalar import (KAMU_SABLON, KAMU_SON, ANA_SAYFA, GIRIS_SAYFASI, KAYIT_SAYFASI,
                      UYGULAMA_SABLON, UYGULAMA_SON, PANEL, DERSLER, CAKISMA_UYARISI, PAYLAS,
                      KATALOG_YONETIMI, MESAJ_SAYFASI, TAKVIM, ONERI, AI_GUNLUGU, KARSILASTIRMA, RAPOR)
from cakisma import (GUNLER, zaman_araligi_dogrula, yeni_oturum_cakismalari,
                     program_cakismalari, dakikaya_cevir)
import takvim
import oneri
import karsilastirma
import rapor
import csv
import io

# -------------------------------------------------------------
# ORTAM DEĞİŞKENLERİ (Hafta 7 - Canlı Dağıtım)
#   GIZLI_ANAHTAR    : oturum çerezlerini imzalayan anahtar (bulutta mutlaka tanımlanır)
#   VERITABANI_YOLU  : SQLite dosyasının yolu (varsayılan: database/proje.db)
#   CANLI_ORTAM      : "1" ise HTTPS'e özel güvenli çerez ayarları açılır
#   PORT             : bulut platformunun verdiği port (Render/Railway otomatik tanımlar)
#   TATIL_API_ANAHTARI : (Hafta 9) Calendarific resmî tatil API anahtarı - isteğe bağlı
#   GEMINI_API_KEY     : (Hafta 10) Google Gemini API anahtarı (ücretsiz) - isteğe bağlı; yoksa kural tabanlı öneri
# Hiçbiri tanımlı değilse uygulama yerelde eskisi gibi çalışır.
# -------------------------------------------------------------
CANLI_ORTAM = os.environ.get("CANLI_ORTAM") == "1"

# Anlamsal sürümleme (MAJOR.MINOR.PATCH) - Hafta 8: vize ara sürümü
SURUM = "0.14.0"

app = Flask(__name__)
app.secret_key = os.environ.get("GIZLI_ANAHTAR", "akillidersprogrami_gizli_anahtar")
# Hafta 10 düzeltmesi: canlıda anahtar unutulursa depodaki herkesin bildiği anahtar KULLANILMAZ
# (aksi hâlde oturum çerezi taklit edilip yönetici olunabilirdi). Bunun yerine her açılışta rastgele,
# güçlü bir anahtar üretilir; tek bedeli, uygulama yeniden başlayınca kullanıcıların tekrar giriş yapmasıdır.
if CANLI_ORTAM and not os.environ.get("GIZLI_ANAHTAR"):
    app.secret_key = secrets.token_hex(32)
    print("UYARI: GIZLI_ANAHTAR tanımlı değil; geçici rastgele anahtar üretildi.", file=sys.stderr)
# Oturum yönetimi (Hafta 5): 30 dk sonra oturum düşer, çerez JavaScript ile okunamaz
app.config.update(
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=CANLI_ORTAM,   # canlıda çerez yalnızca HTTPS ile gönderilir
)
# Bulut platformları uygulamanın önüne bir vekil sunucu (proxy) koyar; gerçek https adresini
# ve istemci IP'sini doğru görmek için X-Forwarded-* başlıklarına güvenilir.
if CANLI_ORTAM:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

# Veritabanı yolu ve bağlantılar veri erişim katmanından (db_manager.py) gelir
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Veritabanı dosyası yoksa (ör. bulutta boş bir diskte ilk açılış) tabloları ve örnek verileri oluştur
if not os.path.exists(DB_PATH):
    sys.path.insert(0, os.path.join(BASE_DIR, ".."))
    from init_db import veritabanini_kur
    veritabanini_kur(DB_PATH)

AKTIF_DONEM = "2026-Güz"


@app.context_processor
def ortak_sablon_degiskenleri():
    """Hafta 14: YONETICI_PAROLASI tanımlıysa varsayılan yönetici parolası geçersizdir; giriş
    sayfasındaki "admin / admin123" ipucu da gösterilmez (canlıda herkes yönetici olamasın)."""
    return {"yonetici_ipucu": not os.environ.get("YONETICI_PAROLASI")}
AKTS_UST_SINIR = 30   # İş kuralı: bir dönemde en fazla 30 AKTS alınabilir

# Kaba kuvvet (brute force) koruması - Hafta 8 düzeltmesi:
# aynı kullanıcı adı + IP için 5 dakikada 5 hatalı giriş olursa hesap 5 dakika kilitlenir.
GIRIS_DENEME_SINIRI = 5
GIRIS_KILIT_SURESI = 5 * 60
_basarisiz_girisler = {}
_giris_kilidi = threading.Lock()


def _giris_anahtari(kadi):
    return f"{kadi.lower()}|{request.remote_addr}"


def giris_kilitli_mi(kadi):
    """Kilitliyse kalan saniyeyi, değilse 0 döndürür."""
    simdi = time.time()
    with _giris_kilidi:
        denemeler = [z for z in _basarisiz_girisler.get(_giris_anahtari(kadi), []) if simdi - z < GIRIS_KILIT_SURESI]
        _basarisiz_girisler[_giris_anahtari(kadi)] = denemeler
        if len(denemeler) >= GIRIS_DENEME_SINIRI:
            return int(GIRIS_KILIT_SURESI - (simdi - denemeler[0])) + 1
    return 0


def basarisiz_giris_kaydet(kadi):
    with _giris_kilidi:
        _basarisiz_girisler.setdefault(_giris_anahtari(kadi), []).append(time.time())


def basarisiz_girisleri_temizle(kadi):
    with _giris_kilidi:
        _basarisiz_girisler.pop(_giris_anahtari(kadi), None)


def db_baglantisi():
    conn = baglanti_al()   # db_manager: tek veritabanı yolu + FK denetimi açık
    g.setdefault("_baglantilar", []).append(conn)
    return conn


@app.context_processor
def surum_bilgisi():
    return {"surum": SURUM}


@app.teardown_appcontext
def baglantilari_kapat(_hata):
    # Bir hata oluşsa bile açık kalan bağlantıları kapat (veritabanı kilitlenmesin)
    for c in g.pop("_baglantilar", []):
        c.close()


# Uygulama açılırken şemayı güncelle (Hafta 6-7 sütunları) ve örnek verileri tamamla
# Not: "with sqlite3.connect(...)" bağlantıyı KAPATMAZ (yalnızca commit eder); bu yüzden açıkça kapatılır.
_c = baglanti_al()
try:
    sema_guncelle(_c)
    ornek_veri_ekle(_c)
finally:
    _c.close()


# ---------------- Ortak sayfa şablonu (arayüz: sayfalar.py) ----------------
def sayfa(govde, **baglam):
    baglam.setdefault("baslik", "Akıllı Ders Programı")
    baglam.setdefault("aktif", "")
    return render_template_string(UYGULAMA_SABLON + govde + UYGULAMA_SON, **baglam)


def mesaj_sayfasi(ikon, baslik, aciklama, kod):
    return sayfa(MESAJ_SAYFASI, ikon=ikon, baslik=baslik, aciklama=aciklama), kod


@app.errorhandler(403)
def hata_403(_e):
    return mesaj_sayfasi("🔒", "Bu işlem için yetkiniz yok",
                         "Yalnızca kendi kayıtlarınızı değiştirebilirsiniz.", 403)


@app.errorhandler(404)
def hata_404(_e):
    return mesaj_sayfasi("🔍", "Sayfa bulunamadı",
                         "Aradığınız kayıt silinmiş ya da bağlantı hatalı olabilir.", 404)


# ---------------- Yetkilendirme dekoratörleri (Hafta 5) ----------------
def giris_gerekli(f):
    @functools.wraps(f)
    def sarmal(*args, **kwargs):
        if 'kullanici_id' not in session:
            return redirect(url_for('giris'))
        return f(*args, **kwargs)
    return sarmal


def yonetici_gerekli(f):
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if 'kullanici_id' not in session:
            return redirect(url_for('giris'))
        if session.get('rol') != 'yonetici':
            return mesaj_sayfasi("🔒", "403 · Yetkisiz erişim",
                                 "Bu sayfaya yalnızca Yönetici rolündeki kullanıcılar erişebilir.", 403)
        return f(*args, **kwargs)
    return decorated_function


# Sağlık kontrolü: bulut platformu uygulamanın ayakta olduğunu bu adresle anlar
@app.route('/saglik')
def saglik():
    ders_sayisi = db_baglantisi().execute("SELECT COUNT(*) FROM Ders").fetchone()[0]
    return {"durum": "ok", "surum": SURUM, "ders_sayisi": ders_sayisi}


# 1. Ana Sayfa
@app.route('/')
def ana_sayfa():
    if 'kullanici_id' in session:
        return redirect(url_for('panel'))
    return kamu_sayfa(ANA_SAYFA, baslik="Ana Sayfa")


def kamu_sayfa(govde, **baglam):
    """Herkese açık sayfaları (ana sayfa, giriş, kayıt) ortak şablonla oluşturur."""
    return render_template_string(KAMU_SABLON + govde + KAMU_SON, **baglam)


# 2. Kayıt Ol (Register) - Şifre Hash'lenerek kaydedilir
@app.route('/kayit', methods=['GET', 'POST'])
def kayit():
    if 'kullanici_id' in session:
        return redirect(url_for('panel'))
    mesaj = ""
    if request.method == 'POST':
        # Hafta 8 düzeltmesi: baştaki/sondaki boşluklar atılır, e-posta küçük harfe çevrilir
        kadi = request.form['kullanici_adi'].strip()
        eposta = request.form['eposta'].strip().lower()
        sifre = request.form['parola']

        # Sunucu tarafı doğrulama (tarayıcıdaki kontroller atlanabilir)
        if len(kadi) < 3 or " " in kadi or len(sifre) < 6 or "@" not in eposta:
            return kamu_sayfa(KAYIT_SAYFASI, baslik="Kayıt Ol",
                              mesaj="Kullanıcı adı boşluksuz ve en az 3, şifre en az 6 karakter olmalı ve geçerli bir e-posta girilmeli.")

        parola_hash = generate_password_hash(sifre)

        # Hafta 13 düzeltmesi (H-13-3): "ali" varken "ALI" ya da "Ali" kaydolamaz; aksi hâlde
        # iki hesap aynı kişi gibi görünür ve birbirinin yerine geçebilirdi.
        conn = db_baglantisi()
        if conn.execute("SELECT 1 FROM Kullanici WHERE lower(KullaniciAdi) = lower(?)", (kadi,)).fetchone():
            conn.close()
            return kamu_sayfa(KAYIT_SAYFASI, baslik="Kayıt Ol", mesaj="Bu kullanıcı adı zaten kayıtlı!")
        conn.close()

        try:
            conn = db_baglantisi()
            conn.execute("INSERT INTO Kullanici (KullaniciAdi, Eposta, ParolaHash, Rol) VALUES (?, ?, ?, 'ogrenci')",
                         (kadi, eposta, parola_hash))
            conn.commit()
            conn.close()
            return redirect(url_for('giris'))
        except sqlite3.IntegrityError:
            mesaj = "Bu kullanıcı adı veya e-posta zaten kayıtlı!"

    return kamu_sayfa(KAYIT_SAYFASI, baslik="Kayıt Ol", mesaj=mesaj)


# 3. Giriş Yap (Login) - Hash doğrulaması ve Session başlatma
@app.route('/giris', methods=['GET', 'POST'])
def giris():
    if 'kullanici_id' in session:
        return redirect(url_for('panel'))
    mesaj = ""
    if request.method == 'POST':
        kadi = request.form['kullanici_adi'].strip()
        sifre = request.form['parola']

        kalan = giris_kilitli_mi(kadi)
        if kalan:
            return kamu_sayfa(GIRIS_SAYFASI, baslik="Giriş Yap",
                              mesaj=f"Çok fazla hatalı deneme yapıldı. Lütfen {kalan // 60 + 1} dakika sonra tekrar deneyin."), 429

        conn = db_baglantisi()
        kullanici = conn.execute("SELECT * FROM Kullanici WHERE KullaniciAdi = ?", (kadi,)).fetchone()
        conn.close()

        if kullanici and check_password_hash(kullanici['ParolaHash'], sifre):
            basarisiz_girisleri_temizle(kadi)
            session.clear()              # oturum sabitleme (session fixation) saldırısına karşı
            session.permanent = True     # PERMANENT_SESSION_LIFETIME geçerli olsun
            session['kullanici_id'] = kullanici['Id']
            session['kullanici_adi'] = kullanici['KullaniciAdi']
            session['rol'] = kullanici['Rol']
            return redirect(url_for('panel'))
        else:
            basarisiz_giris_kaydet(kadi)
            # Hangi alanın yanlış olduğu söylenmez (kullanıcı adı tahminini zorlaştırır)
            mesaj = "Hatalı kullanıcı adı veya şifre!"

    return kamu_sayfa(GIRIS_SAYFASI, baslik="Giriş Yap", mesaj=mesaj)


# 4. Kullanıcı Paneli (Herkes giriş yapınca görür)
@app.route('/panel')
@giris_gerekli
def panel():
    conn = db_baglantisi()
    program = program_getir_veya_olustur(conn, session['kullanici_id'])
    secilenler = program_dersleri(conn, program["Id"])
    yonetici = None
    if session.get('rol') == 'yonetici':
        yonetici = {t: conn.execute(f"SELECT COUNT(*) FROM {tablo}").fetchone()[0]
                    for t, tablo in (("ders", "Ders"), ("sube", "Sube"), ("kullanici", "Kullanici"))}
    conn.close()
    cakismalar = program_cakismalari([sube_oturum(s) for s in secilenler])
    cakisan_ids = {c["a"]["SubeId"] for c in cakismalar} | {c["b"]["SubeId"] for c in cakismalar}
    return sayfa(PANEL, baslik="Panel", aktif="panel", program=program,
                 ders_sayisi=len(secilenler), akts=sum(s["AKTS"] for s in secilenler),
                 akts_sinir=AKTS_UST_SINIR, cakisma_sayisi=len(cakismalar), yonetici=yonetici,
                 iz=haftalik_izgara(secilenler, cakisan_ids))


# 5. Yöneticiye Özel Korunan Sayfa (Yetkisizler giremez)
@app.route('/admin-paneli')
@yonetici_gerekli
def admin_paneli():
    return mesaj_sayfasi("✅", "Yönetici sayfası",
                         "Rol tabanlı erişim kontrolü çalışıyor: bu sayfayı yalnızca yönetici rolü görebilir.", 200)


# 6. Çıkış Yap (Logout)
@app.route('/cikis')
def cikis():
    session.clear()
    return redirect(url_for('giris'))


# =============================================================
# HAFTA 6: Çekirdek Modül A - Ders Kataloğu ve Program Oluşturucu
# =============================================================
#
# Veri modeli ve ilişkiler:
#   Ders 1 ── N Sube            (bir dersin birden çok şubesi olur)
#   Kullanici 1 ── 1 Ogrenci    (Ogrenci.KullaniciId ile giriş hesabına bağlanır)
#   Ogrenci 1 ── 1 Program      (her öğrencinin aktif dönem programı)
#   Program N ── N Sube         (ProgramDersleri köprü tablosu ile)
#   Ogrenci 1 ── N AlternatifProgram N ── N Sube   (Hafta 11, AlternatifDersleri ile)
#   Ogrenci 1 ── N TamamlananDers                  (Hafta 12, mezuniyet ilerlemesi)
#
# İş kuralları (program_ekle içinde sırasıyla uygulanır):
#   K1. Şube gerçekten var olmalı (yoksa 404)
#   K2. Aynı dersin iki şubesi aynı programda olamaz
#   K3. Toplam AKTS, AKTS_UST_SINIR'ı aşamaz
#   K4. (Hafta 7) Zaman çakışması varsa uyarı verilir; öğrenci onaylarsa eklenir
#   K5. Programı yalnızca sahibi değiştirebilir (sahiplik kontrolü)
#   K6. Çakışma içeren program "kaydedilemez" (kesinleştirilemez)

def sube_oturum(satir):
    """Veritabanı satırını çakışma modülünün beklediği sözlüğe çevirir."""
    return {
        "SubeId": satir["SubeId"],
        "DersKodu": satir["DersKodu"],
        "DersAdi": satir["DersAdi"],
        "HocaAdi": satir["HocaAdi"],
        "Gun": satir["Gun"],
        "Baslangic": satir["Saat"],
        "Bitis": satir["BitisSaati"],
    }


SUBE_SORGUSU = """
    SELECT Sube.Id AS SubeId, Sube.DersId, Ders.DersKodu, Ders.DersAdi, Ders.Kredi, Ders.AKTS,
           Ders.Secmeli, Ders.Alan, Sube.HocaAdi, Sube.Gun, Sube.Saat, Sube.BitisSaati
    FROM Sube JOIN Ders ON Sube.DersId = Ders.Id
"""


def ogrenci_id_bul(conn, kullanici_id):
    """Kullanici (giriş hesabı) 1 ── 1 Ogrenci. Program tablosu Ogrenci'ye bağlıdır;
    giriş yapan hesabın öğrenci kaydı yoksa otomatik oluşturulur."""
    satir = conn.execute("SELECT Id FROM Ogrenci WHERE KullaniciId = ?", (kullanici_id,)).fetchone()
    if satir:
        return satir["Id"]
    k = conn.execute("SELECT KullaniciAdi FROM Kullanici WHERE Id = ?", (kullanici_id,)).fetchone()
    yeni_id = conn.execute(
        "INSERT INTO Ogrenci (Ad, Soyad, OgrenciNo, KullaniciId) VALUES (?, ?, ?, ?)",
        (k["KullaniciAdi"] if k else "Öğrenci", "-", f"K{kullanici_id:06d}", kullanici_id),
    ).lastrowid
    conn.commit()
    return yeni_id


def program_getir_veya_olustur(conn, kullanici_id):
    ogrenci_id = ogrenci_id_bul(conn, kullanici_id)
    program = conn.execute("SELECT * FROM Program WHERE OgrenciId = ?", (ogrenci_id,)).fetchone()
    if program:
        return program
    conn.execute("INSERT INTO Program (OgrenciId, Donem) VALUES (?, ?)", (ogrenci_id, AKTIF_DONEM))
    conn.commit()
    return conn.execute("SELECT * FROM Program WHERE OgrenciId = ?", (ogrenci_id,)).fetchone()


def program_dersleri(conn, program_id):
    return conn.execute(
        SUBE_SORGUSU.replace("SELECT ", "SELECT ProgramDersleri.Id AS KayitId, ", 1)
        + " JOIN ProgramDersleri ON ProgramDersleri.SubeId = Sube.Id WHERE ProgramDersleri.ProgramId = ?",
        (program_id,),
    ).fetchall()


def haftalik_izgara(dersler, cakisan_ids):
    """Dersleri haftalık zaman ızgarasına yerleştirir (30 dakikalık satırlar).
    Aynı günde çakışan dersler yan yana gösterilir."""
    gunler = GUNLER[:5]
    if any(d["Gun"] in GUNLER[5:] for d in dersler):
        gunler = GUNLER[:7]
    bas = min([8 * 60] + [dakikaya_cevir(d["Saat"]) // 60 * 60 for d in dersler])
    bit = max([17 * 60] + [-(-dakikaya_cevir(d["BitisSaati"]) // 60) * 60 for d in dersler])
    satir = lambda dk: (dk - bas) // 30 + 2          # 1. satır gün başlıkları
    # Çakışan dersler yan yana şeritlere (lane) yerleştirilir: her ders, kendisiyle örtüşen
    # önceki derslerin kullanmadığı ilk şeride girer; grup içindeki şerit sayısı genişliği belirler.
    bloklar = []
    for gun in gunler:
        gunun = sorted((d for d in dersler if d["Gun"] == gun), key=lambda d: dakikaya_cevir(d["Saat"]))
        grup, grup_bitis = [], -1
        for d in gunun + [None]:
            b1 = dakikaya_cevir(d["Saat"]) if d else None
            if d is None or b1 >= grup_bitis:          # yeni çakışma grubu başlıyor
                for b in grup:
                    b["serit_sayisi"] = max(x["serit"] for x in grup) + 1
                bloklar += grup
                grup, grup_bitis = [], -1
                if d is None:
                    break
            b2 = dakikaya_cevir(d["BitisSaati"])
            dolu = {x["serit"] for x in grup if x["_b2"] > b1}
            serit = next(i for i in range(len(grup) + 1) if i not in dolu)
            grup.append({**dict(d), "_b1": b1, "_b2": b2, "serit": serit,
                         "sutun": gunler.index(gun) + 2, "satir": satir(b1),
                         "uzunluk": max(1, (b2 - b1) // 30), "cakisan": d["SubeId"] in cakisan_ids})
            grup_bitis = max(grup_bitis, b2)
    saatler = [{"etiket": f"{dk // 60:02d}:00", "satir": satir(dk)} for dk in range(bas, bit, 60)]
    return {"gunler": gunler, "saatler": saatler, "bloklar": bloklar, "satir": (bit - bas) // 30}


@app.route('/dersler')
@giris_gerekli
def dersler():
    conn = db_baglantisi()
    program = program_getir_veya_olustur(conn, session['kullanici_id'])
    katalog = conn.execute(SUBE_SORGUSU + " ORDER BY Ders.DersKodu, Sube.Gun").fetchall()
    secilenler = program_dersleri(conn, program["Id"])
    conn.close()

    # HAFTA 7 entegrasyonu: programdaki tüm çakışmaları hesapla
    cakismalar = program_cakismalari([sube_oturum(s) for s in secilenler])
    cakisan_ids = {c["a"]["SubeId"] for c in cakismalar} | {c["b"]["SubeId"] for c in cakismalar}

    # Katalogda her şube için "programımla çakışıyor mu?" bilgisini önceden göster
    mevcut = [sube_oturum(s) for s in secilenler]
    secili_sube_ids = {s["SubeId"] for s in secilenler}
    secili_ders_ids = {s["DersId"] for s in secilenler}
    katalog_satirlari = []
    for k in katalog:
        cak = [] if k["SubeId"] in secili_sube_ids else yeni_oturum_cakismalari(sube_oturum(k), mevcut)
        katalog_satirlari.append({**dict(k), "cakisma": cak,
                                  "secili": k["SubeId"] in secili_sube_ids,
                                  "ders_secili": k["DersId"] in secili_ders_ids})

    toplam_akts = sum(s["AKTS"] for s in secilenler)

    return sayfa(DERSLER, baslik="Ders Programım", aktif="dersler", program=program, secilenler=secilenler,
         katalog=katalog_satirlari, cakismalar=cakismalar, cakisan_ids=cakisan_ids,
         iz=haftalik_izgara(secilenler, cakisan_ids),
         toplam_akts=toplam_akts, akts_sinir=AKTS_UST_SINIR)


@app.route('/program/ekle/<int:sube_id>', methods=['POST'])
@giris_gerekli
def program_ekle(sube_id):
    zorla = request.form.get('zorla') == '1'
    conn = db_baglantisi()
    program = program_getir_veya_olustur(conn, session['kullanici_id'])

    # K1: Şube var mı?
    yeni = conn.execute(SUBE_SORGUSU + " WHERE Sube.Id = ?", (sube_id,)).fetchone()
    if not yeni:
        conn.close()
        abort(404)

    secilenler = program_dersleri(conn, program["Id"])

    # K2: Aynı ders iki kez alınamaz
    if any(s["DersId"] == yeni["DersId"] for s in secilenler):
        conn.close()
        flash(f"{yeni['DersKodu']} zaten programınızda! Aynı dersin iki şubesini alamazsınız.", "hata")
        return redirect(url_for('dersler'))

    # K3: AKTS üst sınırı
    toplam = sum(s["AKTS"] for s in secilenler) + yeni["AKTS"]
    if toplam > AKTS_UST_SINIR:
        conn.close()
        flash(f"AKTS sınırı aşılıyor ({toplam} > {AKTS_UST_SINIR}). Önce başka bir dersi kaldırın.", "hata")
        return redirect(url_for('dersler'))

    # K4 (Hafta 7): Zaman çakışması kontrolü
    cakismalar = yeni_oturum_cakismalari(sube_oturum(yeni), [sube_oturum(s) for s in secilenler])
    if cakismalar and not zorla:
        conn.close()
        return sayfa(CAKISMA_UYARISI, baslik="Çakışma Uyarısı", aktif="dersler", y=yeni, cakismalar=cakismalar)

    try:
        conn.execute("INSERT INTO ProgramDersleri (ProgramId, SubeId) VALUES (?, ?)", (program["Id"], sube_id))
        # Program değiştiği için tekrar kaydedilmesi gerekir
        conn.execute("UPDATE Program SET Kaydedildi = 0 WHERE Id = ?", (program["Id"],))
        conn.commit()
        flash(f"{yeni['DersKodu']} programa eklendi.", "uyari" if cakismalar else "basari")
    except sqlite3.IntegrityError:
        flash("Bu şube zaten programınızda.", "hata")
    finally:
        conn.close()
    return redirect(url_for('dersler'))


@app.route('/program/sil/<int:kayit_id>', methods=['POST'])
@giris_gerekli
def program_sil(kayit_id):
    conn = db_baglantisi()
    # K5: Sahiplik kontrolü - kayıt gerçekten bu öğrencinin programına mı ait?
    kayit = conn.execute("""
        SELECT ProgramDersleri.Id, ProgramDersleri.ProgramId FROM ProgramDersleri
        JOIN Program ON ProgramDersleri.ProgramId = Program.Id
        JOIN Ogrenci ON Program.OgrenciId = Ogrenci.Id
        WHERE ProgramDersleri.Id = ? AND Ogrenci.KullaniciId = ?
    """, (kayit_id, session['kullanici_id'])).fetchone()
    if not kayit:
        conn.close()
        abort(403)
    conn.execute("DELETE FROM ProgramDersleri WHERE Id = ?", (kayit_id,))
    conn.execute("UPDATE Program SET Kaydedildi = 0 WHERE Id = ?", (kayit["ProgramId"],))
    conn.commit()
    conn.close()
    flash("Ders programdan kaldırıldı.", "basari")
    return redirect(url_for('dersler'))


@app.route('/program/kaydet', methods=['POST'])
@giris_gerekli
def program_kaydet():
    conn = db_baglantisi()
    program = program_getir_veya_olustur(conn, session['kullanici_id'])
    secilenler = program_dersleri(conn, program["Id"])
    if not secilenler:
        conn.close()
        flash("Boş program kaydedilemez. Önce ders ekleyin.", "hata")
        return redirect(url_for('dersler'))
    # K6: Çakışma varken kaydetme yok
    if program_cakismalari([sube_oturum(s) for s in secilenler]):
        conn.close()
        flash("Programda çakışma var! Kaydetmeden önce çakışan derslerden birini kaldırın.", "hata")
        return redirect(url_for('dersler'))
    kod = program["PaylasimKodu"] or secrets.token_urlsafe(8)
    conn.execute("UPDATE Program SET Kaydedildi = 1, PaylasimKodu = ? WHERE Id = ?", (kod, program["Id"]))
    conn.commit()
    conn.close()
    flash("Program kaydedildi. Paylaşım bağlantısı oluşturuldu.", "basari")
    return redirect(url_for('dersler'))


@app.route('/paylas/<kod>')
def program_paylas(kod):
    """Salt okunur paylaşım sayfası (giriş gerekmez, yalnızca kaydedilmiş programlar)."""
    conn = db_baglantisi()
    program = conn.execute("SELECT * FROM Program WHERE PaylasimKodu = ? AND Kaydedildi = 1", (kod,)).fetchone()
    if not program:
        conn.close()
        abort(404)
    secilenler = program_dersleri(conn, program["Id"])
    conn.close()
    return sayfa(PAYLAS, baslik="Paylaşılan Program", program=program, dersler=secilenler,
         iz=haftalik_izgara(secilenler, set()), akts=sum(s["AKTS"] for s in secilenler))


# ---------------- Katalog yönetimi (yönetici) ----------------
@app.route('/yonetici/katalog', methods=['GET', 'POST'])
@yonetici_gerekli
def katalog_yonetimi():
    conn = db_baglantisi()
    if request.method == 'POST':
        islem = request.form.get('islem')
        hatalar = []

        if islem == 'ders_ekle':
            kod = request.form.get('kod', '').strip().upper()
            ad = request.form.get('ad', '').strip()
            secmeli = 1 if request.form.get('secmeli') else 0
            alan = request.form.get('alan') or None
            if alan is not None and alan not in ALANLAR:
                hatalar.append("Geçersiz ilgi alanı.")
            try:
                kredi, akts = int(request.form.get('kredi', '')), int(request.form.get('akts', ''))
            except ValueError:
                kredi = akts = 0
                hatalar.append("Kredi ve AKTS tam sayı olmalı.")
            if not (3 <= len(kod) <= 10 and kod.isalnum()):
                hatalar.append("Ders kodu 3-10 karakter, yalnızca harf/rakam olmalı (örn. BIL201).")
            if not ad:
                hatalar.append("Ders adı boş olamaz.")
            if not (1 <= kredi <= 10) or not (1 <= akts <= 15):
                hatalar.append("Kredi 1-10, AKTS 1-15 arasında olmalı.")
            if not hatalar:
                try:
                    conn.execute("INSERT INTO Ders (DersKodu, DersAdi, Kredi, AKTS, Secmeli, Alan) VALUES (?, ?, ?, ?, ?, ?)",
                                 (kod, ad, kredi, akts, secmeli, alan))
                    conn.commit()
                    flash(f"{kod} eklendi.", "basari")
                except sqlite3.IntegrityError:
                    hatalar.append(f"{kod} kodlu ders zaten var.")

        elif islem == 'sube_ekle':
            ders_id = request.form.get('ders_id', type=int)
            hoca = request.form.get('hoca', '').strip()
            gun, bas, bit = request.form.get('gun'), request.form.get('bas', ''), request.form.get('bit', '')
            if not conn.execute("SELECT 1 FROM Ders WHERE Id = ?", (ders_id,)).fetchone():
                hatalar.append("Geçersiz ders seçimi.")
            if not hoca:
                hatalar.append("Öğretim elemanı boş olamaz.")
            hatalar += zaman_araligi_dogrula(gun, bas, bit)
            if not hatalar:
                # Hafta 7 kuralını katalogda da uygula: aynı hoca aynı anda iki derste olamaz
                hoca_subeleri = conn.execute(SUBE_SORGUSU + " WHERE Sube.HocaAdi = ?", (hoca,)).fetchall()
                yeni = {"SubeId": None, "DersKodu": "", "DersAdi": "", "HocaAdi": hoca,
                        "Gun": gun, "Baslangic": bas, "Bitis": bit}
                for c in yeni_oturum_cakismalari(yeni, [sube_oturum(s) for s in hoca_subeleri]):
                    hatalar.append(f"{hoca} bu saatte {c['b']['DersKodu']} dersinde ({c['b']['Baslangic']}-{c['b']['Bitis']}).")
            if not hatalar:
                conn.execute("INSERT INTO Sube (DersId, HocaAdi, Gun, Saat, BitisSaati) VALUES (?, ?, ?, ?, ?)",
                             (ders_id, hoca, gun, bas, bit))
                conn.commit()
                flash("Şube eklendi.", "basari")

        elif islem in ('sube_sil', 'ders_sil'):
            hedef = request.form.get('id', type=int)
            # İlişkili kayıtlar: programlarda kullanılan şube/ders silinemez
            if islem == 'sube_sil':
                kullanim = conn.execute("SELECT COUNT(*) FROM ProgramDersleri WHERE SubeId = ?", (hedef,)).fetchone()[0]
                if kullanim:
                    hatalar.append(f"Bu şube {kullanim} öğrenci programında kullanılıyor, silinemez.")
                else:
                    # Alternatif programlar taslaktır: şube silinince oradan da çıkarılır
                    conn.execute("DELETE FROM AlternatifDersleri WHERE SubeId = ?", (hedef,))
                    conn.execute("DELETE FROM Sube WHERE Id = ?", (hedef,))
            else:
                sube_sayisi = conn.execute("SELECT COUNT(*) FROM Sube WHERE DersId = ?", (hedef,)).fetchone()[0]
                if sube_sayisi:
                    hatalar.append("Önce bu dersin şubelerini silin.")
                else:
                    try:
                        conn.execute("DELETE FROM Ders WHERE Id = ?", (hedef,))
                    except sqlite3.IntegrityError:
                        hatalar.append("Bu ders başka kayıtlarda (ör. tercihler) kullanılıyor, silinemez.")
            if not hatalar:
                conn.commit()
                flash("Silindi.", "basari")

        for h in hatalar:
            flash(h, "hata")
        conn.close()
        return redirect(url_for('katalog_yonetimi'))

    dersler_ = conn.execute("SELECT * FROM Ders ORDER BY DersKodu").fetchall()
    subeler = conn.execute(SUBE_SORGUSU + " ORDER BY Ders.DersKodu").fetchall()
    conn.close()
    return sayfa(KATALOG_YONETIMI, baslik="Katalog Yönetimi", aktif="katalog", dersler=dersler_, subeler=subeler,
                 gunler=GUNLER, alanlar=ALANLAR)


# =============================================================
# HAFTA 9: Harici API Entegrasyonu - Takvim (ayrıntılar: takvim.py)
# =============================================================
@app.route('/takvim')
@giris_gerekli
def takvim_sayfasi():
    conn = db_baglantisi()
    program = program_getir_veya_olustur(conn, session['kullanici_id'])
    secilenler = program_dersleri(conn, program["Id"])
    tatiller, tatil_hatasi = takvim.donem_tatilleri()
    cakisma_var = bool(program_cakismalari([sube_oturum(s) for s in secilenler]))
    return sayfa(TAKVIM, baslik="Takvim", aktif="takvim", program=program, secilenler=secilenler,
                 cakisma_var=cakisma_var, tatiller=takvim.derse_denk_gelen_tatiller(secilenler, tatiller),
                 tatil_hatasi=tatil_hatasi, bas=takvim.DONEM_BASLANGIC, bit=takvim.DONEM_BITIS)


def _ics_yaniti(secilenler, program, indir):
    tatiller, _hata = takvim.donem_tatilleri()   # API çalışmazsa tatiller boş gelir, takvim yine oluşur
    icerik = takvim.ics_olustur(secilenler, f"{program['Donem']} Ders Programı", tatiller,
                                uid_on_ek=f"program{program['Id']}")
    yanit = Response(icerik, mimetype="text/calendar")
    yanit.headers["Content-Type"] = "text/calendar; charset=utf-8"
    if indir:
        yanit.headers["Content-Disposition"] = 'attachment; filename="ders-programi.ics"'
    return yanit


@app.route('/takvim/program.ics')
@giris_gerekli
def takvim_indir():
    conn = db_baglantisi()
    program = program_getir_veya_olustur(conn, session['kullanici_id'])
    secilenler = program_dersleri(conn, program["Id"])
    if not secilenler:
        flash("Takvime aktarmak için önce programınıza ders ekleyin.", "hata")
        return redirect(url_for('takvim_sayfasi'))
    if program_cakismalari([sube_oturum(s) for s in secilenler]):
        flash("Programda çakışma varken takvime aktarılamaz.", "hata")
        return redirect(url_for('takvim_sayfasi'))
    return _ics_yaniti(secilenler, program, indir=True)


@app.route('/paylas/<kod>/takvim.ics')
def takvim_abonelik(kod):
    """Takvim servisinin (Google/Outlook) 'URL ile ekle' özelliği bu adresi düzenli olarak okur."""
    conn = db_baglantisi()
    program = conn.execute("SELECT * FROM Program WHERE PaylasimKodu = ? AND Kaydedildi = 1", (kod,)).fetchone()
    if not program:
        abort(404)
    return _ics_yaniti(program_dersleri(conn, program["Id"]), program, indir=False)


# =============================================================
# HAFTA 10: Yapay Zekâ Bileşeni - Seçmeli Ders Önerisi (ayrıntılar: oneri.py)
# =============================================================
ONERI_BEKLEME_SURESI = 15          # saniye: aynı öğrenci art arda AI isteği gönderemez (maliyet / rate limit)
_son_oneri_zamani = {}

NOT_SECENEKLERI = [("4.0", "AA (4.00)"), ("3.5", "BA (3.50)"), ("3.0", "BB (3.00)"), ("2.5", "CB (2.50)"),
                   ("2.0", "CC (2.00)"), ("1.5", "DC (1.50)"), ("1.0", "DD (1.00)"), ("0.0", "FF (0.00)")]


def ogrenci_profili(conn, ogrenci_id):
    satir = conn.execute("SELECT IlgiAlanlari FROM Ogrenci WHERE Id = ?", (ogrenci_id,)).fetchone()
    ilgiler = [a for a in (satir["IlgiAlanlari"] or "").split(",") if a in ALANLAR]
    basari = {r["Alan"]: r["Ortalama"] for r in conn.execute(
        "SELECT Alan, Ortalama FROM AlanBasarisi WHERE OgrenciId = ?", (ogrenci_id,))}
    return {"ilgi_alanlari": ilgiler, "basari": basari}


def ai_gunlugune_yaz(kullanici_id, istem, yanit, durum, aciklama, model):
    conn = baglanti_al()   # öneri sonucundan bağımsız, kendi bağlantısıyla kaydedilir
    try:
        conn.execute("INSERT INTO AiGunlugu (KullaniciId, Model, Istem, Yanit, Durum, Aciklama) VALUES (?, ?, ?, ?, ?, ?)",
                     (kullanici_id, model, istem, yanit, durum, aciklama))
        conn.commit()
    finally:
        conn.close()


@app.route('/oneri', methods=['GET', 'POST'])
@giris_gerekli
def oneri_sayfasi():
    conn = db_baglantisi()
    kid = session['kullanici_id']
    program = program_getir_veya_olustur(conn, kid)
    ogrenci_id = program["OgrenciId"]
    sonuc = None

    if request.method == 'POST' and request.form.get('islem') == 'profil':
        ilgiler = [a for a in request.form.getlist('ilgi') if a in ALANLAR]
        conn.execute("UPDATE Ogrenci SET IlgiAlanlari = ? WHERE Id = ?", (",".join(ilgiler), ogrenci_id))
        for i, alan in enumerate(ALANLAR):
            deger = request.form.get(f"ort{i}", "")
            try:
                ort = float(deger) if deger != "" else None
            except ValueError:
                ort = None
            if ort is None or not 0 <= ort <= 4:
                conn.execute("DELETE FROM AlanBasarisi WHERE OgrenciId = ? AND Alan = ?", (ogrenci_id, alan))
            else:
                conn.execute("INSERT INTO AlanBasarisi (OgrenciId, Alan, Ortalama) VALUES (?, ?, ?) "
                             "ON CONFLICT (OgrenciId, Alan) DO UPDATE SET Ortalama = excluded.Ortalama",
                             (ogrenci_id, alan, ort))
        conn.commit()
        flash("Profiliniz kaydedildi.", "basari")
        return redirect(url_for('oneri_sayfasi'))

    profil = ogrenci_profili(conn, ogrenci_id)
    secilenler = program_dersleri(conn, program["Id"])
    kalan_akts = AKTS_UST_SINIR - sum(s["AKTS"] for s in secilenler)

    if request.method == 'POST' and request.form.get('islem') == 'oneri':
        if not profil["ilgi_alanlari"]:
            flash("Öneri almadan önce en az bir ilgi alanı seçip profilinizi kaydedin.", "hata")
            return redirect(url_for('oneri_sayfasi'))
        simdi = time.time()
        if simdi - _son_oneri_zamani.get(kid, 0) < ONERI_BEKLEME_SURESI:
            flash(f"Yeni öneri için {ONERI_BEKLEME_SURESI} saniye bekleyin.", "uyari")
            return redirect(url_for('oneri_sayfasi'))
        _son_oneri_zamani[kid] = simdi
        secmeliler = conn.execute(SUBE_SORGUSU + " WHERE Ders.Secmeli = 1").fetchall()
        sonuc = oneri.oneri_uret(
            secmeliler, secilenler, profil, kalan_akts,
            gunluge_yaz=lambda **k: ai_gunlugune_yaz(kid, **k))

    return sayfa(ONERI, baslik="Seçmeli Ders Önerisi", aktif="oneri", profil=profil, alanlar=ALANLAR,
                 not_secenekleri=NOT_SECENEKLERI, sonuc=sonuc, kalan_akts=kalan_akts,
                 yuk=oneri.gun_yukleri(secilenler), ai_etkin=oneri.ai_etkin_mi())


@app.route('/yonetici/ai-gunlugu')
@yonetici_gerekli
def ai_gunlugu():
    kayitlar = db_baglantisi().execute("""
        SELECT AiGunlugu.*, Kullanici.KullaniciAdi FROM AiGunlugu
        LEFT JOIN Kullanici ON Kullanici.Id = AiGunlugu.KullaniciId
        ORDER BY AiGunlugu.Id DESC LIMIT 50""").fetchall()
    return sayfa(AI_GUNLUGU, baslik="AI Günlüğü", aktif="ai", kayitlar=kayitlar)


# =============================================================
# HAFTA 11: İleri Modül - Program Karşılaştırma (ayrıntılar: karsilastirma.py)
# =============================================================
# İş kuralları:
#   P1. Alternatif adı 1-40 karakter ve öğrencinin alternatifleri arasında tekil olmalı
#   P2. Bir öğrencinin en fazla EN_FAZLA_ALTERNATIF alternatifi olabilir
#   P3. Seçilen şubeler gerçekten var olmalı; boş alternatif oluşturulamaz
#   P4. Alternatifi yalnızca sahibi görebilir/silebilir/uygulayabilir (sahiplik kontrolü)
#   P5. Yalnızca GEÇERLİ (çakışmasız, AKTS sınırında, ders tekrarsız) alternatif asıl program yapılabilir
EN_FAZLA_ALTERNATIF = 4


def alternatif_getir(conn, alternatif_id, ogrenci_id):
    """P4: Alternatif bu öğrenciye ait değilse None döner (çağıran 403 verir)."""
    return conn.execute("SELECT * FROM AlternatifProgram WHERE Id = ? AND OgrenciId = ?",
                        (alternatif_id, ogrenci_id)).fetchone()


def bos_alternatif_adi(conn, ogrenci_id, alternatif_id, taban="Önceki program"):
    """Hafta 13 düzeltmesi (H-13-2): eski program alternatif olarak saklanırken öğrencinin başka bir
    alternatifiyle aynı ada düşmesin (UNIQUE(OgrenciId, Ad) → 500 hatası). İlk boş ad seçilir."""
    kullanilan = {r[0] for r in conn.execute(
        "SELECT Ad FROM AlternatifProgram WHERE OgrenciId = ? AND Id != ?", (ogrenci_id, alternatif_id))}
    ad, n = taban, 2
    while ad in kullanilan:
        ad, n = f"{taban} ({n})", n + 1
    return ad


def alternatif_oturumlari(conn, alternatif_id):
    satirlar = conn.execute(
        SUBE_SORGUSU + " JOIN AlternatifDersleri ON AlternatifDersleri.SubeId = Sube.Id "
        "WHERE AlternatifDersleri.AlternatifId = ? ORDER BY Ders.DersKodu", (alternatif_id,)).fetchall()
    return [karsilastirma.oturum_hazirla(s) for s in satirlar]


@app.route('/karsilastir')
@giris_gerekli
def karsilastir_sayfasi():
    conn = db_baglantisi()
    program = program_getir_veya_olustur(conn, session['kullanici_id'])
    ogrenci_id = program["OgrenciId"]
    profil = ogrenci_profili(conn, ogrenci_id)

    adaylar = [{"kimlik": "mevcut", "ad": "Mevcut programım",
                "oturumlar": [karsilastirma.oturum_hazirla(s) for s in program_dersleri(conn, program["Id"])]}]
    alternatifler = conn.execute("SELECT * FROM AlternatifProgram WHERE OgrenciId = ? ORDER BY Id",
                                 (ogrenci_id,)).fetchall()
    for a in alternatifler:
        adaylar.append({"kimlik": a["Id"], "ad": a["Ad"], "oturumlar": alternatif_oturumlari(conn, a["Id"])})
    katalog = conn.execute(SUBE_SORGUSU + " ORDER BY Ders.DersKodu, Sube.Gun").fetchall()
    conn.close()

    sonuc = karsilastirma.karsilastir(adaylar, profil["ilgi_alanlari"], AKTS_UST_SINIR)
    return sayfa(KARSILASTIRMA, baslik="Program Karşılaştırma", aktif="karsilastir", sonuc=sonuc,
                 aciklama=karsilastirma.en_iyi_aciklamasi(sonuc), katalog=katalog,
                 ilgiler=profil["ilgi_alanlari"], alternatif_sayisi=len(alternatifler),
                 en_fazla=EN_FAZLA_ALTERNATIF, akts_sinir=AKTS_UST_SINIR,
                 puan_ilgi=karsilastirma.PUAN_ILGI, puan_bos=karsilastirma.PUAN_BOS_GUN,
                 puan_yuk=karsilastirma.PUAN_YUK_PAYI)


@app.route('/karsilastir/yeni', methods=['POST'])
@giris_gerekli
def alternatif_olustur():
    conn = db_baglantisi()
    program = program_getir_veya_olustur(conn, session['kullanici_id'])
    ogrenci_id = program["OgrenciId"]
    ad = (request.form.get('ad') or "").strip()
    sube_ids = sorted({int(x) for x in request.form.getlist('sube') if x.isdigit()})
    kopya = request.form.get('kaynak') == 'mevcut'
    if kopya:   # Mevcut programı alternatif olarak kopyala (üzerinde değişiklik denemek için)
        sube_ids = [s["SubeId"] for s in program_dersleri(conn, program["Id"])]

    hata = None
    sayi = conn.execute("SELECT COUNT(*) FROM AlternatifProgram WHERE OgrenciId = ?", (ogrenci_id,)).fetchone()[0]
    if not 1 <= len(ad) <= 40:                                                   # P1
        hata = "Alternatif adı 1-40 karakter olmalı."
    elif conn.execute("SELECT 1 FROM AlternatifProgram WHERE OgrenciId = ? AND Ad = ?", (ogrenci_id, ad)).fetchone():
        hata = f"'{ad}' adında bir alternatifiniz zaten var."
    elif sayi >= EN_FAZLA_ALTERNATIF:                                            # P2
        hata = f"En fazla {EN_FAZLA_ALTERNATIF} alternatif oluşturabilirsiniz. Önce birini silin."
    elif not sube_ids:                                                           # P3
        hata = "Alternatife en az bir şube seçin." if not kopya else "Mevcut programınız boş, kopyalanacak ders yok."
    else:
        var_olan = {r[0] for r in conn.execute(
            f"SELECT Id FROM Sube WHERE Id IN ({','.join('?' * len(sube_ids))})", sube_ids)}
        if var_olan != set(sube_ids):
            hata = "Seçilen şubelerden biri artık katalogda yok."
    if hata:
        conn.close()
        flash(hata, "hata")
        return redirect(url_for('karsilastir_sayfasi'))

    alt_id = conn.execute("INSERT INTO AlternatifProgram (OgrenciId, Ad) VALUES (?, ?)", (ogrenci_id, ad)).lastrowid
    conn.executemany("INSERT INTO AlternatifDersleri (AlternatifId, SubeId) VALUES (?, ?)",
                     [(alt_id, sid) for sid in sube_ids])
    conn.commit()
    conn.close()
    flash(f"'{ad}' alternatifi oluşturuldu ({len(sube_ids)} şube).", "basari")
    return redirect(url_for('karsilastir_sayfasi'))


@app.route('/karsilastir/sil/<int:alternatif_id>', methods=['POST'])
@giris_gerekli
def alternatif_sil(alternatif_id):
    conn = db_baglantisi()
    ogrenci_id = ogrenci_id_bul(conn, session['kullanici_id'])
    alt = alternatif_getir(conn, alternatif_id, ogrenci_id)
    if not alt:                                                                  # P4
        conn.close()
        abort(403)
    conn.execute("DELETE FROM AlternatifDersleri WHERE AlternatifId = ?", (alternatif_id,))
    conn.execute("DELETE FROM AlternatifProgram WHERE Id = ?", (alternatif_id,))
    conn.commit()
    conn.close()
    flash(f"'{alt['Ad']}' silindi.", "basari")
    return redirect(url_for('karsilastir_sayfasi'))


@app.route('/karsilastir/uygula/<int:alternatif_id>', methods=['POST'])
@giris_gerekli
def alternatif_uygula(alternatif_id):
    """Alternatifi asıl program yapar. Eski asıl program kaybolmasın diye önce alternatif olarak saklanır."""
    conn = db_baglantisi()
    program = program_getir_veya_olustur(conn, session['kullanici_id'])
    alt = alternatif_getir(conn, alternatif_id, program["OgrenciId"])
    if not alt:                                                                  # P4
        conn.close()
        abort(403)
    oturumlar = alternatif_oturumlari(conn, alternatif_id)
    hatalar = karsilastirma.gecerlilik_hatalari(
        oturumlar, karsilastirma.olcutleri_hesapla(oturumlar, akts_sinir=AKTS_UST_SINIR))
    if hatalar:                                                                  # P5
        conn.close()
        flash(f"'{alt['Ad']}' asıl program yapılamaz: " + " ".join(hatalar), "hata")
        return redirect(url_for('karsilastir_sayfasi'))

    eski = [s["SubeId"] for s in program_dersleri(conn, program["Id"])]
    with conn:   # tek işlem (transaction): yarıda kalırsa hiçbiri uygulanmaz
        # Alternatif asıl programa taşınır; eski asıl program aynı satıra alternatif olarak yazılır (yer değiştirme)
        conn.execute("DELETE FROM ProgramDersleri WHERE ProgramId = ?", (program["Id"],))
        conn.executemany("INSERT INTO ProgramDersleri (ProgramId, SubeId) VALUES (?, ?)",
                         [(program["Id"], o["SubeId"]) for o in oturumlar])
        conn.execute("UPDATE Program SET Kaydedildi = 0 WHERE Id = ?", (program["Id"],))
        conn.execute("DELETE FROM AlternatifDersleri WHERE AlternatifId = ?", (alternatif_id,))
        if eski:
            conn.executemany("INSERT INTO AlternatifDersleri (AlternatifId, SubeId) VALUES (?, ?)",
                             [(alternatif_id, sid) for sid in eski])
            conn.execute("UPDATE AlternatifProgram SET Ad = ? WHERE Id = ?",
                         (bos_alternatif_adi(conn, program["OgrenciId"], alternatif_id), alternatif_id))
        else:
            conn.execute("DELETE FROM AlternatifProgram WHERE Id = ?", (alternatif_id,))
    conn.close()
    flash(f"'{alt['Ad']}' asıl programınız oldu. Önceki programınız alternatif olarak saklandı. "
          "Ders Programım sayfasından kaydetmeyi unutmayın.", "basari")
    return redirect(url_for('karsilastir_sayfasi'))


# =============================================================
# HAFTA 12: Raporlama/Bildirim - Ders Yükü ve İlerleme Raporu (hesaplar: rapor.py)
# =============================================================
def rapor_verisi(conn, kullanici_id):
    """Rapor sayfası ve CSV dışa aktarma aynı veriyi kullanır (tek kaynak)."""
    program = program_getir_veya_olustur(conn, kullanici_id)
    ogrenci_id = program["OgrenciId"]
    oturumlar = [karsilastirma.oturum_hazirla(s) | {"Kredi": s["Kredi"]}
                 for s in program_dersleri(conn, program["Id"])]
    oturumlar.sort(key=lambda o: (GUNLER.index(o["Gun"]), o["Baslangic"]))
    # Toplulaştırma sorgusu: geçmiş dönem bazında ders sayısı ve AKTS (dönem tablosu için)
    donemler = conn.execute(
        "SELECT Donem, COUNT(*) AS Ders, SUM(AKTS) AS AKTS FROM TamamlananDers "
        "WHERE OgrenciId = ? GROUP BY Donem ORDER BY Donem", (ogrenci_id,)).fetchall()
    tamamlananlar = [dict(r) for r in conn.execute(
        "SELECT * FROM TamamlananDers WHERE OgrenciId = ? ORDER BY Donem, DersKodu", (ogrenci_id,))]
    yuk = rapor.yuk_ozeti(oturumlar)
    ilerleme = rapor.ilerleme_hesapla(tamamlananlar, yuk["akts"])
    cakisma_sayisi = len(program_cakismalari(oturumlar))
    return {"program": program, "oturumlar": oturumlar, "tamamlananlar": tamamlananlar, "donemler": donemler,
            "yuk": yuk, "ilerleme": ilerleme, "cakisma_sayisi": cakisma_sayisi,
            "bildirimler": rapor.bildirimler(yuk, ilerleme, cakisma_sayisi, bool(program["Kaydedildi"]), AKTS_UST_SINIR),
            "ozet": rapor.ozet_metni(yuk, ilerleme)}


@app.route('/rapor')
@giris_gerekli
def rapor_sayfasi():
    conn = db_baglantisi()
    v = rapor_verisi(conn, session['kullanici_id'])
    conn.close()
    olcek = max(480, v["yuk"]["en_yogun_dk"])   # grafiğin üst sınırı: en az 8 saat
    rapor_tarihi = time.strftime("%d.%m.%Y", time.gmtime(time.time() + 3 * 3600))   # Türkiye saati (UTC+3)
    return sayfa(RAPOR, baslik="Ders Yükü ve İlerleme", aktif="rapor", olcek=olcek, rapor_tarihi=rapor_tarihi,
                 notlar=list(rapor.NOT_KATSAYILARI), yogun_dk=rapor.YOGUN_GUN_DK,
                 akts_sinir=AKTS_UST_SINIR, aktif_donem=AKTIF_DONEM, **v)


@app.route('/rapor/ders-ekle', methods=['POST'])
@giris_gerekli
def tamamlanan_ders_ekle():
    f = request.form
    kod = (f.get('kod') or "").strip().upper()
    harf = (f.get('harf') or "").strip().upper()
    donem = (f.get('donem') or "").strip()
    akts = (f.get('akts') or "").strip()
    conn = db_baglantisi()
    ogrenci_id = ogrenci_id_bul(conn, session['kullanici_id'])
    # Katalogda olan bir ders girildiyse adı ve AKTS'si katalogdan alınır (tutarlılık)
    katalog = conn.execute("SELECT DersAdi, AKTS FROM Ders WHERE DersKodu = ?", (kod,)).fetchone()
    if katalog:
        akts = katalog["AKTS"]
    hatalar = rapor.not_kaydi_dogrula(kod, akts, harf, donem)
    if not hatalar and conn.execute("SELECT 1 FROM TamamlananDers WHERE OgrenciId = ? AND DersKodu = ? AND Donem = ?",
                                    (ogrenci_id, kod, donem)).fetchone():
        hatalar.append(f"{kod} dersi {donem} dönemi için zaten kayıtlı.")
    if hatalar:
        conn.close()
        flash(" ".join(hatalar), "hata")
        return redirect(url_for('rapor_sayfasi'))
    conn.execute("INSERT INTO TamamlananDers (OgrenciId, DersKodu, DersAdi, AKTS, HarfNotu, Donem) VALUES (?, ?, ?, ?, ?, ?)",
                 (ogrenci_id, kod, katalog["DersAdi"] if katalog else (f.get('ad') or "").strip()[:80], int(akts), harf, donem))
    conn.commit()
    conn.close()
    flash(f"{kod} ({harf}) eklendi.", "basari")
    return redirect(url_for('rapor_sayfasi'))


@app.route('/rapor/ders-sil/<int:kayit_id>', methods=['POST'])
@giris_gerekli
def tamamlanan_ders_sil(kayit_id):
    conn = db_baglantisi()
    ogrenci_id = ogrenci_id_bul(conn, session['kullanici_id'])
    sonuc = conn.execute("DELETE FROM TamamlananDers WHERE Id = ? AND OgrenciId = ?", (kayit_id, ogrenci_id))
    conn.commit()
    conn.close()
    if sonuc.rowcount == 0:      # sahiplik: başkasının kaydı silinemez
        abort(403)
    flash("Kayıt silindi.", "basari")
    return redirect(url_for('rapor_sayfasi'))


def _csv_guvenli(deger):
    """Excel'de formül olarak çalışmasın diye =, +, -, @ ile başlayan metinlerin başına ' eklenir."""
    if isinstance(deger, str) and deger[:1] in ("=", "+", "-", "@"):
        return "'" + deger
    return deger


@app.route('/rapor.csv')
@giris_gerekli
def rapor_csv():
    conn = db_baglantisi()
    v = rapor_verisi(conn, session['kullanici_id'])
    conn.close()
    tampon = io.StringIO()
    yazici = csv.writer(tampon, delimiter=';')     # Türkçe Excel ; ayırıcıyı bekler
    for satir in rapor.csv_satirlari(v["yuk"], v["ilerleme"], v["oturumlar"], v["tamamlananlar"]):
        yazici.writerow([_csv_guvenli(x) for x in satir])
    return Response("\ufeff" + tampon.getvalue(), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=ders_yuku_raporu.csv"})


if __name__ == "__main__":
    # Yerel geliştirme: python backend/app.py  (canlıda gunicorn kullanılır, bkz. Procfile)
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1" if not CANLI_ORTAM else "0.0.0.0", port=port, debug=not CANLI_ORTAM)
