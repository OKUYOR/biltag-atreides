"""Özgün Word dosyasının kopyasında yalnızca değişen soruların paragraflarını yeniden yazar.

Başlık, resim, tablo, kenar boşluğu ve sayfa düzenine dokunulmaz. Soru paragrafında
``pPr`` (otomatik numara dahil) ve yer imleri korunur; yalnızca run'lar yenilenir.
Her cümle ayrı satırdır (``w:br``), satır aralığı 1,5'tir, punto öğrencinin ayarı ile
özgün puntonun büyüğüdür. Metin kutusundaki soruda punto ve aralık özgün kalır, kutu
büyümez; yeni metin sığmıyorsa soru özgün kalır. Öğrenci adı dosyaya hiçbir yerde yazılmaz.
"""

from __future__ import annotations

import copy
import io
import math
import re

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from app.semalar import ApiHatasi
from app.word import belge

ISARET = "\u25a1"  # □
YAZI_TIPLERI = {"arial": "Arial", "verdana": "Verdana"}
ISARET_PUNTO = 8

BOZUK_MESAJI = "Word dosyası işlenemedi. Kâğıdı yeniden yükleyin."
_KORUNAN_COCUKLAR = {qn("w:pPr"), qn("w:bookmarkStart"), qn("w:bookmarkEnd")}


def _paragrafi_bosalt(p) -> None:
    for cocuk in list(p):
        if cocuk.tag not in _KORUNAN_COCUKLAR:
            p.remove(cocuk)


def _tema_ozniteliklerini_at(rfonts) -> None:
    """``asciiTheme`` gibi öznitelikler ``ascii``'yi sessizce geçersiz kılar; kaldırılır."""
    for ad in list(rfonts.attrib):
        if ad.endswith("Theme"):
            del rfonts.attrib[ad]


def _harf_araligi_ver(rpr, twip: int) -> None:
    """``w:spacing`` şemada ``w:w``, ``w:kern``, ``w:position`` ve ``w:sz``'den önce durur."""
    for eski in rpr.findall(qn("w:spacing")):
        rpr.remove(eski)
    aralik = OxmlElement("w:spacing")
    aralik.set(qn("w:val"), str(twip))
    next(e for e in rpr if e.tag in (qn("w:w"), qn("w:kern"), qn("w:position"), qn("w:sz"))).addprevious(aralik)


def _run_ekle(
    p, metin: str, rpr_ornegi, yazi_tipi: str, yarim_punto: float, *, kalin: bool = False, harf_twip: int = 0
) -> None:
    run_elemani = OxmlElement("w:r")
    if rpr_ornegi is not None:
        run_elemani.append(copy.deepcopy(rpr_ornegi))
    p.append(run_elemani)
    run = Run(run_elemani, Paragraph(p, None))
    run.font.name = yazi_tipi  # ascii ve hAnsi
    run.font.size = Pt(yarim_punto / 2)
    rpr = run_elemani.find(qn("w:rPr"))
    rfonts = rpr.find(qn("w:rFonts"))
    _tema_ozniteliklerini_at(rfonts)
    rfonts.set(qn("w:cs"), yazi_tipi)
    rfonts.set(qn("w:eastAsia"), yazi_tipi)
    sz = rpr.find(qn("w:sz"))
    for eski in rpr.findall(qn("w:szCs")):
        rpr.remove(eski)
    sz_cs = OxmlElement("w:szCs")
    sz_cs.set(qn("w:val"), sz.get(qn("w:val")))
    sz.addnext(sz_cs)
    if kalin:
        run.font.bold = True
    if harf_twip:
        _harf_araligi_ver(rpr, harf_twip)
    run.text = metin  # "\n" -> w:br, "\t" -> w:tab


def _ozetler_uyuyor_mu(paragraflar: list, kayit: dict) -> bool:
    for adres in kayit["paragraflar"]:
        i = adres["i"]
        if i >= len(paragraflar) or belge.metin_ozeti(belge.paragraf_metni(paragraflar[i])) != adres["ozet"]:
            return False
    return True


_VML = "urn:schemas-microsoft-com:vml"
_WPS = "http://schemas.microsoft.com/office/word/2010/wordprocessingShape"
_WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
_EMU_PT = 12700
_BIRIM_PT = {"pt": 1.0, "in": 72.0, "cm": 72 / 2.54, "mm": 72 / 25.4, "px": 0.75, "pc": 12.0}
# Ortalama harf genişliği / punto. Özgün yazı tipi bilinmez, Arial gibi sayılır; Verdana geniştir.
_HARF_ORANI = {"Arial": 0.5, "Verdana": 0.6}
_OZGUN_HARF_ORANI = 0.5


def _uzunluk_pt(deger: str) -> float | None:
    """VML uzunluğu ("258.8pt", "1in", "0") → punto; birimsiz değer EMU sayılır."""
    deger = deger.strip()
    eslesme = re.fullmatch(r"(-?\d+(?:\.\d+)?)([a-z]*)", deger)
    if eslesme is None:
        return None
    sayi, birim = float(eslesme.group(1)), eslesme.group(2)
    if not birim:
        return sayi / _EMU_PT
    return sayi * _BIRIM_PT[birim] if birim in _BIRIM_PT else None


def _vml_ic_genislik(textbox) -> float | None:
    sekil = textbox.getparent()
    stil = dict(
        (a.strip(), b.strip()) for a, _, b in (p.partition(":") for p in (sekil.get("style") or "").split(";")) if b
    )
    genislik = _uzunluk_pt(stil.get("width", ""))
    if genislik is None:
        return None
    ic = [_uzunluk_pt(p) for p in (textbox.get("inset") or "7.2pt,3.6pt,7.2pt,3.6pt").split(",")]
    sol = ic[0] if len(ic) > 0 and ic[0] is not None else 7.2
    sag = ic[2] if len(ic) > 2 and ic[2] is not None else 7.2
    return genislik - sol - sag


def _wps_ic_genislik(txbx) -> float | None:
    sekil = txbx.getparent()
    kok = next((a for a in sekil.iterancestors() if a.tag in (f"{{{_WP}}}anchor", f"{{{_WP}}}inline")), None)
    boyut = kok.find(f"{{{_WP}}}extent") if kok is not None else None
    if boyut is None or not (boyut.get("cx") or "").isdigit():
        return None
    govde = sekil.find(f"{{{_WPS}}}bodyPr")
    sol = int(govde.get("lIns", 91440)) if govde is not None else 91440
    sag = int(govde.get("rIns", 91440)) if govde is not None else 91440
    return (int(boyut.get("cx")) - sol - sag) / _EMU_PT


def _kutu_ic_genisligi(kutu) -> float | None:
    """Metin kutusunun yazı alanı genişliği (punto); bilinemiyorsa None."""
    kap = kutu.getparent()
    if kap is None:
        return None
    if kap.tag == f"{{{_VML}}}textbox":
        return _vml_ic_genislik(kap)
    if kap.tag == f"{{{_WPS}}}txbx":
        return _wps_ic_genislik(kap)
    return None


def _satir_sayisi(metin: str, genislik: float, punto: float, oran: float) -> int:
    return sum(max(1, math.ceil(len(parca) * oran * punto / genislik)) for parca in metin.split("\n"))


def _kutuya_sigar_mi(kutu, eski_paragraflar: list, metin: str, punto: float, yazi_tipi: str) -> bool:
    """Yeni metin, aynı puntoda, sorunun özgün paragraflarından fazla satır tutmuyor mu.

    Kutu büyümez; öğretmenin yerleştirdiği şekil ve tablolar kutunun hemen altındadır. Özgün
    metin kutuya sığdığı için satır sayısı aşılmıyorsa yeni metin de sığar. Boşaltılan her
    paragraf bir boş satır olarak kalır. Genişlik bilinemiyorsa sığmıyor sayılır.
    """
    genislik = _kutu_ic_genisligi(kutu)
    if genislik is None or genislik <= 0:
        return False
    eski = sum(
        _satir_sayisi(belge.paragraf_metni(p), genislik, punto, _OZGUN_HARF_ORANI) for p in eski_paragraflar
    )
    yeni = _satir_sayisi(metin, genislik, punto, _HARF_ORANI.get(yazi_tipi, 0.6)) + len(eski_paragraflar) - 1
    return yeni <= eski


_HARF = re.compile(r"[^\W\d_]")


def _ornek_rpr(p):
    """Yeni run'ın biçimi: harf içeren ilk run (numara etiketi ayrı renkteyse onu almaz)."""
    runlar = p.xpath("./w:r")
    for run in runlar:
        if _HARF.search("".join(t.text or "" for t in run.findall(qn("w:t")))):
            return run.find(qn("w:rPr"))
    return runlar[0].find(qn("w:rPr")) if runlar else None


def _govdeye_yaz(p, on_ek: str, cumleler: list[str], rpr_ornegi, yazi_tipi: str, yarim_punto: float, ayarlar: dict) -> None:
    """Öğrencinin ek okuma ayarlarıyla yazar. Numaradaki rakam kalınlaştırılmaz."""
    govde = ("\n\n" if ayarlar.get("cumle_boslugu") else "\n").join(cumleler)
    # Harf aralığı puntonun 0,12'si; Word birimi twip (puntonun 1/20'si).
    harf_twip = round(yarim_punto / 2 * 0.12 * 20) if ayarlar.get("harf_araligi") else 0
    if not ayarlar.get("kalin_sayilar"):
        _run_ekle(p, on_ek + govde, rpr_ornegi, yazi_tipi, yarim_punto, harf_twip=harf_twip)
        return
    if on_ek:
        _run_ekle(p, on_ek, rpr_ornegi, yazi_tipi, yarim_punto, harf_twip=harf_twip)
    for sira, parca in enumerate(re.split(r"(\d+)", govde)):
        if parca:
            _run_ekle(p, parca, rpr_ornegi, yazi_tipi, yarim_punto, kalin=sira % 2 == 1, harf_twip=harf_twip)


def _soruyu_yaz(kagit, paragraflar: list, kayit: dict, cumleler: list[str], ayarlar: dict) -> None:
    """Gövdede: büyük punto, 1,5 satır aralığı. Metin kutusunda: özgün punto ve aralık; yeni
    metin kutuya sığmıyorsa soru özgün kalır (kutu büyürse altındaki şeklin üstüne biner).

    Numara kendi paragrafındaysa (``ciplak``) numara paragrafı olduğu gibi kalır; yeni metin
    etiketsiz olarak ilk metin paragrafına yazılır.
    """
    soru_paragraflari = [paragraflar[a["i"]] for a in kayit["paragraflar"]]
    ciplak = kayit.get("ciplak", False)
    if ciplak:
        soru_paragraflari = soru_paragraflari[1:]
    hedef = soru_paragraflari[0]
    ozgun_yarim = belge.ozgun_yarim_punto(kagit, hedef)
    yazi_tipi = YAZI_TIPLERI.get(ayarlar.get("yazi_tipi", "arial"), "Arial")
    rpr_ornegi = _ornek_rpr(hedef)

    metin = "\n".join(cumleler)
    on_ek = ""
    if not kayit["otomatik"] and not ciplak:
        on_ek = f"{kayit['etiket']}{kayit['ayirici']}"
        metin = f"{on_ek}{metin}"

    kutu = belge.kutusu(hedef)
    if kutu is None:
        yarim_punto = max(float(ayarlar["punto"]) * 2, ozgun_yarim)
    else:
        yarim_punto = ozgun_yarim
        if not _kutuya_sigar_mi(kutu, soru_paragraflari, metin, yarim_punto / 2, yazi_tipi):
            return

    _paragrafi_bosalt(hedef)
    if kutu is None:
        Paragraph(hedef, None).paragraph_format.line_spacing = float(ayarlar.get("satir_araligi", 1.5))
        _govdeye_yaz(hedef, on_ek, cumleler, rpr_ornegi, yazi_tipi, yarim_punto, ayarlar)
    else:
        _run_ekle(hedef, metin, rpr_ornegi, yazi_tipi, yarim_punto)

    # Birden çok paragrafa yayılan soruda yeni metnin tamamı ilk paragrafa yazılır, kalanlar
    # boşaltılır (PDF kuralıyla aynı). Boş paragraf numara göstermesin diye numPr kaldırılır.
    for p in soru_paragraflari[1:]:
        _paragrafi_bosalt(p)
        ppr = p.find(qn("w:pPr"))
        if ppr is not None:
            for np_ in ppr.findall(qn("w:numPr")):
                ppr.remove(np_)


def _altbilgileri_isaretle(kagit, isaret_no: int) -> None:
    """Kullanılan her alt bilgiye küçük □ ve sıra numarası ekler (öğrenci adı yok).

    Bağlı (öncekinden miras alan) alt bilgiye ayrıca yazılmaz; ilk bölümde ise python-docx
    tanımı oluşturur. Aynı alt bilgiyi paylaşan bölümlerde işaret bir kez yazılır.
    """
    tek_cift = kagit.settings.odd_and_even_pages_header_footer
    yazilanlar: list = []
    for sira, bolum in enumerate(kagit.sections):
        adaylar = [bolum.footer]
        if bolum.different_first_page_header_footer:
            adaylar.append(bolum.first_page_footer)
        if tek_cift:
            adaylar.append(bolum.even_page_footer)
        for altbilgi in adaylar:
            if altbilgi.is_linked_to_previous and sira != 0:
                continue
            eleman = altbilgi._element
            if any(eleman is y for y in yazilanlar):
                continue
            yazilanlar.append(eleman)
            paragraf = altbilgi.add_paragraph()
            paragraf.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            run = paragraf.add_run(f"{ISARET} {isaret_no}")
            run.font.name = "Arial"
            run.font.size = Pt(ISARET_PUNTO)


def word_olustur(
    icerik: bytes, eslesme: dict, cumleler: dict[str, list[str]], ayarlar: dict, isaret_no: int
) -> bytes:
    """Özgün dosyanın kopyasını üretir.

    ``cumleler``: soru kimliği → yeni cümleler; yalnızca değişen sorular verilir. Eşlemede
    ``guvenli: false`` olan soru verilse bile değiştirilmez. Paragraf özeti uymazsa (dosya
    eşlemeden sonra değişmiş) hiçbir şey yazılmaz, 500 döner; yanlış paragrafa yazılmaz.
    """
    kagit = belge.belgeyi_ac(icerik)
    # Sürüm 1 eşlemesi metin kutuları okunmadan önce yazıldı; adresleri eski gezintiye göredir.
    paragraflar = belge.paragraflar(kagit, kutular=eslesme.get("surum", 1) >= 2)
    if len(paragraflar) != eslesme["paragraf_sayisi"]:
        raise ApiHatasi(500, "WORD_ESLESME_BOZUK", BOZUK_MESAJI)
    for soru_id, yeni in cumleler.items():
        kayit = eslesme["sorular"].get(soru_id)
        if kayit is None or not kayit["guvenli"] or not yeni:
            continue
        if not _ozetler_uyuyor_mu(paragraflar, kayit):
            raise ApiHatasi(500, "WORD_ESLESME_BOZUK", BOZUK_MESAJI)
        _soruyu_yaz(kagit, paragraflar, kayit, yeni, ayarlar)
    _altbilgileri_isaretle(kagit, isaret_no)
    cikti = io.BytesIO()
    kagit.save(cikti)
    return cikti.getvalue()
