"""deneme/sorular.json ve deneme/bozuk.json: elle yazılmış işlemlerle bozma seti."""

import json
from collections import Counter
from pathlib import Path

import pytest

from app.denetim import cevap_yaz, denetle, hesapla

DENEME = Path(__file__).resolve().parents[3] / "deneme"
TURLER = {"yon", "sayi", "kosul", "hedef"}

# Bozulma türünü hangi kontrolün yakalaması gerektiği (docs/moduller/denetim.md)
YAKALAYAN = {
    "yon": "islem",
    "hedef": "islem",
    "sayi": "sayilar",
    "kosul": "olumsuzluk_kosul",
}


def oku(ad):
    with open(DENEME / ad, encoding="utf-8") as f:
        return json.load(f)


SORULAR = {s["id"]: s for s in oku("sorular.json")}
BOZMALAR = oku("bozuk.json")


def test_soru_seti_20_ozgun_sorudan_olusur():
    assert len(SORULAR) == 20
    assert len({s["metin"] for s in SORULAR.values()}) == 20
    for soru in SORULAR.values():
        assert soru["sinif"] in (3, 4)
        assert set(soru) == {"id", "sinif", "metin", "siklar", "islem", "cevap"}


@pytest.mark.parametrize("soru_id", sorted(SORULAR))
def test_sorunun_cevabi_islemiyle_tutarli(soru_id):
    soru = SORULAR[soru_id]

    assert cevap_yaz(hesapla(soru["islem"])) == soru["cevap"]


def test_her_soru_icin_bir_dogru_ve_bir_bozuk_uyarlama_var():
    assert sorted(b["soru_id"] for b in BOZMALAR) == sorted(SORULAR)
    turler = Counter(b["bozuk"]["tur"] for b in BOZMALAR)
    assert set(turler) == TURLER
    assert all(sayi >= 4 for sayi in turler.values())


def _denetle(soru, uyarlama, max_kelime):
    return denetle(
        asil_metin=soru["metin"],
        asil_islem=soru["islem"],
        yeni_metin=uyarlama["cumleler"],
        yeni_islem=uyarlama["islem"],
        siklar_asil=soru["siklar"],
        siklar_yeni=uyarlama["siklar"],
        max_kelime=max_kelime,
    )


@pytest.mark.parametrize("bozma", BOZMALAR, ids=lambda b: b["soru_id"])
def test_dogru_uyarlama_gecer(bozma):
    soru = SORULAR[bozma["soru_id"]]
    sonuc = _denetle(soru, bozma["dogru"], bozma["max_kelime"])

    assert sonuc["durum"] == "gecti", sonuc["gerekce"]
    assert sonuc["denetim"]["cumle_uzunlugu"]["gecti"] is True
    assert sonuc["cevap"] == soru["cevap"]


@pytest.mark.parametrize("bozma", BOZMALAR, ids=lambda b: f'{b["soru_id"]}-{b["bozuk"]["tur"]}')
def test_bozuk_uyarlama_durur_ve_dogru_kontrol_yakalar(bozma):
    soru = SORULAR[bozma["soru_id"]]
    sonuc = _denetle(soru, bozma["bozuk"], bozma["max_kelime"])

    assert sonuc["durum"] == "durduruldu"
    yakalayan = YAKALAYAN[bozma["bozuk"]["tur"]]
    assert sonuc["denetim"][yakalayan]["gecti"] is False, sonuc["denetim"]


# --- Cevabı görsele bağlı sorular (#58): deneme/bozuk_gorsel.json --------------

from app.girdi.sorular import cevap_hesaplanamaz_mi  # noqa: E402

GORSEL = oku("bozuk_gorsel.json")
GORSEL_YAKALAYAN = {"gonderme": "gonderme", "sayi": "sayilar", "oncul": "gonderme"}


def _gorsel_denetle(kayit, beklenen):
    u = kayit[beklenen]
    return denetle(
        kayit["metin"], None, u["cumleler"], None, kayit["siklar"], u["siklar"], kayit["max_kelime"],
        hesaplanamaz=True,
    )


def test_gorsel_seti_uydurma_ve_gorsele_bagli_sorulardan_olusur():
    assert len(GORSEL) >= 3
    assert {k["bozuk"]["tur"] for k in GORSEL} == set(GORSEL_YAKALAYAN)
    for kayit in GORSEL:
        assert cevap_hesaplanamaz_mi(kayit["metin"]), kayit["id"]


@pytest.mark.parametrize("kayit", GORSEL, ids=lambda k: k["id"])
def test_gorsel_setinde_dogru_gecer_bozuk_durur(kayit):
    dogru = _gorsel_denetle(kayit, "dogru")
    assert dogru["durum"] == "gecti", dogru["gerekce"]
    assert dogru["denetim"]["cumle_uzunlugu"]["gecti"]

    bozuk = _gorsel_denetle(kayit, "bozuk")
    assert bozuk["durum"] == "durduruldu"
    assert not bozuk["denetim"][GORSEL_YAKALAYAN[kayit["bozuk"]["tur"]]]["gecti"]
