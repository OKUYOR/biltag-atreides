"""Sağlayıcıya giden isteği tarayan denetimler.

Asıl kanıt yapısal beyaz listedir: giden gövdede serbest metin olarak yalnızca öğretmenin
onayladığı soru metni (veya ondan üretilen cümleler) bulunabilir. Ad, sınıf ve BEP aramaları
ek güvencedir. Her denetimin olumlu kontrolü vardır (testlerde): bilerek sızdırılmış bir
istek bu denetimlerden geçemez.
"""

from __future__ import annotations

import json
import re

import httpx

from app.uyarlama.istem import ISLEM_SISTEMI, UYARI_SISTEMI, UYARLAMA_SISTEMI

from .conftest import YASAKLI

ADRES = "https://llm.ornek.test/v1/chat/completions"
IZINLI_UST = {"model", "messages", "temperature", "response_format"}
IZINLI_BASLIKLAR = {"host", "accept", "accept-encoding", "connection", "user-agent", "authorization", "content-length", "content-type"}
IMZALAR = {
    "PNG": b"\x89PNG",
    "JPEG": b"\xff\xd8\xff",
    "PDF": b"%PDF",
    "ZIP/Word": b"PK\x03\x04",
    "GIF": b"GIF8",
}
UZUN_BASE64 = re.compile(r"[A-Za-z0-9+/]{80,}={0,2}")
DUZELTME_BASI = "Önceki yanıtın denetimden geçmedi:"


def yasakli_bul(metin: str) -> list[str]:
    """Metinde geçen yasaklı değerler (büyük/küçük harf ayırmaz)."""
    kucuk = metin.lower()
    return [y for y in YASAKLI if y.lower() in kucuk]


def istek_sorunlari(istek: httpx.Request, onayli_sorular: set[str], bilinen_metinler: set[str]) -> list[str]:
    """Boş liste: istek yalnızca izin verilenleri taşıyor."""
    sorunlar: list[str] = []
    if str(istek.url) != ADRES:
        sorunlar.append(f"beklenmeyen adres: {istek.url.copy_with(query=None)}")
    if istek.url.query:
        sorunlar.append("adreste sorgu parametresi var")
    fazla = {k.lower() for k in istek.headers} - IZINLI_BASLIKLAR
    if fazla:
        sorunlar.append(f"beklenmeyen başlık: {sorted(fazla)}")

    for ad, imza in IMZALAR.items():
        if imza in istek.content:
            sorunlar.append(f"gövdede {ad} dosya imzası var")
    metin = istek.content.decode("utf-8", "replace")
    if UZUN_BASE64.search(metin):
        sorunlar.append("gövdede uzun base64 dizisi var")
    bulunan = yasakli_bul(f"{istek.url}\n{istek.headers}\n{metin}")
    if bulunan:
        sorunlar.append(f"yasaklı değer: {bulunan}")

    try:
        govde = json.loads(metin)
        mesajlar = govde["messages"]
        gorev = json.loads(mesajlar[1]["content"])
    except (ValueError, KeyError, IndexError, TypeError):
        return [*sorunlar, "gövde beklenen biçimde değil"]

    if set(govde) != IZINLI_UST:
        sorunlar.append(f"gövde alanları: {sorted(govde)}")
    if govde.get("response_format") != {"type": "json_object"}:
        sorunlar.append("response_format beklenmedik")
    roller = [m.get("role") for m in mesajlar]
    if roller not in (["system", "user"], ["system", "user", "user"]):
        sorunlar.append(f"mesaj rolleri: {roller}")
    sistem = mesajlar[0].get("content")

    if gorev.get("gorev") == "uyarlama":
        if set(gorev) != {"gorev", "soru_metni", "siklar", "ayarlar"}:
            sorunlar.append(f"uyarlama alanları: {sorted(gorev)}")
        ayarlar = gorev.get("ayarlar")
        if not (isinstance(ayarlar, dict) and set(ayarlar) == {"max_kelime"} and isinstance(ayarlar["max_kelime"], int)):
            sorunlar.append(f"ayarlar yalnızca max_kelime olmalı: {ayarlar}")
        if gorev.get("soru_metni") not in onayli_sorular:
            sorunlar.append("soru_metni öğretmenin onayladığı bir soru değil")
        siklar = gorev.get("siklar")
        if siklar is not None and not (isinstance(siklar, list) and all(isinstance(s, str) for s in siklar)):
            sorunlar.append("siklar biçimi")
        if sistem != UYARLAMA_SISTEMI:
            sorunlar.append("sistem metni uyarlama sabitiyle aynı değil")
    elif gorev.get("gorev") == "islem_cikarma":
        if set(gorev) != {"gorev", "metin"}:
            sorunlar.append(f"işlem çıkarma alanları: {sorted(gorev)}")
        if gorev.get("metin") not in bilinen_metinler:
            sorunlar.append("işlem çıkarılan metin onaylı soru veya ondan üretilen cümleler değil")
        if sistem != ISLEM_SISTEMI:
            sorunlar.append("sistem metni işlem sabitiyle aynı değil")
        if roller != ["system", "user"]:
            sorunlar.append("işlem çıkarmada ek mesaj olmamalı")
    elif gorev.get("gorev") == "uyari":
        # AGENTS.md kural 2'nin tek istisnası: kâğıdı durdurmayan uyarı notunda asıl ve yeni
        # metin aynı istekte gider. Bu izin yalnızca bu görev için geçerlidir.
        if set(gorev) != {"gorev", "asil_metin", "yeni_metin"}:
            sorunlar.append(f"uyarı alanları: {sorted(gorev)}")
        if gorev.get("asil_metin") not in onayli_sorular:
            sorunlar.append("uyarı asil_metin öğretmenin onayladığı bir soru değil")
        if gorev.get("yeni_metin") not in bilinen_metinler:
            sorunlar.append("uyarı yeni_metin bilinen metinlerden biri değil")
        if sistem != UYARI_SISTEMI:
            sorunlar.append("sistem metni uyarı sabitiyle aynı değil")
        if roller != ["system", "user"]:
            sorunlar.append("uyarıda ek mesaj olmamalı")
    else:
        sorunlar.append(f"bilinmeyen görev: {gorev.get('gorev')!r}")

    if len(mesajlar) == 3 and not mesajlar[2].get("content", "").startswith(DUZELTME_BASI):
        sorunlar.append("üçüncü mesaj düzeltme notu değil")
    return sorunlar
