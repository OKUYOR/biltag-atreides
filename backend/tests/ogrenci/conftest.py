"""Öğrenci testlerinin ortak fikstürleri.

Şifreleme anahtarı her test oturumunda rastgele üretilir; koda yazılmaz.
"""

from __future__ import annotations

import secrets

import pytest
from fastapi.testclient import TestClient

from app.ayarlar import Ayarlar

OGRENCILER = "/api/v1/ogrenciler"


def kayit_ol(istemci, eposta: str) -> None:
    yanit = istemci.post(
        "/api/v1/hesap/kayit",
        json={"ad": "Örnek Öğretmen", "eposta": eposta, "parola": secrets.token_urlsafe(16)},
    )
    assert yanit.status_code == 201, yanit.text


def hata(yanit, durum: int, kod: str) -> dict:
    assert yanit.status_code == durum, yanit.text
    govde = yanit.json()
    assert set(govde) == {"hata"} and govde["hata"]["kod"] == kod
    assert govde["hata"]["mesaj"]
    return govde["hata"]


@pytest.fixture
def ayarlar(tmp_path) -> Ayarlar:
    return Ayarlar(VERI_KLASORU=str(tmp_path), BEP_SIFRE_ANAHTARI=secrets.token_urlsafe(32))


@pytest.fixture
def ogretmen_istemci(istemci):
    kayit_ol(istemci, "ogretmen-a@ornek.test")
    return istemci


@pytest.fixture
def baska_istemci(uygulama):
    """Aynı uygulamada ikinci öğretmen; çerezleri ayrı tutulur."""
    with TestClient(uygulama) as istemci:
        kayit_ol(istemci, "ogretmen-b@ornek.test")
        yield istemci


@pytest.fixture
def ogrenci(ogretmen_istemci) -> dict:
    yanit = ogretmen_istemci.post(OGRENCILER, json={"ad": "Öğrenci A", "sinif": 3})
    assert yanit.status_code == 201, yanit.text
    return yanit.json()
