"""Modele giden istekleri kuran fonksiyonlar.

Bu fonksiyonlar öğrenci nesnesi almaz; yalnızca soru metni ve sayısal ayar alır
(AGENTS.md kural 1, docs/06-kimlik-ve-yetki.md). Gövde biçimi docs/11-ornek-json.md
bölüm 1'dir ve C kolunun `LlmUyarlamaIstegi` şemasıyla doğrulanır.
"""

from __future__ import annotations

import json
from collections.abc import Sequence

from app.llm import LlmIstegi
from app.semalar import LlmUyarlamaIstegi

UYARLAMA_SISTEMI = """\
İlkokul matematik sorularını okumada zorlanan öğrenciler için kısa cümlelere bölüyorsun.
Sana JSON olarak bir soru verilecek. Soruyu aynı soru olarak, aynı zorlukta kısa cümlelerle yeniden yaz.
Kurallar:
- Her cümlede tek bilgi olsun. Özne başta, fiil sonda olsun.
- Her cümle en fazla ayarlar.max_kelime kelime olsun.
- Sayıları rakamla ve aynen yaz. Sayı ekleme, çıkarma veya değiştirme. Özel adları değiştirme.
- "değil", "hariç", "yalnızca", "sadece", "en az", "en fazla", "en çok" gibi kelimeleri koru.
- Sorunun ne sorduğunu ve işlemin yönünü değiştirme.
- İpucu, açıklama, çözüm, sonuç veya yeni bilgi ekleme. Soruyu çözme.
- Öncüller (I., II., III.) varsa her birini numarasıyla ve kelimesi kelimesine aynen yaz; değiştirme ve bölme.
- Şıklar varsa yalnızca bilgi içindir: onları değiştirme ve cümlelere yazma.
- Son cümle soruyu sorsun.
Yalnızca şu biçimde JSON döndür: {"cumleler": ["...", "..."]}"""

ISLEM_SISTEMI = """\
Sana JSON olarak bir matematik problemi metni verilecek. Problemi çözmek için gereken işlemi tek bir ifade olarak yaz.
Kurallar:
- İfadede yalnızca metindeki sayılar, + - * / işaretleri ve parantez olsun.
- İfade, sorunun sorduğu şeyin değerini vermeli. Metindeki her sayıyı kullanmak zorunda değilsin;
  sorulan değer metinde zaten yazıyorsa ifade yalnızca o sayıdır.
- Binlik ayırıcı kullanma (1.250 yerine 1250 yaz). Ondalık sayıda virgül kullanabilirsin.
- İfadenin sonucunu hesaplama, sonucu yazma.
- soru_hedefi: sorunun ne istediği, birkaç kelimeyle (ör. "kalan ceviz sayısı").
- Metin tek bir ifadeyle çözülemiyorsa veya bilgi eksikse cozulebilir false, islem boş metin olsun.
Yalnızca şu biçimde JSON döndür: {"islem": "...", "soru_hedefi": "...", "cozulebilir": true}"""

UYARI_SISTEMI = """\
Sana JSON olarak bir matematik sorusunun asıl metni ve kısa cümlelerle yeniden yazılmış hâli verilecek.
Yeni metinde anlam kayması var mı bak: kimin ne yaptığı, sıra, neyin sorulduğu veya bir koşul değişmiş olabilir.
Kurallar:
- Anlam kayması görürsen tek kısa Türkçe cümleyle yaz.
- Görmezsen uyari_notu null olsun. Yalnızca cümlelerin bölünmesi veya eş anlamlı kelime kayma değildir.
- Soruyu çözme, puan verme, metni yeniden yazma.
Yalnızca JSON döndür. Kayma varsa: {"uyari_notu": "<tek cümle>"}
Kayma yoksa: {"uyari_notu": null}"""

UYARLAMA_SICAKLIGI = 0.3
ISLEM_SICAKLIGI = 0.0


def uyarlama_istegi(
    soru_metni: str,
    siklar: Sequence[str] | None,
    max_kelime: int,
    gerekce: str | None = None,
) -> LlmIstegi:
    """Bölüm 1 gövdesi. Yeniden üretimde `gerekce` ayrı bir düzeltme notu olarak eklenir;
    gerekçe yalnızca sayıları, işlemleri ve kelime sayısını içerir, yeni metni içermez."""
    govde = LlmUyarlamaIstegi(
        gorev="uyarlama",
        soru_metni=soru_metni,
        siklar=list(siklar) if siklar is not None else None,
        ayarlar={"max_kelime": max_kelime},
    )
    duzeltme = None
    if gerekce:
        duzeltme = (
            f"Önceki yanıtın denetimden geçmedi: {gerekce} "
            "Bu hatayı yapmadan, kurallara uyarak yeniden yaz."
        )
    return LlmIstegi(
        amac="uyarlama",
        sistem=UYARLAMA_SISTEMI,
        kullanici=json.dumps(govde.model_dump(), ensure_ascii=False),
        duzeltme=duzeltme,
        sicaklik=UYARLAMA_SICAKLIGI,
    )


def islem_istegi(metin: str) -> LlmIstegi:
    """İşlem çıkarma isteği tek bir metin taşır: asıl ve yeni metin aynı istekte gitmez."""
    return LlmIstegi(
        amac="islem_cikarma",
        sistem=ISLEM_SISTEMI,
        kullanici=json.dumps({"gorev": "islem_cikarma", "metin": metin}, ensure_ascii=False),
        sicaklik=ISLEM_SICAKLIGI,
    )


def uyari_istegi(asil_metin: str, cumleler: Sequence[str]) -> LlmIstegi:
    """İki metnin birlikte gittiği tek istek (AGENTS.md kural 2'deki istisna): yanıtı
    yalnızca öğretmene not olur, hiçbir kararı etkilemez."""
    govde = {"gorev": "uyari", "asil_metin": asil_metin, "yeni_metin": " ".join(cumleler)}
    return LlmIstegi(
        amac="uyari",
        sistem=UYARI_SISTEMI,
        kullanici=json.dumps(govde, ensure_ascii=False),
        sicaklik=ISLEM_SICAKLIGI,
    )
