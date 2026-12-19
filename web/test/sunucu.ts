// Derlenmiş web sunucusunu verilen BACKEND_ADRES ile başlatır.
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import http from "node:http";
import type { AddressInfo } from "node:net";
import path from "node:path";
import { kokKlasor } from "./kok";

export async function arkaUcAc(cevapla: http.RequestListener) {
  const sunucu = http.createServer(cevapla);
  sunucu.requestTimeout = 0;
  await new Promise<void>((coz) => sunucu.listen(0, "127.0.0.1", coz));
  return {
    adres: `http://127.0.0.1:${(sunucu.address() as AddressInfo).port}`,
    kapat: () => void (sunucu.closeAllConnections(), sunucu.close()),
  };
}

async function bosPort() {
  const s = await arkaUcAc(() => {});
  s.kapat();
  return Number(new URL(s.adres).port);
}

export async function webAc(backendAdres: string) {
  const dosya = path.join(kokKlasor, ".next/standalone/server.js");
  if (!existsSync(dosya)) throw new Error("Derleme yok: önce `npm run build` çalıştırın.");
  const port = await bosPort();
  const surec = spawn(process.execPath, [dosya], {
    env: { ...process.env, NODE_ENV: "production", PORT: String(port), HOSTNAME: "127.0.0.1", BACKEND_ADRES: backendAdres },
    stdio: ["ignore", "ignore", "inherit"],
  });
  const adres = `http://127.0.0.1:${port}`;
  for (let i = 0; i < 100; i++) {
    if (await fetch(adres).then((y) => y.ok, () => false)) return { adres, kapat: () => void surec.kill() };
    await new Promise((coz) => setTimeout(coz, 100));
  }
  surec.kill();
  throw new Error("Web sunucusu 10 saniyede açılmadı.");
}
