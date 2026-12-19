"""İşlem ifadesini `ast` ile ayrıştırıp `Fraction` ile hesaplar. `eval` yoktur.

Yalnızca sayı, + - * / ve parantez kabul edilir (docs/08-kodlama-standartlari.md).
"""

import ast
import random
import re
from fractions import Fraction

EN_UZUN_IFADE = 200  # karakter
DENEME_SAYISI = 5

_ISLEMLER = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
}

# Modelin veya öğretmenin yazabileceği işaretler
_ISARETLER = str.maketrans({"×": "*", "÷": "/", ":": "/", "−": "-"})


class GecersizIfade(ValueError):
    """İfade boş, bozuk ya da izin verilmeyen bir öğe içeriyor."""


def _agac(ifade: str) -> ast.expr:
    if not isinstance(ifade, str):
        raise GecersizIfade("İşlem yazı değil.")
    metin = re.sub(r"(?<=\d),(?=\d)", ".", ifade.translate(_ISARETLER)).strip()
    if not metin:
        raise GecersizIfade("İşlem boş.")
    if len(metin) > EN_UZUN_IFADE:
        raise GecersizIfade("İşlem çok uzun.")
    try:
        govde = ast.parse(metin, mode="eval").body
    except SyntaxError:
        raise GecersizIfade("İşlem okunamadı.") from None
    _dogrula(govde)
    return govde


def _dogrula(dugum: ast.AST) -> None:
    if isinstance(dugum, ast.BinOp) and type(dugum.op) in _ISLEMLER:
        _dogrula(dugum.left)
        _dogrula(dugum.right)
    elif isinstance(dugum, ast.UnaryOp) and isinstance(dugum.op, (ast.USub, ast.UAdd)):
        _dogrula(dugum.operand)
    elif isinstance(dugum, ast.Constant) and type(dugum.value) in (int, float):
        _sabit(dugum)
    else:
        raise GecersizIfade(f"İşlemde izin verilmeyen öğe var: {type(dugum).__name__}.")


def _sabit(dugum: ast.Constant) -> Fraction:
    try:
        # str(): 0.1 → "0.1" → 1/10; float yuvarlaması karşılaştırmaya girmez
        return Fraction(str(dugum.value))
    except ValueError:
        raise GecersizIfade("İşlemde geçersiz sayı var.") from None


def _hesapla(dugum: ast.expr, yerine: dict[Fraction, Fraction] | None = None) -> Fraction:
    if isinstance(dugum, ast.BinOp):
        sol = _hesapla(dugum.left, yerine)
        sag = _hesapla(dugum.right, yerine)
        return _ISLEMLER[type(dugum.op)](sol, sag)
    if isinstance(dugum, ast.UnaryOp):
        deger = _hesapla(dugum.operand, yerine)
        return -deger if isinstance(dugum.op, ast.USub) else deger
    deger = _sabit(dugum)
    return yerine[deger] if yerine is not None else deger


def _sabitler(dugum: ast.expr) -> set[Fraction]:
    return {_sabit(d) for d in ast.walk(dugum) if isinstance(d, ast.Constant)}


def hesapla(ifade: str) -> Fraction:
    """İfadenin kesin değeri. Sıfıra bölmede ZeroDivisionError verir."""
    return _hesapla(_agac(ifade))


def ayni_islem(a: str, b: str) -> bool:
    """İki ifade aynı işlem mi?

    Her farklı sayı, iki ifadede de aynı rastgele sayıyla değiştirilir ve iki
    ifade DENEME_SAYISI kez hesaplanır. Sonuçlar hep aynıysa işlem aynıdır:
    48-(10+5) ile 48-10-5 aynı, 2+2 ile 2*2 farklıdır. Sıfıra bölen deneme
    atlanır. Sabit tohum, aynı girdiye her zaman aynı kararı verdirir.
    """
    agac_a, agac_b = _agac(a), _agac(b)
    sayilar = sorted(_sabitler(agac_a) | _sabitler(agac_b))
    rastgele = random.Random(0)
    basarili = 0
    for _ in range(DENEME_SAYISI * 10):
        yeni = rastgele.sample(range(2, 1_000_000), len(sayilar))
        yerine = {s: Fraction(y) for s, y in zip(sayilar, yeni)}
        try:
            sonuc_a = _hesapla(agac_a, yerine)
            sonuc_b = _hesapla(agac_b, yerine)
        except ZeroDivisionError:
            continue
        if sonuc_a != sonuc_b:
            return False
        basarili += 1
        if basarili == DENEME_SAYISI:
            return True
    return False


def cevap_yaz(deger: Fraction) -> str:
    """33 → "33", 7/2 → "3,5", 10/3 → "10/3"."""
    if deger.denominator == 1:
        return str(deger.numerator)
    kalan_payda = deger.denominator
    for asal in (2, 5):
        while kalan_payda % asal == 0:
            kalan_payda //= asal
    if kalan_payda != 1:
        return f"{deger.numerator}/{deger.denominator}"
    basamak = 0
    while 10**basamak % deger.denominator:
        basamak += 1
    tam, ondalik = divmod(abs(deger.numerator) * 10**basamak // deger.denominator, 10**basamak)
    isaret = "-" if deger < 0 else ""
    return f"{isaret}{tam},{ondalik:0{basamak}d}"
