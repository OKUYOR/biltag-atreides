"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { gecici } from "@/api/hata";
import { apiAl, type Api } from "@/api/istemci";
import type { KagitSonucu, Ogrenci, UyarlanmisKagit, UyarlanmisSoru } from "@/api/tipler";
import { Iskelet } from "@/arayuz/Iskelet";
import { Adimlar, Dugme, Hata, KayittanNotu, SayiliMetin, dugmeSinifi, hataMetni } from "@/arayuz/parcalar";
import { HAP, useHap } from "@/arayuz/hap";
import { useVeri } from "@/arayuz/useVeri";
import { metinYolu, yazdirYolu } from "@/arayuz/yollar";
import { SoruKarsilastirma } from "./SoruKarsilastirma";

const SORGU_ARALIGI_MS = 2000;

export function Karsilastir({ kagitId }: { kagitId: string }) {
  const { veri, hata, yenile } = useVeri((api) => Promise.all([api.kagit(kagitId), api.ogrenciler()]), kagitId);
  const suruyor = veri?.[0].kagit.durum === "uyarlaniyor";

  useEffect(() => {
    if (!suruyor || hata) return;
    const zaman = setTimeout(() => void yenile(), SORGU_ARALIGI_MS);
    return () => clearTimeout(zaman);
  }, [suruyor, hata, yenile, veri]);

  return (
    <main className="mx-auto max-w-7xl px-4 pt-6">
      <Adimlar simdiki={3} />
      {hata && <Hata mesaj={hata} yeniden={() => void yenile()} />}
      {!veri && !hata && <Iskelet yazi="Kâğıt yükleniyor…" kutu="h-24" />}
      {veri && (
        <>
          <h1 className="mt-6 text-3xl font-bold wrap-anywhere">{veri[0].kagit.baslik}</h1>
          <KayittanNotu saglayici={veri[0].uretim.saglayici} />
          {suruyor && <Ilerleme {...(veri[0].ilerleme ?? { tamamlanan: 0, toplam: 0 })} />}
          {suruyor && veri[0].uyarlanmis_kagitlar.length === 0 && <Iskelet yazi="Yeni hâli hazırlanıyor" adet={veri[0].sorular.length} kutu="h-24" />}
          {veri[0].uyarlanmis_kagitlar.length > 0 && <Kagitlar sonuc={veri[0]} ogrenciler={veri[1].ogrenciler} yenile={yenile} />}
          {veri[0].uyarlanmis_kagitlar.length === 0 && !suruyor && (
            <div className="mt-6">
              <p>Bu kâğıt henüz uyarlanmadı.</p>
              <Link href={metinYolu(kagitId)} className={`${dugmeSinifi()} mt-4 inline-block`}>Okunan metne git</Link>
            </div>
          )}
        </>
      )}
    </main>
  );
}

function Ilerleme({ tamamlanan, toplam }: { tamamlanan: number; toplam: number }) {
  return (
    <div className="mt-4">
      <p role="status">Sorular uyarlanıyor: {tamamlanan} / {toplam}</p>
      <progress value={tamamlanan} max={toplam || 1} aria-label="Uyarlama ilerlemesi" className="mt-1 h-3 w-full max-w-md accent-birincil" />
    </div>
  );
}

const DURUM = {
  onaya_hazir: ["?", "onayınızı bekliyor"],
  durduruldu: ["✗", "durduruldu"],
  onaylandi: ["✓", "onaylandı"],
} as const;

function Kagitlar({ sonuc, ogrenciler, yenile }: { sonuc: KagitSonucu; ogrenciler: Ogrenci[]; yenile: () => Promise<void> }) {
  const kagitlar = sonuc.uyarlanmis_kagitlar;
  const [seciliId, setSeciliId] = useState(kagitlar[0]!.id);
  const secili = kagitlar.find((u) => u.id === seciliId) ?? kagitlar[0]!;
  const [sekmeler, hap] = useHap<HTMLDivElement>("[aria-selected=true]", secili.id);
  const ad = (u: UyarlanmisKagit) => ogrenciler.find((o) => o.id === u.ogrenci_id)?.ad ?? "Öğrenci";
  // Geri alınabilecek önceki hâller, kâğıt başına; sekme değişince kaybolmaz.
  const [gecmis, setGecmis] = useState<Record<string, UyarlanmisSoru[]>>({});

  const okTusu = (o: KeyboardEvent) => {
    const yon = { ArrowRight: 1, ArrowLeft: -1 }[o.key];
    if (!yon) return;
    o.preventDefault();
    const yeni = (kagitlar.indexOf(secili) + yon + kagitlar.length) % kagitlar.length;
    setSeciliId(kagitlar[yeni]!.id);
    sekmeler.current?.querySelectorAll<HTMLButtonElement>("[role=tab]")[yeni]?.focus();
  };

  return (
    <>
      <div ref={sekmeler} role="tablist" aria-label="Öğrenciler" onKeyDown={okTusu} className="relative mt-6 flex flex-wrap gap-2 border-b-2 border-murekkep pb-2">
        <span aria-hidden className={HAP} style={hap} />
        {kagitlar.map((u) => {
          const [simge, yazi] = DURUM[u.durum];
          const acik = u === secili;
          return (
            <button
              key={u.id}
              type="button"
              role="tab"
              id={`sekme-${u.id}`}
              aria-selected={acik}
              aria-controls="ogrenci-kagidi"
              tabIndex={acik ? 0 : -1}
              onClick={() => setSeciliId(u.id)}
              className={`relative max-w-full cursor-pointer rounded-md px-4 py-2 text-left ${acik ? "" : "hover:underline"}`}
            >
              <span className="block font-bold wrap-anywhere">{u.isaret} {u.isaret_no}: {ad(u)}</span>
              <span className={`block text-base ${u.durum === "durduruldu" ? "text-kirmizi" : ""}`}>{simge} {yazi}</span>
            </button>
          );
        })}
      </div>
      <div role="tabpanel" id="ogrenci-kagidi" aria-labelledby={`sekme-${secili.id}`} key={secili.id}>
        <OgrenciKagidi
          sonuc={sonuc}
          uk={secili}
          yenile={yenile}
          gecmis={gecmis[secili.id] ?? []}
          gecmisiYaz={(yeni) => setGecmis((eski) => ({ ...eski, [secili.id]: yeni(eski[secili.id] ?? []) }))}
        />
      </div>
    </>
  );
}

const KISAYOLLAR = [["↑ ↓", "Önceki veya sonraki soru"], ["Enter", "Seçili soruyu düzelt"], ["Ctrl + Z", "Son değişikliği geri al"], ["?", "Bu listeyi aç veya kapat"]] as const;

function OgrenciKagidi({ sonuc, uk, yenile, gecmis, gecmisiYaz }: {
  sonuc: KagitSonucu;
  uk: UyarlanmisKagit;
  yenile: () => Promise<void>;
  gecmis: UyarlanmisSoru[];
  gecmisiYaz: (yeni: (eski: UyarlanmisSoru[]) => UyarlanmisSoru[]) => void;
}) {
  const [yardim, setYardim] = useState(false);
  const [hata, setHata] = useState<{ mesaj: string; yeniden?: () => void } | null>(null);
  const [mesgul, setMesgul] = useState(false);
  const durdurulan = uk.sorular.filter((s) => s.durum === "durduruldu").length;

  /**
   * İşlemi yapar, sonra kâğıdın son durumunu sunucudan alır. Başarılıysa true döner.
   * `yeniden`: geçici hatada "Yeniden dene" ne yapsın; verilmezse aynı işlem.
   */
  const yap = async (is: (api: Api) => Promise<unknown>, yeniden?: () => void): Promise<boolean> => {
    setHata(null);
    setMesgul(true);
    try {
      await is(await apiAl());
      await yenile();
      return true;
    } catch (h) {
      setHata({ mesaj: hataMetni(h), yeniden: gecici(h) ? (yeniden ?? (() => void yap(is))) : undefined });
      return false;
    } finally {
      setMesgul(false);
    }
  };

  // Durdurulmuş metin geçmişe girmez: geri almak onu yeniden denetime sokup geçirmenin yolu olmasın.
  const degisti = (onceki: UyarlanmisSoru) => {
    if (onceki.durum !== "durduruldu") gecmisiYaz((eski) => [...eski, onceki]);
  };
  const geriAlinabilir = uk.durum !== "onaylandi" && gecmis.length > 0 && !mesgul;
  const geriAl = async () => {
    const onceki = gecmis.at(-1);
    if (!geriAlinabilir || !onceki) return;
    // Sunucu metni yeniden denetler; arayüz sonuca karar vermez.
    const oldu = await yap((api) => (onceki.asli_kullanildi ? api.soruAsliKullan(onceki.id) : api.soruDuzelt(onceki.id, { cumleler: onceki.cumleler })));
    if (oldu) gecmisiYaz((eski) => eski.slice(0, -1));
  };

  const tus = (o: KeyboardEvent<HTMLElement>) => {
    const hedef = o.target as HTMLElement;
    if (hedef.matches("textarea, input, select")) return;
    if ((o.ctrlKey || o.metaKey) && o.key.toLowerCase() === "z") {
      o.preventDefault();
      return void geriAl();
    }
    const soru = hedef.closest<HTMLElement>("[data-soru]");
    if (!soru) return;
    if (o.key === "ArrowDown" || o.key === "ArrowUp") {
      o.preventDefault();
      const yanindaki = o.key === "ArrowDown" ? soru.nextElementSibling : soru.previousElementSibling;
      (yanindaki as HTMLElement | null)?.focus();
    } else if (o.key === "?") setYardim((acik) => !acik);
    // Düğme odaktayken Enter o düğmeyi çalıştırır.
    else if (o.key === "Enter" && hedef === soru) {
      o.preventDefault();
      soru.querySelector<HTMLElement>("[data-duzelt]")?.click();
    }
  };

  return (
    <div onKeyDown={tus}>
      <p className="mt-4 text-base text-ikincil">Klavye: soru listesinde ↑ ↓ soru değiştirir, Enter düzeltir, ? kısayolları açar.</p>
      {yardim && (
        <dl aria-label="Kısayollar" className="mt-2 max-w-md rounded-lg border border-cizgi bg-yuzey p-4 text-base">
          {KISAYOLLAR.map(([tuslar, is]) => (
            <div key={tuslar} className="flex gap-4">
              <dt className="w-24 shrink-0 font-bold">{tuslar}</dt>
              <dd>{is}</dd>
            </div>
          ))}
        </dl>
      )}
      <div aria-hidden className="hidden gap-8 pt-4 text-base text-ikincil lg:grid lg:grid-cols-2">
        <p>Asıl soru</p>
        <p>Yeni hâli</p>
      </div>
      <ol className="divide-y divide-cizgi">
        {sonuc.sorular.map((asil) => {
          const yeni = uk.sorular.find((s) => s.soru_id === asil.id);
          return (
            <li key={asil.id} data-soru tabIndex={0} className="rounded-md py-6">
              {yeni ? <SoruKarsilastirma asil={asil} yeni={yeni} mesgul={mesgul} yap={yap} vazgec={() => setHata(null)} degisti={degisti} /> : (
                <div className="grid gap-x-8 gap-y-2 lg:grid-cols-2">
                  <p className="text-xl"><strong>{asil.etiket}</strong> <SayiliMetin metin={asil.asil_metin} /></p>
                  <p className="text-ikincil">Değişmeyecek, kâğıtta özgün hâliyle kalacak.</p>
                </div>
              )}
            </li>
          );
        })}
      </ol>

      <div className="sticky bottom-0 -mx-4 border-t-2 border-murekkep bg-zemin px-4 py-4">
        {hata && <Hata {...hata} />}
        <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-3">
          <p id="onay-aciklama" className="min-w-0 grow basis-64">
            {uk.durum === "onaylandi" && <><strong>✓ Onaylandı.</strong> Bir soruyu değiştirirseniz onay düşer.</>}
            {uk.durum === "onaya_hazir" && "Denetimden geçti, son karar sizin."}
            {uk.durum === "durduruldu" && <><strong className="text-kirmizi">✗ Durdurulan {durdurulan} soru var.</strong> Düzeltin, yeniden üretin veya asıl soruyu kullanın.</>}
          </p>
          {geriAlinabilir && <Dugme tur="yan" onClick={() => void geriAl()}>Geri al</Dugme>}
          {uk.durum === "onaylandi"
            ? <Link href={yazdirYolu(sonuc.kagit.id)} className={dugmeSinifi()}>Yazdırmaya geç</Link>
            : (
              <Dugme onClick={() => void yap((api) => api.onayla(uk.id))} disabled={uk.durum !== "onaya_hazir" || durdurulan > 0 || mesgul} aria-describedby="onay-aciklama">
                Bu kâğıdı onayla
              </Dugme>
            )}
        </div>
      </div>
    </div>
  );
}
