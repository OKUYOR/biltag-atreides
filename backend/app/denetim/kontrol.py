"""Asıl soru ile uyarlanmış hâlini karşılaştıran denetim. Saf fonksiyondur:
ağ, veritabanı veya LLM çağırmaz (docs/moduller/denetim.md)."""

from collections import Counter
from collections.abc import Sequence
from fractions import Fraction

from .ifade import GecersizIfade, ayni_islem, cevap_yaz, hesapla
from .metin import (
    KOSUL_GRUPLARI,
    YON_ADI,
    cumlelere_bol,
    gonderme_sozleri,
    kelime_sayisi,
    kosullari_say,
    oncul_icerikleri,
    onculleri_bul,
    sayilari_bul,
)

# Cümle uzunluğu soruyu durdurmaz; geçmezse yalnızca `gecti = false` döner.
DURDURAN_KONTROLLER = ("sayilar", "islem", "cevap", "olumsuzluk_kosul", "siklar")

HESAPLANMADI_NOTU = "Cevap görsele bağlı, hesaplanmadı; metin denetlendi."


def denetle(
    asil_metin: str,
    asil_islem: str | None,
    yeni_metin: str | Sequence[str],
    yeni_islem: str | None,
    siklar_asil: Sequence[str] | None,
    siklar_yeni: Sequence[str] | None,
    max_kelime: int,
    *,
    hesaplanamaz: bool = False,
) -> dict:
    """Uyarlanmış soru asıl soruyla aynı soru mu?

    `yeni_metin` cümle listesi (`cumleler`) ya da düz yazı olabilir.
    İşlemi çıkarılamayan metin için (`cozulebilir: false`) işlem `None` verilir.

    `hesaplanamaz`: cevap metinden hesaplanamaz (görsele gönderme ya da öncül,
    `girdi.sorular.cevap_hesaplanamaz_mi`). İşlem ve cevap karşılaştırılmaz, verilen
    işlemler yok sayılır; onun yerine görsele göndermenin ve öncüllerin korunduğu
    denetlenir (`gonderme`). Geçerse gerekçe cevabın hesaplanmadığını söyler.

    Dönüş: `denetim` (docs/11-ornek-json.md içindeki nesne), `durum`
    ("gecti" / "durduruldu"), `cevap` (yeni hâlin cevabı) ve `gerekce`.
    """
    cumleler = cumlelere_bol(yeni_metin) if isinstance(yeni_metin, str) else list(yeni_metin)
    yeni_yazi = " ".join(cumleler)

    sayilar, sayi_gerekce = _sayi_kontrolu(asil_metin, yeni_yazi)
    gonderme = None
    if hesaplanamaz:
        islem = {"gecti": True, "asil": None, "yeni": None, "hesaplanmadi": True}
        cevap = {"gecti": True, "asil": None, "yeni": None, "hesaplanmadi": True}
        gonderme, islem_gerekce = _gonderme_kontrolu(asil_metin, yeni_yazi)
    else:
        islem, cevap, islem_gerekce = _islem_ve_cevap_kontrolu(asil_islem, yeni_islem)
    kosul, kosul_gerekce = _kosul_kontrolu(asil_metin, yeni_yazi)
    siklar, sik_gerekce = _sik_kontrolu(siklar_asil, siklar_yeni)
    uzunluk, uzunluk_gerekce = _uzunluk_kontrolu(cumleler, max_kelime)

    denetim = {
        "sayilar": sayilar,
        "islem": islem,
        "cevap": cevap,
        "olumsuzluk_kosul": kosul,
        "siklar": siklar,
        "cumle_uzunlugu": uzunluk,
    }
    durduranlar = DURDURAN_KONTROLLER
    if gonderme is not None:
        denetim["gonderme"] = gonderme
        durduranlar = (*DURDURAN_KONTROLLER, "gonderme")
    gerekceler = [
        g for g in (sayi_gerekce, islem_gerekce, kosul_gerekce, sik_gerekce, uzunluk_gerekce) if g
    ]
    durdu = not all(denetim[ad]["gecti"] for ad in durduranlar)
    if hesaplanamaz and not durdu:
        gerekceler.insert(0, HESAPLANMADI_NOTU)
    return {
        "denetim": denetim,
        "durum": "durduruldu" if durdu else "gecti",
        "cevap": cevap["yeni"],
        "gerekce": " ".join(gerekceler) or None,
    }


def _sayi_kontrolu(asil_metin: str, yeni_yazi: str) -> tuple[dict, str | None]:
    asil, yeni = sayilari_bul(asil_metin), sayilari_bul(yeni_yazi)
    asil_say, yeni_say = Counter(asil), Counter(yeni)
    eksik = any(yeni_say[s] < adet for s, adet in asil_say.items())
    fazla = any(s not in asil_say for s in yeni_say)
    gecti = not (eksik or fazla)
    gerekce = None
    if not gecti:
        gerekce = (
            f"Sayılar değişti: asıl soruda {_sirala(asil)}; yeni hâlinde {_sirala(yeni)}."
        )
    return {"gecti": gecti, "asil": asil, "yeni": yeni}, gerekce


def _sirala(sayilar: list[str]) -> str:
    return ", ".join(sayilar) if sayilar else "sayı yok"


def _coz(islem: str | None) -> tuple[Fraction | None, str | None]:
    """İşlemin değeri ya da neden hesaplanamadığı."""
    if islem is None or (isinstance(islem, str) and not islem.strip()):
        return None, "çıkarılamadı"
    try:
        return hesapla(islem), None
    except GecersizIfade:
        return None, "geçersiz"
    except ZeroDivisionError:
        return None, "sıfıra bölüyor"


def _islem_ve_cevap_kontrolu(
    asil_islem: str | None, yeni_islem: str | None
) -> tuple[dict, dict, str | None]:
    islem = {"gecti": False, "asil": asil_islem, "yeni": yeni_islem}
    cevap = {"gecti": False, "asil": None, "yeni": None}

    asil_deger, asil_sorun = _coz(asil_islem)
    yeni_deger, yeni_sorun = _coz(yeni_islem)
    if asil_deger is not None:
        cevap["asil"] = cevap_yaz(asil_deger)
    if yeni_deger is not None:
        cevap["yeni"] = cevap_yaz(yeni_deger)

    if asil_sorun or yeni_sorun:
        sorunlar = []
        if asil_sorun:
            sorunlar.append(f"asıl sorunun işlemi {asil_sorun}")
        if yeni_sorun:
            sorunlar.append(f"yeni hâlinin işlemi {yeni_sorun}")
        return islem, cevap, "Denetlenemedi: " + " ve ".join(sorunlar) + "."

    islem["gecti"] = ayni_islem(asil_islem, yeni_islem)
    cevap["gecti"] = asil_deger == yeni_deger
    gerekce = None
    if not islem["gecti"]:
        gerekce = (
            f"İşlem değişti: asıl soruda {asil_islem.strip()} = {cevap['asil']}, "
            f"yeni hâlinde {yeni_islem.strip()} = {cevap['yeni']}."
        )
    elif not cevap["gecti"]:
        gerekce = f"Cevap değişti: asıl soruda {cevap['asil']}, yeni hâlinde {cevap['yeni']}."
    return islem, cevap, gerekce


def _gonderme_kontrolu(asil_metin: str, yeni_yazi: str) -> tuple[dict, str | None]:
    """Görsele gönderme ve öncüller korunmuş mu? Görseli okumaz; yalnızca metne bakar."""
    asil_soz, yeni_soz = gonderme_sozleri(asil_metin), gonderme_sozleri(yeni_yazi)
    # Yalnızca yön sözü olan asıl metinde yenide herhangi bir gönderme kalması yeter.
    eksik = [s for s in asil_soz if s not in yeni_soz and not (s == YON_ADI and yeni_soz)]
    asil_oncul, yeni_oncul = onculleri_bul(asil_metin), onculleri_bul(yeni_yazi)
    oncul_gecti = asil_oncul == yeni_oncul
    degisen = []
    if oncul_gecti and {"I", "II"} <= set(asil_oncul):  # tek "I." kısaltma olabilir
        ciftler = zip(oncul_icerikleri(asil_metin), oncul_icerikleri(yeni_yazi), strict=True)
        degisen = [f"{no}." for (no, asil), (_, yeni) in ciftler if asil != yeni]
    gecti = not eksik and oncul_gecti and not degisen
    parcalar = []
    if eksik:
        parcalar.append(f"Asıl metinde {_tirnakla(eksik)} geçiyor, yenisinde yok.")
    if not oncul_gecti:
        parcalar.append(
            f"Öncüller değişti: asıl soruda {_oncul_yaz(asil_oncul)}; yeni hâlinde {_oncul_yaz(yeni_oncul)}."
        )
    if degisen:
        # Yeni metin gerekçeye yazılmaz: gerekçe asıl metinle aynı istekte modele geri gider.
        parcalar.append(f"{' ve '.join(degisen)} öncülün içeriği değişti: öncüller aynen kalmalı.")
    return (
        {"gecti": gecti, "eksik": eksik, "asil_oncul": asil_oncul, "yeni_oncul": yeni_oncul},
        " ".join(parcalar) or None,
    )


def _oncul_yaz(onculler: list[str]) -> str:
    return ", ".join(onculler) if onculler else "öncül yok"


def _kosul_kontrolu(asil_metin: str, yeni_yazi: str) -> tuple[dict, str | None]:
    asil, yeni = kosullari_say(asil_metin), kosullari_say(yeni_yazi)
    eksik = [ad for ad in KOSUL_GRUPLARI if yeni[ad] < asil[ad]]
    fazla = [ad for ad in KOSUL_GRUPLARI if yeni[ad] and not asil[ad]]
    gecti = not (eksik or fazla)
    gerekce = None
    if not gecti:
        parcalar = []
        if eksik:
            parcalar.append(f"yeni hâlinde {_tirnakla(eksik)} eksik")
        if fazla:
            parcalar.append(f"yeni hâlinde {_tirnakla(fazla)} eklenmiş")
        gerekce = "Olumsuzluk veya koşul değişti: " + ", ".join(parcalar) + "."
    return {"gecti": gecti, "eksik": eksik, "fazla": fazla}, gerekce


def _tirnakla(kelimeler: list[str]) -> str:
    return ", ".join(f'"{k}"' for k in kelimeler)


def _sik_kontrolu(
    siklar_asil: Sequence[str] | None, siklar_yeni: Sequence[str] | None
) -> tuple[dict, str | None]:
    asil = list(siklar_asil) if siklar_asil else None
    yeni = list(siklar_yeni) if siklar_yeni else None
    gecti = asil == yeni
    gerekce = None if gecti else "Şıklar değişti: şıklar aynı sırayla ve aynen kalmalı."
    return {"gecti": gecti}, gerekce


def _uzunluk_kontrolu(cumleler: list[str], max_kelime: int) -> tuple[dict, str | None]:
    en_uzun = max((kelime_sayisi(c) for c in cumleler), default=0)
    gecti = en_uzun <= max_kelime
    gerekce = None
    if not gecti:
        gerekce = f"Cümle uzun: en uzun cümle {en_uzun} kelime, sınır {max_kelime}."
    return {"gecti": gecti, "sinir": max_kelime, "en_uzun": en_uzun}, gerekce
