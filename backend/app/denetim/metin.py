"""Metinden sayı, kelime ve koşul kelimesi çıkaran saf yardımcılar."""

import re
from collections import Counter

from app.girdi.sorular import onculleri_bul  # noqa: F401  (denetim buradan kullanır)

# "1.250" gibi binlik noktalı sayı ya da "48", "2,5" gibi sayı (ondalık virgül)
_SAYI = re.compile(r"\d{1,3}(?:\.\d{3})+(?!\d)(?:,\d+)?|\d+(?:,\d+)?")

# Cümle sonu: . ! ? ve ardından büyük harf veya rakamla başlayan yeni cümle
_CUMLE_SONU = re.compile(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ0-9])")

# Eş anlamlı olumsuzluk ve koşul grupları (docs/moduller/denetim.md).
# Anahtar, raporda kullanılan addır; arama Türkçe küçük harfli metinde yapılır.
KOSUL_GRUPLARI = {
    "değil": re.compile(r"(?<!\w)değil\w*"),
    "hariç": re.compile(r"(?<!\w)hariç\w*"),
    "yalnızca": re.compile(r"(?<!\w)(?:yalnızca|sadece)\w*"),
    "en az": re.compile(r"(?<!\w)en\s+az(?!\w)"),
    "en fazla": re.compile(r"(?<!\w)en\s+(?:çok|fazla)(?!\w)"),
}


# Öncül işareti "I." "II)" "III -"; `girdi.sorular.onculleri_bul` ile aynı kalıptır.
_ONCUL_ISARETI = re.compile(r"(?:^|(?<=\s))(?P<no>I{1,3}|IV|V|VI)\s?[.)\-](?=\s)")
# Son öncül noktasız bitiyorsa soru köküne karışır ("III. 4 tektir ifadelerinden hangileri ...").
_SORU_KOKU_SOZU = re.compile(
    r"(?<!\w)(?:yukarıda\w*|(?:bu\s+)?(?:ifade|yargı|öncül)\w*|verilenler\w*|hangi\w*|buna\s+göre|doğru\s+olan\w*)"
)
# Öncülde anlam taşıyan parçalar: kelime, sayı ve matematik işareti; noktalama sayılmaz.
_PARCA = re.compile(r"\w+|[<>=+\-−×÷*/%≤≥≠√°]")


def turkce_kucuk(metin: str) -> str:
    """Türkçeye göre küçük harf: önce İ→i, I→ı, sonra lower()."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def _sayi_duzenle(ham: str) -> str:
    """Binlik noktasını atar, ondalık kısmın sondaki sıfırlarını siler."""
    tam, _, ondalik = ham.replace(".", "").partition(",")
    tam = tam.lstrip("0") or "0"
    ondalik = ondalik.rstrip("0")
    return f"{tam},{ondalik}" if ondalik else tam


def sayilari_bul(metin: str) -> list[str]:
    """Metindeki sayıları geçiş sırasıyla, düzenlenmiş yazılarıyla döndürür."""
    return [_sayi_duzenle(m.group()) for m in _SAYI.finditer(metin)]


def kelime_sayisi(cumle: str) -> int:
    """Harf veya rakam içeren parçaları sayar; tek başına noktalama sayılmaz."""
    return sum(1 for parca in cumle.split() if any(c.isalnum() for c in parca))


def cumlelere_bol(metin: str) -> list[str]:
    return [c.strip() for c in _CUMLE_SONU.split(metin.strip()) if c.strip()]


def kosullari_say(metin: str) -> Counter:
    kucuk = turkce_kucuk(metin)
    sayac = Counter()
    for ad, desen in KOSUL_GRUPLARI.items():
        adet = len(desen.findall(kucuk))
        if adet:
            sayac[ad] = adet
    return sayac


# Görsele gönderme sözleri (#58). Asıl metinde geçen her ad yenide de geçmelidir.
# Kökler ek alınca değişir (grafiğe, şekle, resme): kelime başı kök aranır. Hangi sorunun
# görsele bağlı olduğuna `girdi.sorular.GORSEL_SOZLERI` karar verir; bu tablo onun yön
# sözleri dışındaki köklerini adlandırır, "saat" de eklenir (saat resmi).
GONDERME_ADLARI = {
    "grafik": ("grafi",),
    "şekil": ("şekil", "şekl"),
    "tablo": ("tablo",),
    "çizelge": ("çizelge",),
    "resim": ("resim", "resm"),
    "görsel": ("görsel",),
    "sayı doğrusu": ("sayı doğrusu",),
    "saat": ("saat",),
}
# Yön sözü ("aşağıdaki şekil") tek başınaysa yenide herhangi bir gönderme kalması yeter.
YON_SOZLERI = ("aşağı", "yukarı", "yandaki")
YON_ADI = "aşağıdaki"


def _var_mi(kucuk: str, kokler: tuple[str, ...]) -> bool:
    return any(re.search(r"(?<!\w)" + re.escape(k), kucuk) for k in kokler)


def gonderme_sozleri(metin: str) -> list[str]:
    """Metindeki görsel gönderme adları, tablo sırasıyla. Somut ad yoksa yön sözü "aşağıdaki"
    olarak döner (yalnızca gönderme olduğunu gösterir)."""
    kucuk = turkce_kucuk(metin)
    adlar = [ad for ad, kokler in GONDERME_ADLARI.items() if _var_mi(kucuk, kokler)]
    if not adlar and _var_mi(kucuk, YON_SOZLERI):
        adlar = [YON_ADI]
    return adlar


def oncul_icerikleri(metin: str) -> list[tuple[str, list[str]]]:
    """Her öncülün numarası ve içindeki kelime, sayı ve işaretler, sırasıyla.

    Bir öncül sonraki numaraya kadar sürer; son öncül cümle sonunda, noktasızsa soru
    kökünde biter. Büyük-küçük harf, noktalama ve kesme işareti fark sayılmaz (#70).
    """
    isaretler = list(_ONCUL_ISARETI.finditer(metin))
    sonuc = []
    for sira, isaret in enumerate(isaretler):
        son = sira == len(isaretler) - 1
        parca = metin[isaret.end() : None if son else isaretler[sira + 1].start()]
        if son:
            parca = next(iter(cumlelere_bol(parca)), "")
        kucuk = turkce_kucuk(parca).replace("'", "").replace("’", "")
        kok = _SORU_KOKU_SOZU.search(kucuk.strip()) if son else None
        if kok and kok.start() > 0:  # başta geçen söz öncülün kendisidir
            kucuk = kucuk.strip()[: kok.start()]
        sonuc.append((isaret["no"], _PARCA.findall(kucuk)))
    return sonuc

