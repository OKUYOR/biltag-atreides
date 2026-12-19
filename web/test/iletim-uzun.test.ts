// Uyarlama ve OCR uzun sürebilir: 60 saniyeyi aşan istek kesilmemeli. Bilerek gerçek süre beklenir.
import { expect, test } from "vitest";
import { arkaUcAc, webAc } from "./sunucu";

test("60 saniyeden uzun süren istek kesilmeden iletilir", { timeout: 90_000 }, async () => {
  const arka = await arkaUcAc((istek, yanit) => {
    istek.resume();
    setTimeout(() => yanit.end('{"tamam":true}'), 61_000);
  });
  const web = await webAc(arka.adres);
  try {
    const basla = Date.now();
    const yanit = await fetch(`${web.adres}/api/v1/kagitlar`, { method: "POST", body: "x" });
    expect(await yanit.json()).toEqual({ tamam: true });
    expect(Date.now() - basla).toBeGreaterThan(60_000);
  } finally {
    web.kapat();
    arka.kapat();
  }
});
