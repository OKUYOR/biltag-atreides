"use client";

import { useState, type FormEvent } from "react";
import { apiAl } from "@/api/istemci";
import { useOturumAc } from "@/arayuz/Cerceve";
import { ALAN, Dugme, Hata, hataMetni } from "@/arayuz/parcalar";

const EN_KISA_PAROLA = 8;
const ETIKET = "block text-[13px] font-medium text-ikincil";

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
    <main className="kap flex flex-1 flex-col items-center justify-center gap-10 py-10 lg:flex-row lg:gap-24">
      <section aria-label="Örnek" className="w-full max-w-[560px] max-lg:order-2">
        <p className="text-[28px] leading-tight font-bold lg:text-[34px]">Kâğıdınız olduğu gibi kalır, yalnızca soru metinleri değişir.</p>
        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          <Ornek baslik="Özgün" satirlar={["48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?"]} />
          <Ornek baslik="Uyarlanmış" satirlar={["Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Ali'nin kaç cevizi kaldı?"]} />
        </div>
      </section>
      <div className="kart flex w-full max-w-[400px] flex-col gap-4 p-8">
        <p className="text-xl font-bold">BEP-Köprü</p>
        <h1 className="text-[26px] font-bold">{yeni ? "Kayıt ol" : "Giriş yap"}</h1>
        <form onSubmit={(o) => void gonder(o)} noValidate className="flex flex-col gap-4">
          {yeni && (
            <label className={ETIKET}>
              Adınız
              <input name="ad" autoComplete="name" maxLength={100} className={ALAN} />
            </label>
          )}
          <label className={ETIKET}>
            E-posta
            <input name="eposta" type="email" autoComplete="username" maxLength={254} placeholder="ornek@okul.test" className={ALAN} />
          </label>
          <label className={ETIKET}>
            {yeni ? `Parola (en az ${EN_KISA_PAROLA} karakter)` : "Parola"}
            <input name="parola" type="password" autoComplete={yeni ? "new-password" : "current-password"} maxLength={256} placeholder="••••••••" className={ALAN} />
          </label>
          {hata && <Hata mesaj={hata} />}
          <Dugme type="submit" mesgul={gidiyor && "Bekleyin…"} className="w-full">{yeni ? "Kayıt ol" : "Giriş yap"}</Dugme>
        </form>
        <button type="button" onClick={() => { setYeni(!yeni); setHata(null); }} className="min-h-11 cursor-pointer self-start text-[13px] font-semibold hover:underline">
          {yeni ? "Giriş yapın" : "Yeni hesap oluştur"}
        </button>
      </div>
    </main>
  );
}

/** Kâğıt her temada beyazdır. */
function Ornek({ baslik, satirlar }: { baslik: string; satirlar: string[] }) {
  return (
    <figure className="flex flex-col gap-2">
      <figcaption className="text-[13px] font-semibold text-ikincil">{baslik}</figcaption>
      <div className="kagit flex min-h-[260px] flex-col gap-3 rounded-lg border border-[#e2e2e2] bg-white px-5 py-[22px] text-[#242424]">
        <p className="text-base font-bold">Doğal Sayılar</p>
        <div className="text-[13px] leading-[1.7]">{satirlar.map((s) => <p key={s}>{s}</p>)}</div>
      </div>
    </figure>
  );
}
