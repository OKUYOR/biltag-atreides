import { expect, test } from "vitest";
import { sahteApi } from "../src/api/sahte/sunucu";
import type { Ayarlar } from "../src/api/tipler";
import { HECE_RENKLERI } from "../src/kagit/hece";
import { metinGenisligi } from "../src/kagit/olcum";
import { farkliGorunur } from "../src/kagit/yaziTipi";
import { fontlar, hazirla, metinler, pdfAc, pdfUret, sayfayiCiz } from "./yardim";

const HARFLER = "ş Ş ğ Ğ İ ı ç ö ü × ÷ I i Ç Ö Ü jp";

async function kur(ayar: Partial<Ayarlar>, cumleler = ["Ali'nin 48 cevizi var.", HARFLER]) {
  const baski = await sahteApi.baski("uk-kagit-001-1");
  baski.ayarlar = { ...baski.ayarlar, ...ayar };
  baski.sorular[0]!.cumleler = cumleler;
  return hazirla(baski, (await sahteApi.kagit("kagit-001")).sayfalar!);
}

test.each([
  ["verdana", { yazi_tipi: "verdana" }, "DejaVuSans"],
  ["opendyslexic", { yazi_tipi: "verdana", opendyslexic: true }, "OpenDyslexic"],
] as const)("%s: yazı tipi gömülür, Türkçe harfler basılır, mürekkep satır kutusunda kalır", async (ad, ayar, gomulu) => {
  const kagit = await kur(ayar);
  expect(kagit.yazi_tipi).toBe(ad);
  const pdf = await pdfUret(kagit);
  expect(pdf.toString("latin1")).toMatch(new RegExp(`/BaseFont /[A-Z]{6}\\+${gomulu}`));
  expect(pdf.toString("latin1")).not.toMatch(/\/BaseFont \/Helvetica/);
  const belge = await pdfAc(pdf);
  expect((await metinler(belge, 1)).join(" ")).toContain(HARFLER);
  // Kâğıdın kime ait olduğu yalnızca bu numaradan bilinir; her sayfada basılmalı.
  for (let no = 1; no <= belge.numPages; no++) expect((await metinler(belge, no)).at(-1), `${no}. sayfa`).toBe("1");
  for (const h of HARFLER.replaceAll(" ", "")) expect(fontlar[ad].hasGlyphForCodePoint(h.codePointAt(0)!), h).toBe(true);

  // Metnin kutusunun hemen altındaki ve sağındaki şeritte mürekkep yoktur.
  const DPI = 200;
  const px = (mm: number) => Math.round((mm * DPI) / 25.4);
  const tuval = (await sayfayiCiz(belge, 1, DPI)).getContext("2d");
  const oge = kagit.sayfalar[0]!.ogeler.find((o) => o.tur === "metin")!;
  const koyu = (x: number, y: number, g: number, b: number) => {
    const { data } = tuval.getImageData(px(x), px(y), px(g), px(b));
    let en = 255;
    for (let i = 0; i < data.length; i += 4) en = Math.min(en, data[i]!);
    return en < 128;
  };
  // Her harf gerçekten çizilmiş: ölçülen genişlik boyunca satırın her 6 mm'sinde mürekkep var.
  if (oge.tur !== "metin") throw new Error("metin bekleniyordu");
  oge.metin.satirlar.forEach((s, no) => {
    const son = s.x_mm + metinGenisligi(fontlar[ad], s.metin, oge.metin.punto);
    for (let x = s.x_mm; x + 6 <= son; x += 6)
      expect(koyu(oge.x_mm + x, oge.y_mm + no * oge.metin.satir_boyu_mm, 6, oge.metin.satir_boyu_mm), `${s.metin}: ${x} mm`).toBe(true);
  });
  expect(koyu(oge.x_mm, oge.y_mm + oge.yukseklik_mm + 0.1, oge.genislik_mm, 1)).toBe(false);
  expect(koyu(oge.x_mm + oge.genislik_mm + 0.2, oge.y_mm, 1.5, oge.yukseklik_mm)).toBe(false);
});

test.each([
  ["arial", { yazi_tipi: "arial" }],
  ["verdana", { yazi_tipi: "verdana" }],
  ["opendyslexic", { yazi_tipi: "arial", opendyslexic: true }],
] as const)("%s: aralık, kalın sayı ve cümle boşluğu açıkken PDF satırları ölçülen satırlardır", async (ad, ayar) => {
  const cumleler = ["Ali'nin 48 cevizi var ve bunları 6 arkadaşına eşit olarak paylaştırmak istiyor.", "Her arkadaşı kaç ceviz alır 1234567890?"];
  const kagit = await kur({ ...ayar, punto: 18, satir_araligi: 2, renkli_hece: true, harf_araligi: true, kalin_sayilar: true, cumle_boslugu: true }, cumleler);
  const pdf = await pdfUret(kagit);
  expect(pdf.toString("latin1")).toMatch(/\/BaseFont \/[A-Z]{6}\+[A-Za-z]*-?Bold/);
  const sayfa = await (await pdfAc(pdf)).getPage(1);
  const boy = sayfa.getViewport({ scale: 1 }).height;
  const mm = (pt: number) => (pt * 25.4) / 72;
  const basilan = (await sayfa.getTextContent()).items.flatMap((i) =>
    "str" in i && i.str.trim() ? [{ metin: i.str, x: mm(i.transform[4]), y: mm(boy - i.transform[5]), g: mm(i.width) }] : []);

  const oge = kagit.sayfalar[0]!.ogeler.find((o) => o.tur === "metin")!;
  if (oge.tur !== "metin") throw new Error("metin bekleniyordu");
  const { metin } = oge;
  const icinde = basilan.filter((p) => p.x >= oge.x_mm - 0.5 && p.x < oge.x_mm + oge.genislik_mm && p.y > oge.y_mm && p.y < oge.y_mm + oge.yukseklik_mm);
  const tabanlar = [...new Set(icinde.map((p) => Math.round(p.y * 2) / 2))].sort((a, b) => a - b);
  expect(tabanlar).toHaveLength(metin.satirlar.length);
  const yalin = (m: string) => m.replace(/\s/g, "");
  metin.satirlar.forEach((s, no) => {
    const satir = icinde.filter((p) => Math.round(p.y * 2) / 2 === tabanlar[no]).sort((a, b) => a.x - b.x);
    expect(yalin(satir.map((p) => p.metin).join(""))).toBe(yalin((no === 0 ? metin.etiket : "") + s.metin));
    expect(Math.max(...satir.map((p) => p.x + p.g))).toBeLessThanOrEqual(oge.x_mm + oge.genislik_mm + 0.5);
    expect(Math.abs(satir[0]!.y - (oge.y_mm + s.y_mm + metin.taban_mm))).toBeLessThan(1);
  });
  // İkinci cümle bir satır boyundan daha aşağıda başlar.
  const araliklar = metin.satirlar.slice(1).map((s, i) => s.y_mm - metin.satirlar[i]!.y_mm);
  expect(araliklar.filter((a) => a > metin.satir_boyu_mm * 1.4)).toHaveLength(1);
});

test("renkli hece iki rengi basar, satırlar aynı kalır", async () => {
  const [duz, renkli] = [await kur({}), await kur({ renkli_hece: true })];
  expect(renkli.sayfalar).toEqual(duz.sayfalar);
  const tuval = await sayfayiCiz(await pdfAc(await pdfUret(renkli)), 1, 200);
  const { data } = tuval.getContext("2d").getImageData(0, 0, tuval.width, tuval.height);
  const gorulen = new Set<string>();
  for (let i = 0; i < data.length; i += 4) gorulen.add(`#${[data[i]!, data[i + 1]!, data[i + 2]!].map((d) => d.toString(16).padStart(2, "0")).join("")}`);
  for (const renk of HECE_RENKLERI) expect(gorulen.has(renk), renk).toBe(true);
});

test("seçilen öğrencilerin kâğıtları tek PDF'te, her birinin numarasıyla arka arkaya gelir", async () => {
  const sayfalar = (await sahteApi.kagit("kagit-001")).sayfalar!;
  const kagitlar = await Promise.all([1, 2].map(async (no) => hazirla(await sahteApi.baski(`uk-kagit-001-${no}`), sayfalar)));
  const belge = await pdfAc(await pdfUret(...kagitlar));
  expect(belge.numPages).toBe(kagitlar[0]!.sayfalar.length + kagitlar[1]!.sayfalar.length);
  const numaralar = await Promise.all(Array.from({ length: belge.numPages }, async (_, i) => (await metinler(belge, i + 1)).at(-1)));
  expect(numaralar).toEqual(kagitlar.flatMap((k) => k.sayfalar.map(() => String(k.isaret_no))));
});

test("görünüm uyarısı yalnızca kelime sınırı dışındaki ayarda çıkar", () => {
  const varsayilan = { max_kelime: 10, yazi_tipi: "arial", punto: 14, satir_araligi: 1.5, renkli_hece: false, opendyslexic: false, harf_araligi: false, kalin_sayilar: false, cumle_boslugu: false } as const;
  expect(farkliGorunur(varsayilan)).toBe(false);
  expect(farkliGorunur({ ...varsayilan, max_kelime: 6 })).toBe(false);
  for (const a of [{ yazi_tipi: "verdana" }, { punto: 16 }, { satir_araligi: 2 }, { renkli_hece: true }, { opendyslexic: true }, { harf_araligi: true }, { kalin_sayilar: true }, { cumle_boslugu: true }] as const)
    expect(farkliGorunur({ ...varsayilan, ...a })).toBe(true);
});
