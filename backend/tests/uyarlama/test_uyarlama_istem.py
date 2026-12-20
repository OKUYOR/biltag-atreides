"""Modele giden isteği kuran fonksiyonlar (docs/11-ornek-json.md bölüm 1 ve 3)."""

from __future__ import annotations

import inspect
import json

import pytest

from app.uyarlama import islem_istegi, uyarlama_istegi

ASIL = "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?"


def test_uyarlama_istegi_govdesi_bolum_1_ile_birebir_aynidir():
    istek = uyarlama_istegi(ASIL, None, 10)

    assert istek.amac == "uyarlama"
    assert json.loads(istek.kullanici) == {
        "gorev": "uyarlama",
        "soru_metni": ASIL,
        "siklar": None,
        "ayarlar": {"max_kelime": 10},
    }
    assert istek.duzeltme is None


def test_uyarlama_istegi_siklari_aynen_tasir():
    istek = uyarlama_istegi("Hangisi 12'dir?", ["A) 10", "B) 12"], 8)
    assert json.loads(istek.kullanici)["siklar"] == ["A) 10", "B) 12"]


def test_yeniden_uretimde_gerekce_duzeltme_notuyla_gider_govde_degismez():
    gerekce = "İşlem değişti: asıl soruda 48 - 15 = 33, yeni hâlinde 48 + 15 = 63."
    ilk, ikinci = uyarlama_istegi(ASIL, None, 10), uyarlama_istegi(ASIL, None, 10, gerekce)

    assert ikinci.kullanici == ilk.kullanici
    assert gerekce in ikinci.duzeltme


def test_gecersiz_max_kelime_kabul_edilmez():
    with pytest.raises(ValueError):
        uyarlama_istegi(ASIL, None, 7)


def test_islem_istegi_yalnizca_tek_metin_tasir():
    istek = islem_istegi("Ali'nin 48 cevizi var. 15 cevizi kardeşine verdi. Kaç cevizi kaldı?")

    assert istek.amac == "islem_cikarma"
    assert json.loads(istek.kullanici) == {
        "gorev": "islem_cikarma",
        "metin": "Ali'nin 48 cevizi var. 15 cevizi kardeşine verdi. Kaç cevizi kaldı?",
    }
    assert istek.duzeltme is None


def test_istegi_kuran_fonksiyonlar_ogrenci_almaz_yalnizca_metin_ve_sayisal_ayar_alir():
    # docs/08-kodlama-standartlari.md: "İsteği kuran fonksiyon öğrenci nesnesi almaz."
    assert list(inspect.signature(uyarlama_istegi).parameters) == [
        "soru_metni",
        "siklar",
        "max_kelime",
        "gerekce",
    ]
    assert list(inspect.signature(islem_istegi).parameters) == ["metin"]


def test_islem_cikarma_istemi_cevap_istemez_uyarlama_istemi_kurallari_tasir():
    uyarlama, islem = uyarlama_istegi(ASIL, None, 10), islem_istegi(ASIL)

    assert '"cumleler"' in uyarlama.sistem
    assert "max_kelime" in uyarlama.sistem
    for alan in ('"islem"', '"soru_hedefi"', '"cozulebilir"'):
        assert alan in islem.sistem
    assert '"cevap"' not in uyarlama.sistem + islem.sistem


def test_uyarlama_istemi_onculleri_aynen_yazdirir():
    # Denetim öncül içeriğini kelimesi kelimesine karşılaştırır (#70).
    sistem = uyarlama_istegi(ASIL, None, 10).sistem
    assert "Öncüller" in sistem and "kelimesi kelimesine" in sistem

