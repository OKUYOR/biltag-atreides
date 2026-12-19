"use client";

import type { AyarIstegi } from "@/api/tipler";
import { Segment } from "@/arayuz/Segment";
import { heceParcalari } from "@/kagit/hece";
import { YAZI_TIPLERI, farkliGorunur, yaziTipiSec } from "@/kagit/yaziTipi";

const ACIK_KAPALI = [[false, "Kapalı"], [true, "Açık"]] as const;
const ORNEK = ["Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"];

/** Sorular ve seçenekler docs/05-ui-ux-rehberi.md tablosundandır. */
const ADLAR: [keyof AyarIstegi, string][] = [["max_kelime", "Cümle sınırı"], ["yazi_tipi", "Yazı tipi"], ["punto", "Punto"], ["renkli_hece", "Renkli hece"], ["opendyslexic", "OpenDyslexic"]];
const degerYaz = (deger: AyarIstegi[keyof AyarIstegi]) =>
  typeof deger === "boolean" ? (deger ? "açık" : "kapalı") : deger === "arial" ? "Arial" : deger === "verdana" ? "Verdana" : String(deger);

export function AyarFormu({ ayar, kayitli, degistir }: { ayar: AyarIstegi; kayitli: AyarIstegi; degistir: (yeni: Partial<AyarIstegi>) => void }) {
  const degisen = ADLAR.filter(([alan]) => ayar[alan] !== kayitli[alan]);
  return (
    <div className="grid gap-6 md:grid-cols-2 md:items-start">
    <div className="space-y-5">
      <Segment soru="Bir cümle en fazla kaç kelime olsun?" ad="Bir cümle en fazla kaç kelime olsun?" deger={ayar.max_kelime} secenekler={[[6, "6"], [8, "8"], [10, "10"]]} sec={(max_kelime) => degistir({ max_kelime })} />
      <div>
        <Segment
          soru="Yazı tipi"
          ad="Yazı tipi"
          deger={ayar.yazi_tipi}
          secenekler={[["arial", "Arial"], ["verdana", "Verdana"]]}
          sec={(yazi_tipi) => degistir({ yazi_tipi })}
        />
        {ayar.opendyslexic && <p className="text-base">OpenDyslexic açıkken bu seçim kullanılmaz.</p>}
      </div>
      <Segment soru="Punto" ad="Punto" deger={ayar.punto} secenekler={[[14, "14"], [16, "16"]]} sec={(punto) => degistir({ punto })} />
      <Segment soru="Renkli hece" ad="Renkli hece" deger={ayar.renkli_hece} secenekler={ACIK_KAPALI} sec={(renkli_hece) => degistir({ renkli_hece })} />
      <Segment soru="OpenDyslexic" ad="OpenDyslexic" deger={ayar.opendyslexic} secenekler={ACIK_KAPALI} sec={(opendyslexic) => degistir({ opendyslexic })} />

      <div role="status">
        {farkliGorunur(ayar) && (
          <p className="border-l-8 border-amber pl-3"><strong>! Uyarı:</strong> Bu kâğıt sınıfınkinden farklı görünecek.</p>
        )}
      </div>

    </div>
      <figure className="min-w-0 md:sticky md:top-4">
        <figcaption className="font-bold">Bu ayarlarla örnek soru</figcaption>
        <p aria-live="polite" className="text-base">
          {degisen.length > 0 && `Kaydedilmemiş değişiklik: ${degisen.map(([alan, ad]) => `${ad} ${degerYaz(kayitli[alan])} → ${degerYaz(ayar[alan])}`).join(", ")}`}
        </p>
        <div
          className="kagit mt-1 border border-cizgi bg-white p-4 text-black"
          style={{ fontFamily: `"${YAZI_TIPLERI[yaziTipiSec(ayar)].aile}"`, fontSize: `${ayar.punto}pt`, lineHeight: 1.5 }}
        >
          {ORNEK.map((satir) => (
            <p key={satir}>
              {ayar.renkli_hece ? heceParcalari(satir).map((p, i) => <span key={i} style={{ color: p.renk }}>{p.metin}</span>) : satir}
            </p>
          ))}
        </div>
      </figure>
    </div>
  );
}
