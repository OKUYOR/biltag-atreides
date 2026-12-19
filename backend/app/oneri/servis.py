"""İşaretleri yazar, öneriyi kurar, kararı uygular (docs/11-ornek-json.md bölüm 6 ve 12).

İşaretler yalnızca karar verilene kadar durur; geçmiş tutulmaz (FR-53).
"""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.denetim.metin import cumlelere_bol, kelime_sayisi
from app.modeller import CozumIsareti, Kagit, OgrenciAyarlari, Ogretmen, UyarlanmisKagit, UyarlanmisSoru
from app.semalar import ApiHatasi, OgretmenIsareti
from app.uyarlama.hat import BULUNAMADI, VARSAYILAN_AYARLAR

from .kurallar import Isaret, oner

EKSIK_ISARET = "Her soruyu bir kez doğru, yanlış veya boş diye işaretleyin."
ISARET_YOK = "Önce soruları işaretleyin."


def oneri_al(db: Session, ogretmen: Ogretmen, uk_id: str, isaretler: list[OgretmenIsareti]) -> dict:
    uk = _uk_bul(db, ogretmen, uk_id)
    sonuclar = {i.soru_id: i.sonuc for i in isaretler}
    if sonuclar.keys() != {us.soru_id for us in uk.sorular}:
        raise ApiHatasi(422, "GECERSIZ_ALAN", EKSIK_ISARET)

    _isaretleri_sil(db, uk)
    sorular = sorted(uk.sorular, key=lambda us: us.soru.sira)
    db.add_all(CozumIsareti(uyarlanmis_soru_id=us.id, sonuc=sonuclar[us.soru_id]) for us in sorular)
    db.commit()

    degerler = [Isaret(sonuclar[us.soru_id], _en_uzun_cumle(us)) for us in sorular]
    oneri, mesaj = oner(degerler, *_sinirlar(uk))
    return {
        "uyarlanmis_kagit_id": uk.id,
        "isaretler": [
            {"soru_id": us.soru_id, "sonuc": d.sonuc, "en_uzun_cumle": d.en_uzun}
            for us, d in zip(sorular, degerler)
        ],
        "oneri": oneri,
        "mesaj": mesaj,
        "durum": "ogretmen_onayi_bekliyor",
    }


def oneri_karari(db: Session, ogretmen: Ogretmen, uk_id: str, kabul: bool) -> dict:
    """Öneri saklanan işaretlerden yeniden hesaplanır; istemciden değer alınmaz."""
    uk = _uk_bul(db, ogretmen, uk_id)
    isaretli = db.execute(
        select(UyarlanmisSoru, CozumIsareti.sonuc)
        .join(CozumIsareti, CozumIsareti.uyarlanmis_soru_id == UyarlanmisSoru.id)
        .where(UyarlanmisSoru.uyarlanmis_kagit_id == uk.id)
    ).all()
    if not isaretli:
        raise ApiHatasi(409, "ISARET_YOK", ISARET_YOK)

    oneri, _ = oner([Isaret(sonuc, _en_uzun_cumle(us)) for us, sonuc in isaretli], *_sinirlar(uk))
    uygulanir = kabul and oneri is not None
    ayarlar = uk.ogrenci.ayarlar
    if uygulanir:
        if ayarlar is None:  # ayar satırı olmayan öğrenci varsayılanlarla başlar
            ayarlar = uk.ogrenci.ayarlar = OgrenciAyarlari(**VARSAYILAN_AYARLAR)
        ayarlar.max_kelime = oneri["onerilen"]
    _isaretleri_sil(db, uk)
    db.commit()
    return {
        "durum": "kabul_edildi" if uygulanir else "reddedildi",
        "ayarlar": {
            ad: getattr(ayarlar, ad) if ayarlar is not None else varsayilan
            for ad, varsayilan in VARSAYILAN_AYARLAR.items()
        },
    }


def _uk_bul(db: Session, ogretmen: Ogretmen, uk_id: str) -> UyarlanmisKagit:
    uk = db.scalars(
        select(UyarlanmisKagit)
        .join(Kagit, UyarlanmisKagit.kagit_id == Kagit.id)
        .where(UyarlanmisKagit.id == uk_id, Kagit.ogretmen_id == ogretmen.id)
    ).first()
    if uk is None:
        raise ApiHatasi(404, "BULUNAMADI", BULUNAMADI)
    return uk


def _sinirlar(uk: UyarlanmisKagit) -> tuple[int, int]:
    """(kâğıdın üretildiği sınır, öğrencinin şu anki sınırı)."""
    sinir = uk.ayarlar["max_kelime"]
    ayarlar = uk.ogrenci.ayarlar
    return sinir, ayarlar.max_kelime if ayarlar is not None else VARSAYILAN_AYARLAR["max_kelime"]


def _en_uzun_cumle(us: UyarlanmisSoru) -> int:
    """Basılan metin satır satır `us.metin`dir; asıl soru kullanıldıysa birkaç cümle olabilir."""
    cumleler = [c for satir in us.metin.split("\n") for c in cumlelere_bol(satir)]
    return max((kelime_sayisi(c) for c in cumleler), default=0)


def _isaretleri_sil(db: Session, uk: UyarlanmisKagit) -> None:
    db.execute(delete(CozumIsareti).where(CozumIsareti.uyarlanmis_soru_id.in_([us.id for us in uk.sorular])))
