"""Fotograf hazirlama (duzlestirme, golge) ve PDF metin katmani (OCR gerekmez)."""

from __future__ import annotations

import numpy as np
import pytest

from app.girdi import goruntu, pdf
from app.girdi.tipler import VARSAYILAN_DPI
from app.semalar import ApiHatasi

from .ornek_kagit import (
    CEVIZ_SATIRLARI,
    ceviz_goruntusu,
    ceviz_pdf,
    fotograf_uret,
    golgeli_tarama,
    jpg_bayt,
    metinsiz_pdf,
    png_bayt,
)


def _cizgi_yeri(gri: np.ndarray) -> tuple[int, int]:
    """Iki satirlik soru metninin murekkep kutusunun sol-ust kosesi (piksel)."""
    maske = gri < 128
    ys, xs = np.nonzero(maske[300:800, :])
    return int(xs.min()), int(ys.min()) + 300


def test_egik_golgeli_fotograf_duzlesir_ve_zemin_beyaz_olur():
    duz = ceviz_goruntusu(baslik=False)
    foto, _koseler = fotograf_uret(duz, golge=0.45)
    temiz, dpi = goruntu.fotografi_hazirla(jpg_bayt(foto))
    assert dpi == VARSAYILAN_DPI
    # A4 olcusunde (300 dpi) duz sayfa.
    assert temiz.shape == (goruntu.a4_piksel()[1], goruntu.a4_piksel()[0])
    # Zemin beyaz: yazisiz bolgelerin neredeyse tamami 240'in ustunde (golge gitti).
    zemin = temiz[1200:3000, 200:2200]
    assert np.mean(zemin > 240) > 0.995
    # Yazi koyu kaldi ve yerine yakin (kagit kenarindan ~2 mm fark olabilir).
    assert np.count_nonzero(temiz < 128) > 0.5 * np.count_nonzero(duz < 128)
    x, y = _cizgi_yeri(temiz)
    bx, by = _cizgi_yeri(duz)
    assert abs(x - bx) < 60 and abs(y - by) < 60


def test_kagit_kenari_olmayan_golgeli_tarama_temizlenir():
    duz = ceviz_goruntusu(baslik=False)
    tarama = golgeli_tarama(duz, golge=0.55)
    temiz, _ = goruntu.fotografi_hazirla(png_bayt(tarama))
    assert np.mean(temiz[1200:3000, 200:2200] > 240) > 0.995
    assert np.count_nonzero(temiz < 128) > 0.6 * np.count_nonzero(duz < 128)


@pytest.mark.parametrize(
    "icerik",
    [
        png_bayt(np.full((1200, 900), 20, np.uint8)),  # cok karanlik
        png_bayt(np.full((1200, 900), 255, np.uint8)),  # bos
        png_bayt(np.full((100, 80), 128, np.uint8)),  # cok kucuk
        b"\x89PNG\r\n\x1a\nbozuk",
    ],
)
def test_okunamayan_fotograf_422(icerik):
    with pytest.raises(ApiHatasi) as hata:
        goruntu.fotografi_hazirla(icerik)
    assert (hata.value.durum, hata.value.kod, hata.value.mesaj) == (422, "OKUNAMADI", "Daha aydınlık ve düz çekin.")


def test_pdf_metin_katmani_kelime_ve_yerleriyle_okunur():
    sayfalar = pdf.pdf_sayfalari(ceviz_pdf(baslik=False))
    assert len(sayfalar) == 1
    sayfa = sayfalar[0]
    assert sayfa.dpi == 300 and sayfa.goruntu.shape == (3508, 2481)
    assert sayfa.satirlar is not None
    sirali = sorted(sayfa.satirlar, key=lambda k: (round(k.kutu.y0 / 40), k.kutu.x0))
    assert [k.metin for k in sirali] == " ".join(CEVIZ_SATIRLARI).split()
    # Kelime kutulari goruntudeki murekkebin uzerinde.
    for k in sayfa.satirlar:
        kutu = k.kutu
        parca = sayfa.goruntu[int(kutu.y0) : int(kutu.y1), int(kutu.x0) : int(kutu.x1)]
        assert (parca < 128).any()


def test_metinsiz_pdf_ocr_icin_isaretlenir():
    sayfalar = pdf.pdf_sayfalari(metinsiz_pdf([ceviz_goruntusu()]))
    assert sayfalar[0].satirlar is None
    assert sayfalar[0].goruntu.shape[0] > 3000


def test_bozuk_pdf_422():
    with pytest.raises(ApiHatasi) as hata:
        pdf.pdf_sayfalari(b"%PDF-1.7\nbozuk")
    assert (hata.value.durum, hata.value.kod) == (422, "OKUNAMADI")
