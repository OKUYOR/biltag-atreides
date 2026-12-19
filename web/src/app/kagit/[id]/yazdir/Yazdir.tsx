"use client";

import Link from "next/link";
import { useState } from "react";
import { ApiHatasi } from "@/api/hata";
import { apiAl } from "@/api/istemci";
import type { KagitSonucu, Kaynak, Ogrenci, Sayfa, UyarlanmisKagit } from "@/api/tipler";
import { KagitOnizleme } from "@/arayuz/KagitOnizleme";
import { Segment } from "@/arayuz/Segment";
import type { HazirKagit } from "@/kagit/hazirla";
import { OzgunSayfa } from "@/arayuz/OzgunSayfa";
import { dosyaIndir } from "@/arayuz/dosyaIndir";
import { Dugme, Hata, KayittanNotu, Yukleniyor, dugmeSinifi, hataMetni, useTamam } from "@/arayuz/parcalar";
import { useVeri } from "@/arayuz/useVeri";
import { isaretleYolu, karsilastirYolu } from "@/arayuz/yollar";
import { farkliGorunur } from "@/kagit/yaziTipi";

const ZAMAN = new Intl.DateTimeFormat("tr-TR", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
const silinmisMi = (h: unknown) => h instanceof ApiHatasi && h.kod === "OZGUN_SILINDI";

export function Yazdir({ kagitId }: { kagitId: string }) {
  const { veri, hata, yenile } = useVeri((api) => Promise.all([api.kagit(kagitId), api.ogrenciler()]), kagitId);
  return (
    <main className="mx-auto max-w-7xl px-4 py-8">
      {hata && <Hata mesaj={hata} yeniden={() => void yenile()} />}
      {!veri && !hata && <Yukleniyor>Kâğıt yükleniyor…</Yukleniyor>}
      {veri && <Kagit sonuc={veri[0]} ogrenciler={veri[1].ogrenciler} />}
    </main>
  );
}

function Kagit({ sonuc, ogrenciler }: { sonuc: KagitSonucu; ogrenciler: Ogrenci[] }) {
  const { kagit, sayfalar, uyarlanmis_kagitlar: hepsi } = sonuc;
  const onayli = hepsi.filter((u) => u.durum === "onaylandi");
  const [secili, setSecili] = useState(() => onayli.map((u) => u.id));
  const word = kagit.kaynak === "docx";
  // Word kâğıdında sayfa hiç gelmez; fotoğraf ve PDF'te gelmiyorsa 24 saat dolmuştur.
  const [silindi, setSilindi] = useState(!word && !sayfalar);
  const ad = (u: UyarlanmisKagit) => ogrenciler.find((o) => o.id === u.ogrenci_id)?.ad ?? "Öğrenci";
  const secilenler = onayli.filter((u) => secili.includes(u.id));

  return (
    <>
      <h1 className="text-3xl font-bold wrap-anywhere">Yazdır: {kagit.baslik}</h1>
      <Link href={karsilastirYolu(kagit.id)} className="mt-2 inline-block text-birincil underline underline-offset-4">Karşılaştırmaya dön</Link>
      <KayittanNotu saglayici={sonuc.uretim.saglayici} />
      {onayli.length > 0 && (
        <p className="mt-2">
          Kâğıt çözüldü mü? <Link href={isaretleYolu(kagit.id)} className="text-birincil underline underline-offset-4">Soruları işaretleyip ayar önerisi alın</Link>
        </p>
      )}

      {hepsi.length === 0 && <p className="mt-6">Bu kâğıt henüz hiçbir öğrenci için uyarlanmadı.</p>}
      {silindi && (
        <div role="alert" className="mt-6 max-w-2xl border-l-8 border-kirmizi bg-kirmizi-zemin px-4 py-3">
          <p><strong>Özgün dosya silindi.</strong> Dosyalar en çok 24 saat saklanır. Kâğıdı yeniden yükleyin.</p>
          <Link href="/yeni" className={`${dugmeSinifi()} mt-3 inline-block`}>Kâğıdı yeniden yükle</Link>
        </div>
      )}

      {!silindi && hepsi.length > 0 && (
        <>
          <fieldset className="mt-6 max-w-2xl">
            <legend className="font-bold">Kimin kâğıdı?</legend>
            <p className="text-base">Kâğıtta öğrenci adı yoktur, alt köşede yalnızca □ ve numarası vardır. Kime ait olduğu yalnızca burada yazar.</p>
            <ul className="mt-2 divide-y divide-cizgi border-y border-cizgi">
              {hepsi.map((u) => (
                <li key={u.id} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2 py-3">
                  <label className="flex min-w-0 cursor-pointer items-center gap-4 has-disabled:cursor-not-allowed">
                    <input
                      type="checkbox"
                      className="size-6 shrink-0 accent-birincil"
                      disabled={u.durum !== "onaylandi"}
                      checked={secili.includes(u.id)}
                      onChange={(o) => setSecili(o.target.checked ? [...secili, u.id] : secili.filter((id) => id !== u.id))}
                    />
                    <span className="min-w-0 wrap-anywhere">{u.isaret} {u.isaret_no}: {ad(u)}</span>
                  </label>
                  {u.durum !== "onaylandi" && (
                    <span className="text-base">✗ onaylanmadı, <Link href={karsilastirYolu(kagit.id)} className="text-birincil underline">önce onaylayın</Link></span>
                  )}
                </li>
              ))}
            </ul>
          </fieldset>
          {secilenler.length === 0 && <p className="mt-6">Önizleme ve indirme için onaylanmış bir kâğıt işaretleyin.</p>}
          {secilenler.length > 0 && word && <WordIndir kagitlar={secilenler} silindi={() => setSilindi(true)} />}
          {secilenler.length > 0 && sayfalar && (
            <PdfIndir kagitId={kagit.id} kaynak={kagit.kaynak} sayfalar={sayfalar} onayli={onayli} secilenler={secilenler} ad={ad} silindi={() => setSilindi(true)} />
          )}
        </>
      )}
      {kagit.ozgun_silinme && !silindi && (
        <div className="sticky bottom-0 -mx-4 mt-8 border-t border-cizgi bg-bar px-4 py-3">
          <p>Özgün dosya sunucudan silinecek: <strong>{ZAMAN.format(new Date(kagit.ozgun_silinme))}</strong>. O zamana kadar indirin.</p>
        </div>
      )}
    </>
  );
}

function WordIndir({ kagitlar, silindi }: { kagitlar: UyarlanmisKagit[]; silindi: () => void }) {
  const [hata, setHata] = useState<string | null>(null);
  const [inen, setInen] = useState<string | null>(null);
  const indir = async (u: UyarlanmisKagit) => {
    setHata(null);
    setInen(u.id);
    try {
      dosyaIndir(await (await apiAl()).word(u.id), `kagit-${u.isaret_no}.docx`);
    } catch (h) {
      if (silinmisMi(h)) silindi();
      else setHata(hataMetni(h));
    } finally {
      setInen(null);
    }
  };
  return (
    <section aria-label="Word dosyaları" className="mt-6">
      <p>Kâğıt Word dosyasından geldi; çıktısı da Word dosyasıdır ve önizlemesi gösterilmez.</p>
      {hata && <Hata mesaj={hata} />}
      <div className="mt-4 flex flex-wrap gap-3">
        {kagitlar.map((u) => (
          <Dugme key={u.id} disabled={inen !== null} mesgul={inen === u.id && "Hazırlanıyor…"} onClick={() => void indir(u)}>
            {`${u.isaret} ${u.isaret_no} için .docx indir`}
          </Dugme>
        ))}
      </div>
    </section>
  );
}

function PdfIndir({ kagitId, kaynak, sayfalar, onayli, secilenler, ad, silindi }: {
  kagitId: string;
  kaynak: Kaynak;
  sayfalar: Sayfa[];
  /** Seçim değişince yeniden hazırlanmasın diye onaylıların hepsi baştan hazırlanır. */
  onayli: UyarlanmisKagit[];
  secilenler: UyarlanmisKagit[];
  ad: (u: UyarlanmisKagit) => string;
  silindi: () => void;
}) {
  const { veri: hazir, hata, yenile } = useVeri(async (api) => {
    try {
      // react-pdf yalnızca gerektiğinde ve yalnızca tarayıcıda yüklenir.
      const { kagitlariHazirla } = await import("@/kagit/indir");
      return await kagitlariHazirla(api, { kaynak, sayfalar, idler: onayli.map((u) => u.id) });
    } catch (h) {
      if (silinmisMi(h)) silindi();
      throw h;
    }
  }, kagitId);
  const [iniyor, setIniyor] = useState(false);
  const [ustUste, setUstUste] = useState(false);
  const [indi, setIndi] = useTamam();
  const [inmeHatasi, setInmeHatasi] = useState<string | null>(null);

  if (hata) return <Hata mesaj={hata} yeniden={() => void yenile()} />;
  if (!hazir) return <Yukleniyor>Önizleme hazırlanıyor…</Yukleniyor>;

  const secilenHazir = hazir.filter((h) => secilenler.some((u) => u.id === h.id));
  const indir = async () => {
    setInmeHatasi(null);
    setIniyor(true);
    try {
      const { pdfYap } = await import("@/kagit/indir");
      const { blob, ad: dosyaAdi } = await pdfYap(secilenHazir);
      dosyaIndir(blob, dosyaAdi);
      setIndi(true);
    } catch (h) {
      setInmeHatasi(hataMetni(h));
    } finally {
      setIniyor(false);
    }
  };

  return (
    <>
      <Dugme onClick={() => void indir()} mesgul={iniyor && "Hazırlanıyor…"} tamam={indi} className="mt-6 w-full sm:w-auto">
        {secilenHazir.length > 1 ? `${secilenHazir.length} kâğıdı tek PDF olarak indir` : "PDF indir"}
      </Dugme>
      <p className="mt-2 text-base">Yazdırırken ölçeği %100 (gerçek boyut) seçin.</p>
      {inmeHatasi && <Hata mesaj={inmeHatasi} />}
      <div className="mt-6">
        <Segment soru="Karşılaştırma görünümü" deger={ustUste} secenekler={[[false, "Yan yana"], [true, "Üst üste"]]} sec={setUstUste} />
      </div>
      {secilenler.map((u) => {
        const onizleme = hazir.find((h) => h.id === u.id);
        return onizleme && (
          <section key={u.id} aria-labelledby={`onizleme-${u.id}`} className="mt-10 border-t-2 border-murekkep pt-4">
            <h2 id={`onizleme-${u.id}`} className="text-xl font-bold wrap-anywhere">{u.isaret} {u.isaret_no}: {ad(u)}</h2>
            {farkliGorunur(u.ayarlar) && (
              <p className="mt-2 border-l-8 border-amber pl-3"><strong>! Uyarı:</strong> Bu kâğıt sınıfınkinden farklı görünecek.</p>
            )}
            {ustUste ? <Kaydirici sayfalar={sayfalar} kagit={onizleme} /> : <div className="mt-4 grid gap-8 md:grid-cols-2">
              <div className="min-w-0 space-y-4">
                <h3>Özgün kâğıt</h3>
                {sayfalar.map((s) => <OzgunSayfa key={s.no} sayfa={s} />)}
              </div>
              <div className="min-w-0 space-y-4">
                <h3>Uyarlanmış kâğıt</h3>
                <KagitOnizleme kagit={onizleme} />
              </div>
            </div>}
          </section>
        );
      })}
    </>
  );
}

/** Özgün ve uyarlanmış sayfa üst üste; çizginin solu özgün, sağı uyarlanmış. Çizgi ok tuşu veya tıklamayla taşınır. */
function Kaydirici({ sayfalar, kagit }: { sayfalar: Sayfa[]; kagit: HazirKagit }) {
  const [x, setX] = useState(50);
  return (
    <div className="mt-4 max-w-2xl">
      <label className="block">
        Karşılaştırma çizgisi: solda özgün, sağda uyarlanmış
        <input type="range" min={0} max={100} step={5} value={x} onChange={(o) => setX(Number(o.target.value))} className="block h-11 w-full accent-birincil" />
      </label>
      {kagit.sayfalar.map((_, i) => (
        <div
          key={i}
          className="relative mt-3 cursor-col-resize"
          onClick={(o) => {
            const k = o.currentTarget.getBoundingClientRect();
            setX(Math.round(((o.clientX - k.left) / k.width) * 100));
          }}
        >
          {sayfalar[i] ? (
            <>
              <OzgunSayfa sayfa={sayfalar[i]} />
              <div className="absolute inset-0" style={{ clipPath: `inset(0 0 0 ${x}%)` }}>
                <KagitOnizleme kagit={kagit} yalniz={i} />
              </div>
              <div aria-hidden className="absolute inset-y-0 w-0.5 bg-neutral-900" style={{ left: `${x}%` }} />
            </>
          ) : <KagitOnizleme kagit={kagit} yalniz={i} />}
        </div>
      ))}
    </div>
  );
}
