"""Uyarlama ve onay uçları (docs/11-ornek-json.md bölüm 4, 5, 11, 13).

Router yalnızca isteği alır ve yanıtı kurar; kurallar `app.uyarlama.hat` içindedir.
"""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, Request, status
from sqlalchemy.orm import Session

from app import guvenlik
from app.db import db_oturumu
from app.modeller import Ogretmen
from app.semalar import (
    BaskiYaniti,
    ElleDuzeltmeIstegi,
    GidenVeriYaniti,
    KagitSonucuYaniti,
    OnayYaniti,
    UyarlaIstegi,
    UyarlanmisSoruYaniti,
    UyarlaYaniti,
)
from app.uyarlama import hat

router = APIRouter(tags=["uyarlama"])


@router.post(
    "/kagitlar/{kagit_id}/uyarla",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=UyarlaYaniti,
)
def uyarla(
    kagit_id: str,
    istek: UyarlaIstegi,
    request: Request,
    arka_plan: BackgroundTasks,
    ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen),
    db: Session = Depends(db_oturumu),
) -> UyarlaYaniti:
    durum = request.app.state
    is_ = hat.uyarlama_baslat(
        db, ogretmen, kagit_id, istek.ogrenci_idleri, lambda: hat.saglayici_kur(durum)
    )
    arka_plan.add_task(hat.uyarlama_isi, durum.oturum_fabrikasi, is_)
    return UyarlaYaniti(kagit_id=kagit_id, durum="uyarlaniyor")


@router.get("/kagitlar/{kagit_id}", response_model=KagitSonucuYaniti)
def kagit_sonucu(
    kagit_id: str,
    request: Request,
    ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen),
    db: Session = Depends(db_oturumu),
) -> KagitSonucuYaniti:
    uretim = hat.uretim_bilgisi(request.app.state)
    return KagitSonucuYaniti.model_validate(hat.kagit_sonucu(db, ogretmen, kagit_id, uretim))


@router.patch("/uyarlanmis-sorular/{us_id}", response_model=UyarlanmisSoruYaniti)
def elle_duzelt(
    us_id: str,
    istek: ElleDuzeltmeIstegi,
    request: Request,
    ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen),
    db: Session = Depends(db_oturumu),
) -> UyarlanmisSoruYaniti:
    sonuc = hat.elle_duzelt(db, ogretmen, us_id, list(istek.cumleler), request.app.state)
    return UyarlanmisSoruYaniti.model_validate(sonuc)


@router.post("/uyarlanmis-sorular/{us_id}/yeniden-uret", response_model=UyarlanmisSoruYaniti)
def yeniden_uret(
    us_id: str,
    request: Request,
    ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen),
    db: Session = Depends(db_oturumu),
) -> UyarlanmisSoruYaniti:
    return UyarlanmisSoruYaniti.model_validate(hat.yeniden_uret(db, ogretmen, us_id, request.app.state))


@router.post("/uyarlanmis-sorular/{us_id}/asli-kullan", response_model=UyarlanmisSoruYaniti)
def asli_kullan(
    us_id: str,
    ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen),
    db: Session = Depends(db_oturumu),
) -> UyarlanmisSoruYaniti:
    return UyarlanmisSoruYaniti.model_validate(hat.asli_kullan(db, ogretmen, us_id))


@router.post("/uyarlanmis-kagitlar/{uk_id}/onay", response_model=OnayYaniti)
def onayla(
    uk_id: str,
    ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen),
    db: Session = Depends(db_oturumu),
) -> OnayYaniti:
    return OnayYaniti.model_validate(hat.onayla(db, ogretmen, uk_id))


@router.get("/uyarlanmis-kagitlar/{uk_id}/baski", response_model=BaskiYaniti)
def baski(
    uk_id: str,
    ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen),
    db: Session = Depends(db_oturumu),
) -> BaskiYaniti:
    return BaskiYaniti.model_validate(hat.baski(db, ogretmen, uk_id))


@router.get("/giden-veri", response_model=GidenVeriYaniti)
def giden_veri(
    ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen),
    db: Session = Depends(db_oturumu),
) -> GidenVeriYaniti:
    return GidenVeriYaniti.model_validate(hat.giden_veri(db, ogretmen))
