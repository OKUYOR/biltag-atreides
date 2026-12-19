import path from "node:path";
import type { NextConfig } from "next";

const kok = path.resolve(import.meta.dirname);

// Arka uç adresi burada yer almaz: `rewrites` ve `env` derlemede sabitlenir.
// İletme işi src/app/api/v1/[...yol]/route.ts dosyasındadır.
const ayar: NextConfig = {
  output: "standalone",
  outputFileTracingRoot: kok,
  turbopack: { root: kok },
  poweredByHeader: false,
  // Kurallar kökteki AGENTS.md'de; `next dev` web/ altına ikinci bir dosya yazmasın.
  agentRules: false,
  experimental: { agentUpgrade: false },
};

export default ayar;
