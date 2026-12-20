"""Uyarlama hattı: uyarla → işlem çıkar → denetle → en çok 2 yeniden üretim.

Bütün testler sahte sağlayıcıyla, internetsiz çalışır.
"""

from __future__ import annotations

import json

import pytest

from app.llm import LlmGecersizYanit, LlmIstegi, LlmUlasilamadi, LlmZamanAsimi, SahteSaglayici
from app.uyarlama import islem_cikar, soru_uyarla, uyarla
from app.uyarlama.soru import puan_ayir

ASIL = "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?"
ASIL_ISLEM = "48 - 15"
DOGRU = ["Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"]
ALDI = ["Ali'nin 48 cevizi var.", "15 cevizi kardeşinden aldı.", "Kaç cevizi oldu?"]
ALDI_GEREKCE = "İşlem değişti: asıl soruda 48 - 15 = 33, yeni hâlinde 48 + 15 = 63."


def _cumleler(cumleler: list[str]) -> str:
    return json.dumps({"cumleler": cumleler}, ensure_ascii=False)


def _islem(islem: str, hedef: str = "kalan ceviz sayısı", cozulebilir: bool = True) -> str:
    return json.dumps(
        {"islem": islem, "soru_hedefi": hedef, "cozulebilir": cozulebilir}, ensure_ascii=False
    )


def _uyarlamalar(sahte: SahteSaglayici) -> list[LlmIstegi]:
    return [i for i in sahte.istekler if i.amac == "uyarlama"]


def _islemler(sahte: SahteSaglayici) -> list[LlmIstegi]:
    return [i for i in sahte.istekler if i.amac == "islem_cikarma"]


def _giden_metin(istek: LlmIstegi) -> str:
    return "\n".join(filter(None, (istek.sistem, istek.kullanici, istek.duzeltme)))


# --- uyarla ----------------------------------------------------------------


def test_uyarla_gecerli_yaniti_cumle_listesine_cevirir():
    sahte = SahteSaglayici([_cumleler(DOGRU)])

    assert uyarla(sahte, ASIL, None, 10) == DOGRU
    assert [i.amac for i in sahte.istekler] == ["uyarlama"]


def test_uyarla_kod_blogu_icindeki_jsonu_da_okur():
    sahte = SahteSaglayici(["```json\n" + _cumleler(DOGRU) + "\n```"])
    assert uyarla(sahte, ASIL, None, 10) == DOGRU


@pytest.mark.parametrize(
    "yanit",
    [
        "Ali'nin 48 cevizi var.",  # JSON değil
        '{"cumleler": ["Ali\'nin 48 cevizi var."',  # yarım JSON
        '{"cumleler": []}',  # boş liste
        '{"cumleler": "Ali\'nin 48 cevizi var."}',  # liste değil
        json.dumps({"cumleler": DOGRU, "cevap": "33"}, ensure_ascii=False),  # cevap istenmez
    ],
)
def test_uyarla_bozuk_veya_fazla_alanli_yaniti_reddeder(yanit):
    with pytest.raises(LlmGecersizYanit):
        uyarla(SahteSaglayici([yanit]), ASIL, None, 10)


# --- islem_cikar -----------------------------------------------------------


def test_islem_cikar_gecerli_yaniti_okur():
    sonuc = islem_cikar(SahteSaglayici([_islem("48 - 15")]), ASIL)

    assert (sonuc.islem, sonuc.soru_hedefi, sonuc.cozulebilir) == (
        "48 - 15",
        "kalan ceviz sayısı",
        True,
    )
    assert sonuc.ifade == "48 - 15"


def test_cozulemeyen_metnin_ifadesi_yoktur():
    sonuc = islem_cikar(SahteSaglayici([_islem("", "bilinmiyor", False)]), ASIL)
    assert sonuc.cozulebilir is False
    assert sonuc.ifade is None


@pytest.mark.parametrize(
    "yanit",
    [
        "48 - 15",
        '{"islem": "48 - 15", "soru_hedefi": "kalan", "cozulebilir": "evet"}',
        '{"islem": "48 - 15", "soru_hedefi": "kalan", "cozulebilir": true, "cevap": "33"}',
    ],
)
def test_islem_cikar_bozuk_yaniti_reddeder(yanit):
    with pytest.raises(LlmGecersizYanit):
        islem_cikar(SahteSaglayici([yanit]), ASIL)


# --- soru_uyarla: geçen soru -----------------------------------------------


def test_ilk_denemede_gecen_soru():
    sahte = SahteSaglayici([_cumleler(DOGRU), _islem("48 - 15")])

    sonuc = soru_uyarla(sahte, ASIL, None, 10, ASIL_ISLEM)

    assert sonuc["durum"] == "gecti"
    assert sonuc["deneme"] == 1
    assert sonuc["cumleler"] == DOGRU
    assert sonuc["islem"] == "48 - 15"
    assert sonuc["cevap"] == "33"
    assert sonuc["gerekce"] is None
    assert sonuc["hatalar"] == []
    assert all(kontrol["gecti"] for kontrol in sonuc["denetim"].values())
    assert len(sahte.istekler) == 2


def test_siklar_istege_gider_ve_sik_denetimi_gecer():
    siklar = ["A) 23", "B) 33", "C) 63"]
    sahte = SahteSaglayici([_cumleler(DOGRU), _islem("48 - 15")])

    sonuc = soru_uyarla(sahte, ASIL, siklar, 10, ASIL_ISLEM)

    assert json.loads(_uyarlamalar(sahte)[0].kullanici)["siklar"] == siklar
    assert sonuc["denetim"]["siklar"]["gecti"] is True
    assert sonuc["durum"] == "gecti"


# --- soru_uyarla: yeniden üretim ve durdurma -------------------------------


def test_aldi_uyarlamasi_iki_yeniden_uretimden_sonra_gerekceyle_durur():
    # docs/11-ornek-json.md bölüm 5: sayı kontrolü geçer, işlem ve cevap kontrolü yakalar.
    sahte = SahteSaglayici([_cumleler(ALDI), _islem("48 + 15", "olan ceviz sayısı")] * 3)

    sonuc = soru_uyarla(sahte, ASIL, None, 10, ASIL_ISLEM)

    assert sonuc["durum"] == "durduruldu"
    assert sonuc["deneme"] == 3
    assert sonuc["gerekce"] == ALDI_GEREKCE
    assert sonuc["cumleler"] == ALDI
    assert sonuc["cevap"] == "63"
    assert sonuc["denetim"]["sayilar"]["gecti"] is True
    assert sonuc["denetim"]["islem"]["gecti"] is False
    assert sonuc["denetim"]["cevap"]["gecti"] is False
    assert len(sahte.istekler) == 6


def test_yeniden_uretim_istegi_onceki_denemenin_gerekcesini_tasir():
    sahte = SahteSaglayici([_cumleler(ALDI), _islem("48 + 15")] * 3)

    soru_uyarla(sahte, ASIL, None, 10, ASIL_ISLEM)

    uyarlamalar = _uyarlamalar(sahte)
    assert uyarlamalar[0].duzeltme is None
    assert ALDI_GEREKCE in uyarlamalar[1].duzeltme
    assert ALDI_GEREKCE in uyarlamalar[2].duzeltme


def test_ikinci_denemede_duzelen_soru_gecer():
    sahte = SahteSaglayici(
        [_cumleler(ALDI), _islem("48 + 15"), _cumleler(DOGRU), _islem("48 - 15")]
    )

    sonuc = soru_uyarla(sahte, ASIL, None, 10, ASIL_ISLEM)

    assert (sonuc["durum"], sonuc["deneme"], sonuc["cumleler"]) == ("gecti", 2, DOGRU)
    assert sonuc["gerekce"] is None


def test_bozuk_json_bir_deneme_sayilir():
    sahte = SahteSaglayici(["bu json değil", _cumleler(DOGRU), _islem("48 - 15")])

    sonuc = soru_uyarla(sahte, ASIL, None, 10, ASIL_ISLEM)

    assert (sonuc["durum"], sonuc["deneme"]) == ("gecti", 2)
    assert len(sonuc["hatalar"]) == 1


def test_zaman_asimi_bir_deneme_sayilir():
    sahte = SahteSaglayici([LlmZamanAsimi("zaman aşımı"), _cumleler(DOGRU), _islem("48 - 15")])

    sonuc = soru_uyarla(sahte, ASIL, None, 10, ASIL_ISLEM)

    assert (sonuc["durum"], sonuc["deneme"]) == ("gecti", 2)
    assert len(sonuc["hatalar"]) == 1


def test_yeni_metnin_islemi_cikarilamazsa_deneme_tekrarlanir():
    sahte = SahteSaglayici(
        [_cumleler(DOGRU), LlmZamanAsimi("zaman aşımı"), _cumleler(DOGRU), _islem("48 - 15")]
    )

    sonuc = soru_uyarla(sahte, ASIL, None, 10, ASIL_ISLEM)

    assert (sonuc["durum"], sonuc["deneme"]) == ("gecti", 2)
    assert len(sonuc["hatalar"]) == 1


def test_uc_denemede_de_yanit_gelmezse_uretilemedi_gerekcesiyle_durur():
    sahte = SahteSaglayici([LlmZamanAsimi("zaman aşımı"), "json değil", LlmZamanAsimi("zaman aşımı")])

    sonuc = soru_uyarla(sahte, ASIL, None, 10, ASIL_ISLEM)

    assert sonuc["durum"] == "durduruldu"
    assert sonuc["deneme"] == 3
    assert sonuc["gerekce"].startswith("Üretilemedi")
    assert sonuc["cumleler"] is None
    assert sonuc["denetim"] is None
    assert len(sonuc["hatalar"]) == 3
    assert len(sahte.istekler) == 3


def test_api_ulasilamazsa_hata_yukari_cikar_deneme_sayilmaz():
    sahte = SahteSaglayici([LlmUlasilamadi("LLM API'ye ulaşılamadı.")])
    with pytest.raises(LlmUlasilamadi):
        soru_uyarla(sahte, ASIL, None, 10, ASIL_ISLEM)


def test_asil_islem_yoksa_bosuna_yeniden_uretilmez():
    sahte = SahteSaglayici([_cumleler(DOGRU), _islem("48 - 15")])

    sonuc = soru_uyarla(sahte, ASIL, None, 10, None)

    assert sonuc["durum"] == "durduruldu"
    assert sonuc["deneme"] == 1
    assert sonuc["gerekce"].startswith("Denetlenemedi")
    assert len(sahte.istekler) == 2


# --- soru_uyarla: cümle uzunluğu (FR-34) ------------------------------------

# İlk cümle 7 kelime: 6 kelimelik sınırı aşar, sayı ve işlem aynı kalır.
UZUN = ["Ali'nin elinde tam 48 tane cevizi vardı.", "15 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"]


def test_uzun_cumle_yeniden_uretilir():
    sahte = SahteSaglayici(
        [_cumleler(UZUN), _islem("48 - 15"), _cumleler(DOGRU), _islem("48 - 15")]
    )

    sonuc = soru_uyarla(sahte, ASIL, None, 6, ASIL_ISLEM)

    assert (sonuc["durum"], sonuc["deneme"], sonuc["cumleler"]) == ("gecti", 2, DOGRU)
    assert "Cümle uzun" in _uyarlamalar(sahte)[1].duzeltme


def test_uzunluk_duzelmezse_soru_durmaz_uyari_gerekcesi_kalir():
    sahte = SahteSaglayici([_cumleler(UZUN), _islem("48 - 15")] * 3)

    sonuc = soru_uyarla(sahte, ASIL, None, 6, ASIL_ISLEM)

    assert sonuc["durum"] == "gecti"
    assert sonuc["deneme"] == 3
    assert sonuc["denetim"]["cumle_uzunlugu"]["gecti"] is False
    assert sonuc["gerekce"].startswith("Cümle uzun")


def test_yalnizca_uzun_olan_deneme_sonradan_duran_denemeye_tercih_edilir():
    sahte = SahteSaglayici(
        [_cumleler(UZUN), _islem("48 - 15")] + [_cumleler(ALDI), _islem("48 + 15")] * 2
    )

    sonuc = soru_uyarla(sahte, ASIL, None, 6, ASIL_ISLEM)

    assert sonuc["durum"] == "gecti"
    assert sonuc["cumleler"] == UZUN
    assert sonuc["deneme"] == 3


# --- Gizlilik ve ayrı çağrı kuralı -----------------------------------------


def test_asil_ve_yeni_metin_hicbir_istekte_birlikte_gitmez():
    sahte = SahteSaglayici([_cumleler(ALDI), _islem("48 + 15")] * 3)

    soru_uyarla(sahte, ASIL, None, 10, ASIL_ISLEM)

    yeni_metin = " ".join(ALDI)
    for istek in _islemler(sahte):
        assert json.loads(istek.kullanici)["metin"] == yeni_metin
        assert ASIL not in _giden_metin(istek)
    for istek in _uyarlamalar(sahte):
        assert all(cumle not in _giden_metin(istek) for cumle in ALDI[1:])


def test_ogrenci_adi_sinifi_ve_bep_metni_hicbir_istekte_yoktur():
    # docs/09-test-stratejisi.md: sağlayıcıya giden gövdede öğrenci bilgisi aranır, bulunmamalı.
    ogrenci = {
        "ad": "Deniz Örnekoğlu",
        "sinif": 3,
        "bep": "Uydurma BEP notu: okumada zorlanıyor.",
        "max_kelime": 10,
    }
    sahte = SahteSaglayici([_cumleler(ALDI), _islem("48 + 15")] * 3)

    soru_uyarla(sahte, ASIL, None, ogrenci["max_kelime"], ASIL_ISLEM)

    assert len(sahte.istekler) == 6
    for istek in sahte.istekler:
        giden = _giden_metin(istek)
        assert ogrenci["ad"] not in giden
        assert "Örnekoğlu" not in giden
        assert ogrenci["bep"] not in giden
        assert "sinif" not in giden


# --- cevabı görsele bağlı soru (#58) -------------------------------------------

GRAFIKLI = "Aşağıdaki grafiğe göre en çok satılan ay ile en az satılan ay arasındaki fark kaçtır?"
GRAFIKLI_DOGRU = ["Grafiğe bak.", "En çok ve en az satılan ayı bul.", "Aradaki fark kaç?"]
GRAFIKSIZ = ["En çok ve en az satılan ayı bul.", "Aradaki fark kaç?"]


def test_gorsele_bagli_soruda_islem_cagrisi_gitmez_ve_soru_gecer():
    sahte = SahteSaglayici([_cumleler(GRAFIKLI_DOGRU)])

    sonuc = soru_uyarla(sahte, GRAFIKLI, None, 10, None, hesaplanamaz=True)

    assert sonuc["durum"] == "gecti"
    assert sonuc["denetim"]["cevap"]["hesaplanmadi"] is True
    assert (sonuc["islem"], sonuc["cevap"]) == (None, None)
    assert _islemler(sahte) == []


def test_gorsel_gondermesi_silinince_gerekceyle_yeniden_uretilir():
    sahte = SahteSaglayici([_cumleler(GRAFIKSIZ), _cumleler(GRAFIKLI_DOGRU)])

    sonuc = soru_uyarla(sahte, GRAFIKLI, None, 10, None, hesaplanamaz=True)

    assert (sonuc["durum"], sonuc["deneme"]) == ("gecti", 2)
    ikinci = _uyarlamalar(sahte)[1]
    assert 'Asıl metinde "grafik" geçiyor, yenisinde yok.' in _giden_metin(ikinci)
    assert _islemler(sahte) == []


def test_gorsel_gondermesi_hep_silinirse_soru_durur():
    sahte = SahteSaglayici([_cumleler(GRAFIKSIZ)] * 3)

    sonuc = soru_uyarla(sahte, GRAFIKLI, None, 10, None, hesaplanamaz=True)

    assert (sonuc["durum"], sonuc["deneme"]) == ("durduruldu", 3)
    assert sonuc["gerekce"] == 'Asıl metinde "grafik" geçiyor, yenisinde yok.'


# --- puan yazisi (#69) ------------------------------------------------------


def test_puan_modele_gitmez_ve_sona_geri_eklenir():
    sahte = SahteSaglayici([_cumleler(DOGRU), _islem(ASIL_ISLEM)])

    sonuc = soru_uyarla(sahte, f"{ASIL} 10 puan", None, 10, ASIL_ISLEM)

    assert sonuc["durum"] == "gecti"
    assert sonuc["cumleler"] == [*DOGRU, "10 puan"]
    assert all("10 puan" not in _giden_metin(i) for i in sahte.istekler)


@pytest.mark.parametrize(
    ("metin", "govde", "puan"),
    [
        ("Kaç kaldı? 10 puan", "Kaç kaldı?", "10 puan"),
        ("İsimlendiriniz. (5 Puan)", "İsimlendiriniz.", "5 Puan"),
        ("Toplamı bulunuz (5 puan).", "Toplamı bulunuz", "5 puan"),
        ("Ali sınavda 80 puan", "Ali sınavda 80 puan", None),
        ("10 puan", "10 puan", None),
    ],
)
def test_puan_yalniz_soru_sonundaysa_ayrilir(metin, govde, puan):
    assert puan_ayir(metin) == (govde, puan)
