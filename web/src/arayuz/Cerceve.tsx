"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, use, useCallback, useEffect, useState, type ReactNode } from "react";
import { ApiHatasi } from "@/api/hata";
import { OTURUM_BITTI, apiAl } from "@/api/istemci";
import type { Ogretmen } from "@/api/tipler";
import { AcilirPanel } from "./AcilirPanel";
import { GidenVeriPaneli } from "./GidenVeriPaneli";
import { GorunumSecimleri } from "./GorunumSecimleri";
import { TemaDugmesi } from "./TemaDugmesi";
import { HAP, useHap } from "./hap";
import { Hata, Yukleniyor, hataMetni } from "./parcalar";

const GIRIS = "/giris";
const OturumAc = createContext<(ogretmen: Ogretmen) => void>(() => undefined);
/** Giriş ekranı, açılan oturumu çerçeveye bununla bildirir. */
export const useOturumAc = () => use(OturumAc);

const MENU = [["/", "Kâğıtlar"], ["/ogrenciler", "Öğrenciler"], ["/ayarlar", "Ayarlar"]] as const;

function AnaMenu({ yol }: { yol: string }) {
  const [kutu, yer] = useHap<HTMLElement>("[aria-current=page]", yol);
  return (
    <nav ref={kutu} aria-label="Ana menü" className="relative flex flex-wrap gap-1">
      <span aria-hidden className={HAP} style={yer} />
      {MENU.map(([adres, ad]) => (
        <Link
          key={adres}
          href={adres}
          aria-current={yol === adres ? "page" : undefined}
          className="relative flex min-h-11 items-center rounded-md px-3 aria-[current=page]:font-bold hover:underline"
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
  return (
    <OturumAc value={setOgretmen}>
      <header className="border-b border-cizgi bg-bar text-murekkep">
        <div className="relative mx-auto flex max-w-7xl flex-wrap items-center gap-x-4 gap-y-1 px-4 py-2">
          <Link href="/" className="mr-4 text-xl font-bold">BEP-Köprü</Link>
          {ogretmen && <AnaMenu yol={yol} />}
          <div className="ml-auto flex flex-wrap items-center gap-x-2">
            {ogretmen && <GidenVeriPaneli />}
            <AcilirPanel etiket="Görünüm" genislik="sm:w-80">
              {(kapat) => (
                <>
                  <GorunumSecimleri />
                  {ogretmen && <Link href="/ayarlar" onClick={kapat} className="mt-3 inline-block underline underline-offset-4">Bütün ayarlar</Link>}
                </>
              )}
            </AcilirPanel>
            <TemaDugmesi />
          </div>
          {ogretmen && (
            <div className="flex min-w-0 items-center gap-4 text-base">
              <p className="min-w-0 wrap-anywhere">{ogretmen.ad}</p>
              <button type="button" onClick={() => void cik()} className="min-h-11 cursor-pointer underline underline-offset-4">Çıkış</button>
            </div>
          )}
        </div>
      </header>
      {hata && <div className="mx-auto max-w-3xl px-4"><Hata mesaj={hata} yeniden={ogretmen === undefined ? () => void sor() : undefined} /></div>}
      {gorunur ? children : !hata && <div className="px-4"><Yukleniyor /></div>}
    </OturumAc>
  );
}
