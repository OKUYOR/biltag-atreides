import { OgrenciDetayi } from "./OgrenciDetayi";

export default async function Sayfa({ params }: PageProps<"/ogrenciler/[id]">) {
  return <OgrenciDetayi ogrenciId={decodeURIComponent((await params).id)} />;
}
