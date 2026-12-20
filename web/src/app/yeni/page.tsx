"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { gecici } from "@/api/hata";
import { apiAl } from "@/api/istemci";
import { AltCubuk, EkranBasligi, GeriBaglantisi } from "@/arayuz/Ekran";
import { OgrenciSecimi } from "@/arayuz/OgrenciSecimi";
import { Simge } from "@/arayuz/Simge";
import { ALAN, Dugme, Hata, SINIFLAR, Yukleniyor, dugmeSinifi, hataMetni } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { metinYolu } from "@/arayuz/yollar";

const BOLUM = "text-[15px] font-semibold";
const ETIKET = "block min-w-0 text-xs font-medium text-ikincil";
const KABUL = ".pdf,.docx,.jpg,.jpeg,.png,.webp";

export default function YeniKagit() {
  const yonlendir = useRouter();
  const { veri, hata, yenile } = useVeri((api) => api.ogrenciler(), "ogrenciler");
  const [dosya, setDosya] = useState<File | null>(null);
  const [ustunde, setUstunde] = useState(false);
  const [baslik, setBaslik] = useState("Matematik kâğıdı");
  const [sinif, setSinif] = useState<number | null>(null);
  const [secili, setSecili] = useState<string[]>([]);
  const [uyari, setUyari] = useState<string | null>(null);
  const [tekrarlanabilir, setTekrarlanabilir] = useState(false);
  const form = useRef<HTMLFormElement>(null);
  const [gidiyor, setGidiyor] = useState(false);

  // Dosya sayfanın neresine bırakılırsa bırakılsın alınır; tarayıcı dosyayı açıp sayfadan çıkmaz.
  useEffect(() => {
    const dosyaMi = (o: DragEvent) => !!o.dataTransfer?.types.includes("Files");
    const uzerinde = (o: DragEvent) => {
      if (!dosyaMi(o)) return;
      o.preventDefault();
      setUstunde(true);
    };
    // `relatedTarget` yoksa sürükleme pencereden çıkmıştır.
    const ayrildi = (o: DragEvent) => { if (!o.relatedTarget) setUstunde(false); };
    const birakildi = (o: DragEvent) => {
      if (!dosyaMi(o)) return;
      o.preventDefault();
      setUstunde(false);
      const d = o.dataTransfer?.files[0];
      if (!d || gidiyor) return;
      // Bırakılan dosya `accept` süzgecinden geçmez; tür burada denetlenir.
      const uygun = KABUL.split(",").some((uzanti) => d.name.toLowerCase().endsWith(uzanti));
      setUyari(uygun ? null : "Yalnızca JPG, PNG, WebP, PDF veya Word (.docx) dosyası yüklenebilir.");
      if (uygun) setDosya(d);
    };
    window.addEventListener("dragover", uzerinde);
    window.addEventListener("dragleave", ayrildi);
    window.addEventListener("drop", birakildi);
    return () => {
      window.removeEventListener("dragover", uzerinde);
      window.removeEventListener("dragleave", ayrildi);
      window.removeEventListener("drop", birakildi);
    };
  }, [gidiyor]);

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
              <label className={`flex min-h-[180px] cursor-pointer flex-col items-center justify-center gap-3 rounded-[15px] border-2 border-dashed px-4 py-6 text-center hover:border-birincil has-focus-visible:outline-3 has-focus-visible:outline-offset-3 has-focus-visible:outline-birincil ${ustunde ? "border-birincil bg-birincil-zemin" : "border-cizgi-guclu bg-yuzey"}`}>
                <span className="grid size-11 place-items-center rounded-[11px] bg-birincil-zemin"><Simge ad="belge-yukle" /></span>
                <span className="text-[15px] font-semibold">
                  {ustunde ? "Bırakın, dosya eklensin" : (
                    <>
                      <span className="pointer-coarse:hidden">Dosyayı buraya sürükleyin veya tıklayıp seçin</span>
                      <span className="hidden pointer-coarse:inline">Dosya seçmek için dokunun</span>
                    </>
                  )}
                </span>
                <span className="text-xs text-ikincil">JPG, PNG, WebP, PDF veya Word (.docx)</span>
                <DosyaGirdisi kabul={KABUL} sec={setDosya} />
              </label>
              {/* Kamera yalnızca dokunmatik cihazda ayrı düğmedir; bilgisayarda dosya penceresinden farkı yoktur. */}
              <div className="hidden pointer-coarse:block">
                <label className={`${dugmeSinifi("yan")} relative w-full cursor-pointer justify-center has-focus-visible:outline-3 has-focus-visible:outline-offset-3 has-focus-visible:outline-birincil`}>
                  <Simge ad="kamera" />
                  Fotoğraf çek
                  <DosyaGirdisi kabul="image/jpeg,image/png,image/webp" kamera sec={setDosya} />
                </label>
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
                ) : null}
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
function DosyaGirdisi({ kabul, kamera, sec }: { kabul: string; kamera?: boolean; sec: (d: File) => void }) {
  return (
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
  );
}
