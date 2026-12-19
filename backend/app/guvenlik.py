"""Kimlik doğrulama: parola özeti, oturum, hız sınırı ve ``aktif_ogretmen``.

docs/06-kimlik-ve-yetki.md'ye uyar:
- Parola argon2id ile özetlenir; düz metin saklanmaz, loglanmaz.
- Oturum jetonu rastgeledir, ``HttpOnly`` + ``SameSite=Lax`` çerezde durur;
  veritabanında yalnızca sha256 özeti vardır. Süre 12 saattir.
- Kayıt ve giriş uçlarında hız sınırı vardır.

Bu modül hiçbir yerde parola, jeton veya jeton özeti loglamaz.
"""

from __future__ import annotations

import hashlib
import secrets
import threading
import time
from collections import deque
from collections.abc import Callable
from datetime import datetime, timedelta

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import Depends, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import db_oturumu
from app.modeller import Ogretmen, Oturum, simdi_utc
from app.semalar import ApiHatasi

# --- Sabitler -----------------------------------------------------------------

OTURUM_SURESI = timedelta(hours=12)
CEREZ_ADI = "oturum"
_JETON_BAYT = 32
# token_urlsafe(32) 43 karakterdir; çok uzun çerez değeri özetlenmeden reddedilir.
_JETON_EN_FAZLA_UZUNLUK = 128

HIZ_SINIRI_PENCERE_SANIYE = 60.0
HIZ_SINIRI_DENEME = 10

_GIRIS_HATALI_MESAJ = "E-posta veya parola yanlış."
_GIRIS_GEREKLI_MESAJ = "Bu işlem için giriş yapmalısınız."
_EPOSTA_KAYITLI_MESAJ = "Bu e-posta ile kayıtlı bir hesap var."
_COK_SIK_MESAJ = "Çok sık deneme yapıldı. Biraz bekleyip yeniden deneyin."


# --- Parola -------------------------------------------------------------------

_parola_ozetleyici = PasswordHasher(type=Type.ID)

# Olmayan e-postada da bir doğrulama yapılır; yanıt süresi hesabın varlığını
# belli etmesin. Rastgele bir değerin özeti, ilk ihtiyaçta bir kez üretilir.
_sahte_ozet: str | None = None
_sahte_ozet_kilidi = threading.Lock()


def parola_ozetle(parola: str) -> str:
    """argon2id özeti döner (``$argon2id$...``)."""
    return _parola_ozetleyici.hash(parola)


def parola_dogrula(ozet: str, parola: str) -> bool:
    try:
        return _parola_ozetleyici.verify(ozet, parola)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def _sahte_ozeti_al() -> str:
    global _sahte_ozet
    with _sahte_ozet_kilidi:
        if _sahte_ozet is None:
            _sahte_ozet = parola_ozetle(secrets.token_urlsafe(16))
        return _sahte_ozet


# --- Jeton --------------------------------------------------------------------


def jeton_uret() -> str:
    return secrets.token_urlsafe(_JETON_BAYT)


def jeton_ozeti(jeton: str) -> str:
    """Veritabanında saklanan biçim: sha256 hex (64 karakter)."""
    return hashlib.sha256(jeton.encode("utf-8")).hexdigest()


# --- Depo ---------------------------------------------------------------------


def ogretmeni_eposta_ile_bul(db: Session, eposta: str) -> Ogretmen | None:
    return db.scalars(select(Ogretmen).where(Ogretmen.eposta == eposta)).first()


def oturumu_jetonla_bul(db: Session, jeton: str) -> Oturum | None:
    return db.scalars(select(Oturum).where(Oturum.jeton_ozeti == jeton_ozeti(jeton))).first()


def _suresi_dolmus_oturumlari_sil(db: Session, ogretmen_id: str, simdi: datetime) -> None:
    db.execute(delete(Oturum).where(Oturum.ogretmen_id == ogretmen_id, Oturum.bitis <= simdi))


# --- Servis -------------------------------------------------------------------


def eposta_duzenle(eposta: str) -> str:
    """E-posta her zaman ``strip`` + ``lower`` ile saklanır ve aranır."""
    return eposta.strip().lower()


def ogretmen_kaydet(db: Session, ad: str, eposta: str, parola: str) -> Ogretmen:
    """Yeni öğretmen oluşturur. Aynı e-posta varsa 409 ``EPOSTA_KAYITLI``."""
    eposta = eposta_duzenle(eposta)
    if ogretmeni_eposta_ile_bul(db, eposta) is not None:
        raise ApiHatasi(409, "EPOSTA_KAYITLI", _EPOSTA_KAYITLI_MESAJ)
    ogretmen = Ogretmen(ad=ad, eposta=eposta, parola_ozeti=parola_ozetle(parola))
    db.add(ogretmen)
    try:
        db.flush()
    except IntegrityError:
        # Aynı anda iki kayıt: UNIQUE kuralı ikincisini durdurur.
        db.rollback()
        raise ApiHatasi(409, "EPOSTA_KAYITLI", _EPOSTA_KAYITLI_MESAJ) from None
    return ogretmen


def giris_dogrula(db: Session, eposta: str, parola: str) -> Ogretmen:
    """E-posta ve parolayı doğrular.

    Yanlış parola ile olmayan e-posta aynı 401 ``GIRIS_HATALI`` yanıtını alır;
    hesabın varlığı belli edilmez.
    """
    ogretmen = ogretmeni_eposta_ile_bul(db, eposta_duzenle(eposta))
    if ogretmen is None:
        parola_dogrula(_sahte_ozeti_al(), parola)
        raise ApiHatasi(401, "GIRIS_HATALI", _GIRIS_HATALI_MESAJ)
    if not parola_dogrula(ogretmen.parola_ozeti, parola):
        raise ApiHatasi(401, "GIRIS_HATALI", _GIRIS_HATALI_MESAJ)
    if _parola_ozetleyici.check_needs_rehash(ogretmen.parola_ozeti):
        ogretmen.parola_ozeti = parola_ozetle(parola)
    return ogretmen


def oturum_ac(db: Session, ogretmen: Ogretmen) -> str:
    """Yeni oturum açar ve düz jetonu döner (yalnızca çereze yazılır)."""
    simdi = simdi_utc()
    _suresi_dolmus_oturumlari_sil(db, ogretmen.id, simdi)
    jeton = jeton_uret()
    db.add(Oturum(ogretmen_id=ogretmen.id, jeton_ozeti=jeton_ozeti(jeton), bitis=simdi + OTURUM_SURESI))
    db.flush()
    return jeton


def oturum_kapat(db: Session, jeton: str | None) -> None:
    """Jetona ait oturum satırını siler. Jeton yoksa veya geçersizse bir şey yapmaz."""
    if not jeton or len(jeton) > _JETON_EN_FAZLA_UZUNLUK:
        return
    db.execute(delete(Oturum).where(Oturum.jeton_ozeti == jeton_ozeti(jeton)))


def oturumdaki_ogretmen(db: Session, jeton: str | None) -> Ogretmen | None:
    """Geçerli bir oturumun öğretmenini döner; yoksa veya süresi dolmuşsa ``None``."""
    if not jeton or len(jeton) > _JETON_EN_FAZLA_UZUNLUK:
        return None
    oturum = oturumu_jetonla_bul(db, jeton)
    if oturum is None:
        return None
    if oturum.bitis <= simdi_utc():
        db.delete(oturum)
        db.commit()
        return None
    return oturum.ogretmen


# --- Çerez --------------------------------------------------------------------


def oturum_cerezini_yaz(yanit: Response, jeton: str) -> None:
    # Secure bayrağı yok: yarışmada yerel ağ HTTP'dir (docs/06). Okul kurulumunda
    # HTTPS ile birlikte secure=True yapılmalıdır.
    yanit.set_cookie(
        key=CEREZ_ADI,
        value=jeton,
        max_age=int(OTURUM_SURESI.total_seconds()),
        path="/",
        httponly=True,
        samesite="lax",
    )


def oturum_cerezini_sil(yanit: Response) -> None:
    yanit.delete_cookie(key=CEREZ_ADI, path="/", httponly=True, samesite="lax")


# --- Bağımlılık: aktif öğretmen -----------------------------------------------


def aktif_ogretmen(request: Request, db: Session = Depends(db_oturumu)) -> Ogretmen:
    """Diğer router'lar için: giriş yapmış öğretmeni döner, yoksa 401 ``GIRIS_GEREKLI``."""
    ogretmen = oturumdaki_ogretmen(db, request.cookies.get(CEREZ_ADI))
    if ogretmen is None:
        raise ApiHatasi(401, "GIRIS_GEREKLI", _GIRIS_GEREKLI_MESAJ)
    return ogretmen


# --- Hız sınırı (bellek içi, kayan pencere) -----------------------------------


class _HizSiniri:
    """İstemci IP'si + uç başına kayan pencere.

    Tek süreçli kurulum içindir; birden fazla işçi süreçte her süreç kendi
    sayacını tutar.
    """

    def __init__(self, deneme: int, pencere_saniye: float, saat: Callable[[], float] = time.monotonic) -> None:
        self.deneme = deneme
        self.pencere_saniye = pencere_saniye
        self.saat = saat
        self._kayitlar: dict[tuple[str, str], deque[float]] = {}
        self._kilit = threading.Lock()

    def izin_var_mi(self, istemci: str, uc: str) -> bool:
        simdi = self.saat()
        esik = simdi - self.pencere_saniye
        with self._kilit:
            # Eski kayıtları temizle; bellek sınırsız büyümesin.
            for anahtar in [a for a, z in self._kayitlar.items() if not z or z[-1] <= esik]:
                del self._kayitlar[anahtar]
            zamanlar = self._kayitlar.setdefault((istemci, uc), deque())
            while zamanlar and zamanlar[0] <= esik:
                zamanlar.popleft()
            if len(zamanlar) >= self.deneme:
                return False
            zamanlar.append(simdi)
            return True

    def sifirla(self) -> None:
        with self._kilit:
            self._kayitlar.clear()


_hiz_siniri = _HizSiniri(HIZ_SINIRI_DENEME, HIZ_SINIRI_PENCERE_SANIYE)


def hiz_siniri_sifirla() -> None:
    """Testler için: bütün sayaçları siler."""
    _hiz_siniri.sifirla()


def _istemci_adresi(request: Request) -> str:
    return request.client.host if request.client else "bilinmiyor"


def hiz_siniri(uc: str) -> Callable[[Request], None]:
    """Belirli bir uç için hız sınırı bağımlılığı üretir; aşılırsa 429 ``COK_SIK``."""

    def _denetle(request: Request) -> None:
        if not _hiz_siniri.izin_var_mi(_istemci_adresi(request), uc):
            raise ApiHatasi(429, "COK_SIK", _COK_SIK_MESAJ)

    return _denetle
