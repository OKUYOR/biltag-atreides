"""Girdi hattinin ortak veri tipleri.

Hat: dosya -> (goruntu/pdf/ocr) -> HamSayfa listesi -> (yerlesim) -> SayfaSonucu + BulunanSoru.
Bu modul yalnizca tip tanimlar; is kurali icermez.

Birimler: goruntu ve kutu koordinatlari PIKSELDIR (sol ust 0,0; x saga, y asagi).
Milimetreye cevirme yalnizca SayfaSonucu uretilirken yapilir: mm = px / dpi * 25.4.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

import numpy as np

MM_PER_INC = 25.4
VARSAYILAN_DPI = 300


def px_to_mm(px: float, dpi: int) -> float:
    return px / dpi * MM_PER_INC


@dataclass(frozen=True)
class Kutu:
    """Eksene paralel dikdortgen, piksel. x1 > x0, y1 > y0."""

    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def genislik(self) -> float:
        return self.x1 - self.x0

    @property
    def yukseklik(self) -> float:
        return self.y1 - self.y0

    def birlesim(self, diger: Kutu) -> Kutu:
        return Kutu(min(self.x0, diger.x0), min(self.y0, diger.y0), max(self.x1, diger.x1), max(self.y1, diger.y1))

    def kesisir_mi(self, diger: Kutu) -> bool:
        return self.x0 < diger.x1 and diger.x0 < self.x1 and self.y0 < diger.y1 and diger.y0 < self.y1


@dataclass(frozen=True)
class MetinSatiri:
    """Sayfadaki tek bir metin satiri ve yeri (PDF metin katmanindan veya OCR'dan)."""

    metin: str
    kutu: Kutu
    guven: float = 1.0
    """0..1; PDF metin katmani icin 1.0."""


@dataclass
class HamSayfa:
    """Temizlenmis tek sayfa.

    goruntu: 2 boyutlu uint8 gri tonlama dizi, zemin beyaza (255) cekilmis.
    satirlar: okuma sirasi garanti DEGIL; siralama yerlesimin isidir.
    """

    no: int
    goruntu: np.ndarray
    dpi: int
    satirlar: list[MetinSatiri]
    kaynak: Literal["pdf_metin", "ocr"]

    @property
    def genislik_mm(self) -> float:
        return px_to_mm(self.goruntu.shape[1], self.dpi)

    @property
    def yukseklik_mm(self) -> float:
        return px_to_mm(self.goruntu.shape[0], self.dpi)


@dataclass
class BulunanSoru:
    """Kagitta bulunan bir soru; sira kagit genelinde 1'den baslar."""

    sira: int
    etiket: str
    asil_metin: str
    siklar: list[str] | None
    elle_kontrol: bool = False
    """Kesir gibi guvenilir okunamayan soruda True; o zaman `atla` da True baslar."""


@dataclass
class HamParca:
    """Yerlesimin urettigi parca, milimetre.

    tur 'soru' ise soru_sira, BulunanSoru.sira'yi gosterir; router veritabani kimligini
    (soru_id) ve parca kimligini (id) sonradan atar. ozgun_punto yalnizca soru parcasinda.
    """

    tur: Literal["soru", "koru"]
    x_mm: float
    y_mm: float
    genislik_mm: float
    yukseklik_mm: float
    sabit: bool = False
    soru_sira: int | None = None
    ozgun_punto: float | None = None


@dataclass
class SayfaSonucu:
    no: int
    genislik_mm: float
    yukseklik_mm: float
    parcalar: list[HamParca] = field(default_factory=list)
    """OKUMA SIRASIYLA: once sol sutun yukaridan asagi, sonra sag sutun."""
    atilan_cizgiler: list[Kutu] = field(default_factory=list)
    """Atilan uzun sutun ayirma cizgileri, MILIMETRE. Hicbir parcaya girmez, ciktida basilmaz."""


@dataclass
class OkumaSonucu:
    """Bir dosyanin tam okuma sonucu."""

    sayfalar: list[SayfaSonucu]
    sorular: list[BulunanSoru]
    goruntuler: list[np.ndarray] = field(default_factory=list)
    """Sayfalarin temizlenmis gri goruntuleri (sayfalar ile ayni sira); PNG olarak saklanir."""
    dpi: int = VARSAYILAN_DPI
    kaynak: Literal["fotograf", "pdf", "docx"] = "pdf"
    word_eslesme: dict | None = None
    """Yalnizca Word: hangi soru hangi paragraftan geldi (app.word.okuma); sayfa parcasi yoktur."""
