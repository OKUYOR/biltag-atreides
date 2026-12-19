"use client";

import Link from "next/link";
import type { KagitOzeti } from "@/api/tipler";
import { Hata, Yukleniyor, dugmeSinifi } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { karsilastirYolu, metinYolu } from "@/arayuz/yollar";

const DURUM: Record<KagitOzeti["durum"], string> = {
  metin_onayi: "okunan metin onayınızı bekliyor",
  metin_onaylandi: "metin onaylandı, uyarlanmadı",
  uyarlaniyor: "uyarlanıyor",
  hazir: "uyarlandı",
};

export default function AnaSayfa() {
  const { veri, hata, yenile } = useVeri((api) => api.kagitlar(), "kagitlar");
  return (
    <main className="mx-auto max-w-3xl px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl font-bold">Kâğıtlar</h1>
        <Link href="/yeni" className={dugmeSinifi()}>Yeni kâğıt</Link>
      </div>
      <p className="mt-3">Kâğıdınız olduğu gibi kalır, yalnızca soru metinleri değişir.</p>

      {hata ? <Hata mesaj={hata} yeniden={() => void yenile()} />
        : !veri ? <Yukleniyor>Kâğıtlar yükleniyor…</Yukleniyor>
        : veri.kagitlar.length === 0 ? <p className="mt-8">Henüz kâğıt yok. İlk kâğıdınızın fotoğrafını çekerek başlayın.</p>
        : (
          <ul className="mt-6 divide-y divide-cizgi border-y border-cizgi">
            {veri.kagitlar.map((k) => (
              <li key={k.id}>
                <Link
                  href={k.durum === "hazir" || k.durum === "uyarlaniyor" ? karsilastirYolu(k.id) : metinYolu(k.id)}
                  className="block py-4 hover:bg-birincil-zemin"
                >
                  <span className="block font-bold wrap-anywhere underline decoration-birincil underline-offset-4">{k.baslik}</span>
                  <span className="block text-base text-ikincil">
                    {k.sinif}. sınıf, {k.soru_sayisi} soru{k.ogrenci_sayisi > 0 && `, ${k.ogrenci_sayisi} öğrenci`}: {DURUM[k.durum]}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
    </main>
  );
}
