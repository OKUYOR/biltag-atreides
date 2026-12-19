"use client";

import type { AyarIstegi } from "@/api/tipler";
import { Anahtar } from "@/arayuz/Anahtar";
import { Segment } from "@/arayuz/Segment";
import { Simge } from "@/arayuz/Simge";
import { heceParcalari } from "@/kagit/hece";
import { YAZI_TIPLERI, farkliGorunur, yaziTipiSec } from "@/kagit/yaziTipi";

const ORNEK = ["1. Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Ali'nin kaç cevizi kaldı?"];

/** Sorular ve seçenekler docs/05-ui-ux-rehberi.md tablosundandır. */
const ADLAR: [keyof AyarIstegi, string][] = [["max_kelime", "Cümle sınırı"], ["yazi_tipi", "Yazı tipi"], ["punto", "Punto"], ["renkli_hece", "Renkli hece"], ["opendyslexic", "OpenDyslexic"]];
const degerYaz = (deger: AyarIstegi[keyof AyarIstegi]) =>
  typeof deger === "boolean" ? (deger ? "açık" : "kapalı") : deger === "arial" ? "Arial" : deger === "verdana" ? "Verdana" : String(deger);

export function AyarFormu({ ayar, kayitli, degistir }: { ayar: AyarIstegi; kayitli: AyarIstegi; degistir: (yeni: Partial<AyarIstegi>) => void }) {
  const degisen = ADLAR.filter(([alan]) => ayar[alan] !== kayitli[alan]);
  return (
    <div className="flex flex-col gap-4">
      <Segment satir soru="Cümlede en fazla kelime" ad="Cümlede en fazla kelime" deger={ayar.max_kelime} secenekler={[[6, "6"], [8, "8"], [10, "10"]]} sec={(max_kelime) => degistir({ max_kelime })} />
      <Segment satir soru="Yazı tipi" ad="Yazı tipi" deger={ayar.yazi_tipi} secenekler={[["arial", "Arial"], ["verdana", "Verdana"]]} sec={(yazi_tipi) => degistir({ yazi_tipi })} />
      {ayar.opendyslexic && <p className="text-[13px] text-ikincil">OpenDyslexic açıkken yazı tipi seçimi kullanılmaz.</p>}
      <Segment satir soru="Punto" ad="Punto" deger={ayar.punto} secenekler={[[14, "14"], [16, "16"]]} sec={(punto) => degistir({ punto })} />
      <Anahtar yazili etiket="Renkli hece" acik={ayar.renkli_hece} degistir={(renkli_hece) => degistir({ renkli_hece })} />
      <Anahtar yazili etiket="OpenDyslexic yazı tipi" acik={ayar.opendyslexic} degistir={(opendyslexic) => degistir({ opendyslexic })} />

      <div role="status" className="empty:hidden">
        {farkliGorunur(ayar) && (
          <p className="flex items-center gap-2.5 rounded-[10px] bg-birincil-zemin px-3.5 py-3 text-[13px] font-medium">
            <Simge ad="bilgi-kutu" />
            Bu kâğıt sınıfınkinden farklı görünecek.
          </p>
        )}
      </div>
      <p aria-live="polite" className="text-[13px] font-semibold empty:hidden">
        {degisen.length > 0 && `Kaydedilmemiş değişiklik: ${degisen.map(([alan, ad]) => `${ad} ${degerYaz(kayitli[alan])} → ${degerYaz(ayar[alan])}`).join(", ")}`}
      </p>
    </div>
  );
}

/** Seçilen ayarlarla örnek kâğıt. Kâğıt her temada beyazdır. */
export function OrnekKagit({ ayar }: { ayar: AyarIstegi }) {
  return (
    <figure className="flex min-w-0 flex-col gap-4 rounded-[15px] bg-bar px-4 py-5 sm:px-[54px] lg:sticky lg:top-4">
      <figcaption className="text-center text-[13px] font-semibold text-ikincil">Örnek kâğıt</figcaption>
      <div
        className="kagit min-h-[440px] bg-white px-8 py-7 text-[#242424]"
        style={{ fontFamily: `"${YAZI_TIPLERI[yaziTipiSec(ayar)].aile}"`, fontSize: `${ayar.punto}pt`, lineHeight: 1.5 }}
      >
        <p className="mb-4 text-[1.35em] font-bold">Doğal Sayılar</p>
        {ORNEK.map((satir) => (
          <p key={satir}>
            {ayar.renkli_hece ? heceParcalari(satir).map((p, i) => <span key={i} style={{ color: p.renk }}>{p.metin}</span>) : satir}
          </p>
        ))}
      </div>
    </figure>
  );
}
