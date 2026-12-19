"use client";

import { useEffect, useState, type ButtonHTMLAttributes, type ReactNode } from "react";

const TUR = {
  asil: "border-2 border-transparent bg-birincil text-birincil-ustu hover:bg-birincil-koyu disabled:border-cizgi-guclu disabled:bg-birincil-zemin disabled:text-ikincil",
  yan: "border-2 border-birincil bg-yuzey text-birincil hover:bg-birincil-zemin disabled:border-cizgi-guclu disabled:text-ikincil",
};
export const dugmeSinifi = (tur: keyof typeof TUR = "asil") =>
  `min-h-11 rounded-md px-5 py-2.5 font-bold disabled:cursor-not-allowed ${TUR[tur]}`;

type DugmeOzelligi = ButtonHTMLAttributes<HTMLButtonElement> & {
  tur?: keyof typeof TUR;
  /** İstek sürerken gösterilen yazı; düğme kapanır ve altında ilerleme çizgisi döner. */
  mesgul?: string | false;
  /** İstek bitince kısa süre "Tamam" yazar (useTamam). */
  tamam?: boolean;
};

export function Dugme({ tur = "asil", className = "", mesgul, tamam, disabled, children, ...ozellik }: DugmeOzelligi) {
  return (
    <button type="button" {...ozellik} disabled={disabled || !!mesgul} aria-busy={mesgul ? true : undefined} className={`${dugmeSinifi(tur)} ${mesgul ? "ilerliyor" : ""} ${className}`}>
      {mesgul || (tamam ? "✓ Tamam" : children)}
    </button>
  );
}

/** Biten işi düğmede 2 sn gösterir; bir şeyi bekletmez. */
export function useTamam() {
  const [tamam, setTamam] = useState(false);
  useEffect(() => {
    if (!tamam) return;
    const zaman = setTimeout(() => setTamam(false), 2000);
    return () => clearTimeout(zaman);
  }, [tamam]);
  return [tamam, setTamam] as const;
}

export function Yukleniyor({ children = "Yükleniyor…" }: { children?: ReactNode }) {
  return <p role="status" className="py-8">{children}</p>;
}

export function Hata({ mesaj, yeniden }: { mesaj: string; yeniden?: () => void }) {
  return (
    <div role="alert" className="my-4 border-l-8 border-kirmizi bg-kirmizi-zemin px-4 py-3">
      <p><strong>Hata:</strong> {mesaj}</p>
      {yeniden && <Dugme tur="yan" onClick={yeniden} className="mt-3">Yeniden dene</Dugme>}
    </div>
  );
}

/** Sunucu yanıtları kayıttan veriyorsa (internet yoksa demo) bu, canlıymış gibi gösterilmez. */
export function KayittanNotu({ saglayici }: { saglayici: string }) {
  if (saglayici !== "kayit") return null;
  return (
    <p className="mt-3 border-l-8 border-amber pl-3">
      <strong>! Kayıttan oynatılıyor.</strong> Yanıtlar şu anda üretilmiyor, önceden kaydedilenler kullanılıyor.
    </p>
  );
}

export const hataMetni = (h: unknown) => (h instanceof Error ? h.message : "Beklenmeyen bir hata oldu. Yeniden deneyin.");

/** Yazı kutusu ve açılır liste görünümü. */
export const ALAN = "mt-1 block w-full rounded-md border-2 border-cizgi-guclu bg-yuzey px-3 py-2 font-normal";
export const SINIFLAR = Array.from({ length: 12 }, (_, i) => i + 1);

const ADIMLAR = ["Yükle", "Okunan metni onayla", "Kâğıdı onayla"];

/** Ana akışın üç adımı (NFR-04). */
export function Adimlar({ simdiki }: { simdiki: 1 | 2 | 3 }) {
  return (
    <ol aria-label="Adımlar" className="flex flex-wrap gap-x-8 gap-y-1 border-b border-cizgi pb-3 text-base">
      {ADIMLAR.map((ad, i) => (
        <li
          key={ad}
          aria-current={i + 1 === simdiki ? "step" : undefined}
          className={i + 1 === simdiki ? "font-bold underline decoration-birincil decoration-4 underline-offset-8" : "text-ikincil"}
        >
          {i + 1}. {ad}{i + 1 < simdiki && " ✓"}
        </li>
      ))}
    </ol>
  );
}

const SAYI = /(\d+(?:[.,]\d+)*)/;

/** Sayılar kalın ve zeminli yazılır: yanlış okunan sayıyı yalnızca öğretmen yakalayabilir. */
export function SayiliMetin({ metin }: { metin: string }) {
  return metin.split(SAYI).map((parca, i) =>
    i % 2 === 1 ? <mark key={i} className="rounded-xs bg-birincil-zemin px-0.5 font-bold text-inherit">{parca}</mark> : parca);
}

/** Yazarken de sayıları vurgulayan, içeriğiyle birlikte uzayan metin kutusu. */
export function SayiliAlan({ id, deger, degistir, kapali }: {
  id: string;
  deger: string;
  degistir: (yeni: string) => void;
  kapali?: boolean;
}) {
  // Arkadaki metin ile kutu aynı ölçülerle üst üste durur; yüksekliği arkadaki belirler.
  const ortak = "col-start-1 row-start-1 w-full min-w-0 whitespace-pre-wrap wrap-anywhere rounded-md border-2 px-3 py-2 text-xl leading-relaxed";
  return (
    <div className="grid">
      <div aria-hidden className={`${ortak} border-transparent ${kapali ? "bg-birincil-zemin text-ikincil" : "bg-yuzey"}`}>
        <SayiliMetin metin={`${deger}\u200b`} />
      </div>
      <textarea
        id={id}
        value={deger}
        onChange={(o) => degistir(o.target.value)}
        disabled={kapali}
        rows={1}
        className={`${ortak} resize-none overflow-hidden border-cizgi-guclu bg-transparent text-transparent caret-murekkep disabled:border-cizgi`}
      />
    </div>
  );
}

/** "6 * 4 / 3" → "6 × 4 ÷ 3" */
export const islemYaz = (islem: string) => islem.replaceAll("*", "×").replaceAll("/", "÷");
