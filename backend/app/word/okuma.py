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
from collections import Counter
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


# Kesmeyle başlayan, önünde kelime olmayan ek: " ‘ü basketbol", " 'si voleybol". Ekin bağlandığı
# sayı veya kesir metinde yok (ayrı kutuda ya da çizimde); yeniden yazılırsa soru bozulur.
_KOPUK_EK = re.compile(r"(?:^|\s)['‘’`]\w")


def _kopuk_ek_var_mi(metin: str) -> bool:
    return _KOPUK_EK.search(metin) is not None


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


def sorulari_cikar(icerik: bytes) -> OkumaSonucu:
    """Dosyayı okur. Hiç soru yoksa 422 SORU_BULUNAMADI, bozuksa 422 OKUNAMADI."""
    kagit = belge.belgeyi_ac(icerik)
    paragraflar = paragraflari_oku(kagit)

    secilen, tekrar_edenler = _sorulari_sec(paragraflar)
    baslangiclar = {i for i, _ in secilen}

    sorular: list[BulunanSoru] = []
    eslesme: dict[int, dict] = {}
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
            # doğrudur?") önceki satır noktalamayla bitse de sorunun parçasıdır.
            oncul = kurallar.oncul_mu(t)
            cumle_bitti = son_satir.rstrip().endswith(_CUMLE_SONU)
            if not bitisik or (not metin_yok and cumle_bitti and not oncul and not onceki_oncul):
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
        guvenli = guvenli and not _kopuk_ek_var_mi(asil_metin)
        elle_kontrol = kurallar.kesir_var_mi(asil_metin) or not guvenli or bas in tekrar_edenler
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
            # Numara kendi paragrafında ("9)"): yeni metin ilk metin paragrafına yazılır, numara kalır.
            "ciplak": not otomatik and not karisik and not numara.kalan and len(paragraf_adresleri) > 1,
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
