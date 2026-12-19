import { Simge } from "./Simge";
import { ALAN, SINIFLAR } from "./parcalar";

const ETIKET = "block min-w-0 text-[13px] font-medium text-ikincil";

/** Öğrencinin adı ve sınıfı: ekleme ve düzenleme formlarında ortak. */
export function OgrenciAlanlari({ ad, sinif }: { ad?: string; sinif?: number }) {
  return (
    <div className="flex flex-col gap-4">
      <label className={ETIKET}>
        Ad
        <input name="ad" defaultValue={ad} maxLength={100} autoComplete="off" placeholder="Öğrencinin adı" className={ALAN} />
      </label>
      <label className={ETIKET}>
        Sınıf
        <span className="relative block">
          <select name="sinif" defaultValue={sinif ?? ""} className={`${ALAN} appearance-none pr-9`}>
            <option value="">Seçin</option>
            {SINIFLAR.map((s) => <option key={s} value={s}>{s}. sınıf</option>)}
          </select>
          <Simge ad="asagi" className="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2" />
        </span>
      </label>
    </div>
  );
}

/** Eksik alan varsa null döner. */
export function ogrenciOku(form: HTMLFormElement) {
  const veri = new FormData(form);
  const ad = String(veri.get("ad")).trim();
  const sinif = Number(veri.get("sinif"));
  return ad && sinif ? { ad, sinif } : null;
}
