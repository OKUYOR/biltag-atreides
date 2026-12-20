"""Özgün Word dosyasının kopyasında yalnızca değişen soruların paragraflarını yeniden yazar.

Başlık, resim, tablo, kenar boşluğu ve sayfa düzenine dokunulmaz. Soru paragrafında
``pPr`` (otomatik numara dahil) ve yer imleri korunur; yalnızca run'lar yenilenir.
Her cümle ayrı satırdır (``w:br``), satır aralığı 1,5'tir, punto öğrencinin ayarı ile
özgün puntonun büyüğüdür. Metin kutusundaki soruda punto ve aralık özgün kalır, kutu
büyümez; yeni metin sığmıyorsa soru özgün kalır. Alt bilgi işareti sayfa akışına yer
kaplamaz. Öğrenci adı dosyaya hiçbir yerde yazılmaz.
"""

from __future__ import annotations

import copy
import io
import re
import unicodedata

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
# Arial harf genişlikleri (puntonun binde biri). Özgün yazı tipi bilinmez, Arial gibi sayılır
# (Tahoma ve Calibri bundan belirgin geniş değildir); Verdana geniştir.
_GENISLIKLER = {
    harf: genislik
    for genislik, harfler in (
        (222, "ijl‘’"), (278, " !,./:;Ift[]"), (333, "()-r“”"), (500, "Jcksvxyz"),
        (556, "0123456789?_abdeghnopqu"), (611, "FTZ"), (667, "ABEKPSVXY"), (722, "CDHNRUw"),
        (778, "GOQ"), (833, "Mm"), (944, "W"),
    )
    for harf in harfler
}
_VERDANA_KATI = 1.15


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


def _genislik_pt(metin: str, punto: float, yazi_tipi: str) -> float:
    # "ç", "ğ", "İ" gibi harfler eklerinden arındırılıp temel harfin genişliğini alır.
    toplam = sum(
        _GENISLIKLER.get("i" if h == "ı" else unicodedata.normalize("NFD", h)[0], 556)
        for h in metin.replace("\t", "    ")
    )
    return toplam * punto / 1000 * (_VERDANA_KATI if yazi_tipi == "Verdana" else 1)


def _satirlara_bol(metin: str, genislik: float, punto: float, yazi_tipi: str) -> list[str]:
    """Word gibi sözcük sınırından böler; sığmayan tek sözcük kendi satırında kalır."""
    satirlar = []
    for parca in metin.split("\n"):
        satir = ""
        for sozcuk in re.findall(r"\s*\S+", parca) or [""]:
            if satir and _genislik_pt(satir + sozcuk, punto, yazi_tipi) > genislik:
                satirlar.append(satir)
                satir = sozcuk.lstrip()
            else:
                satir += sozcuk
        satirlar.append(satir)
    return satirlar


def kutu_orta_pt(kutu) -> float | None:
    """Metin kutusunun yatay orta noktası (punto, sütun başından); bilinemiyorsa None."""
    kap = kutu.getparent()
    if kap is None:
        return None
    if kap.tag == f"{{{_VML}}}textbox":
        stil = dict(
            (a.strip(), b.strip())
            for a, _, b in (p.partition(":") for p in (kap.getparent().get("style") or "").split(";"))
            if b
        )
        sol, genislik = _uzunluk_pt(stil.get("margin-left", "")), _uzunluk_pt(stil.get("width", ""))
        return None if sol is None or genislik is None else sol + genislik / 2
    kok = next((a for a in kap.iterancestors() if a.tag == f"{{{_WP}}}anchor"), None)
    if kok is None:
        return None
    sol = kok.findtext(f"{{{_WP}}}positionH/{{{_WP}}}posOffset")
    boyut = kok.find(f"{{{_WP}}}extent")
    if sol is None or boyut is None:
        return None
    return (int(sol) + int(boyut.get("cx")) / 2) / _EMU_PT


def _ardindaki_bos_paragraflar(p) -> list:
    """``p``'den sonra aynı kutuda art arda gelen boş satırlar."""
    bos = []
    sonraki = p.getnext()
    while (
        sonraki is not None
        and sonraki.tag == qn("w:p")
        and not belge.paragraf_metni(sonraki).strip()
        and belge.yeniden_yazilabilir_mi(sonraki)
    ):
        bos.append(sonraki)
        sonraki = sonraki.getnext()
    return bos


def _kutuya_yerlestir(
    kutu, eski_paragraflar: list, metin: str, punto: float, yazi_tipi: str, bos_satirlar: list,
    *, son_satir_siniri: bool,
) -> list | None:
    """Yeni metin kutuya sığıyorsa silinecek boş paragraflar; sığmıyorsa None.

    Kutu büyümez; öğretmenin yerleştirdiği şekil ve tablolar kutunun hemen altındadır. Yeni metin
    ilk paragrafa yazılır; boşalan devam paragrafları satır olarak kalır, fazlası silinir: toplam
    yükseklik değişmez, sonraki metin yerinden oynamaz. ``bos_satirlar`` alt sorunun altındaki
    cevap boşluğudur, metin ondan da yer alabilir (bir boş satır kalır). ``son_satir_siniri``:
    özgün son satırın yanında "10 puan" kutusu durabilir; aynı satıra gelen yeni metin ondan
    uzun olamaz. Genişlik bilinemiyorsa sığmıyor sayılır.
    """
    genislik = _kutu_ic_genisligi(kutu)
    if genislik is None or genislik <= 0:
        return None
    eski = [
        satir
        for p in eski_paragraflar
        for satir in _satirlara_bol(belge.paragraf_metni(p).rstrip(), genislik, punto, "Arial")
    ]
    # Ölçü yaklaşıktır; yeni metin az gösterilmesin diye %2 pay bırakılır.
    yeni = _satirlara_bol(metin, genislik * 0.98, punto, yazi_tipi)
    if len(yeni) > len(eski) + max(0, len(bos_satirlar) - 1):
        return None
    if son_satir_siniri and len(yeni) == len(eski):
        sinir = _genislik_pt(eski[-1], punto, "Arial") + punto * 0.75  # bir iki harf payı
        if _genislik_pt(yeni[-1], punto, yazi_tipi) > sinir:
            return None
    devam = eski_paragraflar[1:]
    fazla = max(0, len(yeni) + len(devam) - len(eski))
    silinecek = devam[::-1][:fazla]
    return silinecek + bos_satirlar[: fazla - len(silinecek)]


_HARF = re.compile(r"[^\W\d_]")


def _ornek_run(p):
    """Yeni run'ın biçimini veren run: harf içeren ilk run (ayrı renkli numara etiketi değil)."""
    runlar = p.xpath("./w:r")
    for run in runlar:
        if _HARF.search("".join(t.text or "" for t in run.findall(qn("w:t")))):
            return run
    return runlar[0] if runlar else None


def _etiket_ekle(p, metin: str, rpr_ornegi) -> None:
    """Numara etiketi özgün biçimiyle (renk, yazı tipi, punto) kalır."""
    run_elemani = OxmlElement("w:r")
    if rpr_ornegi is not None:
        run_elemani.append(copy.deepcopy(rpr_ornegi))
    p.append(run_elemani)
    Run(run_elemani, Paragraph(p, None)).text = metin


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


def _numarayi_kaldir(p) -> None:
    """Devam paragrafı numara göstermesin."""
    ppr = p.find(qn("w:pPr"))
    if ppr is not None:
        for np_ in ppr.findall(qn("w:numPr")):
            ppr.remove(np_)


def _soruyu_yaz(kagit, paragraflar: list, kayit: dict, cumleler: list[str], ayarlar: dict) -> None:
    """Gövdede: büyük punto, 1,5 satır aralığı. Metin kutusunda: özgün punto ve aralık; yeni
    metin kutuya sığmıyorsa soru özgün kalır (kutu büyürse altındaki şeklin üstüne biner).

    Numara kendi paragrafındaysa (``ciplak``) numara paragrafı olduğu gibi kalır; yeni metin
    etiketsiz olarak ilk metin paragrafına yazılır. Alt soruda (``etiketsiz``) etiket yazılmaz.
    """
    soru_paragraflari = [paragraflar[a["i"]] for a in kayit["paragraflar"]]
    ciplak = kayit.get("ciplak", False)
    etiketsiz = kayit.get("etiketsiz", False)
    if ciplak:
        soru_paragraflari = soru_paragraflari[1:]
    hedef = soru_paragraflari[0]
    yazi_tipi = YAZI_TIPLERI.get(ayarlar.get("yazi_tipi", "arial"), "Arial")
    ornek = _ornek_run(hedef)
    rpr_ornegi = None if ornek is None else ornek.find(qn("w:rPr"))
    on_ek = "" if kayit["otomatik"] or ciplak or etiketsiz else f"{kayit['etiket']}{kayit['ayirici']}"
    if etiketsiz or ciplak:
        # Baştaki boşluk, madde imine ya da numara şekline yer açar.
        ozgun = belge.paragraf_metni(hedef)
        on_ek = ozgun[: len(ozgun) - len(ozgun.lstrip(" "))]

    kutu = belge.kutusu(hedef)
    if kutu is None:
        yarim_punto = max(float(ayarlar["punto"]) * 2, belge.ozgun_yarim_punto(kagit, hedef))
        _paragrafi_bosalt(hedef)
        Paragraph(hedef, None).paragraph_format.line_spacing = float(ayarlar.get("satir_araligi", 1.5))
        _govdeye_yaz(hedef, on_ek, cumleler, rpr_ornegi, yazi_tipi, yarim_punto, ayarlar)
        # Birden çok paragrafa yayılan soruda yeni metnin tamamı ilk paragrafa yazılır, kalanlar
        # boşaltılır (PDF kuralıyla aynı).
        for p in soru_paragraflari[1:]:
            _paragrafi_bosalt(p)
            _numarayi_kaldir(p)
        return

    # Punto metnin kendisinden alınır; numara etiketi daha büyük olabilir.
    yarim_punto = belge.ozgun_yarim_punto(kagit, hedef, ornek)
    bos = _ardindaki_bos_paragraflar(soru_paragraflari[-1]) if etiketsiz else []
    metin = "\n".join(cumleler)
    silinecek = _kutuya_yerlestir(
        kutu, soru_paragraflari, on_ek + metin, yarim_punto / 2, yazi_tipi, bos,
        son_satir_siniri=not etiketsiz,
    )
    if silinecek is None:
        return

    ilk_run = hedef.find(qn("w:r"))
    ayri_etiket = bool(on_ek) and ilk_run is not None and ilk_run is not ornek
    etiket_rpr = copy.deepcopy(ilk_run.find(qn("w:rPr"))) if ayri_etiket else None
    _paragrafi_bosalt(hedef)
    if ayri_etiket:
        _etiket_ekle(hedef, on_ek, etiket_rpr)
    _run_ekle(hedef, metin if ayri_etiket else on_ek + metin, rpr_ornegi, yazi_tipi, yarim_punto)
    for p in soru_paragraflari[1:]:
        _paragrafi_bosalt(p)
        _numarayi_kaldir(p)
    for p in silinecek:
        p.getparent().remove(p)


def _bos_altbilgi_mi(eleman) -> bool:
    return not eleman.xpath(".//w:r | .//w:tbl | .//w:fldSimple | .//w:sdt")


def _isaret_yaz(paragraf, bolum, isaret_no: int) -> None:
    """İşareti sayfanın sağ alt köşesine sabit bir çerçeveye koyar; çerçeve gövdeyi yukarı itmez."""
    genislik = int(bolum.page_width / 635) if bolum.page_width else 11906  # twip
    yukseklik = int(bolum.page_height / 635) if bolum.page_height else 16838
    cerceve = OxmlElement("w:framePr")
    for ad, deger in (
        ("w", 700), ("h", 220), ("hRule", "exact"), ("wrap", "around"),
        ("vAnchor", "page"), ("hAnchor", "page"), ("x", genislik - 1000), ("y", yukseklik - 440),
    ):
        cerceve.set(qn(f"w:{ad}"), str(deger))
    ppr = paragraf._p.get_or_add_pPr()
    once = {qn("w:pStyle"), qn("w:keepNext"), qn("w:keepLines"), qn("w:pageBreakBefore")}
    ppr.insert(sum(1 for c in ppr if c.tag in once), cerceve)
    bicim = paragraf.paragraph_format
    bicim.space_before = bicim.space_after = Pt(0)
    bicim.line_spacing = 1.0
    paragraf.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraf.add_run(f"{ISARET} {isaret_no}")
    run.font.name = "Arial"
    run.font.size = Pt(ISARET_PUNTO)


def _altbilgileri_isaretle(kagit, isaret_no: int) -> None:
    """Kullanılan her alt bilgiye küçük □ ve sıra numarası ekler (öğrenci adı yok).

    Bağlı (öncekinden miras alan) alt bilgiye ayrıca yazılmaz; ilk bölümde ise python-docx
    tanımı oluşturur. Aynı alt bilgiyi paylaşan bölümlerde işaret bir kez yazılır.
    """
    tek_cift = kagit.settings.odd_and_even_pages_header_footer
    bolumler = []
    for sira, bolum in enumerate(kagit.sections):
        adaylar = [bolum.footer]
        if bolum.different_first_page_header_footer:
            adaylar.append(bolum.first_page_footer)
        if tek_cift:
            adaylar.append(bolum.even_page_footer)
        bolumler.append((sira, bolum, [(a, a._element) for a in adaylar]))
    # Boşluk, işaret yazılmadan önce belirlenir.
    boslar = [e for _, _, adaylar in bolumler for _, e in adaylar if _bos_altbilgi_mi(e)]

    yazilanlar: list = []
    for sira, bolum, adaylar in bolumler:
        for altbilgi, eleman in adaylar:
            if altbilgi.is_linked_to_previous and sira != 0:
                continue
            if any(eleman is y for y in yazilanlar):
                continue
            yazilanlar.append(eleman)
            if any(eleman is b for b in boslar):
                # Boş alt bilgi: var olan boş satır işareti taşır, ardındaki satır yer kaplamaz.
                paragraflar = altbilgi.paragraphs
                _isaret_yaz(paragraflar[0] if paragraflar else altbilgi.add_paragraph(), bolum, isaret_no)
                son = altbilgi.add_paragraph()
                bicim = son.paragraph_format
                bicim.space_before = bicim.space_after = Pt(0)
                bicim.line_spacing = Pt(1)
            else:
                _isaret_yaz(altbilgi.add_paragraph(), bolum, isaret_no)

    for _, bolum, adaylar in bolumler:
        # Boş alt bilgi alt kenar boşluğunun üstünde kalırsa gövde yukarı itilir, sayfa taşar.
        if not all(any(e is b for b in boslar) for _, e in adaylar):
            continue
        kenar, uzaklik = bolum.bottom_margin, bolum.footer_distance
        if kenar is not None and kenar >= 0 and (uzaklik is None or uzaklik > kenar - Pt(2)):
            bolum.footer_distance = max(0, kenar - Pt(2))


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
