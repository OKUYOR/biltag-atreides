"use client";

import { useEffect, useId, useRef, useState, type ReactNode } from "react";

/**
 * Üst çubuktaki bir düğme ve altında açılan paneli. Panel, düğmenin altından büyür;
 * Escape veya dışarı tıklama kapatır. Konumu için üst öğe `relative` olmalıdır.
 */
export function AcilirPanel({ etiket, dugmeIcerigi, dugmeSinifi, sinif, children }: {
  etiket: string;
  /** Düğmede gösterilen içerik; `etiket` düğmenin adı olarak kalır. */
  dugmeIcerigi: ReactNode;
  dugmeSinifi: string;
  /** Panelin genişliği ve iç boşluğu. */
  sinif: string;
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
    p.style.transformOrigin = `${kaynak - p.getBoundingClientRect().left}px top`;
    document.addEventListener("pointerdown", disari);
    return () => document.removeEventListener("pointerdown", disari);
  }, [acik, kaynak]);

  return (
    // contents: düğme üst çubuğun satırında durur, panel çubuğun altına yerleşir.
    <div className="contents" onKeyDown={(o) => o.key === "Escape" && acik && kapat()}>
      <button
        ref={dugme}
        type="button"
        aria-label={etiket}
        aria-expanded={acik}
        aria-controls={id}
        onClick={(o) => {
          const k = o.currentTarget.getBoundingClientRect();
          setKaynak(acik ? null : k.left + k.width / 2);
        }}
        className={`miknatis cursor-pointer ${dugmeSinifi}`}
      >
        {dugmeIcerigi}
      </button>
      {acik && (
        <section
          ref={panel}
          id={id}
          aria-label={etiket}
          className={`acilir absolute inset-x-2 top-[calc(100%-6px)] z-30 max-h-[75vh] overflow-y-auto rounded-[15px] border border-cizgi bg-yuzey text-murekkep sm:right-6 sm:left-auto lg:right-[72px] ${sinif}`}
        >
          {children(kapat)}
        </section>
      )}
    </div>
  );
}
