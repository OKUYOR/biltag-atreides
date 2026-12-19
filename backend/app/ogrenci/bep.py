"""BEP belgesinin diske şifreli yazılması, okunması ve silinmesi.

Belge içeriği açılmaz, yorumlanmaz, loglanmaz ve dışarı gönderilmez (FR-04). Yalnızca
uzantı ve dosya imzası (ilk birkaç bayt) denetlenir.

Yerleşim: ``VERI_KLASORU/bep/<uuid>.sifreli``. Veritabanında veri klasörüne göre yol durur.
Şifreleme Fernet'tir (AES-128-CBC + HMAC-SHA256); anahtar ``BEP_SIFRE_ANAHTARI`` ortam
değişkeninden SHA-256 ile türetilir, böylece herhangi bir gizli metin anahtar olabilir.
"""

from __future__ import annotations

import base64
import hashlib
import uuid
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from app.ayarlar import Ayarlar
from app.semalar import ApiHatasi

BEP_KLASORU = "bep"
EN_FAZLA_BAYT = 10 * 1024 * 1024
"""BEP belgesi en çok 10 MB olabilir."""

_ICERIK_TURLERI = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
_IMZALAR = {".pdf": b"%PDF-", ".docx": b"PK\x03\x04"}

TUR_MESAJI = "BEP belgesi yalnızca PDF veya Word (.docx) olabilir."
BOYUT_MESAJI = f"BEP belgesi en çok {EN_FAZLA_BAYT // (1024 * 1024)} MB olabilir."
BOS_MESAJI = "Dosya boş."
ANAHTAR_YOK_MESAJI = (
    "BEP belgesi yüklenemiyor: sunucuda şifreleme anahtarı (BEP_SIFRE_ANAHTARI) tanımlı değil."
)
ACILAMADI_MESAJI = "BEP belgesi açılamadı. Şifreleme anahtarı değişmiş olabilir."


def _sifreleyici(ayarlar: Ayarlar) -> Fernet:
    anahtar = ayarlar.BEP_SIFRE_ANAHTARI.strip()
    if not anahtar:
        raise ApiHatasi(503, "SIFRELEME_KAPALI", ANAHTAR_YOK_MESAJI)
    ozet = hashlib.sha256(anahtar.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(ozet))


def uzanti(dosya_adi: str | None) -> str:
    return Path(dosya_adi or "").suffix.lower()


def icerik_turu(dosya_adi: str) -> str:
    return _ICERIK_TURLERI.get(uzanti(dosya_adi), "application/octet-stream")


def dosya_adini_temizle(dosya_adi: str | None) -> str:
    """Yalnızca dosyanın adı kalır (klasör kısmı atılır), en çok 255 karakter."""
    ad = (dosya_adi or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
    ad = "".join(k for k in ad if k.isprintable())
    if not ad:
        ad = "bep" + uzanti(dosya_adi)
    if len(ad) > 255:
        son = uzanti(ad)
        ad = ad[: 255 - len(son)] + son
    return ad


def denetle(dosya_adi: str | None, icerik: bytes) -> None:
    """Tür 415, boyut 413, boş dosya 422. İçerik okunmaz; yalnızca imza bakılır."""
    son = uzanti(dosya_adi)
    if son not in _IMZALAR:
        raise ApiHatasi(415, "DOSYA_TURU", TUR_MESAJI)
    if len(icerik) > EN_FAZLA_BAYT:
        raise ApiHatasi(413, "DOSYA_BUYUK", BOYUT_MESAJI)
    if not icerik:
        raise ApiHatasi(422, "OKUNAMADI", BOS_MESAJI)
    imza = _IMZALAR[son]
    if son == ".pdf":
        uygun = imza in icerik[:1024]
    else:
        uygun = icerik.startswith(imza)
    if not uygun:
        raise ApiHatasi(415, "DOSYA_TURU", TUR_MESAJI)


def sifreli_yaz(ayarlar: Ayarlar, icerik: bytes) -> str:
    """Şifreler ve yazar; veri klasörüne göre yolu döner. Anahtar yoksa 503."""
    sifreli = _sifreleyici(ayarlar).encrypt(icerik)
    klasor = ayarlar.veri_klasoru / BEP_KLASORU
    klasor.mkdir(parents=True, exist_ok=True)
    yol = klasor / f"{uuid.uuid4()}.sifreli"
    gecici = yol.with_suffix(".yaziliyor")
    try:
        gecici.write_bytes(sifreli)
        gecici.replace(yol)
    except BaseException:
        gecici.unlink(missing_ok=True)
        raise
    return yol.relative_to(ayarlar.veri_klasoru).as_posix()


def _tam_yol(ayarlar: Ayarlar, sifreli_yol: str) -> Path:
    kok = (ayarlar.veri_klasoru / BEP_KLASORU).resolve()
    yol = (ayarlar.veri_klasoru / sifreli_yol).resolve()
    if yol.parent != kok:
        raise ValueError("BEP yolu veri klasörünün dışında")
    return yol


def coz_ve_oku(ayarlar: Ayarlar, sifreli_yol: str) -> bytes:
    try:
        return _sifreleyici(ayarlar).decrypt(_tam_yol(ayarlar, sifreli_yol).read_bytes())
    except (InvalidToken, FileNotFoundError):
        raise ApiHatasi(500, "BEP_ACILAMADI", ACILAMADI_MESAJI) from None


def dosyayi_sil(ayarlar: Ayarlar, sifreli_yol: str) -> None:
    try:
        _tam_yol(ayarlar, sifreli_yol).unlink(missing_ok=True)
    except ValueError:
        pass
