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
    <main className="mx-auto max-w-md px-4 py-10">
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
        <Dugme type="submit" disabled={gidiyor} className="w-full">{gidiyor ? "Bekleyin…" : yeni ? "Kayıt ol" : "Giriş yap"}</Dugme>
      </form>
      <p className="mt-6">
        {yeni ? "Hesabınız var mı?" : "Hesabınız yok mu?"}{" "}
        <button type="button" onClick={() => { setYeni(!yeni); setHata(null); }} className="cursor-pointer font-bold text-birincil underline underline-offset-4">
          {yeni ? "Giriş yapın" : "Kayıt olun"}
        </button>
      </p>
    </main>
  );
}
