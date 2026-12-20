"""Soru kagidi metin kurallari (saf fonksiyonlar; goruntu, ag ve veritabani yok).

Burada yalnizca TEK SATIRLIK metin kararlari verilir:
- satir bir soru numarasiyla mi basliyor (`1.`, `1)`, `Soru 1`),
- sik satiri mi (`A)`, `a)`, `A.`),
- kisisel bilgi satiri mi ("Ad Soyad", "Okul", "Sinif", "No"),
- cevap alani mi ("Cevap:", "Islem:"),
- kesir iceriyor mu.
Ayrica numara adaylarindan gercek soru zincirini secen fonksiyon ve punto tahmini buradadir.
Sayfa geometrisi `yerlesim.py` icindedir.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.girdi.tipler import MM_PER_INC

# OCR guveni bunun altindaysa satir "guvenilmez" sayilir (soru elle kontrole duser).
GUVEN_ESIGI = 0.80

# Punto tahmini: 1 pt = 25.4 / 72 = 0.3528 mm. Kucuk harf yuksekligi (x-height) Arial /
# Liberation Sans'ta 0.519 em, DejaVu Sans'ta 0.547 em; okul kagitlarinin cogu Arial benzeri.
MM_PER_PUNTO = MM_PER_INC / 72
X_YUKSEKLIGI_ORANI = 0.54


def turkce_kucuk(metin: str) -> str:
    """Turkceye gore kucuk harf: once noktali buyuk I -> i, noktasiz I -> noktasiz i, sonra lower()."""

    return metin.replace("İ", "i").replace("I", "ı").lower()


# --- Soru numarasi -------------------------------------------------------------------------

# "1." / "1)" / "1.)" / "1-)"; tek basina "1 -" degil. Ardindan rakam gelmemeli ("1.5 kg" degildir).
_NUMARA = re.compile(r"^\s*(?P<etiket>(?P<no>\d{1,3})\s?(?:[.\-]\s?\)|[.)]))(?!\d)")
# "Soru 1", "SORU 1:", "soru 1." (kucuk harfe cevrilmis metinde aranir).
_SORU_NUMARA = re.compile(r"^\s*(?P<etiket>soru\s*(?P<no>\d{1,3})(?:\s?[.):\-])?)(?!\d)")


@dataclass(frozen=True)
class Numara:
    no: int
    etiket: str
    """Ozgun yazimiyla: "1.", "1)", "Soru 1", "Soru 1:"."""
    kalan: str
    """Etiketten sonraki metin, bastaki bosluklar atilmis."""


def numara_bul(metin: str) -> Numara | None:
    """Satir bir soru numarasiyla basliyorsa onu dondurur."""

    eslesme = _NUMARA.match(metin)
    if eslesme is None:
        kucuk = turkce_kucuk(metin)
        # turkce_kucuk uzunlugu degistirmez (I/İ tek karakter kalir); konumlar ozgun metne uyar.
        if len(kucuk) != len(metin):
            return None
        eslesme = _SORU_NUMARA.match(kucuk)
        if eslesme is None:
            return None
    bas, son = eslesme.span("etiket")
    etiket = re.sub(r"\s+", " ", metin[bas:son]).strip()
    return Numara(no=int(eslesme.group("no")), etiket=etiket, kalan=metin[son:].strip())


def soru_zinciri_sec(numaralar: list[int]) -> list[int]:
    """Okuma sirasindaki numara adaylarindan gercek soru dizisini secer.

    Girdi: her adayin numarasi (okuma sirasiyla). Cikti: secilen adaylarin indeksleri.
    Kural: numaralar artarak ilerler; bir adim +1 veya (OCR bir numarayi yanlis okuduysa)
    +2 olabilir. En uzun zincir secilir; esitlikte kucuk numarayla baslayan, sonra erken
    baslayan. Boylece basliktaki "3. Sinif" gibi yazilar soru sayilmaz.
    """

    n = len(numaralar)
    if n == 0:
        return []
    uzunluk = [1] * n
    onceki: list[int | None] = [None] * n
    baslangic = list(numaralar)
    for i in range(n):
        for j in range(i):
            fark = numaralar[i] - numaralar[j]
            if fark not in (1, 2):
                continue
            aday = uzunluk[j] + 1
            # Daha uzun zincir; esitse kucuk baslangic numarasi tercih edilir.
            if aday > uzunluk[i] or (aday == uzunluk[i] and baslangic[j] < baslangic[i]):
                uzunluk[i] = aday
                onceki[i] = j
                baslangic[i] = baslangic[j]
    en_iyi = max(range(n), key=lambda i: (uzunluk[i], -baslangic[i], -i))
    secilen: list[int] = []
    k: int | None = en_iyi
    while k is not None:
        secilen.append(k)
        k = onceki[k]
    return sorted(secilen)


# --- Siklar --------------------------------------------------------------------------------

# Satir basinda: "A)", "a)", "C)Eleştiri", "A."; "A -" degil. Noktali yazimda bosluk sart ("A.B.").
_SIK_BASI = re.compile(r"^\s*[A-Ea-e]\s?(?:\)|\.(?=\s|$))")
# Satir icinde ikinci, ucuncu sik: yalnizca parantezli yazim ("B)"), once bosluk.
_SIK_ICERDE = re.compile(r"(?<=\s)[A-Ea-e]\s?\)")


def sik_mi(metin: str) -> bool:
    return _SIK_BASI.match(metin) is not None


def siklari_ayir(metin: str) -> list[str]:
    """Sik satirini siklara boler: "A) 12  B) 15" -> ["A) 12", "B) 15"].

    Sik metni harfiyle birlikte ozgun yazimiyla tutulur; boylece sira ve icerik aynen korunur.
    """

    metin = metin.strip()
    if not sik_mi(metin):
        return []
    kesimler = [0] + [e.start() for e in _SIK_ICERDE.finditer(metin)]
    parcalar = []
    for bas, son in zip(kesimler, kesimler[1:] + [len(metin)], strict=True):
        parca = re.sub(r"\s+", " ", metin[bas:son]).strip()
        if parca:
            parcalar.append(parca)
    return parcalar


# --- Kisisel bilgi ve cevap alani ----------------------------------------------------------

# Etiket ardindan ":" / ".." / "_" gelirse ya da satir yalnizca etiketse kisisel bilgi satiridir.
# "Okula giden Ali" gibi soru cumleleri bu yuzden yakalanmaz.
_KISISEL_ETIKET = (
    r"(?:"
    r"ad[ıi]?\s*(?:ve\s*)?soyad[ıi]?"
    r"|ad[ıi]?"
    r"|soyad[ıi]?"
    r"|okul(?:u|un\s+ad[ıi])?"
    r"|s[ıi]n[ıi]f[ıi]?"
    r"|şube(?:si)?"
    r"|no"
    r"|numara(?:s[ıi])?"
    r"|ö[ğg]renci(?:nin)?(?:\s+ad[ıi])?"
    r")"
)
_KISISEL = re.compile(r"(?:^|\s)" + _KISISEL_ETIKET + r"\s*(?::|\.{2,}|_|…)")
_KISISEL_YALNIZ = re.compile(r"^\s*" + _KISISEL_ETIKET + r"\s*$")
_AD_SOYAD = re.compile(r"ad[ıi]?\s*(?:ve\s*)?soyad")


def kisisel_mi(metin: str) -> bool:
    """"Ad Soyad", "Okul", "Sinif", "No" gibi doldurma satirlari."""

    kucuk = turkce_kucuk(metin)
    return (
        _AD_SOYAD.search(kucuk) is not None
        or _KISISEL.search(kucuk) is not None
        or _KISISEL_YALNIZ.match(kucuk) is not None
    )


_CEVAP_ALANI = re.compile(r"^\s*(?:cevap|yan[ıi]t|[iı]şlem|[iı]slem|çözüm)\s*(?::|\.{2,}|_|…|$)")


_SEKIL_ETIKETI = re.compile(r"[A-ZÇĞİÖŞÜ]{1,2}")


def sekil_etiketi_mi(metin: str) -> bool:
    """Seklin kosesindeki harf ("P", "AB"): soru metninin devami degildir."""

    return _SEKIL_ETIKETI.fullmatch(metin.strip()) is not None


# Sag kenardaki puan notu: "(10 puan)", "(5 P)", "10 puan".
_PUAN_NOTU = re.compile(r"^\s*(?:\(\s*\d{1,3}\s*(?:puan|p)\.?\s*\)|\d{1,3}\s*puan)\s*[.!]?\s*$")


def puan_notu_mu(metin: str) -> bool:
    return _PUAN_NOTU.match(turkce_kucuk(metin)) is not None


def cevap_alani_mi(metin: str) -> bool:
    """"Cevap: ....", "Islem:" gibi ogrencinin yazacagi yerin etiketi."""

    return _CEVAP_ALANI.match(turkce_kucuk(metin)) is not None


# --- Kesir ---------------------------------------------------------------------------------

_KESIR = re.compile(r"\d\s*[/⁄]\s*\d|[½⅓⅔¼¾⅕⅖⅗⅘⅙⅚⅐⅛⅜⅝⅞⅑⅒]")


def kesir_var_mi(metin: str) -> bool:
    return _KESIR.search(metin) is not None


# --- Kopuk ek -------------------------------------------------------------------------------

# Kesmeyle baslayan, onunde kelime olmayan ek: " 'ü basketbol", " 'si voleybol". Ekin baglandigi
# sayi veya kesir metinde yok (ayri kutuda, cizimde ya da alt alta yazilmis kesirde); metin
# yeniden yazilirsa soru bozulur.
_KOPUK_EK = re.compile(r"(?:^|\s)['‘’`]\w")


# Islecten sonra yan yana iki kisa sayi ("5×4 10"): OCR aradaki isleci (cogu zaman eksi) dusurmustur.
# Uc basamakli gruplar ("+ 84 589") binlik yazimidir.
_DUSEN_ISLEC = re.compile(r"[+×÷*]\s*\d{1,2}\s+\d{1,2}(?![\d.,])")


def dusen_islec_var_mi(metin: str) -> bool:
    return _DUSEN_ISLEC.search(metin) is not None


def kopuk_ek_var_mi(metin: str) -> bool:
    return _KOPUK_EK.search(metin) is not None


# --- Cevabi metinden hesaplanamayan soru -----------------------------------------------------

# Gorsele gonderme: cevap icin gereken sayilar gorselde durur. Kelime basi aranir (kucuk harfli
# metinde). "saat" tek basina yazilmaz: "saat 14.15'te" metinden hesaplanir; saat resmi
# "asagidaki saatler" gibi gonderme ile gelir.
# Kokler ek alinca degisir (grafik -> grafiğe, şekil -> şekle, resim -> resme): kok kisaltilir.
GORSEL_SOZLERI = (
    "grafi",
    "şekil",
    "şekl",
    "tablo",
    "çizelge",
    "resim",
    "resm",
    "görsel",
    "sayı doğrusu",
    "aşağıdaki",
    "aşağıda",
    "yukarıdaki",
    "yukarıda",
    "yandaki",
)
_GORSEL = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(s) for s in GORSEL_SOZLERI) + r")")

# Oncul isareti: satir basinda ya da bosluktan sonra "I." "II)" "III -" ...
_ONCUL = re.compile(r"(?:^|(?<=\s))(?P<no>I{1,3}|IV|V|VI)\s?[.)\-](?=\s)")


def oncul_mu(satir: str) -> bool:
    """Satir bir oncul ile mi basliyor ("I. 8'den buyuktur.")."""

    eslesme = _ONCUL.match(satir.lstrip())
    return eslesme is not None


def onculleri_bul(metin: str) -> list[str]:
    """Metindeki oncul numaralari sirasiyla: ["I", "II", "III"]."""

    return [e.group("no") for e in _ONCUL.finditer(metin)]


# Soru koku: onceki cumle noktayla bitse de soru bu cumleyle surer ("... gundur. Buna gore ...").
_SORU_KOKU = re.compile(r"^\s*(?:buna\s+göre|bu\s+durumda)(?!\w)")


def soru_koku_mu(satir: str) -> bool:
    """Satir "Buna göre" veya "Bu durumda" ile mi basliyor."""

    return _SORU_KOKU.match(turkce_kucuk(satir)) is not None


def cevap_hesaplanamaz_mi(metin: str) -> bool:
    """Cevap soru metninden hesaplanamaz: metin gorsele gonderme yapar ya da oncul icerir.

    Oncul icin en az "I" ve "II" birlikte gerekir; tek basina "I." bir kisaltma olabilir.
    Isaret kagidi durdurmaz; denetim cevap yerine metnin korundugunu denetler.
    """

    if _GORSEL.search(turkce_kucuk(metin)):
        return True
    onculler = onculleri_bul(metin)
    return "I" in onculler and "II" in onculler


# --- OCR'in buyuk noktali I hatasi -------------------------------------------------------------

# latin_PP-OCRv5_mobile_rec buyuk noktali I'yi cogu zaman kucuk "i" okur ("Iki" -> "iki").
# Turkcede cumle buyuk harfle baslar ve tamami buyuk harfli kelimede kucuk harf olmaz; bu iki
# durumda "i" guvenle buyuk noktali I'ya cevrilir. Cumle icindeki ozel adlar ("izmir")
# duzeltilemez; ogretmen metin onayinda gorur.
_CUMLE_BASI_I = re.compile(r"(^|[.!?]\s+)i(?=\w)")
_KELIME = re.compile(r"\w+")


def _buyuk_kelime_i(eslesme: re.Match[str]) -> str:
    kelime = eslesme.group(0)
    harfler = [h for h in kelime if h.isalpha() and h != "i"]
    if "i" in kelime and len(harfler) >= 2 and all(h.isupper() for h in harfler):
        return kelime.replace("i", "İ")
    return kelime


def ocr_buyuk_i_duzelt(metin: str) -> str:
    """OCR metninde cumle basindaki ve tamami buyuk harfli kelimedeki "i"yi buyuk noktali I yapar."""

    metin = _KELIME.sub(_buyuk_kelime_i, metin)
    return _CUMLE_BASI_I.sub(lambda e: e.group(1) + "İ", metin)


# --- Metin birlestirme ve punto ------------------------------------------------------------


def satirlari_birlestir(satirlar: list[str]) -> str:
    """Satirlari tek metne cevirir; satir sonunda tireyle bolunmus kelimeyi birlestirir."""

    sonuc = ""
    for satir in satirlar:
        satir = re.sub(r"\s+", " ", satir).strip()
        if not satir:
            continue
        if not sonuc:
            sonuc = satir
        elif re.search(r"\w-$", sonuc) and satir[0].islower():
            sonuc = sonuc[:-1] + satir
        else:
            sonuc = f"{sonuc} {satir}"
    return sonuc


def punto_tahmini(x_yuksekligi_px: float, dpi: int) -> float:
    """Kucuk harf yuksekliginden (x-height) ozgun punto; 0.5'e yuvarlanir.

    Murekkepten olculur; PDF metin kutusu ile OCR kutusu farkli payli oldugundan kutu
    yuksekligi kullanilmaz. Boylece ayni kagidin PDF'i ve fotografi ayni puntoyu verir.
    """

    mm = x_yuksekligi_px / dpi * MM_PER_INC
    punto = mm / X_YUKSEKLIGI_ORANI / MM_PER_PUNTO
    return max(1.0, round(punto * 2) / 2)
