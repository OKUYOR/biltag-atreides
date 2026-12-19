import { Karsilastir } from "./Karsilastir";

export default async function Sayfa({ params }: PageProps<"/kagit/[id]/karsilastir">) {
  return <Karsilastir kagitId={decodeURIComponent((await params).id)} />;
}
