"use client";

import { useEffect, useState, type ButtonHTMLAttributes, type ReactNode } from "react";
import { Simge, type SimgeAdi } from "./Simge";

const TUR = {
  asil: "border border-birincil bg-birincil text-birincil-ustu hover:bg-birincil-koyu disabled:border-bar disabled:bg-bar disabled:text-ikincil",
  yan: "border border-cizgi bg-yuzey text-murekkep hover:bg-birincil-zemin disabled:text-ikincil",
  tamam: "border border-yesil bg-yesil text-yuzey",
};
const BOY = { buyuk: "min-h-[46px] rounded-[11px] px-[22px] text-sm", kucuk: "min-h-10 rounded-lg px-[13px] text-[13px]" };
export const dugmeSinifi = (tur: keyof typeof TUR = "asil", boy: keyof typeof BOY = "buyuk") =>
  `miknatis inline-flex cursor-pointer items-center justify-center gap-2 py-2 text-center font-semibold disabled:cursor-not-allowed ${BOY[boy]} ${TUR[tur]}`;

type DugmeOzelligi = ButtonHTMLAttributes<HTMLButtonElement> & {
  tur?: "asil" | "yan";
  boy?: keyof typeof BOY;
  simge?: SimgeAdi;
  /** İstek sürerken gösterilen yazı; düğme kapanır ve altında ilerleme çizgisi döner. */
  mesgul?: string | false;
  /** İstek bitince kısa süre yeşil "✓" ile gösterilir (useTamam). */
  tamam?: boolean;
};

export function Dugme({ tur = "asil", boy, simge, className = "", mesgul, tamam, disabled, children, ...ozellik }: DugmeOzelligi) {
  return (
    <button type="button" {...ozellik} disabled={disabled || !!mesgul} aria-busy={mesgul ? true : undefined} className={`${dugmeSinifi(tamam ? "tamam" : tur, boy)} ${mesgul ? "ilerliyor" : ""} ${className}`}>
      {simge && !mesgul && !tamam && <Simge ad={simge} />}
      {mesgul || (tamam ? <span>✓ {children}</span> : children)}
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
  return <p role="status" className="bekleme py-8">{children}</p>;
}

export function Hata({ mesaj, yeniden }: { mesaj: string; yeniden?: () => void }) {
  return (
    <div role="alert" className="my-4 rounded-[11px] border border-kirmizi bg-kirmizi-kutu px-4 py-3">
      <p><strong>Hata:</strong> {mesaj}</p>
      {yeniden && <Dugme tur="yan" onClick={yeniden} className="mt-3">Yeniden dene</Dugme>}
    </div>
  );
}

/** Ekranın kendisi yüklenemediğinde ortada duran kart. */
export function YuklemeHatasi({ baslik, mesaj, yeniden }: { baslik: string; mesaj: string; yeniden: () => void }) {
  return (
    <div role="alert" className="kart mx-auto my-12 flex w-full max-w-sm flex-col items-center gap-3 px-6 py-10 text-center">
      <p className="text-lg font-semibold">{baslik}</p>
      <p className="text-[13px] text-ikincil">{mesaj}</p>
      <Dugme onClick={yeniden}>Yeniden dene</Dugme>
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
export const ALAN = "mt-1.5 block min-h-[46px] w-full rounded-[11px] border border-cizgi-guclu bg-yuzey px-3.5 py-2.5 text-sm font-medium text-murekkep";
export const SINIFLAR = Array.from({ length: 12 }, (_, i) => i + 1);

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
  const ortak = "col-start-1 row-start-1 w-full min-w-0 whitespace-pre-wrap wrap-anywhere rounded-[9px] border p-3 text-[15px] leading-6";
  return (
    <div className="grid">
      <div aria-hidden className={`${ortak} border-transparent bg-zemin ${kapali ? "text-ikincil" : ""}`}>
        <SayiliMetin metin={`${deger}\u200b`} />
      </div>
      <textarea
        id={id}
        value={deger}
        onChange={(o) => degistir(o.target.value)}
        disabled={kapali}
        rows={1}
        className={`${ortak} resize-none overflow-hidden border-cizgi bg-transparent text-transparent caret-murekkep`}
      />
    </div>
  );
}

/** "1." → "Soru 1" */
export const soruAdi = (s: { etiket: string; sira: number }) => `Soru ${s.etiket.replace(/^soru\s*|[.)\s]+$/gi, "") || s.sira}`;

/** "6 * 4 / 3" → "6 × 4 ÷ 3" */
export const islemYaz = (islem: string) => islem.replaceAll("*", "×").replaceAll("/", "÷");
