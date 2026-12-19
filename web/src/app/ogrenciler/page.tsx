"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { apiAl } from "@/api/istemci";
import type { Ogrenci } from "@/api/tipler";
import { OgrenciAlanlari, ogrenciOku } from "@/arayuz/OgrenciAlanlari";
import { Arama, aramayaUyar } from "@/arayuz/Arama";
import { EkranBasligi } from "@/arayuz/Ekran";
import { Iskelet } from "@/arayuz/Iskelet";
import { Dugme, Hata, YuklemeHatasi, hataMetni } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { ogrenciYolu } from "@/arayuz/yollar";

const IZGARA = "grid gap-4 sm:grid-cols-2";

/** "En fazla 10 kelime · Arial · 14 punto" */
const ozet = ({ ayarlar: a }: Ogrenci) =>
  [`En fazla ${a.max_kelime} kelime`, `${a.opendyslexic ? "OpenDyslexic" : a.yazi_tipi === "arial" ? "Arial" : "Verdana"} · ${a.punto} punto`];

export default function Ogrenciler() {
  const yonlendir = useRouter();
  const { veri, hata, yenile } = useVeri((api) => api.ogrenciler(), "ogrenciler");
  const [uyari, setUyari] = useState<string | null>(null);
  const [gidiyor, setGidiyor] = useState(false);
  const [aranan, setAranan] = useState("");

  const ekle = async (olay: FormEvent<HTMLFormElement>) => {
    olay.preventDefault();
    const istek = ogrenciOku(olay.currentTarget);
    if (!istek) return setUyari("Öğrencinin adını yazın ve sınıfını seçin.");
    setUyari(null);
    setGidiyor(true);
    try {
      // Eklenen öğrencinin ayarları hemen seçilebilsin diye kendi sayfası açılır.
      yonlendir.push(ogrenciYolu((await (await apiAl()).ogrenciEkle(istek)).id));
    } catch (h) {
      setUyari(hataMetni(h));
      setGidiyor(false);
    }
  };

  const ogrenciler = veri?.ogrenciler ?? [];
  const gorunen = ogrenciler.filter((o) => aramayaUyar(o.ad, aranan));
  const sinif = ogrenciler[0] && ogrenciler.every((o) => o.sinif === ogrenciler[0]!.sinif) ? `${ogrenciler[0].sinif}. sınıf` : null;
  return (
    <main className="flex flex-1 flex-col pb-12">
      <EkranBasligi
        ust={sinif}
        baslik="Öğrenciler"
        aciklama="Okuma desteği ayarları her öğrenci için ayrı tutulur."
        durum={ogrenciler.length > 0 && `${ogrenciler.length} öğrenci`}
      />
      <div className="kap grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_384px]">
        <div className="flex min-w-0 flex-col gap-4">
          {ogrenciler.length > 0 && <div><Arama etiket="Öğrenci ara" deger={aranan} degistir={setAranan} /></div>}
          {hata ? <YuklemeHatasi baslik="Öğrenciler yüklenemedi" mesaj={hata} yeniden={() => void yenile()} />
            : !veri ? <Iskelet yazi="Öğrenciler yükleniyor…" adet={4} kutu="h-[143px]" sinif={IZGARA} />
            : ogrenciler.length === 0 ? <p>Henüz öğrenci yok. İlk öğrencinizi yandaki formdan ekleyin.</p>
            : gorunen.length === 0 ? <p role="status">Aramaya uyan öğrenci yok.</p>
            : (
              <ul className={`belirir ${IZGARA}`}>
                {gorunen.map((o) => (
                  <li key={o.id} className="min-w-0">
                    <Link href={ogrenciYolu(o.id)} className="kart flex h-full flex-col gap-4 p-[22px] hover:border-birincil">
                      <span>
                        <span className="block text-[17px] font-semibold wrap-anywhere">{o.ad}</span>
                        <span className="block text-[13px] text-ikincil">{o.sinif}. sınıf</span>
                      </span>
                      <span className="flex flex-wrap gap-x-3 text-xs font-medium text-ikincil">
                        {ozet(o).map((parca) => <span key={parca}>{parca}</span>)}
                      </span>
                      <span className="text-[13px] font-semibold">Ayarları aç ›</span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
        </div>

        <form onSubmit={(o) => void ekle(o)} noValidate aria-labelledby="ekle-baslik" className="kart flex flex-col gap-4 p-[22px]">
          <h2 id="ekle-baslik" className="text-lg font-semibold">Öğrenci ekle</h2>
          <OgrenciAlanlari />
          {uyari && <Hata mesaj={uyari} />}
          <Dugme type="submit" mesgul={gidiyor && "Ekleniyor…"} className="w-full">Ekle</Dugme>
          <p className="text-xs text-ikincil">Ad ve sınıf dışarıya gönderilmez.</p>
        </form>
      </div>
    </main>
  );
}
