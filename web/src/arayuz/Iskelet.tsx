/** İçerik gelene kadar aynı yerde duran kutular. Kendiliğinden hareket etmez. */
export function Iskelet({ yazi, adet = 3, kutu = "h-16" }: { yazi: string; adet?: number; kutu?: string }) {
  return (
    <div role="status" className="mt-6 space-y-3">
      <span className="sr-only">{yazi}</span>
      {Array.from({ length: adet }, (_, i) => <div key={i} aria-hidden className={`${kutu} rounded-lg border border-cizgi bg-birincil-zemin`} />)}
    </div>
  );
}
