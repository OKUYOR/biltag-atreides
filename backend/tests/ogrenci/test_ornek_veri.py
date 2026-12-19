"""deneme/ornek_veri.py boş veritabanında çalışır ve ikinci kez çalışınca bir şey eklemez."""

from __future__ import annotations

import importlib.util
import secrets
from pathlib import Path

from sqlalchemy.orm import sessionmaker

from app.ayarlar import Ayarlar
from app.db import motor_olustur
from app.modeller import BepBelgesi, Ogrenci
from app.ogrenci import bep

_BETIK = Path(__file__).resolve().parents[3] / "deneme" / "ornek_veri.py"


def _betik():
    tanim = importlib.util.spec_from_file_location("ornek_veri", _BETIK)
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    return modul


def test_bos_veritabaninda_calisir(tmp_path):
    betik = _betik()
    ayarlar = Ayarlar(VERI_KLASORU=str(tmp_path), BEP_SIFRE_ANAHTARI=secrets.token_urlsafe(32))
    assert betik.ornek_veri_ekle(ayarlar, secrets.token_urlsafe(12)) is True
    assert betik.ornek_veri_ekle(ayarlar, secrets.token_urlsafe(12)) is False

    motor = motor_olustur(ayarlar.veritabani_url)
    try:
        with sessionmaker(bind=motor)() as db:
            ogrenciler = db.query(Ogrenci).all()
            assert len(ogrenciler) == 2
            ayarlar_kumesi = {(o.ayarlar.max_kelime, o.ayarlar.yazi_tipi, o.ayarlar.punto) for o in ogrenciler}
            assert len(ayarlar_kumesi) == 2
            belge = db.query(BepBelgesi).one()
            assert bep.coz_ve_oku(ayarlar, belge.sifreli_yol).startswith(b"%PDF-")
    finally:
        motor.dispose()
