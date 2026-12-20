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

/** Gönderilen govdedeki alanların öğretmene gösterilen adları. */
const ALAN: Record<string, string> = {
  soru_metni: "Soru",
  siklar: "Şıklar",
  metin: "Metin",
  asil_metin: "Asıl metin",
  yeni_metin: "Sadeleştirilmiş metin",
  max_kelime: "Cümle başına en fazla kelime",
};

export interface OkunurAlan {
  ad: string;
  deger: string;
}

function degerYazisi(deger: unknown): string {
  if (Array.isArray(deger)) return deger.map((d, i) => `${String.fromCharCode(65 + i)}) ${degerYazisi(d)}`).join("\n");
  if (deger !== null && typeof deger === "object") return JSON.stringify(deger);
  return String(deger);
}

/**
 * Sunucunun kaydettiği giden metni (ilk satır görevin JSON govdesi, varsa sonraki satırlar düzeltme
 * notu; bkz. backend/app/uyarlama/kayit.py) başlıklı alanlara çevirir. Çözülemezse `null` döner ve
 * metin olduğu gibi gösterilir. Yalnızca görünümü değiştirir; ham metin panelde açılabilir kalır.
 */
export function okunurHale(metin: string): OkunurAlan[] | null {
  const satirSonu = metin.indexOf("\n");
  const govde = satirSonu === -1 ? metin : metin.slice(0, satirSonu);
  const duzeltme = satirSonu === -1 ? "" : metin.slice(satirSonu + 1).trim();
  let nesne: unknown;
  try {
    nesne = JSON.parse(govde);
  } catch {
    return null;
  }
  if (nesne === null || typeof nesne !== "object" || Array.isArray(nesne)) return null;
  const alanlar: OkunurAlan[] = [];
  const ekle = (anahtar: string, deger: unknown) => {
    if (anahtar === "gorev" || deger === null || deger === undefined || deger === "") return;
    if (Array.isArray(deger) && deger.length === 0) return;
    if (typeof deger === "object" && !Array.isArray(deger)) {
      for (const [a, d] of Object.entries(deger)) ekle(a, d);
      return;
    }
    alanlar.push({ ad: ALAN[anahtar] ?? anahtar, deger: degerYazisi(deger) });
  };
  for (const [anahtar, deger] of Object.entries(nesne)) ekle(anahtar, deger);
  if (duzeltme) alanlar.push({ ad: "Düzeltme notu", deger: duzeltme });
  return alanlar;
}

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

function GidenMetin({ metin }: { metin: string }) {
  const alanlar = okunurHale(metin);
  if (!alanlar) return <p className="kart mt-2 p-5 text-sm whitespace-pre-wrap wrap-anywhere">{metin}</p>;
  return (
    <div className="kart mt-2 p-5 text-sm">
      <dl className="flex flex-col gap-3">
        {alanlar.map((a, i) => (
          <div key={i}>
            <dt className="text-xs text-ikincil">{a.ad}</dt>
            <dd className="mt-0.5 whitespace-pre-wrap wrap-anywhere">{a.deger}</dd>
          </div>
        ))}
      </dl>
      <details className="mt-3 text-xs text-ikincil">
        <summary className="cursor-pointer">Gönderilen ham metni göster</summary>
        <pre className="mt-2 font-mono whitespace-pre-wrap wrap-anywhere">{metin}</pre>
      </details>
    </div>
  );
}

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
              <GidenMetin metin={k.giden_metin} />
            </li>
          ))}
        </ol>
      ))}
    </div>
  );
}
