"""İşlem ifadesinin ayrıştırılması, hesaplanması ve karşılaştırılması."""

from fractions import Fraction

import pytest

from app.denetim import ayni_islem, cevap_yaz, hesapla


@pytest.mark.parametrize("ifade, beklenen", [
    ("48 - 15", Fraction(33)),
    ("48 - (10 + 5)", Fraction(33)),
    ("6 * 4 + 2", Fraction(26)),
    ("7 / 2", Fraction(7, 2)),
    ("0.1 + 0.2", Fraction(3, 10)),
    ("2,5 * 4", Fraction(10)),
    ("-5 + 8", Fraction(3)),
    ("12 × 3", Fraction(36)),
    ("12 ÷ 4", Fraction(3)),
    ("12 : 4", Fraction(3)),
    ("48 − 15", Fraction(33)),
])
def test_hesapla_kesin_sonuc_verir(ifade, beklenen):
    sonuc = hesapla(ifade)

    assert sonuc == beklenen
    assert isinstance(sonuc, Fraction)


def test_hesapla_sifira_bolmede_hata_verir():
    with pytest.raises(ZeroDivisionError):
        hesapla("5 / (3 - 3)")


def test_cok_uzun_ifade_reddedilir():
    from app.denetim import GecersizIfade

    with pytest.raises(GecersizIfade):
        hesapla(" + ".join(["1"] * 200))


@pytest.mark.parametrize("a, b", [
    ("48 - (10 + 5)", "48 - 10 - 5"),
    ("6 * 4", "4 * 6"),
    ("48 - 15", "48-15"),
    ("(12 + 8) / 4", "12 / 4 + 8 / 4"),
    ("2,5 * 4", "2.5 * 4"),
])
def test_ayni_islem_esit_ifadeleri_tanir(a, b):
    assert ayni_islem(a, b) is True


@pytest.mark.parametrize("a, b", [
    ("2 + 2", "2 * 2"),
    ("48 - 15", "48 + 15"),
    ("48 - 15", "15 - 48"),
    ("48 - 15", "48 - 51"),
    ("48 - (10 + 5)", "48 - 10 + 5"),
    ("12 / 4", "12 * 4"),
    ("45 * 3", "45"),
])
def test_ayni_islem_farkli_ifadeleri_ayirir(a, b):
    assert ayni_islem(a, b) is False


def test_ayni_islem_her_seferinde_ayni_karari_verir():
    kararlar = {ayni_islem("2 + 2", "2 * 2") for _ in range(50)}

    assert kararlar == {False}


def test_ayni_islem_hep_sifira_bolen_ifadede_ayni_demez():
    assert ayni_islem("6 / (3 - 3)", "6 / (3 - 3)") is False


@pytest.mark.parametrize("deger, yazi", [
    (Fraction(33), "33"),
    (Fraction(7, 2), "3,5"),
    (Fraction(1, 4), "0,25"),
    (Fraction(10, 3), "10/3"),
    (Fraction(-5), "-5"),
])
def test_cevap_yaz_turkce_bicimde_yazar(deger, yazi):
    assert cevap_yaz(deger) == yazi
