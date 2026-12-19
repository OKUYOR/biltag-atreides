from __future__ import annotations

import importlib

import pytest
from fastapi.testclient import TestClient

from app.ayarlar import Ayarlar
from app.main import uygulama_olustur


@pytest.fixture(autouse=True)
def _hiz_sinirini_sifirla():
    """Hız sınırı bellekte tutulur; her test temiz başlasın."""

    def sifirla() -> None:
        try:
            guvenlik = importlib.import_module("app.guvenlik")
        except ModuleNotFoundError:
            return
        sifirlayici = getattr(guvenlik, "hiz_siniri_sifirla", None)
        if callable(sifirlayici):
            sifirlayici()

    sifirla()
    yield
    sifirla()


@pytest.fixture
def ayarlar(tmp_path) -> Ayarlar:
    return Ayarlar(VERI_KLASORU=str(tmp_path))


@pytest.fixture
def uygulama(ayarlar):
    uygulama = uygulama_olustur(ayarlar)
    yield uygulama
    uygulama.state.motor.dispose()


@pytest.fixture
def istemci(uygulama):
    with TestClient(uygulama) as istemci:
        yield istemci
