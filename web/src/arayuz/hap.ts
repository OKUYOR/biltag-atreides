import { useLayoutEffect, useRef, useState, type CSSProperties } from "react";

/**
 * Seçim hapı: kutunun içinde `secici`ye uyan öğenin yerini verir. Yer değişince hap oraya kayar (CSS geçişi).
 * Kutu `relative` olmalıdır.
 */
export function useHap<T extends HTMLElement>(secici: string, anahtar: unknown) {
  const kutu = useRef<T>(null);
  const [yer, setYer] = useState<CSSProperties>({ display: "none" });
  useLayoutEffect(() => {
    const k = kutu.current;
    const olc = () => {
      const s = k?.querySelector<HTMLElement>(secici);
      setYer(s ? { left: s.offsetLeft, top: s.offsetTop, width: s.offsetWidth, height: s.offsetHeight } : { display: "none" });
    };
    olc();
    if (!k || typeof ResizeObserver === "undefined") return;
    // Yazı tipi veya pencere değişince öğeler büyür; hap da onlarla ölçülür.
    const gozlemci = new ResizeObserver(olc);
    gozlemci.observe(k);
    return () => gozlemci.disconnect();
  }, [secici, anahtar]);
  return [kutu, yer] as const;
}

const HAP = "hap pointer-events-none absolute transition-all duration-250";
export const HAP_MENU = `${HAP} rounded-[10px] bg-birincil-zemin`;
export const HAP_SEGMENT = `${HAP} rounded-[9px] bg-yuzey`;
