// Telefondan açılınca "localhost" telefonun kendisidir; tarayıcıya giden kodda bulunmamalı.
import { existsSync, readFileSync, readdirSync } from "node:fs";
import path from "node:path";
import { expect, test } from "vitest";
import { kokKlasor } from "./kok";

const dosyalar = (klasor: string) =>
  readdirSync(path.join(kokKlasor, klasor), { recursive: true, withFileTypes: true })
    .filter((d) => d.isFile() && /\.(tsx?|jsx?|css|json|html)$/.test(d.name))
    .map((d) => path.join(d.parentPath, d.name));

test("tarayıcıya giden kaynak kodda localhost yok", () => {
  const sunucuKodu = path.join(kokKlasor, "src/app/api");
  const kaynaklar = [...dosyalar("src"), ...dosyalar("public")].filter((d) => !d.startsWith(sunucuKodu));
  expect(kaynaklar.length).toBeGreaterThan(10);
  expect(kaynaklar.filter((d) => /localhost|127\.0\.0\.1/.test(readFileSync(d, "utf8")))).toEqual([]);
});

test("derlenmiş tarayıcı paketinde arka uç adresi yok", () => {
  expect(existsSync(path.join(kokKlasor, ".next/static")), "önce `npm run build` çalıştırın").toBe(true);
  for (const d of dosyalar(".next/static")) {
    // Next'in eski tarayıcılar için koyduğu URL polyfill'i, URL standardı gereği tek bir
    // `"localhost"===` karşılaştırması içerir; adres değildir. Başka hiçbir geçişe izin yok.
    const icerik = readFileSync(d, "utf8").replace(/"localhost"===\w+\.host/, "");
    expect(/localhost|127\.0\.0\.1|BACKEND_ADRES/.test(icerik), d).toBe(false);
  }
});
