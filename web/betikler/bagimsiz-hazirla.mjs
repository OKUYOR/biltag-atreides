// Next, "standalone" çıktıya public/ ve static/ klasörlerini kendisi koymaz.
import { cpSync } from "node:fs";
import path from "node:path";

const kok = path.resolve(import.meta.dirname, "..");
const hedef = path.join(kok, ".next", "standalone");
cpSync(path.join(kok, "public"), path.join(hedef, "public"), { recursive: true });
cpSync(path.join(kok, ".next", "static"), path.join(hedef, ".next", "static"), { recursive: true });
