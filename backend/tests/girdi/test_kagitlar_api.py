"""Kagit girisi uclari ve ozgun dosya saklama (PDF metin katmaniyla; OCR gerekmez)."""

from __future__ import annotations

import io
from datetime import timedelta
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select

from app.girdi import okuyucu, saklama
from app.main import uygulama_olustur
from app.modeller import Kagit, Ogrenci, Soru, UyarlanmisKagit, UyarlanmisSoru, simdi_utc
from app.semalar import KagitListesiYaniti, KagitOlusturmaYaniti

from .conftest import kayit_ol
from .ornek_kagit import CEVIZ_SORUSU, SayfaTasarimi, Yazi, ceviz_pdf, iki_sutunlu_sayfa, metinli_pdf, png_bayt

KAGITLAR = "/api/v1/kagitlar"


def _hata(yanit, durum: int, kod: str) -> dict:
    assert yanit.status_code == durum, yanit.text
    govde = yanit.json()
    assert set(govde) == {"hata"} and govde["hata"]["kod"] == kod
    assert govde["hata"]["mesaj"]
    return govde["hata"]


def _yukle(istemci, icerik: bytes | None = None, ad: str = "kagit.pdf", baslik: str = "Çıkarma Problemleri", sinif="3"):
    if icerik is None:
        icerik = ceviz_pdf()
    return istemci.post(
        KAGITLAR,
        files={"dosya": (ad, icerik, "application/octet-stream")},
        data={"baslik": baslik, "sinif": sinif},
    )


def _db(uygulama):
    return uygulama.state.oturum_fabrikasi()


@pytest.fixture
def ceviz_kagidi(ogretmen_istemci) -> dict:
    yanit = _yukle(ogretmen_istemci)
    assert yanit.status_code == 201, yanit.text
    return yanit.json()


# --- POST /kagitlar ---------------------------------------------------------------------


def test_yukleme_201_ve_bicim(ogretmen_istemci, ceviz_kagidi, ayarlar):
    govde = KagitOlusturmaYaniti.model_validate(ceviz_kagidi)
    kagit = govde.kagit
    assert (kagit.baslik, kagit.sinif, kagit.ders, kagit.kaynak, kagit.durum) == (
        "Çıkarma Problemleri", 3, "matematik", "pdf", "metin_onayi",
    )
    kalan = kagit.ozgun_silinme - simdi_utc()
    assert timedelta(hours=23, minutes=55) < kalan <= timedelta(hours=24)

    assert [(s.sira, s.etiket, s.asil_metin, s.siklar, s.atla, s.elle_kontrol) for s in govde.sorular] == [
        (1, "1.", CEVIZ_SORUSU.removeprefix("1. "), None, False, False)
    ]
    assert govde.sayfalar is not None and len(govde.sayfalar) == 1
    sayfa = govde.sayfalar[0]
    assert sayfa.gorsel == f"/api/v1/kagitlar/{kagit.id}/sayfalar/1"
    assert sayfa.genislik_mm == pytest.approx(210, abs=0.5) and sayfa.yukseklik_mm == pytest.approx(297, abs=0.5)
    sorular = [p for p in sayfa.parcalar if p.tur == "soru"]
    assert len(sorular) == 1 and sorular[0].soru_id == govde.sorular[0].id

    # Ozgun dosya ve sayfa goruntusu veri klasorunde.
    klasor = Path(ayarlar.VERI_KLASORU) / "ozgun" / kagit.id
    assert (klasor / "ozgun.pdf").read_bytes().startswith(b"%PDF-")
    assert (klasor / "sayfa-1.png").is_file()


def test_iki_sutunlu_kagitta_bolunen_soru_ayni_soru_id(ogretmen_istemci):
    yanit = _yukle(ogretmen_istemci, metinli_pdf([iki_sutunlu_sayfa()]))
    assert yanit.status_code == 201, yanit.text
    govde = yanit.json()
    soru2 = next(s for s in govde["sorular"] if s["etiket"] == "2.")
    parcalar = [p for p in govde["sayfalar"][0]["parcalar"] if p["tur"] == "soru"]
    assert [p["soru_id"] for p in parcalar].count(soru2["id"]) == 2
    kimlikler = [p["id"] for p in govde["sayfalar"][0]["parcalar"]]
    assert len(set(kimlikler)) == len(kimlikler)


def test_kesirli_soru_elle_kontrol_ve_atla_ile_baslar_ama_kaydedilmez(ogretmen_istemci, uygulama):
    pdf = metinli_pdf([SayfaTasarimi(yazilar=[Yazi(20, 40, "1. 3/4 ile 1/4'ün toplamı kaçtır?", 12)])])
    yanit = _yukle(ogretmen_istemci, pdf)
    assert yanit.status_code == 201, yanit.text
    soru = yanit.json()["sorular"][0]
    assert soru["elle_kontrol"] is True and soru["atla"] is True
    with _db(uygulama) as db:
        assert db.get(Soru, soru["id"]).atla is True
        assert not hasattr(Soru, "elle_kontrol")


def test_eski_word_bicimi_415(ogretmen_istemci):
    """.docx artık kabul edilir (#15, tests/word); .doc gibi eski biçimler 415 döner."""
    hata = _hata(_yukle(ogretmen_istemci, b"PK\x03\x04word", ad="odev.doc"), 415, "DOSYA_TURU")
    assert "PDF olarak kaydedip yükleyin" in hata["mesaj"]


@pytest.mark.parametrize(("ad", "icerik"), [("resim.gif", b"GIF89a...."), ("sahte.pdf", b"\x89PNG\r\n\x1a\n....")])
def test_yanlis_tur_veya_imza_415(ogretmen_istemci, ad, icerik):
    _hata(_yukle(ogretmen_istemci, icerik, ad=ad), 415, "DOSYA_TURU")


def test_buyuk_dosya_413(ogretmen_istemci, monkeypatch):
    monkeypatch.setattr(okuyucu, "EN_FAZLA_BAYT", 1000)
    _hata(_yukle(ogretmen_istemci, b"%PDF-1.7\n" + b"0" * 2000), 413, "DOSYA_BUYUK")


def test_soru_yoksa_422_soru_bulunamadi(ogretmen_istemci, ayarlar):
    pdf = metinli_pdf([SayfaTasarimi(yazilar=[Yazi(20, 40, "Aşağıdaki işlemleri yapınız", 12)])])
    _hata(_yukle(ogretmen_istemci, pdf), 422, "SORU_BULUNAMADI")
    # Hicbir dosya birakilmaz.
    klasor = Path(ayarlar.VERI_KLASORU) / "ozgun"
    assert not klasor.exists() or not any(klasor.iterdir())


def test_okunamayan_fotograf_422(ogretmen_istemci):
    karanlik = png_bayt(np.full((1600, 1200), 15, np.uint8))
    hata = _hata(_yukle(ogretmen_istemci, karanlik, ad="foto.png"), 422, "OKUNAMADI")
    assert hata["mesaj"] == "Daha aydınlık ve düz çekin."


def test_bozuk_pdf_422(ogretmen_istemci):
    _hata(_yukle(ogretmen_istemci, b"%PDF-1.4\nbozuk", ad="a.pdf"), 422, "OKUNAMADI")


@pytest.mark.parametrize(("baslik", "sinif"), [("   ", "3"), ("Başlık", "13"), ("Başlık", "0"), ("Başlık", "x")])
def test_gecersiz_alan_422(ogretmen_istemci, baslik, sinif):
    _hata(_yukle(ogretmen_istemci, baslik=baslik, sinif=sinif), 422, "GECERSIZ_ALAN")


def test_giris_yoksa_401(istemci):
    _hata(_yukle(istemci), 401, "GIRIS_GEREKLI")
    _hata(istemci.get(KAGITLAR), 401, "GIRIS_GEREKLI")


# --- GET /kagitlar ----------------------------------------------------------------------


def test_liste_yeniden_eskiye_ve_yalnizca_kendi_kagitlari(ogretmen_istemci, uygulama):
    ilk = _yukle(ogretmen_istemci, baslik="Birinci").json()
    ikinci = _yukle(ogretmen_istemci, baslik="İkinci").json()
    with _db(uygulama) as db:  # olusturma zamanlarini kesinlestir
        db.get(Kagit, ilk["kagit"]["id"]).olusturma = simdi_utc() - timedelta(hours=1)
        db.commit()
    govde = KagitListesiYaniti.model_validate(ogretmen_istemci.get(KAGITLAR).json())
    assert [k.baslik for k in govde.kagitlar] == ["İkinci", "Birinci"]
    assert govde.kagitlar[0].soru_sayisi == 1 and govde.kagitlar[0].ogrenci_sayisi == 0

    ogretmen_istemci.cookies.clear()
    kayit_ol(ogretmen_istemci, "baska@ornek.test")
    assert ogretmen_istemci.get(KAGITLAR).json() == {"kagitlar": []}
    kid = ikinci["kagit"]["id"]
    _hata(ogretmen_istemci.get(f"{KAGITLAR}/{kid}/sayfalar/1"), 404, "BULUNAMADI")
    istek = {"sorular": [{"id": s["id"], "asil_metin": "x", "atla": False} for s in ikinci["sorular"]]}
    _hata(ogretmen_istemci.put(f"{KAGITLAR}/{kid}/sorular", json=istek), 404, "BULUNAMADI")


# --- PUT /kagitlar/{id}/sorular ---------------------------------------------------------


def _onay_istegi(kagit: dict, **degisiklik) -> dict:
    return {
        "sorular": [
            {"id": s["id"], "asil_metin": degisiklik.get("asil_metin", s["asil_metin"]), "atla": degisiklik.get("atla", s["atla"])}
            for s in kagit["sorular"]
        ]
    }


def _uyarlama_ekle(uygulama, kagit_id: str) -> str:
    with _db(uygulama) as db:
        kagit = db.get(Kagit, kagit_id)
        ogrenci = Ogrenci(ogretmen_id=kagit.ogretmen_id, ad="Uydurma Öğrenci", sinif=3)
        db.add(ogrenci)
        db.flush()
        uk = UyarlanmisKagit(kagit_id=kagit_id, ogrenci_id=ogrenci.id, isaret_no=1, ayarlar={"max_kelime": 10})
        db.add(uk)
        db.flush()
        db.add(UyarlanmisSoru(uyarlanmis_kagit_id=uk.id, soru_id=kagit.sorular[0].id, metin="x", durum="gecti"))
        kagit.durum = "hazir"
        db.commit()
        return uk.id


def test_onay_metin_onaylandi_olur(ogretmen_istemci, ceviz_kagidi, uygulama):
    kid = ceviz_kagidi["kagit"]["id"]
    yanit = ogretmen_istemci.put(f"{KAGITLAR}/{kid}/sorular", json=_onay_istegi(ceviz_kagidi, asil_metin="  Yeni metin.  "))
    assert yanit.status_code == 200, yanit.text
    govde = KagitOlusturmaYaniti.model_validate(yanit.json())
    assert govde.kagit.durum == "metin_onaylandi"
    assert govde.sorular[0].asil_metin == "Yeni metin."
    assert govde.sayfalar is not None
    with _db(uygulama) as db:
        assert db.get(Soru, govde.sorular[0].id).asil_metin == "Yeni metin."


def test_onay_eksik_veya_fazla_id_422(ogretmen_istemci, ceviz_kagidi):
    kid = ceviz_kagidi["kagit"]["id"]
    fazla = _onay_istegi(ceviz_kagidi)
    fazla["sorular"].append({"id": "olmayan-soru", "asil_metin": "x", "atla": False})
    _hata(ogretmen_istemci.put(f"{KAGITLAR}/{kid}/sorular", json=fazla), 422, "GECERSIZ_ALAN")
    yanlis = {"sorular": [{"id": "olmayan-soru", "asil_metin": "x", "atla": False}]}
    _hata(ogretmen_istemci.put(f"{KAGITLAR}/{kid}/sorular", json=yanlis), 422, "GECERSIZ_ALAN")
    _hata(ogretmen_istemci.put(f"{KAGITLAR}/{kid}/sorular", json={"sorular": []}), 422, "GECERSIZ_ALAN")


def test_metin_degisince_uyarlamalar_silinir(ogretmen_istemci, ceviz_kagidi, uygulama):
    kid = ceviz_kagidi["kagit"]["id"]
    _uyarlama_ekle(uygulama, kid)
    yanit = ogretmen_istemci.put(f"{KAGITLAR}/{kid}/sorular", json=_onay_istegi(ceviz_kagidi, asil_metin="Değişti."))
    assert yanit.status_code == 200, yanit.text
    assert yanit.json()["kagit"]["durum"] == "metin_onaylandi"
    with _db(uygulama) as db:
        assert db.scalars(select(UyarlanmisKagit).where(UyarlanmisKagit.kagit_id == kid)).all() == []
        assert db.scalars(select(UyarlanmisSoru)).all() == []


def test_atla_degisince_uyarlamalar_silinir(ogretmen_istemci, ceviz_kagidi, uygulama):
    kid = ceviz_kagidi["kagit"]["id"]
    _uyarlama_ekle(uygulama, kid)
    yanit = ogretmen_istemci.put(f"{KAGITLAR}/{kid}/sorular", json=_onay_istegi(ceviz_kagidi, atla=True))
    assert yanit.status_code == 200, yanit.text
    with _db(uygulama) as db:
        assert db.scalars(select(UyarlanmisKagit)).all() == []


def test_degisiklik_yoksa_uyarlamalar_kalir(ogretmen_istemci, ceviz_kagidi, uygulama):
    kid = ceviz_kagidi["kagit"]["id"]
    _uyarlama_ekle(uygulama, kid)
    yanit = ogretmen_istemci.put(f"{KAGITLAR}/{kid}/sorular", json=_onay_istegi(ceviz_kagidi))
    assert yanit.status_code == 200, yanit.text
    with _db(uygulama) as db:
        assert len(db.scalars(select(UyarlanmisKagit)).all()) == 1


def test_uyarlama_surerken_409(ogretmen_istemci, ceviz_kagidi, uygulama):
    kid = ceviz_kagidi["kagit"]["id"]
    with _db(uygulama) as db:
        db.get(Kagit, kid).durum = "uyarlaniyor"
        db.commit()
    _hata(ogretmen_istemci.put(f"{KAGITLAR}/{kid}/sorular", json=_onay_istegi(ceviz_kagidi, asil_metin="x")), 409, "UYARLANIYOR")


# --- GET /kagitlar/{id}/sayfalar/{no} ---------------------------------------------------


def test_sayfa_goruntusu_png_300_dpi(ogretmen_istemci, ceviz_kagidi):
    kid = ceviz_kagidi["kagit"]["id"]
    yanit = ogretmen_istemci.get(f"{KAGITLAR}/{kid}/sayfalar/1")
    assert yanit.status_code == 200
    assert yanit.headers["content-type"] == "image/png"
    resim = Image.open(io.BytesIO(yanit.content))
    assert resim.size == (2481, 3508)
    assert round(resim.info["dpi"][0]) == 300
    _hata(ogretmen_istemci.get(f"{KAGITLAR}/{kid}/sayfalar/2"), 404, "BULUNAMADI")
    _hata(ogretmen_istemci.get(f"{KAGITLAR}/olmayan/sayfalar/1"), 404, "BULUNAMADI")


# --- Saklama suresi ---------------------------------------------------------------------


def _suresini_doldur(uygulama, kagit_id: str) -> None:
    with _db(uygulama) as db:
        db.get(Kagit, kagit_id).ozgun_silinme = simdi_utc() - timedelta(seconds=1)
        db.commit()


def test_suresi_dolan_dosya_diskten_silinir_metin_kalir(ogretmen_istemci, ceviz_kagidi, uygulama, ayarlar):
    kid = ceviz_kagidi["kagit"]["id"]
    klasor = Path(ayarlar.VERI_KLASORU) / "ozgun" / kid
    assert (klasor / "ozgun.pdf").is_file() and (klasor / "sayfa-1.png").is_file()

    # Suresi dolmayan kagida dokunulmaz.
    with _db(uygulama) as db:
        assert saklama.suresi_dolanlari_sil(db, ayarlar.veri_klasoru) == 0
    assert klasor.is_dir()

    _suresini_doldur(uygulama, kid)
    with _db(uygulama) as db:
        assert saklama.suresi_dolanlari_sil(db, ayarlar.veri_klasoru) == 1
    assert not klasor.exists()
    with _db(uygulama) as db:
        kagit = db.get(Kagit, kid)
        assert kagit.ozgun_yol is None and kagit.sayfalar is None
        assert kagit.sorular[0].asil_metin == CEVIZ_SORUSU.removeprefix("1. ")
    _hata(ogretmen_istemci.get(f"{KAGITLAR}/{kid}/sayfalar/1"), 410, "OZGUN_SILINDI")
    # Metin onayi silinen ozgunle de calisir; sayfalar null doner.
    yanit = ogretmen_istemci.put(f"{KAGITLAR}/{kid}/sorular", json=_onay_istegi(ceviz_kagidi))
    assert yanit.status_code == 200 and yanit.json()["sayfalar"] is None


def test_suresi_dolan_sayfa_istenince_hemen_silinir(ogretmen_istemci, ceviz_kagidi, uygulama, ayarlar):
    kid = ceviz_kagidi["kagit"]["id"]
    _suresini_doldur(uygulama, kid)
    _hata(ogretmen_istemci.get(f"{KAGITLAR}/{kid}/sayfalar/1"), 410, "OZGUN_SILINDI")
    assert not (Path(ayarlar.VERI_KLASORU) / "ozgun" / kid).exists()


def test_yeniden_baslayan_uygulama_acilista_suresi_dolanlari_siler(ayarlar):
    """Uygulama kapanip ayni veri klasoruyle yeniden acilinca silme yine olur."""
    birinci = uygulama_olustur(ayarlar)
    with TestClient(birinci) as istemci:
        kayit_ol(istemci)
        kid = _yukle(istemci).json()["kagit"]["id"]
    _suresini_doldur(birinci, kid)
    birinci.state.motor.dispose()
    klasor = Path(ayarlar.VERI_KLASORU) / "ozgun" / kid
    assert klasor.is_dir()

    ikinci = uygulama_olustur(ayarlar)
    try:
        with TestClient(ikinci):
            assert not klasor.exists()
        with _db(ikinci) as db:
            kagit = db.get(Kagit, kid)
            assert kagit.ozgun_yol is None and kagit.sayfalar is None and kagit.sorular
    finally:
        ikinci.state.motor.dispose()


def test_periyodik_temizlik_calisir(ayarlar, monkeypatch):
    import time

    monkeypatch.setattr(saklama, "TEMIZLIK_ARALIGI_SN", 0.05)
    uygulama = uygulama_olustur(ayarlar)
    try:
        with TestClient(uygulama) as istemci:
            kayit_ol(istemci)
            kid = _yukle(istemci).json()["kagit"]["id"]
            klasor = Path(ayarlar.VERI_KLASORU) / "ozgun" / kid
            _suresini_doldur(uygulama, kid)
            bitis = time.monotonic() + 5
            while klasor.exists() and time.monotonic() < bitis:
                time.sleep(0.05)
            assert not klasor.exists()
    finally:
        uygulama.state.motor.dispose()


def test_sahipsiz_eski_klasor_silinir(uygulama, ayarlar):
    import os

    eski = Path(ayarlar.VERI_KLASORU) / "ozgun" / "0f0f0f0f-0000-4000-8000-000000000000"
    eski.mkdir(parents=True)
    (eski / "ozgun.pdf").write_bytes(b"%PDF-")
    yeni = Path(ayarlar.VERI_KLASORU) / "ozgun" / "1f1f1f1f-0000-4000-8000-000000000000"
    yeni.mkdir()
    zaman = os.stat(eski).st_mtime - 2 * saklama.SAHIPSIZ_KLASOR_SN
    os.utime(eski, (zaman, zaman))
    with _db(uygulama) as db:
        saklama.suresi_dolanlari_sil(db, ayarlar.veri_klasoru)
    assert not eski.exists() and yeni.exists()
