"""Girdi testlerinin sayfa denetimleri: ust uste binme ve iz kapsama."""

from __future__ import annotations

import math

import numpy as np

from app.girdi.tipler import SayfaSonucu

KOYU_IZ = 128
"""Testte "koyu iz" sayilan gri deger (bundan koyu)."""


def _px_araligi(bas_mm: float, boy_mm: float, dpi: int, sinir: int) -> tuple[int, int]:
    """Merkezi [bas, bas+boy] mm icinde kalan piksellerin [i0, i1) araligi."""
    olcek = dpi / 25.4
    i0 = math.ceil(bas_mm * olcek - 0.5 - 0.1)
    i1 = math.floor((bas_mm + boy_mm) * olcek - 0.5 + 0.1) + 1
    return max(0, i0), min(sinir, i1)


def ortu_maskesi(sayfa: SayfaSonucu, sekil: tuple[int, int], dpi: int) -> np.ndarray:
    """Parcalarin kapladigi pikseller."""
    maske = np.zeros(sekil, dtype=bool)
    for p in sayfa.parcalar:
        x0, x1 = _px_araligi(p.x_mm, p.genislik_mm, dpi, sekil[1])
        y0, y1 = _px_araligi(p.y_mm, p.yukseklik_mm, dpi, sekil[0])
        maske[y0:y1, x0:x1] = True
    return maske


def atilan_maskesi(sayfa: SayfaSonucu, sekil: tuple[int, int], dpi: int) -> np.ndarray:
    maske = np.zeros(sekil, dtype=bool)
    for k in sayfa.atilan_cizgiler:
        x0, x1 = _px_araligi(k.x0, k.x1 - k.x0, dpi, sekil[1])
        y0, y1 = _px_araligi(k.y0, k.y1 - k.y0, dpi, sekil[0])
        maske[y0:y1, x0:x1] = True
    return maske


def ustuste_binmez(sayfa: SayfaSonucu) -> None:
    parcalar = sayfa.parcalar
    for i, a in enumerate(parcalar):
        assert a.genislik_mm > 0 and a.yukseklik_mm > 0
        for b in parcalar[i + 1 :]:
            g = min(a.x_mm + a.genislik_mm, b.x_mm + b.genislik_mm) - max(a.x_mm, b.x_mm)
            h = min(a.y_mm + a.yukseklik_mm, b.y_mm + b.yukseklik_mm) - max(a.y_mm, b.y_mm)
            assert g <= 1e-6 or h <= 1e-6, f"ust uste binen parcalar: {a} / {b}"


def her_iz_bir_parcada(sayfa: SayfaSonucu, goruntu: np.ndarray, dpi: int) -> None:
    koyu = goruntu < KOYU_IZ
    disarida = koyu & ~ortu_maskesi(sayfa, goruntu.shape, dpi) & ~atilan_maskesi(sayfa, goruntu.shape, dpi)
    ys, xs = np.nonzero(disarida)
    assert ys.size == 0, f"{ys.size} koyu piksel hicbir parcada degil; ornek (x,y): {list(zip(xs[:5], ys[:5]))}"
