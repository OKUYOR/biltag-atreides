"""Girdi testlerinin ortak fikstürleri."""

from __future__ import annotations

import pytest


def kayit_ol(istemci, eposta: str = "ogretmen@ornek.test") -> None:
    yanit = istemci.post(
        "/api/v1/hesap/kayit",
        json={"ad": "Örnek Öğretmen", "eposta": eposta, "parola": "Gizli-Parola-7391"},
    )
    assert yanit.status_code == 201, yanit.text


@pytest.fixture
def ogretmen_istemci(istemci):
    kayit_ol(istemci)
    return istemci
