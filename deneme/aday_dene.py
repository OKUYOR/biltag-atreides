"""Aday LLM'i 20 soruluk setle dener (issue #4, docs/03-teknik-mimari.md "LLM seçimi").

Her soru için önce asıl metnin işlemi çıkarılır, sonra soru uyarlanıp kodla denetlenir
(gerekirse en çok 2 yeniden üretim). Tabloda model başına şunlar yazar:
- ilk seferde geçen: yeniden üretim gerekmeden denetimden geçen soru sayısı ve oranı
- durdurulan: 2 yeniden üretimden sonra da geçmeyen soru sayısı
- ort. süre: soru başına geçen süre (asıl işlem + uyarlama + denetim)
- hata: zaman aşımı ve geçersiz yanıt sayısı
- asıl işlem doğru: modelin asıl metinden çıkardığı işlem, setteki elle yazılmış işlemle aynı mı

Kullanım (depo kökünden, önce `pip install -e backend`):
    python deneme/aday_dene.py                         # .env'deki LLM_* ayarlarıyla
    python deneme/aday_dene.py --model m1 --model m2   # aynı sağlayıcıda birkaç model
    python deneme/aday_dene.py --ayrinti               # her sorunun sonucu da yazılır
    python deneme/aday_dene.py --sahte                 # internetsiz: bozma setinin doğru uyarlamaları

Anahtar .env dosyasından ortama alınır; ekrana veya dosyaya yazılmaz.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
DENEME = KOK / "deneme"
sys.path.insert(0, str(KOK / "backend"))

from app.ayarlar import ayarlari_oku  # noqa: E402
from app.denetim import GecersizIfade, ayni_islem  # noqa: E402
from app.llm import (  # noqa: E402
    LlmGecersizYanit,
    LlmIstegi,
    LlmSaglayici,
    LlmUlasilamadi,
    LlmZamanAsimi,
    SahteSaglayici,
    saglayici_olustur,
)
from app.uyarlama import islem_cikar, soru_uyarla  # noqa: E402

BASLIKLAR = (
    "model",
    "soru",
    "ilk seferde geçen",
    "durdurulan",
    "ort. süre (sn)",
    "hata",
    "asıl işlem doğru",
)


def _oku(ad: str) -> list[dict]:
    return json.loads((DENEME / ad).read_text(encoding="utf-8"))


def env_yukle(yol: Path) -> None:
    """`AD=DEGER` satırlarını ortama koyar. Ortamda zaten olan değer ezilmez, hiçbir değer yazdırılmaz."""
    if not yol.is_file():
        return
    for satir in yol.read_text(encoding="utf-8").splitlines():
        satir = satir.strip()
        if not satir or satir.startswith("#") or "=" not in satir:
            continue
        ad, deger = (parca.strip() for parca in satir.split("=", 1))
        if ad and ad not in os.environ:
            os.environ[ad] = deger.strip("'\"")


def sahte_saglayici() -> SahteSaglayici:
    """İnternetsiz deneme: uyarlama olarak bozma setinin doğru hâlini, işlem olarak elle
    yazılmış işlemleri döndürür. Betiğin akışını ve tablosunu denemek içindir, model ölçmez."""
    bozma = {kayit["soru_id"]: kayit["dogru"] for kayit in _oku("bozuk.json")}
    uyarlamalar: dict[str, list[str]] = {}
    islemler: dict[str, str] = {}
    for soru in _oku("sorular.json"):
        dogru = bozma[soru["id"]]
        uyarlamalar[soru["metin"].strip()] = dogru["cumleler"]
        islemler[soru["metin"].strip()] = soru["islem"]
        islemler[" ".join(dogru["cumleler"])] = dogru["islem"]

    def yanitla(istek: LlmIstegi) -> str:
        govde = json.loads(istek.kullanici)
        if istek.amac == "uyarlama":
            yanit = {"cumleler": uyarlamalar[govde["soru_metni"]]}
        else:
            yanit = {"islem": islemler[govde["metin"]], "soru_hedefi": "sahte", "cozulebilir": True}
        return json.dumps(yanit, ensure_ascii=False)

    return SahteSaglayici(yanitla=yanitla)


def _ayni(model_islemi: str | None, beklenen: str) -> bool:
    if model_islemi is None:
        return False
    try:
        return ayni_islem(model_islemi, beklenen)
    except (GecersizIfade, ZeroDivisionError):
        return False


def dene(saglayici: LlmSaglayici, sorular: list[dict], max_kelime: int, ayrinti: bool) -> dict:
    """Soruları sırayla çalıştırır. `LlmUlasilamadi` çağırana çıkar."""
    ilk = durdurulan = hata = asil_dogru = 0
    toplam_sure = 0.0
    for soru in sorular:
        baslangic = time.perf_counter()
        try:
            asil_islem = islem_cikar(saglayici, soru["metin"]).ifade
        except (LlmZamanAsimi, LlmGecersizYanit):
            asil_islem, hata = None, hata + 1
        sonuc = soru_uyarla(saglayici, soru["metin"], soru["siklar"], max_kelime, asil_islem)
        toplam_sure += time.perf_counter() - baslangic

        hata += len(sonuc["hatalar"])
        asil_dogru += _ayni(asil_islem, soru["islem"])
        ilk += sonuc["durum"] == "gecti" and sonuc["deneme"] == 1
        durdurulan += sonuc["durum"] == "durduruldu"
        if ayrinti:
            satir = f"  {soru['id']}: {sonuc['durum']}, {sonuc['deneme']}. deneme"
            print(satir + (f". {sonuc['gerekce']}" if sonuc["gerekce"] else ""))

    adet = len(sorular)
    return {
        "soru": str(adet),
        "ilk seferde geçen": f"{ilk} (%{round(100 * ilk / adet) if adet else 0})",
        "durdurulan": str(durdurulan),
        "ort. süre (sn)": f"{toplam_sure / adet if adet else 0:.2f}",
        "hata": str(hata),
        "asıl işlem doğru": f"{asil_dogru}/{adet}",
    }


def _tablo(satirlar: list[dict]) -> str:
    cizgiler = ["| " + " | ".join(BASLIKLAR) + " |", "|" + "---|" * len(BASLIKLAR)]
    cizgiler += ["| " + " | ".join(satir[b] for b in BASLIKLAR) + " |" for satir in satirlar]
    return "\n".join(cizgiler)


def _argumanlar(argv: list[str] | None) -> argparse.Namespace:
    ayristirici = argparse.ArgumentParser(description="Aday LLM'i 20 soruluk setle dener.")
    ayristirici.add_argument(
        "--model", action="append", help="LLM_MODEL yerine denenecek model (birden çok verilebilir)"
    )
    ayristirici.add_argument("--max-kelime", type=int, choices=(6, 8, 10), default=10)
    ayristirici.add_argument("--soru", type=int, help="yalnızca ilk N soru")
    ayristirici.add_argument("--ayrinti", action="store_true", help="her sorunun sonucunu yaz")
    ayristirici.add_argument("--sahte", action="store_true", help="internetsiz, sahte sağlayıcıyla")
    return ayristirici.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _argumanlar(argv)
    sorular = _oku("sorular.json")[: args.soru] if args.soru else _oku("sorular.json")

    adaylar: list[tuple[str, Callable[[], LlmSaglayici]]]
    if args.sahte:
        adaylar = [("sahte", sahte_saglayici)]
    else:
        env_yukle(KOK / ".env")
        ayarlar = ayarlari_oku()
        modeller = args.model or [ayarlar.LLM_MODEL]
        adaylar = [
            (model or "(LLM_MODEL boş)", lambda m=model: saglayici_olustur(replace(ayarlar, LLM_MODEL=m)))
            for model in modeller
        ]

    print(f"Soru seti: {len(sorular)} soru, max_kelime {args.max_kelime}")
    satirlar, sorunlar = [], []
    for ad, kur in adaylar:
        try:
            saglayici = kur()
            if args.ayrinti:
                print(f"{ad}:")
            try:
                satirlar.append({"model": ad, **dene(saglayici, sorular, args.max_kelime, args.ayrinti)})
            finally:
                kapat = getattr(saglayici, "kapat", None)
                if callable(kapat):
                    kapat()
        except LlmUlasilamadi as hata:
            sorunlar.append(f"{ad}: {hata}")

    if satirlar:
        print(_tablo(satirlar))
    for sorun in sorunlar:
        print(f"Çalışmadı, {sorun}")
    return 1 if sorunlar else 0


if __name__ == "__main__":
    sys.exit(main())
