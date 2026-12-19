import type { ReactNode } from "react";

/** İçerik gelene kadar aynı yerde duran kutular. Kendiliğinden hareket etmez. */
export function Iskelet({ yazi, adet = 3, kutu = "h-16", sinif = "mt-6 space-y-3", children }: {
  yazi: string;
  adet?: number;
  kutu?: string;
  sinif?: string;
  /** Kutunun içindeki gri parçalar; verilmezse kutu düz gridir. */
  children?: ReactNode;
}) {
  return (
    <div role="status" className={`bekleme ${sinif}`}>
      <span className="sr-only">{yazi}</span>
      {Array.from({ length: adet }, (_, i) => <div key={i} aria-hidden className={`${kutu} kart ${children ? "" : "bg-birincil-zemin"}`}>{children}</div>)}
    </div>
  );
}
