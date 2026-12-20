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
        ("max_kelime", 13),
        ("yazi_tipi", "comic_sans"),
        ("punto", 15),
        ("renkli_hece", "evet"),
    ],
)
def test_ayar_guncelleme_izinsiz_deger_reddedilir(alan: str, deger: Any):
    veri = _ornek(s.AyarGuncellemeIstegi) | {alan: deger}
    with pytest.raises(ValidationError):
        s.AyarGuncellemeIstegi.model_validate(veri)


@pytest.mark.parametrize("deger", [4, 6, 8, 10, 12])
def test_ayar_guncelleme_izinli_max_kelime(deger: int):
    veri = _ornek(s.AyarGuncellemeIstegi) | {"max_kelime": deger}
    assert s.AyarGuncellemeIstegi.model_validate(veri).max_kelime == deger


@pytest.mark.parametrize(("alan", "deger"), [("profil", "okuma_destegi"), ("satir_araligi", 1.0)])
def test_ayar_guncellemede_profil_ve_dar_satir_araligi_gonderilemez(alan: str, deger: Any):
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
    veri = _ornek(s.OneriYaniti) | {"oneri": None, "mesaj": None}
    with pytest.raises(ValidationError):
        s.OneriYaniti.model_validate(veri)
    veri["mesaj"] = "   "
    with pytest.raises(ValidationError):
        s.OneriYaniti.model_validate(veri)
    veri["mesaj"] = "Öneri için yeterli soru yok."
    nesne = s.OneriYaniti.model_validate(veri)
    assert nesne.model_dump(mode="json")["mesaj"] == "Öneri için yeterli soru yok."


def test_oneri_yaniti_mesaj_null_olsa_da_alan_yanitta_durur():
    ornek = _ornek(s.OneriYaniti)
    assert ornek["mesaj"] is None
    assert "mesaj" in s.OneriYaniti.model_validate(ornek).model_dump(mode="json")
    with pytest.raises(ValidationError):
        s.OneriYaniti.model_validate({k: v for k, v in ornek.items() if k != "mesaj"})


def test_oneri_yaniti_belgede_olmayan_durum_reddedilir():
    veri = _ornek(s.OneriYaniti) | {
        "oneri": None,
        "mesaj": "Sorun okumada olmayabilir.",
        "durum": "oneri_yok",
    }
    with pytest.raises(ValidationError):
        s.OneriYaniti.model_validate(veri)


def test_isaretlerde_kutu_alani_yok():
    istek = _ornek(s.OneriIstegi)
    istek["isaretler"][0]["kutu"] = "dolu"
    with pytest.raises(ValidationError):
        s.OneriIstegi.model_validate(istek)
    yanit = _ornek(s.OneriYaniti)
    yanit["isaretler"][0]["kutu"] = "dolu"
    with pytest.raises(ValidationError):
        s.OneriYaniti.model_validate(yanit)


def test_oneri_istegi_ayni_soru_iki_kez_isaretlenemez():
    istek = _ornek(s.OneriIstegi)
    istek["isaretler"].append({"soru_id": "soru-1", "sonuc": "bos"})
    with pytest.raises(ValidationError):
        s.OneriIstegi.model_validate(istek)


def test_cozum_fotografi_ucu_kalkti():
    assert not hasattr(s, "CozumIsaretleriYaniti")
    assert not hasattr(s, "AlgilananIsaret")
    assert not hasattr(s, "Kutu")


def test_oneri_karari_red_yaniti():
    veri = _ornek(s.OneriKarariYaniti) | {"durum": "reddedildi"}
    assert s.OneriKarariYaniti.model_validate(veri).durum == "reddedildi"
    with pytest.raises(ValidationError):
        s.OneriKarariYaniti.model_validate(veri | {"durum": "bekliyor"})


# --- Sayfa ve parcalar (bolum 4) ----------------------------------------------


def _sonuc() -> dict[str, Any]:
    return _ornek(s.KagitSonucuYaniti)


def test_sayfalar_null_olabilir_ama_alan_zorunlu():
    veri = _sonuc() | {"sayfalar": None}
    assert s.KagitSonucuYaniti.model_validate(veri).sayfalar is None
    del veri["sayfalar"]
    with pytest.raises(ValidationError):
        s.KagitSonucuYaniti.model_validate(veri)


def test_parca_turu_ayrimi():
    veri = _sonuc()
    parcalar = veri["sayfalar"][0]["parcalar"]
    nesne = s.KagitSonucuYaniti.model_validate(veri)
    turler = [type(parca) for parca in nesne.sayfalar[0].parcalar]
    assert turler == [s.KoruParcasi, s.SoruParcasi, s.KoruParcasi, s.KoruParcasi]

    koru_soru_idli = json.loads(json.dumps(veri))
    koru_soru_idli["sayfalar"][0]["parcalar"][0]["soru_id"] = "soru-1"
    with pytest.raises(ValidationError):
        s.KagitSonucuYaniti.model_validate(koru_soru_idli)

    soru_idsiz = json.loads(json.dumps(veri))
    del soru_idsiz["sayfalar"][0]["parcalar"][1]["soru_id"]
    with pytest.raises(ValidationError):
        s.KagitSonucuYaniti.model_validate(soru_idsiz)

    puntosuz = json.loads(json.dumps(veri))
    del puntosuz["sayfalar"][0]["parcalar"][1]["ozgun_punto"]
    with pytest.raises(ValidationError):
        s.KagitSonucuYaniti.model_validate(puntosuz)

    bilinmeyen_tur = json.loads(json.dumps(veri))
    bilinmeyen_tur["sayfalar"][0]["parcalar"][0]["tur"] = "resim"
    with pytest.raises(ValidationError):
        s.KagitSonucuYaniti.model_validate(bilinmeyen_tur)
    assert parcalar[1]["tur"] == "soru"


@pytest.mark.parametrize(
    ("alan", "deger"),
    [("x_mm", -1), ("genislik_mm", 0), ("yukseklik_mm", -5), ("sabit", "evet"), ("kutu", "bos")],
)
def test_parca_gecersiz_olcu_reddedilir(alan: str, deger: Any):
    veri = _sonuc()
    veri["sayfalar"][0]["parcalar"][0][alan] = deger
    with pytest.raises(ValidationError):
        s.KagitSonucuYaniti.model_validate(veri)


def test_ayni_sayfada_parca_kimligi_tekrar_edemez():
    veri = _sonuc()
    veri["sayfalar"][0]["parcalar"][2]["id"] = "p1"
    with pytest.raises(ValidationError):
        s.KagitSonucuYaniti.model_validate(veri)


def test_ozgun_silinme_null_olabilir_saat_dilimsiz_olamaz():
    veri = _sonuc()
    veri["kagit"]["ozgun_silinme"] = None
    assert s.KagitSonucuYaniti.model_validate(veri).kagit.ozgun_silinme is None
    veri["kagit"]["ozgun_silinme"] = "2026-12-20T10:05:00"
    with pytest.raises(ValidationError):
        s.KagitSonucuYaniti.model_validate(veri)


def test_atlanan_soruda_islem_ve_cevap_bos():
    veri = _sonuc()
    veri["sorular"][0]["atla"] = True
    with pytest.raises(ValidationError):
        s.KagitSonucuYaniti.model_validate(veri)
    veri["sorular"][0] |= {"asil_islem": None, "asil_cevap": None}
    assert s.KagitSonucuYaniti.model_validate(veri).sorular[0].atla is True


# --- Metin onayi (bolum 10) ---------------------------------------------------


def test_soru_onayinda_id_zorunlu_ve_siklar_gonderilemez():
    veri = _ornek(s.SoruOnayIstegi)
    yeni = json.loads(json.dumps(veri))
    yeni["sorular"][0]["id"] = None
    with pytest.raises(ValidationError):
        s.SoruOnayIstegi.model_validate(yeni)
    sikli = json.loads(json.dumps(veri))
    sikli["sorular"][0]["siklar"] = None
    with pytest.raises(ValidationError):
        s.SoruOnayIstegi.model_validate(sikli)
    atlasiz = json.loads(json.dumps(veri))
    del atlasiz["sorular"][0]["atla"]
    with pytest.raises(ValidationError):
        s.SoruOnayIstegi.model_validate(atlasiz)


def test_soru_onayinda_ayni_id_iki_kez_gelemez():
    veri = _ornek(s.SoruOnayIstegi)
    veri["sorular"][1]["id"] = veri["sorular"][0]["id"]
    with pytest.raises(ValidationError):
        s.SoruOnayIstegi.model_validate(veri)


# --- Baski (bolum 11) -----------------------------------------------------------


def test_baskida_cumleler_yalnizca_degisen_soruda_dolu():
    veri = _ornek(s.BaskiYaniti)
    degismeyen_dolu = json.loads(json.dumps(veri))
    degismeyen_dolu["sorular"][1]["cumleler"] = ["Aşağıdaki şekilde kaç üçgen vardır?"]
    with pytest.raises(ValidationError):
        s.BaskiYaniti.model_validate(degismeyen_dolu)
    degisen_bos = json.loads(json.dumps(veri))
    degisen_bos["sorular"][0]["cumleler"] = None
    with pytest.raises(ValidationError):
        s.BaskiYaniti.model_validate(degisen_bos)


def test_baskida_siklar_alani_yok():
    veri = _ornek(s.BaskiYaniti)
    veri["sorular"][0]["siklar"] = None
    with pytest.raises(ValidationError):
        s.BaskiYaniti.model_validate(veri)


# --- Hata kodlari (bolum 7) ------------------------------------------------------


def test_hata_kodlari_belgedeki_tabloyla_ayni():
    metin = BELGE.read_text(encoding="utf-8")
    bolum = metin[metin.index("## 7.") : metin.index("## 8.")]
    belgedeki: dict[int, tuple[str, ...]] = {}
    for satir in bolum.splitlines():
        hucreler = [h.strip() for h in satir.strip().strip("|").split("|")]
        if len(hucreler) != 3 or not re.match(r"^\d{3}", hucreler[0]):
            continue
        kodlar = tuple(re.findall(r"`([A-Z_]+)`", hucreler[2]))
        durumlar = [int(d) for d in re.findall(r"\d{3}", hucreler[0])]
        if len(durumlar) == len(kodlar):
            for durum, kod in zip(durumlar, kodlar):
                belgedeki[durum] = (kod,)
        else:
            assert len(durumlar) == 1, satir
            belgedeki[durumlar[0]] = kodlar
    assert belgedeki == s.BELGEDEKI_HATA_KODLARI
    assert "KOSE_BULUNAMADI" not in {k for v in belgedeki.values() for k in v}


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
