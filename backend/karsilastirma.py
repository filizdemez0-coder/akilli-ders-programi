"""
HAFTA 11 - İleri Modül: Program Karşılaştırma
---------------------------------------------
Öğrenci, mevcut programını ve birkaç alternatif programı yan yana karşılaştırır.
Bu modül veritabanından bağımsızdır (saf fonksiyonlar); birim testleri doğrudan
bu fonksiyonları çağırır, Flask uygulaması da aynı mantığı kullanır.

Program modeli: bir alternatif, bir dizi ŞUBE (Sube.Id) seçimidir. Her şube bir
oturum olarak {Gun, Baslangic, Bitis} bilgisi taşır (cakisma.py ile aynı biçim).

Ölçütler (olcutleri_hesapla):
    akts          : programdaki derslerin toplam AKTS'si (her ders bir kez sayılır)
    cakisma       : cakisma.program_cakismalari ile bulunan çakışan çift sayısı
    ders_sayisi   : farklı ders sayısı
    ilgi_uyumu    : öğrencinin ilgi alanlarına giren ders sayısı
    bos_gun       : Pazartesi-Cuma arasında hiç dersi olmayan gün sayısı
    en_yogun_dk   : en yoğun günün toplam ders dakikası

İş kuralları (gecerlilik_hatalari): program boş olamaz; AKTS sınırı aşılamaz;
çakışma olamaz; aynı dersin birden çok şubesi seçilemez.

Puanlama (yalnızca GEÇERLİ programlar puanlanır):
    puan = 3 * ilgi_uyumu + 2 * bos_gun - en_yogun_dk / 120
    Eşitlikte daha az AKTS'li program, o da eşitse ada göre alfabetik öne geçer.
"""

from cakisma import GUNLER, dakikaya_cevir, program_cakismalari

AKTS_UST_SINIR = 30          # app.py ile aynı değer; fonksiyonlara parametre olarak da verilebilir
PUAN_ILGI = 3
PUAN_BOS_GUN = 2
PUAN_YUK_PAYI = 120          # en yoğun gün dakikası bu değere bölünüp puandan düşülür


def oturum_hazirla(satir):
    """Veritabanı satırını (SUBE_SORGUSU çıktısı) karşılaştırma modülünün sözlüğüne çevirir."""
    return {
        "SubeId": satir["SubeId"],
        "DersId": satir["DersId"],
        "DersKodu": satir["DersKodu"],
        "DersAdi": satir["DersAdi"],
        "AKTS": satir["AKTS"],
        "Alan": satir["Alan"] or "Genel",
        "Gun": satir["Gun"],
        "Baslangic": satir["Saat"],
        "Bitis": satir["BitisSaati"],
    }


def ayni_ders_hatasi(oturumlar):
    """Aynı dersin birden çok şubesi seçiliyse hata metni, değilse None."""
    gorulen = {}
    for o in oturumlar:
        gorulen[o["DersId"]] = gorulen.get(o["DersId"], 0) + 1
    tekrar = [o["DersKodu"] for o in oturumlar if gorulen[o["DersId"]] > 1]
    if not tekrar:
        return None
    kodlar = ", ".join(sorted(set(tekrar)))
    return f"Aynı dersin birden çok şubesi seçili: {kodlar}. Her dersten bir şube seçin."


def olcutleri_hesapla(oturumlar, ilgi_alanlari=(), akts_sinir=AKTS_UST_SINIR):
    dersler = {}
    for o in oturumlar:
        dersler.setdefault(o["DersId"], o)           # her ders bir kez (AKTS için)
    kullanilan_gunler = {o["Gun"] for o in oturumlar}
    yuk = {}
    for o in oturumlar:
        sure = dakikaya_cevir(o["Bitis"]) - dakikaya_cevir(o["Baslangic"])
        yuk[o["Gun"]] = yuk.get(o["Gun"], 0) + sure
    return {
        "akts": sum(d["AKTS"] for d in dersler.values()),
        "cakisma": len(program_cakismalari(oturumlar)),
        "ders_sayisi": len(dersler),
        "ilgi_uyumu": sum(1 for d in dersler.values() if d["Alan"] in ilgi_alanlari),
        "bos_gun": sum(1 for g in GUNLER[:5] if g not in kullanilan_gunler),
        "en_yogun_dk": max(yuk.values(), default=0),
        "akts_sinir": akts_sinir,
    }


def gecerlilik_hatalari(oturumlar, olcutler):
    """İş kurallarının ihlallerini Türkçe metin listesi olarak döndürür (boşsa geçerli)."""
    if not oturumlar:
        return ["Program boş: en az bir ders seçin."]
    hatalar = []
    if olcutler["akts"] > olcutler["akts_sinir"]:
        hatalar.append(f"AKTS toplamı {olcutler['akts']}; sınır {olcutler['akts_sinir']}.")
    if olcutler["cakisma"]:
        hatalar.append(f"{olcutler['cakisma']} ders çakışması var.")
    tekrar = ayni_ders_hatasi(oturumlar)
    if tekrar:
        hatalar.append(tekrar)
    return hatalar


def puanla(olcutler):
    return round(PUAN_ILGI * olcutler["ilgi_uyumu"]
                 + PUAN_BOS_GUN * olcutler["bos_gun"]
                 - olcutler["en_yogun_dk"] / PUAN_YUK_PAYI, 2)


def karsilastir(alternatifler, ilgi_alanlari=(), akts_sinir=AKTS_UST_SINIR):
    """alternatifler: [{"kimlik", "ad", "oturumlar"}, ...]
    Dönüş: geçerliler puana göre sıralı, ardından geçersizler. Her satır:
    kimlik, ad, olcutler, hatalar, gecerli, puan, sira, en_iyi, oturumlar."""
    satirlar = []
    for alt in alternatifler:
        olcut = olcutleri_hesapla(alt["oturumlar"], ilgi_alanlari, akts_sinir)
        hatalar = gecerlilik_hatalari(alt["oturumlar"], olcut)
        gecerli = not hatalar
        satirlar.append({
            "kimlik": alt["kimlik"], "ad": alt["ad"], "oturumlar": alt["oturumlar"],
            "olcutler": olcut, "hatalar": hatalar, "gecerli": gecerli,
            "puan": puanla(olcut) if gecerli else None, "sira": None, "en_iyi": False,
        })
    gecerliler = sorted((s for s in satirlar if s["gecerli"]),
                        key=lambda s: (-s["puan"], s["olcutler"]["akts"], s["ad"]))
    for sira, s in enumerate(gecerliler, 1):
        s["sira"] = sira
    if gecerliler:
        gecerliler[0]["en_iyi"] = True
    return gecerliler + [s for s in satirlar if not s["gecerli"]]


def en_iyi_aciklamasi(sonuc):
    """Sonuç tablosunun altında gösterilen, en iyi programı gerekçelendiren kısa metin."""
    gecerliler = [s for s in sonuc if s["gecerli"]]
    if not gecerliler:
        return "Geçerli bir program yok. Tabloda her programın neden geçersiz olduğu yazıyor."
    en_iyi = gecerliler[0]
    o = en_iyi["olcutler"]
    yuk = f"{o['en_yogun_dk'] // 60} sa {o['en_yogun_dk'] % 60} dk"
    metin = (f"{en_iyi['ad']} en yüksek puanı aldı ({en_iyi['puan']}). "
             f"İlgi alanınla uyumlu {o['ilgi_uyumu']} ders, {o['bos_gun']} boş gün ve en yoğun günde {yuk} ders var.")
    if len(gecerliler) == 1:
        return metin + " Karşılaştırabileceğiniz başka geçerli program yok."
    return metin + f" Puan = {PUAN_ILGI}×ilgi uyumu + {PUAN_BOS_GUN}×boş gün − en yoğun gün (dk) ÷ {PUAN_YUK_PAYI}."
