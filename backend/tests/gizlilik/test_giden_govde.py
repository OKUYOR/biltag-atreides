"""Sağlayıcıya giden bütün istekler: yalnızca onaylı soru metni ve sayısal ayar (FR-60, NFR-01)."""

from __future__ import annotations

import json

import httpx
import pytest
from sqlalchemy import select

from app.modeller import Soru

from .conftest import (
    ATLANAN,
    BEP_ISARETI,
    BILINEN_METINLER,
    OGRENCI_ADI,
    OGRENCI_SINIFI,
    OGRENCI_SOYADI,
    SORU_1,
    SORU_2,
)
from .tarayici import ADRES, DUZELTME_BASI, IMZALAR, istek_sorunlari, yasakli_bul


def _onayli_sorular(uygulama) -> set[str]:
    with uygulama.state.oturum_fabrikasi() as db:
        return {s.asil_metin for s in db.scalars(select(Soru)) if not s.atla}


def _istek(govde: dict, **ek) -> httpx.Request:
    return httpx.Request("POST", ADRES, json=govde, headers={"Authorization": "Bearer ornek-anahtar", **ek.pop("basliklar", {})}, **ek)


def _govde(gorev: dict, *, sistem: str | None = None, ek_mesaj: str | None = None) -> dict:
    from app.uyarlama.istem import ISLEM_SISTEMI, UYARLAMA_SISTEMI

    sistem = sistem or (UYARLAMA_SISTEMI if gorev["gorev"] == "uyarlama" else ISLEM_SISTEMI)
    mesajlar = [{"role": "system", "content": sistem}, {"role": "user", "content": json.dumps(gorev, ensure_ascii=False)}]
    if ek_mesaj:
        mesajlar.append({"role": "user", "content": ek_mesaj})
    return {"model": "sahte-model", "messages": mesajlar, "temperature": 0.3, "response_format": {"type": "json_object"}}


UYARLAMA = {"gorev": "uyarlama", "soru_metni": SORU_1, "siklar": None, "ayarlar": {"max_kelime": 8}}
ONAYLI = {SORU_1, SORU_2}


# --- Gerçek akış ---------------------------------------------------------------------------


def test_akis_butun_yollari_calistirdi(akis, trafik):
    """Tarama boş bir akışı taramasın: uyarlama, işlem çıkarma, düzeltme notu ve elle düzeltme gitti."""
    gorevler = trafik.kullanici_gorevleri()
    uyarlama = [g["soru_metni"] for g in gorevler if g["gorev"] == "uyarlama"]
    assert uyarlama.count(SORU_1) >= 3  # Word (bozuk + yeniden deneme) ve PDF
    assert SORU_2 in uyarlama
    assert sum(g["gorev"] == "islem_cikarma" for g in gorevler) >= 6
    assert any(len(g["messages"]) == 3 for g in trafik.govdeler())  # düzeltme notu
    assert len(trafik.istekler) >= 12


def test_giden_butun_istekler_beyaz_listeye_uyar(akis, trafik, uygulama):
    onayli = _onayli_sorular(uygulama)
    assert ATLANAN not in onayli and SORU_1 in onayli
    sorunlar = {
        i: istek_sorunlari(istek, onayli, BILINEN_METINLER) for i, istek in enumerate(trafik.istekler)
    }
    assert {i: s for i, s in sorunlar.items() if s} == {}


def test_degistirme_denen_soru_hicbir_istekte_yok(akis, trafik):
    assert all(ATLANAN not in ham for ham in trafik.ham())
    assert all("üçgen" not in ham for ham in trafik.ham())


def test_ogrenci_adi_sinifi_ve_bep_hicbir_istekte_yok(akis, trafik):
    for ham in trafik.ham():
        assert yasakli_bul(ham) == []
        assert OGRENCI_ADI.lower() not in ham.lower() and OGRENCI_SOYADI.lower() not in ham.lower()
        assert BEP_ISARETI.lower() not in ham.lower()
    # Sınıf için: "Sınıf: 6" başlık satırı (kâğıttan okunan) ve alan adları dışarı çıkmaz.
    for gorev in trafik.kullanici_gorevleri():
        assert not ({"sinif", "ogrenci", "ad", "ogrenci_id"} & set(gorev))
        assert "ayarlar" not in gorev or set(gorev["ayarlar"]) == {"max_kelime"}
    assert all(f"sınıf: {OGRENCI_SINIFI}" not in ham.lower() for ham in trafik.ham())


def test_dosya_veya_goruntu_gitmez(akis, trafik):
    for istek in trafik.istekler:
        assert len(istek.content) < 5000  # kısa metin; sayfa görüntüsü veya dosya bu boyuta sığmaz
        for ad, imza in IMZALAR.items():
            assert imza not in istek.content, ad


# --- Olumlu kontroller: tarayıcı gerçekten yakalıyor mu ------------------------------------------


def test_kontrol_sizdirilmis_ad_yakalanir():
    govde = _govde({**UYARLAMA, "soru_metni": f"{OGRENCI_ADI} {OGRENCI_SOYADI} 48 cevizi verdi."})
    sorunlar = istek_sorunlari(_istek(govde), ONAYLI, BILINEN_METINLER)
    assert any("yasaklı değer" in s for s in sorunlar)
    assert any("onayladığı" in s for s in sorunlar)


def test_kontrol_fazladan_ogrenci_alani_yakalanir():
    govde = _govde({**UYARLAMA, "ogrenci": {"ad": "x", "sinif": 6}})
    assert any("uyarlama alanları" in s for s in istek_sorunlari(_istek(govde), ONAYLI, BILINEN_METINLER))


def test_kontrol_fazladan_ayar_yakalanir():
    govde = _govde({**UYARLAMA, "ayarlar": {"max_kelime": 8, "sinif": 6}})
    assert any("yalnızca max_kelime" in s for s in istek_sorunlari(_istek(govde), ONAYLI, BILINEN_METINLER))


def test_kontrol_onaylanmamis_soru_yakalanir():
    govde = _govde({**UYARLAMA, "soru_metni": ATLANAN})
    assert any("onayladığı" in s for s in istek_sorunlari(_istek(govde), ONAYLI, BILINEN_METINLER))


def test_kontrol_dosya_imzasi_ve_base64_yakalanir():
    png = _govde(UYARLAMA, ek_mesaj=DUZELTME_BASI + " \x89PNG\r\n")
    assert any("PNG" in s for s in istek_sorunlari(_istek(png), ONAYLI, BILINEN_METINLER))
    b64 = _govde(UYARLAMA, ek_mesaj=DUZELTME_BASI + " " + "QUJD" * 40)
    assert any("base64" in s for s in istek_sorunlari(_istek(b64), ONAYLI, BILINEN_METINLER))


def test_kontrol_fazladan_baslik_ve_sorgu_yakalanir():
    baslikli = _istek(_govde(UYARLAMA), basliklar={"X-Ogrenci": "Yaren"})
    assert any("başlık" in s for s in istek_sorunlari(baslikli, ONAYLI, BILINEN_METINLER))
    sorgulu = httpx.Request("POST", ADRES + "?ogrenci=1", json=_govde(UYARLAMA))
    assert any("sorgu" in s for s in istek_sorunlari(sorgulu, ONAYLI, BILINEN_METINLER))


def test_kontrol_temiz_istek_gecer():
    assert istek_sorunlari(_istek(_govde(UYARLAMA)), ONAYLI, BILINEN_METINLER) == []
    islem = _govde({"gorev": "islem_cikarma", "metin": SORU_1})
    assert istek_sorunlari(_istek(islem), ONAYLI, BILINEN_METINLER) == []


@pytest.mark.parametrize("ek_mesaj", [None, DUZELTME_BASI + " sayı değişti."])
def test_kontrol_duzeltme_notu_yalnizca_bilinen_bicimde(ek_mesaj):
    assert istek_sorunlari(_istek(_govde(UYARLAMA, ek_mesaj=ek_mesaj)), ONAYLI, BILINEN_METINLER) == []
    serbest = _govde(UYARLAMA, ek_mesaj="Bu öğrenci disleksili.")
    assert any("düzeltme notu değil" in s for s in istek_sorunlari(_istek(serbest), ONAYLI, BILINEN_METINLER))
