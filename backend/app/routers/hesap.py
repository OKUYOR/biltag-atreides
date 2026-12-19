"""Hesap uçları (docs/11-ornek-json.md bölüm 8).

Router yalnızca isteği alır ve yanıtı kurar; iş kuralları ``app.guvenlik``
içindedir.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app import guvenlik
from app.db import db_oturumu
from app.modeller import Ogretmen
from app.semalar import GirisIstegi, KayitIstegi, OgretmenYaniti

router = APIRouter(prefix="/hesap", tags=["hesap"])


def _ogretmen_yaniti(ogretmen: Ogretmen) -> OgretmenYaniti:
    return OgretmenYaniti(id=ogretmen.id, ad=ogretmen.ad, eposta=ogretmen.eposta)


@router.post(
    "/kayit",
    status_code=status.HTTP_201_CREATED,
    response_model=OgretmenYaniti,
    dependencies=[Depends(guvenlik.hiz_siniri("kayit"))],
)
def kayit(istek: KayitIstegi, yanit: Response, db: Session = Depends(db_oturumu)) -> OgretmenYaniti:
    ogretmen = guvenlik.ogretmen_kaydet(db, istek.ad, istek.eposta, istek.parola)
    jeton = guvenlik.oturum_ac(db, ogretmen)
    db.commit()
    guvenlik.oturum_cerezini_yaz(yanit, jeton)
    return _ogretmen_yaniti(ogretmen)


@router.post(
    "/giris",
    response_model=OgretmenYaniti,
    dependencies=[Depends(guvenlik.hiz_siniri("giris"))],
)
def giris(istek: GirisIstegi, yanit: Response, db: Session = Depends(db_oturumu)) -> OgretmenYaniti:
    ogretmen = guvenlik.giris_dogrula(db, istek.eposta, istek.parola)
    jeton = guvenlik.oturum_ac(db, ogretmen)
    db.commit()
    guvenlik.oturum_cerezini_yaz(yanit, jeton)
    return _ogretmen_yaniti(ogretmen)


@router.get("/ben", response_model=OgretmenYaniti)
def ben(ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen)) -> OgretmenYaniti:
    return _ogretmen_yaniti(ogretmen)


@router.post("/cikis", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def cikis(request: Request, db: Session = Depends(db_oturumu)) -> Response:
    # Giriş yoksa da 204 döner (tekrar tekrar çağrılabilir); çerez her durumda silinir.
    guvenlik.oturum_kapat(db, request.cookies.get(guvenlik.CEREZ_ADI))
    db.commit()
    yanit = Response(status_code=status.HTTP_204_NO_CONTENT)
    guvenlik.oturum_cerezini_sil(yanit)
    return yanit
