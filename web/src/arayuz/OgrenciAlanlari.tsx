import { ALAN, SINIFLAR } from "./parcalar";

/** Öğrencinin adı ve sınıfı: ekleme ve düzenleme formlarında ortak. */
export function OgrenciAlanlari({ ad, sinif }: { ad?: string; sinif?: number }) {
  return (
    <div className="grid gap-4 sm:grid-cols-[1fr_9rem]">
      <label className="block font-bold">
        Öğrencinin adı
        <input name="ad" defaultValue={ad} maxLength={100} autoComplete="off" className={ALAN} />
      </label>
      <label className="block font-bold">
        Sınıf
        <select name="sinif" defaultValue={sinif ?? ""} className={ALAN}>
          <option value="">Seçin</option>
          {SINIFLAR.map((s) => <option key={s} value={s}>{s}. sınıf</option>)}
        </select>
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
