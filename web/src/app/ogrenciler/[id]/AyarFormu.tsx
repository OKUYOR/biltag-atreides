"use client";

import type { AyarIstegi } from "@/api/tipler";
import { heceParcalari } from "@/kagit/hece";
import { YAZI_TIPLERI, farkliGorunur, yaziTipiSec } from "@/kagit/yaziTipi";

const ACIK_KAPALI = [[false, "Kapalı"], [true, "Açık"]] as const;
const ORNEK = ["Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"];

/** Sorular ve seçenekler docs/05-ui-ux-rehberi.md tablosundandır. */
export function AyarFormu({ ayar, degistir }: { ayar: AyarIstegi; degistir: (yeni: Partial<AyarIstegi>) => void }) {
  return (
    <div className="space-y-5">
      <Secim soru="Bir cümle en fazla kaç kelime olsun?" deger={ayar.max_kelime} secenekler={[[6, "6"], [8, "8"], [10, "10"]]} sec={(max_kelime) => degistir({ max_kelime })} />
      <Secim
        soru="Yazı tipi"
        deger={ayar.yazi_tipi}
        secenekler={[["arial", "Arial"], ["verdana", "Verdana"]]}
        sec={(yazi_tipi) => degistir({ yazi_tipi })}
        not={ayar.opendyslexic ? "OpenDyslexic açıkken bu seçim kullanılmaz." : undefined}
      />
      <Secim soru="Punto" deger={ayar.punto} secenekler={[[14, "14"], [16, "16"]]} sec={(punto) => degistir({ punto })} />
      <Secim soru="Renkli hece" deger={ayar.renkli_hece} secenekler={ACIK_KAPALI} sec={(renkli_hece) => degistir({ renkli_hece })} />
      <Secim soru="OpenDyslexic" deger={ayar.opendyslexic} secenekler={ACIK_KAPALI} sec={(opendyslexic) => degistir({ opendyslexic })} />

      <div role="status">
        {farkliGorunur(ayar) && (
          <p className="border-l-8 border-amber pl-3"><strong>! Uyarı:</strong> Bu kâğıt sınıfınkinden farklı görünecek.</p>
        )}
      </div>

      <figure>
        <figcaption className="font-bold">Bu ayarlarla örnek soru</figcaption>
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

function Secim<T extends string | number | boolean>({ soru, deger, secenekler, sec, not }: {
  soru: string;
  deger: T;
  secenekler: readonly (readonly [T, string])[];
  sec: (yeni: T) => void;
  not?: string;
}) {
  return (
    <fieldset>
      <legend className="font-bold">{soru}</legend>
      <div className="mt-1 flex flex-wrap gap-x-8">
        {secenekler.map(([secenek, ad]) => (
          <label key={ad} className="flex cursor-pointer items-center gap-3 py-1.5">
            <input type="radio" name={soru} checked={deger === secenek} onChange={() => sec(secenek)} className="size-5 accent-birincil" />
            {ad}
          </label>
        ))}
      </div>
      {not && <p className="text-base">{not}</p>}
    </fieldset>
  );
}
