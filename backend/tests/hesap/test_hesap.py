from __future__ import annotations

import hashlib
import logging
from datetime import timedelta

import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient
from sqlalchemy import select

from app import guvenlik
from app.modeller import Ogretmen, Oturum, simdi_utc

KAYIT = "/api/v1/hesap/kayit"
GIRIS = "/api/v1/hesap/giris"
BEN = "/api/v1/hesap/ben"
CIKIS = "/api/v1/hesap/cikis"

PAROLA = "Gizli-Parola-7391"
ORNEK = {"ad": "Örnek Öğretmen", "eposta": "ogretmen@ornek.test", "parola": PAROLA}


def _hata(yanit, durum: int, kod: str) -> None:
    assert yanit.status_code == durum, yanit.text
    govde = yanit.json()
    assert set(govde) == {"hata"}
    assert govde["hata"]["kod"] == kod
    assert isinstance(govde["hata"]["mesaj"], str) and govde["hata"]["mesaj"]


def _set_cookie(yanit) -> str:
    basliklar = [b for b in yanit.headers.get_list("set-cookie") if b.startswith(f"{guvenlik.CEREZ_ADI}=")]
    assert len(basliklar) == 1
    return basliklar[0]


def _db(uygulama):
    return uygulama.state.oturum_fabrikasi()


def _kayit(istemci, **ek):
    return istemci.post(KAYIT, json={**ORNEK, **ek})


# --- Kayıt ----------------------------------------------------------------------


def test_kayit_201_ve_guvenli_cerez(istemci):
    yanit = _kayit(istemci)
    assert yanit.status_code == 201, yanit.text
    govde = yanit.json()
    assert set(govde) == {"id", "ad", "eposta"}
    assert govde["ad"] == "Örnek Öğretmen"
    assert govde["eposta"] == "ogretmen@ornek.test"

    cerez = _set_cookie(yanit)
    nitelikler = [p.strip().lower() for p in cerez.split(";")]
    assert "httponly" in nitelikler
    assert "samesite=lax" in nitelikler
    assert "path=/" in nitelikler
    assert f"max-age={12 * 3600}" in nitelikler
    # Yarışmada HTTP kullanıldığı için Secure yok (docs/06).
    assert "secure" not in nitelikler

    # Kayıt oturumu açar.
    assert istemci.get(BEN).json() == govde


def test_kayit_eposta_strip_lower_saklanir(istemci, uygulama):
    yanit = _kayit(istemci, eposta="  OgretMen@Ornek.TEST ")
    assert yanit.status_code == 201
    assert yanit.json()["eposta"] == "ogretmen@ornek.test"
    with _db(uygulama) as db:
        assert db.scalars(select(Ogretmen.eposta)).all() == ["ogretmen@ornek.test"]


def test_parola_duz_saklanmaz_argon2id(istemci, uygulama):
    assert _kayit(istemci).status_code == 201
    with _db(uygulama) as db:
        ogretmen = db.scalars(select(Ogretmen)).one()
        assert ogretmen.parola_ozeti != PAROLA
        assert PAROLA not in ogretmen.parola_ozeti
        assert ogretmen.parola_ozeti.startswith("$argon2id$")


def test_jeton_yalnizca_sha256_ozeti_saklanir(istemci, uygulama):
    yanit = _kayit(istemci)
    jeton = istemci.cookies.get(guvenlik.CEREZ_ADI)
    assert jeton and len(jeton) >= 40
    with _db(uygulama) as db:
        oturum = db.scalars(select(Oturum)).one()
        assert oturum.jeton_ozeti == hashlib.sha256(jeton.encode()).hexdigest()
        assert oturum.jeton_ozeti != jeton
        # Düz jeton hiçbir oturum satırında yok.
        assert db.scalars(select(Oturum).where(Oturum.jeton_ozeti == jeton)).first() is None
        # Süre 12 saat.
        sure = oturum.bitis - oturum.olusturma
        assert timedelta(hours=11, minutes=59) <= sure <= timedelta(hours=12, minutes=1)
    assert yanit.status_code == 201


def test_ayni_eposta_ile_tekrar_kayit_409(istemci):
    assert _kayit(istemci).status_code == 201
    _hata(_kayit(istemci, eposta=" OGRETMEN@ornek.test"), 409, "EPOSTA_KAYITLI")


def test_kayit_gecersiz_alan_422(istemci):
    _hata(_kayit(istemci, parola="kisa"), 422, "GECERSIZ_ALAN")
    _hata(_kayit(istemci, eposta="eposta-degil"), 422, "GECERSIZ_ALAN")


# --- Giriş ----------------------------------------------------------------------


def test_giris_basarili_200_ve_cerez(istemci):
    kayit_govdesi = _kayit(istemci).json()
    istemci.cookies.clear()

    yanit = istemci.post(GIRIS, json={"eposta": " Ogretmen@Ornek.Test ", "parola": PAROLA})
    assert yanit.status_code == 200, yanit.text
    assert yanit.json() == kayit_govdesi
    nitelikler = [p.strip().lower() for p in _set_cookie(yanit).split(";")]
    assert "httponly" in nitelikler and "samesite=lax" in nitelikler
    assert istemci.get(BEN).json() == kayit_govdesi


def test_yanlis_parola_ve_olmayan_eposta_ayni_401(istemci):
    _kayit(istemci)
    istemci.cookies.clear()

    yanlis_parola = istemci.post(GIRIS, json={"eposta": ORNEK["eposta"], "parola": "yanlis-parola-1"})
    olmayan = istemci.post(GIRIS, json={"eposta": "yok@ornek.test", "parola": PAROLA})
    _hata(yanlis_parola, 401, "GIRIS_HATALI")
    _hata(olmayan, 401, "GIRIS_HATALI")
    # Hesabın varlığı belli edilmez.
    assert yanlis_parola.json() == olmayan.json()
    assert "set-cookie" not in yanlis_parola.headers
    _hata(istemci.get(BEN), 401, "GIRIS_GEREKLI")


# --- Ben / oturum ---------------------------------------------------------------


def test_girissiz_ben_401(istemci):
    _hata(istemci.get(BEN), 401, "GIRIS_GEREKLI")


def test_uydurma_jeton_401(istemci):
    _kayit(istemci)
    istemci.cookies.set(guvenlik.CEREZ_ADI, "uydurma-jeton")
    _hata(istemci.get(BEN), 401, "GIRIS_GEREKLI")


def test_suresi_dolmus_oturum_401(istemci, uygulama):
    assert _kayit(istemci).status_code == 201
    with _db(uygulama) as db:
        oturum = db.scalars(select(Oturum)).one()
        oturum.bitis = simdi_utc() - timedelta(seconds=1)
        db.commit()
    _hata(istemci.get(BEN), 401, "GIRIS_GEREKLI")
    # Süresi dolan oturum satırı da silinir.
    with _db(uygulama) as db:
        assert db.scalars(select(Oturum)).all() == []


# --- Çıkış ----------------------------------------------------------------------


def test_cikis_204_satir_silinir_ve_sonra_401(istemci, uygulama):
    assert _kayit(istemci).status_code == 201
    assert istemci.get(BEN).status_code == 200

    yanit = istemci.post(CIKIS)
    assert yanit.status_code == 204
    assert yanit.content == b""
    cerez = _set_cookie(yanit).lower()
    assert "max-age=0" in cerez

    with _db(uygulama) as db:
        assert db.scalars(select(Oturum)).all() == []
    _hata(istemci.get(BEN), 401, "GIRIS_GEREKLI")


def test_cikis_eski_jetonu_gecersiz_kilar(istemci):
    _kayit(istemci)
    jeton = istemci.cookies.get(guvenlik.CEREZ_ADI)
    assert istemci.post(CIKIS).status_code == 204
    # Çerez istemcide kalmış olsa bile oturum sunucuda yok.
    istemci.cookies.set(guvenlik.CEREZ_ADI, jeton)
    _hata(istemci.get(BEN), 401, "GIRIS_GEREKLI")


def test_girissiz_cikis_204(istemci):
    assert istemci.post(CIKIS).status_code == 204


# --- Hız sınırı -----------------------------------------------------------------


def test_giris_cok_deneme_429(istemci):
    govde = {"eposta": "yok@ornek.test", "parola": "yanlis-parola-1"}
    for _ in range(guvenlik.HIZ_SINIRI_DENEME):
        _hata(istemci.post(GIRIS, json=govde), 401, "GIRIS_HATALI")
    _hata(istemci.post(GIRIS, json=govde), 429, "COK_SIK")
    # Kayıt ayrı sayılır.
    assert _kayit(istemci).status_code == 201


def test_kayit_cok_deneme_429(istemci):
    for i in range(guvenlik.HIZ_SINIRI_DENEME):
        assert _kayit(istemci, eposta=f"ogretmen{i}@ornek.test").status_code == 201
    _hata(_kayit(istemci, eposta="fazla@ornek.test"), 429, "COK_SIK")


def test_hiz_siniri_pencere_kayar():
    saat = [1000.0]
    sinir = guvenlik._HizSiniri(2, 60.0, saat=lambda: saat[0])
    assert sinir.izin_var_mi("1.2.3.4", "giris")
    assert sinir.izin_var_mi("1.2.3.4", "giris")
    assert not sinir.izin_var_mi("1.2.3.4", "giris")
    # Başka IP ve başka uç etkilenmez.
    assert sinir.izin_var_mi("5.6.7.8", "giris")
    assert sinir.izin_var_mi("1.2.3.4", "kayit")
    saat[0] += 61
    assert sinir.izin_var_mi("1.2.3.4", "giris")
    sinir.sifirla()
    assert sinir._kayitlar == {}


# --- aktif_ogretmen bağımlılığı -------------------------------------------------


@pytest.fixture
def korumali_istemci(uygulama):
    router = APIRouter(prefix="/korumali")

    @router.get("/kim")
    def kim(ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen)) -> dict:
        return {"ogretmen_id": ogretmen.id}

    uygulama.include_router(router, prefix="/api/v1")
    with TestClient(uygulama) as istemci:
        yield istemci


def test_aktif_ogretmen_girissiz_401_girisli_200(korumali_istemci):
    _hata(korumali_istemci.get("/api/v1/korumali/kim"), 401, "GIRIS_GEREKLI")
    ogretmen_id = _kayit(korumali_istemci).json()["id"]
    yanit = korumali_istemci.get("/api/v1/korumali/kim")
    assert yanit.status_code == 200
    assert yanit.json() == {"ogretmen_id": ogretmen_id}


# --- Loglar ---------------------------------------------------------------------


def test_loglarda_parola_ve_jeton_gecmez(istemci, caplog):
    caplog.set_level(logging.DEBUG)
    _kayit(istemci)
    jeton = istemci.cookies.get(guvenlik.CEREZ_ADI)
    istemci.cookies.clear()
    istemci.post(GIRIS, json={"eposta": ORNEK["eposta"], "parola": PAROLA})
    istemci.post(GIRIS, json={"eposta": ORNEK["eposta"], "parola": "baska-gizli-parola-55"})
    istemci.post(KAYIT, json={**ORNEK, "eposta": "bozuk", "parola": "kisa-gizli"})
    istemci.post(CIKIS)

    kayitlar = caplog.text + "".join(str(k.args) for k in caplog.records)
    for gizli in (PAROLA, "baska-gizli-parola-55", "kisa-gizli", jeton, hashlib.sha256(jeton.encode()).hexdigest()):
        assert gizli not in kayitlar
