"""Uyarlanmış kâğıdın Word çıktısı (docs/11-ornek-json.md bölüm 11).

Router yalnızca isteği alır ve yanıtı kurar; kurallar ``app.word.servis`` içindedir.
"""

from __future__ import annotations

from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app import guvenlik
from app.db import db_oturumu
from app.modeller import Ogretmen
from app.word import servis

router = APIRouter(prefix="/uyarlanmis-kagitlar", tags=["word"])

DOCX_TURU = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@router.get(
    "/{uyarlanmis_kagit_id}/word",
    response_class=Response,
    responses={200: {"content": {DOCX_TURU: {}}}},
)
def word_indir(
    request: Request,
    uyarlanmis_kagit_id: str,
    ogretmen: Annotated[Ogretmen, Depends(guvenlik.aktif_ogretmen)],
    db: Annotated[Session, Depends(db_oturumu)],
) -> Response:
    ad, icerik = servis.word_dosyasi(db, request.app.state.ayarlar, ogretmen, uyarlanmis_kagit_id)
    return Response(
        content=icerik,
        media_type=DOCX_TURU,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(ad)}",
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
