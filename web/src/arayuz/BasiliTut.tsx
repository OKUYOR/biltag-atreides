"use client";

import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { Simge } from "./Simge";

const SURE_MS = 1500;
const BASMA = ["Enter", " "];

/**
 * Geri alınamaz silme düğmesi: fare, parmak, Boşluk veya Enter 1,5 sn basılı tutulur; bırakılırsa iptal olur.
 * Yalnızca "Öğrenciyi sil" ve "Belgeyi sil" içindir (arayüz tasarımı, "Hold to confirm").
 */
export function BasiliTut({ etiket, uyari, kapali, onayla }: {
  etiket: string;
  /** Neyin silineceği. */
  uyari: string;
  kapali?: boolean;
  onayla: () => void;
}) {
  const [gecen, setGecen] = useState<number | null>(null);
  const saat = useRef<ReturnType<typeof setInterval>>(undefined);
  const birak = () => {
    clearInterval(saat.current);
    saat.current = undefined;
    setGecen(null);
  };
  useEffect(() => () => clearInterval(saat.current), []);
  const bas = () => {
    if (kapali || saat.current) return;
    const basladi = Date.now();
    setGecen(0);
    saat.current = setInterval(() => {
      const sure = Date.now() - basladi;
      if (sure < SURE_MS) return setGecen(sure);
      birak();
      onayla();
    }, 100);
  };
  // Tarayıcının kendi "click"i engellenir: kısa basış silmemeli.
  const tus = (o: KeyboardEvent, is: () => void) => {
    if (!BASMA.includes(o.key)) return;
    o.preventDefault();
    is();
  };

  return (
    <button
      type="button"
      disabled={kapali}
      onPointerDown={(o) => o.button === 0 && bas()}
      onPointerUp={birak}
      onPointerLeave={birak}
      onPointerCancel={birak}
      onBlur={birak}
      onKeyDown={(o) => tus(o, () => !o.repeat && bas())}
      onKeyUp={(o) => tus(o, birak)}
      onContextMenu={(o) => o.preventDefault()}
      // Ekran okuyucu basılı tutamaz, yalnızca "click" gönderir (detail 0): tarayıcının onayı sorulur.
      onClick={(o) => o.detail === 0 && window.confirm(uyari) && onayla()}
      className="relative flex min-h-[46px] cursor-pointer touch-none items-center justify-center gap-2 overflow-hidden rounded-[11px] border-[1.5px] border-kirmizi bg-yuzey px-5 py-2 text-sm font-semibold text-kirmizi select-none disabled:cursor-not-allowed disabled:border-cizgi-guclu disabled:text-ikincil"
    >
      {gecen !== null && <span aria-hidden className="dolum absolute inset-y-0 left-0 bg-kirmizi-zemin" style={{ width: `${(gecen / SURE_MS) * 100}%` }} />}
      <Simge ad="cop" className="relative" />
      <span className="relative">
        {gecen === null ? etiket : `Basılı tutun: ${((SURE_MS - gecen) / 1000).toFixed(1).replace(".", ",")} sn`}
      </span>
    </button>
  );
}
