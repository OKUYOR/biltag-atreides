"""Öğrenci kuralları: sahiplik, varsayılan ayarlar, BEP belgesi ve silme.

Başka öğretmenin öğrencisi yokmuş gibi davranılır (404 ``BULUNAMADI``).
Diskteki dosya, veritabanı işlemi başarıyla bittikten sonra silinir; böylece
yarıda kalan işlem kayıtlı bir belgenin dosyasını götürmez.
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.ayarlar import Ayarlar
from app.modeller import BepBelgesi, Ogrenci, OgrenciAyarlari, Ogretmen, simdi_utc
from app.ogrenci import bep
from app.semalar import (
    ApiHatasi,
    AyarGuncellemeIstegi,
    BepYaniti,
    OgrenciAyarlariYaniti,
    OgrenciGuncellemeIstegi,
    OgrenciListesiYaniti,
    OgrenciOlusturmaIstegi,
    OgrenciYaniti,
)

gunluk = logging.getLogger(__name__)

_BULUNAMADI = ApiHatasi(404, "BULUNAMADI", "Aradığınız kayıt bulunamadı.")


# --- Yanıt kurma ---------------------------------------------------------------------------


def _bep_yaniti(belge: BepBelgesi | None) -> BepYaniti | None:
    if belge is None:
        return None
    return BepYaniti(dosya_adi=belge.dosya_adi, boyut=belge.boyut, yukleme=belge.yukleme)


def ogrenci_yaniti(ogrenci: Ogrenci) -> OgrenciYaniti:
    a = ogrenci.ayarlar
    return OgrenciYaniti(
        id=ogrenci.id,
        ad=ogrenci.ad,
        sinif=ogrenci.sinif,
        ayarlar=OgrenciAyarlariYaniti(
            profil=a.profil,
            max_kelime=a.max_kelime,
            yazi_tipi=a.yazi_tipi,
            punto=a.punto,
            satir_araligi=a.satir_araligi,
            renkli_hece=a.renkli_hece,
            opendyslexic=a.opendyslexic,
            harf_araligi=a.harf_araligi,
            kalin_sayilar=a.kalin_sayilar,
            cumle_boslugu=a.cumle_boslugu,
        ),
        bep=_bep_yaniti(ogrenci.bep_belgesi),
    )


# --- Sorgu ---------------------------------------------------------------------------------


def _sorgu():
    return select(Ogrenci).options(selectinload(Ogrenci.ayarlar), selectinload(Ogrenci.bep_belgesi))


def ogrenciyi_bul(db: Session, ogretmen: Ogretmen, ogrenci_id: str) -> Ogrenci:
    ogrenci = db.scalar(_sorgu().where(Ogrenci.id == ogrenci_id, Ogrenci.ogretmen_id == ogretmen.id))
    if ogrenci is None:
        raise _BULUNAMADI
    return ogrenci


# --- Öğrenci -------------------------------------------------------------------------------


def listele(db: Session, ogretmen: Ogretmen) -> OgrenciListesiYaniti:
    ogrenciler = db.scalars(
        _sorgu().where(Ogrenci.ogretmen_id == ogretmen.id).order_by(Ogrenci.olusturma, Ogrenci.id)
    ).all()
    return OgrenciListesiYaniti(ogrenciler=[ogrenci_yaniti(o) for o in ogrenciler])


def olustur(db: Session, ogretmen: Ogretmen, istek: OgrenciOlusturmaIstegi) -> OgrenciYaniti:
    """Yeni öğrenci varsayılan ayarlarla oluşur: 10 kelime, Arial, 14 punto."""
    ogrenci = Ogrenci(ogretmen_id=ogretmen.id, ad=istek.ad, sinif=istek.sinif)
    ogrenci.ayarlar = OgrenciAyarlari(
        profil="okuma_destegi",
        max_kelime=10,
        yazi_tipi="arial",
        punto=14,
        satir_araligi=1.5,
        renkli_hece=False,
        opendyslexic=False,
    )
    db.add(ogrenci)
    db.commit()
    return ogrenci_yaniti(ogrenci)


def guncelle(
    db: Session, ogretmen: Ogretmen, ogrenci_id: str, istek: OgrenciGuncellemeIstegi
) -> OgrenciYaniti:
    ogrenci = ogrenciyi_bul(db, ogretmen, ogrenci_id)
    for alan, deger in istek.model_dump(exclude_unset=True).items():
        setattr(ogrenci, alan, deger)
    db.commit()
    return ogrenci_yaniti(ogrenci)


def ayarlari_guncelle(
    db: Session, ogretmen: Ogretmen, ogrenci_id: str, istek: AyarGuncellemeIstegi
) -> OgrenciYaniti:
    """İzin verilmeyen değer şemada 422 olur; ``profil`` değişmez."""
    ogrenci = ogrenciyi_bul(db, ogretmen, ogrenci_id)
    for alan, deger in istek.model_dump(exclude_none=True).items():
        setattr(ogrenci.ayarlar, alan, deger)
    ogrenci.ayarlar.guncelleme = simdi_utc()
    db.commit()
    return ogrenci_yaniti(ogrenci)


def sil(db: Session, ayarlar: Ayarlar, ogretmen: Ogretmen, ogrenci_id: str) -> None:
    """Ayarlar, BEP kaydı, uyarlanmış kâğıtlar veritabanında CASCADE ile; dosya burada silinir."""
    ogrenci = ogrenciyi_bul(db, ogretmen, ogrenci_id)
    dosya = ogrenci.bep_belgesi.sifreli_yol if ogrenci.bep_belgesi else None
    db.delete(ogrenci)
    db.commit()
    if dosya:
        bep.dosyayi_sil(ayarlar, dosya)


# --- BEP belgesi ---------------------------------------------------------------------------


def bep_yukle(
    db: Session,
    ayarlar: Ayarlar,
    ogretmen: Ogretmen,
    ogrenci_id: str,
    dosya_adi: str | None,
    icerik: bytes,
) -> BepYaniti:
    """Var olan belgenin yerine geçer; eski dosya işlem bitince silinir."""
    ogrenci = ogrenciyi_bul(db, ogretmen, ogrenci_id)
    bep.denetle(dosya_adi, icerik)
    yeni_yol = bep.sifreli_yaz(ayarlar, icerik)
    eski_yol: str | None = None
    try:
        belge = ogrenci.bep_belgesi
        if belge is None:
            belge = BepBelgesi(ogrenci_id=ogrenci.id, dosya_adi="", sifreli_yol="", boyut=0)
            ogrenci.bep_belgesi = belge
        else:
            eski_yol = belge.sifreli_yol
        belge.dosya_adi = bep.dosya_adini_temizle(dosya_adi)
        belge.sifreli_yol = yeni_yol
        belge.boyut = len(icerik)
        belge.yukleme = simdi_utc()
        db.commit()
    except BaseException:
        db.rollback()
        bep.dosyayi_sil(ayarlar, yeni_yol)
        raise
    if eski_yol:
        bep.dosyayi_sil(ayarlar, eski_yol)
    return _bep_yaniti(belge)


def bep_indir(
    db: Session, ayarlar: Ayarlar, ogretmen: Ogretmen, ogrenci_id: str
) -> tuple[str, bytes]:
    """(dosya adı, çözülmüş içerik). Belge yoksa 404."""
    ogrenci = ogrenciyi_bul(db, ogretmen, ogrenci_id)
    belge = ogrenci.bep_belgesi
    if belge is None:
        raise _BULUNAMADI
    return belge.dosya_adi, bep.coz_ve_oku(ayarlar, belge.sifreli_yol)


def bep_sil(db: Session, ayarlar: Ayarlar, ogretmen: Ogretmen, ogrenci_id: str) -> None:
    ogrenci = ogrenciyi_bul(db, ogretmen, ogrenci_id)
    belge = ogrenci.bep_belgesi
    if belge is None:
        raise _BULUNAMADI
    yol = belge.sifreli_yol
    db.delete(belge)
    db.commit()
    bep.dosyayi_sil(ayarlar, yol)
