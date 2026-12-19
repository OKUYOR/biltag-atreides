"""Ayar önerisi kural tablosunun her satırı (docs/moduller/cozulmus-kagittan-oneri.md)."""

from __future__ import annotations

import pytest

from app.oneri import Isaret, oner

DOGRU, YANLIS, BOS = "dogru", "yanlis", "bos"


def _isaretler(*ciftler) -> list[Isaret]:
    return [Isaret(sonuc, en_uzun) for sonuc, en_uzun in ciftler]


def test_bos_sorularin_yarisinda_cumle_sinira_yakinsa_sinir_iki_azalir():
    oneri, mesaj = oner(_isaretler((DOGRU, 4), (BOS, 10), (BOS, 9)), sinir=10, simdiki=10)

    assert mesaj is None
    assert oneri == {
        "ayar": "max_kelime",
        "simdiki": 10,
        "onerilen": 8,
        "gerekce": "Boş kalan 2 sorunun ikisinde de 9 veya daha çok kelimelik cümle var.",
    }


@pytest.mark.parametrize(
    ("bos_uzunluklari", "onerilir"),
    [((8, 3), True), ((8, 3, 3), False), ((7, 7), False), ((8,), True)],
)
def test_sinira_en_cok_iki_kelime_uzak_ve_en_az_yarisi_siniri(bos_uzunluklari, onerilir):
    isaretler = _isaretler((DOGRU, 4), (DOGRU, 4), *[(BOS, n) for n in bos_uzunluklari])

    oneri, mesaj = oner(isaretler, sinir=10, simdiki=10)

    assert (oneri is not None) is onerilir
    assert (mesaj is None) is onerilir


def test_butun_sorular_dogruysa_degisiklik_onerilmez():
    oneri, mesaj = oner(_isaretler((DOGRU, 10), (DOGRU, 10), (DOGRU, 10)), sinir=10, simdiki=10)

    assert oneri is None
    assert mesaj == "Bütün sorular doğru. Değişiklik önerilmiyor."


def test_yanlislar_cogunluktaysa_ayar_onerilmez():
    oneri, mesaj = oner(_isaretler((YANLIS, 10), (YANLIS, 10), (BOS, 10)), sinir=10, simdiki=10)

    assert oneri is None
    assert "Sorun okumada olmayabilir" in mesaj


def test_yanlislar_tam_yariysa_cogunluk_sayilmaz():
    isaretler = _isaretler((YANLIS, 4), (YANLIS, 4), (BOS, 10), (BOS, 10))

    oneri, _ = oner(isaretler, sinir=10, simdiki=10)

    assert oneri["onerilen"] == 8


@pytest.mark.parametrize("adet", [1, 2])
def test_uc_sorudan_azsa_oneri_yoktur(adet):
    oneri, mesaj = oner(_isaretler(*[(BOS, 10)] * adet), sinir=10, simdiki=10)

    assert oneri is None
    assert mesaj == "Öneri için yeterli soru yok."


def test_sinir_altiya_inmisse_daha_azaltilmaz():
    oneri, mesaj = oner(_isaretler((BOS, 6), (BOS, 6), (DOGRU, 3)), sinir=6, simdiki=6)

    assert oneri is None
    assert "en düşük" in mesaj


def test_sekiz_sinirinda_alti_onerilir():
    oneri, _ = oner(_isaretler((BOS, 8), (BOS, 3), (DOGRU, 3)), sinir=8, simdiki=8)

    assert (oneri["simdiki"], oneri["onerilen"]) == (8, 6)
    assert oneri["gerekce"] == "Boş kalan 2 sorunun 1 tanesinde 8 veya daha çok kelimelik cümle var."


def test_ayar_bu_kagittan_sonra_dusurulduyse_ikinci_kez_dusurulmez():
    """Kâğıt 10 kelimeyle üretildi, öğrencinin ayarı artık 8: aynı kâğıt 6'ya indirmez."""
    oneri, mesaj = oner(_isaretler((BOS, 10), (BOS, 10), (DOGRU, 3)), sinir=10, simdiki=8)

    assert oneri is None
    assert "zaten" in mesaj


def test_mesajlarda_neden_veya_teshis_yoktur():
    durumlar = [
        _isaretler((BOS, 10), (BOS, 10), (BOS, 10)),
        _isaretler((YANLIS, 10), (YANLIS, 10), (YANLIS, 10)),
    ]
    for isaretler in durumlar:
        oneri, mesaj = oner(isaretler, sinir=10, simdiki=10)
        yazi = (mesaj or oneri["gerekce"]).lower()
        assert not any(k in yazi for k in ("disleksi", "güçlüğü", "okuyamıyor", "anlamıyor"))


def test_oneri_ogrencinin_simdiki_sinirini_iki_azaltir():
    """Kâğıt 8 kelimeyle üretildi, öğrencinin ayarı 10: öneri 6'ya atlamaz."""
    oneri, _ = oner(_isaretler((BOS, 8), (BOS, 8), (DOGRU, 3)), sinir=8, simdiki=10)

    assert (oneri["simdiki"], oneri["onerilen"]) == (10, 8)
