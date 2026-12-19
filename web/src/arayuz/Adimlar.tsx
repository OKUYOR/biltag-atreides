import { Fragment } from "react";
import { Simge } from "./Simge";

const ADIMLAR = ["Kâğıt yükle", "Okunan metin", "Karşılaştır", "Yazdır"];

/** Üst çubuktaki akış göstergesi. Dar ekranda yalnızca "Adım N / 4". */
export function Adimlar({ simdiki }: { simdiki: number }) {
  return (
    <>
      <p className="rounded-lg bg-birincil-zemin px-3 py-2 text-[13px] leading-[18px] font-semibold max-sm:hidden xl:hidden">Adım {simdiki} / 4</p>
      <ol aria-label="Adımlar" className="hidden items-center gap-3 text-[13px] leading-[18px] xl:flex">
        {ADIMLAR.map((ad, i) => {
          const no = i + 1;
          const burada = no === simdiki;
          const bitti = no < simdiki;
          return (
            <Fragment key={ad}>
              {i > 0 && <li aria-hidden className="h-px w-[18px] bg-cizgi" />}
              <li aria-current={burada ? "step" : undefined} className={`flex h-10 items-center gap-2 rounded-[10px] px-2.5 ${burada ? "bg-birincil-zemin font-semibold" : "font-medium text-ikincil"}`}>
                <span className={`grid size-[22px] place-items-center rounded-full text-[11px] font-bold ${burada ? "bg-birincil text-birincil-ustu" : bitti ? "bg-birincil-zemin text-birincil" : "bg-bar text-ikincil"}`}>
                  {bitti ? <Simge ad="tik-adim" /> : no}
                </span>
                {ad}
                {bitti && <span className="sr-only"> (tamamlandı)</span>}
              </li>
            </Fragment>
          );
        })}
      </ol>
    </>
  );
}
