import { expect, test } from "vitest";
import { sahteApi } from "../src/api/sahte/sunucu";
import type { Ayarlar } from "../src/api/tipler";
import { HECE_RENKLERI } from "../src/kagit/hece";
import { metinGenisligi } from "../src/kagit/olcum";
import { farkliGorunur } from "../src/kagit/yaziTipi";
import { fontlar, hazirla, metinler, pdfAc, pdfUret, sayfayiCiz } from "./yardim";

const HARFLER = "ş Ş ğ Ğ İ ı ç ö ü × ÷ I i Ç Ö Ü jp";

async function kur(ayar: Partial<Ayarlar>) {
  const baski = await sahteApi.baski("uk-kagit-001-1");
  baski.ayarlar = { ...baski.ayarlar, ...ayar };
  baski.sorular[0]!.cumleler = ["Ali'nin 48 cevizi var.", HARFLER];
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
  const varsayilan = { max_kelime: 10, yazi_tipi: "arial", punto: 14, satir_araligi: 1.5, renkli_hece: false, opendyslexic: false } as const;
  expect(farkliGorunur(varsayilan)).toBe(false);
  expect(farkliGorunur({ ...varsayilan, max_kelime: 6 })).toBe(false);
  for (const a of [{ yazi_tipi: "verdana" }, { punto: 16 }, { satir_araligi: 2 }, { renkli_hece: true }, { opendyslexic: true }] as const)
    expect(farkliGorunur({ ...varsayilan, ...a })).toBe(true);
});
