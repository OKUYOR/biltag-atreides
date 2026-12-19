"use client";

import { Anahtar } from "./Anahtar";
import { Segment } from "./Segment";
import { gorunumDegistir, useGorunum } from "./gorunum";

/** Tema, yüksek kontrast ve hareket: Görünüm menüsü ile Ayarlar ekranında ortak. */
export function GorunumSecimleri() {
  const g = useGorunum();
  return (
    <div className="space-y-3">
      <Segment soru="Tema" deger={g.tema} secenekler={[["acik", "Açık"], ["koyu", "Koyu"]]} sec={(tema) => gorunumDegistir({ tema })} />
      <Anahtar etiket="Yüksek kontrast" acik={g.kontrast} degistir={(kontrast) => gorunumDegistir({ kontrast })} />
      <Anahtar etiket="Hareketi azalt" acik={g.hareket} degistir={(hareket) => gorunumDegistir({ hareket })} />
    </div>
  );
}
