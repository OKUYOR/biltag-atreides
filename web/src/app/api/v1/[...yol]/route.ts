// Tarayıcı yalnızca /api/v1 yolunu bilir; istek buradan arka uca iletilir.
// BACKEND_ADRES her istekte okunur, böylece aynı imaj her yerde çalışır.
import http from "node:http";
import https from "node:https";
import { Readable } from "node:stream";
import type { ReadableStream as NodeAkisi } from "node:stream/web";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/** Yalnızca iki uç arasındaki bağlantıyı ilgilendiren, iletilmeyen başlıklar (RFC 9110). */
const BAGLANTI = new Set([
  "connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "proxy-connection",
  "te", "trailer", "transfer-encoding", "upgrade", "host", "expect",
]);

const ulasilamadi = () =>
  Response.json(
    { hata: { kod: "SUNUCU_ULASILAMADI", mesaj: "Sunucuya ulaşılamadı. Biraz sonra yeniden deneyin." } },
    { status: 502 },
  );

// node:http kullanılır: `fetch` yanıt başlığını en çok 5 dakika bekler ve sıkıştırılmış
// gövdeyi açar; burada ne gelirse o iletilmelidir.
function ilet(istek: Request): Promise<Response> {
  const { pathname, search } = new URL(istek.url);
  const taban = process.env.BACKEND_ADRES || "http://localhost:8000";
  const hedef = new URL(pathname + search, taban);

  const basliklar: Record<string, string> = {};
  istek.headers.forEach((deger, ad) => {
    if (!BAGLANTI.has(ad)) basliklar[ad] = deger;
  });

  return new Promise((coz) => {
    const giden = (hedef.protocol === "https:" ? https : http).request(
      hedef,
      { method: istek.method, headers: basliklar, signal: istek.signal },
      (gelen) => {
        const yanitBasliklari = new Headers();
        for (let i = 0; i < gelen.rawHeaders.length; i += 2) {
          const ad = gelen.rawHeaders[i]!;
          // append: birden çok Set-Cookie ayrı ayrı korunur.
          if (!BAGLANTI.has(ad.toLowerCase())) yanitBasliklari.append(ad, gelen.rawHeaders[i + 1]!);
        }
        const durum = gelen.statusCode ?? 502;
        const govdesiz = istek.method === "HEAD" || [204, 205, 304].includes(durum);
        if (govdesiz) gelen.resume();
        const govde = govdesiz ? null : (Readable.toWeb(gelen) as unknown as ReadableStream);
        coz(new Response(govde, { status: durum, headers: yanitBasliklari }));
      },
    );
    giden.on("error", () => coz(ulasilamadi()));
    if (istek.body) {
      const govde = Readable.fromWeb(istek.body as unknown as NodeAkisi);
      govde.on("error", (hata) => giden.destroy(hata));
      govde.pipe(giden);
    } else {
      giden.end();
    }
  });
}

export { ilet as GET, ilet as POST, ilet as PUT, ilet as PATCH, ilet as DELETE };
