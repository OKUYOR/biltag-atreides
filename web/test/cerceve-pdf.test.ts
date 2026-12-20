import { createCanvas } from "@napi-rs/canvas";
import { expect, test } from "vitest";
import type { HazirKagit } from "../src/kagit/hazirla";
import { pdfAc, pdfUret } from "./yardim";

// Sayfa çerçevesi olan kâğıtta (#69) sağ ve alt çizgi parçaları sayfanın tam kenarında biter.
test("sayfa kenarında biten parça PDF üretimini kilitlemez", async () => {
  const src = createCanvas(4, 4).toDataURL("image/png");
  const sayfa = { genislik_mm: 209.97, yukseklik_mm: 296.5 };
  const kagit: HazirKagit = {
    isaret_no: 1,
    yazi_tipi: "arial",
    renkli_hece: false,
    harf_araligi: false,
    kalin_sayilar: false,
    sayfalar: [
      {
        ...sayfa,
        isaret: { x_mm: 190, y_mm: 280 },
        ogeler: [
          { tur: "goruntu", src, x_mm: 209.13, y_mm: 0, genislik_mm: 0.84, yukseklik_mm: 296.5 },
          { tur: "goruntu", src, x_mm: 0, y_mm: 295.83, genislik_mm: 209.97, yukseklik_mm: 0.67 },
        ],
      },
    ],
  };
  expect((await pdfAc(await pdfUret(kagit))).numPages).toBe(1);
}, 15_000);
