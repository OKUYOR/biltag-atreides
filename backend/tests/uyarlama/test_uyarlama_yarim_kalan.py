"""Arka uç kapanınca yarım kalan uyarlama (issue #37).

İş bellekte izlenir; süreç yeniden başlayınca kâğıt `uyarlaniyor` durumunda kalır ama
onu bitirecek kimse yoktur.
"""

from __future__ import annotations

import pytest

from app.modeller import Kagit
from app.uyarlama import hat
from test_uyarlama_api import (  # noqa: F401  (fixture)
    API,
    ASIL,
    _db,
    _hata_kodu,
    _kagit,
    _ogrenci,
    _sonuc,
    _uyarla,
    model,
    ogretmen,
    sahte,
)


@pytest.fixture
def yarim(uygulama, ogretmen):
    """İş sürerken kapanmış süreç: durum veritabanında, ilerleme bellekte yok."""
    kagit_id, _ = _kagit(uygulama, ogretmen, [(ASIL, None, False)], durum="uyarlaniyor")
    return kagit_id


def _durum(uygulama, kagit_id: str) -> str:
    with _db(uygulama) as db:
        return db.get(Kagit, kagit_id).durum


def test_sonuc_sorulunca_yarim_kalan_kagit_hazira_doner(istemci, uygulama, yarim, sahte):
    sonuc = _sonuc(istemci, yarim)

    assert (sonuc["kagit"]["durum"], sonuc["ilerleme"]) == ("hazir", None)
    assert _durum(uygulama, yarim) == "hazir"
    assert sahte.istekler == []  # toparlama modele bir şey göndermez


def test_yarim_kalan_kagit_yeniden_uyarlanabilir(istemci, uygulama, ogretmen, yarim, sahte):
    ogr = _ogrenci(uygulama, ogretmen)

    yanit = _uyarla(istemci, yarim, [ogr])

    assert yanit.status_code == 202, yanit.text
    sonuc = _sonuc(istemci, yarim)
    assert sonuc["kagit"]["durum"] == "hazir"
    assert [u["ogrenci_id"] for u in sonuc["uyarlanmis_kagitlar"]] == [ogr]


def test_surecte_calisan_isin_kagidina_dokunulmaz(istemci, uygulama, ogretmen, yarim, sahte):
    hat._ilerleme_baslat(yarim, 2)
    try:
        sonuc = _sonuc(istemci, yarim)
        yanit = _uyarla(istemci, yarim, [_ogrenci(uygulama, ogretmen)])

        assert sonuc["kagit"]["durum"] == "uyarlaniyor"
        assert sonuc["ilerleme"] == {"tamamlanan": 0, "toplam": 2}
        assert (yanit.status_code, _hata_kodu(yanit)) == (409, "UYARLANIYOR")
    finally:
        hat._ilerleme_bitir(yarim)
