"""PaddleOCR sarmalayicisi (istege bagli bagimlilik).

- Tanima modeli KESIN ``latin_PP-OCRv5_mobile_rec``: eski latin modeli s, g ve I (noktali)
  harflerini uretemez; varsayilan modele guvenilmez.
- Belge yonu, egrilik duzeltme ve satir yonu alt modelleri kapali; duzeltmeyi goruntu.py yapar.
- Motor tembel kurulur, tek ornektir ve bir kilitle korunur (PaddleOCR tahmini is parcacigi
  guvenli degildir). Goruntu hicbir dis servise gonderilmez; ilk kurulumda yalnizca model
  dosyalari indirilir.
"""

from __future__ import annotations

import importlib.util
import logging
import os
import threading
import unicodedata
from typing import Any

import cv2
import numpy as np

from app.girdi.tipler import VARSAYILAN_DPI, Kutu, MetinSatiri
from app.semalar import ApiHatasi

TANIMA_MODELI = "latin_PP-OCRv5_mobile_rec"
ALGILAMA_MODELI = "PP-OCRv5_mobile_det"
OCR_YOK_MESAJI = "Sunucuda OCR kurulu değil; metin içeren PDF yükleyin."

# Bu araligin disindaki dpi'lerde goruntu OCR icin 300 dpi'ye olceklenir.
_EN_AZ_DPI = 200
_EN_FAZLA_DPI = 400
# Bu guvenin altindaki tanimalar atilir.
_EN_AZ_GUVEN = 0.3

gunluk = logging.getLogger(__name__)

_kilit = threading.Lock()
_motor: Any | None = None


def ocr_kullanilabilir() -> bool:
    """paddleocr ve paddle kurulu mu (agir ice aktarma yapmadan)."""
    try:
        return importlib.util.find_spec("paddleocr") is not None and importlib.util.find_spec("paddle") is not None
    except (ImportError, ValueError):
        return False


def _ocr_yok() -> ApiHatasi:
    return ApiHatasi(422, "OKUNAMADI", OCR_YOK_MESAJI)


def _motoru_kur() -> Any:
    # Model kaynagi baglanti denetimini atla (yalnizca indirme kaynagi secimi; veri gitmez).
    os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
    from paddleocr import PaddleOCR

    return PaddleOCR(
        text_recognition_model_name=TANIMA_MODELI,
        text_detection_model_name=ALGILAMA_MODELI,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        # Sayfayi kucultmeden algila: 300 dpi'de kucuk yazi kaybolmasin.
        text_det_limit_type="min",
        text_det_limit_side_len=64,
        # paddlepaddle 3.3 oneDNN (mkldnn) yolunda PIR hatasi var (NotImplementedError); kapali.
        enable_mkldnn=False,
    )


def _motoru_al() -> Any:
    """Kilit tutulurken cagrilir."""
    global _motor
    if _motor is None:
        if not ocr_kullanilabilir():
            raise _ocr_yok()
        try:
            _motor = _motoru_kur()
        except ApiHatasi:
            raise
        except Exception as hata:
            gunluk.exception("PaddleOCR kurulamadi")
            raise _ocr_yok() from hata
    return _motor


def _poligondan_kutu(poligon: Any, olcek: float) -> Kutu | None:
    noktalar = np.asarray(poligon, dtype=np.float32).reshape(-1, 2)
    if noktalar.size == 0:
        return None
    x0, y0 = noktalar.min(axis=0) / olcek
    x1, y1 = noktalar.max(axis=0) / olcek
    if x1 <= x0 or y1 <= y0:
        return None
    return Kutu(float(x0), float(y0), float(x1), float(y1))


def _sonuc_alani(sonuc: Any, ad: str) -> Any:
    try:
        return sonuc[ad]
    except (KeyError, TypeError, IndexError):
        return getattr(sonuc, ad, None)


def sonuclari_cevir(sonuclar: Any, olcek: float = 1.0) -> list[MetinSatiri]:
    """PaddleOCR 3.x predict ciktisini MetinSatiri listesine cevirir (piksel)."""
    satirlar: list[MetinSatiri] = []
    for sonuc in sonuclar or []:
        metinler = _sonuc_alani(sonuc, "rec_texts") or []
        guvenler = _sonuc_alani(sonuc, "rec_scores")
        poligonlar = _sonuc_alani(sonuc, "rec_polys")
        if poligonlar is None:
            poligonlar = _sonuc_alani(sonuc, "dt_polys")
        if poligonlar is None:
            continue
        guvenler = list(guvenler) if guvenler is not None else [1.0] * len(metinler)
        for metin, guven, poligon in zip(metinler, guvenler, poligonlar):
            metin = unicodedata.normalize("NFC", str(metin)).strip()
            if not metin or float(guven) < _EN_AZ_GUVEN:
                continue
            kutu = _poligondan_kutu(poligon, olcek)
            if kutu is None:
                continue
            satirlar.append(MetinSatiri(metin=metin, kutu=kutu, guven=float(min(1.0, max(0.0, guven)))))
    return satirlar


def yuklu_tanima_modeli() -> str:
    """Motoru (gerekirse) kurar ve gercekten yuklenen tanima modelinin adini dondurur."""
    with _kilit:
        motor = _motoru_al()
    return str(motor.paddlex_pipeline.text_rec_model.model_name)


def satirlari_oku(goruntu: np.ndarray, dpi: int) -> list[MetinSatiri]:
    """Gri (veya BGR) sayfa goruntusundeki satirlari okur. Kutular verilen goruntunun pikselidir.

    OCR kurulu degilse ApiHatasi(422, OKUNAMADI, OCR_YOK_MESAJI).
    """
    if goruntu.ndim == 2:
        renkli = cv2.cvtColor(goruntu, cv2.COLOR_GRAY2BGR)
    else:
        renkli = goruntu
    olcek = 1.0
    if dpi and not (_EN_AZ_DPI <= dpi <= _EN_FAZLA_DPI):
        olcek = VARSAYILAN_DPI / dpi
        yontem = cv2.INTER_AREA if olcek < 1 else cv2.INTER_CUBIC
        renkli = cv2.resize(renkli, None, fx=olcek, fy=olcek, interpolation=yontem)
    renkli = np.ascontiguousarray(renkli)
    with _kilit:
        motor = _motoru_al()
        try:
            sonuclar = motor.predict(renkli)
        except Exception as hata:
            gunluk.exception("OCR calismadi")
            raise ApiHatasi(422, "OKUNAMADI", "Sayfa okunamadı. Daha aydınlık ve düz çekin.") from hata
    return sonuclari_cevir(sonuclar, olcek)
