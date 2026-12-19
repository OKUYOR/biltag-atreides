"use client";

import { useEffect, useRef, useState } from "react";
import type { Api } from "@/api/istemci";
import type { Karsilastirma, Soru, UyarlanmisSoru } from "@/api/tipler";
import { Dugme, SayiliAlan, SayiliMetin, islemYaz, useTamam } from "@/arayuz/parcalar";

export function SoruKarsilastirma({ asil, yeni, mesgul, yap, vazgec, degisti }: {
  asil: Soru;
  yeni: UyarlanmisSoru;
  mesgul: boolean;
  yap: (is: (api: Api) => Promise<unknown>, yeniden?: () => void) => Promise<boolean>;
  /** Düzeltmeden vazgeçilince ona ait hata da kalkar. */
  vazgec: () => void;
  /** Bir değişiklik başarıyla yapıldığında önceki hâli alır (Geri al). */
  degisti: (onceki: UyarlanmisSoru) => void;
}) {
  const form = useRef<HTMLFormElement>(null);
  const [taslak, setTaslak] = useState<string | null>(null);
  const [uretiliyor, setUretiliyor] = useState(false);
  const [uretildi, setUretildi] = useTamam();
  const durdu = yeni.durum === "durduruldu";
  const kutu = useRef<HTMLElement>(null);
  const duzeltiyor = taslak !== null;
  const acildi = useRef(false);
  useEffect(() => {
    if (duzeltiyor) document.getElementById(`duzelt-${yeni.id}`)?.focus();
    else if (acildi.current) kutu.current?.querySelector<HTMLElement>("[data-duzelt]")?.focus();
    acildi.current = duzeltiyor;
  }, [duzeltiyor, yeni.id]);
  const uygula = async (is: (api: Api) => Promise<unknown>, yeniden?: () => void) => {
    const onceki = yeni;
    const oldu = await yap(is, yeniden);
    if (oldu) degisti(onceki);
    return oldu;
  };
  const cumleler = (taslak ?? "").split("\n").map((c) => c.trim()).filter(Boolean);
  const alanId = `duzelt-${yeni.id}`;

  return (
    <article ref={kutu} aria-label={`${asil.etiket} soru`} className={durdu ? "border-l-8 border-kirmizi pl-4" : ""}>
      <div className="grid gap-x-8 gap-y-4 lg:grid-cols-2">
        <div>
          <p className="text-base text-ikincil lg:sr-only">Asıl soru</p>
          <p className="text-xl leading-relaxed"><strong>{asil.etiket}</strong> <SayiliMetin metin={asil.asil_metin} /></p>
          {asil.siklar && (
            <p className="mt-2 flex flex-wrap gap-x-6 text-ikincil">
              {asil.siklar.map((s, i) => <span key={i}>{s}</span>)}
            </p>
          )}
        </div>

        <div className="min-w-0">
          <p className="text-base text-ikincil lg:sr-only">Yeni hâli</p>
          {taslak !== null ? (
            <form
              ref={form}
              onSubmit={(o) => {
                o.preventDefault();
                // Yeniden deneme formdan geçer: o an kutuda ne yazıyorsa o gider.
                void uygula((api) => api.soruDuzelt(yeni.id, { cumleler }), () => form.current?.requestSubmit())
                  .then((oldu) => oldu && setTaslak(null));
              }}
            >
              <label htmlFor={alanId} className="text-base">Her satıra bir cümle yazın.</label>
              <SayiliAlan id={alanId} deger={taslak} degistir={setTaslak} />
              <div className="mt-3 flex flex-wrap gap-3">
                <Dugme type="submit" disabled={cumleler.length === 0} mesgul={mesgul && "Denetleniyor…"}>Kaydet ve denetle</Dugme>
                <Dugme tur="yan" onClick={() => { setTaslak(null); vazgec(); }} disabled={mesgul}>Vazgeç</Dugme>
              </div>
            </form>
          ) : yeni.asli_kullanildi ? (
            <p className="text-xl leading-relaxed">Asıl soru kullanılıyor, kâğıtta özgün hâliyle kalacak.</p>
          ) : (
            <ul className="text-xl leading-relaxed">
              {yeni.cumleler.map((c, i) => <li key={i}><SayiliMetin metin={c} /></li>)}
            </ul>
          )}
        </div>
      </div>

      {durdu && <Durdurma yeni={yeni} />}
      {!yeni.asli_kullanildi && <DenetimSatirlari yeni={yeni} sikli={asil.siklar !== null} />}
      {yeni.uyari_notu && (
        <p className="mt-3 max-w-prose border-l-8 border-amber pl-3">
          <strong>! Uyarı notu:</strong> {yeni.uyari_notu} <span className="text-ikincil">Bu not kâğıdı durdurmaz.</span>
        </p>
      )}

      {taslak === null && (
        <div className="mt-4 flex flex-wrap gap-3">
          <Dugme data-duzelt tur={durdu ? "asil" : "yan"} disabled={mesgul} onClick={() => setTaslak(yeni.cumleler.join("\n"))}>Düzelt</Dugme>
          <Dugme
            tur="yan"
            disabled={mesgul}
            mesgul={uretiliyor && "Üretiliyor…"}
            tamam={uretildi}
            onClick={() => {
              setUretiliyor(true);
              void uygula((api) => api.soruYenidenUret(yeni.id)).then((oldu) => {
                setUretiliyor(false);
                setUretildi(oldu);
              });
            }}
          >
            Yeniden üret
          </Dugme>
          {!yeni.asli_kullanildi && (
            <Dugme tur="yan" disabled={mesgul} onClick={() => void uygula((api) => api.soruAsliKullan(yeni.id))}>Asıl soruyu kullan</Dugme>
          )}
        </div>
      )}
    </article>
  );
}

/** Sunucunun durdurma gerekçesi; işlem ve cevap biliniyorsa iki sonuç yan yana. */
function Durdurma({ yeni }: { yeni: UyarlanmisSoru }) {
  const { islem, cevap } = yeni.denetim;
  const sonuclar = !islem.gecti || !cevap.gecti
    ? [["Asıl soruda", islem.asil, cevap.asil], ["Yeni hâlinde", islem.yeni, cevap.yeni]] as const
    : [];
  return (
    <div role="group" aria-label="Durdurma gerekçesi" className="mt-4 bg-kirmizi-zemin p-4">
      <p><strong className="text-kirmizi">✗ Durduruldu.</strong> {yeni.gerekce?.replaceAll(" * ", " × ").replaceAll(" / ", " ÷ ")}</p>
      <dl className="mt-3 space-y-2 empty:hidden">
        {sonuclar.map(([ad, i, c], no) => i && c && (
          <div key={ad}>
            <dt className="text-base">{ad}</dt>
            <dd className="text-4xl tabular-nums">
              {islemYaz(i)} = <strong className={no === 1 ? "text-kirmizi underline decoration-4 underline-offset-4" : ""}>{c}</strong>
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

const liste = (s: string[]) => s.join(", ") || "yok";
const karsilastir = (k: Karsilastirma) =>
  k.gecti ? `aynı (${islemYaz(k.asil ?? "yok")})` : `farklı (${islemYaz(k.asil ?? "bulunamadı")} yerine ${islemYaz(k.yeni ?? "bulunamadı")})`;

function DenetimSatirlari({ yeni, sikli }: { yeni: UyarlanmisSoru; sikli: boolean }) {
  const { sayilar, islem, cevap, olumsuzluk_kosul: kosul, siklar, cumle_uzunlugu: uzunluk } = yeni.denetim;
  const satirlar: { ad: string; gecti: boolean; aciklama: string }[] = [
    { ad: "Sayılar", gecti: sayilar.gecti, aciklama: sayilar.gecti ? `aynı (${liste(sayilar.asil)})` : `farklı (${liste(sayilar.asil)} yerine ${liste(sayilar.yeni)})` },
    { ad: "İşlem", gecti: islem.gecti, aciklama: karsilastir(islem) },
    { ad: "Cevap", gecti: cevap.gecti, aciklama: karsilastir(cevap) },
    { ad: "Olumsuzluk ve koşul", gecti: kosul.gecti, aciklama: kosul.gecti ? "korundu" : `eksik: ${liste(kosul.eksik)}, fazla: ${liste(kosul.fazla)}` },
  ];
  if (sikli) satirlar.push({ ad: "Şıklar", gecti: siklar.gecti, aciklama: siklar.gecti ? "aynı" : "farklı" });
  return (
    <ul aria-label="Denetim" className="mt-4 flex flex-wrap gap-x-6 gap-y-1 text-base">
      {satirlar.map(({ ad, gecti, aciklama }) => (
        <li key={ad} className={gecti ? "" : "font-bold text-kirmizi"}>
          <span className={gecti ? "text-yesil" : ""}>{gecti ? "✓" : "✗"}</span> {ad} {aciklama}
        </li>
      ))}
      <li className={uzunluk.gecti ? "" : "font-bold"}>
        <span className={uzunluk.gecti ? "text-yesil" : ""}>{uzunluk.gecti ? "✓" : "!"}</span>{" "}
        En uzun cümle {uzunluk.en_uzun} kelime (sınır {uzunluk.sinir})
      </li>
    </ul>
  );
}
