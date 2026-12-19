"""OCR hatti (PaddleOCR). Kurulu degilse yalnizca bu dosya atlanir."""

from __future__ import annotations

import pytest

pytest.importorskip("paddleocr")

from app.girdi import ocr, okuyucu  # noqa: E402

from .denetimler import her_iz_bir_parcada, ustuste_binmez  # noqa: E402
from .ornek_kagit import (  # noqa: E402
    CEVIZ_SORUSU,
    ceviz_pdf,
    ceviz_png,
)

CEVIZ_METNI = CEVIZ_SORUSU.removeprefix("1. ")


def test_tanima_modeli_latin_pp_ocrv5():
    assert ocr.TANIMA_MODELI == "latin_PP-OCRv5_mobile_rec"
    assert ocr.yuklu_tanima_modeli() == "latin_PP-OCRv5_mobile_rec"
    with ocr._kilit:
        parametreler = ocr._motoru_al()._params
    assert parametreler["use_doc_orientation_classify"] is False
    assert parametreler["use_doc_unwarping"] is False
    assert parametreler["use_textline_orientation"] is False


def test_motor_tek_ornek():
    with ocr._kilit:
        bir = ocr._motoru_al()
        iki = ocr._motoru_al()
    assert bir is iki


def test_ceviz_sorusu_pdf_ve_png_ayni_metni_verir():
    pdf_sonucu = okuyucu.dosyayi_oku(ceviz_pdf(), "pdf")
    png_sonucu = okuyucu.dosyayi_oku(ceviz_png(), "png")
    assert [(s.etiket, s.asil_metin) for s in pdf_sonucu.sorular] == [("1.", CEVIZ_METNI)]
    assert [(s.etiket, s.asil_metin) for s in png_sonucu.sorular] == [("1.", CEVIZ_METNI)]
    assert png_sonucu.sorular[0].elle_kontrol is False
    assert (pdf_sonucu.kaynak, png_sonucu.kaynak) == ("pdf", "fotograf")
    # Soru parcasi ayni yerde (PNG ayni sayfanin 300 dpi goruntusu).
    pdf_soru = [p for p in pdf_sonucu.sayfalar[0].parcalar if p.tur == "soru"]
    png_soru = [p for p in png_sonucu.sayfalar[0].parcalar if p.tur == "soru"]
    assert len(pdf_soru) == len(png_soru) == 1
    for alan in ("x_mm", "y_mm", "genislik_mm", "yukseklik_mm"):
        assert getattr(pdf_soru[0], alan) == pytest.approx(getattr(png_soru[0], alan), abs=1.0)
    assert pdf_soru[0].ozgun_punto == pytest.approx(png_soru[0].ozgun_punto, abs=0.5)
    sayfa, goruntu = png_sonucu.sayfalar[0], png_sonucu.goruntuler[0]
    ustuste_binmez(sayfa)
    her_iz_bir_parcada(sayfa, goruntu, png_sonucu.dpi)
