"use client";

import { useState, type FormEvent } from "react";
import { apiAl } from "@/api/istemci";
import { useOturumAc } from "@/arayuz/Cerceve";
import { ALAN, Dugme, Hata, hataMetni } from "@/arayuz/parcalar";

const EN_KISA_PAROLA = 8;

export default function Giris() {
  const oturumAc = useOturumAc();
  const [yeni, setYeni] = useState(false);
  const [hata, setHata] = useState<string | null>(null);
  const [gidiyor, setGidiyor] = useState(false);

  const gonder = async (olay: FormEvent<HTMLFormElement>) => {
    olay.preventDefault();
    const form = new FormData(olay.currentTarget);
    const oku = (alan: string) => String(form.get(alan) ?? "");
    const [ad, eposta, parola] = [oku("ad").trim(), oku("eposta").trim(), oku("parola")];
    if ((yeni && !ad) || !eposta || !parola) return setHata("Bütün alanları doldurun.");
    if (yeni && parola.length < EN_KISA_PAROLA) return setHata(`Parola en az ${EN_KISA_PAROLA} karakter olmalı.`);
    setHata(null);
    setGidiyor(true);
    try {
      const api = await apiAl();
      oturumAc(await (yeni ? api.kayit({ ad, eposta, parola }) : api.giris({ eposta, parola })));
    } catch (h) {
      setHata(hataMetni(h));
      setGidiyor(false);
    }
  };

  return (
    <main className="mx-auto grid max-w-5xl gap-10 px-4 py-10 lg:grid-cols-2 lg:items-center">
      <div className="rounded-lg border border-cizgi bg-yuzey p-6 lg:order-2">
      <h1 className="text-3xl font-bold">{yeni ? "Kayıt ol" : "Giriş yap"}</h1>
      <p className="mt-3">Kâğıdınız olduğu gibi kalır, yalnızca soru metinleri değişir.</p>
      <form onSubmit={(o) => void gonder(o)} noValidate className="mt-6 space-y-5">
        {yeni && (
          <label className="block font-bold">
            Adınız
            <input name="ad" autoComplete="name" maxLength={100} className={ALAN} />
          </label>
        )}
        <label className="block font-bold">
          E-posta
          <input name="eposta" type="email" autoComplete="username" maxLength={254} className={ALAN} />
        </label>
        <label className="block font-bold">
          {yeni ? `Parola (en az ${EN_KISA_PAROLA} karakter)` : "Parola"}
          <input name="parola" type="password" autoComplete={yeni ? "new-password" : "current-password"} maxLength={256} className={ALAN} />
        </label>
        {hata && <Hata mesaj={hata} />}
        <Dugme type="submit" mesgul={gidiyor && "Bekleyin…"} className="w-full">{yeni ? "Kayıt ol" : "Giriş yap"}</Dugme>
      </form>
      <p className="mt-6">
        {yeni ? "Hesabınız var mı?" : "Hesabınız yok mu?"}{" "}
        <button type="button" onClick={() => { setYeni(!yeni); setHata(null); }} className="cursor-pointer font-bold text-birincil underline underline-offset-4">
          {yeni ? "Giriş yapın" : "Kayıt olun"}
        </button>
      </p>
      </div>
      <section aria-label="Örnek" className="grid gap-4 sm:grid-cols-2 lg:order-1">
        <Ornek baslik="Özgün kâğıt" satirlar={["48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?"]} />
        <Ornek baslik="Uyarlanmış kâğıt" satirlar={["Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"]} />
      </section>
    </main>
  );
}

/** Kâğıt her temada beyazdır. */
function Ornek({ baslik, satirlar }: { baslik: string; satirlar: string[] }) {
  return (
    <figure>
      <figcaption className="text-base font-bold">{baslik}</figcaption>
      <div className="kagit mt-1 h-full min-h-48 border border-cizgi bg-white p-4 text-base text-black">
        <p className="font-bold">1.</p>
        {satirlar.map((s) => <p key={s}>{s}</p>)}
      </div>
    </figure>
  );
}
