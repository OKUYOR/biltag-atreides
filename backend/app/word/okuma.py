"""Word dosyasından soruları ve "hangi soru hangi paragraf" eşlemesini çıkarır.

Soru kuralları PDF ile aynıdır (``app.girdi.sorular``): numara, şık, kişisel bilgi
satırı, cevap alanı, kesir. Otomatik numaralı listelerin etiketi paragrafın başına
eklenip aynı kurallardan geçirilir.

Yeniden yazılması güvenli olmayan soru (resim, formül, alan, şıkların aynı paragrafta
olması...) ``elle_kontrol`` ve ``atla`` ile başlar; eşlemede ``guvenli: false`` olur ve
öğretmen ``atla`` değerini kapatsa bile Word çıktısında asla değiştirilmez.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.girdi import sorular as kurallar
from app.girdi.tipler import BulunanSoru, OkumaSonucu
from app.semalar import ApiHatasi
from app.word import belge

_CUMLE_SONU = (".", "?", "!", ":", "…")
SORU_YOK_MESAJI = "Soru bulunamadı. Soruların numaralı (1. veya 1) gibi) olduğundan emin olun."


@dataclass
class _Paragraf:
    eleman: object
    metin: str
    etiket: str | None
    guvenli: bool

    @property
    def satirlar(self) -> list[str]:
        """Satır sonlarıyla bölünmüş, boşlukları sadeleştirilmiş satırlar; numara etiketi ilk satırda."""
        satirlar = [" ".join(s.split()) for s in self.metin.split("\n")]
        if self.etiket:
            satirlar[0] = f"{self.etiket} {satirlar[0]}".strip()
        return satirlar

    @property
    def tam(self) -> str:
        return " ".join(" ".join(self.satirlar).split())


def _karisik_mi(p: _Paragraf) -> bool:
    """Paragrafın ilk satırından sonra şık, numara veya cevap alanı varsa tek soru değildir."""
    for satir in p.satirlar[1:]:
        if satir and (kurallar.sik_mi(satir) or kurallar.numara_bul(satir) or kurallar.cevap_alani_mi(satir)):
            return True
    return False


def paragraflari_oku(kagit) -> list[_Paragraf]:
    numaralama = belge.Numaralama(kagit)
    sonuc = []
    for p in belge.paragraflar(kagit):
        # Boş olsa da numaralı paragraf sayacı ilerletir; bu yüzden hepsi gezilir.
        etiket = numaralama.etiket(p)
        sonuc.append(_Paragraf(p, belge.paragraf_metni(p), etiket, belge.yeniden_yazilabilir_mi(p)))
    return sonuc


def sorulari_cikar(icerik: bytes) -> OkumaSonucu:
    """Dosyayı okur. Hiç soru yoksa 422 SORU_BULUNAMADI, bozuksa 422 OKUNAMADI."""
    kagit = belge.belgeyi_ac(icerik)
    paragraflar = paragraflari_oku(kagit)

    adaylar = []
    for i, p in enumerate(paragraflar):
        if not p.tam or kurallar.kisisel_mi(p.tam):
            continue
        numara = kurallar.numara_bul(p.tam)
        if numara is not None:
            adaylar.append((i, numara))
    secilen = [adaylar[k] for k in kurallar.soru_zinciri_sec([n.no for _, n in adaylar])]

    sorular: list[BulunanSoru] = []
    eslesme: dict[int, dict] = {}
    for sira_no, (bas, numara) in enumerate(secilen):
        son = secilen[sira_no + 1][0] if sira_no + 1 < len(secilen) else len(paragraflar)
        ilk = paragraflar[bas]
        parcalar = [numara.kalan]
        paragraf_adresleri = [bas]
        siklar: list[str] = []
        karisik = _karisik_mi(ilk)
        guvenli = ilk.guvenli and not karisik
        if karisik:
            # Soru metni yalnızca ilk satırdır; sonraki satırlardaki şıklar soruya aittir.
            ilk_numara = kurallar.numara_bul(ilk.satirlar[0])
            parcalar = [ilk_numara.kalan if ilk_numara else ""]
            for satir in ilk.satirlar[1:]:
                if kurallar.sik_mi(satir):
                    siklar.extend(kurallar.siklari_ayir(satir))
        # Devam paragrafı yalnızca soru paragrafına BİTİŞİKSE ve önceki paragraf cümle sonu
        # noktalamasıyla bitmiyorsa soruya katılır. Aksi hâlde yönerge, başlık, boş satır gibi
        # soruya ait olmayan metinler soruyla birlikte silinirdi; emin olunmayan özgün kalır.
        bitisik = True
        son_satir = ilk.satirlar[-1] if karisik else ilk.tam
        for j in range(bas + 1, son):
            p = paragraflar[j]
            t = p.tam
            if not t or kurallar.kisisel_mi(t) or kurallar.cevap_alani_mi(t):
                bitisik = False
                continue
            if kurallar.sik_mi(t):
                siklar.extend(kurallar.siklari_ayir(t))
                continue
            if siklar:
                continue  # şıklardan sonra gelen başıboş metin soruya katılmaz
            if not bitisik or son_satir.rstrip().endswith(_CUMLE_SONU):
                bitisik = False
                continue
            parcalar.append(t)
            paragraf_adresleri.append(j)
            guvenli = guvenli and p.guvenli and not _karisik_mi(p)
            son_satir = p.satirlar[-1]
        asil_metin = kurallar.satirlari_birlestir(parcalar)
        if not asil_metin:
            continue
        elle_kontrol = kurallar.kesir_var_mi(asil_metin) or not guvenli
        sira = len(sorular) + 1
        sorular.append(
            BulunanSoru(
                sira=sira,
                etiket=numara.etiket,
                asil_metin=asil_metin,
                siklar=siklar or None,
                elle_kontrol=elle_kontrol,
            )
        )
        otomatik = ilk.etiket is not None
        ayirici = "" if otomatik else _ayirici(ilk.metin, numara.etiket)
        eslesme[sira] = {
            "etiket": numara.etiket,
            "otomatik": otomatik,
            "ayirici": ayirici,
            "guvenli": guvenli,
            "paragraflar": [
                {"i": i, "ozet": belge.metin_ozeti(paragraflar[i].metin)} for i in paragraf_adresleri
            ],
        }

    if not sorular:
        raise ApiHatasi(422, "SORU_BULUNAMADI", SORU_YOK_MESAJI)
    return OkumaSonucu(
        sayfalar=[],
        sorular=sorular,
        goruntuler=[],
        kaynak="docx",
        word_eslesme={"paragraf_sayisi": len(paragraflar), "sorular": eslesme},
    )


def _ayirici(metin: str, etiket: str) -> str:
    """Elle yazılmış etiketten sonraki ayırıcı (sekme veya boşluk), özgün hâliyle."""
    govde = metin.lstrip()
    # Etiket "1." ya da "Soru 1" gibi; boşluklar sadeleştirilmiş olabilir, bu yüzden ilk
    # rakam/noktalamadan sonrası aranır.
    eslesme = re.match(r"^\s*(?:soru\s*)?\d{1,3}\s?[.):\-]?([ \t]+)", govde, flags=re.IGNORECASE)
    if eslesme is None:
        return " "
    return "\t" if "\t" in eslesme.group(1) else " "
