"""Word testlerinin ortak fikstürleri."""

from __future__ import annotations

import secrets

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.modeller import Kagit, Ogrenci, Soru, UyarlanmisKagit, UyarlanmisSoru

KAGITLAR = "/api/v1/kagitlar"
OGRENCILER = "/api/v1/ogrenciler"
OGRENCI_ADI = "Zeynep Gizliad"
"""Uydurma ad; hiçbir çıktı dosyasında bulunmamalı."""
CUMLELER = {
    1: ["Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"],
    2: ["Kitaplıkta 36 kitap var.", "9 kitap daha geldi.", "Kaç kitap oldu?"],
    3: ["Sınıfta 12 kız var.", "14 erkek var.", "Kaç öğrenci var?"],
    4: ["Elif'in 25 kalemi vardı.", "8 kalemi kayboldu.", "Kaç kalemi kaldı?"],
}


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


def yukle(istemci, icerik: bytes, ad: str = "odev.docx", baslik: str = "Matematik Etkinliği"):
    return istemci.post(
        KAGITLAR,
        files={"dosya": (ad, icerik, "application/octet-stream")},
        data={"baslik": baslik, "sinif": "3"},
    )


@pytest.fixture
def ogretmen_istemci(istemci):
    kayit_ol(istemci, "ogretmen-a@ornek.test")
    return istemci


@pytest.fixture
def baska_istemci(uygulama):
    with TestClient(uygulama) as istemci:
        kayit_ol(istemci, "ogretmen-b@ornek.test")
        yield istemci


@pytest.fixture
def ogrenci(ogretmen_istemci) -> dict:
    yanit = ogretmen_istemci.post(OGRENCILER, json={"ad": OGRENCI_ADI, "sinif": 3})
    assert yanit.status_code == 201, yanit.text
    ayar = yanit.json()["ayarlar"]
    guncel = ogretmen_istemci.put(
        f"{OGRENCILER}/{yanit.json()['id']}/ayarlar",
        json={"max_kelime": 10, "yazi_tipi": "verdana", "punto": 16, "renkli_hece": False, "opendyslexic": False},
    )
    assert guncel.status_code == 200 and ayar["punto"] == 14
    return guncel.json()


def uyarlanmis_olustur(
    uygulama, kagit_id: str, ogrenci: dict, *, durum: str = "onaylandi", isaret_no: int = 1
) -> str:
    """#7 henüz yokken uyarlanmış kâğıdı doğrudan tablolara yazar (cümleler "\\n" ile birleşik)."""
    with uygulama.state.oturum_fabrikasi() as db:
        kagit = db.get(Kagit, kagit_id)
        uk = UyarlanmisKagit(
            kagit_id=kagit_id, ogrenci_id=ogrenci["id"], isaret_no=isaret_no, ayarlar=ogrenci["ayarlar"], durum=durum
        )
        db.add(uk)
        for soru in db.scalars(select(Soru).where(Soru.kagit_id == kagit.id).order_by(Soru.sira)):
            uk.sorular.append(
                UyarlanmisSoru(soru=soru, metin="\n".join(CUMLELER.get(soru.sira, ["Yeni metin."])), durum="gecti")
            )
        db.commit()
        return uk.id


def kagit_kaydi(uygulama, kagit_id: str) -> Kagit:
    with uygulama.state.oturum_fabrikasi() as db:
        return db.get(Kagit, kagit_id)


def ogrenci_kaydi(uygulama, ogrenci_id: str) -> Ogrenci:
    with uygulama.state.oturum_fabrikasi() as db:
        return db.get(Ogrenci, ogrenci_id)
