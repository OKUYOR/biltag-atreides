"use client";

import { useRef, useState } from "react";
import type { GidenVeri } from "@/api/tipler";
import { Dugme, Hata, Yukleniyor } from "./parcalar";
import { useVeri } from "./useVeri";

const PANEL = "giden-veri";
const AMAC: Record<GidenVeri["kayitlar"][number]["amac"], string> = {
  uyarlama: "Cümlelere bölme",
  islem_cikarma: "İşlem çıkarma",
  uyari: "Uyarı notu",
};
const ZAMAN = new Intl.DateTimeFormat("tr-TR", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });

/** Üst çubuktaki "Dışarı giden veri" düğmesi ve açılan paneli (FR-61). */
export function GidenVeriPaneli() {
  const [acik, setAcik] = useState(false);
  const dugme = useRef<HTMLButtonElement>(null);
  const kapat = () => {
    setAcik(false);
    dugme.current?.focus();
  };

  return (
    // contents: düğme üst çubuğun satırında durur, panel altında tam genişlik alır.
    <div className="contents" onKeyDown={(o) => o.key === "Escape" && acik && kapat()}>
      <button
        ref={dugme}
        type="button"
        aria-expanded={acik}
        aria-controls={PANEL}
        onClick={() => setAcik(!acik)}
        className="cursor-pointer decoration-fosfor decoration-4 underline-offset-8 hover:underline focus-visible:outline-fosfor aria-expanded:underline"
      >
        Dışarı giden veri
      </button>
      {acik && <Icerik kapat={kapat} />}
    </div>
  );
}

/** Her açılışta sunucudan yeniden alınır. */
function Icerik({ kapat }: { kapat: () => void }) {
  const { veri, hata, yenile } = useVeri((api) => api.gidenVeri(), PANEL);
  return (
    <section id={PANEL} aria-label="Dışarı giden veri" className="order-last max-h-[60vh] w-full overflow-y-auto rounded-md bg-white p-4 text-base text-murekkep">
      <p className="max-w-prose">
        <strong>Öğrenci adı gönderilmedi.</strong> Sınıfı, BEP belgesi ve kâğıdın fotoğrafı da gönderilmez.
        Yapay zekâ hizmetine giden metin aşağıda aynen yazar.
      </p>
      {hata && <Hata mesaj={hata} yeniden={() => void yenile()} />}
      {!veri && !hata && <Yukleniyor />}
      {veri && (veri.kayitlar.length === 0 ? <p className="mt-3">Henüz dışarıya bir şey gönderilmedi.</p> : (
        <>
          <p className="mt-3">
            Toplam <strong>{veri.toplam_bayt.toLocaleString("tr-TR")} bayt</strong>. Aşağıda son {veri.kayitlar.length} gönderim var.
          </p>
          <ol className="mt-2 divide-y divide-cizgi border-y border-cizgi">
            {veri.kayitlar.map((k, i) => (
              <li key={i} className="py-2">
                <p className="text-kursun">
                  {ZAMAN.format(new Date(k.zaman))} · {AMAC[k.amac] ?? k.amac} · {k.giden_bayt.toLocaleString("tr-TR")} bayt · model: {k.model}
                </p>
                <p className="whitespace-pre-wrap wrap-anywhere">{k.giden_metin}</p>
              </li>
            ))}
          </ol>
        </>
      ))}
      <div className="mt-3 flex flex-wrap gap-3">
        <Dugme tur="yan" onClick={() => void yenile()}>Yenile</Dugme>
        <Dugme tur="yan" onClick={kapat}>Kapat</Dugme>
      </div>
    </section>
  );
}
