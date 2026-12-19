"use client";

import Link from "next/link";
import { useState } from "react";
import type { KagitOzeti } from "@/api/tipler";
import { Arama, aramayaUyar } from "@/arayuz/Arama";
import { Iskelet } from "@/arayuz/Iskelet";
import { Hata } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { karsilastirYolu, metinYolu } from "@/arayuz/yollar";

const DURUM: Record<KagitOzeti["durum"], string> = {
  metin_onayi: "okunan metin onayınızı bekliyor",
  metin_onaylandi: "metin onaylandı, uyarlanmadı",
  uyarlaniyor: "uyarlanıyor",
  hazir: "uyarlandı",
};

const KART = "flex h-full min-h-44 flex-col rounded-lg border border-cizgi bg-yuzey p-5 hover:border-birincil";

export default function AnaSayfa() {
  const { veri, hata, yenile } = useVeri((api) => api.kagitlar(), "kagitlar");
  const [aranan, setAranan] = useState("");
  const gorunen = veri?.kagitlar.filter((k) => aramayaUyar(k.baslik, aranan)) ?? [];
  return (
    <main className="mx-auto max-w-6xl px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl font-bold">Kâğıtlar</h1>
        {!!veri?.kagitlar.length && <Arama etiket="Kâğıt ara" deger={aranan} degistir={setAranan} />}
      </div>
      <p className="mt-3">Kâğıdınız olduğu gibi kalır, yalnızca soru metinleri değişir.</p>

      {hata && <Hata mesaj={hata} yeniden={() => void yenile()} />}
      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Link href="/yeni" className={`${KART} items-center justify-center border-2 border-dashed border-cizgi-guclu text-2xl font-bold`}>
          <span aria-hidden className="text-4xl font-normal">+</span>
          Yeni kâğıt
        </Link>
        {veri && (
          <ul className="belirir contents">
            {gorunen.map((k) => (
              <li key={k.id} className="min-w-0">
                <Link href={k.durum === "hazir" || k.durum === "uyarlaniyor" ? karsilastirYolu(k.id) : metinYolu(k.id)} className={KART}>
                  <span className="block text-2xl font-bold wrap-anywhere">{k.baslik}</span>
                  <span className="mt-2 block text-base text-ikincil">
                    {k.sinif}. sınıf, {k.soru_sayisi} soru{k.ogrenci_sayisi > 0 && `, ${k.ogrenci_sayisi} öğrenci`}
                  </span>
                  <span className="mt-auto block pt-3 text-base">{DURUM[k.durum]}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
      {!veri && !hata && <Iskelet yazi="Kâğıtlar yükleniyor…" kutu="h-44" />}
      {veri && veri.kagitlar.length === 0 && <p className="mt-6">Henüz kâğıt yok. İlk kâğıdınızın fotoğrafını çekerek başlayın.</p>}
      {!!veri?.kagitlar.length && gorunen.length === 0 && <p role="status" className="mt-6">Aramaya uyan kâğıt yok.</p>}
    </main>
  );
}
