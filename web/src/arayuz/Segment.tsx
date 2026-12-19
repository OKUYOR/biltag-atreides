"use client";

import { useId } from "react";
import { HAP, useHap } from "./hap";

/** Yan yana seçenekler; altta radyo düğmeleridir, klavyede ok tuşlarıyla gezilir. */
export function Segment<T extends string | number | boolean>({ soru, deger, secenekler, sec, gizliSoru }: {
  soru: string;
  deger: T;
  secenekler: readonly (readonly [T, string])[];
  sec: (yeni: T) => void;
  /** Soru yalnızca ekran okuyucuya söylenir. */
  gizliSoru?: boolean;
}) {
  const ad = useId();
  const [kutu, yer] = useHap<HTMLDivElement>("label:has(:checked)", deger);
  return (
    <fieldset className="min-w-0">
      <legend className={gizliSoru ? "sr-only" : "font-bold"}>{soru}</legend>
      <div ref={kutu} className="relative mt-1 inline-flex max-w-full flex-wrap gap-1 rounded-lg border border-cizgi-guclu bg-yuzey p-1">
        <span aria-hidden className={HAP} style={yer} />
        {secenekler.map(([secenek, yazi]) => (
          <label
            key={String(secenek)}
            className="relative flex min-h-11 cursor-pointer items-center rounded-md px-4 has-checked:font-bold has-focus-visible:outline-3 has-focus-visible:outline-birincil"
          >
            <input type="radio" name={ad} checked={deger === secenek} onChange={() => sec(secenek)} className="sr-only" />
            {yazi}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
