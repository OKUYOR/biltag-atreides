// VS Code terminali Windows'ta çalışma klasörünü "c:\" diye verebiliyor; Vitest o zaman
// kendini "c:" ve "C:" altında iki kez yükleyip hiçbir testi bulamıyor. Gerçek yola geçilir.
import { spawnSync } from "node:child_process";
import { realpathSync } from "node:fs";
import path from "node:path";

const kok = realpathSync.native(path.resolve(import.meta.dirname, ".."));
const vitest = path.join(kok, "node_modules", "vitest", "vitest.mjs");
const sonuc = spawnSync(process.execPath, [vitest, "run", ...process.argv.slice(2)], { cwd: kok, stdio: "inherit" });
process.exit(sonuc.status ?? 1);
