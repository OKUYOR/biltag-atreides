"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { apiAl, type Api } from "@/api/istemci";
import { hataMetni } from "./parcalar";

/** Sayfa açılınca veriyi ister; yükleniyor, hata ve yeniden deneme durumlarını tutar. */
export function useVeri<T>(getir: (api: Api) => Promise<T>, anahtar: string) {
  const [veri, setVeri] = useState<T | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const son = useRef(getir);
  const istek = useRef(0);
  useEffect(() => void (son.current = getir));

  const yenile = useCallback(async () => {
    const no = ++istek.current;
    setHata(null);
    try {
      const gelen = await son.current(await apiAl());
      if (no === istek.current) setVeri(gelen);
    } catch (h) {
      if (no === istek.current) setHata(hataMetni(h));
    }
  }, []);

  useEffect(() => {
    void yenile();
    return () => void istek.current++;
  }, [yenile, anahtar]);

  return { veri, hata, yenile };
}
