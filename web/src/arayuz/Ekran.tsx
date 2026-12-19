"use client";

import Link from "next/link";
import { useLayoutEffect, useRef, type ReactNode } from "react";
import { hareketAz } from "./Miknatis";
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

/** Durum yazısı değişince hap yeni genişliğine yumuşakça geçer. */
function useGenisleyen() {
  const kutu = useRef<HTMLDivElement>(null);
  const onceki = useRef({ en: 0, boy: 0 });
  const gecis = useRef<Animation>(null);
  useLayoutEffect(() => {
    const e = kutu.current!;
    if (gecis.current?.playState === "running") return;
    const { offsetWidth: en, offsetHeight: boy } = e;
    const eski = onceki.current;
    onceki.current = { en, boy };
    // İlk ölçümde, birden çok satırda, telefonda ve hareket azaltılınca geçiş yok.
    if (!eski.en || eski.en === en || Math.max(eski.boy, boy) > 80 || hareketAz() || !e.animate) return;
    if (window.matchMedia?.("(max-width: 639px)").matches) return;
    const tekSatir = { flexWrap: "nowrap", overflow: "hidden" };
    gecis.current = e.animate([{ width: `${eski.en}px`, ...tekSatir }, { width: `${en}px`, ...tekSatir }], { duration: 250, easing: "cubic-bezier(0.22, 1, 0.36, 1)" });
  });
  return kutu;
}

/** Ekranın altında yüzen hap: geri, durum ve devam eylemi. Telefonda düz satır. */
export function AltCubuk({ sol, orta, ortaSinifi = "", ust, simge, durum, className = "", children }: {
  sol?: ReactNode;
  /** Hapın ortasındaki kısa not veya kısayollar (Figma "Yazdır"). */
  orta?: ReactNode;
  ortaSinifi?: string;
  /** Hapın üstünde duran bildirim, hata ve liste. */
  ust?: ReactNode;
  simge?: SimgeAdi;
  durum?: ReactNode;
  className?: string;
  children?: ReactNode;
}) {
  const hap = useGenisleyen();
  return (
    // Hapın çevresi saydamdır ve tıklamayı alttaki içeriğe geçirir.
    <div className={`alt-cubuk pointer-events-none sticky bottom-0 z-20 mt-auto px-6 pt-3.5 pb-[18px] max-sm:pointer-events-auto max-sm:bg-zemin max-sm:px-4 max-sm:pt-3 max-sm:pb-3 ${className}`}>
      <div className="pointer-events-auto mx-auto mb-2 flex w-full max-w-xl flex-col items-center gap-2 empty:hidden [&>*]:my-0 [&>:empty]:hidden">{ust}</div>
      <div ref={hap} className="yuzen-cubuk pointer-events-auto mx-auto flex w-fit max-w-full flex-wrap items-center justify-center gap-x-8 gap-y-2 max-sm:w-full max-sm:gap-x-3 max-sm:[&_.bg-birincil]:grow max-sm:[&_.miknatis]:rounded-full">
        {sol}
        {orta && <div className={`min-w-0 text-[13px] text-ikincil sm:max-xl:max-w-64 sm:max-xl:text-center max-sm:order-first max-sm:w-full max-sm:text-center ${ortaSinifi}`}>{orta}</div>}
        <div className="flex flex-wrap items-center justify-end gap-x-4 gap-y-2 max-sm:contents">
          {durum && (
            <p className="flex min-w-0 items-center gap-2 text-[13px] leading-[18px] font-medium text-ikincil max-sm:order-first max-sm:w-full max-sm:justify-center">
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
