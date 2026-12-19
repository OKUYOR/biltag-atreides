"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, use, useCallback, useEffect, useState, type ReactNode } from "react";
import { ApiHatasi } from "@/api/hata";
import { OTURUM_BITTI, apiAl } from "@/api/istemci";
import type { Ogretmen } from "@/api/tipler";
import { AcilirPanel } from "./AcilirPanel";
import { Adimlar } from "./Adimlar";
import { GidenVeriPaneli } from "./GidenVeriPaneli";
import { GorunumSecimleri } from "./GorunumSecimleri";
import { Simge } from "./Simge";
import { TemaDugmesi, YUVARLAK } from "./TemaDugmesi";
import { HAP_MENU, useHap } from "./hap";
import { Hata, Yukleniyor, hataMetni } from "./parcalar";

const GIRIS = "/giris";
const OturumAc = createContext<(ogretmen: Ogretmen) => void>(() => undefined);
/** Giriş ekranı, açılan oturumu çerçeveye bununla bildirir. */
export const useOturumAc = () => use(OturumAc);

const MENU = [["/", "Kâğıtlar"], ["/ogrenciler", "Öğrenciler"]] as const;

/** Akış ekranlarında menü yerine adım göstergesi durur. */
const adim = (yol: string) =>
  yol === "/yeni" ? 1 : yol.endsWith("/metin") ? 2 : yol.endsWith("/karsilastir") ? 3 : yol.endsWith("/yazdir") ? 4 : 0;

function AnaMenu({ yol }: { yol: string }) {
  const bolum = yol.startsWith("/ogrenciler") ? "/ogrenciler" : yol === "/" || yol.startsWith("/kagit") ? "/" : "";
  const [kutu, yer] = useHap<HTMLElement>("[aria-current=page]", bolum);
  return (
    <nav ref={kutu} aria-label="Ana menü" className="relative flex flex-wrap gap-2">
      <span aria-hidden className={HAP_MENU} style={yer} />
      {MENU.map(([adres, ad]) => (
        <Link
          key={adres}
          href={adres}
          aria-current={bolum === adres ? "page" : undefined}
          className="relative flex min-h-10 items-center rounded-[10px] px-3.5 text-[13px] font-medium text-ikincil hover:underline aria-[current=page]:font-semibold aria-[current=page]:text-birincil"
        >
          {ad}
        </Link>
      ))}
    </nav>
  );
}

/** Üst çubuk ve giriş kapısı: oturum yoksa yalnızca giriş ekranı görünür. */
export function Cerceve({ children }: { children: ReactNode }) {
  const yol = usePathname();
  const yonlendir = useRouter();
  // undefined: henüz sorulmadı, null: giriş yok
  const [ogretmen, setOgretmen] = useState<Ogretmen | null | undefined>(undefined);
  const [hata, setHata] = useState<string | null>(null);

  const sor = useCallback(async () => {
    setHata(null);
    try {
      setOgretmen(await (await apiAl()).ben());
    } catch (h) {
      if (h instanceof ApiHatasi && h.durum === 401) setOgretmen(null);
      else setHata(hataMetni(h));
    }
  }, []);
  useEffect(() => void sor(), [sor]);
  useEffect(() => {
    const bitti = () => setOgretmen(null);
    window.addEventListener(OTURUM_BITTI, bitti);
    return () => window.removeEventListener(OTURUM_BITTI, bitti);
  }, []);

  const giriste = yol === GIRIS;
  useEffect(() => {
    if (ogretmen === null && !giriste) yonlendir.replace(GIRIS);
    if (ogretmen && giriste) yonlendir.replace("/");
  }, [ogretmen, giriste, yonlendir]);

  const cik = async () => {
    setHata(null);
    try {
      await (await apiAl()).cikis();
      setOgretmen(null);
    } catch (h) {
      setHata(hataMetni(h));
    }
  };

  const gorunur = ogretmen !== undefined && giriste === (ogretmen === null);
  const akis = adim(yol);
  return (
    <OturumAc value={setOgretmen}>
      {ogretmen && !giriste && (
        // Figma "Üst yüzen hap". `relative` burada: açılır paneller bu kutuya göre yerleşir.
        <header className={`relative mx-auto w-full max-w-[1440px] px-3 py-2.5 sm:px-6 ${akis ? "min-[390px]:max-sm:px-9" : ""}`}>
          <div className={`flex min-h-14 flex-wrap items-center justify-between gap-x-4 gap-y-2 rounded-[29px] border border-cizgi bg-yuzey px-3 py-[5px] lg:px-12 ${akis
            // Telefonda akış ekranı: Figma'daki gibi 50 px'lik tek satır; 3 px boşluk köşedekileri hapın içinde tutar.
            ? "max-sm:min-h-[50px] max-sm:gap-x-2 max-sm:px-0 min-[360px]:max-sm:px-[3px] max-sm:py-[2px] max-[389px]:gap-x-0.5"
            : "max-sm:py-[3px] max-sm:pr-1 max-sm:pl-2"}`}>
            <Link href="/" className="flex min-h-11 items-center gap-2.5 text-xl leading-[26px] font-bold max-[389px]:gap-1.5">
              <span className="grid size-[34px] place-items-center rounded-[9px] bg-birincil text-birincil-ustu"><Simge ad="kopru" /></span>
              BEP-Köprü
            </Link>
            <div className={`ml-auto flex flex-wrap items-center justify-end gap-2 xl:gap-4 ${akis ? "max-[389px]:gap-1" : ""}`}>
              {akis ? <Adimlar simdiki={akis} /> : <AnaMenu yol={yol} />}
              <GidenVeriPaneli />
              <div className={`flex gap-2 ${akis ? "max-[389px]:gap-1" : ""}`}>
                <TemaDugmesi />
                <AcilirPanel
                  etiket="Görünüm"
                  dugmeIcerigi={<Simge ad="gorunum" />}
                  dugmeSinifi={`${YUVARLAK} ${yol === "/ayarlar" ? "border-birincil bg-birincil-zemin" : ""}`}
                  sinif="p-2.5 sm:w-[252px]"
                >
                  {(kapat) => (
                    <>
                      <GorunumSecimleri menu />
                      <Link href="/ayarlar" onClick={kapat} className="flex min-h-11 items-center px-3.5 text-sm font-semibold">Tüm ayarlar ›</Link>
                      <div className="mt-1 flex items-center justify-between gap-3 border-t border-cizgi px-3.5 pt-2">
                        <p className="min-w-0 text-[13px] text-ikincil wrap-anywhere">{ogretmen.ad}</p>
                        <button type="button" onClick={() => void cik()} className="min-h-11 shrink-0 cursor-pointer text-sm font-semibold">Çıkış</button>
                      </div>
                    </>
                  )}
                </AcilirPanel>
              </div>
            </div>
          </div>
        </header>
      )}
      {hata && <div className="mx-auto w-full max-w-3xl px-4"><Hata mesaj={hata} yeniden={ogretmen === undefined ? () => void sor() : undefined} /></div>}
      {gorunur ? children : !hata && <div className="px-4"><Yukleniyor /></div>}
    </OturumAc>
  );
}
