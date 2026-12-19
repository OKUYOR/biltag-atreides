"""Metinden sayı, kelime ve koşul çıkaran yardımcılar."""

import pytest

from app.denetim import kelime_sayisi, sayilari_bul, turkce_kucuk


@pytest.mark.parametrize("metin, sayilar", [
    ("48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdi.", ["48", "15"]),
    ("Kalem 2,5 lira. Defter 12 lira.", ["2,5", "12"]),
    ("Okulda 1.250 öğrenci var.", ["1250"]),
    ("Ali 48. sırada bekliyor.", ["48"]),
    ("Saat 10.30'da 3 otobüs kalktı.", ["10", "30", "3"]),
    ("Fiyatı 7,50 liradır.", ["7,5"]),
    ("Hiç sayı yok.", []),
])
def test_sayilari_bul(metin, sayilar):
    assert sayilari_bul(metin) == sayilar


@pytest.mark.parametrize("metin, kucuk", [
    ("DEĞİL", "değil"),
    ("IRMAK", "ırmak"),
    ("İstanbul", "istanbul"),
    ("EN AZ", "en az"),
])
def test_turkce_kucuk(metin, kucuk):
    assert turkce_kucuk(metin) == kucuk


@pytest.mark.parametrize("cumle, sayi", [
    ("Ali'nin 48 cevizi var.", 4),
    ("Kaç cevizi kaldı?", 3),
    ("Ali - Ayşe ile geldi.", 4),
    ("", 0),
])
def test_kelime_sayisi(cumle, sayi):
    assert kelime_sayisi(cumle) == sayi
