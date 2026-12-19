"""YZ uyarı notu (issue #13, FR-37): durdurmaz, başarısız olursa boş kalır, kapatılabilir."""

from __future__ import annotations

import json

import pytest

from app.llm import LlmIstegi, LlmUlasilamadi, LlmZamanAsimi, SahteSaglayici
from app.modeller import UyarlanmisSoru
from app.uyarlama.istem import uyari_istegi
from app.uyarlama.soru import uyari_notu_al

from test_uyarlama_api import (  # noqa: F401  (fixture)
    ALDI,
    API,
    ASIL,
    DOGRU,
    SahteModel,
    _kagit,
    _ogrenci,
    _sonuc,
    _uyarla,
    ogretmen,
)

NOT = "Yeni metinde kimin verdiği belirsiz."


class UyariliModel(SahteModel):
    def __init__(self, uyari=json.dumps({"uyari_notu": NOT}, ensure_ascii=False)) -> None:
        super().__init__()
        self.uyari = uyari

    def __call__(self, istek: LlmIstegi):
        if istek.amac == "uyari":
            return self.uyari
        return super().__call__(istek)


@pytest.fixture(autouse=True)
def _varsayilan_ortam(monkeypatch):
    monkeypatch.delenv("UYARI_NOTU", raising=False)


def _calistir(istemci, uygulama, ogretmen, model):
    sahte = SahteSaglayici(yanitla=model)
    uygulama.state.llm_saglayici = sahte
    kagit_id, _ = _kagit(uygulama, ogretmen, [(ASIL, None, False)])
    _uyarla(istemci, kagit_id, [_ogrenci(uygulama, ogretmen)])
    sonuc = _sonuc(istemci, kagit_id)
    (uk,) = sonuc["uyarlanmis_kagitlar"]
    (soru,) = uk["sorular"]
    return sahte, uk, soru


def test_uyari_istegi_iki_metni_tasir_baska_bir_sey_tasimaz():
    istek = uyari_istegi(ASIL, DOGRU)

    assert istek.amac == "uyari"
    assert json.loads(istek.kullanici) == {"gorev": "uyari", "asil_metin": ASIL, "yeni_metin": " ".join(DOGRU)}


@pytest.mark.parametrize(
    ("yanit", "beklenen"),
    [
        (json.dumps({"uyari_notu": "  Bir  cümle\nnot. "}), "Bir cümle not."),
        ('{"uyari_notu": null}', None),
        ('{"uyari_notu": "  "}', None),
        ('{"uyari_notu": 5}', None),
        ("[1]", None),
        ("bozuk", None),
        (LlmZamanAsimi("zaman aşımı"), None),
        (LlmUlasilamadi("yok"), None),
        (RuntimeError("beklenmeyen"), None),
    ],
)
def test_uyari_yaniti_okunur_hata_bos_not_olur(yanit, beklenen):
    assert uyari_notu_al(SahteSaglayici([yanit]), ASIL, DOGRU) == beklenen


def test_uyari_notu_soruya_yazilir_ama_kagidi_durdurmaz(istemci, uygulama, ogretmen):
    _, uk, soru = _calistir(istemci, uygulama, ogretmen, UyariliModel())

    assert soru["uyari_notu"] == NOT
    assert (soru["durum"], uk["durum"]) == ("gecti", "onaya_hazir")
    assert istemci.post(f"{API}/uyarlanmis-kagitlar/{uk['id']}/onay").status_code == 200


@pytest.mark.parametrize("hata", [LlmZamanAsimi("zaman aşımı"), LlmUlasilamadi("yok"), "bozuk"])
def test_uyari_cagrisi_hata_verince_uyarlama_yine_tamamlanir(istemci, uygulama, ogretmen, hata):
    _, uk, soru = _calistir(istemci, uygulama, ogretmen, UyariliModel(uyari=hata))

    assert soru["uyari_notu"] is None
    assert (soru["durum"], soru["cumleler"], uk["durum"]) == ("gecti", DOGRU, "onaya_hazir")


@pytest.mark.parametrize("deger", ["0", "kapali", "HAYIR", "false"])
def test_ortam_degiskeniyle_kapatilinca_cagri_yapilmaz(istemci, uygulama, ogretmen, monkeypatch, deger):
    monkeypatch.setenv("UYARI_NOTU", deger)

    sahte, _, soru = _calistir(istemci, uygulama, ogretmen, UyariliModel())

    assert soru["uyari_notu"] is None
    assert "uyari" not in [i.amac for i in sahte.istekler]


def test_durdurulan_soru_icin_cagri_yapilmaz_ve_eski_not_silinir(istemci, uygulama, ogretmen):
    sahte, _, soru = _calistir(istemci, uygulama, ogretmen, UyariliModel())
    once = [i.amac for i in sahte.istekler].count("uyari")

    yanit = istemci.patch(f"{API}/uyarlanmis-sorular/{soru['id']}", json={"cumleler": ALDI})

    assert (yanit.json()["durum"], yanit.json()["uyari_notu"]) == ("durduruldu", None)
    assert [i.amac for i in sahte.istekler].count("uyari") == once


def test_elle_duzeltme_ve_yeniden_uretim_notu_yeniler_asil_soru_siler(istemci, uygulama, ogretmen):
    model = UyariliModel()
    _, _, soru = _calistir(istemci, uygulama, ogretmen, model)
    adres = f"{API}/uyarlanmis-sorular/{soru['id']}"

    model.uyari = '{"uyari_notu": "Düzeltme notu."}'
    assert istemci.patch(adres, json={"cumleler": DOGRU}).json()["uyari_notu"] == "Düzeltme notu."
    model.uyari = '{"uyari_notu": "Üretim notu."}'
    assert istemci.post(f"{adres}/yeniden-uret").json()["uyari_notu"] == "Üretim notu."
    assert istemci.post(f"{adres}/asli-kullan").json()["uyari_notu"] is None


def test_gerekce_kendi_sutununda_saklanir(istemci, uygulama, ogretmen):
    _, _, soru = _calistir(istemci, uygulama, ogretmen, UyariliModel())
    yanit = istemci.patch(f"{API}/uyarlanmis-sorular/{soru['id']}", json={"cumleler": ALDI}).json()

    with uygulama.state.oturum_fabrikasi() as db:
        satir = db.get(UyarlanmisSoru, soru["id"])
        assert satir.gerekce == yanit["gerekce"] and satir.gerekce
        assert "gerekce" not in satir.denetim


def test_eski_kayitta_denetim_icindeki_gerekce_okunur(istemci, uygulama, ogretmen):
    """Sütundan önce yazılmış satır: gerekçe denetim JSON'undadır."""
    _, uk, soru = _calistir(istemci, uygulama, ogretmen, UyariliModel())
    with uygulama.state.oturum_fabrikasi() as db:
        satir = db.get(UyarlanmisSoru, soru["id"])
        satir.denetim = {**satir.denetim, "gerekce": "Eski gerekçe."}
        satir.gerekce = None
        db.commit()
        kagit_id = satir.soru.kagit_id

    (yeni_uk,) = _sonuc(istemci, kagit_id)["uyarlanmis_kagitlar"]

    assert yeni_uk["sorular"][0]["gerekce"] == "Eski gerekçe."
