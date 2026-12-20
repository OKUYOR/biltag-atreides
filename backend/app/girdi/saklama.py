"""Ozgun dosya ve sayfa goruntulerinin saklanmasi ve suresi dolunca silinmesi.

Yerlesim: ``VERI_KLASORU/ozgun/<kagit_id>/ozgun.<uzanti>`` ve ``sayfa-<no>.png``.
``ozgun_silinme`` gecince klasor diskten silinir; ``ozgun_yol`` ve ``sayfalar`` null olur,
metinler ve uyarlamalar kalir (docs/04, butunluk kurali 6).

Silme uygulama yeniden baslasa da calisir: zaman veritabanindadir; acilista bir kez ve
sonra ``TEMIZLIK_ARALIGI_SN`` saniyede bir bakilir. Ayrica sayfa istenirken de bakilir.
"""

from __future__ import annotations

import asyncio
import contextlib
import io
import logging
import re
import shutil
import time
from collections.abc import AsyncIterator
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modeller import Kagit, simdi_utc

OZGUN_KLASORU = "ozgun"
TEMIZLIK_ARALIGI_SN = 60.0
SAHIPSIZ_KLASOR_SN = 3600.0
"""Veritabaninda kaydi olmayan klasor (yarida kalmis yukleme) bu kadar eskiyse silinir."""

_KIMLIK = re.compile(r"^[0-9a-fA-F-]{1,64}$")
_UZANTILAR = {"pdf": "pdf", "png": "png", "jpeg": "jpg", "webp": "webp", "docx": "docx"}

gunluk = logging.getLogger(__name__)


def _guvenli_kimlik(kagit_id: str) -> str:
    if not _KIMLIK.match(kagit_id):
        raise ValueError("gecersiz kagit kimligi")
    return kagit_id


def kagit_klasoru(veri_klasoru: Path, kagit_id: str) -> Path:
    return veri_klasoru / OZGUN_KLASORU / _guvenli_kimlik(kagit_id)


def sayfa_dosyasi(veri_klasoru: Path, kagit_id: str, no: int) -> Path:
    return kagit_klasoru(veri_klasoru, kagit_id) / f"sayfa-{int(no)}.png"


def png_bayt(goruntu: np.ndarray, dpi: int) -> bytes:
    akis = io.BytesIO()
    Image.fromarray(goruntu).save(akis, format="PNG", dpi=(dpi, dpi), optimize=False, compress_level=6)
    return akis.getvalue()


def dosyalari_yaz(
    veri_klasoru: Path, kagit_id: str, icerik: bytes, tur: str, goruntuler: list[np.ndarray], dpi: int
) -> str:
    """Ozgun dosyayi ve sayfa PNG'lerini yazar. Veri klasorune gore ozgun yolu dondurur."""
    klasor = kagit_klasoru(veri_klasoru, kagit_id)
    klasor.mkdir(parents=True, exist_ok=False)
    try:
        ozgun = klasor / f"ozgun.{_UZANTILAR[tur]}"
        ozgun.write_bytes(icerik)
        for no, goruntu in enumerate(goruntuler, start=1):
            (klasor / f"sayfa-{no}.png").write_bytes(png_bayt(goruntu, dpi))
    except BaseException:
        shutil.rmtree(klasor, ignore_errors=True)
        raise
    return ozgun.relative_to(veri_klasoru).as_posix()


def klasoru_sil(veri_klasoru: Path, kagit_id: str) -> None:
    shutil.rmtree(kagit_klasoru(veri_klasoru, kagit_id), ignore_errors=True)


def ozgunu_sil(db: Session, veri_klasoru: Path, kagit: Kagit) -> None:
    """Kagidin ozgun dosyalarini diskten siler; metin ve uyarlamalara dokunmaz. Commit etmez."""
    klasoru_sil(veri_klasoru, kagit.id)
    kagit.ozgun_yol = None
    kagit.sayfalar = None


def suresi_doldu_mu(kagit: Kagit, simdi: datetime | None = None) -> bool:
    simdi = simdi or simdi_utc()
    return kagit.ozgun_silinme is not None and kagit.ozgun_silinme <= simdi


def suresi_dolanlari_sil(db: Session, veri_klasoru: Path, simdi: datetime | None = None) -> int:
    """Suresi dolan butun kagitlarin ozgun dosyalarini siler ve commit eder. Silinen sayisi."""
    simdi = simdi or simdi_utc()
    kagitlar = db.scalars(
        select(Kagit).where(
            Kagit.ozgun_silinme <= simdi,
            # sayfalar JSON'dur; None "null" metni olarak saklanabilir, bu yuzden yalnizca yol.
            Kagit.ozgun_yol.is_not(None),
        )
    ).all()
    for kagit in kagitlar:
        ozgunu_sil(db, veri_klasoru, kagit)
    db.commit()
    _sahipsizleri_sil(db, veri_klasoru)
    return len(kagitlar)


def _sahipsizleri_sil(db: Session, veri_klasoru: Path) -> None:
    """Kaydi olmayan (yarida kalmis yukleme, silinmis kagit) eski klasorleri siler."""
    kok = veri_klasoru / OZGUN_KLASORU
    if not kok.is_dir():
        return
    simdi = time.time()
    for klasor in kok.iterdir():
        if not klasor.is_dir() or not _KIMLIK.match(klasor.name):
            continue
        try:
            eski = simdi - klasor.stat().st_mtime > SAHIPSIZ_KLASOR_SN
        except FileNotFoundError:
            continue
        if not eski:
            continue
        kagit = db.get(Kagit, klasor.name)
        if kagit is None or kagit.ozgun_yol is None:
            shutil.rmtree(klasor, ignore_errors=True)


def bir_kez_temizle(durum) -> int:
    """Uygulama durumundaki (app.state) veritabani ve veri klasoruyle bir temizlik turu."""
    with durum.oturum_fabrikasi() as db:
        return suresi_dolanlari_sil(db, durum.ayarlar.veri_klasoru)


async def _dongu(durum) -> None:
    while True:
        await asyncio.sleep(TEMIZLIK_ARALIGI_SN)
        try:
            await asyncio.to_thread(bir_kez_temizle, durum)
        except Exception as hata:  # dongu durmasin; ayrinti (yol, metin) loglanmaz
            gunluk.error("Ozgun dosya temizligi basarisiz: %s", type(hata).__name__)


@contextlib.asynccontextmanager
async def temizlik_yasam_dongusu(uygulama) -> AsyncIterator[None]:
    """Router yasam dongusu: acilista bir kez, sonra periyodik temizlik."""
    durum = uygulama.state
    try:
        await asyncio.to_thread(bir_kez_temizle, durum)
    except Exception as hata:
        gunluk.error("Ozgun dosya temizligi basarisiz: %s", type(hata).__name__)
    gorev = asyncio.create_task(_dongu(durum))
    try:
        yield
    finally:
        gorev.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await gorev
