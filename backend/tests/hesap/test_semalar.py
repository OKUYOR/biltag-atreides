"""docs/11-ornek-json.md icindeki her JSON orneginin semalar.py modelleriyle uyumu."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel, ValidationError

from app import semalar as s

BELGE = Path(__file__).resolve().parents[3] / "docs" / "11-ornek-json.md"

# Siradaki her ```json blogu: (bolum basliginin baslangici, modeller, alt anahtar).
# Alt anahtar doluysa blok {anahtar: deger} parcasidir; model degeri dogrular.
ESLEME: list[tuple[str, tuple[type[BaseModel], ...], str | None]] = [
    ("1.", (s.LlmUyarlamaIstegi,), None),
    ("2.", (s.LlmUyarlamaYaniti,), None),
    ("3.", (s.IslemCikarmaYaniti,), None),
    ("4.", (s.KagitSonucuYaniti,), None),
    ("5.", (s.UyarlanmisSoruYaniti,), None),
    ("6.", (s.OneriYaniti,), None),
    ("7.", (s.HataYaniti,), None),
    ("8.", (s.KayitIstegi,), None),
    ("8.", (s.GirisIstegi,), None),
    ("8.", (s.OgretmenYaniti,), None),
    ("9.", (s.OgrenciListesiYaniti,), None),
    ("9.", (s.OgrenciOlusturmaIstegi, s.OgrenciGuncellemeIstegi), None),
    ("9.", (s.AyarGuncellemeIstegi,), None),
    ("10.", (s.KagitListesiYaniti,), None),
    ("10.", (s.KagitOlusturmaYaniti,), None),
    ("10.", (s.SoruOnayIstegi,), None),
    ("11.", (s.UyarlaIstegi,), None),
    ("11.", (s.UyarlaYaniti,), None),
    ("11.", (s.Ilerleme,), "ilerleme"),
    ("11.", (s.ElleDuzeltmeIstegi,), None),
    ("11.", (s.OnayYaniti,), None),
    ("11.", (s.BaskiYaniti,), None),
    ("12.", (s.CozumIsaretleriYaniti,), None),
    ("12.", (s.OneriIstegi,), None),
    ("12.", (s.OneriKarariIstegi,), None),
    ("12.", (s.OneriKarariYaniti,), None),
    ("13.", (s.GidenVeriYaniti,), None),
]


def _bloklari_oku() -> list[tuple[str, Any]]:
    """Belgedeki ```json bloklarini, ait olduklari ## basligiyla sirayla dondurur."""
    bloklar: list[tuple[str, Any]] = []
    baslik = ""
    satirlar = BELGE.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(satirlar):
        satir = satirlar[i]
        if satir.startswith("## "):
            baslik = satir[3:].strip()
        elif satir.strip() == "```json":
            govde: list[str] = []
            i += 1
            while satirlar[i].strip() != "```":
                govde.append(satirlar[i])
                i += 1
            bloklar.append((baslik, json.loads("\n".join(govde))))
        i += 1
    return bloklar


BLOKLAR = _bloklari_oku()


def test_her_blok_eslenmis():
    assert len(BLOKLAR) == len(ESLEME), (
        f"belgede {len(BLOKLAR)} JSON blogu var, eslemede {len(ESLEME)} satir var"
    )
    for sira, ((baslik, _), (beklenen, _, _)) in enumerate(zip(BLOKLAR, ESLEME)):
        assert re.match(rf"{re.escape(beklenen)}\s", baslik), (
            f"{sira}. blok '{baslik}' altinda, esleme '{beklenen}' bekliyor"
        )


@pytest.mark.parametrize(
    ("sira", "model"),
    [(sira, model) for sira, (_, modeller, _) in enumerate(ESLEME) for model in modeller],
    ids=lambda d: d.__name__ if isinstance(d, type) else str(d),
)
def test_ornek_modelle_dogrulanir_ve_aynen_doner(sira: int, model: type[BaseModel]):
    if sira >= len(BLOKLAR):
        pytest.fail("eslemedeki satirin belgede blogu yok")
    _, ornek = BLOKLAR[sira]
    anahtar = ESLEME[sira][2]
    if anahtar is not None:
        assert list(ornek) == [anahtar]
        ornek = ornek[anahtar]
    nesne = model.model_validate(ornek)
    assert nesne.model_dump(mode="json") == ornek
    # JSON metninden dogrulama da (FastAPI'nin yolu) ayni sonucu verir.
    assert model.model_validate_json(json.dumps(ornek)).model_dump(mode="json") == ornek


def _ornek(model: type[BaseModel]) -> dict[str, Any]:
    for sira, (_, modeller, anahtar) in enumerate(ESLEME):
        if model in modeller and anahtar is None:
            return json.loads(json.dumps(BLOKLAR[sira][1]))
    raise KeyError(model.__name__)


# --- Negatif testler ---------------------------------------------------------


@pytest.mark.parametrize(
    ("alan", "deger"),
    [
        ("max_kelime", 7),
        ("max_kelime", 12),
        ("yazi_tipi", "comic_sans"),
        ("punto", 15),
        ("renkli_hece", "evet"),
    ],
)
def test_ayar_guncelleme_izinsiz_deger_reddedilir(alan: str, deger: Any):
    veri = _ornek(s.AyarGuncellemeIstegi) | {alan: deger}
    with pytest.raises(ValidationError):
        s.AyarGuncellemeIstegi.model_validate(veri)


@pytest.mark.parametrize("deger", [6, 8, 10])
def test_ayar_guncelleme_izinli_max_kelime(deger: int):
    veri = _ornek(s.AyarGuncellemeIstegi) | {"max_kelime": deger}
    assert s.AyarGuncellemeIstegi.model_validate(veri).max_kelime == deger


@pytest.mark.parametrize(("alan", "deger"), [("profil", "okuma_destegi"), ("satir_araligi", 2.0)])
def test_ayar_guncellemede_profil_ve_satir_araligi_gonderilemez(alan: str, deger: Any):
    veri = _ornek(s.AyarGuncellemeIstegi) | {alan: deger}
    with pytest.raises(ValidationError):
        s.AyarGuncellemeIstegi.model_validate(veri)


def test_llm_istegine_ogrenci_bilgisi_eklenemez():
    veri = _ornek(s.LlmUyarlamaIstegi) | {"ogrenci_adi": "Öğrenci A"}
    with pytest.raises(ValidationError):
        s.LlmUyarlamaIstegi.model_validate(veri)


def test_llm_yaniti_cevap_tasiyamaz():
    veri = _ornek(s.LlmUyarlamaYaniti) | {"cevap": "33"}
    with pytest.raises(ValidationError):
        s.LlmUyarlamaYaniti.model_validate(veri)


def test_llm_yaniti_bos_cumle_listesi_reddedilir():
    with pytest.raises(ValidationError):
        s.LlmUyarlamaYaniti.model_validate({"cumleler": []})


@pytest.mark.parametrize("eposta", ["", "ornek", "ornek@", "@ornek.test", "a b@ornek.test", "a@ornek"])
def test_kayit_gecersiz_eposta_reddedilir(eposta: str):
    veri = _ornek(s.KayitIstegi) | {"eposta": eposta}
    with pytest.raises(ValidationError):
        s.KayitIstegi.model_validate(veri)


def test_kayit_kisa_parola_reddedilir():
    veri = _ornek(s.KayitIstegi) | {"parola": "1234567"}
    with pytest.raises(ValidationError):
        s.KayitIstegi.model_validate(veri)


def test_kayit_eposta_kucuk_harfe_cevrilir():
    veri = _ornek(s.KayitIstegi) | {"eposta": "  Ogretmen@Ornek.TEST "}
    assert s.KayitIstegi.model_validate(veri).eposta == "ogretmen@ornek.test"


def test_kayit_bos_ad_reddedilir():
    veri = _ornek(s.KayitIstegi) | {"ad": "   "}
    with pytest.raises(ValidationError):
        s.KayitIstegi.model_validate(veri)


def test_ogrenci_guncelleme_kismi_ve_null_reddi():
    kismi = s.OgrenciGuncellemeIstegi.model_validate({"sinif": 4})
    assert kismi.model_dump(exclude_unset=True) == {"sinif": 4}
    with pytest.raises(ValidationError):
        s.OgrenciGuncellemeIstegi.model_validate({"ad": None})


def test_ogrenci_nesnesinde_tani_alani_yok():
    assert "tani" not in s.OgrenciYaniti.model_fields
    veri = _ornek(s.OgrenciListesiYaniti)["ogrenciler"][0] | {"tani": "disleksi"}
    with pytest.raises(ValidationError):
        s.OgrenciYaniti.model_validate(veri)


def test_oneri_yoksa_mesaj_gerekir_ve_yanitta_gorunur():
    veri = _ornek(s.OneriYaniti) | {"oneri": None, "durum": "oneri_yok"}
    with pytest.raises(ValidationError):
        s.OneriYaniti.model_validate(veri)
    veri["mesaj"] = "Öneri için yeterli soru yok."
    nesne = s.OneriYaniti.model_validate(veri)
    assert nesne.model_dump(mode="json")["mesaj"] == "Öneri için yeterli soru yok."


def test_uyarla_istegi_bos_veya_tekrarli_reddedilir():
    with pytest.raises(ValidationError):
        s.UyarlaIstegi.model_validate({"ogrenci_idleri": []})
    with pytest.raises(ValidationError):
        s.UyarlaIstegi.model_validate({"ogrenci_idleri": ["ogr-a", "ogr-a"]})


def test_saat_dilimsiz_zaman_reddedilir():
    veri = _ornek(s.OnayYaniti) | {"onay_zamani": "2026-12-19T10:12:00"}
    with pytest.raises(ValidationError):
        s.OnayYaniti.model_validate(veri)


def test_ilerleme_tamamlanan_toplami_asamaz():
    with pytest.raises(ValidationError):
        s.Ilerleme.model_validate({"tamamlanan": 11, "toplam": 10})


def test_api_hatasi_oznitelikleri():
    hata = s.ApiHatasi(409, "UYARLANIYOR", "Uyarlama sürüyor.")
    assert (hata.durum, hata.kod, hata.mesaj) == (409, "UYARLANIYOR", "Uyarlama sürüyor.")
    yanit = s.HataYaniti(hata=s.HataIcerigi(kod=hata.kod, mesaj=hata.mesaj))
    assert yanit.model_dump() == {"hata": {"kod": "UYARLANIYOR", "mesaj": "Uyarlama sürüyor."}}
