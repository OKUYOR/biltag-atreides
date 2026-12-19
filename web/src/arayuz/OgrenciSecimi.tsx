"use client";

import Link from "next/link";
import type { Ogrenci } from "@/api/tipler";

export function OgrenciSecimi({ ogrenciler, secili, degistir }: {
  ogrenciler: Ogrenci[];
  secili: string[];
  degistir: (yeni: string[]) => void;
}) {
  return (
    <fieldset>
      <legend className="font-bold">Hangi öğrenciler için?</legend>
      {ogrenciler.length === 0 && <p className="mt-2">Henüz öğrenci yok. <Link href="/ogrenciler" className="text-birincil underline">Önce öğrenci ekleyin</Link>.</p>}
      <ul className="mt-2 divide-y divide-cizgi border-y border-cizgi">
        {ogrenciler.map((o) => (
          <li key={o.id}>
            <label className="flex cursor-pointer items-center gap-4 py-3">
              <input
                type="checkbox"
                className="size-6 shrink-0 accent-birincil"
                checked={secili.includes(o.id)}
                onChange={(olay) =>
                  degistir(olay.target.checked ? [...secili, o.id] : secili.filter((id) => id !== o.id))}
              />
              <span className="min-w-0 grow wrap-anywhere">{o.ad}</span>
              <span className="shrink-0 text-base text-ikincil">{o.sinif}. sınıf</span>
            </label>
          </li>
        ))}
      </ul>
    </fieldset>
  );
}
