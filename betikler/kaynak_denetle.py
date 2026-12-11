"""
Kaynakca denetimi: metin ici atiflar ile kaynakca listesini iki yonde eslestirir,
--doi ile her DOI'yi Crossref'te dogrular (uydurma ya da yanlis DOI, YZ metinlerinin en agir izidir).

  py kaynak_denetle.py metin.docx
  py kaynak_denetle.py metin.docx --doi
Yazar-yil (APA benzeri) kaynakcalar icindir. Numarali ([1]) kaynakcada yalniz DOI kontrolu anlamlidir.
"""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import oku, KAYNAKCA  # noqa: E402

n = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())


def ayir(metin):
    parca = KAYNAKCA.split(metin)
    govde, kay = parca[0], parca[-1] if len(parca) > 1 else ""
    kay = re.split(r"^#+ ", kay, flags=re.M)[0]
    refs = [l.strip() for l in kay.split("\n") if len(l.strip()) > 25]
    return govde, refs


def anahtar(ref):
    ad = re.split(r"[,.(]", ref)[0].strip()
    ad = ad.split()[-1] if ad.split() else ad
    yil = re.search(r"\((\d{4}[a-z]?|n\.d\.|t\.y\.)", ref) or re.search(r"\b(19|20)\d{2}[a-z]?\b", ref)
    return ad, (yil.group(1) if yil and yil.lastindex else (yil.group(0) if yil else ""))


def atif_var(govde, ad, yil):
    yil4 = yil[:4] if yil[:1].isdigit() else yil
    return any(yil4 in govde[m.start():m.start() + 160] for m in re.finditer(re.escape(ad), govde))


def main():
    import argparse
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    ap = argparse.ArgumentParser(description="Kaynakça ve DOI denetimi")
    ap.add_argument("metin")
    ap.add_argument("--doi", action="store_true", help="her DOI'yi Crossref'te doğrula")
    a = ap.parse_args()
    if not os.path.exists(a.metin):
        sys.exit(f"Dosya bulunamadı: {a.metin}")
    metin, tablolu = oku(a.metin)
    t = (tablolu or metin).replace("’", "'").replace("‘", "'")
    govde, refs = ayir(t)
    print(f"Kaynak sayısı: {len(refs)}")
    if not refs:
        print("Kaynakça başlığı bulunamadı (References / Kaynakça).")
        return
    yazar_yil = [r for r in refs if not re.match(r"^\[?\d+[\].]", r)]
    if yazar_yil:
        atifsiz = [r[:100] for r in yazar_yil if not atif_var(govde, *anahtar(r))]
        print(f"Metinde atıf almayan kaynak: {len(atifsiz)}")
        for x in atifsiz:
            print("  -", x)
    if a.doi:
        import requests
        dois = [(r, re.search(r"(10\.\d{4,9}/[^\s,;]+)", r)) for r in refs]
        dois = [(r, m.group(1).rstrip(".)")) for r, m in dois if m]
        sorun = []
        for r, d in dois:
            try:
                j = requests.get("https://api.crossref.org/works/" + d, headers={"User-Agent": "yz-iz-denetimi/1.0"}, timeout=40)
            except Exception as e:
                sorun.append(f"ERİŞİLEMEDİ {d}: {e}")
                continue
            if j.status_code != 200:
                if requests.head("https://doi.org/" + d, allow_redirects=False, timeout=40).status_code not in (301, 302, 303):
                    sorun.append(f"ÇÖZÜLMÜYOR (uydurma olabilir) {d}")
                continue
            w = j.json()["message"]
            bas = (w.get("title") or [""])[0]
            if n(bas)[:40] not in n(r):
                sorun.append(f"BAŞLIK UYUŞMUYOR {d}: DOI'nin gerçek başlığı '{bas[:90]}'")
            time.sleep(0.1)
        print(f"DOI sayısı: {len(dois)}, sorunlu: {len(sorun)}")
        for s in sorun:
            print("  -", s)
        dois_yok = [r[:90] for r in refs if not re.search(r"10\.\d{4,9}/", r)]
        if dois_yok:
            print(f"DOI'siz kaynak: {len(dois_yok)} (bunların varlığını web aramasıyla doğrula)")


if __name__ == "__main__":
    main()
