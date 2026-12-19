"use client";

import { Anahtar } from "@/arayuz/Anahtar";
import { GorunumSecimleri } from "@/arayuz/GorunumSecimleri";
import { Segment } from "@/arayuz/Segment";
import { gorunumDegistir, useGorunum } from "@/arayuz/gorunum";
import { SayiliMetin } from "@/arayuz/parcalar";

export default function Ayarlar() {
  const g = useGorunum();
  return (
    <main className="mx-auto max-w-4xl px-4 py-8">
      <h1 className="text-3xl font-bold">Ayarlar</h1>
      <p className="mt-2 max-w-prose">
        Yalnızca bu cihazda saklanır ve yalnızca ekranı değiştirir. Kâğıdın yazı tipi öğrenci ayarından gelir.
      </p>
      <div className="mt-6 grid gap-6 md:grid-cols-2 md:items-start">
        <div className="space-y-6">
          <section aria-labelledby="gorunum-baslik" className="rounded-lg border border-cizgi bg-yuzey p-5">
            <h2 id="gorunum-baslik" className="mb-3 text-xl font-bold">Görünüm</h2>
            <GorunumSecimleri />
          </section>
          <section aria-labelledby="okuma-baslik" className="rounded-lg border border-cizgi bg-yuzey p-5">
            <h2 id="okuma-baslik" className="mb-3 text-xl font-bold">Okuma</h2>
            <div className="space-y-3">
              <Segment
                soru="Okuma desteği yazı tipi"
                deger={g.yazi}
                secenekler={[[false, "Standart"], [true, "OpenDyslexic"]]}
                sec={(yazi) => gorunumDegistir({ yazi })}
              />
              <Anahtar etiket="Geniş harf ve satır aralığı" acik={g.aralik} degistir={(aralik) => gorunumDegistir({ aralik })} />
            </div>
          </section>
        </div>
        <section aria-labelledby="onizleme-baslik" className="rounded-lg border border-cizgi bg-yuzey p-5">
          <h2 id="onizleme-baslik" className="text-xl font-bold">Önizleme</h2>
          <p className="mt-3 text-xl"><SayiliMetin metin="Ali'nin 48 cevizi var. 15 cevizi kardeşine verdi. Kaç cevizi kaldı?" /></p>
          <p className="mt-3">Ekran yazıları böyle görünecek. Ağaçtan ışıl ışıl yapraklar döküldü.</p>
          <p className="mt-3 text-base text-ikincil">İkincil yazı: 3. sınıf, 5 soru.</p>
          <p className="mt-3">
            <span className="text-yesil">✓ Geçti</span> · <span className="text-amber">! Uyarı</span> · <span className="text-kirmizi">✗ Durduruldu</span>
          </p>
        </section>
      </div>
    </main>
  );
}
