"""``GET /uyarlanmis-kagitlar/{id}/word`` kuralları: sahiplik, durumlar, dosyayı üretme.

Sıra belgedeki gibidir (docs/11, bölüm 11): başkasının kaydı 404, onaysız 409
``KAGIT_ONAYSIZ``, Word olmayan 409 ``WORD_DEGIL``, özgün silinmişse 410.
"""

from __future__ import annotations

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ayarlar import Ayarlar
from app.girdi import saklama
from app.modeller import Kagit, Ogretmen, UyarlanmisKagit
from app.semalar import ApiHatasi
from app.word import yazma

ESLESME_DOSYASI = "word-eslesme.json"
ESLESME_SURUMU = 2
"""2: paragraf adreslerine metin kutuları da dahil. 1 ile yazılmış eşleme eski gezintiyle okunur."""
OZGUN_DOSYASI = "ozgun.docx"

BULUNAMADI_MESAJI = "Aradığınız kayıt bulunamadı."
ONAYSIZ_MESAJI = "Önce kâğıdı onaylayın; onaysız kâğıttan Word dosyası alınamaz."
WORD_DEGIL_MESAJI = "Bu kâğıt Word dosyasından gelmedi. PDF çıktısını kullanın."
OZGUN_SILINDI_MESAJI = "Özgün dosyanın saklama süresi dolduğu için silindi. Kâğıdı yeniden yükleyin."


def eslesmeyi_yaz(veri_klasoru, kagit_id: str, okuma_eslesmesi: dict, soru_kimlikleri: dict[int, str]) -> None:
    """Soru sırası yerine soru kimliğiyle anahtarlayıp özgün dosyanın yanına yazar.

    Dosya, özgün klasöründe durur; süre dolunca klasörle birlikte silinir.
    """
    kayit = {
        "surum": ESLESME_SURUMU,
        "paragraf_sayisi": okuma_eslesmesi["paragraf_sayisi"],
        "sorular": {soru_kimlikleri[sira]: bilgi for sira, bilgi in okuma_eslesmesi["sorular"].items()},
    }
    yol = saklama.kagit_klasoru(veri_klasoru, kagit_id) / ESLESME_DOSYASI
    yol.write_text(json.dumps(kayit, ensure_ascii=False), encoding="utf-8")


def _uyarlanmis_kagit(db: Session, ogretmen: Ogretmen, uyarlanmis_kagit_id: str) -> UyarlanmisKagit:
    uk = db.scalars(
        select(UyarlanmisKagit)
        .join(Kagit, Kagit.id == UyarlanmisKagit.kagit_id)
        .where(UyarlanmisKagit.id == uyarlanmis_kagit_id, Kagit.ogretmen_id == ogretmen.id)
    ).first()
    if uk is None:
        raise ApiHatasi(404, "BULUNAMADI", BULUNAMADI_MESAJI)
    return uk


def word_dosyasi(
    db: Session, ayarlar: Ayarlar, ogretmen: Ogretmen, uyarlanmis_kagit_id: str
) -> tuple[str, bytes]:
    """(indirme adı, .docx içeriği). Ad kâğıt başlığı ve sıra numarasıdır; öğrenci adı yoktur."""
    uk = _uyarlanmis_kagit(db, ogretmen, uyarlanmis_kagit_id)
    kagit = uk.kagit
    if uk.durum != "onaylandi":
        raise ApiHatasi(409, "KAGIT_ONAYSIZ", ONAYSIZ_MESAJI)
    if kagit.kaynak != "docx":
        raise ApiHatasi(409, "WORD_DEGIL", WORD_DEGIL_MESAJI)

    veri = ayarlar.veri_klasoru
    if kagit.ozgun_yol is not None and saklama.suresi_doldu_mu(kagit):
        saklama.ozgunu_sil(db, veri, kagit)
        db.commit()
    klasor = saklama.kagit_klasoru(veri, kagit.id)
    ozgun, eslesme_yolu = klasor / OZGUN_DOSYASI, klasor / ESLESME_DOSYASI
    if kagit.ozgun_yol is None or not ozgun.is_file() or not eslesme_yolu.is_file():
        raise ApiHatasi(410, "OZGUN_SILINDI", OZGUN_SILINDI_MESAJI)

    cumleler: dict[str, list[str]] = {}
    for us in uk.sorular:
        soru = us.soru
        # Atlanan veya asıl hâli kullanılan soru özgün hâliyle kalır (/baski'daki degisti=false).
        if soru.atla or us.asli_kullanildi or us.durum != "gecti":
            continue
        cumleler[soru.id] = [c for c in us.metin.split("\n") if c.strip()]

    icerik = yazma.word_olustur(
        ozgun.read_bytes(),
        json.loads(eslesme_yolu.read_text(encoding="utf-8")),
        cumleler,
        uk.ayarlar,
        uk.isaret_no,
    )
    return f"{kagit.baslik}-{uk.isaret_no}.docx", icerik
