"use client";

import { useRef, useState } from "react";
import { Simge } from "./Simge";

/** Büyüteç düğmesi arama alanına açılır. Escape temizler ve kapatır. */
export function Arama({ etiket, deger, degistir }: { etiket: string; deger: string; degistir: (yeni: string) => void }) {
  const [acik, setAcik] = useState(false);
  const dugme = useRef<HTMLButtonElement>(null);
  const kapat = () => {
    degistir("");
    setAcik(false);
    setTimeout(() => dugme.current?.focus());
  };
  if (!acik)
    return (
      <button ref={dugme} type="button" aria-label={etiket} onClick={() => setAcik(true)} className="miknatis grid size-11 shrink-0 cursor-pointer place-items-center rounded-full border border-cizgi-guclu bg-yuzey text-ikincil">
        <Simge ad="ara" />
      </button>
    );
  return (
    <input
      type="search"
      autoFocus
      aria-label={etiket}
      placeholder={etiket}
      value={deger}
      onChange={(o) => degistir(o.target.value)}
      onKeyDown={(o) => o.key === "Escape" && kapat()}
      onBlur={() => !deger && setAcik(false)}
      className="arama-acilir h-11 w-70 max-w-full rounded-full border border-cizgi-guclu bg-yuzey px-4 text-sm"
    />
  );
}

/** Türkçe büyük/küçük harfe duyarsız arama. */
export const aramayaUyar = (metin: string, aranan: string) =>
  metin.toLocaleLowerCase("tr").includes(aranan.trim().toLocaleLowerCase("tr"));
