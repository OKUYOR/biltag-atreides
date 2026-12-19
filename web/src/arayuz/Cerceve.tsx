"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, use, useCallback, useEffect, useState, type ReactNode } from "react";
import { ApiHatasi } from "@/api/hata";
import { OTURUM_BITTI, apiAl } from "@/api/istemci";
import type { Ogretmen } from "@/api/tipler";
import { GidenVeriPaneli } from "./GidenVeriPaneli";
import { Hata, Yukleniyor, hataMetni } from "./parcalar";

const GIRIS = "/giris";
const OturumAc = createContext<(ogretmen: Ogretmen) => void>(() => undefined);
/** Giriş ekranı, açılan oturumu çerçeveye bununla bildirir. */
export const useOturumAc = () => use(OturumAc);

const MENU = [["/", "Kâğıtlar"], ["/ogrenciler", "Öğrenciler"]] as const;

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
      <header className="bg-murekkep text-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-8 gap-y-1 px-4 py-3">
          <Link href="/" className="text-xl font-bold focus-visible:outline-fosfor">BEP-Köprü</Link>
          {ogretmen && (
            <>
              <nav aria-label="Ana menü" className="flex gap-6">
                {MENU.map(([adres, ad]) => (
                  <Link
                    key={adres}
                    href={adres}
                    aria-current={yol === adres ? "page" : undefined}
                    className="decoration-fosfor decoration-4 underline-offset-8 hover:underline focus-visible:outline-fosfor aria-[current=page]:underline"
                  >
                    {ad}
                  </Link>
                ))}
              </nav>
              <GidenVeriPaneli />
              <p className="min-w-0 wrap-anywhere text-base sm:ml-auto">{ogretmen.ad}</p>
              <button type="button" onClick={() => void cik()} className="cursor-pointer text-base underline underline-offset-4 focus-visible:outline-fosfor">Çıkış</button>
            </>
          )}
        </div>
      </header>
      {hata && <div className="mx-auto max-w-3xl px-4"><Hata mesaj={hata} yeniden={ogretmen === undefined ? () => void sor() : undefined} /></div>}
      {gorunur ? children : !hata && <div className="px-4"><Yukleniyor /></div>}
    </OturumAc>
  );
}
