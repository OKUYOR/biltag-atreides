"use client";

import Link from "next/link";
import { useState } from "react";
import type { KagitOzeti } from "@/api/tipler";
import { Arama, aramayaUyar } from "@/arayuz/Arama";
import { EkranBasligi } from "@/arayuz/Ekran";
import { Iskelet } from "@/arayuz/Iskelet";
import { Simge } from "@/arayuz/Simge";
import { YuklemeHatasi } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { karsilastirYolu, metinYolu } from "@/arayuz/yollar";

const DURUM: Record<KagitOzeti["durum"], readonly [string, string]> = {
  metin_onayi: ["Onay bekliyor", "text-amber"],
  metin_onaylandi: ["Uyarlanmadı", "text-ikincil"],
  uyarlaniyor: ["Uyarlanıyor", "text-ikincil"],
  hazir: ["Hazır", "text-yesil"],
};

const IZGARA = "grid grid-cols-[repeat(auto-fill,minmax(min(280px,100%),1fr))] gap-6";
const KART = "kart flex h-[360px] min-w-0 flex-col overflow-hidden hover:border-birincil";

export default function AnaSayfa() {
  const { veri, hata, yenile } = useVeri((api) => api.kagitlar(), "kagitlar");
  const [aranan, setAranan] = useState("");
  const kagitlar = veri?.kagitlar ?? [];
  const gorunen = kagitlar.filter((k) => aramayaUyar(k.baslik, aranan));
  const bekleyen = kagitlar.filter((k) => k.durum === "metin_onayi").length;
  // Bütün kâğıtlar aynı sınıftansa başlığın üstüne yazılır.
  const sinif = kagitlar[0] && kagitlar.every((k) => k.sinif === kagitlar[0]!.sinif) ? `${kagitlar[0].sinif}. sınıf` : null;
  return (
    <main className="flex flex-1 flex-col pb-12">
      <EkranBasligi
        ust={sinif}
        baslik="Kâğıtlar"
        aciklama="Kaldığınız kâğıttan devam edin veya yeni bir kâğıt yükleyin."
        durum={kagitlar.length > 0 && (
          <>
            {bekleyen > 0 && <p>{bekleyen} kâğıt onay bekliyor</p>}
            <Arama etiket="Kâğıt ara" deger={aranan} degistir={setAranan} />
          </>
        )}
      />
      <div className="kap">
        {hata ? <YuklemeHatasi baslik="Kâğıtlar yüklenemedi" mesaj={hata} yeniden={() => void yenile()} /> : (
          <div className={`sirali ${IZGARA}`}>
            <Link href="/yeni" aria-label="Yeni kâğıt" className="flex h-[360px] flex-col items-center justify-center gap-3 rounded-[15px] border border-dashed border-birincil bg-birincil-zemin p-4 text-center">
              <span className="grid size-14 place-items-center rounded-full bg-birincil text-birincil-ustu"><Simge ad="arti" /></span>
              <span className="text-lg font-semibold">Yeni kâğıt</span>
              <span className="text-[13px] text-ikincil">Fotoğraf çekin, PDF veya Word seçin</span>
            </Link>
            {veri && (
              <ul className="contents">
                {gorunen.map((k) => (
                  <li key={k.id} className="min-w-0">
                    <Link href={k.durum === "hazir" || k.durum === "uyarlaniyor" ? karsilastirYolu(k.id) : metinYolu(k.id)} className={KART}>
                      <Onizleme kagit={k} />
                      <span className="flex flex-col gap-1.5 px-4 py-3.5">
                        <span className="truncate text-[15px] font-semibold">{k.baslik}</span>
                        <span className="text-[13px] text-ikincil">
                          {k.soru_sayisi} soru{k.ogrenci_sayisi > 0 && ` · ${k.ogrenci_sayisi} öğrenci`}
                        </span>
                        <span className={`py-1 text-xs font-semibold ${DURUM[k.durum][1]}`}>{DURUM[k.durum][0]}</span>
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
        {!veri && !hata && (
          <Iskelet yazi="Kâğıtlar yükleniyor…" adet={4} kutu="h-[360px] p-4" sinif={`${IZGARA} mt-6`}>
            <div className="h-48 rounded-lg bg-bar" />
            <div className="mt-4 h-4 w-2/3 rounded bg-bar" />
            <div className="mt-3 h-3 w-2/5 rounded bg-bar" />
            <div className="mt-3 h-6 w-1/3 rounded-md bg-bar" />
          </Iskelet>
        )}
        {veri && kagitlar.length === 0 && <p className="mt-6">Henüz kâğıt yok. İlk kâğıdınızın fotoğrafını çekerek başlayın.</p>}
        {kagitlar.length > 0 && gorunen.length === 0 && <p role="status" className="mt-6">Aramaya uyan kâğıt yok.</p>}
      </div>
    </main>
  );
}

/** Kâğıdın küçük çizimi: başlık ve soru sayısı kadar satır. Sayfa görseli listede gelmez. */
function Onizleme({ kagit }: { kagit: KagitOzeti }) {
  return (
    <span aria-hidden className="flex h-60 shrink-0 justify-center overflow-hidden bg-zemin pt-5">
      <span className="kagit flex h-[260px] w-[184px] flex-col gap-[9px] border border-[#e2e2e2] bg-white p-4 text-[#242424]">
        <span className="text-xs font-bold">{kagit.baslik}</span>
        {Array.from({ length: Math.min(kagit.soru_sayisi, 4) }, (_, i) => (
          <span key={i} className="flex gap-1.5 pt-1.5">
            <span className="text-[9px] leading-3 font-semibold text-[#626262]">{i + 1}.</span>
            <span className="flex flex-col gap-[5px] pt-[3px]">
              <span className="h-[5px] w-[126px] rounded-[3px] bg-[#ebebeb]" />
              <span className={`h-[5px] rounded-[3px] bg-[#ebebeb] ${i % 2 ? "w-[70px]" : "w-[100px]"}`} />
            </span>
          </span>
        ))}
      </span>
    </span>
  );
}
