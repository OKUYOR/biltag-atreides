"use client";

import { useRouter } from "next/navigation";
import { useRef, useState, type FormEvent } from "react";
import { gecici } from "@/api/hata";
import { apiAl } from "@/api/istemci";
import { AltCubuk, EkranBasligi, GeriBaglantisi } from "@/arayuz/Ekran";
import { OgrenciSecimi } from "@/arayuz/OgrenciSecimi";
import { Simge, type SimgeAdi } from "@/arayuz/Simge";
import { ALAN, Dugme, Hata, SINIFLAR, Yukleniyor, hataMetni } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { metinYolu } from "@/arayuz/yollar";

const BOLUM = "text-[15px] font-semibold";
const ETIKET = "block min-w-0 text-xs font-medium text-ikincil";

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
    if (!baslik.trim() || !sinifDegeri) return setUyari("Kâğıdın başlığını yazın ve sınıfını seçin.");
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
    <main className="flex flex-1 flex-col">
      <EkranBasligi ust="Adım 1 / 4" baslik="Kâğıt yükle" aciklama="Boş matematik kâğıdınızı ekleyin, ardından öğrencilerinizi seçin." />
      <form ref={form} onSubmit={(o) => void gonder(o)} className="flex flex-1 flex-col" noValidate>
        <div className="kap pb-8">
          <div className="flex max-w-xl flex-col gap-6">
            <section aria-label="Kâğıt dosyası" className="flex flex-col gap-2.5">
              <h2 className={BOLUM}>Kâğıdı ekle</h2>
              <div className="grid grid-cols-3 gap-2.5">
                <DosyaSecici etiket="Fotoğraf çek" simge="kamera" kabul="image/jpeg,image/png,image/webp" kamera sec={setDosya} />
                <DosyaSecici etiket="Görsel seç" simge="gorsel" kabul="image/jpeg,image/png,image/webp" sec={setDosya} />
                <DosyaSecici etiket="PDF veya Word seç" simge="belge-yukle" kabul=".pdf,.docx" sec={setDosya} />
              </div>
              <div aria-live="polite">
                {dosya ? (
                  <div className="kart flex min-h-[55px] items-center gap-2.5 px-3 py-1">
                    <Simge ad="tik" />
                    <p className="min-w-0 flex-1">
                      <span className="block truncate text-[13px] font-semibold">{dosya.name}</span>
                      <span className="block text-[11px] font-medium text-ikincil">Seçildi</span>
                    </p>
                    <button type="button" aria-label="Dosyayı kaldır" onClick={() => setDosya(null)} className="grid size-11 shrink-0 cursor-pointer place-items-center text-ikincil">
                      <Simge ad="carpi" />
                    </button>
                  </div>
                ) : <p className="text-[13px] text-ikincil">Boş kâğıdın fotoğrafı, PDF veya Word dosyası.</p>}
              </div>
            </section>

            <section className="flex flex-col gap-2.5">
              <h2 className={BOLUM}>Kâğıt bilgileri</h2>
              <div className="grid grid-cols-[1fr_7rem] gap-2.5">
                <label className={ETIKET}>
                  Başlık
                  <input value={baslik} maxLength={100} onChange={(o) => setBaslik(o.target.value)} className={ALAN} />
                </label>
                <label className={ETIKET}>
                  Sınıf
                  <span className="relative block">
                    <select value={sinifDegeri ?? ""} onChange={(o) => setSinif(Number(o.target.value) || null)} className={`${ALAN} appearance-none pr-8`}>
                      <option value="">Seçin</option>
                      {SINIFLAR.map((s) => <option key={s} value={s}>{s}. sınıf</option>)}
                    </select>
                    <Simge ad="asagi" className="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2" />
                  </span>
                </label>
              </div>
            </section>

            {hata ? <Hata mesaj={hata} yeniden={() => void yenile()} />
              : !veri ? <Yukleniyor>Öğrenciler yükleniyor…</Yukleniyor>
              : <OgrenciSecimi baslik="Öğrenci seçimi" ogrenciler={veri.ogrenciler} secili={secili} degistir={setSecili} />}

            {uyari && <Hata mesaj={uyari} yeniden={tekrarlanabilir ? () => form.current?.requestSubmit() : undefined} />}
            {gidiyor && <p role="status">Kâğıt okunuyor. Bu ekranı kapatmayın.</p>}
          </div>
        </div>
        <AltCubuk sol={<GeriBaglantisi href="/" />}>
          <Dugme type="submit" mesgul={gidiyor && "Okunuyor…"}>Metni oku</Dugme>
        </AltCubuk>
      </form>
    </main>
  );
}

/** `kamera`: telefonda doğrudan kamerayı açar (canlı kamera erişimi HTTPS isterdi). */
function DosyaSecici({ etiket, simge, kabul, kamera, sec }: { etiket: string; simge: SimgeAdi; kabul: string; kamera?: boolean; sec: (d: File) => void }) {
  return (
    <label className="miknatis kart relative flex min-h-[100px] cursor-pointer flex-col items-center justify-center gap-[9px] px-2 py-3 text-center text-xs font-semibold hover:border-birincil has-focus-visible:outline-3 has-focus-visible:outline-offset-3 has-focus-visible:outline-birincil">
      <span className="grid size-9 place-items-center rounded-[9px] bg-birincil-zemin"><Simge ad={simge} /></span>
      {etiket}
      <input
        type="file"
        accept={kabul}
        capture={kamera ? "environment" : undefined}
        className="sr-only"
        onChange={(o) => {
          const secilen = o.target.files?.[0];
          if (secilen) sec(secilen);
          // Aynı dosya kaldırıldıktan sonra yeniden seçilebilsin.
          o.target.value = "";
        }}
      />
    </label>
  );
}
