"use client";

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

export function TemaDugmesi() {
  const koyu = useGorunum().tema === "koyu";
  return (
    <button
      type="button"
      aria-label={koyu ? "Açık temaya geç" : "Koyu temaya geç"}
      onClick={(o) => degistir(o.currentTarget, koyu ? "acik" : "koyu")}
      className="grid size-11 cursor-pointer place-items-center rounded-md hover:bg-birincil-zemin"
    >
      <svg aria-hidden viewBox="0 0 24 24" className="size-6" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
        {koyu ? (
          <>
            <circle cx="12" cy="12" r="4" />
            <path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5 19 19M19 5l-1.5 1.5M6.5 17.5 5 19" />
          </>
        ) : <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z" />}
      </svg>
    </button>
  );
}
