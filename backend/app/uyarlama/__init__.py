"""Uyarlama hattı: soruyu kısa cümlelere böldürür, işlemleri ayrı çağrılarla çıkarır, kodla denetler."""

from .istem import islem_istegi, uyarlama_istegi
from .soru import DENEME_SAYISI, EN_COK_YENIDEN_URETIM, IslemSonucu, islem_cikar, soru_uyarla, uyarla

__all__ = [
    "DENEME_SAYISI",
    "EN_COK_YENIDEN_URETIM",
    "IslemSonucu",
    "islem_cikar",
    "islem_istegi",
    "soru_uyarla",
    "uyarla",
    "uyarlama_istegi",
]
