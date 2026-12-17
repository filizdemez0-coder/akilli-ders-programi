"""
HAFTA 12 - Raporlama/Bildirim: Ders Yükü ve İlerleme Raporu
------------------------------------------------------------
Saf fonksiyonlar (veritabanından bağımsız); birim testleri doğrudan bunları çağırır.

1) Ders yükü (yuk_ozeti): bu dönemin programındaki şubelerden
   - gün gün ders dakikası, haftalık toplam ders saati
   - toplam AKTS / kredi (her ders BİR kez sayılır)
   - tahmini haftalık iş yükü = AKTS × 25 saat ÷ 14 hafta  (Bologna: 1 AKTS ≈ 25 saat emek)
   - en yoğun gün, boş günler, 6 saati aşan "yoğun" günler, denge (en yoğun − en hafif gün)

2) Mezuniyet ilerlemesi (ilerleme_hesapla): öğrencinin girdiği tamamlanan dersler
   - geçilen AKTS / 120 (önlisans), bu dönem planlananla birlikte tahmini ilerleme
   - AKTS ağırlıklı genel not ortalaması (GNO, 4'lük sistem)
   - Aynı ders birden çok kez alınmışsa yalnızca SON alınışı sayılır (not yükseltme kuralı)

3) Bildirimler (bildirimler): AKTS sınırı, yoğun gün, çakışma, kaydedilmemiş program,
   düşük GNO, eksik veri gibi durumlar için uyarı listesi.

Eksik/yanlış veri: not_kaydi_dogrula() hatalı kaydı veritabanına girmeden reddeder;
hesaplarda sayılmayan kayıtlar (ör. tekrar edilen dersin eski notu) "dikkate alınmayan"
listesinde gösterilir, sessizce yok sayılmaz.
"""

from cakisma import GUNLER, dakikaya_cevir

MEZUNIYET_AKTS = 120          # 2 yıllık önlisans programı: 4 dönem × 30 AKTS
AKTS_UST_SINIR = 30           # app.py ile aynı dönemlik sınır
AKTS_SAAT = 25                # 1 AKTS ≈ 25 saat öğrenci emeği
DONEM_HAFTA = 14
YOGUN_GUN_DK = 360            # bir günde 6 saatten fazla ders "yoğun" sayılır
DENGESIZ_FARK_DK = 240        # en yoğun ile en hafif ders günü arasında 4 saatten fazla fark
DUSUK_GNO = 2.0

# 4'lük sistem harf notu katsayıları
NOT_KATSAYILARI = {"AA": 4.0, "BA": 3.5, "BB": 3.0, "CB": 2.5, "CC": 2.0,
                   "DC": 1.5, "DD": 1.0, "FD": 0.5, "FF": 0.0, "DZ": 0.0}
KALAN_NOTLAR = {"FD", "FF", "DZ"}         # DZ: devamsızlıktan kaldı


def ders_suresi_dk(oturum):
    return dakikaya_cevir(oturum["Bitis"]) - dakikaya_cevir(oturum["Baslangic"])


def yuk_ozeti(oturumlar):
    """oturumlar: [{"DersId","DersKodu","AKTS","Kredi","Gun","Baslangic","Bitis"}, ...]"""
    gunler = list(GUNLER[:5]) + [g for g in GUNLER[5:] if any(o["Gun"] == g for o in oturumlar)]
    gun_dk = {g: 0 for g in gunler}
    for o in oturumlar:
        gun_dk[o["Gun"]] += ders_suresi_dk(o)
    dersler = {}
    for o in oturumlar:
        dersler.setdefault(o["DersId"], o)
    akts = sum(d["AKTS"] for d in dersler.values())
    dolu = {g: dk for g, dk in gun_dk.items() if dk}
    toplam_dk = sum(gun_dk.values())
    return {
        "gun_dk": gun_dk,
        "toplam_dk": toplam_dk,
        "haftalik_ders_saati": round(toplam_dk / 60, 1),
        "ders_sayisi": len(dersler),
        "akts": akts,
        "kredi": sum(d.get("Kredi") or 0 for d in dersler.values()),
        "is_yuku_saat": round(akts * AKTS_SAAT / DONEM_HAFTA, 1),
        "en_yogun_gun": max(dolu, key=dolu.get) if dolu else None,
        "en_yogun_dk": max(dolu.values(), default=0),
        "bos_gunler": [g for g in GUNLER[:5] if not gun_dk.get(g)],
        "yogun_gunler": [g for g, dk in gun_dk.items() if dk > YOGUN_GUN_DK],
        "denge_farki_dk": (max(dolu.values()) - min(dolu.values())) if len(dolu) > 1 else 0,
    }


def not_kaydi_dogrula(kod, akts, harf, donem):
    """Tamamlanan ders kaydı için hata listesi (boşsa geçerli)."""
    hatalar = []
    if not kod or len(kod) > 12:
        hatalar.append("Ders kodu 1-12 karakter olmalı.")
    try:
        akts = int(akts)
        if not 1 <= akts <= AKTS_UST_SINIR:
            hatalar.append(f"AKTS 1-{AKTS_UST_SINIR} arasında olmalı.")
    except (TypeError, ValueError):
        hatalar.append("AKTS bir tam sayı olmalı.")
    if harf not in NOT_KATSAYILARI:
        hatalar.append("Harf notu AA, BA, BB, CB, CC, DC, DD, FD, FF veya DZ olmalı.")
    if not donem or len(donem) > 20:
        hatalar.append("Dönem 1-20 karakter olmalı (ör. 2025-Güz).")
    return hatalar


def ilerleme_hesapla(tamamlananlar, bu_donem_akts=0, mezuniyet_akts=MEZUNIYET_AKTS):
    """tamamlananlar: [{"Id","DersKodu","AKTS","HarfNotu","Donem"}, ...] — Id büyük olan sonra eklenmiştir.
    Aynı ders kodu birden çok kez varsa SON kayıt sayılır, öncekiler 'dikkate_alinmayan'a düşer."""
    son = {}
    for k in sorted(tamamlananlar, key=lambda k: (k["Donem"], k["Id"])):
        son[k["DersKodu"].upper()] = k
    sayilan = list(son.values())
    sayilan_idler = {k["Id"] for k in sayilan}
    dikkate_alinmayan = [k for k in tamamlananlar if k["Id"] not in sayilan_idler]

    gecilen = [k for k in sayilan if k["HarfNotu"] not in KALAN_NOTLAR]
    kalan_dersler = [k for k in sayilan if k["HarfNotu"] in KALAN_NOTLAR]
    gecilen_akts = sum(k["AKTS"] for k in gecilen)
    not_akts = sum(k["AKTS"] for k in sayilan)
    gno = round(sum(NOT_KATSAYILARI[k["HarfNotu"]] * k["AKTS"] for k in sayilan) / not_akts, 2) if not_akts else None
    planli = min(gecilen_akts + bu_donem_akts, mezuniyet_akts)
    return {
        "mezuniyet_akts": mezuniyet_akts,
        "gecilen_akts": gecilen_akts,
        "kalan_akts": max(mezuniyet_akts - gecilen_akts, 0),
        "yuzde": round(min(gecilen_akts, mezuniyet_akts) * 100 / mezuniyet_akts, 1),
        "bu_donem_akts": bu_donem_akts,
        "planli_yuzde": round(planli * 100 / mezuniyet_akts, 1),
        "tahmini_donem": -(-max(mezuniyet_akts - planli, 0) // AKTS_UST_SINIR),   # yukarı yuvarlama
        "gno": gno,
        "gecilen_ders": len(gecilen),
        "kalan_dersler": kalan_dersler,
        "dikkate_alinmayan": dikkate_alinmayan,
    }


def bildirimler(yuk, ilerleme, cakisma_sayisi=0, kaydedildi=True, akts_sinir=AKTS_UST_SINIR):
    """[(tur, metin)] — tur: 'hata' | 'uyari' | 'bilgi' | 'basari'"""
    b = []
    if yuk["ders_sayisi"] == 0:
        b.append(("bilgi", "Bu dönem için programınızda henüz ders yok; ders yükü hesaplanamadı."))
    if yuk["akts"] > akts_sinir:
        b.append(("hata", f"Bu dönemki AKTS {yuk['akts']}; sınır {akts_sinir}. Ders çıkarmanız gerekiyor."))
    elif yuk["akts"] >= akts_sinir - 3 and yuk["ders_sayisi"]:
        b.append(("uyari", f"AKTS sınırına yakınsınız ({yuk['akts']} / {akts_sinir})."))
    if cakisma_sayisi:
        b.append(("hata", f"Programınızda {cakisma_sayisi} çakışma var; rapordaki saatler gerçekte uygulanamaz."))
    for g in yuk["yogun_gunler"]:
        b.append(("uyari", f"{g} günü {yuk['gun_dk'][g] // 60} saat {yuk['gun_dk'][g] % 60} dk ders var (6 saatten fazla)."))
    if yuk["denge_farki_dk"] > DENGESIZ_FARK_DK:
        b.append(("uyari", f"Günler arasında {yuk['denge_farki_dk'] // 60} saatten fazla fark var; "
                           "Karşılaştır sayfasında daha dengeli bir alternatif deneyebilirsiniz."))
    if yuk["ders_sayisi"] and not kaydedildi:
        b.append(("uyari", "Programınız kaydedilmemiş; Ders Programım sayfasından kaydedin."))
    if ilerleme["gno"] is not None and ilerleme["gno"] < DUSUK_GNO:
        b.append(("uyari", f"Genel not ortalamanız {ilerleme['gno']}; {DUSUK_GNO} altı koşullu geçişi etkileyebilir."))
    for k in ilerleme["kalan_dersler"]:
        b.append(("uyari", f"{k['DersKodu']} dersinden kaldınız ({k['HarfNotu']}); tekrar almanız gerekiyor."))
    if ilerleme["dikkate_alinmayan"]:
        b.append(("bilgi", f"{len(ilerleme['dikkate_alinmayan'])} kayıt tekrar alınan derse ait; yalnızca son not sayıldı."))
    if not b:
        b.append(("basari", "Ders yükünüz dengeli, uyarı yok."))
    return b


def ozet_metni(yuk, ilerleme):
    """Raporun başındaki, sayılardan üretilen kısa özet (her seferinde aynı girdiye aynı metin)."""
    if not yuk["ders_sayisi"]:
        ders = "Bu dönem programınızda ders yok."
    else:
        ders = (f"Bu dönem {yuk['ders_sayisi']} ders, {yuk['akts']} AKTS alıyorsunuz: haftada "
                f"{yuk['haftalik_ders_saati']} saat ders, kendi çalışmanızla birlikte yaklaşık "
                f"{yuk['is_yuku_saat']} saat iş yükü.")
        if yuk["en_yogun_gun"]:
            ders += f" En yoğun gününüz {yuk['en_yogun_gun']}"
            ders += f", boş günleriniz {', '.join(yuk['bos_gunler'])}." if yuk["bos_gunler"] else "."
    # Hafta 13 düzeltmesi (H-13-1): "0'ini", "4'ini" gibi sayıya göre değişen ek yanlış çıkıyordu;
    # cümle, sayıdan sonra ek gerektirmeyecek biçimde yazıldı.
    mezun = (f" Mezuniyet için gereken {ilerleme['mezuniyet_akts']} AKTS'den {ilerleme['gecilen_akts']} AKTS "
             f"tamamlandı (%{ilerleme['yuzde']}); bu dönemi geçerseniz %{ilerleme['planli_yuzde']} olur")
    mezun += (f" ve yaklaşık {ilerleme['tahmini_donem']} dönem kalır." if ilerleme["tahmini_donem"]
              else " ve mezuniyet için gereken AKTS tamamlanır.")
    return ders + mezun


def csv_satirlari(yuk, ilerleme, oturumlar, tamamlananlar):
    """Dışa aktarma için satırlar (app.py bunları csv modülüyle yazar)."""
    s = [["Bölüm", "Alan", "Değer"]]
    for g, dk in yuk["gun_dk"].items():
        s.append(["Günlük yük (dk)", g, dk])
    s += [["Bu dönem", "AKTS", yuk["akts"]], ["Bu dönem", "Haftalık ders saati", yuk["haftalik_ders_saati"]],
          ["Bu dönem", "Tahmini iş yükü (saat/hafta)", yuk["is_yuku_saat"]],
          ["Mezuniyet", "Geçilen AKTS", ilerleme["gecilen_akts"]], ["Mezuniyet", "Gereken AKTS", ilerleme["mezuniyet_akts"]],
          ["Mezuniyet", "İlerleme (%)", ilerleme["yuzde"]], ["Mezuniyet", "GNO", ilerleme["gno"] if ilerleme["gno"] is not None else ""]]
    s.append([])
    s.append(["Bu dönemin dersleri", "Gün / saat", "AKTS"])
    for o in oturumlar:
        s.append([f"{o['DersKodu']} {o.get('DersAdi', '')}".strip(), f"{o['Gun']} {o['Baslangic']}-{o['Bitis']}", o["AKTS"]])
    s.append([])
    s.append(["Tamamlanan ders", "Dönem / not", "AKTS"])
    for k in tamamlananlar:
        s.append([k["DersKodu"], f"{k['Donem']} / {k['HarfNotu']}", k["AKTS"]])
    return s
