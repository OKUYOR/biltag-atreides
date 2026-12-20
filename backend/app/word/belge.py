"""OOXML yardımcıları: paragraf gezintisi, otomatik numara, güvenli yazım denetimi, punto.

Okuma ve yazma AYNI gezintiyi kullanır (``paragraflar``); paragraf adresi bu listedeki
sıradır. Metin kutularının paragrafları da gezilir; yeni Word kutuyu ``mc:Choice`` (DrawingML)
ve ``mc:Fallback`` (VML) altında iki kez yazar, bu yüzden ``mc:Fallback`` altındaki kopya
atlanır. Yalnızca VML olan eski kutularda Fallback yoktur, kutu bir kez sayılır.
"""

from __future__ import annotations

import hashlib
import io
import zipfile
from dataclasses import dataclass

from docx import Document
from docx.document import Document as BelgeTipi
from docx.oxml.ns import qn

from app.semalar import ApiHatasi

# Açılmış toplam boyut sınırı; küçük bir zip'in devasa açılmasına (zip bombası) karşı.
EN_FAZLA_ACILMIS_BAYT = 200 * 1024 * 1024
VARSAYILAN_YARIM_PUNTO = 20.0
"""Hiçbir yerde boyut tanımlı değilse Word 10 punto kullanır."""

OKUNAMADI_MESAJI = "Word dosyası okunamadı. Dosya bozuk olabilir; PDF olarak kaydedip yükleyin."

# Paragrafın doğrudan çocukları: bunlar varken yeniden yazmak içerik kaybettirmez.
_GUVENLI_PARAGRAF_COCUKLARI = {
    qn("w:pPr"),
    qn("w:bookmarkStart"),
    qn("w:bookmarkEnd"),
    qn("w:proofErr"),
    qn("w:r"),
}
# Bir run'ın içinde yazılabilecek şeyler.
_GUVENLI_RUN_COCUKLARI = {
    qn("w:rPr"),
    qn("w:t"),
    qn("w:tab"),
    qn("w:br"),
    qn("w:lastRenderedPageBreak"),
}
_OKUNUR_RUN_YOLLARI = "./w:r | ./w:hyperlink/w:r | ./w:ins/w:r | ./w:smartTag/w:r"


# --- Dosyayı açma ----------------------------------------------------------------------------


def belgeyi_ac(icerik: bytes) -> BelgeTipi:
    """Bozuk zip, ``word/document.xml`` olmayan zip veya aşırı büyük içerik: 422 OKUNAMADI."""
    try:
        with zipfile.ZipFile(io.BytesIO(icerik)) as zip_dosyasi:
            bilgiler = zip_dosyasi.infolist()
            if sum(b.file_size for b in bilgiler) > EN_FAZLA_ACILMIS_BAYT:
                raise ApiHatasi(422, "OKUNAMADI", OKUNAMADI_MESAJI)
            if "word/document.xml" not in {b.filename for b in bilgiler}:
                raise ApiHatasi(422, "OKUNAMADI", OKUNAMADI_MESAJI)
        return Document(io.BytesIO(icerik))
    except ApiHatasi:
        raise
    except Exception:  # bozuk zip, bozuk XML, eksik parça: ayrıntı yanıta sızmaz
        raise ApiHatasi(422, "OKUNAMADI", OKUNAMADI_MESAJI) from None


_MC_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"


def paragraflar(belge: BelgeTipi, kutular: bool = True) -> list:
    """Gövde, tablo hücresi ve metin kutusu paragrafları, belge sırasıyla.

    ``kutular=False`` eski gezintidir (metin kutuları hariç); kutular okunmadan önce kaydedilmiş
    eşlemelerin paragraf adresleri bununla bozulmadan kalır.
    """
    sonuc = []
    for p in belge.element.body.iter(qn("w:p")):
        atalar = [ata.tag for ata in p.iterancestors()]
        if kutular:
            if _MC_FALLBACK in atalar:
                continue
        elif qn("w:txbxContent") in atalar:
            continue
        sonuc.append(p)
    return sonuc


def kutusu(p):
    """Paragrafı içeren en içteki metin kutusu (``w:txbxContent``); gövdedeyse None."""
    return next((ata for ata in p.iterancestors() if ata.tag == qn("w:txbxContent")), None)


# --- Paragraf metni ve güvenlik --------------------------------------------------------------


def paragraf_metni(p) -> str:
    """Run metni; ``w:tab`` sekme, düz ``w:br`` satır sonu olur. Numara etiketi dahil değildir."""
    parcalar: list[str] = []
    for run in p.xpath(_OKUNUR_RUN_YOLLARI):
        for cocuk in run:
            if cocuk.tag == qn("w:t"):
                parcalar.append(cocuk.text or "")
            elif cocuk.tag == qn("w:tab"):
                parcalar.append("\t")
            elif cocuk.tag == qn("w:br") and cocuk.get(qn("w:type")) in (None, "textWrapping"):
                parcalar.append("\n")
    return "".join(parcalar)


def yeniden_yazilabilir_mi(p) -> bool:
    """Beyaz liste: yalnızca bilinen güvenli öğeler varsa paragraf yeniden yazılabilir.

    Resim, formül, alan, içerik denetimi, değişiklik izi, dipnot göndermesi, sayfa
    sonu gibi her şey (kara liste değil) paragrafı "dokunma" yapar.
    """
    for cocuk in p:
        if cocuk.tag not in _GUVENLI_PARAGRAF_COCUKLARI:
            return False
        if cocuk.tag != qn("w:r"):
            continue
        for alt in cocuk:
            if alt.tag not in _GUVENLI_RUN_COCUKLARI:
                return False
            if alt.tag == qn("w:br") and alt.get(qn("w:type")) not in (None, "textWrapping"):
                return False
    return True


def metin_ozeti(metin: str) -> str:
    """Yazmadan önce paragrafın değişmediğini doğrulamak için kısa özet."""
    return hashlib.sha256(metin.encode("utf-8")).hexdigest()[:16]


# --- Otomatik numara -------------------------------------------------------------------------


def _roma(n: int) -> str:
    sayilar = [(1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"),
               (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    sonuc = ""
    for deger, harf in sayilar:
        while n >= deger:
            sonuc += harf
            n -= deger
    return sonuc


def numarayi_bicimle(n: int, bicim: str) -> str:
    if bicim == "decimalZero":
        return f"{n:02d}"
    if bicim in ("lowerLetter", "upperLetter"):
        harf = chr(ord("a") + (n - 1) % 26) * ((n - 1) // 26 + 1)
        return harf.upper() if bicim == "upperLetter" else harf
    if bicim in ("lowerRoman", "upperRoman"):
        roma = _roma(max(n, 1))
        return roma.upper() if bicim == "upperRoman" else roma
    return str(n)


def _val(eleman, ad: str) -> str | None:
    alt = eleman.find(qn(ad)) if eleman is not None else None
    return alt.get(qn("w:val")) if alt is not None else None


@dataclass
class _Seviye:
    bicim: str
    metin: str
    baslangic: int


class Numaralama:
    """Paragraflara belge sırasıyla otomatik numara etiketi verir ("1.", "a)", ...).

    Numara doğrudan ``w:numPr`` ile ya da paragraf stili zinciriyle (``basedOn``) gelebilir.
    Her numaralı paragraf, boş olsa bile, sayacı ilerletir; Word da böyle sayar.
    """

    def __init__(self, belge: BelgeTipi) -> None:
        self._stiller = {s.get(qn("w:styleId")): s for s in belge.styles.element.findall(qn("w:style"))}
        self._varsayilan_stil = next(
            (sid for sid, s in self._stiller.items()
             if s.get(qn("w:type")) == "paragraph" and s.get(qn("w:default")) in ("1", "true")),
            None,
        )
        try:
            self._numaralama = belge.part.numbering_part.element
        except Exception:
            self._numaralama = None
        self._sayaclar: dict[tuple, dict[int, int]] = {}
        self._soyut: dict[str, object] = {}
        self._sayilar: dict[str, object] = {}
        if self._numaralama is not None:
            for a in self._numaralama.findall(qn("w:abstractNum")):
                self._soyut[a.get(qn("w:abstractNumId"))] = a
            for n in self._numaralama.findall(qn("w:num")):
                self._sayilar[n.get(qn("w:numId"))] = n

    def _numpr(self, p) -> tuple[str, int] | None:
        num_id = ilvl = None
        ppr = p.find(qn("w:pPr"))
        stil = _val(ppr, "w:pStyle") or self._varsayilan_stil
        if ppr is not None:
            np_ = ppr.find(qn("w:numPr"))
            num_id, ilvl = _val(np_, "w:numId"), _val(np_, "w:ilvl")
        gorulen: set[str] = set()
        while stil and stil not in gorulen and (num_id is None or ilvl is None):
            gorulen.add(stil)
            s = self._stiller.get(stil)
            if s is None:
                break
            np_ = s.find(f"{qn('w:pPr')}/{qn('w:numPr')}")
            if num_id is None:
                num_id = _val(np_, "w:numId")
            if ilvl is None:
                ilvl = _val(np_, "w:ilvl")
            stil = _val(s, "w:basedOn")
        if num_id is None or num_id == "0":
            return None
        return num_id, int(ilvl or 0)

    def _seviye(self, num_id: str, ilvl: int) -> _Seviye | None:
        sayi = self._sayilar.get(num_id)
        if sayi is None:
            return None
        soyut = self._soyut.get(_val(sayi, "w:abstractNumId") or "")
        if soyut is None:
            return None
        tanim = next((l for l in soyut.findall(qn("w:lvl")) if l.get(qn("w:ilvl")) == str(ilvl)), None)
        if tanim is None:
            return None
        baslangic = int(_val(tanim, "w:start") or 1)
        for o in sayi.findall(qn("w:lvlOverride")):
            if o.get(qn("w:ilvl")) == str(ilvl) and _val(o, "w:startOverride") is not None:
                baslangic = int(_val(o, "w:startOverride"))
        return _Seviye(_val(tanim, "w:numFmt") or "decimal", _val(tanim, "w:lvlText") or "", baslangic)

    def _anahtar(self, num_id: str) -> tuple:
        sayi = self._sayilar.get(num_id)
        if sayi is not None and sayi.findall(qn("w:lvlOverride")):
            return ("n", num_id)
        return ("a", _val(sayi, "w:abstractNumId") if sayi is not None else num_id)

    def etiket(self, p) -> str | None:
        """Paragrafın otomatik numara etiketi; numarasız veya madde imli ise None."""
        bilgi = self._numpr(p)
        if bilgi is None:
            return None
        num_id, ilvl = bilgi
        seviye = self._seviye(num_id, ilvl)
        if seviye is None or seviye.bicim in ("bullet", "none"):
            return None
        sayaclar = self._sayaclar.setdefault(self._anahtar(num_id), {})
        sayaclar[ilvl] = sayaclar[ilvl] + 1 if ilvl in sayaclar else seviye.baslangic
        for k in [k for k in sayaclar if k > ilvl]:
            del sayaclar[k]
        etiket = seviye.metin
        for k in range(ilvl + 1):
            ust = self._seviye(num_id, k)
            if ust is None:
                continue
            deger = sayaclar.get(k, ust.baslangic)
            etiket = etiket.replace(f"%{k + 1}", numarayi_bicimle(deger, ust.bicim))
        return etiket.strip() or None


# --- Punto -----------------------------------------------------------------------------------


def _stil_zinciri(stiller: dict, stil_kimligi: str | None):
    gorulen: set[str] = set()
    while stil_kimligi and stil_kimligi not in gorulen:
        gorulen.add(stil_kimligi)
        s = stiller.get(stil_kimligi)
        if s is None:
            return
        yield s
        stil_kimligi = _val(s, "w:basedOn")


def ozgun_yarim_punto(belge: BelgeTipi, p, run=None) -> float:
    """``run``'ın (verilmezse paragrafın ilk run'ının) boyutu: run → karakter stili → paragraf stili zinciri → belge varsayılanı → 10 pt.

    Dönüş yarım puntodur (Word ``w:sz`` biriminde). python-docx miras alınan boyutu
    ``None`` döndürür; bu yüzden zincir elle gezilir.
    """
    stiller = {s.get(qn("w:styleId")): s for s in belge.styles.element.findall(qn("w:style"))}
    if run is None:
        run = next(iter(p.xpath(_OKUNUR_RUN_YOLLARI)), None)
    rpr = run.find(qn("w:rPr")) if run is not None else None
    deger = _val(rpr, "w:sz")
    if deger is None and rpr is not None:
        deger = next((d for s in _stil_zinciri(stiller, _val(rpr, "w:rStyle"))
                      if (d := _val(s.find(qn("w:rPr")), "w:sz")) is not None), None)
    if deger is None:
        ppr = p.find(qn("w:pPr"))
        stil = _val(ppr, "w:pStyle") or next(
            (sid for sid, s in stiller.items()
             if s.get(qn("w:type")) == "paragraph" and s.get(qn("w:default")) in ("1", "true")),
            None,
        )
        deger = next((d for s in _stil_zinciri(stiller, stil)
                      if (d := _val(s.find(qn("w:rPr")), "w:sz")) is not None), None)
    if deger is None:
        varsayilan = belge.styles.element.find(f"{qn('w:docDefaults')}/{qn('w:rPrDefault')}/{qn('w:rPr')}")
        deger = _val(varsayilan, "w:sz")
    try:
        return float(deger) if deger is not None else VARSAYILAN_YARIM_PUNTO
    except ValueError:
        return VARSAYILAN_YARIM_PUNTO
