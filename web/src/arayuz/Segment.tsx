"use client";

import { useId, type ReactNode } from "react";
import { HAP_SEGMENT, useHap } from "./hap";

/** Yan yana (veya menüde alt alta) seçenekler; altta radyo düğmeleridir, klavyede ok tuşlarıyla gezilir. */
export function Segment<T extends string | number | boolean>({ soru, deger, secenekler, sec, gizliSoru, satir, dikey, kapali, ad, children }: {
  soru: string;
  /** Henüz seçim yoksa verilmez. */
  deger?: T;
  secenekler: readonly (readonly [T, string])[];
  sec: (yeni: T) => void;
  /** Soru yalnızca ekran okuyucuya söylenir. */
  gizliSoru?: boolean;
  /** Soru solda, seçenekler sağda. */
  satir?: boolean;
  /** Menüde alt alta seçenekler. */
  dikey?: boolean;
  kapali?: boolean;
  /** Radyo grubunun adı; sayfada iki kez çıkabilecek bir segmentte verilmez. */
  ad?: string;
  /** Soru ile seçenekler arasında gösterilir. */
  children?: ReactNode;
}) {
  const kimlik = useId();
  const [kutu, yer] = useHap<HTMLDivElement>("label:has(:checked)", deger);
  return (
    <fieldset disabled={kapali} className={satir ? "flex min-w-0 flex-wrap items-center justify-between gap-3" : "min-w-0"}>
      <legend className={gizliSoru || satir || dikey ? "sr-only" : "text-[15px] font-semibold"}>{soru}</legend>
      {satir && <span aria-hidden className="text-sm font-medium">{soru}</span>}
      {children}
      <div ref={kutu} className={dikey ? "flex flex-col gap-1" : "relative inline-flex max-w-full flex-wrap gap-1 rounded-xl bg-bar p-1"}>
        {!dikey && <span aria-hidden className={HAP_SEGMENT} style={yer} />}
        {secenekler.map(([secenek, yazi]) => (
          <label
            key={String(secenek)}
            className={`relative flex cursor-pointer items-center has-focus-visible:outline-3 has-focus-visible:outline-birincil has-checked:font-semibold has-checked:text-birincil ${
              dikey ? "min-h-11 rounded-[9px] px-3.5 text-sm font-medium has-checked:bg-birincil-zemin" : "min-h-9 rounded-[9px] px-4 text-[13px] font-medium text-ikincil"}`}
          >
            <input type="radio" name={ad ?? kimlik} checked={deger === secenek} onChange={() => sec(secenek)} className="sr-only" />
            {/* İşaret CSS ile yazılır: seçeneğin adı değişmez. */}
            <span aria-hidden className={`secim-tiki ${dikey ? "inline-block w-5" : ""}`} />
            {yazi}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
