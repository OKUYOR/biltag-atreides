"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { apiAl } from "@/api/istemci";
import { OgrenciAlanlari, ogrenciOku } from "@/arayuz/OgrenciAlanlari";
import { Arama, aramayaUyar } from "@/arayuz/Arama";
import { Iskelet } from "@/arayuz/Iskelet";
import { Dugme, Hata, hataMetni } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { ogrenciYolu } from "@/arayuz/yollar";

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

  const gorunen = veri?.ogrenciler.filter((o) => aramayaUyar(o.ad, aranan)) ?? [];
  return (
    <main className="mx-auto max-w-4xl px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl font-bold">Öğrenciler</h1>
        {!!veri?.ogrenciler.length && <Arama etiket="Öğrenci ara" deger={aranan} degistir={setAranan} />}
      </div>
      {hata ? <Hata mesaj={hata} yeniden={() => void yenile()} />
        : !veri ? <Iskelet yazi="Öğrenciler yükleniyor…" />
        : veri.ogrenciler.length === 0 ? <p className="mt-6">Henüz öğrenci yok. İlk öğrencinizi aşağıdan ekleyin.</p>
        : gorunen.length === 0 ? <p role="status" className="mt-6">Aramaya uyan öğrenci yok.</p>
        : (
          <ul className="belirir mt-6 grid gap-4 sm:grid-cols-2">
            {gorunen.map((o) => (
              <li key={o.id} className="min-w-0">
                <Link href={ogrenciYolu(o.id)} className="block h-full rounded-lg border border-cizgi bg-yuzey p-5 hover:border-birincil">
                  <span className="block text-2xl font-bold wrap-anywhere">{o.ad}</span>
                  <span className="mt-1 block text-base text-ikincil">{o.sinif}. sınıf, cümlede en fazla {o.ayarlar.max_kelime} kelime</span>
                </Link>
              </li>
            ))}
          </ul>
        )}

      <form onSubmit={(o) => void ekle(o)} noValidate aria-labelledby="ekle-baslik" className="mt-10 rounded-lg border border-cizgi bg-yuzey p-5">
        <h2 id="ekle-baslik" className="mb-3 text-xl font-bold">Öğrenci ekle</h2>
        <OgrenciAlanlari />
        {uyari && <Hata mesaj={uyari} />}
        <Dugme type="submit" mesgul={gidiyor && "Ekleniyor…"} className="mt-5 w-full sm:w-auto">Öğrenciyi ekle</Dugme>
      </form>
    </main>
  );
}
