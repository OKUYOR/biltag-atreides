"""Öneri kural tablosu, saf fonksiyon. Eşiklerin pedagojik dayanağı yoktur (V6).

Sistem sorunun neden boş kaldığını söylemez; yalnızca ayar önerir, teşhis yapmaz.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

EN_AZ_SORU = 3
EN_DUSUK_SINIR = 6
ADIM = 2
YAKINLIK = 2  # "en uzun cümle sınıra en çok 2 kelime uzakta"

YETERSIZ = "Öneri için yeterli soru yok."
HEPSI_DOGRU = "Bütün sorular doğru. Değişiklik önerilmiyor."
YANLIS_COK = "Yanlışlar çoğunlukta. Sorun okumada olmayabilir."
ONERI_YOK = "Bu işaretlere göre bir ayar değişikliği önerilmiyor."
EN_DUSUKTE = "Kelime sınırı zaten en düşük değerde."
ZATEN_DUSUK = "Kelime sınırı bu kâğıttan sonra zaten düşürülmüş. Yeni bir değişiklik önerilmiyor."


@dataclass(frozen=True)
class Isaret:
    sonuc: str  # "dogru" | "yanlis" | "bos"
    en_uzun: int  # öğrencinin gördüğü metindeki en uzun cümlenin kelime sayısı


def oner(isaretler: Sequence[Isaret], sinir: int, simdiki: int) -> tuple[dict | None, str | None]:
    """(öneri, mesaj): ikisinden yalnızca biri doludur.

    `sinir` kâğıdın üretildiği `max_kelime`, `simdiki` öğrencinin şu anki ayarıdır.
    Cümlelerin yakınlığı `sinir`e göre ölçülür, öneri `simdiki` değeri azaltır. Ayar bu kâğıttan
    sonra zaten düşürülmüşse aynı kâğıt ikinci kez düşürmez.
    """
    adet = len(isaretler)
    if adet < EN_AZ_SORU:
        return None, YETERSIZ
    if all(i.sonuc == "dogru" for i in isaretler):
        return None, HEPSI_DOGRU
    if sum(i.sonuc == "yanlis" for i in isaretler) * 2 > adet:
        return None, YANLIS_COK

    boslar = [i for i in isaretler if i.sonuc == "bos"]
    uzunlar = [i.en_uzun for i in boslar if i.en_uzun >= sinir - YAKINLIK]
    if not boslar or len(uzunlar) * 2 < len(boslar):
        return None, ONERI_YOK

    if simdiki <= EN_DUSUK_SINIR:
        return None, EN_DUSUKTE
    if simdiki < sinir:
        return None, ZATEN_DUSUK
    onerilen = max(EN_DUSUK_SINIR, simdiki - ADIM)
    oneri = {
        "ayar": "max_kelime",
        "simdiki": simdiki,
        "onerilen": onerilen,
        "gerekce": _gerekce(len(boslar), len(uzunlar), min(uzunlar)),
    }
    return oneri, None


def _gerekce(bos: int, uzun: int, en_az_kelime: int) -> str:
    cumle = f"{en_az_kelime} veya daha çok kelimelik cümle var."
    if bos == 1:
        return f"Boş kalan soruda {cumle}"
    if uzun == bos:
        kac = "ikisinde de" if bos == 2 else "hepsinde"
    else:
        kac = f"{uzun} tanesinde"
    return f"Boş kalan {bos} sorunun {kac} {cumle}"
