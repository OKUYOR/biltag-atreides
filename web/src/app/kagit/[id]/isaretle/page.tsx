import { Isaretle } from "./Isaretle";

export default async function Sayfa({ params }: PageProps<"/kagit/[id]/isaretle">) {
  return <Isaretle kagitId={decodeURIComponent((await params).id)} />;
}
