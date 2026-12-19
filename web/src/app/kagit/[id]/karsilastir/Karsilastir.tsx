"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { gecici } from "@/api/hata";
import { apiAl, type Api } from "@/api/istemci";
import type { KagitSonucu, Ogrenci, Soru, UyarlanmisKagit, UyarlanmisSoru } from "@/api/tipler";
import { AltCubuk, EkranBasligi, GeriBaglantisi } from "@/arayuz/Ekran";
import { Iskelet } from "@/arayuz/Iskelet";
import { Simge } from "@/arayuz/Simge";
import { Dugme, Hata, KayittanNotu, SayiliMetin, dugmeSinifi, hataMetni, soruAdi } from "@/arayuz/parcalar";
import { HAP_SEGMENT, useHap } from "@/arayuz/hap";
import { useVeri } from "@/arayuz/useVeri";
import { metinYolu, yazdirYolu } from "@/arayuz/yollar";
import { SoruKarsilastirma } from "./SoruKarsilastirma";

const SORGU_ARALIGI_MS = 2000;
const ACIKLAMA = "Uyarlanan soruları asıllarıyla karşılaştırın ve denetim sonucunu inceleyin.";

export function Karsilastir({ kagitId }: { kagitId: string }) {
  const { veri, hata, yenile } = useVeri((api) => Promise.all([api.kagit(kagitId), api.ogrenciler()]), kagitId);
  const suruyor = veri?.[0].kagit.durum === "uyarlaniyor";

  useEffect(() => {
    if (!suruyor || hata) return;
    const zaman = setTimeout(() => void yenile(), SORGU_ARALIGI_MS);
    return () => clearTimeout(zaman);
  }, [suruyor, hata, yenile, veri]);

  const sonuc = veri?.[0];
  const kagitlar = sonuc?.uyarlanmis_kagitlar ?? [];
  const onayli = kagitlar.length > 0 && kagitlar.every((u) => u.durum === "onaylandi");
  return (
    <main className="flex flex-1 flex-col">
      <EkranBasligi
        ust="Adım 3 / 4"
        ek={sonuc && `${sonuc.kagit.baslik} · ${sonuc.kagit.sinif}. sınıf`}
        baslik="Karşılaştır ve onayla"
        aciklama={ACIKLAMA}
        durum={kagitlar.length > 0 && (onayli ? "Onaylandı" : kagitlar.some((u) => u.durum === "durduruldu") ? "Çözüm bekliyor" : "Onay bekliyor")}
      />
      {(hata || !sonuc || suruyor || kagitlar.length === 0) && (
        <div className="kap pb-6">
          {hata && <Hata mesaj={hata} yeniden={() => void yenile()} />}
          {!sonuc && !hata && <Iskelet yazi="Kâğıt yükleniyor…" kutu="h-48" />}
          {sonuc && suruyor && <Ilerleme {...(sonuc.ilerleme ?? { tamamlanan: 0, toplam: 0 })} />}
          {sonuc && suruyor && kagitlar.length === 0 && <Iskelet yazi="Yeni hâli hazırlanıyor" adet={sonuc.sorular.length} kutu="h-48" />}
          {sonuc && kagitlar.length === 0 && !suruyor && (
            <div>
              <p>Bu kâğıt henüz uyarlanmadı.</p>
              <Link href={metinYolu(kagitId)} className={`${dugmeSinifi()} mt-4`}>Okunan metne git</Link>
            </div>
          )}
        </div>
      )}
      {sonuc && kagitlar.length > 0 && <Kagitlar sonuc={sonuc} ogrenciler={veri![1].ogrenciler} yenile={yenile} />}
    </main>
  );
}

function Ilerleme({ tamamlanan, toplam }: { tamamlanan: number; toplam: number }) {
  return (
    <div className="kart mb-3.5 px-5 py-4">
      <p role="status" className="font-semibold">Sorular uyarlanıyor: {tamamlanan} / {toplam}</p>
      <progress value={tamamlanan} max={toplam || 1} aria-label="Uyarlama ilerlemesi" className="mt-1 h-3 w-full max-w-md accent-birincil" />
    </div>
  );
}

const DURUM = {
  onaya_hazir: "onayınızı bekliyor",
  durduruldu: "durduruldu",
  onaylandi: "✓ onaylandı",
} as const;

/** "2 soru · 1'i çözüm bekliyor" sayısının eki. */
const ek = (n: number) => `${n}'${["ı", "i", "si", "ü", "ü", "i", "sı", "si", "i", "u"][n % 10]}`;

function Kagitlar({ sonuc, ogrenciler, yenile }: { sonuc: KagitSonucu; ogrenciler: Ogrenci[]; yenile: () => Promise<void> }) {
  const kagitlar = sonuc.uyarlanmis_kagitlar;
  const [seciliId, setSeciliId] = useState(kagitlar[0]!.id);
  const secili = kagitlar.find((u) => u.id === seciliId) ?? kagitlar[0]!;
  const [sekmeler, hap] = useHap<HTMLDivElement>("[aria-selected=true]", secili.id);
  const ad = (u: UyarlanmisKagit) => ogrenciler.find((o) => o.id === u.ogrenci_id)?.ad ?? "Öğrenci";
  const durdurulan = secili.sorular.filter((s) => s.durum === "durduruldu").length;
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
      <div className="kap flex flex-wrap items-center justify-between gap-x-6 gap-y-2 pb-3.5">
        <div ref={sekmeler} role="tablist" aria-label="Öğrenciler" onKeyDown={okTusu} className="relative flex max-w-full flex-wrap gap-[3px] rounded-[11px] bg-bar p-1">
          <span aria-hidden className={HAP_SEGMENT} style={hap} />
          {kagitlar.map((u) => {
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
                className={`relative flex min-h-9 max-w-full cursor-pointer items-center gap-[7px] rounded-[9px] border px-4 text-left text-[13px] ${acik ? "border-cizgi font-semibold" : "border-transparent font-medium text-ikincil"}`}
              >
                <Simge ad={acik ? "tik-sekme" : "kisi"} />
                <span className="min-w-0 wrap-anywhere">{ad(u)}</span>
                <span className="sr-only">, {DURUM[u.durum]}</span>
                {u.durum === "onaylandi" && <span aria-hidden className="text-[11px] font-normal">onaylı</span>}
                {u.durum === "durduruldu" && <Simge ad="durdu" />}
              </button>
            );
          })}
        </div>
        <p className="text-[13px] font-medium text-ikincil">
          {sonuc.sorular.length} soru{durdurulan > 0 ? ` · ${ek(durdurulan)} çözüm bekliyor` : ""}
        </p>
      </div>
      <div className="kap pb-3 empty:hidden"><KayittanNotu saglayici={sonuc.uretim.saglayici} /></div>
      <div role="tabpanel" id="ogrenci-kagidi" aria-labelledby={`sekme-${secili.id}`} key={secili.id} className="flex flex-1 flex-col">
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
const IPUCLARI = [["↑↓", "Soru değiştir"], ["Enter", "Düzelt"], ["Ctrl+Z", "Geri al"]] as const;
const TUS = "rounded border border-cizgi bg-zemin px-1.5 py-0.5 text-[11px] font-bold text-murekkep";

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
  // Bildirimde yazan: son değişen soru ve şimdiki metni.
  const sonAsil = sonuc.sorular.find((s) => s.id === gecmis.at(-1)?.soru_id);
  const sonYeni = uk.sorular.find((s) => s.soru_id === sonAsil?.id);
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
    if (o.key === "?") return setYardim((acik) => !acik);
    const soru = hedef.closest<HTMLElement>("[data-soru]");
    if (!soru) return;
    if (o.key === "ArrowDown" || o.key === "ArrowUp") {
      o.preventDefault();
      const yanindaki = o.key === "ArrowDown" ? soru.nextElementSibling : soru.previousElementSibling;
      (yanindaki as HTMLElement | null)?.focus();
    }
    // Düğme odaktayken Enter o düğmeyi çalıştırır.
    else if (o.key === "Enter" && hedef === soru) {
      o.preventDefault();
      soru.querySelector<HTMLElement>("[data-duzelt]")?.click();
    }
  };

  return (
    <div onKeyDown={tus} className="flex flex-1 flex-col">
      <ol className="sirali kap flex flex-col gap-3 pb-8">
        {sonuc.sorular.map((asil) => {
          const yeni = uk.sorular.find((s) => s.soru_id === asil.id);
          return (
            <li key={asil.id} data-soru tabIndex={0} className="kart scroll-mb-40 focus-within:border-birincil focus-within:ring-1 focus-within:ring-birincil">
              {yeni
                ? <SoruKarsilastirma asil={asil} yeni={yeni} mesgul={mesgul} yap={yap} vazgec={() => setHata(null)} degisti={degisti} />
                : <Korunan asil={asil} />}
            </li>
          );
        })}
      </ol>

      <AltCubuk
        sol={<GeriBaglantisi href={metinYolu(sonuc.kagit.id)} />}
        ortaSinifi="max-md:hidden"
        ust={<>
          {geriAlinabilir && sonAsil && (
            // Figma "Geri al bildirimi".
            <div className="flex max-w-full flex-wrap items-center justify-center gap-x-5 gap-y-2 rounded-xl bg-murekkep py-3 pr-3 pl-5 text-yuzey">
              <p className="text-sm font-medium">{soruAdi(sonAsil)} {sonYeni?.asli_kullanildi ? "için asıl metin kullanılacak." : "değiştirildi."}</p>
              <button type="button" onClick={() => void geriAl()} className="miknatis flex min-h-10 cursor-pointer items-center gap-2 rounded-lg bg-yuzey px-4 text-[13px] font-semibold text-murekkep">
                Geri al <span aria-hidden>Ctrl+Z</span>
              </button>
            </div>
          )}
          {yardim && (
            <dl aria-label="Kısayollar" className="kart w-full p-3 text-[13px]">
              {KISAYOLLAR.map(([tuslar, is]) => (
                <div key={tuslar} className="flex gap-4">
                  <dt className="w-24 shrink-0 font-semibold">{tuslar}</dt>
                  <dd>{is}</dd>
                </div>
              ))}
            </dl>
          )}
          {hata && <div className="w-full"><Hata {...hata} /></div>}
        </>}
        simge={uk.durum === "onaylandi" ? "tik" : "bilgi"}
        durum={
          <span id="onay-aciklama">
            {uk.durum === "onaylandi" && "Onaylandı. Bir soruyu değiştirirseniz onay düşer."}
            {uk.durum === "onaya_hazir" && "Denetimden geçti, son karar sizin."}
            {uk.durum === "durduruldu" && `${durdurulan} soru çözüm bekliyor`}
          </span>
        }
        orta={
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
            {IPUCLARI.map(([t, is]) => <span key={t} className="hidden items-center gap-1.5 xl:flex"><kbd className={TUS}>{t}</kbd>{is}</span>)}
            <button type="button" aria-expanded={yardim} onClick={() => setYardim(!yardim)} className="hidden min-h-8 cursor-pointer items-center gap-1.5 md:flex">
              <kbd className={TUS}>?</kbd>Tüm kısayollar
            </button>
          </div>
        }
      >
        {uk.durum === "onaylandi"
          ? <Link href={yazdirYolu(sonuc.kagit.id)} className={dugmeSinifi()}>Yazdırmaya geç</Link>
          : (
            <Dugme onClick={() => void yap((api) => api.onayla(uk.id))} disabled={uk.durum !== "onaya_hazir" || durdurulan > 0 || mesgul} aria-describedby="onay-aciklama" simge={uk.durum === "onaya_hazir" ? undefined : "kilit-onay"}>
              Kâğıdı onayla
            </Dugme>
          )}
      </AltCubuk>
    </div>
  );
}

/** Uyarlanmayan soru: kâğıtta olduğu gibi kalır. */
function Korunan({ asil }: { asil: Soru }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 px-[22px] py-4">
      <div className="flex min-w-0 items-center gap-3">
        <span aria-hidden className="grid size-8 shrink-0 place-items-center rounded-lg bg-zemin text-[13px] font-bold text-ikincil">{asil.sira}</span>
        <div className="min-w-0">
          <p className="text-[15px] font-semibold">{soruAdi(asil)}</p>
          <p className="text-[13px] text-ikincil wrap-anywhere"><SayiliMetin metin={asil.asil_metin} /></p>
        </div>
      </div>
      <p className="flex items-center gap-2 rounded-lg bg-zemin px-3 py-1.5 text-xs font-semibold text-ikincil">
        <Simge ad="kilit-korundu" />
        Asıl metin korundu
      </p>
    </div>
  );
}
