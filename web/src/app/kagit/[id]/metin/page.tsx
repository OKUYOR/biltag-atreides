import { MetinOnayi } from "./MetinOnayi";

export default async function Sayfa({ params, searchParams }: PageProps<"/kagit/[id]/metin">) {
  const [{ id }, { ogrenci }] = await Promise.all([params, searchParams]);
  return <MetinOnayi kagitId={decodeURIComponent(id)} ogrenciIdleri={[ogrenci ?? []].flat()} />;
}
