import { createCanvas, loadImage } from "@napi-rs/canvas";
import { beforeAll, describe, expect, test } from "vitest";
import { sahteApi } from "../src/api/sahte/sunucu";
import type { Baski, Sayfa } from "../src/api/tipler";
import type { HazirKagit } from "../src/kagit/hazirla";
import { pikselAlani } from "../src/kagit/kirp";
import { metinGenisligi, metniOlc } from "../src/kagit/olcum";
import { font, hazirla, metinler, pdfAc, pdfUret, sahteSayfaDosyasi, sayfayiCiz } from "./yardim";

const DPI = 300;
const cm = (mm: number) => Math.round((mm * DPI) / 25.4);

async function belgeKur(kagitId: string, no: number, degistir: (b: Baski) => void = () => {}) {
  const { kagit: ust, ...sonuc } = await sahteApi.kagit(kagitId);
  const sayfalar = sonuc.sayfalar!;
  const baski = await sahteApi.baski(`uk-${kagitId}-${no}`);
  degistir(baski);
  const kagit = await hazirla(baski, sayfalar, ust.kaynak);
  const pdf = await pdfUret(kagit);
  return { baski, sayfalar, kaynak: ust.kaynak, kagit, pdf, belge: await pdfAc(pdf) };
}

describe.each([["kagit-001", 1], ["kagit-001", 2], ["kagit-002", 1], ["kagit-002", 2]] as const)("%s, □%i", (id, no) => {
  let k: Awaited<ReturnType<typeof belgeKur>>;
  beforeAll(async () => void (k = await belgeKur(id, no)));

  test("sayfa boyutu ve sayısı yerleşimle aynı", async () => {
    expect(k.belge.numPages).toBe(k.kagit.sayfalar.length);
    for (let i = 1; i <= k.belge.numPages; i++) {
      const { width, height } = (await k.belge.getPage(i)).getViewport({ scale: 1 });
      expect((width * 25.4) / 72).toBeCloseTo(210, 1);
      expect((height * 25.4) / 72).toBeCloseTo(297, 1);
    }
  });

  test("satırlar ölçüldüğü gibi basılır, yeniden bölünmez; öğrenci adı yok", async () => {
    const basilan = (await Promise.all(k.kagit.sayfalar.map((_, i) => metinler(k.belge, i + 1)))).flat();
    const beklenen = k.kagit.sayfalar.flatMap((s) => [
      ...s.ogeler.flatMap((o) => {
        if (o.tur !== "metin") return [];
        // pdfjs aynı satırdaki numara ile ilk satırı tek metin olarak okur.
        const [ilk, ...kalan] = o.metin.satirlar.map((x) => x.metin);
        return [`${o.metin.etiket} ${ilk}`, ...kalan];
      }),
      String(no),
    ]);
    expect(basilan.toSorted()).toEqual(beklenen.toSorted());
    const { ogrenciler } = await sahteApi.ogrenciler();
    for (const o of ogrenciler) expect(basilan.join(" ")).not.toContain(o.ad);
  });

  test("korunan parçalar ve değişmeyen sorular özgündeki gibi basılır (PDF kaynağında piksel piksel)", async () => {
    const ozgunler = new Map(await Promise.all(k.sayfalar.map(async (s) => [s.no, await loadImage(sahteSayfaDosyasi(id, s.no))] as const)));
    const degisen = new Set(k.baski.sorular.filter((s) => s.degisti).map((s) => s.soru_id));
    const beklenen = k.sayfalar.flatMap((s) => s.parcalar.filter((p) => p.tur === "koru" || !degisen.has(p.soru_id)).map((p) => ({ s, p })));
    const basilan = k.kagit.sayfalar.flatMap((s, i) => s.ogeler.flatMap((o) => (o.tur === "goruntu" ? [{ o, i }] : [])));
    expect(basilan).toHaveLength(beklenen.length);

    const cizimler = await Promise.all(k.kagit.sayfalar.map((_, i) => sayfayiCiz(k.belge, i + 1, DPI)));
    for (const { s, p } of beklenen) {
      const g = ozgunler.get(s.no)!;
      const a = pikselAlani(s, p, g);
      const ozgun = createCanvas(a.genislik, a.yukseklik).getContext("2d");
      ozgun.drawImage(g, a.x, a.y, a.genislik, a.yukseklik, 0, 0, a.genislik, a.yukseklik);
      const ozgunVeri = ozgun.getImageData(0, 0, a.genislik, a.yukseklik).data;

      const adaylar = basilan.filter(({ o }) => o.x_mm === p.x_mm && o.genislik_mm === p.genislik_mm && o.yukseklik_mm === p.yukseklik_mm && o.y_mm >= p.y_mm - 300);
      const eslesen = await Promise.all(adaylar.map(async ({ o, i }) => {
        const png = createCanvas(a.genislik, a.yukseklik).getContext("2d");
        png.drawImage(await loadImage(o.src), 0, 0);
        const kesilen = png.getImageData(0, 0, a.genislik, a.yukseklik).data;
        expect(o.src.startsWith(k.kaynak === "fotograf" ? "data:image/jpeg" : "data:image/png")).toBe(true);
        // JPEG küçük sapma yapar: piksel başına ortalama fark 255'te 2'yi geçmemeli.
        const ayni = k.kaynak === "fotograf"
          ? kesilen.reduce((t, d, j) => t + Math.abs(d - ozgunVeri[j]!), 0) / kesilen.length < 2
          : Buffer.compare(Buffer.from(kesilen), Buffer.from(ozgunVeri)) === 0;
        return ayni ? { o, i } : null;
      }));
      const bulunan = eslesen.find((e) => e !== null);
      expect(bulunan, `${p.id} kesilen görüntü`).toBeTruthy();

      // PDF'ten çizilen sayfada aynı yerde aynı koyuluk (yeniden örnekleme payıyla).
      const c = cizimler[bulunan!.i]!.getContext("2d").getImageData(cm(p.x_mm), cm(bulunan!.o.y_mm), a.genislik, a.yukseklik).data;
      const ortalama = (d: Uint8ClampedArray) => { let t = 0; for (let j = 0; j < d.length; j += 4) t += 255 - d[j]!; return t / (d.length / 4); };
      expect(Math.abs(ortalama(c) - ortalama(ozgunVeri)), `${p.id} PDF'te`).toBeLessThan(1);
    }
  });
});

test("PDF'te Türkçe harfler ile × ÷ gömülü yazı tipiyle basılır", async () => {
  const harfler = "ş Ş ğ Ğ İ ı ç ö ü × ÷ I i Ç Ö Ü";
  const { belge, pdf } = await belgeKur("kagit-001", 1, (b) => void (b.sorular[0]!.cumleler = [harfler]));
  expect(await metinler(belge, 1)).toContain(`1. ${harfler}`);
  const ham = pdf.toString("latin1");
  expect(ham).toMatch(/\/FontFile2/);
  expect(ham).toMatch(/\/BaseFont \/[A-Z]{6}\+LiberationSans/);
  expect(ham).not.toMatch(/\/BaseFont \/Helvetica/);
  for (const harf of harfler.replaceAll(" ", "")) expect(font.hasGlyphForCodePoint(harf.codePointAt(0)!), harf).toBe(true);
});

test("sayfa boyutu genislik_mm ve yukseklik_mm alanlarından gelir", async () => {
  const sayfalar = (await sahteApi.kagit("kagit-001")).sayfalar!;
  const buyuk: Sayfa[] = sayfalar.map((s) => ({ ...s, genislik_mm: 216, yukseklik_mm: 330 }));
  const kagit = await hazirla(await sahteApi.baski("uk-kagit-001-1"), buyuk);
  const { width, height } = (await (await pdfAc(await pdfUret(kagit))).getPage(1)).getViewport({ scale: 1 });
  expect([Math.round((width * 25.4) / 72), Math.round((height * 25.4) / 72)]).toEqual([216, 330]);
});

const metinOgeleri = (k: HazirKagit) => k.sayfalar.flatMap((s) => s.ogeler.flatMap((o) => (o.tur === "metin" ? [o.metin] : [])));

test("punto, öğrencinin ayarı ile özgün puntonun büyüğüdür", async () => {
  const sayfalar = (await sahteApi.kagit("kagit-001")).sayfalar!;
  const baski = await sahteApi.baski("uk-kagit-001-1");
  expect(new Set(metinOgeleri(await hazirla(baski, sayfalar)).map((m) => m.punto))).toEqual(new Set([14]));
  for (const p of sayfalar[0]!.parcalar) if (p.tur === "soru") p.ozgun_punto = 18;
  expect(new Set(metinOgeleri(await hazirla(baski, sayfalar)).map((m) => m.punto))).toEqual(new Set([18]));
});

test("iki parçaya bölünmüş sorunun metni yalnızca ilk parçaya yazılır", async () => {
  const sayfalar = (await sahteApi.kagit("kagit-001")).sayfalar!;
  const ilk = sayfalar[0]!.parcalar.find((p) => p.tur === "soru")!;
  sayfalar[0]!.parcalar.push({ ...ilk, id: "ek", y_mm: 265, yukseklik_mm: 8 });
  const yazilan = metinOgeleri(await hazirla(await sahteApi.baski("uk-kagit-001-1"), sayfalar));
  expect(yazilan.filter((m) => m.etiket === "1.")).toHaveLength(1);
});

test("ölçüm: her cümle yeni satırda, hiçbir satır parçadan geniş değil, harf kaybolmaz", () => {
  const cumleler = ["Bir çiftçi 125 elma topladı ve pazarda sattı.", "Çekoslovakyalılaştıramadıklarımızdanmışsınızcasına uzun kelime."];
  const m = metniOlc(font, { etiket: "12.", cumleler, punto: 16, genislik_mm: 50 });
  for (const s of m.satirlar) expect(s.x_mm + metinGenisligi(font, s.metin, 16)).toBeLessThanOrEqual(50.001);
  expect(m.satirlar.map((s) => s.metin).join("").replaceAll(" ", "")).toBe(cumleler.join("").replaceAll(" ", ""));
  expect(m.satirlar.filter((s) => s.metin.startsWith("Bir") || s.metin.startsWith("Çek"))).toHaveLength(2);
  expect(m.yukseklik_mm).toBeCloseTo(m.satirlar.length * 16 * 1.5 * (25.4 / 72));
});
