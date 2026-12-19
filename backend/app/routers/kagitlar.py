"""Kagit girisi uclari (docs/11-ornek-json.md bolum 10).

Router yalnizca istegi alir ve yaniti kurar; kurallar ``app.girdi.servis`` icindedir.
``GET /kagitlar/{id}`` burada degildir (#7).

Router yasam dongusu, suresi dolan ozgun dosyalari acilista ve periyodik olarak siler;
FastAPI ``include_router`` ile bu yasam dongusunu uygulamaya ekler.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app import guvenlik
from app.db import db_oturumu
from app.girdi import okuyucu, saklama, servis
from app.modeller import Ogretmen
from app.semalar import KagitListesiYaniti, KagitOlusturmaYaniti, SoruOnayIstegi

router = APIRouter(prefix="/kagitlar", tags=["kagitlar"], lifespan=saklama.temizlik_yasam_dongusu)

# Cok parcali govdenin ek baslik payi.
_GOVDE_SINIRI = okuyucu.EN_FAZLA_BAYT + 1024 * 1024


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=KagitOlusturmaYaniti,
    max_body_size=_GOVDE_SINIRI,
)
def kagit_yukle(
    request: Request,
    dosya: Annotated[UploadFile, File()],
    baslik: Annotated[str, Form(min_length=1, max_length=300)],
    sinif: Annotated[int, Form(ge=1, le=12)],
    ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen),
    db: Session = Depends(db_oturumu),
) -> KagitOlusturmaYaniti:
    icerik = servis.yuklenen_dosyayi_oku(dosya.file)
    return servis.kagit_olustur(
        db, request.app.state.ayarlar, ogretmen, dosya.filename, icerik, baslik, sinif
    )


@router.get("", response_model=KagitListesiYaniti)
def kagitlari_listele(
    ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen),
    db: Session = Depends(db_oturumu),
) -> KagitListesiYaniti:
    return servis.kagitlari_listele(db, ogretmen)


@router.put("/{kagit_id}/sorular", response_model=KagitOlusturmaYaniti)
def sorulari_onayla(
    kagit_id: str,
    istek: SoruOnayIstegi,
    ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen),
    db: Session = Depends(db_oturumu),
) -> KagitOlusturmaYaniti:
    return servis.sorulari_onayla(db, ogretmen, kagit_id, istek)


@router.get(
    "/{kagit_id}/sayfalar/{no}",
    response_class=FileResponse,
    responses={200: {"content": {"image/png": {}}}},
)
def sayfa_goruntusu(
    request: Request,
    kagit_id: str,
    no: int,
    ogretmen: Ogretmen = Depends(guvenlik.aktif_ogretmen),
    db: Session = Depends(db_oturumu),
) -> FileResponse:
    yol = servis.sayfa_goruntusu(db, request.app.state.ayarlar, ogretmen, kagit_id, no)
    return FileResponse(yol, media_type="image/png", headers={"Cache-Control": "private, no-store"})
