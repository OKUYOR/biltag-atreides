"use client";

/** Açık/kapalı anahtarı. Basılıyken topuzu genişler. */
export function Anahtar({ etiket, acik, degistir, yazili, className = "" }: {
  etiket: string;
  acik: boolean;
  degistir: (yeni: boolean) => void;
  /** Durum, anahtarın yanında "Açık" / "Kapalı" diye de yazar. */
  yazili?: boolean;
  className?: string;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={acik}
      aria-label={etiket}
      onClick={() => degistir(!acik)}
      className={`group flex min-h-11 w-full cursor-pointer items-center justify-between gap-4 text-left text-sm ${className}`}
    >
      <span className="min-w-0 font-medium">{etiket}</span>
      <span aria-hidden className="flex shrink-0 items-center gap-2.5 text-[13px] text-ikincil">
        {yazili && (acik ? "Açık" : "Kapalı")}
        <span className="relative h-7 w-12 rounded-full border-2 border-cizgi-guclu bg-bar group-aria-checked:border-birincil group-aria-checked:bg-birincil">
          <span className="absolute top-px left-px size-[22px] rounded-full bg-cizgi-guclu transition-all duration-350 ease-[cubic-bezier(.34,1.56,.64,1)] group-active:w-[30px] group-aria-checked:translate-x-5 group-aria-checked:bg-birincil-ustu group-aria-checked:group-active:translate-x-3" />
        </span>
      </span>
    </button>
  );
}
