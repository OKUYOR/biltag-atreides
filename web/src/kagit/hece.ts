// Türkçe heceleme: her hecede tek ünlü vardır; iki ünlü arasındaki ünsüzlerden yalnızca
// sonuncusu sonraki heceye geçer (ka-lem, kır-mı-zı, Türk-çe). Kesme işareti heceyi bölmez (A-li'-nin).
const UNLULER = new Set("aeıioöuüâîûAEIİOÖUÜÂÎÛ");
const HARF = /\p{L}/u;
const KELIME = /(\p{L}[\p{L}'’]*)/u;

export function heceler(kelime: string): string[] {
  const harfler = [...kelime];
  const unluler = harfler.flatMap((h, i) => (UNLULER.has(h) ? [i] : []));
  const sinirlar = unluler.slice(1).map((sonraki, n) => {
    for (let i = sonraki - 1; i > unluler[n]!; i--) if (HARF.test(harfler[i]!)) return i;
    return sonraki;
  });
  return [0, ...sinirlar].map((bas, n) => harfler.slice(bas, sinirlar[n]).join(""));
}

export const HECE_RENKLERI = ["#1c45b8", "#b1201c"] as const;

/** Satırı renkli parçalara böler. Her kelime aynı renkle başlar; sayı ve işaretlerin rengi yoktur. */
export function heceParcalari(satir: string): { metin: string; renk?: string }[] {
  return satir.split(KELIME).flatMap((parca, i) =>
    i % 2 === 1
      ? heceler(parca).map((metin, n) => ({ metin, renk: HECE_RENKLERI[n % 2]! }))
      : parca ? [{ metin: parca }] : []);
}
