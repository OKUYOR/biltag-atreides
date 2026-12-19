"""PDF hatti: pypdfium2 ile her sayfayi 300 dpi gri goruntuye cevirir ve metin katmanini okur.

Metin katmani varsa karakter kutulari KELIMELERE (MetinSatiri, piksel) birlestirilir.
Metin katmani yoksa (taranmis PDF) satirlar None doner; OCR'a gitme karari okuyucu.py'dedir.
"""

from __future__ import annotations

import ctypes
import statistics
import unicodedata
from dataclasses import dataclass

import numpy as np
import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c

from app.girdi.tipler import VARSAYILAN_DPI, Kutu, MetinSatiri
from app.semalar import ApiHatasi

PDF_OKUNAMADI_MESAJI = "PDF açılamadı. Dosya bozuk veya parolalı olabilir; yeniden kaydedip yükleyin."
EN_FAZLA_SAYFA = 20
SAYFA_SINIRI_MESAJI = f"PDF en çok {EN_FAZLA_SAYFA} sayfa olabilir."

# Metin katmani sayilmak icin sayfada en az bu kadar okunur karakter olmali.
_EN_AZ_KARAKTER = 10
# Okunur karakterlerin en az bu orani "duzgun" olmali (ozel alan / kontrol karakteri degil).
_EN_AZ_DUZGUN_ORAN = 0.9
# Harf yuksekliginin bu katindan buyuk yatay aralik kelime boslugudur.
_KELIME_ARALIGI = 0.12
# A4 en cok ~ 5 kat buyuklukte sayfa kabul edilir (ozel posterler bellek tuketmesin).
_EN_FAZLA_SAYFA_PT = 3000.0


@dataclass
class PdfSayfasi:
    no: int
    goruntu: np.ndarray
    dpi: int
    satirlar: list[MetinSatiri] | None
    """None: sayfada kullanilabilir metin katmani yok (OCR gerekir)."""


@dataclass(frozen=True)
class _Harf:
    karakter: str
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def yukseklik(self) -> float:
        return self.y1 - self.y0

    @property
    def orta_y(self) -> float:
        return (self.y0 + self.y1) / 2


def _okunamadi() -> ApiHatasi:
    return ApiHatasi(422, "OKUNAMADI", PDF_OKUNAMADI_MESAJI)


def _duzgun_mu(karakter: str) -> bool:
    kategori = unicodedata.category(karakter)
    return not (kategori.startswith("C") or karakter == "\ufffd")


# --- Goruntu -----------------------------------------------------------------------


def _sayfayi_ciz(sayfa: pdfium.PdfPage, dpi: int) -> np.ndarray:
    bitmap = sayfa.render(scale=dpi / 72, grayscale=True, may_draw_forms=True)
    try:
        dizi = np.array(bitmap.to_numpy(), dtype=np.uint8, copy=True)
    finally:
        bitmap.close()
    if dizi.ndim == 3:
        dizi = dizi[:, :, 0]
    return np.ascontiguousarray(dizi)


# --- Metin katmani -----------------------------------------------------------------


def _cihaz_noktasi(sayfa: pdfium.PdfPage, boyut: tuple[int, int], x: float, y: float) -> tuple[int, int]:
    """Sayfa koordinati (pt, sol alt) -> cizilen goruntude piksel (sayfa donmesi dahil)."""
    dx, dy = ctypes.c_int(), ctypes.c_int()
    pdfium_c.FPDF_PageToDevice(sayfa.raw, 0, 0, boyut[0], boyut[1], 0, x, y, ctypes.byref(dx), ctypes.byref(dy))
    return dx.value, dy.value


def _harfleri_oku(sayfa: pdfium.PdfPage, boyut: tuple[int, int]) -> tuple[list[_Harf], int, int]:
    """Doner: (gorunur harfler, okunur karakter sayisi, duzgun karakter sayisi)."""
    metin_sayfasi = sayfa.get_textpage()
    try:
        harfler: list[_Harf] = []
        okunur = duzgun = 0
        for i in range(metin_sayfasi.count_chars()):
            karakter = metin_sayfasi.get_text_range(i, 1)
            if not karakter or karakter.isspace():
                continue
            okunur += 1
            if not all(_duzgun_mu(k) for k in karakter):
                continue
            duzgun += 1
            sol, alt, sag, ust = metin_sayfasi.get_charbox(i, loose=True)
            if sag <= sol or ust <= alt:
                continue
            ax, ay = _cihaz_noktasi(sayfa, boyut, sol, alt)
            bx, by = _cihaz_noktasi(sayfa, boyut, sag, ust)
            x0, x1 = sorted((ax, bx))
            y0, y1 = sorted((ay, by))
            if x1 <= x0 or y1 <= y0:
                continue
            harfler.append(_Harf(karakter, float(x0), float(y0), float(x1), float(y1)))
        return harfler, okunur, duzgun
    finally:
        metin_sayfasi.close()


def harfleri_satirlara_birlestir(harfler: list[_Harf]) -> list[MetinSatiri]:
    """Harf kutularini satirlara toplar ve her satiri KELIMELERE ayirir.

    - Ayni satir: dikey ortalar, satir yuksekliginin yarisindan yakin.
    - Kelime boslugu: harf yuksekliginin ~%12'sinden buyuk yatay aralik.
    Her kelime ayri bir MetinSatiri olur; kelimeleri satira ve sutuna yerlesim.py toplar.
    Boylece dar bir sutun araligi iki sutunun metnini tek satirda birlestirmez.
    """
    if not harfler:
        return []
    # 1) Satir kumeleri: dikey ortaya gore sirala, yakin olanlari topla.
    sirali = sorted(harfler, key=lambda h: (h.orta_y, h.x0))
    kumeler: list[list[_Harf]] = []
    for harf in sirali:
        yerlesti = False
        for kume in reversed(kumeler[-6:]):
            orta = statistics.fmean(h.orta_y for h in kume)
            yukseklik = statistics.median(h.yukseklik for h in kume)
            if abs(harf.orta_y - orta) <= 0.5 * max(yukseklik, harf.yukseklik) * 0.8:
                kume.append(harf)
                yerlesti = True
                break
        if not yerlesti:
            kumeler.append([harf])

    kelimeler: list[MetinSatiri] = []
    for kume in kumeler:
        kume.sort(key=lambda h: h.x0)
        yukseklik = statistics.median(h.yukseklik for h in kume)
        parca: list[_Harf] = [kume[0]]
        for onceki, harf in zip(kume, kume[1:]):
            if harf.x0 - onceki.x1 > _KELIME_ARALIGI * yukseklik:
                kelimeler.append(_satir_yap("".join(h.karakter for h in parca), parca))
                parca = [harf]
                continue
            parca.append(harf)
        kelimeler.append(_satir_yap("".join(h.karakter for h in parca), parca))
    return kelimeler


def _satir_yap(metin: str, harfler: list[_Harf]) -> MetinSatiri:
    kutu = Kutu(
        min(h.x0 for h in harfler),
        min(h.y0 for h in harfler),
        max(h.x1 for h in harfler),
        max(h.y1 for h in harfler),
    )
    return MetinSatiri(metin=unicodedata.normalize("NFC", metin), kutu=kutu, guven=1.0)


def metin_satirlari(sayfa: pdfium.PdfPage, boyut: tuple[int, int]) -> list[MetinSatiri] | None:
    """Sayfanin metin katmanindan satirlar; kullanilabilir metin katmani yoksa None."""
    harfler, okunur, duzgun = _harfleri_oku(sayfa, boyut)
    if okunur < _EN_AZ_KARAKTER or duzgun < _EN_AZ_DUZGUN_ORAN * okunur:
        return None  # yok veya bozuk kodlanmis (ToUnicode eksik) metin: OCR'a birak
    return harfleri_satirlara_birlestir(harfler)


# --- Hat ---------------------------------------------------------------------------


def pdf_sayfalari(icerik: bytes, dpi: int = VARSAYILAN_DPI) -> list[PdfSayfasi]:
    """PDF baytlari -> sayfa goruntuleri ve (varsa) metin satirlari.

    Bozuk/parolali PDF -> ApiHatasi(422, OKUNAMADI). Sayfa sayisi siniri asilirsa da 422.
    """
    try:
        belge = pdfium.PdfDocument(icerik)
    except Exception as hata:  # pypdfium2 PdfiumError; parola ve bozukluk dahil
        raise _okunamadi() from hata
    try:
        sayfa_sayisi = len(belge)
        if sayfa_sayisi == 0:
            raise _okunamadi()
        if sayfa_sayisi > EN_FAZLA_SAYFA:
            raise ApiHatasi(422, "OKUNAMADI", SAYFA_SINIRI_MESAJI)
        sonuc: list[PdfSayfasi] = []
        for i in range(sayfa_sayisi):
            try:
                sayfa = belge[i]
            except Exception as hata:
                raise _okunamadi() from hata
            try:
                genislik_pt, yukseklik_pt = sayfa.get_size()
                if not (0 < genislik_pt <= _EN_FAZLA_SAYFA_PT and 0 < yukseklik_pt <= _EN_FAZLA_SAYFA_PT):
                    raise _okunamadi()
                goruntu = _sayfayi_ciz(sayfa, dpi)
                boyut = (goruntu.shape[1], goruntu.shape[0])
                satirlar = metin_satirlari(sayfa, boyut)
            finally:
                sayfa.close()
            sonuc.append(PdfSayfasi(no=i + 1, goruntu=goruntu, dpi=dpi, satirlar=satirlar))
        return sonuc
    finally:
        belge.close()
