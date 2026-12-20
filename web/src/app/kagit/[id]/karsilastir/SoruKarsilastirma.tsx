"use client";

import { useEffect, useRef, useState } from "react";
import type { Api } from "@/api/istemci";
import type { Soru, UyarlanmisSoru } from "@/api/tipler";
import { Simge } from "@/arayuz/Simge";
import { Dugme, SayiliAlan, SayiliMetin, islemYaz, soruAdi, useTamam } from "@/arayuz/parcalar";

const KUTU = "min-w-0 rounded-[10px] border border-cizgi bg-zemin px-4 py-3.5";
const KUTU_BASLIGI = "text-[13px] font-bold text-ikincil";
const METIN = "mt-1.5 text-[17px] leading-[25px]";
const ROZET = "flex items-center gap-2 rounded-lg bg-birincil-zemin px-3 py-1.5 text-xs font-semibold";

export function SoruKarsilastirma({ asil, yeni, mesgul, yap, vazgec, degisti }: {
  asil: Soru;
  yeni: UyarlanmisSoru;
  mesgul: boolean;
  yap: (is: (api: Api) => Promise<unknown>, yeniden?: () => void) => Promise<boolean>;
  /** Düzeltmeden vazgeçilince ona ait hata da kalkar. */
  vazgec: () => void;
  /** Bir değişiklik başarıyla yapıldığında önceki hâli alır (Geri al). */
  degisti: (onceki: UyarlanmisSoru) => void;
}) {
  const form = useRef<HTMLFormElement>(null);
  const [taslak, setTaslak] = useState<string | null>(null);
  const [uretiliyor, setUretiliyor] = useState(false);
  const [uretildi, setUretildi] = useTamam();
  const durdu = yeni.durum === "durduruldu";
  const kutu = useRef<HTMLElement>(null);
  const duzeltiyor = taslak !== null;
  const acildi = useRef(false);
  useEffect(() => {
    if (duzeltiyor) document.getElementById(`duzelt-${yeni.id}`)?.focus();
    else if (acildi.current) kutu.current?.querySelector<HTMLElement>("[data-duzelt]")?.focus();
    acildi.current = duzeltiyor;
  }, [duzeltiyor, yeni.id]);
  const uygula = async (is: (api: Api) => Promise<unknown>, yeniden?: () => void) => {
    const onceki = yeni;
    const oldu = await yap(is, yeniden);
    if (oldu) degisti(onceki);
    return oldu;
  };
  const cumleler = (taslak ?? "").split("\n").map((c) => c.trim()).filter(Boolean);
  const alanId = `duzelt-${yeni.id}`;

  const eylemler = taslak === null && (
    <div className="flex flex-wrap gap-2">
      <Dugme data-duzelt boy="kucuk" tur={durdu ? "asil" : "yan"} simge="kalem" disabled={mesgul} onClick={() => setTaslak(yeni.cumleler.join("\n"))}>Düzelt</Dugme>
      <Dugme
        boy="kucuk"
        tur="yan"
        simge="yenile"
        disabled={mesgul}
        mesgul={uretiliyor && "Üretiliyor…"}
        tamam={uretildi}
        onClick={() => {
          setUretiliyor(true);
          void uygula((api) => api.soruYenidenUret(yeni.id)).then((oldu) => {
            setUretiliyor(false);
            setUretildi(oldu);
          });
        }}
      >
        Yeniden üret
      </Dugme>
      {!yeni.asli_kullanildi && (
        <Dugme boy="kucuk" tur="yan" simge="geri-al" disabled={mesgul} onClick={() => void uygula((api) => api.soruAsliKullan(yeni.id))}>Asıl soruyu kullan</Dugme>
      )}
    </div>
  );

  return (
    <article ref={kutu} aria-label={`${asil.etiket} soru`} className="flex flex-col gap-3.5 px-[22px] py-[19px]">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <span aria-hidden className="grid size-8 shrink-0 place-items-center rounded-lg bg-birincil text-[13px] font-bold text-birincil-ustu">{asil.sira}</span>
          <h2 className="text-[19px] font-bold">{soruAdi(asil)}</h2>
        </div>
        {durdu && <p className={ROZET}><Simge ad="durdu" />Durduruldu</p>}
        {yeni.asli_kullanildi && <p className={`${ROZET} text-ikincil`}><Simge ad="kilit-korundu" />Asıl metin korundu</p>}
      </div>

      <div className="grid gap-2.5 lg:grid-cols-2">
        <div className={KUTU}>
          <p className={KUTU_BASLIGI}>Asıl soru</p>
          <p className={METIN}><SayiliMetin metin={asil.asil_metin} /></p>
          {asil.siklar && (
            <p className="mt-2 flex flex-wrap gap-x-6 text-ikincil">
              {asil.siklar.map((s, i) => <span key={i}>{s}</span>)}
            </p>
          )}
        </div>

        <div className={KUTU}>
          <p className={KUTU_BASLIGI}>Yeni hâli</p>
          {taslak !== null ? (
            <form
              ref={form}
              className="mt-1.5"
              onSubmit={(o) => {
                o.preventDefault();
                // Yeniden deneme formdan geçer: o an kutuda ne yazıyorsa o gider.
                void uygula((api) => api.soruDuzelt(yeni.id, { cumleler }), () => form.current?.requestSubmit())
                  .then((oldu) => oldu && setTaslak(null));
              }}
            >
              <label htmlFor={alanId} className="mb-1.5 block text-[13px] text-ikincil">Her satıra bir cümle yazın.</label>
              <div className="rounded-[9px] bg-yuzey"><SayiliAlan id={alanId} deger={taslak} degistir={setTaslak} /></div>
              <div className="mt-3 flex flex-wrap gap-2">
                <Dugme type="submit" boy="kucuk" disabled={cumleler.length === 0} mesgul={mesgul && "Denetleniyor…"}>Kaydet ve denetle</Dugme>
                <Dugme tur="yan" boy="kucuk" onClick={() => { setTaslak(null); vazgec(); }} disabled={mesgul}>Vazgeç</Dugme>
              </div>
            </form>
          ) : yeni.asli_kullanildi ? (
            <p className={METIN}>Asıl soru kullanılıyor, kâğıtta özgün hâliyle kalacak.</p>
          ) : (
            <ul className={METIN}>
              {yeni.cumleler.map((c, i) => <li key={i}><SayiliMetin metin={c} /></li>)}
            </ul>
          )}
        </div>
      </div>

      {!yeni.asli_kullanildi && <DenetimKutulari yeni={yeni} sikli={asil.siklar !== null} />}
      {yeni.uyari_notu && (
        <p className="rounded-[11px] border border-amber px-4 py-2.5 text-[13px]">
          <strong>! Uyarı notu:</strong> {yeni.uyari_notu} <span className="text-ikincil">Bu not kâğıdı durdurmaz.</span>
        </p>
      )}

      {durdu ? <Durdurma yeni={yeni}>{eylemler}</Durdurma> : eylemler}
    </article>
  );
}

/** Sunucunun durdurma gerekçesi; işlem ve cevap biliniyorsa iki sonuç alt alta. */
function Durdurma({ yeni, children }: { yeni: UyarlanmisSoru; children: React.ReactNode }) {
  const { islem, cevap, sayilar, olumsuzluk_kosul: kosul, siklar, gonderme } = yeni.denetim;
  const satirlar = (!islem.gecti || !cevap.gecti) && islem.asil && islem.yeni && cevap.asil && cevap.yeni
    ? { asil: [islem.asil, cevap.asil] as const, yeni: [islem.yeni, cevap.yeni] as const }
    : null;
  const neden = !islem.gecti ? "işlem değişti" : !cevap.gecti ? "cevap değişti" : !sayilar.gecti ? "sayılar değişti"
    : !kosul.gecti ? "olumsuzluk veya koşul değişti" : !siklar.gecti ? "şıklar değişti" : gonderme?.gecti === false ? "görsele gönderme veya öncül değişti" : null;
  // Sayı satırlarının anlatmadığı bir sorun varsa sunucunun cümlesi de yazılır.
  const gerekceYaz = !satirlar || !sayilar.gecti || !kosul.gecti || !siklar.gecti;
  const parcala = (i: string, c: string) => `${islemYaz(i)} = ${c}`.split(" ");
  const asilParcalar = satirlar ? parcala(...satirlar.asil) : [];
  return (
    <div role="group" aria-label="Durdurma gerekçesi" className="flex flex-col items-start gap-2 rounded-[11px] border border-kirmizi bg-kirmizi-kutu px-5 py-2.5">
      <p className="text-sm font-semibold text-kirmizi">Durduruldu{neden && `: ${neden}`}</p>
      {gerekceYaz && <p className="text-[13px]">{yeni.gerekce?.replaceAll(" * ", " × ").replaceAll(" / ", " ÷ ")}</p>}
      {satirlar && (
        <dl className="flex flex-col gap-1">
          {([["Asıl soru", asilParcalar], ["Yeni hâli", parcala(...satirlar.yeni)]] as const).map(([ad, parcalar], no) => {
            // İlk ayrılan yerden sonrası kırmızıdır; değişen işlem işareti ayrıca kutulanır.
            const ilkFark = no === 0 ? -1 : parcalar.findIndex((p, i) => p !== asilParcalar[i]);
            return (
              <div key={ad} className="flex flex-wrap items-center gap-x-4">
                <dt className="w-[74px] text-[13px] text-ikincil">{ad}</dt>
                <dd className="text-2xl leading-8 font-bold tabular-nums">
                  {parcalar.map((p, i) => {
                    const isaret = !/\d/.test(p);
                    const farkli = ilkFark >= 0 && i >= ilkFark;
                    const kutulu = farkli && isaret && p !== "=" && p !== asilParcalar[i];
                    return (
                      <span key={i}>
                        {i > 0 && " "}
                        <span className={`${isaret ? "mx-0.5 inline-block min-w-[30px] text-center" : ""} ${kutulu ? "rounded-md bg-kirmizi text-kirmizi-kutu" : farkli ? "text-kirmizi" : ""}`}>{p}</span>
                      </span>
                    );
                  })}
                </dd>
              </div>
            );
          })}
        </dl>
      )}
      {children}
    </div>
  );
}

function DenetimKutulari({ yeni, sikli }: { yeni: UyarlanmisSoru; sikli: boolean }) {
  const { sayilar, islem, cevap, olumsuzluk_kosul: kosul, siklar, cumle_uzunlugu: uzunluk, gonderme } = yeni.denetim;
  const sonuc = (gecti: boolean) => (gecti ? "Eşleşiyor" : "Değişti");
  const kutular = [
    ["Sayılar", sayilar.gecti, sonuc(sayilar.gecti)],
    ["İşlem", islem.gecti, islem.hesaplanmadi ? "Hesaplanmadı" : sonuc(islem.gecti)],
    ["Cevap", cevap.gecti, cevap.hesaplanmadi ? "Hesaplanmadı" : sonuc(cevap.gecti)],
    ["Olumsuzluk ve koşul", kosul.gecti, sonuc(kosul.gecti)],
    ["Şıklar", siklar.gecti, sikli ? sonuc(siklar.gecti) : "Şık yok"],
    ["Cümle uzunluğu", uzunluk.gecti, `En uzun ${uzunluk.en_uzun} / ${uzunluk.sinir} kelime`],
    ...(gonderme ? [["Görsel ve öncüller", gonderme.gecti, gonderme.gecti ? "Korundu" : "Değişti"] as const] : []),
  ] as const;
  return (
    <>
    <ul aria-label="Denetim" className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
      {kutular.map(([ad, gecti, aciklama]) => (
        <li key={ad} className="flex min-h-12 flex-wrap items-center gap-x-2 rounded-[9px] border border-cizgi px-3 py-2 text-[13px]">
          {!gecti && <Simge ad="uyari" />}
          <span className="font-semibold">{ad}</span>
          <span aria-hidden className="text-ikincil">·</span>
          <span className={`font-medium ${gecti ? "text-ikincil" : ""}`}>{aciklama}</span>
        </li>
      ))}
    </ul>
    {cevap.hesaplanmadi && <p className="text-[13px] font-medium">Cevap görsele bağlı, hesaplanmadı; metin denetlendi.</p>}
    </>
  );
}
