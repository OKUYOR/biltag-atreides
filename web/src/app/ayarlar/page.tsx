"use client";

import { Anahtar } from "@/arayuz/Anahtar";
import { EkranBasligi } from "@/arayuz/Ekran";
import { GorunumSecimleri } from "@/arayuz/GorunumSecimleri";
import { Segment } from "@/arayuz/Segment";
import { gorunumDegistir, useGorunum } from "@/arayuz/gorunum";

const BOLUM = "kart flex flex-col gap-4 p-[22px]";

export default function Ayarlar() {
  const g = useGorunum();
  return (
    <main className="flex flex-1 flex-col pb-12">
      <EkranBasligi
        ust="BEP-Köprü"
        baslik="Ayarlar"
        aciklama="Görünüm ve okuma tercihleri bu cihazda saklanır."
        durum="Tercihler kaydedildi"
      />
      <div className="kap grid items-start gap-6 lg:grid-cols-[minmax(0,720fr)_minmax(0,552fr)]">
        <div className="flex min-w-0 flex-col gap-4">
          <section aria-labelledby="gorunum-baslik" className={BOLUM}>
            <h2 id="gorunum-baslik" className="text-lg font-semibold">Görünüm</h2>
            <GorunumSecimleri />
          </section>
          <section aria-labelledby="okuma-baslik" className={BOLUM}>
            <h2 id="okuma-baslik" className="text-lg font-semibold">Okuma desteği yazı tipi</h2>
            <Segment
              satir
              soru="Arayüz yazı tipi"
              deger={g.yazi}
              secenekler={[[false, "Standart"], [true, "OpenDyslexic"]]}
              sec={(yazi) => gorunumDegistir({ yazi })}
            />
            <Anahtar etiket="Geniş harf ve satır aralığı" acik={g.aralik} degistir={(aralik) => gorunumDegistir({ aralik })} />
          </section>
          <p className="text-xs text-ikincil">Bu tercihler yalnızca ekranı değiştirir. Kâğıdın yazı tipi öğrenci ayarından gelir.</p>
        </div>
        <section aria-labelledby="onizleme-baslik" className="kart flex flex-col gap-3 p-[22px]">
          <h2 id="onizleme-baslik" className="text-[13px] font-semibold text-ikincil">Önizleme</h2>
          <div className="text-[22px] leading-[1.8]">
            <p>Ali&apos;nin 48 cevizi var.</p>
            <p>15 cevizi kardeşine verdi.</p>
            <p>Ali&apos;nin kaç cevizi kaldı?</p>
          </div>
        </section>
      </div>
    </main>
  );
}
