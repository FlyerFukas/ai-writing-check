"""
Alan derlemi kurar: ayni turdeki yayimlanmis metinlerden olcu normlari cikarir.
denetle.py --derlem ile kullanilir.

Iki kaynak:
  1) Web (OpenAlex, anahtar gerekmez): konu sorgusuyla yayimlanmis ozetler.
       py derlem_kur.py --sorgu "web data official statistics businesses" --adet 40 --cikti derlem.json
       py derlem_kur.py --sorgu "üniversite öğrencileri burs" --dil tr --yil 2018 --cikti derlem.json
     Tercihen 2022 oncesi (--yil-ust 2022) secilirse LLM etkisinden arinmis bir taban elde edilir.
  2) Yerel klasor: dersin ornek okumalari, hocanin makaleleri, basarili eski odevler.
       py derlem_kur.py --klasor "C:/.../okumalar" --cikti derlem.json

Cikti: {"ad", "sorgu", "kayitlar":[{baslik,yil,doi,dergi}], "norm_ozet":{...}, "norm_govde":{...}}
norm_govde yalniz klasorden (tam metin) kurulursa dolar.
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import oku, normlar, dil_bul, govde_al  # noqa: E402
import ozellik  # noqa: E402


def ozet_coz(ters):
    if not ters:
        return ""
    yer = {}
    for kel, konumlar in ters.items():
        for k in konumlar:
            yer[k] = kel
    return " ".join(yer[i] for i in sorted(yer))


def openalex(sorgu, adet, dil, yil, yil_ust):
    import requests
    filtre = ["has_abstract:true", "type:article"]
    if dil:
        filtre.append(f"language:{dil}")
    if yil:
        filtre.append(f"from_publication_date:{yil}-01-01")
    if yil_ust:
        filtre.append(f"to_publication_date:{yil_ust}-12-31")
    p = {"search": sorgu, "filter": ",".join(filtre), "per-page": min(adet, 100),
         "sort": "relevance_score:desc", "mailto": "yz-iz-denetimi@example.org"}
    j = requests.get("https://api.openalex.org/works", params=p, timeout=60).json()
    kayit = []
    for w in j.get("results", []):
        oz = ozet_coz(w.get("abstract_inverted_index"))
        if len(oz.split()) < 60:
            continue
        kayit.append({"baslik": w.get("title"), "yil": w.get("publication_year"), "doi": w.get("doi"),
                      "dergi": ((w.get("primary_location") or {}).get("source") or {}).get("display_name"),
                      "atif": w.get("cited_by_count"), "ozet": oz})
    return kayit


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    ap = argparse.ArgumentParser()
    ap.add_argument("--sorgu")
    ap.add_argument("--klasor")
    ap.add_argument("--adet", type=int, default=40)
    ap.add_argument("--dil", choices=["tr", "en"])
    ap.add_argument("--yil", type=int)
    ap.add_argument("--yil-ust", type=int)
    ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    out = {"ad": "", "sorgu": a.sorgu, "kayitlar": [], "norm_ozet": {}, "norm_govde": {}}
    if a.sorgu:
        k = openalex(a.sorgu, a.adet, a.dil, a.yil, a.yil_ust)
        dil = a.dil or dil_bul(" ".join(x["ozet"] for x in k[:5])) if k else (a.dil or "en")
        out["kayitlar"] = k
        out["norm_ozet"] = normlar([x["ozet"] for x in k], dil, ek=ozellik.profil)
        out["ad"] = f"OpenAlex: '{a.sorgu}' ({len(k)} özet)"
        print(f"{len(k)} özet alındı.")
    if a.klasor:
        dosyalar = [f for f in glob.glob(os.path.join(a.klasor, "**", "*"), recursive=True)
                    if f.lower().endswith((".docx", ".pdf", ".txt", ".md"))]
        metinler = []
        for f in dosyalar:
            try:
                metinler.append(govde_al(oku(f)[0]))
                out["kayitlar"].append({"baslik": os.path.basename(f), "yol": f})
            except Exception as e:
                print("Okunamadı:", f, e)
        dil = a.dil or (dil_bul(" ".join(metinler)[:20000]) if metinler else "en")
        out["norm_govde"] = normlar(metinler, dil, ek=ozellik.profil)
        out["ad"] = (out["ad"] + " + " if out["ad"] else "") + f"yerel {len(metinler)} tam metin"
        print(f"{len(metinler)} tam metin okundu.")
    if a.sorgu is None and a.klasor is None:
        sys.exit("--sorgu ya da --klasor verin.")
    if a.klasor and not os.path.isdir(a.klasor):
        sys.exit(f"Klasör bulunamadı: {a.klasor}")
    if not out["kayitlar"]:
        sys.exit("Derlem boş: sorguyu genişletin ya da klasörü kontrol edin.")
    json.dump(out, open(a.cikti, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Derlem yazıldı:", a.cikti)
    for b, n in (("Özet", out["norm_ozet"]), ("Gövde", out["norm_govde"])):
        if n:
            print(b, "normları (Q1/medyan/Q3/en yüksek):", {k: v for k, v in n.items()})


if __name__ == "__main__":
    main()
