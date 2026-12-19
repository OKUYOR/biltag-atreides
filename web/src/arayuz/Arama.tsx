"use client";

import { useRef, useState } from "react";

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
      <button ref={dugme} type="button" aria-label={etiket} onClick={() => setAcik(true)} className="grid size-11 shrink-0 cursor-pointer place-items-center rounded-md border border-cizgi-guclu bg-yuzey">
        <svg aria-hidden viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
          <circle cx="11" cy="11" r="7" />
          <path d="m20 20-4-4" />
        </svg>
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
      className="arama-acilir h-11 w-70 max-w-full rounded-md border-2 border-cizgi-guclu bg-yuzey px-3"
    />
  );
}

/** Türkçe büyük/küçük harfe duyarsız arama. */
export const aramayaUyar = (metin: string, aranan: string) =>
  metin.toLocaleLowerCase("tr").includes(aranan.trim().toLocaleLowerCase("tr"));
