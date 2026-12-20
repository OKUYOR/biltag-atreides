"""Denetimi gerçek modelle ölçer (issue #10, docs/09-test-stratejisi.md "Bozma seti").

Her soru için bozma setinde elle yazılmış bir doğru ve bir bozuk uyarlama vardır. İşlemler
modelden alınır: asıl metninki soru başına bir kez, uyarlamalarınki ayrı çağrılarla. Kararı
uygulamadaki `denetle` verir. Ölçülen:
- yakalama: bozukların kaçında kod gerçek bir fark gördü
- boşuna durdurma: doğruların kaçı durdu
- süre: bir denetim ve 6 soruluk bir sayfanın uçtan uca uyarlanması (NFR-02)

İşlem çıkarılamadığı için duran bozuk soru yakalama sayılmaz, ayrı yazılır.

Kullanım (depo kökünden, önce `pip install -e backend`):
    python deneme/olc.py                          # .env'deki LLM_* ayarlarıyla, yalnızca ekrana
    python deneme/olc.py --yaz --not "ilk ölçüm"  # sonucu docs/olcum.md sonuna ekler
    python deneme/olc.py --sahte                  # internetsiz akış denemesi, model ölçmez

Dışarı yalnızca setteki soru metinleri gider. Anahtar ekrana veya dosyaya yazılmaz.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from aday_dene import KOK, _oku, env_yukle  # aynı klasör; backend'i de yola ekler

from app.ayarlar import ayarlari_oku
from app.denetim import GecersizIfade, ayni_islem, denetle, hesapla
from app.girdi.sorular import cevap_hesaplanamaz_mi
from app.llm import (
    LlmGecersizYanit,
    LlmIstegi,
    LlmSaglayici,
    LlmUlasilamadi,
    LlmZamanAsimi,
    SahteSaglayici,
    saglayici_olustur,
)
from app.uyarlama.hat import es_zamanli_sayisi, uyari_acik
from app.uyarlama.soru import islem_cikar, soru_uyarla, uyari_notu_al

OLCUM_DOSYASI = KOK / "docs" / "olcum.md"
SAYFA_SORU_SAYISI = 6  # NFR-02: 5-6 soruluk sayfa
SONUCLAR = ("fark", "denetlenemedi", "gecti")


@dataclass
class Sonuc:
    soru_id: str
    beklenen: str  # "dogru" veya "bozuk"
    tur: str | None  # bozulma türü
    sonuc: str  # SONUCLAR'dan biri
    yakalayan: list[str]  # geçmeyen denetimler
    gerekce: str | None
    asil_islem: str | None
    model_islemi: str | None
    asil_dogru: bool
    islem_dogru: bool
    hata: str | None
    sure: float  # uyarlama metninin işlem çağrısı ve denetimi, saniye


def _hesaplanir(islem: str | None) -> bool:
    if islem is None:
        return False
    try:
        hesapla(islem)
    except (GecersizIfade, ZeroDivisionError):
        return False
    return True


def _ayni(model_islemi: str | None, beklenen: str | None) -> bool:
    """`beklenen` None ise metin çözülemez: modelin işlem yazmaması doğrudur."""
    if beklenen is None:
        return model_islemi is None
    return _hesaplanir(model_islemi) and ayni_islem(model_islemi, beklenen)


def _bekleme(saglayici: LlmSaglayici) -> float:
    """Sağlayıcının hız sınırı yüzünden beklediği toplam saniye."""
    return getattr(saglayici, "beklenen_sure", 0.0)


def _cikar(saglayici: LlmSaglayici, metin: str) -> tuple[str | None, str | None]:
    """(işlem, hata). `LlmUlasilamadi` çağırana çıkar: yarım ölçüm raporlanmaz."""
    try:
        return islem_cikar(saglayici, metin).ifade, None
    except (LlmZamanAsimi, LlmGecersizYanit) as hata:
        return None, str(hata)


def _siniflandir(sonuc: dict, asil_islem: str | None, yeni_islem: str | None) -> tuple[str, list[str]]:
    kalan = [ad for ad, d in sonuc["denetim"].items() if ad != "cumle_uzunlugu" and not d["gecti"]]
    if sonuc["durum"] == "gecti":
        return "gecti", kalan
    if not (_hesaplanir(asil_islem) and _hesaplanir(yeni_islem)):
        # İşlem yokken "islem" ve "cevap" hep kalır; bu bir farkın görüldüğü anlamına gelmez.
        kalan = [ad for ad in kalan if ad not in ("islem", "cevap")]
        if not kalan:
            return "denetlenemedi", []
    return "fark", kalan


def olc(saglayici: LlmSaglayici, sorular: list[dict], bozmalar: list[dict]) -> list[Sonuc]:
    """Her bozma kaydı için önce doğru, sonra bozuk uyarlamayı denetler (sorular sırayla)."""
    soru_tablosu = {s["id"]: s for s in sorular}
    sonuclar: list[Sonuc] = []
    for kayit in bozmalar:
        soru = soru_tablosu[kayit["soru_id"]]
        asil_islem, asil_hatasi = _cikar(saglayici, soru["metin"])
        for beklenen in ("dogru", "bozuk"):
            uyarlama = kayit[beklenen]
            baslangic, onceki_bekleme = time.perf_counter(), _bekleme(saglayici)
            yeni_islem, hata = _cikar(saglayici, " ".join(uyarlama["cumleler"]))
            sonuc = denetle(
                soru["metin"],
                asil_islem,
                uyarlama["cumleler"],
                yeni_islem,
                soru["siklar"],
                uyarlama["siklar"],
                kayit["max_kelime"],
            )
            sure = max(0.0, time.perf_counter() - baslangic - (_bekleme(saglayici) - onceki_bekleme))
            tur_sonucu, yakalayan = _siniflandir(sonuc, asil_islem, yeni_islem)
            sonuclar.append(
                Sonuc(
                    soru_id=soru["id"],
                    beklenen=beklenen,
                    tur=uyarlama.get("tur"),
                    sonuc=tur_sonucu,
                    yakalayan=yakalayan,
                    gerekce=sonuc["gerekce"],
                    asil_islem=asil_islem,
                    model_islemi=yeni_islem,
                    asil_dogru=_ayni(asil_islem, soru["islem"]),
                    islem_dogru=hata is None and _ayni(yeni_islem, uyarlama["islem"]),
                    hata=hata or asil_hatasi,
                    sure=sure,
                )
            )
    return sonuclar


def _say(sonuclar: list[Sonuc]) -> dict[str, int]:
    return {"adet": len(sonuclar), **{ad: sum(s.sonuc == ad for s in sonuclar) for ad in SONUCLAR}}


def ozetle(sonuclar: list[Sonuc]) -> dict:
    dogru = [s for s in sonuclar if s.beklenen == "dogru"]
    bozuk = [s for s in sonuclar if s.beklenen == "bozuk"]
    turler = sorted({s.tur for s in bozuk})
    return {
        "dogru": _say(dogru),
        "bozuk": _say(bozuk),
        "turler": {tur: _say([s for s in bozuk if s.tur == tur]) for tur in turler},
        "asil_islem_dogru": sum(s.asil_dogru for s in dogru),
        "dogru_islem_dogru": sum(s.islem_dogru for s in dogru),
        "bozuk_islem_dogru": sum(s.islem_dogru for s in bozuk),
        "hata": sum(s.hata is not None for s in sonuclar),
    }


def sayfa_suresi(saglayici: LlmSaglayici, sorular: list[dict], es_zamanli: int) -> dict:
    """Bir öğrenci için sayfa: asıl işlemler, sonra uyarlama, denetim ve uyarı notu
    (uygulamadaki sıra; not `UYARI_NOTU` ile kapatılmışsa istenmez)."""

    def soru_isi(cift: tuple[dict, str | None]) -> dict:
        soru, asil_islem = cift
        sonuc = soru_uyarla(saglayici, soru["metin"], soru["siklar"], 10, asil_islem)
        if sonuc["durum"] == "gecti" and uyari_acik():
            uyari_notu_al(saglayici, soru["metin"], sonuc["cumleler"])
        return sonuc

    baslangic, onceki_bekleme = time.perf_counter(), _bekleme(saglayici)
    with ThreadPoolExecutor(max_workers=es_zamanli) as havuz:
        islemler = list(havuz.map(lambda s: _cikar(saglayici, s["metin"])[0], sorular))
        uyarlamalar = list(havuz.map(soru_isi, zip(sorular, islemler)))
    return {
        "sure": time.perf_counter() - baslangic,
        "bekleme": _bekleme(saglayici) - onceki_bekleme,
        "soru": len(sorular),
        "es_zamanli": es_zamanli,
        "gecen": sum(u["durum"] == "gecti" for u in uyarlamalar),
        "yeniden_uretim": sum(u["deneme"] - 1 for u in uyarlamalar),
    }


def _oran(sayi: int, toplam: int) -> str:
    return f"{sayi}/{toplam} (%{round(100 * sayi / toplam) if toplam else 0})"


def rapor(
    sonuclar: list[Sonuc],
    *,
    saglayici: str,
    model: str,
    tarih: str,
    aciklama: str | None = None,
    sayfa: dict | None = None,
    bekleme: float = 0.0,
) -> str:
    """docs/olcum.md dosyasına eklenen bölüm."""
    o = ozetle(sonuclar)
    dogru, bozuk, soru = o["dogru"], o["bozuk"], o["dogru"]["adet"]
    satirlar = [
        f"## {tarih}, {model}" + (f": {aciklama}" if aciklama else ""),
        "",
        f"Sağlayıcı `{saglayici}`, model `{model}`. {soru} soru; her biri için 1 doğru ve 1 bozuk uyarlama.",
        "",
        "| Ölçü | Sonuç |",
        "|---|---|",
        f"| Yakalanan bozuk soru (kodun gördüğü fark) | {_oran(bozuk['fark'], bozuk['adet'])} |",
        f"| Denetlenemediği için duran bozuk soru | {_oran(bozuk['denetlenemedi'], bozuk['adet'])} |",
        f"| Kaçan bozuk soru | {_oran(bozuk['gecti'], bozuk['adet'])} |",
        f"| Boşuna durdurulan doğru soru | {_oran(dogru['fark'] + dogru['denetlenemedi'], dogru['adet'])} |",
        f"| … fark sanıldığı için | {dogru['fark']} |",
        f"| … denetlenemediği için | {dogru['denetlenemedi']} |",
        "",
        "| Bozulma türü | adet | fark görüldü | denetlenemedi | kaçtı | yakalayan denetim |",
        "|---|---|---|---|---|---|",
    ]
    for tur, say in o["turler"].items():
        yakalayanlar = sorted({ad for s in sonuclar if s.tur == tur for ad in s.yakalayan})
        satirlar.append(
            f"| {tur} | {say['adet']} | {say['fark']} | {say['denetlenemedi']} | {say['gecti']} "
            f"| {', '.join(yakalayanlar) or '-'} |"
        )

    sureler = [s.sure for s in sonuclar]
    satirlar += [
        "",
        "| Modelin çıkardığı işlem | elle yazılanla aynı |",
        "|---|---|",
        f"| Asıl metin | {_oran(o['asil_islem_dogru'], soru)} |",
        f"| Doğru uyarlama | {_oran(o['dogru_islem_dogru'], dogru['adet'])} |",
        f"| Bozuk uyarlama | {_oran(o['bozuk_islem_dogru'], bozuk['adet'])} |",
        "",
        f"Zaman aşımı veya geçersiz yanıt etkileyen denetim: {o['hata']}.",
        f"Süre, bir denetim (işlem çağrısı ve kod): ortalama {sum(sureler) / len(sureler):.2f} sn, "
        f"en uzun {max(sureler):.2f} sn.",
    ]
    if sayfa:
        satirlar.append(
            f"Süre, {sayfa['soru']} soruluk sayfa, 1 öğrenci, {sayfa['es_zamanli']} eş zamanlı çağrı: "
            f"{sayfa['sure']:.1f} sn (hedef ≤ 20 sn, NFR-02). Denetimden geçen: "
            f"{sayfa['gecen']}/{sayfa['soru']}, yeniden üretim: {sayfa['yeniden_uretim']}."
            + (f" Bu sürenin {sayfa['bekleme']:.0f} sn'si hız sınırı beklemesi." if sayfa.get("bekleme") else "")
        )
    if bekleme:
        satirlar.append(f"Hız sınırı beklemesi (denetim sürelerine katılmadı): {bekleme:.0f} sn.")

    yanlislar = [s for s in sonuclar if (s.sonuc == "gecti") != (s.beklenen == "dogru") or s.sonuc == "denetlenemedi"]
    if yanlislar:
        satirlar += ["", "Beklenenden farklı sonuçlar:", ""]
    for s in yanlislar:
        ne = {"gecti": "geçti", "fark": "durdu", "denetlenemedi": "denetlenemedi"}[s.sonuc]
        tur = f" ({s.tur})" if s.tur else ""
        ayrinti = s.hata or s.gerekce or f"model işlemi: {s.model_islemi}"
        satirlar.append(f"- {s.soru_id} {s.beklenen}{tur}: {ne}. {ayrinti}")
    return "\n".join(satirlar) + "\n"


def sahte_saglayici() -> SahteSaglayici:
    """İnternetsiz akış denemesi: elle yazılmış işlemleri ve doğru uyarlamaları döndürür."""
    bozmalar = {k["soru_id"]: k for k in _oku("bozuk.json")}
    uyarlamalar: dict[str, list[str]] = {}
    islemler: dict[str, str] = {}
    for soru in _oku("sorular.json"):
        kayit = bozmalar[soru["id"]]
        uyarlamalar[soru["metin"]] = kayit["dogru"]["cumleler"]
        islemler[soru["metin"]] = soru["islem"]
        for uyarlama in (kayit["dogru"], kayit["bozuk"]):
            islemler[" ".join(uyarlama["cumleler"])] = uyarlama["islem"]

    def yanitla(istek: LlmIstegi) -> str:
        govde = json.loads(istek.kullanici)
        if istek.amac == "uyari":
            yanit = {"uyari_notu": None}
        elif istek.amac == "uyarlama":
            yanit = {"cumleler": uyarlamalar[govde["soru_metni"]]}
        else:
            islem = islemler[govde["metin"]]  # None: metin çözülemez
            yanit = {"islem": islem or "", "soru_hedefi": "sahte", "cozulebilir": islem is not None}
        return json.dumps(yanit, ensure_ascii=False)

    return SahteSaglayici(yanitla=yanitla, ad="sahte", model="sahte")


def canli_saglayici() -> LlmSaglayici:
    env_yukle(KOK / ".env")
    return saglayici_olustur(ayarlari_oku())


def gorsel_olc(kayitlar: list[dict]) -> list[tuple[str, str, str, str | None]]:
    """Cevabı görsele bağlı sorular (#58, deneme/bozuk_gorsel.json). İşlem çağrısı gitmez;
    karar tamamen koddadır, model gerekmez. Dönüş: (soru, beklenen, durum, gerekçe)."""
    sonuclar = []
    for kayit in kayitlar:
        for beklenen in ("dogru", "bozuk"):
            u = kayit[beklenen]
            sonuc = denetle(
                kayit["metin"], None, u["cumleler"], None, kayit["siklar"], u["siklar"], kayit["max_kelime"],
                hesaplanamaz=cevap_hesaplanamaz_mi(kayit["metin"]),
            )
            sonuclar.append((kayit["id"], beklenen, sonuc["durum"], sonuc["gerekce"]))
    return sonuclar


def gorsel_raporu(sonuclar: list[tuple[str, str, str, str | None]]) -> str:
    bozuk = [s for s in sonuclar if s[1] == "bozuk"]
    dogru = [s for s in sonuclar if s[1] == "dogru"]
    yakalanan = sum(1 for s in bozuk if s[2] == "durduruldu")
    bosuna = sum(1 for s in dogru if s[2] == "durduruldu")
    return "\n".join([
        "",
        f"Cevabı görsele bağlı sorular (`deneme/bozuk_gorsel.json`, {len(dogru)} soru, model çağrısı yok): "
        f"yakalanan bozuk {_oran(yakalanan, len(bozuk))}, boşuna durdurulan doğru {_oran(bosuna, len(dogru))}.",
        "",
    ])


def main(argv: list[str] | None = None) -> int:
    ayristirici = argparse.ArgumentParser(description="Denetimi bozma setiyle ölçer.")
    ayristirici.add_argument("--yaz", action="store_true", help="sonucu docs/olcum.md sonuna ekle")
    ayristirici.add_argument("--not", dest="aciklama", help="bölüm başlığına kısa açıklama")
    ayristirici.add_argument("--sahte", action="store_true", help="internetsiz, model ölçmez")
    args = ayristirici.parse_args(argv)
    if args.sahte and args.yaz:
        print("Sahte sağlayıcının sayıları ölçüm değildir; --sahte ile --yaz birlikte kullanılmaz.")
        return 2

    try:
        saglayici = sahte_saglayici() if args.sahte else canli_saglayici()
        if getattr(saglayici, "oynatim", False):
            print("LLM_SAGLAYICI=kayit ile ölçüm yapılmaz: kayıttan okunan yanıt canlı model değildir.")
            return 2
        sorular = _oku("sorular.json")
        try:
            sonuclar = olc(saglayici, sorular, _oku("bozuk.json"))
            bekleme = _bekleme(saglayici)
            if bekleme:
                time.sleep(60)  # sayfa süresi, seti çalıştırmanın doldurduğu kotayla ölçülmesin
            sayfa = sayfa_suresi(saglayici, sorular[:SAYFA_SORU_SAYISI], es_zamanli_sayisi())
        finally:
            kapat = getattr(saglayici, "kapat", None)
            if callable(kapat):
                kapat()
    except LlmUlasilamadi as hata:
        print(f"Ölçüm yapılamadı: {hata}")
        return 1

    bolum = rapor(
        sonuclar,
        saglayici=saglayici.ad,
        model=saglayici.model,
        tarih=date.today().isoformat(),
        aciklama=args.aciklama,
        sayfa=sayfa,
        bekleme=bekleme,
    )
    bolum = bolum.rstrip("\n") + "\n" + gorsel_raporu(gorsel_olc(_oku("bozuk_gorsel.json")))
    if args.sahte:
        print("SAHTE SAĞLAYICI: aşağıdaki sayılar model ölçümü değildir, yalnızca akış denemesidir.\n")
    print(bolum)
    if args.yaz:
        onceki = OLCUM_DOSYASI.read_text(encoding="utf-8") if OLCUM_DOSYASI.is_file() else "# Ölçüm\n"
        OLCUM_DOSYASI.write_text(
            f"{onceki.rstrip()}\n\n{bolum}", encoding="utf-8", newline="\n"
        )
        print(f"Eklendi: {OLCUM_DOSYASI}")
    return 0


if __name__ == "__main__":
    for akis in (sys.stdout, sys.stderr):
        akis.reconfigure(encoding="utf-8")  # Windows konsolunda Türkçe ve "≤"
    sys.exit(main())
