"""İşaretlerden ayar önerisi uçları (docs/11-ornek-json.md bölüm 6 ve 12).

Router yalnızca isteği alır ve yanıtı kurar; kurallar `app.oneri` içindedir.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import guvenlik
from app.db import db_oturumu
from app.modeller import Ogretmen
from app.oneri import servis
from app.semalar import OneriIstegi, OneriKarariIstegi, OneriKarariYaniti, OneriYaniti

router = APIRouter(prefix="/uyarlanmis-kagitlar", tags=["oneri"])


@router.post("/{uk_id}/cozum/oneri", response_model=OneriYaniti)
def oneri_al(
    uk_id: str,
    istek: OneriIstegi,
    ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen),
    db: Session = Depends(db_oturumu),
) -> OneriYaniti:
    return OneriYaniti.model_validate(servis.oneri_al(db, ogretmen, uk_id, list(istek.isaretler)))


@router.post("/{uk_id}/cozum/oneri/karar", response_model=OneriKarariYaniti)
def oneri_karari(
    uk_id: str,
    istek: OneriKarariIstegi,
    ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen),
    db: Session = Depends(db_oturumu),
) -> OneriKarariYaniti:
    return OneriKarariYaniti.model_validate(servis.oneri_karari(db, ogretmen, uk_id, istek.kabul))
