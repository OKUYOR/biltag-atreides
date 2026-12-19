"use client";

import { Simge } from "./Simge";
import { gorunumDegistir, useGorunum } from "./gorunum";

/** Destek varsa ve hareket azaltılmamışsa yeni tema düğmeden daire olarak büyür. */
function degistir(dugme: HTMLElement, tema: "acik" | "koyu") {
  const az = document.documentElement.dataset.hareket !== undefined || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  if (az || !document.startViewTransition) return gorunumDegistir({ tema });
  const k = dugme.getBoundingClientRect();
  const kok = document.documentElement.style;
  kok.setProperty("--daire-x", `${k.left + k.width / 2}px`);
  kok.setProperty("--daire-y", `${k.top + k.height / 2}px`);
  document.startViewTransition(() => gorunumDegistir({ tema }));
}

/** Üst çubuktaki yuvarlak simge düğmelerinin görünümü. */
export const YUVARLAK = "miknatis grid size-11 shrink-0 place-items-center rounded-full border border-cizgi bg-yuzey hover:bg-birincil-zemin";

export function TemaDugmesi() {
  const koyu = useGorunum().tema === "koyu";
  return (
    <button
      type="button"
      aria-label={koyu ? "Açık temaya geç" : "Koyu temaya geç"}
      onClick={(o) => degistir(o.currentTarget, koyu ? "acik" : "koyu")}
      className={`cursor-pointer ${YUVARLAK}`}
    >
      <Simge ad="gunes" />
    </button>
  );
}
