from __future__ import annotations

import hashlib
import logging
import sys
import textwrap
import uuid
from pathlib import Path

import pytest
from fastapi import APIRouter, Depends, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

import app.main as ana_modul
import app.routers as router_paketi
from app.ayarlar import Ayarlar, ayarlari_oku
from app.db import db_oturumu
from app.main import uygulama_olustur
from app.semalar import ApiHatasi


def _hata_bicimi(yanit, durum: int, kod: str) -> None:
    assert yanit.status_code == durum
    govde = yanit.json()
    assert set(govde) == {"hata"}
    assert set(govde["hata"]) == {"kod", "mesaj"}
    assert govde["hata"]["kod"] == kod
    assert isinstance(govde["hata"]["mesaj"], str) and govde["hata"]["mesaj"]


def test_healthz_200(istemci):
    yanit = istemci.get("/healthz")
    assert yanit.status_code == 200
    assert yanit.json() == {"durum": "ok"}


def test_bilinmeyen_yol_404_ortak_bicimde(istemci):
    _hata_bicimi(istemci.get("/api/v1/olmayan-yol"), 404, "BULUNAMADI")
    _hata_bicimi(istemci.get("/bambaska"), 404, "BULUNAMADI")


def test_yanlis_yontem_405_ortak_bicimde(istemci):
    _hata_bicimi(istemci.post("/healthz"), 405, "YONTEM_GECERSIZ")


def test_uygulama_durumu_kurulur(uygulama):
    assert uygulama.state.motor is not None
    oturum = uygulama.state.oturum_fabrikasi()
    try:
        assert oturum.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
    finally:
        oturum.close()


class _OrnekGovde(BaseModel):
    ad: str
    sinif: int


def _gecici_router() -> APIRouter:
    router = APIRouter(prefix="/gecici")

    @router.post("/ogrenci")
    def ogrenci(govde: _OrnekGovde) -> dict:
        return {"ad": govde.ad}

    @router.get("/api-hatasi")
    def api_hatasi() -> dict:
        raise ApiHatasi(409, "UYARLANIYOR", "Uyarlama sürüyor.")

    @router.get("/silindi")
    def silindi() -> dict:
        raise HTTPException(status_code=410)

    @router.get("/beklenmeyen")
    def beklenmeyen() -> dict:
        raise RuntimeError("gizli-ayrinti-parola123")

    @router.get("/db")
    def db_ucu(db: Session = Depends(db_oturumu)) -> dict:
        return {"tablo": db.execute(text("SELECT COUNT(*) FROM ogretmenler")).scalar_one()}

    return router


@pytest.fixture
def gecici_istemci(uygulama):
    uygulama.include_router(_gecici_router(), prefix="/api/v1")
    with TestClient(uygulama, raise_server_exceptions=False) as istemci:
        yield istemci


def test_dogrulama_hatasi_422_ortak_bicimde(gecici_istemci):
    yanit = gecici_istemci.post("/api/v1/gecici/ogrenci", json={"ad": "Öğrenci A", "sinif": "GIZLI_DEGER_42"})
    _hata_bicimi(yanit, 422, "GECERSIZ_ALAN")
    assert "sinif" in yanit.json()["hata"]["mesaj"]
    # Gönderilen değer yanıta geri yansıtılmaz.
    assert "GIZLI_DEGER_42" not in yanit.text


def test_eksik_govde_422_ortak_bicimde(gecici_istemci):
    _hata_bicimi(gecici_istemci.post("/api/v1/gecici/ogrenci"), 422, "GECERSIZ_ALAN")


def test_api_hatasi_ortak_bicimde(gecici_istemci):
    yanit = gecici_istemci.get("/api/v1/gecici/api-hatasi")
    _hata_bicimi(yanit, 409, "UYARLANIYOR")
    assert yanit.json()["hata"]["mesaj"] == "Uyarlama sürüyor."


def test_http_410_ozgun_silindi_koduyla_doner(gecici_istemci):
    # docs/11 bölüm 7: özgün dosya silindiyse 410 OZGUN_SILINDI.
    yanit = gecici_istemci.get("/api/v1/gecici/silindi")
    _hata_bicimi(yanit, 410, "OZGUN_SILINDI")


def test_http_hata_kodlari_belgeyle_uyumlu():
    beklenen = {
        401: "GIRIS_GEREKLI",
        404: "BULUNAMADI",
        410: "OZGUN_SILINDI",
        413: "DOSYA_BUYUK",
        415: "DOSYA_TURU",
        422: "GECERSIZ_ALAN",
        429: "COK_SIK",
    }
    for durum, kod in beklenen.items():
        assert ana_modul._HTTP_HATALARI[durum][0] == kod, durum


def test_ozgun_saat_varsayilani_24(monkeypatch):
    monkeypatch.delenv("OZGUN_SAAT", raising=False)
    assert ayarlari_oku().OZGUN_SAAT == 24
    monkeypatch.setenv("OZGUN_SAAT", "")
    assert ayarlari_oku().OZGUN_SAAT == 24
    assert Ayarlar().OZGUN_SAAT == 24
    assert Ayarlar().ozgun_suresi.total_seconds() == 24 * 3600


@pytest.mark.parametrize("deger", ["1", "12", "24", " 6 "])
def test_ozgun_saat_ortamdan_okunur(monkeypatch, deger):
    monkeypatch.setenv("OZGUN_SAAT", deger)
    assert ayarlari_oku().OZGUN_SAAT == int(deger)


@pytest.mark.parametrize("deger", ["0", "-1", "25", "48", "on iki", "1.5"])
def test_ozgun_saat_1_24_disi_hata_verir(monkeypatch, deger):
    monkeypatch.setenv("OZGUN_SAAT", deger)
    with pytest.raises(ValueError, match="OZGUN_SAAT"):
        ayarlari_oku()


@pytest.mark.parametrize("deger", [0, 25, True])
def test_ozgun_saat_dogrudan_verilince_de_denetlenir(deger):
    with pytest.raises(ValueError, match="OZGUN_SAAT"):
        Ayarlar(OZGUN_SAAT=deger)


def test_beklenmeyen_hata_500_ayrinti_sizdirmaz(gecici_istemci):
    yanit = gecici_istemci.get("/api/v1/gecici/beklenmeyen")
    _hata_bicimi(yanit, 500, "SUNUCU_HATASI")
    assert "gizli-ayrinti" not in yanit.text
    assert "RuntimeError" not in yanit.text


def test_db_oturumu_bagimliligi(gecici_istemci):
    yanit = gecici_istemci.get("/api/v1/gecici/db")
    assert yanit.status_code == 200
    assert yanit.json() == {"tablo": 0}


def test_routers_klasorundeki_router_main_degismeden_eklenir(tmp_path, monkeypatch, ayarlar):
    main_yolu = Path(ana_modul.__file__)
    main_ozeti_once = hashlib.sha256(main_yolu.read_bytes()).hexdigest()

    modul_adi = f"ornek_{uuid.uuid4().hex[:8]}"
    router_klasoru = tmp_path / "ek_routerlar"
    router_klasoru.mkdir()
    (router_klasoru / f"{modul_adi}.py").write_text(
        textwrap.dedent(
            """
            from fastapi import APIRouter

            router = APIRouter(prefix="/ornek")


            @router.get("/selam")
            def selam() -> dict:
                return {"selam": "merhaba"}
            """
        ),
        encoding="utf-8",
    )
    # router tanımlamayan modül sessizce atlanır.
    (router_klasoru / "yardimci_modul.py").write_text("DEGER = 1\n", encoding="utf-8")

    tam_ad = f"{router_paketi.__name__}.{modul_adi}"
    monkeypatch.setattr(router_paketi, "__path__", [*router_paketi.__path__, str(router_klasoru)])
    try:
        uygulama = uygulama_olustur(ayarlar)
        try:
            with TestClient(uygulama) as istemci:
                yanit = istemci.get("/api/v1/ornek/selam")
                assert yanit.status_code == 200
                assert yanit.json() == {"selam": "merhaba"}
                # Önek yalnızca /api/v1 altında çalışır.
                assert istemci.get("/ornek/selam").status_code == 404
        finally:
            uygulama.state.motor.dispose()
    finally:
        for ad in (modul_adi, "yardimci_modul"):
            sys.modules.pop(f"{router_paketi.__name__}.{ad}", None)
            if hasattr(router_paketi, ad):
                delattr(router_paketi, ad)

    assert hashlib.sha256(main_yolu.read_bytes()).hexdigest() == main_ozeti_once
    assert tam_ad not in sys.modules


def test_bozuk_json_422_sade_mesaj(gecici_istemci):
    yanit = gecici_istemci.post(
        "/api/v1/gecici/ogrenci",
        content=b'{"ad": bozuk',
        headers={"content-type": "application/json"},
    )
    _hata_bicimi(yanit, 422, "GECERSIZ_ALAN")
    # JSON çözümleyicisinin karakter konumu alan adı gibi gösterilmez.
    assert not any(c.isdigit() for c in yanit.json()["hata"]["mesaj"])


def test_beklenmeyen_hata_yeniden_firlatilmaz_ve_loga_ayrinti_dusmez(uygulama, caplog):
    # Hata sunucuya yeniden fırlatılırsa uvicorn tam traceback'i (hata metniyle
    # birlikte) loglar; hata metni parola veya öğrenci adı taşıyabilir.
    uygulama.include_router(_gecici_router(), prefix="/api/v1")
    caplog.set_level(logging.DEBUG)
    with TestClient(uygulama, raise_server_exceptions=True) as istemci:
        yanit = istemci.get("/api/v1/gecici/beklenmeyen")
    _hata_bicimi(yanit, 500, "SUNUCU_HATASI")
    assert "gizli-ayrinti" not in caplog.text
    assert "gizli-ayrinti" not in "".join(str(k.args) for k in caplog.records)
