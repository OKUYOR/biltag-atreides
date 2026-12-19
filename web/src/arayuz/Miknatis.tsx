"use client";

import { useEffect } from "react";

const SECICI = ".miknatis:not(:disabled)";
/** Çekim düğmenin bu kadar dışından başlar (px). */
const ALAN = 14;
const CEKIM = 0.2;
const EN_COK = 4;
/** Yüzen alt hapın içinde: köşedeki düğme hapın dışına çıkmasın. */
const HAPTA_EN_COK = 2;

/** "Hareketi azalt" ayarı veya sistem tercihi açık mı. */
export const hareketAz = () =>
  document.documentElement.dataset.hareket !== undefined || !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

const sinirla = (n: number, en: number) => Math.max(-en, Math.min(en, n * CEKIM));

/**
 * Mıknatıslı düğmeler: fare yaklaşınca `.miknatis` sınıflı düğme ona doğru hafifçe kayar.
 * Dokunmatik ekranda ve hareket azaltılınca çalışmaz.
 */
export function Miknatis() {
  useEffect(() => {
    if (!window.matchMedia?.("(hover: hover) and (pointer: fine)").matches) return;
    const kayan = new Map<HTMLElement, [number, number]>();
    let kare = 0;
    let x = 0;
    let y = 0;

    const birak = (dugme: HTMLElement) => {
      dugme.style.translate = "";
      kayan.delete(dugme);
    };
    const uygula = () => {
      kare = 0;
      if (hareketAz()) return void [...kayan.keys()].forEach(birak);
      // Ekrandan kalkan düğmeler listede kalmasın.
      for (const dugme of kayan.keys()) if (!dugme.isConnected || dugme.matches(":disabled")) birak(dugme);
      for (const dugme of document.querySelectorAll<HTMLElement>(SECICI)) {
        const k = dugme.getBoundingClientRect();
        // Kayma hesaptan düşülür: ölçü düğmenin asıl yerine göre yapılır.
        const [kx, ky] = kayan.get(dugme) ?? [0, 0];
        const sol = k.left - kx;
        const ust = k.top - ky;
        if (x < sol - ALAN || x > sol + k.width + ALAN || y < ust - ALAN || y > ust + k.height + ALAN) {
          if (kayan.has(dugme)) birak(dugme);
          continue;
        }
        const en = dugme.closest(".yuzen-cubuk") ? HAPTA_EN_COK : EN_COK;
        const yeni: [number, number] = [sinirla(x - (sol + k.width / 2), en), sinirla(y - (ust + k.height / 2), en)];
        dugme.style.translate = `${yeni[0]}px ${yeni[1]}px`;
        kayan.set(dugme, yeni);
      }
    };
    const hareket = (o: PointerEvent) => {
      x = o.clientX;
      y = o.clientY;
      kare ||= requestAnimationFrame(uygula);
    };
    const hepsiniBirak = () => [...kayan.keys()].forEach(birak);

    window.addEventListener("pointermove", hareket, { passive: true });
    document.documentElement.addEventListener("pointerleave", hepsiniBirak);
    return () => {
      cancelAnimationFrame(kare);
      window.removeEventListener("pointermove", hareket);
      document.documentElement.removeEventListener("pointerleave", hepsiniBirak);
      hepsiniBirak();
    };
  }, []);
  return null;
}
