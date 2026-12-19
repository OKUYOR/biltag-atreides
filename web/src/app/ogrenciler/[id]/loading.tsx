import { Iskelet } from "@/arayuz/Iskelet";

/** Tıklanınca sunucu beklenmeden sayfa değişir. */
export default function Yukleniyor() {
  return (
    <main className="flex-1">
      <Iskelet yazi="Yükleniyor…" kutu="h-24" sinif="kap mt-36 space-y-3" />
    </main>
  );
}
