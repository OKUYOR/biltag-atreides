"""BEP belgesi: yükle, indir, sil; diskte şifreli durur; sahiplik ve silme (bölüm 9)."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.ayarlar import Ayarlar
from app.main import uygulama_olustur
from app.modeller import BepBelgesi
from app.ogrenci import bep
from app.semalar import BepYaniti, OgrenciYaniti

from .conftest import OGRENCILER, hata, kayit_ol

# Uydurma belge; içinde düz okunabilir olması gereken bir işaret metni var.
ISARET = b"UYDURMA-BEP-ISARET-7f3a"
PDF = b"%PDF-1.4\n% uydurma belge\n" + ISARET + b"\n%%EOF\n"


def _docx() -> bytes:
    akis = io.BytesIO()
    with zipfile.ZipFile(akis, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", "<w:document>" + ISARET.decode() + "</w:document>")
    return akis.getvalue()


def _yukle(istemci, ogrenci_id: str, icerik: bytes = PDF, ad: str = "bep-ornek.pdf"):
    return istemci.post(
        f"{OGRENCILER}/{ogrenci_id}/bep",
        files={"dosya": (ad, icerik, "application/octet-stream")},
    )


def _bep_dosyalari(ayarlar: Ayarlar) -> list[Path]:
    klasor = ayarlar.veri_klasoru / bep.BEP_KLASORU
    return sorted(klasor.iterdir()) if klasor.exists() else []


def test_yukle_201_ve_ogrencide_gorunur(ogretmen_istemci, ogrenci):
    yanit = _yukle(ogretmen_istemci, ogrenci["id"])
    assert yanit.status_code == 201, yanit.text
    govde = BepYaniti.model_validate(yanit.json())
    assert govde.dosya_adi == "bep-ornek.pdf" and govde.boyut == len(PDF)

    detay = OgrenciYaniti.model_validate(ogretmen_istemci.get(f"{OGRENCILER}/{ogrenci['id']}").json())
    assert detay.bep == govde
    liste = ogretmen_istemci.get(OGRENCILER).json()["ogrenciler"]
    assert liste[0]["bep"] == yanit.json()


@pytest.mark.parametrize(
    ("icerik", "ad", "tur"),
    [
        (PDF, "bep-ornek.pdf", "application/pdf"),
        (_docx(), "bep-ornek.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    ],
)
def test_diskte_sifreli_indirince_ayni(ogretmen_istemci, ogrenci, ayarlar, icerik, ad, tur):
    assert _yukle(ogretmen_istemci, ogrenci["id"], icerik, ad).status_code == 201

    dosyalar = _bep_dosyalari(ayarlar)
    assert len(dosyalar) == 1
    diskteki = dosyalar[0].read_bytes()
    assert ISARET not in diskteki
    assert icerik not in diskteki
    assert not diskteki.startswith((b"%PDF", b"PK"))

    indirilen = ogretmen_istemci.get(f"{OGRENCILER}/{ogrenci['id']}/bep")
    assert indirilen.status_code == 200
    assert indirilen.content == icerik
    assert indirilen.headers["content-type"] == tur
    assert "attachment" in indirilen.headers["content-disposition"]
    assert indirilen.headers["cache-control"] == "private, no-store"


def test_veritabaninda_yalnizca_ust_bilgi(ogretmen_istemci, ogrenci, uygulama):
    _yukle(ogretmen_istemci, ogrenci["id"])
    with uygulama.state.oturum_fabrikasi() as db:
        belge = db.query(BepBelgesi).one()
        assert belge.sifreli_yol.startswith("bep/") and ".." not in belge.sifreli_yol
        assert ISARET.decode() not in belge.sifreli_yol + belge.dosya_adi


def test_baska_anahtarla_acilmaz(ogretmen_istemci, ogrenci, ayarlar, tmp_path):
    _yukle(ogretmen_istemci, ogrenci["id"])
    diger = uygulama_olustur(Ayarlar(VERI_KLASORU=str(tmp_path), BEP_SIFRE_ANAHTARI="baska-bir-anahtar"))
    try:
        with diger.state.oturum_fabrikasi() as db:
            yol = db.query(BepBelgesi).one().sifreli_yol
        with pytest.raises(Exception) as hata_bilgisi:
            bep.coz_ve_oku(diger.state.ayarlar, yol)
        assert getattr(hata_bilgisi.value, "kod", None) == "BEP_ACILAMADI"
    finally:
        diger.state.motor.dispose()


@pytest.mark.parametrize(
    ("icerik", "ad", "durum", "kod"),
    [
        (PDF, "bep.txt", 415, "DOSYA_TURU"),
        (PDF, "bep.doc", 415, "DOSYA_TURU"),
        (b"duz metin", "bep.pdf", 415, "DOSYA_TURU"),
        (PDF, "bep.docx", 415, "DOSYA_TURU"),
        (b"", "bep.pdf", 422, "OKUNAMADI"),
        (b"%PDF-" + b"0" * bep.EN_FAZLA_BAYT, "bep.pdf", 413, "DOSYA_BUYUK"),
    ],
)
def test_gecersiz_dosya_reddedilir(ogretmen_istemci, ogrenci, ayarlar, icerik, ad, durum, kod):
    hata(_yukle(ogretmen_istemci, ogrenci["id"], icerik, ad), durum, kod)
    assert _bep_dosyalari(ayarlar) == []
    assert ogretmen_istemci.get(f"{OGRENCILER}/{ogrenci['id']}").json()["bep"] is None


def test_anahtar_yoksa_acik_hatayla_reddedilir(tmp_path):
    ayarlar = Ayarlar(VERI_KLASORU=str(tmp_path), BEP_SIFRE_ANAHTARI="")
    uygulama = uygulama_olustur(ayarlar)
    try:
        with TestClient(uygulama) as istemci:
            kayit_ol(istemci, "ogretmen-a@ornek.test")
            ogrenci = istemci.post(OGRENCILER, json={"ad": "Öğrenci A", "sinif": 3}).json()
            ayrinti = hata(_yukle(istemci, ogrenci["id"]), 503, "SIFRELEME_KAPALI")
            assert "BEP_SIFRE_ANAHTARI" in ayrinti["mesaj"]
            assert _bep_dosyalari(ayarlar) == []
            assert istemci.get(f"{OGRENCILER}/{ogrenci['id']}").json()["bep"] is None
    finally:
        uygulama.state.motor.dispose()


def test_yeniden_yukleme_eskisinin_yerine_gecer(ogretmen_istemci, ogrenci, ayarlar):
    _yukle(ogretmen_istemci, ogrenci["id"])
    ilk = _bep_dosyalari(ayarlar)
    yeni = _docx()
    yanit = _yukle(ogretmen_istemci, ogrenci["id"], yeni, "yeni.docx")
    assert yanit.status_code == 201 and yanit.json()["dosya_adi"] == "yeni.docx"

    sonraki = _bep_dosyalari(ayarlar)
    assert len(sonraki) == 1 and sonraki != ilk
    assert ogretmen_istemci.get(f"{OGRENCILER}/{ogrenci['id']}/bep").content == yeni


def test_dosya_adindan_klasor_atilir(ogretmen_istemci, ogrenci):
    yanit = _yukle(ogretmen_istemci, ogrenci["id"], ad="../../gizli/bep-ornek.pdf")
    assert yanit.json()["dosya_adi"] == "bep-ornek.pdf"


def test_sil_204_ve_dosya_gider(ogretmen_istemci, ogrenci, ayarlar):
    _yukle(ogretmen_istemci, ogrenci["id"])
    yanit = ogretmen_istemci.delete(f"{OGRENCILER}/{ogrenci['id']}/bep")
    assert yanit.status_code == 204 and yanit.content == b""
    assert _bep_dosyalari(ayarlar) == []
    assert ogretmen_istemci.get(f"{OGRENCILER}/{ogrenci['id']}").json()["bep"] is None
    hata(ogretmen_istemci.get(f"{OGRENCILER}/{ogrenci['id']}/bep"), 404, "BULUNAMADI")
    hata(ogretmen_istemci.delete(f"{OGRENCILER}/{ogrenci['id']}/bep"), 404, "BULUNAMADI")


def test_ogrenci_silinince_dosya_da_gider(ogretmen_istemci, ogrenci, ayarlar, uygulama):
    _yukle(ogretmen_istemci, ogrenci["id"])
    assert len(_bep_dosyalari(ayarlar)) == 1
    assert ogretmen_istemci.delete(f"{OGRENCILER}/{ogrenci['id']}").status_code == 204
    assert _bep_dosyalari(ayarlar) == []
    with uygulama.state.oturum_fabrikasi() as db:
        assert db.query(BepBelgesi).count() == 0


def test_baska_ogretmenin_belgesi_404(ogretmen_istemci, ogrenci, baska_istemci, ayarlar):
    _yukle(ogretmen_istemci, ogrenci["id"])
    yol = f"{OGRENCILER}/{ogrenci['id']}/bep"
    hata(baska_istemci.get(yol), 404, "BULUNAMADI")
    hata(baska_istemci.delete(yol), 404, "BULUNAMADI")
    hata(_yukle(baska_istemci, ogrenci["id"], _docx(), "baska.docx"), 404, "BULUNAMADI")
    # Belge yerinde ve değişmedi.
    assert len(_bep_dosyalari(ayarlar)) == 1
    assert ogretmen_istemci.get(yol).content == PDF


def test_giris_yoksa_401(istemci):
    hata(istemci.get(f"{OGRENCILER}/x/bep"), 401, "GIRIS_GEREKLI")
