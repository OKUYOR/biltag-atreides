"use client";

import { useRouter } from "next/navigation";
import { useRef, useState, type FormEvent } from "react";
import { gecici } from "@/api/hata";
import { apiAl } from "@/api/istemci";
import { OgrenciSecimi } from "@/arayuz/OgrenciSecimi";
import { ALAN, Adimlar, Dugme, Hata, SINIFLAR, Yukleniyor, dugmeSinifi, hataMetni } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { metinYolu } from "@/arayuz/yollar";

export default function YeniKagit() {
  const yonlendir = useRouter();
  const { veri, hata, yenile } = useVeri((api) => api.ogrenciler(), "ogrenciler");
  const [dosya, setDosya] = useState<File | null>(null);
  const [baslik, setBaslik] = useState("Matematik kâğıdı");
  const [sinif, setSinif] = useState<number | null>(null);
  const [secili, setSecili] = useState<string[]>([]);
  const [uyari, setUyari] = useState<string | null>(null);
  const [tekrarlanabilir, setTekrarlanabilir] = useState(false);
  const form = useRef<HTMLFormElement>(null);
  const [gidiyor, setGidiyor] = useState(false);

  // Sınıf seçilmediyse işaretlenen ilk öğrencinin sınıfı gelir.
  const sinifDegeri = sinif ?? veri?.ogrenciler.find((o) => o.id === secili[0])?.sinif ?? null;

  const gonder = async (olay: FormEvent) => {
    olay.preventDefault();
    setTekrarlanabilir(false);
    if (!dosya) return setUyari("Önce kâğıdın fotoğrafını çekin veya dosyasını seçin.");
    if (secili.length === 0) return setUyari("En az bir öğrenci işaretleyin.");
    if (!baslik.trim() || !sinifDegeri) return setUyari("Kâğıdın adını yazın ve sınıfını seçin.");
    setUyari(null);
    setGidiyor(true);
    try {
      const { kagit } = await (await apiAl()).kagitYukle({ dosya, baslik: baslik.trim(), sinif: sinifDegeri });
      yonlendir.push(metinYolu(kagit.id, secili));
    } catch (h) {
      setUyari(hataMetni(h));
      setTekrarlanabilir(gecici(h));
      setGidiyor(false);
    }
  };

  return (
    <main className="mx-auto max-w-xl px-4 py-6">
      <Adimlar simdiki={1} />
      <h1 className="mt-6 text-3xl font-bold">Yeni kâğıt</h1>
      <form ref={form} onSubmit={(o) => void gonder(o)} className="mt-6 space-y-8" noValidate>
        <section aria-label="Kâğıt dosyası">
          <div className="grid gap-3 sm:grid-cols-2">
            <DosyaSecici etiket="Fotoğraf çek" kabul="image/jpeg,image/png" kamera sec={setDosya} />
            <DosyaSecici etiket="Dosya seç" kabul=".pdf,.docx,.jpg,.jpeg,.png" sec={setDosya} />
          </div>
          <p className="mt-3 wrap-anywhere" aria-live="polite">
            {dosya ? <>Seçilen: <strong>{dosya.name}</strong></> : "Boş kâğıdın fotoğrafı, PDF veya Word dosyası."}
          </p>
        </section>

        {hata ? <Hata mesaj={hata} yeniden={() => void yenile()} />
          : !veri ? <Yukleniyor>Öğrenciler yükleniyor…</Yukleniyor>
          : <OgrenciSecimi ogrenciler={veri.ogrenciler} secili={secili} degistir={setSecili} />}

        <div className="grid gap-4 sm:grid-cols-[1fr_9rem]">
          <label className="block font-bold">
            Kâğıdın adı
            <input value={baslik} maxLength={100} onChange={(o) => setBaslik(o.target.value)} className={ALAN} />
          </label>
          <label className="block font-bold">
            Sınıf
            <select value={sinifDegeri ?? ""} onChange={(o) => setSinif(Number(o.target.value) || null)} className={ALAN}>
              <option value="">Seçin</option>
              {SINIFLAR.map((s) => <option key={s} value={s}>{s}. sınıf</option>)}
            </select>
          </label>
        </div>

        {uyari && <Hata mesaj={uyari} yeniden={tekrarlanabilir ? () => form.current?.requestSubmit() : undefined} />}
        {gidiyor && <p role="status">Kâğıt okunuyor. Bu ekranı kapatmayın.</p>}
        <Dugme type="submit" disabled={gidiyor} className="w-full">{gidiyor ? "Okunuyor…" : "Kâğıdı yükle"}</Dugme>
      </form>
    </main>
  );
}

/** `kamera`: telefonda doğrudan kamerayı açar (canlı kamera erişimi HTTPS isterdi). */
function DosyaSecici({ etiket, kabul, kamera, sec }: { etiket: string; kabul: string; kamera?: boolean; sec: (d: File) => void }) {
  return (
    <label className={`${dugmeSinifi(kamera ? "asil" : "yan")} relative block cursor-pointer text-center has-focus-visible:outline-3 has-focus-visible:outline-offset-3 has-focus-visible:outline-birincil`}>
      {etiket}
      <input
        type="file"
        accept={kabul}
        capture={kamera ? "environment" : undefined}
        className="sr-only"
        onChange={(o) => {
          const secilen = o.target.files?.[0];
          if (secilen) sec(secilen);
        }}
      />
    </label>
  );
}
