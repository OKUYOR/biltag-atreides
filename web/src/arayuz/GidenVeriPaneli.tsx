"use client";

import type { GidenVeri } from "@/api/tipler";
import { AcilirPanel } from "./AcilirPanel";
import { Simge } from "./Simge";
import { Hata, Yukleniyor } from "./parcalar";
import { useVeri } from "./useVeri";

const AMAC: Record<GidenVeri["kayitlar"][number]["amac"], string> = {
  uyarlama: "Uyarlama",
  islem_cikarma: "İşlem çıkarma",
  uyari: "Uyarı notu",
};
const ZAMAN = new Intl.DateTimeFormat("tr-TR", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });

/** Üst çubuktaki "Dışarı giden veri" düğmesi ve açılan paneli (FR-61). */
export function GidenVeriPaneli() {
  return (
    <AcilirPanel
      etiket="Dışarı giden veri"
      dugmeSinifi="flex min-h-10 items-center gap-2 rounded-[11px] border border-cizgi bg-yuzey px-3 text-[13px] hover:bg-birincil-zemin"
      dugmeIcerigi={<><Simge ad="kilit" className="text-ikincil" /><span aria-hidden className="max-sm:hidden">Dışarı giden veri</span></>}
      sinif="p-6 sm:w-[420px]"
    >
      {(kapat) => <Icerik kapat={kapat} />}
    </AcilirPanel>
  );
}

const Satir = ({ ad, deger, koyu }: { ad: string; deger: string; koyu?: boolean }) => (
  <div className={`flex justify-between gap-4 py-3 ${koyu ? "" : "text-ikincil"}`}>
    <dt className={koyu ? "text-ikincil" : ""}>{ad}</dt>
    <dd className="text-right font-semibold">{deger}</dd>
  </div>
);

/** Her açılışta sunucudan yeniden alınır. */
function Icerik({ kapat }: { kapat: () => void }) {
  const { veri, hata, yenile } = useVeri((api) => api.gidenVeri(), "giden-veri");
  return (
    <div className="flex flex-col gap-[18px]">
      <div className="flex items-start justify-between gap-4">
        <h2 className="text-lg font-semibold">Dışarı giden veri</h2>
        <button type="button" aria-label="Kapat" onClick={kapat} className="-my-2 -mr-3 size-11 shrink-0 cursor-pointer text-base text-ikincil">✕</button>
      </div>
      <p className="text-[13px] text-ikincil">Yapay zekâya gönderilen her metin burada görünür.</p>
      <dl className="kart px-4 py-1 text-[13px]">
        {veri && <Satir ad="Toplam" deger={`${veri.toplam_bayt.toLocaleString("tr-TR")} bayt`} koyu />}
        <Satir ad="Öğrenci adı" deger="✓ Gönderilmedi" />
        <Satir ad="Fotoğraf ve BEP belgesi" deger="✓ Gönderilmedi" />
      </dl>
      {hata && <Hata mesaj={hata} yeniden={() => void yenile()} />}
      {!veri && !hata && <Yukleniyor />}
      {veri && (veri.kayitlar.length === 0 ? <p className="text-[13px]">Henüz dışarıya bir şey gönderilmedi.</p> : (
        <ol className="flex flex-col gap-[18px]">
          {veri.kayitlar.map((k, i) => (
            <li key={i}>
              <p className="text-xs font-semibold text-ikincil">
                {ZAMAN.format(new Date(k.zaman))} · {AMAC[k.amac] ?? k.amac} · {k.giden_bayt.toLocaleString("tr-TR")} bayt · {k.model}
              </p>
              <p className="kart mt-2 p-5 text-sm whitespace-pre-wrap wrap-anywhere">{k.giden_metin}</p>
            </li>
          ))}
        </ol>
      ))}
    </div>
  );
}
