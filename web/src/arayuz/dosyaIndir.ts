export function dosyaIndir(blob: Blob, ad: string) {
  const adres = URL.createObjectURL(blob);
  const bag = document.createElement("a");
  bag.href = adres;
  bag.download = ad;
  bag.click();
  setTimeout(() => URL.revokeObjectURL(adres), 60_000);
}
