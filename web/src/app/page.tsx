"use client";

import { useCallback, useEffect, useState } from "react";
import { apiAl, type Api } from "@/api/istemci";
import type { KagitOzeti, KagitSonucu, Ogrenci } from "@/api/tipler";

const hataMetni = (h: unknown) => (h instanceof Error ? h.message : "Beklenmeyen bir hata oldu. Yeniden deneyin.");

type Liste = { durum: "yukleniyor" } | { durum: "hata"; mesaj: string } | { durum: "hazir"; kagitlar: KagitOzeti[]; ogrenciler: Ogrenci[] };

export default function AnaSayfa() {
  const [liste, setListe] = useState<Liste>({ durum: "yukleniyor" });
  const [secili, setSecili] = useState<string | null>(null);

  const yukle = useCallback(async () => {
    setListe({ durum: "yukleniyor" });
    try {
      const api = await apiAl();
      const [{ kagitlar }, { ogrenciler }] = await Promise.all([api.kagitlar(), api.ogrenciler()]);
      setListe({ durum: "hazir", kagitlar, ogrenciler });
    } catch (h) {
      setListe({ durum: "hata", mesaj: hataMetni(h) });
    }
  }, []);
  useEffect(() => void yukle(), [yukle]);

  return (
    <main className="mx-auto max-w-3xl px-4 py-10">
      <h1 className="text-3xl font-bold">BEP-Köprü</h1>
      <p className="mt-2 text-neutral-700">Kâğıdınız olduğu gibi kalır, yalnızca soru metinleri değişir.</p>

      {liste.durum === "yukleniyor" && <p role="status" className="mt-8">Kâğıtlar yükleniyor…</p>}
      {liste.durum === "hata" && <Hata mesaj={liste.mesaj} yeniden={yukle} />}
      {liste.durum === "hazir" && liste.kagitlar.length === 0 && <p className="mt-8">Henüz kâğıt yok.</p>}
      {liste.durum === "hazir" && (
        <ul className="mt-8 divide-y divide-neutral-300 border-y border-neutral-300">
          {liste.kagitlar.map((k) => (
            <li key={k.id} className="py-4">
              <button
                type="button"
                aria-expanded={secili === k.id}
                onClick={() => setSecili(secili === k.id ? null : k.id)}
                className="flex w-full flex-wrap items-baseline justify-between gap-x-4 text-left focus-visible:outline-3 focus-visible:outline-offset-4 focus-visible:outline-blue-700"
              >
                <span className="font-bold underline underline-offset-4">{k.baslik}</span>
                <span className="text-base text-neutral-700">{k.sinif}. sınıf, {k.soru_sayisi} soru</span>
              </button>
              {secili === k.id && <OgrenciKagitlari kagitId={k.id} ogrenciler={liste.ogrenciler} />}
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}

function OgrenciKagitlari({ kagitId, ogrenciler }: { kagitId: string; ogrenciler: Ogrenci[] }) {
  const [sonuc, setSonuc] = useState<{ api: Api; kagit: KagitSonucu } | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [uretilen, setUretilen] = useState<string | null>(null);

  const yukle = useCallback(async () => {
    setHata(null);
    try {
      const api = await apiAl();
      setSonuc({ api, kagit: await api.kagit(kagitId) });
    } catch (h) {
      setHata(hataMetni(h));
    }
  }, [kagitId]);
  useEffect(() => void yukle(), [yukle]);

  if (!sonuc) return hata ? <Hata mesaj={hata} yeniden={yukle} /> : <p role="status" className="mt-4">Yükleniyor…</p>;
  const { api, kagit } = sonuc;
  if (!kagit.sayfalar)
    return <p className="mt-4">Bu kâğıdın özgün sayfaları yok (Word dosyası veya süresi dolmuş kâğıt), PDF üretilemez.</p>;

  const indir = async (id: string) => {
    setHata(null);
    setUretilen(id);
    try {
      // react-pdf yalnızca gerektiğinde ve yalnızca tarayıcıda yüklenir.
      const { kagitPdfUret, dosyaIndir } = await import("@/kagit/indir");
      const { blob, ad } = await kagitPdfUret(api, kagitId, id);
      dosyaIndir(blob, ad);
    } catch (h) {
      setHata(hataMetni(h));
    } finally {
      setUretilen(null);
    }
  };

  return (
    <div className="mt-4">
      <ul className="space-y-3">
        {kagit.uyarlanmis_kagitlar.map((u) => (
          <li key={u.id} className="flex flex-wrap items-center justify-between gap-3">
            <span>
              {u.isaret} {u.isaret_no}: {ogrenciler.find((o) => o.id === u.ogrenci_id)?.ad ?? "Öğrenci"}
            </span>
            <button
              type="button"
              disabled={uretilen !== null}
              onClick={() => void indir(u.id)}
              className="rounded bg-blue-800 px-4 py-2 font-bold text-white hover:bg-blue-900 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-blue-700 disabled:bg-neutral-600"
            >
              {uretilen === u.id ? "Hazırlanıyor…" : "PDF indir"}
            </button>
          </li>
        ))}
      </ul>
      {hata && <p role="alert" className="mt-4 font-bold text-red-800">Hata: {hata}</p>}
    </div>
  );
}

function Hata({ mesaj, yeniden }: { mesaj: string; yeniden: () => void }) {
  return (
    <div role="alert" className="mt-6">
      <p className="font-bold text-red-800">Hata: {mesaj}</p>
      <button type="button" onClick={yeniden} className="mt-2 rounded border-2 border-neutral-900 px-4 py-2 font-bold">
        Yeniden dene
      </button>
    </div>
  );
}
