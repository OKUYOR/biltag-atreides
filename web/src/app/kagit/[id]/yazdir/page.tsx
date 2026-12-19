import { Yazdir } from "./Yazdir";

export default async function Sayfa({ params }: PageProps<"/kagit/[id]/yazdir">) {
  return <Yazdir kagitId={decodeURIComponent((await params).id)} />;
}
