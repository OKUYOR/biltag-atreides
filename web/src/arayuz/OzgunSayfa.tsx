"use client";

import { useEffect, useState } from "react";
import { apiAl } from "@/api/istemci";
import type { Sayfa } from "@/api/tipler";
import { Hata, Yukleniyor, hataMetni } from "./parcalar";

const CERCEVE_PAYI_MM = 1.5;

/** Özgün sayfa görüntüsü; soru parçaları çerçevelidir, çerçeveye basınca sorusuna gidilir. */
export function OzgunSayfa({ sayfa, sorular = [], secili, sec }: {
  sayfa: Sayfa;
  /** Verilmezse çerçeve çizilmez. */
  sorular?: { id: string; etiket: string; atla: boolean }[];
  secili?: string | null;
  sec?: (soruId: string) => void;
}) {
  const [adres, setAdres] = useState<string | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [deneme, setDeneme] = useState(0);

  useEffect(() => {
    let kapandi = false;
    let acik: string | null = null;
    apiAl()
      .then((api) => api.sayfaGorseli(sayfa.gorsel))
      .then((blob) => {
        if (kapandi) return;
        acik = URL.createObjectURL(blob);
        setAdres(acik);
      })
      .catch((h: unknown) => {
        if (!kapandi) setHata(hataMetni(h));
      });
    return () => {
      kapandi = true;
      if (acik) URL.revokeObjectURL(acik);
    };
  }, [sayfa.gorsel, deneme]);

  if (hata)
    return <Hata mesaj={hata} yeniden={() => { setHata(null); setDeneme(deneme + 1); }} />;

  const yuzde = (mm: number, toplam: number) => `${(mm / toplam) * 100}%`;
  return (
    <div className="kagit relative w-full border border-cizgi bg-white" style={{ aspectRatio: `${sayfa.genislik_mm} / ${sayfa.yukseklik_mm}` }}>
      {!adres && <div className="p-4"><Yukleniyor>Sayfa yükleniyor…</Yukleniyor></div>}
      {adres && <img src={adres} alt={`Özgün kâğıdın ${sayfa.no}. sayfası`} className="absolute inset-0 size-full" />}
      {adres && sayfa.parcalar.map((p) => {
        const soru = p.tur === "soru" && sorular.find((s) => s.id === p.soru_id);
        if (!soru) return null;
        return (
          <button
            key={p.id}
            type="button"
            onClick={() => sec?.(soru.id)}
            aria-label={`${soru.etiket} soruya git${soru.atla ? " (değişmeyecek)" : ""}`}
            className={`absolute rounded-xs border-2 ${soru.atla ? "border-dashed border-neutral-500" : "border-neutral-900"} ${secili === soru.id ? "border-4 bg-black/10" : "hover:bg-black/5"}`}
            style={{
              left: yuzde(p.x_mm - CERCEVE_PAYI_MM, sayfa.genislik_mm),
              top: yuzde(p.y_mm - CERCEVE_PAYI_MM, sayfa.yukseklik_mm),
              width: yuzde(p.genislik_mm + 2 * CERCEVE_PAYI_MM, sayfa.genislik_mm),
              height: yuzde(p.yukseklik_mm + 2 * CERCEVE_PAYI_MM, sayfa.yukseklik_mm),
            }}
          />
        );
      })}
    </div>
  );
}
