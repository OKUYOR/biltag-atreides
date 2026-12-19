"use client";

import Link from "next/link";
import type { Ogrenci } from "@/api/tipler";
import { Simge } from "./Simge";

export function OgrenciSecimi({ ogrenciler, secili, degistir, baslik = "Hangi öğrenciler için?" }: {
  ogrenciler: Ogrenci[];
  secili: string[];
  degistir: (yeni: string[]) => void;
  baslik?: string;
}) {
  return (
    <fieldset className="min-w-0">
      <legend className="text-[15px] font-semibold">{baslik}</legend>
      {ogrenciler.length === 0
        ? <p className="mt-2">Henüz öğrenci yok. <Link href="/ogrenciler" className="font-semibold underline">Önce öğrenci ekleyin</Link>.</p>
        : <p className="mt-1 text-xs font-medium text-ikincil">{secili.length} öğrenci seçildi</p>}
      <ul className="mt-2 grid grid-cols-[repeat(auto-fill,minmax(min(180px,100%),1fr))] gap-2.5">
        {ogrenciler.map((o) => (
          <li key={o.id} className="min-w-0">
            <label className="flex min-h-11 cursor-pointer items-center gap-2 rounded-[10px] border border-cizgi bg-yuzey px-[11px] py-2 text-[13px] font-semibold has-checked:bg-birincil-zemin has-focus-visible:outline-3 has-focus-visible:outline-birincil">
              <input
                type="checkbox"
                className="peer sr-only"
                checked={secili.includes(o.id)}
                onChange={(olay) =>
                  degistir(olay.target.checked ? [...secili, o.id] : secili.filter((id) => id !== o.id))}
              />
              <span aria-hidden className="grid size-[17px] shrink-0 place-items-center rounded border border-cizgi-guclu text-transparent peer-checked:border-birincil peer-checked:bg-birincil peer-checked:text-birincil-ustu">
                <Simge ad="tik-kutu" />
              </span>
              <span className="min-w-0 grow wrap-anywhere">{o.ad}</span>
            </label>
          </li>
        ))}
      </ul>
    </fieldset>
  );
}
