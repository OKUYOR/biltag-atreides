"""Bir soruyu bir öğrencinin ayarıyla uyarlar: uyarla → işlem çıkar → denetle → yeniden üret.

Kararı model değil kod verir (AGENTS.md kural 2): model yalnızca cümleleri ve işlem
ifadesini yazar, cevabı ve karşılaştırmayı `app.denetim` yapar.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass

from pydantic import ValidationError

from app.denetim import GecersizIfade, denetle, hesapla
from app.llm import LlmGecersizYanit, LlmSaglayici, LlmZamanAsimi
from app.semalar import IslemCikarmaYaniti, LlmUyarlamaYaniti

from .istem import islem_istegi, uyari_istegi, uyarlama_istegi

gunluk = logging.getLogger(__name__)

EN_COK_YENIDEN_URETIM = 2  # V2, FR-36
DENEME_SAYISI = 1 + EN_COK_YENIDEN_URETIM


@dataclass(frozen=True)
class IslemSonucu:
    """docs/11-ornek-json.md bölüm 3."""

    islem: str
    soru_hedefi: str
    cozulebilir: bool

    @property
    def ifade(self) -> str | None:
        """Denetime verilecek işlem; metin çözülemiyorsa `None`."""
        islem = self.islem.strip()
        return islem if self.cozulebilir and islem else None


# Sorunun sonundaki puan yazisi: cumle sonundan sonra "10 puan" ya da parantezli "(10 puan)".
# "Ali sinavda 80 puan" gibi sorunun parcasi olan sayi eslesmez.
_PUAN = re.compile(
    r"(?:(?<=[.?!\u2026])\s*\(?\s*(\d{1,3}\s*puan)\s*\)?|\s*\(\s*(\d{1,3}\s*puan)\s*\))\s*[.!]?\s*$",
    re.IGNORECASE,
)


def puan_ayir(metin: str) -> tuple[str, str | None]:
    """Metni puan yazisindan ayirir. Puan sorunun parcasi degildir: modele gonderilirse atilip
    soru durduruluyor ya da ogrenciye gereksiz cumle oluyor; kod sonradan geri ekler."""
    eslesme = _PUAN.search(metin)
    if eslesme is None or not metin[: eslesme.start()].strip():
        return metin, None
    return metin[: eslesme.start()].rstrip(), eslesme.group(1) or eslesme.group(2)


def _json_oku(ham: str) -> object:
    """Model yanıtındaki JSON'u okur. Kod bloğu (```json) ve çevresindeki yazı tolere edilir;
    doğrulamayı Pydantic yapar."""
    metin = ham.strip()
    if metin.startswith("```"):
        metin = metin.split("\n", 1)[1] if "\n" in metin else ""
        metin = metin.rstrip().removesuffix("```")
    try:
        return json.loads(metin)
    except json.JSONDecodeError:
        pass
    bas, son = metin.find("{"), metin.rfind("}")
    if bas != -1 and son > bas:
        try:
            return json.loads(metin[bas : son + 1])
        except json.JSONDecodeError:
            pass
    raise LlmGecersizYanit("Model geçerli JSON döndürmedi.")


def uyarla(
    saglayici: LlmSaglayici,
    soru_metni: str,
    siklar: Sequence[str] | None,
    max_kelime: int,
    gerekce: str | None = None,
) -> list[str]:
    """Soruyu kısa cümlelere böldürür (bölüm 2). Uymayan yanıt `LlmGecersizYanit` olur."""
    ham = saglayici.tamamla(uyarlama_istegi(soru_metni, siklar, max_kelime, gerekce))
    try:
        yanit = LlmUyarlamaYaniti.model_validate(_json_oku(ham))
    except ValidationError:
        raise LlmGecersizYanit("Uyarlama yanıtı beklenen biçimde değil.") from None
    return list(yanit.cumleler)


def islem_cikar(saglayici: LlmSaglayici, metin: str) -> IslemSonucu:
    """Tek bir metnin işlemini çıkarır (bölüm 3). Asıl ve yeni metin için ayrı ayrı çağrılır."""
    ham = saglayici.tamamla(islem_istegi(puan_ayir(metin)[0]))
    try:
        yanit = IslemCikarmaYaniti.model_validate(_json_oku(ham))
    except ValidationError:
        raise LlmGecersizYanit("İşlem çıkarma yanıtı beklenen biçimde değil.") from None
    return IslemSonucu(yanit.islem, yanit.soru_hedefi, yanit.cozulebilir)


def uyari_notu_al(saglayici: LlmSaglayici, asil_metin: str, cumleler: Sequence[str]) -> str | None:
    """Anlam kayması notu (FR-37). Soruyu durdurmaz; çağrı veya yanıt bozuksa not boş kalır."""
    try:
        yanit = _json_oku(saglayici.tamamla(uyari_istegi(asil_metin, cumleler)))
    except Exception as hata:  # isteğe bağlı not hiçbir hatayla uyarlamayı yarıda bırakmaz
        gunluk.warning("Uyarı notu alınamadı: %s", type(hata).__name__)
        return None
    not_ = yanit.get("uyari_notu") if isinstance(yanit, dict) else None
    return " ".join(not_.split()) or None if isinstance(not_, str) else None


def _hesaplanir(islem: str | None) -> bool:
    if islem is None:
        return False
    try:
        hesapla(islem)
    except (GecersizIfade, ZeroDivisionError):
        return False
    return True


def soru_uyarla(
    saglayici: LlmSaglayici,
    soru_metni: str,
    siklar: Sequence[str] | None,
    max_kelime: int,
    asil_islem: str | None,
    *,
    hesaplanamaz: bool = False,
) -> dict:
    """Soruyu uyarlar, denetler, gerekirse gerekçeyle en çok 2 kez yeniden üretir.

    `hesaplanamaz`: cevap görsele bağlı (#58). Yeni metnin işlemi çıkarılmaz (çağrı gitmez),
    denetim metnin korunduğuna bakar; durursa gerekçeyle yeniden üretilir.

    `asil_islem` asıl metnin işlemidir; soru başına bir kez `islem_cikar(...).ifade` ile
    çıkarılır ve her öğrenci için aynı kalır. Zaman aşımı ve geçersiz yanıt bir deneme
    sayılır; `LlmUlasilamadi` çağırana çıkar.

    Dönüş: `cumleler`, `islem`, `cevap`, `denetim`, `deneme`, `durum`, `gerekce`
    (uyarlanmış soru nesnesinin bu alanları, bölüm 4-5) ve modelin hata kayıtları `hatalar`.
    Hiç yanıt alınamazsa `cumleler` ve `denetim` `None` olur, soru "Üretilemedi" gerekçesiyle durur.
    """
    soru_metni, puan = puan_ayir(soru_metni)
    asil_kullanilir = hesaplanamaz or _hesaplanir(asil_islem)
    hatalar: list[str] = []
    gerekce: str | None = None
    secilen: dict | None = None
    deneme = 0

    for deneme in range(1, DENEME_SAYISI + 1):
        try:
            cumleler = uyarla(saglayici, soru_metni, siklar, max_kelime, gerekce)
        except (LlmZamanAsimi, LlmGecersizYanit) as hata:
            hatalar.append(f"{deneme}. deneme, uyarlama: {hata}")
            continue

        yeni_islem, yeni_islem_hatasi = None, False
        if not hesaplanamaz:
            try:
                yeni_islem = islem_cikar(saglayici, " ".join(cumleler)).ifade
            except (LlmZamanAsimi, LlmGecersizYanit) as hata:
                hatalar.append(f"{deneme}. deneme, işlem çıkarma: {hata}")
                yeni_islem_hatasi = True

        sonuc = denetle(
            soru_metni, asil_islem, cumleler, yeni_islem, siklar, siklar, max_kelime,
            hesaplanamaz=hesaplanamaz,
        )
        aday = {"cumleler": cumleler, "islem": yeni_islem, **sonuc}
        if sonuc["durum"] == "gecti" and sonuc["denetim"]["cumle_uzunlugu"]["gecti"]:
            return _sonuc(aday, deneme, hatalar, puan)

        # Yalnızca cümlesi uzun kalan deneme, sonradan duran denemeden iyidir.
        if secilen is None or aday["durum"] == "gecti" or secilen["durum"] != "gecti":
            secilen = aday
        if not asil_kullanilir:
            break  # asıl işlem yokken yeniden üretim sonucu değiştirmez (görsele bağlı soru hariç)
        # Geçici hatanın gerekçesi modele yol göstermez; yalnızca denetim gerekçesi gider.
        gerekce = None if yeni_islem_hatasi else sonuc["gerekce"]

    if secilen is None:
        return {
            "cumleler": None,
            "islem": None,
            "cevap": None,
            "denetim": None,
            "deneme": deneme,
            "durum": "durduruldu",
            "gerekce": f"Üretilemedi: {deneme} denemede modelden geçerli yanıt alınamadı.",
            "hatalar": hatalar,
        }
    return _sonuc(secilen, deneme, hatalar, puan)


def _sonuc(aday: dict, deneme: int, hatalar: list[str], puan: str | None) -> dict:
    return {
        "cumleler": aday["cumleler"] + ([puan] if puan else []),
        "islem": aday["islem"],
        "cevap": aday["cevap"],
        "denetim": aday["denetim"],
        "deneme": deneme,
        "durum": aday["durum"],
        "gerekce": aday["gerekce"],
        "hatalar": hatalar,
    }
