"""Word dosyasından soruları ve "hangi soru hangi paragraf" eşlemesini çıkarır.

Soru kuralları PDF ile aynıdır (``app.girdi.sorular``): numara, şık, kişisel bilgi
satırı, cevap alanı, kesir. Otomatik numaralı listelerin etiketi paragrafın başına
eklenip aynı kurallardan geçirilir.

Yeniden yazılması güvenli olmayan soru (resim, formül, alan, şıkların aynı paragrafta
olması...) ``elle_kontrol`` ve ``atla`` ile başlar; eşlemede ``guvenli: false`` olur ve
öğretmen ``atla`` değerini kapatsa bile Word çıktısında asla değiştirilmez.

Numarasız alt sorular (madde imli, ayrı bir metin kutusunda) ait oldukları sorunun ardına
ayrı maddeler olarak eklenir ("1-a)"). Bu etiket kâğıtta yoktur, çıktıya yazılmaz.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from app.girdi import sorular as kurallar
from app.girdi.tipler import BulunanSoru, OkumaSonucu
from app.semalar import ApiHatasi
from app.word import belge, yazma

_CUMLE_SONU = (".", "?", "!", ":", "…")
_EMIR_SONU = re.compile(r"(?:n[ıiuü]z|[ae]y[ıiuü]n)\.$")
"""Yönerge cümlesinin sonu: "bulunuz.", "yazınız.", "tamamlayın."."""
SORU_YOK_MESAJI = "Soru bulunamadı. Soruların numaralı (1. veya 1) gibi) olduğundan emin olun."


@dataclass
class _Paragraf:
    eleman: object
    metin: str
    etiket: str | None
    guvenli: bool
    kutu: object | None = None
    """İçinde bulunduğu metin kutusu; gövdede None. Soru kutu sınırını geçmez."""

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
        sonuc.append(
            _Paragraf(p, belge.paragraf_metni(p), etiket, belge.yeniden_yazilabilir_mi(p), belge.kutusu(p))
        )
    return sonuc


def _sorulari_sec(paragraflar: list[_Paragraf]) -> tuple[list[tuple[int, kurallar.Numara]], set[int]]:
    """Soru başlangıçlarını numara sırasıyla seçer; ikinci değer numarası tekrar eden adaylardır.

    Metin kutularının dosyadaki sırası okuma sırası değildir (iki sütunlu kâğıtta 3, 1, 4, 2...).
    Kutuda aday varsa adaylar numaraya göre dizilir; eşit numarada belgede önce gelen önce gelir.
    Aynı numaradan birden çok aday varsa (sayfa dışında unutulmuş kutu gibi) hangisinin gerçek
    soru olduğu bilinemez; seçilen soru elle kontrole düşer. Kutusuz kâğıtta davranış değişmez.
    """
    adaylar = []
    for i, p in enumerate(paragraflar):
        if not p.tam or kurallar.kisisel_mi(p.tam):
            continue
        numara = kurallar.numara_bul(p.tam)
        if numara is not None:
            adaylar.append((i, numara))
    if not any(paragraflar[i].kutu is not None for i, _ in adaylar):
        return [adaylar[k] for k in kurallar.soru_zinciri_sec([n.no for _, n in adaylar])], set()
    adaylar.sort(key=lambda aday: (aday[1].no, aday[0]))
    secilen = [adaylar[k] for k in kurallar.soru_zinciri_sec([n.no for _, n in adaylar])]
    sayac = Counter(n.no for _, n in adaylar)
    return secilen, {i for i, n in secilen if sayac[n.no] > 1}


def _alt_soru_mu(metin: str) -> bool:
    """Numarasız bloktaki metin kendi başına bir soru ya da yönerge mi (başlık, veri satırı değil)."""
    if len(metin.split()) < 3 or kurallar.cevap_alani_mi(metin):
        return False
    return metin.endswith("?") or _EMIR_SONU.search(metin.lower()) is not None


def _alt_soru_bloklari(paragraflar: list[_Paragraf]) -> list[list[int]]:
    """Hiç numara taşımayan metin kutularındaki soru blokları (paragraf adresleri).

    Boş satır ya da cümle sonu bloğu kapatır. Numaralı bir satır bulunan kutu alınmaz: oradaki
    metin o sorunundur ya da hangi soruya ait olduğu bilinemez.
    """
    kutular: dict[object, list[int]] = {}
    for i, p in enumerate(paragraflar):
        if p.kutu is not None:
            kutular.setdefault(p.kutu, []).append(i)

    bloklar: list[list[int]] = []
    for adresler in kutular.values():
        if any(kurallar.numara_bul(paragraflar[i].tam) for i in adresler if paragraflar[i].tam):
            continue
        blok: list[int] = []
        for i in [*adresler, None]:
            t = "" if i is None else paragraflar[i].tam
            ayrac = not t or kurallar.kisisel_mi(t) or kurallar.cevap_alani_mi(t) or kurallar.sik_mi(t)
            if blok and (
                ayrac
                or (paragraflar[blok[-1]].tam.endswith(_CUMLE_SONU) and not kurallar.soru_koku_mu(t))
            ):
                if _alt_soru_mu(kurallar.satirlari_birlestir([paragraflar[k].tam for k in blok])):
                    bloklar.append(blok)
                blok = []
            if not ayrac:
                blok.append(i)
    return bloklar


def _ust_soru(kagit, paragraflar: list[_Paragraf], baslar: list[int], alt_bas: int) -> int | None:
    """Alt sorunun ait olduğu soru (``baslar`` içindeki sırası).

    Belgede kutudan önce gelen sorulardan, aynı sütundakilerin en yakını; sütun bilinemiyorsa
    en yakını.
    """
    bolum = kagit.sections[0]
    yazi_alani = (bolum.page_width or 0) - (bolum.left_margin or 0) - (bolum.right_margin or 0)
    yari = yazi_alani / 12700 / 2

    def sagda(i: int) -> bool | None:
        orta = yazma.kutu_orta_pt(paragraflar[i].kutu) if paragraflar[i].kutu is not None else None
        return None if orta is None or yari <= 0 else orta > yari

    once = [k for k, bas in enumerate(baslar) if bas < alt_bas]
    sutun = sagda(alt_bas)
    ayni = [k for k in once if sutun is not None and sagda(baslar[k]) == sutun]
    return max(ayni or once, key=lambda k: baslar[k], default=None)


def _alt_soruyu_kur(paragraflar: list[_Paragraf], blok: list[int], etiket: str) -> tuple[dict, dict]:
    asil_metin = kurallar.satirlari_birlestir([paragraflar[i].tam for i in blok])
    guvenli = all(paragraflar[i].guvenli and not _karisik_mi(paragraflar[i]) for i in blok)
    guvenli = guvenli and not kurallar.kopuk_ek_var_mi(asil_metin)
    soru = {
        "etiket": etiket,
        "asil_metin": asil_metin,
        "siklar": None,
        "elle_kontrol": kurallar.kesir_var_mi(asil_metin) or not guvenli,
    }
    kayit = {
        "etiket": etiket,
        "otomatik": False,
        "ayirici": "",
        "guvenli": guvenli,
        "ciplak": False,
        "etiketsiz": True,
        "paragraflar": [{"i": i, "ozet": belge.metin_ozeti(paragraflar[i].metin)} for i in blok],
    }
    return soru, kayit


def sorulari_cikar(icerik: bytes) -> OkumaSonucu:
    """Dosyayı okur. Hiç soru yoksa 422 SORU_BULUNAMADI, bozuksa 422 OKUNAMADI."""
    kagit = belge.belgeyi_ac(icerik)
    paragraflar = paragraflari_oku(kagit)

    secilen, tekrar_edenler = _sorulari_sec(paragraflar)
    baslangiclar = {i for i, _ in secilen}

    bulunanlar: list[tuple[int, int, dict, dict]] = []  # (bas, soru no, soru, eşleme)
    for bas, numara in secilen:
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
        # Soru kendi kutusunun (ya da gövdenin) dışına taşmaz: başka kutunun paragrafı atlanır,
        # aynı kutuda bir sonraki soru başlayınca durulur.
        bitisik = True
        son_satir = ilk.satirlar[-1] if karisik else ilk.tam
        onceki_oncul = False
        for j in range(bas + 1, len(paragraflar)):
            p = paragraflar[j]
            if p.kutu is not ilk.kutu:
                continue
            if j in baslangiclar:
                break
            t = p.tam
            metin_yok = not any(parcalar)
            if not t and metin_yok:
                continue  # yalnız numaralı paragraf ("9)"): metne kadarki boş satırlar bağı koparmaz
            if not t or kurallar.kisisel_mi(t) or kurallar.cevap_alani_mi(t):
                bitisik = False
                continue
            if kurallar.sik_mi(t):
                siklar.extend(kurallar.siklari_ayir(t))
                continue
            if siklar:
                continue  # şıklardan sonra gelen başıboş metin soruya katılmaz
            # "9." ya da "Soru 9:" de noktalamayla biter; metin henüz yoksa ilk metin soruya katılır.
            # Öncül ("I. ...") ve öncüllerden hemen sonraki soru kökü ("ifadelerinden hangileri
            # doğrudur?") önceki satır noktalamayla bitse de sorunun parçasıdır. "Buna göre ..."
            # ile başlayan bitişik paragraf da sorunun kendisidir.
            oncul = kurallar.oncul_mu(t)
            kok = kurallar.soru_koku_mu(t)
            cumle_bitti = son_satir.rstrip().endswith(_CUMLE_SONU)
            if not bitisik or (not metin_yok and cumle_bitti and not oncul and not onceki_oncul and not kok):
                bitisik = False
                continue
            onceki_oncul = oncul
            parcalar.append(t)
            paragraf_adresleri.append(j)
            guvenli = guvenli and p.guvenli and not _karisik_mi(p)
            son_satir = p.satirlar[-1]
        asil_metin = kurallar.satirlari_birlestir(parcalar)
        if not asil_metin:
            continue
        # Kopuk ekin bağlandığı sayı ayrı bir şekilde durur; metin değişirse ona uymaz.
        guvenli = guvenli and not kurallar.kopuk_ek_var_mi(asil_metin)
        elle_kontrol = kurallar.kesir_var_mi(asil_metin) or not guvenli or bas in tekrar_edenler
        soru = {
            "etiket": numara.etiket,
            "asil_metin": asil_metin,
            "siklar": siklar or None,
            "elle_kontrol": elle_kontrol,
        }
        otomatik = ilk.etiket is not None
        ayirici = "" if otomatik else _ayirici(ilk.metin, numara.etiket)
        kayit = {
            "etiket": numara.etiket,
            "otomatik": otomatik,
            "ayirici": ayirici,
            "guvenli": guvenli,
            # Numara kendi paragrafında ("9)"): yeni metin ilk metin paragrafına yazılır, numara kalır.
            "ciplak": not otomatik and not karisik and not numara.kalan and len(paragraf_adresleri) > 1,
            "paragraflar": [
                {"i": i, "ozet": belge.metin_ozeti(paragraflar[i].metin)} for i in paragraf_adresleri
            ],
        }
        bulunanlar.append((bas, numara.no, soru, kayit))

    if not bulunanlar:
        raise ApiHatasi(422, "SORU_BULUNAMADI", SORU_YOK_MESAJI)

    baslar = [bas for bas, *_ in bulunanlar]
    altlar: dict[int | None, list[list[int]]] = {}
    for blok in _alt_soru_bloklari(paragraflar):
        altlar.setdefault(_ust_soru(kagit, paragraflar, baslar, blok[0]), []).append(blok)

    sirali: list[tuple[dict, dict]] = []
    for k, (_, no, soru, kayit) in enumerate(bulunanlar):
        sirali.append((soru, kayit))
        for n, blok in enumerate(altlar.get(k, []), 1):
            etiket = f"{no}-{belge.numarayi_bicimle(n, 'lowerLetter')})"
            sirali.append(_alt_soruyu_kur(paragraflar, blok, etiket))
    sirali.extend(_alt_soruyu_kur(paragraflar, blok, "•") for blok in altlar.get(None, []))

    sorular = [BulunanSoru(sira=sira, **soru) for sira, (soru, _) in enumerate(sirali, 1)]
    eslesme = {sira: kayit for sira, (_, kayit) in enumerate(sirali, 1)}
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
