// Aynı derleme iki farklı BACKEND_ADRES ile çalıştırılır: adres derlemeye gömülmemeli.
import { createHash, randomBytes } from "node:crypto";
import type { IncomingMessage } from "node:http";
import { afterAll, beforeAll, expect, test } from "vitest";
import { arkaUcAc, webAc } from "./sunucu";

type Acik = { adres: string; kapat: () => void };
const acik: Acik[] = [];
const ekle = async <T extends Acik>(s: Promise<T>) => {
  const sunucu = await s;
  acik.push(sunucu);
  return sunucu;
};

const ozet = async (akis: IncomingMessage) => {
  const h = createHash("sha256");
  let bayt = 0;
  for await (const parca of akis) {
    h.update(parca as Buffer);
    bayt += (parca as Buffer).length;
  }
  return { bayt, ozet: h.digest("hex") };
};
const ikili = randomBytes(200_000);

const arkaUc = (ad: string) =>
  arkaUcAc(async (istek, yanit) => {
    const { pathname, searchParams } = new URL(istek.url!, "http://x");
    switch (pathname) {
      case "/api/v1/hesap/giris":
        yanit.setHeader("set-cookie", ["oturum=abc; HttpOnly; SameSite=Lax; Path=/", "ikinci=1; Path=/"]);
        return void yanit.end("{}");
      case "/api/v1/hesap/cikis":
        return void yanit.writeHead(204).end();
      case "/api/v1/kagitlar":
        return void yanit.writeHead(201, { "content-type": "application/json" }).end(JSON.stringify(await ozet(istek)));
      case "/api/v1/kagitlar/k/sayfalar/1":
        return void yanit.writeHead(200, { "content-type": "image/png" }).end(ikili);
      case "/api/v1/hata":
        return void yanit.writeHead(409, { "content-type": "application/json" }).end('{"hata":{"kod":"KAGIT_ONAYSIZ","mesaj":"ş"}}');
      default:
        yanit.setHeader("content-type", "application/json");
        return void yanit.end(JSON.stringify({ ad, yontem: istek.method, yol: pathname, soru: searchParams.get("q"), cerez: istek.headers.cookie }));
    }
  });

let web1: Acik;
let web2: Acik;
let kopuk: Acik;
beforeAll(async () => {
  const [a, b] = await Promise.all([ekle(arkaUc("bir")), ekle(arkaUc("iki"))]);
  const olu = await arkaUc("ölü");
  olu.kapat();
  [web1, web2, kopuk] = await Promise.all([ekle(webAc(a.adres)), ekle(webAc(b.adres)), ekle(webAc(olu.adres))]);
}, 30_000);
afterAll(() => acik.forEach((s) => s.kapat()));

test("aynı derleme farklı BACKEND_ADRES değerleriyle çalışır; yol, sorgu ve çerez korunur", async () => {
  const iste = async (w: Acik) =>
    (await fetch(`${w.adres}/api/v1/ogrenciler/a%2Fb?q=%C5%9F`, { method: "PATCH", body: "{}", headers: { cookie: "oturum=abc" } })).json();
  const ortak = { yontem: "PATCH", yol: "/api/v1/ogrenciler/a%2Fb", soru: "ş", cerez: "oturum=abc" };
  expect(await iste(web1)).toEqual({ ad: "bir", ...ortak });
  expect(await iste(web2)).toEqual({ ad: "iki", ...ortak });
});

test("8 MB'tan büyük dosya eksiksiz iletilir", async () => {
  const govde = randomBytes(9 * 1024 * 1024);
  const yanit = await fetch(`${web1.adres}/api/v1/kagitlar`, { method: "POST", body: govde });
  expect(yanit.status).toBe(201);
  expect(await yanit.json()).toEqual({ bayt: govde.length, ozet: createHash("sha256").update(govde).digest("hex") });
});

test("birden çok Set-Cookie ayrı ayrı gelir", async () => {
  const yanit = await fetch(`${web1.adres}/api/v1/hesap/giris`, { method: "POST", body: "{}" });
  expect(yanit.headers.getSetCookie()).toEqual(["oturum=abc; HttpOnly; SameSite=Lax; Path=/", "ikinci=1; Path=/"]);
});

test("204, ikili yanıt ve hata gövdesi bozulmadan gelir", async () => {
  expect((await fetch(`${web1.adres}/api/v1/hesap/cikis`, { method: "POST" })).status).toBe(204);
  const png = await fetch(`${web1.adres}/api/v1/kagitlar/k/sayfalar/1`);
  expect(png.headers.get("content-type")).toBe("image/png");
  expect(Buffer.from(await png.arrayBuffer()).equals(ikili)).toBe(true);
  const hata = await fetch(`${web1.adres}/api/v1/hata`);
  expect([hata.status, await hata.json()]).toEqual([409, { hata: { kod: "KAGIT_ONAYSIZ", mesaj: "ş" } }]);
});

test("arka uca ulaşılamazsa sözleşmedeki biçimde 502 döner", async () => {
  const yanit = await fetch(`${kopuk.adres}/api/v1/ogrenciler`);
  expect(yanit.status).toBe(502);
  expect(await yanit.json()).toEqual({ hata: { kod: "SUNUCU_ULASILAMADI", mesaj: expect.any(String) } });
});
