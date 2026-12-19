"""Uyarlanmış sorunun asıl soruyla aynı soru olduğunu denetleyen saf fonksiyonlar."""

from .ifade import GecersizIfade, ayni_islem, cevap_yaz, hesapla
from .kontrol import denetle
from .metin import kelime_sayisi, sayilari_bul, turkce_kucuk

__all__ = [
    "GecersizIfade",
    "ayni_islem",
    "cevap_yaz",
    "denetle",
    "hesapla",
    "kelime_sayisi",
    "sayilari_bul",
    "turkce_kucuk",
]
