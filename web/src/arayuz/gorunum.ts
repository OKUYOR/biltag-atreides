import { useSyncExternalStore } from "react";
import { GORUNUM_ANAHTARI } from "./ilkGorunum";

export interface Gorunum {
  tema: "acik" | "koyu";
  /** Yüksek kontrast */
  kontrast: boolean;
  /** Hareketi azalt */
  hareket: boolean;
  /** Okuma desteği yazı tipi */
  yazi: boolean;
  /** Geniş harf ve satır aralığı */
  aralik: boolean;
}

const NITELIK = { kontrast: "yuksek", hareket: "az", yazi: "destek", aralik: "genis" } as const;
const ADLAR = Object.keys(NITELIK) as (keyof typeof NITELIK)[];
const dinleyenler = new Set<() => void>();

/** Doğruluk kaynağı <html> nitelikleridir; anlık görüntü karşılaştırılabilsin diye yazıdır. */
function oku() {
  const d = document.documentElement.dataset;
  return JSON.stringify({
    tema: d.tema === "koyu" ? "koyu" : "acik",
    ...Object.fromEntries(ADLAR.map((ad) => [ad, d[ad] !== undefined])),
  });
}

export function gorunumDegistir(yeni: Partial<Gorunum>) {
  const d = document.documentElement.dataset;
  if (yeni.tema) d.tema = yeni.tema;
  for (const ad of ADLAR) {
    if (yeni[ad] === true) d[ad] = NITELIK[ad];
    if (yeni[ad] === false) delete d[ad];
  }
  try {
    // Yalnızca seçilen yazılır: seçilmeyenler sistem tercihini izlemeyi sürdürür.
    const eski = JSON.parse(localStorage.getItem(GORUNUM_ANAHTARI) ?? "{}") as object;
    localStorage.setItem(GORUNUM_ANAHTARI, JSON.stringify({ ...eski, ...yeni }));
  } catch {
    // Depolama kapalıysa seçim sayfa yenilenene kadar geçerlidir.
  }
  dinleyenler.forEach((haber) => haber());
}

const dinle = (haber: () => void) => {
  dinleyenler.add(haber);
  return () => void dinleyenler.delete(haber);
};

export const useGorunum = (): Gorunum =>
  JSON.parse(useSyncExternalStore(dinle, oku, () => '{"tema":"acik"}')) as Gorunum;
