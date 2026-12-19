"use client";

/** Açık/kapalı anahtarı. Basılıyken topuzu genişler. Durum yazıyla da söylenir. */
export function Anahtar({ etiket, acik, degistir }: { etiket: string; acik: boolean; degistir: (yeni: boolean) => void }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={acik}
      aria-label={etiket}
      onClick={() => degistir(!acik)}
      className="group flex min-h-11 w-full cursor-pointer items-center justify-between gap-4 text-left"
    >
      <span className="min-w-0">{etiket}</span>
      <span aria-hidden className="flex shrink-0 items-center gap-2 text-base text-ikincil">
        {acik ? "Açık" : "Kapalı"}
        <span className="relative h-[30px] w-[52px] rounded-full border-2 border-cizgi-guclu bg-yuzey group-aria-checked:border-birincil group-aria-checked:bg-birincil">
          <span className="absolute top-0.5 left-0.5 h-[22px] w-[22px] rounded-full bg-cizgi-guclu transition-all duration-350 ease-[cubic-bezier(.34,1.56,.64,1)] group-active:w-[30px] group-aria-checked:translate-x-[22px] group-aria-checked:bg-birincil-ustu group-aria-checked:group-active:translate-x-[14px]" />
        </span>
      </span>
    </button>
  );
}
