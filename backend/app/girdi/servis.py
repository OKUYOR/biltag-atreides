"""Kagit girisi servisi ve deposu (docs/11-ornek-json.md bolum 4 ve 10).

Router yalnizca istegi alir ve bu fonksiyonlari cagirir; butun kurallar buradadir.
Butun sorgular ``ogretmen_id`` ile suzulur; baskasinin kagidi 404 doner.
"""

from __future__ import annotations

from pathlib import Path
from typing import BinaryIO

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ayarlar import Ayarlar
from app.girdi import okuyucu, saklama
from app.girdi import sorular as kural
from app.girdi.tipler import OkumaSonucu
from app.modeller import Kagit, Ogretmen, Soru, UyarlanmisKagit, simdi_utc, uuid4_metni
from app.semalar import (
    ApiHatasi,
    KagitBilgisi,
    KagitListesiYaniti,
    KagitOlusturmaYaniti,
    KagitOzeti,
    OkunanSoru,
    Sayfa,
    SoruOnayIstegi,
)

API_ONEKI = "/api/v1"

BULUNAMADI_MESAJI = "Aradığınız kayıt bulunamadı."
OZGUN_SILINDI_MESAJI = "Özgün dosyanın saklama süresi dolduğu için silindi. Kâğıdı yeniden yükleyin."
UYARLANIYOR_MESAJI = "Uyarlama sürerken soru metni değiştirilemez. Uyarlama bitince yeniden deneyin."
SORU_KUMESI_MESAJI = "Kâğıdın bütün soruları gönderilmeli; soru eklenip çıkarılamaz."
BASLIK_MESAJI = "Gönderilen bilgilerde geçersiz alan var: baslik."


# --- Depo ------------------------------------------------------------------------------------


def _kagidi_bul(db: Session, ogretmen: Ogretmen, kagit_id: str) -> Kagit:
    kagit = db.scalars(
        select(Kagit).where(Kagit.id == kagit_id, Kagit.ogretmen_id == ogretmen.id)
    ).first()
    if kagit is None:
        raise ApiHatasi(404, "BULUNAMADI", BULUNAMADI_MESAJI)
    return kagit


# --- Yukleme ---------------------------------------------------------------------------------


def yuklenen_dosyayi_oku(akis: BinaryIO) -> bytes:
    """Yuklenen dosyayi sinira kadar okur; asarsa 413 DOSYA_BUYUK."""
    icerik = akis.read(okuyucu.EN_FAZLA_BAYT + 1)
    okuyucu.boyutu_denetle(len(icerik))
    return icerik


def _sayfalari_kur(kagit_id: str, okuma: OkumaSonucu, soru_kimlikleri: dict[int, str]) -> list[dict]:
    sayfalar: list[dict] = []
    sayac = 0
    for s in okuma.sayfalar:
        parcalar: list[dict] = []
        for p in s.parcalar:
            sayac += 1
            parca: dict = {"id": f"p{sayac}", "tur": p.tur}
            if p.tur == "soru":
                parca["soru_id"] = soru_kimlikleri[p.soru_sira]
            parca.update(
                x_mm=p.x_mm, y_mm=p.y_mm, genislik_mm=p.genislik_mm, yukseklik_mm=p.yukseklik_mm
            )
            if p.tur == "soru":
                parca["ozgun_punto"] = p.ozgun_punto
            parca["sabit"] = p.sabit
            parcalar.append(parca)
        sayfa = {
            "no": s.no,
            "genislik_mm": s.genislik_mm,
            "yukseklik_mm": s.yukseklik_mm,
            "gorsel": f"{API_ONEKI}/kagitlar/{kagit_id}/sayfalar/{s.no}",
            "parcalar": parcalar,
        }
        # Sozlesmeye uymayan sayfa kaydedilmez.
        Sayfa.model_validate(sayfa)
        sayfalar.append(sayfa)
    return sayfalar


def _yanit(kagit: Kagit, elle_kontrol: dict[str, bool] | None = None) -> KagitOlusturmaYaniti:
    elle_kontrol = elle_kontrol or {}
    return KagitOlusturmaYaniti(
        kagit=KagitBilgisi(
            id=kagit.id,
            baslik=kagit.baslik,
            sinif=kagit.sinif,
            ders=kagit.ders,
            kaynak=kagit.kaynak,
            durum=kagit.durum,
            ozgun_silinme=kagit.ozgun_silinme,
        ),
        sayfalar=[Sayfa.model_validate(s) for s in kagit.sayfalar] if kagit.sayfalar else None,
        sorular=[
            OkunanSoru(
                id=s.id,
                sira=s.sira,
                etiket=s.etiket,
                asil_metin=s.asil_metin,
                siklar=s.siklar,
                atla=s.atla,
                elle_kontrol=elle_kontrol.get(s.id, False),
                cevap_hesaplanamaz=kural.cevap_hesaplanamaz_mi(s.asil_metin),
            )
            for s in sorted(kagit.sorular, key=lambda s: s.sira)
        ],
    )


def kagit_olustur(
    db: Session,
    ayarlar: Ayarlar,
    ogretmen: Ogretmen,
    dosya_adi: str | None,
    icerik: bytes,
    baslik: str,
    sinif: int,
) -> KagitOlusturmaYaniti:
    """Dosyayi okur, sorulari ve parcalari kaydeder, ozgun dosyayi saklar."""
    baslik = baslik.strip()
    if not baslik or len(baslik) > 100:
        raise ApiHatasi(422, "GECERSIZ_ALAN", BASLIK_MESAJI)
    okuyucu.boyutu_denetle(len(icerik))
    tur = okuyucu.dosya_turunu_bul(dosya_adi, icerik)
    okuma = okuyucu.dosyayi_oku(icerik, tur)

    kagit_id = uuid4_metni()
    soru_kimlikleri = {s.sira: uuid4_metni() for s in okuma.sorular}
    elle_kontrol = {soru_kimlikleri[s.sira]: s.elle_kontrol for s in okuma.sorular}
    # Word kaynakli kagitta sayfa parcasi yoktur: sayfalar null (docs/11, bolum 4).
    sayfalar = _sayfalari_kur(kagit_id, okuma, soru_kimlikleri) or None

    veri = ayarlar.veri_klasoru
    ozgun_yol = saklama.dosyalari_yaz(veri, kagit_id, icerik, tur, okuma.goruntuler, okuma.dpi)
    try:
        if okuma.word_eslesme is not None:
            from app.word import servis as word_servis

            word_servis.eslesmeyi_yaz(veri, kagit_id, okuma.word_eslesme, soru_kimlikleri)
        kagit = Kagit(
            id=kagit_id,
            ogretmen_id=ogretmen.id,
            baslik=baslik,
            sinif=sinif,
            ders="matematik",
            kaynak=okuma.kaynak,
            durum="metin_onayi",
            sayfalar=sayfalar,
            ozgun_yol=ozgun_yol,
            ozgun_silinme=simdi_utc() + ayarlar.ozgun_suresi,
        )
        for s in okuma.sorular:
            kagit.sorular.append(
                Soru(
                    id=soru_kimlikleri[s.sira],
                    sira=s.sira,
                    etiket=s.etiket,
                    asil_metin=s.asil_metin,
                    siklar=s.siklar,
                    # Guvenilir okunamayan soru degismeden baslar; ogretmen isterse acar.
                    atla=s.elle_kontrol,
                )
            )
        db.add(kagit)
        db.commit()
    except BaseException:
        db.rollback()
        saklama.klasoru_sil(veri, kagit_id)
        raise
    return _yanit(kagit, elle_kontrol)


# --- Liste -----------------------------------------------------------------------------------


def kagitlari_listele(db: Session, ogretmen: Ogretmen) -> KagitListesiYaniti:
    soru_sayisi = (
        select(func.count(Soru.id)).where(Soru.kagit_id == Kagit.id).correlate(Kagit).scalar_subquery()
    )
    ogrenci_sayisi = (
        select(func.count(func.distinct(UyarlanmisKagit.ogrenci_id)))
        .where(UyarlanmisKagit.kagit_id == Kagit.id)
        .correlate(Kagit)
        .scalar_subquery()
    )
    satirlar = db.execute(
        select(Kagit, soru_sayisi, ogrenci_sayisi)
        .where(Kagit.ogretmen_id == ogretmen.id)
        .order_by(Kagit.olusturma.desc(), Kagit.id.desc())
    ).all()
    return KagitListesiYaniti(
        kagitlar=[
            KagitOzeti(
                id=k.id,
                baslik=k.baslik,
                sinif=k.sinif,
                ders=k.ders,
                kaynak=k.kaynak,
                durum=k.durum,
                soru_sayisi=ss or 0,
                ogrenci_sayisi=os_ or 0,
                olusturma=k.olusturma,
            )
            for k, ss, os_ in satirlar
        ]
    )


# --- Metin onayi -----------------------------------------------------------------------------


def sorulari_onayla(
    db: Session, ogretmen: Ogretmen, kagit_id: str, istek: SoruOnayIstegi
) -> KagitOlusturmaYaniti:
    """Butun sorularin metnini ve ``atla`` degerini kaydeder; durum ``metin_onaylandi`` olur.

    Metin veya ``atla`` degisirse kagidin butun uyarlanmis kagitlari silinir.
    """
    kagit = _kagidi_bul(db, ogretmen, kagit_id)
    if kagit.durum == "uyarlaniyor":
        raise ApiHatasi(409, "UYARLANIYOR", UYARLANIYOR_MESAJI)
    sorular = {s.id: s for s in kagit.sorular}
    gelen = {s.id: s for s in istek.sorular}
    if set(gelen) != set(sorular):
        raise ApiHatasi(422, "GECERSIZ_ALAN", SORU_KUMESI_MESAJI)

    degisti = False
    for soru_id, yeni in gelen.items():
        soru = sorular[soru_id]
        if soru.asil_metin != yeni.asil_metin or soru.atla != yeni.atla:
            degisti = True
            soru.asil_metin = yeni.asil_metin
            soru.atla = yeni.atla
            # Hesaplanmis islem/cevap eski metne aitti.
            soru.asil_islem = None
            soru.asil_cevap = None
    if degisti:
        kagit.uyarlanmis_kagitlar.clear()
    if degisti or kagit.durum == "metin_onayi":
        kagit.durum = "metin_onaylandi"
    db.commit()
    db.refresh(kagit)
    return _yanit(kagit)


# --- Sayfa goruntusu -------------------------------------------------------------------------


def sayfa_goruntusu(db: Session, ayarlar: Ayarlar, ogretmen: Ogretmen, kagit_id: str, no: int) -> Path:
    """Temizlenmis sayfa PNG'sinin yolu. Ozgun silindiyse 410 OZGUN_SILINDI."""
    kagit = _kagidi_bul(db, ogretmen, kagit_id)
    veri = ayarlar.veri_klasoru
    if kagit.ozgun_yol is not None and saklama.suresi_doldu_mu(kagit):
        saklama.ozgunu_sil(db, veri, kagit)
        db.commit()
    if kagit.ozgun_yol is None:
        if kagit.ozgun_silinme is not None:
            raise ApiHatasi(410, "OZGUN_SILINDI", OZGUN_SILINDI_MESAJI)
        raise ApiHatasi(404, "BULUNAMADI", BULUNAMADI_MESAJI)
    sayfa_sayisi = len(kagit.sayfalar or [])
    if not 1 <= no <= sayfa_sayisi:
        raise ApiHatasi(404, "BULUNAMADI", BULUNAMADI_MESAJI)
    yol = saklama.sayfa_dosyasi(veri, kagit.id, no)
    if not yol.is_file():
        raise ApiHatasi(410, "OZGUN_SILINDI", OZGUN_SILINDI_MESAJI)
    return yol
