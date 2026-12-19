"use client";

import { Anahtar } from "./Anahtar";
import { Segment } from "./Segment";
import { gorunumDegistir, useGorunum } from "./gorunum";

/** Tema, yüksek kontrast ve hareket: Görünüm menüsü ile Ayarlar ekranında ortak. */
export function GorunumSecimleri({ menu }: { menu?: boolean }) {
  const g = useGorunum();
  const ic = menu ? "min-h-12 px-3.5" : "";
  return (
    <div className={menu ? "flex flex-col gap-1" : "flex flex-col gap-4"}>
      <Segment soru="Tema" satir={!menu} dikey={menu} deger={g.tema} secenekler={[["acik", "Açık"], ["koyu", "Koyu"]]} sec={(tema) => gorunumDegistir({ tema })} />
      <Anahtar etiket="Yüksek kontrast" acik={g.kontrast} degistir={(kontrast) => gorunumDegistir({ kontrast })} className={ic} />
      <Anahtar etiket="Hareketi azalt" acik={g.hareket} degistir={(hareket) => gorunumDegistir({ hareket })} className={ic} />
    </div>
  );
}
