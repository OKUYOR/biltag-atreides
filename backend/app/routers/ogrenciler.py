"""Öğrenci uçları (docs/11-ornek-json.md bölüm 9).

Router yalnızca isteği alır ve yanıtı kurar; kurallar ``app.ogrenci.servis`` içindedir.
"""

from __future__ import annotations

from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile, status
from sqlalchemy.orm import Session

from app import guvenlik
from app.db import db_oturumu
from app.modeller import Ogretmen
from app.ogrenci import bep, servis
from app.semalar import (
    AyarGuncellemeIstegi,
    BepYaniti,
    OgrenciGuncellemeIstegi,
    OgrenciListesiYaniti,
    OgrenciOlusturmaIstegi,
    OgrenciYaniti,
)

router = APIRouter(prefix="/ogrenciler", tags=["ogrenciler"])

# Çok parçalı gövdenin ek başlık payı.
_GOVDE_SINIRI = bep.EN_FAZLA_BAYT + 1024 * 1024

Aktif = Annotated[Ogretmen, Depends(guvenlik.aktif_ogretmen)]
Db = Annotated[Session, Depends(db_oturumu)]


@router.get("", response_model=OgrenciListesiYaniti)
def ogrencileri_listele(ogretmen: Aktif, db: Db) -> OgrenciListesiYaniti:
    return servis.listele(db, ogretmen)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=OgrenciYaniti)
def ogrenci_ekle(istek: OgrenciOlusturmaIstegi, ogretmen: Aktif, db: Db) -> OgrenciYaniti:
    return servis.olustur(db, ogretmen, istek)


@router.get("/{ogrenci_id}", response_model=OgrenciYaniti)
def ogrenci_detay(ogrenci_id: str, ogretmen: Aktif, db: Db) -> OgrenciYaniti:
    return servis.ogrenci_yaniti(servis.ogrenciyi_bul(db, ogretmen, ogrenci_id))


@router.patch("/{ogrenci_id}", response_model=OgrenciYaniti)
def ogrenci_duzenle(
    ogrenci_id: str, istek: OgrenciGuncellemeIstegi, ogretmen: Aktif, db: Db
) -> OgrenciYaniti:
    return servis.guncelle(db, ogretmen, ogrenci_id, istek)


@router.delete("/{ogrenci_id}", status_code=status.HTTP_204_NO_CONTENT)
def ogrenci_sil(request: Request, ogrenci_id: str, ogretmen: Aktif, db: Db) -> Response:
    servis.sil(db, request.app.state.ayarlar, ogretmen, ogrenci_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/{ogrenci_id}/ayarlar", response_model=OgrenciYaniti)
def ayarlari_degistir(
    ogrenci_id: str, istek: AyarGuncellemeIstegi, ogretmen: Aktif, db: Db
) -> OgrenciYaniti:
    return servis.ayarlari_guncelle(db, ogretmen, ogrenci_id, istek)


@router.post(
    "/{ogrenci_id}/bep",
    status_code=status.HTTP_201_CREATED,
    response_model=BepYaniti,
    max_body_size=_GOVDE_SINIRI,
)
def bep_yukle(
    request: Request,
    ogrenci_id: str,
    dosya: Annotated[UploadFile, File()],
    ogretmen: Aktif,
    db: Db,
) -> BepYaniti:
    icerik = dosya.file.read(bep.EN_FAZLA_BAYT + 1)
    return servis.bep_yukle(db, request.app.state.ayarlar, ogretmen, ogrenci_id, dosya.filename, icerik)


@router.get(
    "/{ogrenci_id}/bep",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}, "application/octet-stream": {}}}},
)
def bep_indir(request: Request, ogrenci_id: str, ogretmen: Aktif, db: Db) -> Response:
    dosya_adi, icerik = servis.bep_indir(db, request.app.state.ayarlar, ogretmen, ogrenci_id)
    return Response(
        content=icerik,
        media_type=bep.icerik_turu(dosya_adi),
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(dosya_adi)}",
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.delete("/{ogrenci_id}/bep", status_code=status.HTTP_204_NO_CONTENT)
def bep_sil(request: Request, ogrenci_id: str, ogretmen: Aktif, db: Db) -> Response:
    servis.bep_sil(db, request.app.state.ayarlar, ogretmen, ogrenci_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
