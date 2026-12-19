import Link from "next/link";
import type { ReactNode } from "react";
import { Simge, type SimgeAdi } from "./Simge";
import { dugmeSinifi } from "./parcalar";

/** Ekran başlığı: küçük üst yazı, başlık, açıklama ve sağda durum. */
export function EkranBasligi({ ust, ek, baslik, aciklama, durum }: {
  ust?: ReactNode;
  /** Üst yazının yanındaki kâğıt veya öğrenci bilgisi. */
  ek?: ReactNode;
  baslik: ReactNode;
  aciklama?: ReactNode;
  durum?: ReactNode;
}) {
  return (
    <div className="kap flex flex-wrap items-center justify-between gap-x-6 gap-y-2 py-6 lg:min-h-36 lg:py-4">
      <div className="flex min-w-0 flex-col items-start gap-1.5">
        {ust && (
          <p className="flex min-w-0 flex-wrap items-center gap-2 text-[11px] leading-4 font-bold">
            {ust}
            {ek && <><span aria-hidden className="text-xs font-semibold text-ikincil">·</span><span className="text-xs font-medium text-ikincil wrap-anywhere">{ek}</span></>}
          </p>
        )}
        <h1 className="text-[32px] leading-11 font-bold wrap-anywhere lg:text-4xl">{baslik}</h1>
        {aciklama && <p className="text-[15px] leading-[22px] text-ikincil">{aciklama}</p>}
      </div>
      {durum && <div className="flex flex-wrap items-center gap-4 text-[13px] leading-[18px] font-semibold">{durum}</div>}
    </div>
  );
}

/** Ekranın altına yapışan çubuk: solda geri, sağda durum ve devam eylemi. */
export function AltCubuk({ sol, orta, simge, durum, className = "", children }: {
  sol?: ReactNode;
  orta?: ReactNode;
  simge?: SimgeAdi;
  durum?: ReactNode;
  className?: string;
  children?: ReactNode;
}) {
  return (
    <div className={`alt-cubuk sticky bottom-0 z-20 mt-auto border-t border-cizgi bg-yuzey ${className}`}>
      <div className="kap flex flex-wrap items-center justify-between gap-x-4 gap-y-3 py-3 lg:min-h-[95px]">
        {sol ?? <span />}
        {orta && <div className="text-[13px] text-ikincil">{orta}</div>}
        <div className="ml-auto flex flex-wrap items-center justify-end gap-x-4 gap-y-2 max-sm:contents">
          {durum && (
            <p className="flex items-center gap-2 text-[13px] leading-[18px] font-medium text-ikincil max-sm:order-first max-sm:w-full">
              {simge && <Simge ad={simge} />}
              {durum}
            </p>
          )}
          {children}
        </div>
      </div>
    </div>
  );
}

export function GeriBaglantisi({ href, children = "Geri" }: { href: string; children?: ReactNode }) {
  return (
    <Link href={href} className={dugmeSinifi("yan")}>
      <Simge ad="geri" />
      {children}
    </Link>
  );
}
