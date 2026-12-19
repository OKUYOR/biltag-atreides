"use client";

import { useEffect, useId, useRef, useState, type ReactNode } from "react";

/**
 * Üst çubuktaki bir düğme ve altında açılan paneli. Panel, düğmenin altından büyür;
 * Escape veya dışarı tıklama kapatır. Konumu için üst öğe `relative` olmalıdır.
 */
export function AcilirPanel({ etiket, genislik, children }: {
  etiket: string;
  /** Panelin geniş ekrandaki genişliği (Tailwind sınıfı). */
  genislik: string;
  children: (kapat: () => void) => ReactNode;
}) {
  const [kaynak, setKaynak] = useState<number | null>(null);
  const dugme = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLElement>(null);
  const id = useId();
  const acik = kaynak !== null;
  const kapat = () => {
    setKaynak(null);
    dugme.current?.focus();
  };

  useEffect(() => {
    if (!acik) return;
    const disari = (o: PointerEvent) => {
      const hedef = o.target as Node;
      if (!panel.current?.contains(hedef) && !dugme.current?.contains(hedef)) setKaynak(null);
    };
    // Panel açan düğmenin altından büyüsün.
    const p = panel.current!;
    p.style.transformOrigin = `${kaynak - p.offsetLeft}px top`;
    document.addEventListener("pointerdown", disari);
    return () => document.removeEventListener("pointerdown", disari);
  }, [acik, kaynak]);

  return (
    // contents: düğme üst çubuğun satırında durur, panel çubuğun altına yerleşir.
    <div className="contents" onKeyDown={(o) => o.key === "Escape" && acik && kapat()}>
      <button
        ref={dugme}
        type="button"
        aria-expanded={acik}
        aria-controls={id}
        onClick={(o) => setKaynak(acik ? null : o.currentTarget.offsetLeft + o.currentTarget.offsetWidth / 2)}
        className="min-h-11 cursor-pointer rounded-md px-2 decoration-birincil decoration-4 underline-offset-8 hover:underline aria-expanded:underline"
      >
        {etiket}
      </button>
      {acik && (
        <section
          ref={panel}
          id={id}
          aria-label={etiket}
          className={`acilir absolute inset-x-2 top-full z-30 max-h-[70vh] overflow-y-auto rounded-lg border border-cizgi bg-yuzey p-4 text-base text-murekkep shadow-xl sm:left-auto ${genislik}`}
        >
          {children(kapat)}
        </section>
      )}
    </div>
  );
}
