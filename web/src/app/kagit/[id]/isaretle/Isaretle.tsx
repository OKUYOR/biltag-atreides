"use client";

import Link from "next/link";
import { useState, type ReactNode } from "react";
import { ApiHatasi, gecici } from "@/api/hata";
import { apiAl, type Api } from "@/api/istemci";
import type { KagitSonucu, KararYaniti, Ogrenci, OneriYaniti, Sonuc, UyarlanmisKagit } from "@/api/tipler";
import { AltCubuk, EkranBasligi, GeriBaglantisi } from "@/arayuz/Ekran";
import { Segment } from "@/arayuz/Segment";
import { Simge } from "@/arayuz/Simge";
import { ALAN, Dugme, Hata, SayiliMetin, Yukleniyor, dugmeSinifi, hataMetni, soruAdi } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { ogrenciYolu, yazdirYolu } from "@/arayuz/yollar";

const SECENEKLER: [Sonuc, string][] = [["dogru", "Doğru"], ["yanlis", "Yanlış"], ["bos", "Boş"]];
const BASLIK = "Nasıl geçti?";
const ACIKLAMA = "Elinizdeki kâğıda bakıp işaretleyin.";
/** "10'dan 8'e" ekleri. */
const DAN = { 4: "4'ten", 6: "6'dan", 8: "8'den", 10: "10'dan", 12: "12'den" } as const;
const YA = { 4: "4'e", 6: "6'ya", 8: "8'e", 10: "10'a", 12: "12'ye" } as const;

export function Isaretle({ kagitId }: { kagitId: string }) {
  const { veri, hata, yenile } = useVeri((api) => Promise.all([api.kagit(kagitId), api.ogrenciler()]), kagitId);
  return (
    <main className="flex flex-1 flex-col">
      {veri ? <Secim sonuc={veri[0]} ogrenciler={veri[1].ogrenciler} hata={hata && <Hata mesaj={hata} yeniden={() => void yenile()} />} /> : (
        <>
          <EkranBasligi baslik={BASLIK} aciklama={ACIKLAMA} />
          <div className="kap">{hata ? <Hata mesaj={hata} yeniden={() => void yenile()} /> : <Yukleniyor>Kâğıt yükleniyor…</Yukleniyor>}</div>
        </>
      )}
    </main>
  );
}

/** Yalnızca onaylı kâğıtlar işaretlenir; basılıp çözülenler onlardır. */
function Secim({ sonuc, ogrenciler, hata }: { sonuc: KagitSonucu; ogrenciler: Ogrenci[]; hata: ReactNode }) {
  const hepsi = sonuc.uyarlanmis_kagitlar;
  const onayli = hepsi.filter((u) => u.durum === "onaylandi");
  const [secili, setSecili] = useState(onayli[0]?.id ?? "");
  const uk = onayli.find((u) => u.id === secili);
  const ad = (u: UyarlanmisKagit) => ogrenciler.find((o) => o.id === u.ogrenci_id)?.ad ?? "Öğrenci";
  const geri = <GeriBaglantisi href={yazdirYolu(sonuc.kagit.id)} />;

  if (!uk)
    return (
      <>
        <EkranBasligi ust={sonuc.kagit.baslik} baslik={BASLIK} aciklama={ACIKLAMA} />
        <div className="kap">
          {hata}
          <p>Bu kâğıtta onaylanmış bir uyarlama yok. Önce karşılaştırma ekranında onaylayın.</p>
        </div>
        <AltCubuk sol={geri} />
      </>
    );
  const secici = (
    <label className="block max-w-sm text-[13px] text-ikincil">
      Kimin kâğıdı?
      <span className="relative block">
        <select value={uk.id} onChange={(o) => setSecili(o.target.value)} className={`${ALAN} appearance-none pr-9`}>
          {hepsi.map((u) => (
            <option key={u.id} value={u.id} disabled={u.durum !== "onaylandi"}>
              {u.isaret} {u.isaret_no}: {ad(u)}{u.durum !== "onaylandi" && " (onaylanmadı)"}
            </option>
          ))}
        </select>
        <Simge ad="asagi" className="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2" />
      </span>
    </label>
  );
  return <Isaretler key={uk.id} sonuc={sonuc} uk={uk} ogrenciAdi={ad(uk)} geri={geri} secici={<>{hata}{secici}</>} />;
}

function Isaretler({ sonuc, uk, ogrenciAdi, geri, secici }: {
  sonuc: KagitSonucu;
  uk: UyarlanmisKagit;
  ogrenciAdi: string;
  geri: ReactNode;
  secici: ReactNode;
}) {
  const [isaretler, setIsaretler] = useState<Record<string, Sonuc>>({});
  const [oneri, setOneri] = useState<OneriYaniti | null>(null);
  const [karar, setKarar] = useState<KararYaniti | null>(null);
  const [hata, setHata] = useState<{ mesaj: string; yeniden?: () => void } | null>(null);
  const [mesgul, setMesgul] = useState(false);

  // Uyarlanmamış (değiştirilmeyen) sorular listelenmez: sunucu yalnızca bu kümeyi kabul eder.
  const sorular = sonuc.sorular.flatMap((asil) => {
    const yeni = uk.sorular.find((s) => s.soru_id === asil.id);
    return yeni ? [{ asil, cumleler: yeni.cumleler }] : [];
  });
  const eksik = sorular.filter(({ asil }) => !isaretler[asil.id]).length;

  const yap = async (is: (api: Api) => Promise<void>) => {
    setHata(null);
    setMesgul(true);
    try {
      await is(await apiAl());
    } catch (h) {
      // İşaretler sunucuda yoksa (sayfa eskimiş) öneri yeniden alınmalıdır.
      if (h instanceof ApiHatasi && h.kod === "ISARET_YOK") setOneri(null);
      setHata({ mesaj: hataMetni(h), yeniden: gecici(h) ? () => void yap(is) : undefined });
    } finally {
      setMesgul(false);
    }
  };
  const oneriAl = () => yap(async (api) => {
    setOneri(await api.oneriAl(uk.id, {
      isaretler: sorular.map(({ asil }) => ({ soru_id: asil.id, sonuc: isaretler[asil.id]! })),
    }));
  });
  const kararVer = (kabul: boolean) => yap(async (api) => setKarar(await api.oneriKarari(uk.id, kabul)));

  const say = (sonuc: Sonuc) => sorular.filter(({ asil }) => isaretler[asil.id] === sonuc).length;

  return (
    <>
      <EkranBasligi
        ust={`${sonuc.kagit.baslik} · ${ogrenciAdi}`}
        baslik={BASLIK}
        aciklama={ACIKLAMA}
        durum={`${sorular.length - eksik} / ${sorular.length} işaretlendi`}
      />
      <div className="kap grid items-start gap-6 pb-8 lg:grid-cols-[minmax(0,1fr)_384px]">
        <div className="flex min-w-0 flex-col gap-4">
          {secici}
          <ol className="sirali flex flex-col gap-4">
            {sorular.map(({ asil, cumleler }) => (
              <li key={asil.id} className="kart px-[22px] py-[19px]">
                <Segment
                  soru={soruAdi(asil)}
                  gizliSoru
                  deger={isaretler[asil.id]}
                  secenekler={SECENEKLER}
                  kapali={mesgul || karar !== null}
                  sec={(deger) => {
                    setIsaretler({ ...isaretler, [asil.id]: deger });
                    // İşaret değişince eski öneri geçersizdir.
                    setOneri(null);
                    setHata(null);
                  }}
                >
                  <div className="mb-3 flex gap-3">
                    <span aria-hidden className="grid size-8 shrink-0 place-items-center rounded-lg bg-birincil-zemin text-[13px] font-bold">{asil.sira}</span>
                    <ul className="min-w-0 pt-1 text-base font-medium">
                      {cumleler.map((c, i) => <li key={i}><SayiliMetin metin={c} /></li>)}
                    </ul>
                  </div>
                </Segment>
              </li>
            ))}
          </ol>
        </div>

        <aside aria-label="Özet" className="flex min-w-0 flex-col gap-4 lg:sticky lg:top-4">
          <div className="kart p-[22px]">
            <h2 className="mb-3 text-[15px] font-semibold">Özet</h2>
            <dl className="grid grid-cols-3 gap-2">
              {SECENEKLER.map(([deger, ad]) => (
                <div key={deger} className="flex flex-col-reverse items-center rounded-[9px] bg-zemin py-2.5">
                  <dt className="text-xs text-ikincil">{ad}</dt>
                  <dd className="text-2xl font-bold">{say(deger)}</dd>
                </div>
              ))}
            </dl>
          </div>
          {hata && <Hata {...hata} />}

          {oneri && !karar && (
            <section aria-label="Öneri" role="status" className="kart flex flex-col gap-2 p-[22px]">
              <p className="text-xs font-semibold">Öneri</p>
              {oneri.oneri ? (
                <>
                  <h2 className="text-lg font-semibold">Cümle sınırı {DAN[oneri.oneri.simdiki]} {YA[oneri.oneri.onerilen]} insin</h2>
                  <p className="text-[13px] text-ikincil">{oneri.oneri.gerekce}</p>
                  <p className="text-[13px] text-ikincil">
                    Kabul ederseniz bir cümle en fazla {oneri.oneri.onerilen} kelime olur. Kabul etmeden hiçbir ayar değişmez.
                  </p>
                </>
              ) : <p>{oneri.mesaj}</p>}
              <p className="text-xs text-ikincil">İşaretler karardan sonra silinir, geçmiş tutulmaz.</p>
            </section>
          )}

          {karar && (
            <section aria-label="Karar" role="status" className="kart p-[22px]">
              {karar.durum === "kabul_edildi" ? (
                <p>
                  <span className="text-yesil">✓</span> Ayar değişti: bir cümle en fazla <strong>{karar.ayarlar.max_kelime}</strong> kelime.
                  Bundan sonra uyarlanan kâğıtlarda kullanılır.
                </p>
              ) : (
                <p><span className="text-yesil">✓</span> Ayar değişmedi.</p>
              )}
              <p className="mt-1">İşaretler silindi.</p>
              <Link href={ogrenciYolu(uk.ogrenci_id)} className={`${dugmeSinifi("yan", "kucuk")} mt-3`}>Öğrencinin ayarlarına bak</Link>
            </section>
          )}
          {!oneri && !karar && <p className="text-xs text-ikincil">Kâğıdın fotoğrafı istenmez. İşaretler karardan sonra silinir, geçmiş tutulmaz.</p>}
        </aside>
      </div>

      <AltCubuk
        sol={oneri?.oneri && !karar
          ? <Dugme tur="yan" simge="geri" onClick={() => void kararVer(false)} disabled={mesgul}>Reddet</Dugme>
          : geri}
        simge={karar ? undefined : "belge"}
        durum={karar ? undefined : eksik > 0 ? `İşaretlenmemiş ${eksik} soru var.` : "Karar sizin"}
      >
        {!oneri && !karar && <Dugme onClick={() => void oneriAl()} disabled={eksik > 0} mesgul={mesgul && "Bakılıyor…"}>Öneri al</Dugme>}
        {oneri && !karar && (oneri.oneri
          ? <Dugme onClick={() => void kararVer(true)} disabled={mesgul}>Kabul et</Dugme>
          : <Dugme onClick={() => void kararVer(false)} disabled={mesgul}>Tamam, işaretleri sil</Dugme>)}
      </AltCubuk>
    </>
  );
}
