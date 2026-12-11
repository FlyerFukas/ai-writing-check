"""
YZ izi (AI slop) denetimi: her turlu metin icin (makale, odev, rapor, tez, web metni, README).

Kullanim:
  py denetle.py METIN [--cikti rapor.docx|rapor.md] [--derlem derlem.json]
                      [--onceki dosya1 dosya2 ...] [--dil tr|en] [--json]

  METIN     : .docx, .pdf, .txt ya da .md
  --derlem  : derlem_kur.py ile kurulmus alan derlemi; olculer bu derlemin ceyrekleriyle kiyaslanir
  --onceki  : yazarin onceki metinleri; uslup benzerligi ve metin ortusmesi (kendi-intihal) olculur
  --json    : ham olculeri JSON olarak da yazar (Claude'un oneri yazarken kullanmasi icin)

Hicbir bulgu tek basina "bunu yapay zeka yazdi" demek degildir. Ayni paragrafta ust uste
binen isaretler duzeltme onceligini gosterir. Rapordaki 'Oncelikli paragraflar' bolumu bunu siralar.
"""
import argparse
import csv
import json
import math
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import oku, dil_bul, cumleler, bolumle, govde_al, olc, normlar  # noqa: E402
from sozluk import KELIME, KALIP, UCLU, ISLEV  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Derlem verilmezse kullanilan kaba normlar: 41 makalelik Ingilizce sosyal bilim/veri derlemi
# (ilk uygulama, 2026-11). Yalniz yol gosterir; alan derlemi kurmak her zaman daha iyi.
VARSAYILAN = {
    "en": {"ad": "genel Ingilizce akademik (41 makale, kaba)",
           "ozet": {"kelime": [154, 189, 225, 325], "cumleOrt": [22.2, 24.7, 28.5, 40], "sayi1000": [4.2, 6.2, 11.4, 30]},
           "govde": {"cumleOrt": [15.6, 20.6, 24.9, 30], "biz1000": [8.4, 14.8, 26.9, 40],
                     "temkin1000": [1.2, 4.0, 8.7, 15], "tire1000": [0.0, 0.6, 3.7, 8]}},
    "tr": {"ad": "yok (Turkce icin derlem kurun)", "ozet": {}, "govde": {}},
}


def excess_listesi():
    yol = os.path.join(KOK, "veri", "excess_words.csv")
    if not os.path.exists(yol):
        return set()
    with open(yol, encoding="utf-8") as f:
        # Listede 'this, these, were' gibi gundelik kelimeler de var; bunlar gurultu yapar.
        # Yalniz fiil/sifat/zarf ve 6+ harfli olanlari al, siradan olanlari at.
        siradan = {"across", "within", "between", "through", "research", "findings", "analysis", "conditions",
                   "address", "addresses", "showed", "including", "provide", "provides", "potential", "particularly"}
        return {r["word"] for r in csv.DictReader(f)
                if r.get("type") == "style" and r.get("part_of_speech", "")[:3] in ("ver", "adj", "adv")
                and len(r["word"]) >= 6 and r["word"] not in siradan}


def kiyas(deger, norm):
    if not norm:
        return "-"
    if deger > norm[2]:
        return "ÜSTÜNDE" + (" (en yükseğinden de)" if len(norm) > 3 and deger > norm[3] else "")
    if deger < norm[0]:
        return "ALTINDA"
    return "aralıkta"


def say(desen, t):
    return len(re.findall(desen, t, re.I))


def kelime_deseni(k):
    # Turkce kokler ekle birlikte gecer: sonda \b koyma (ornek 'katkı sağla' -> 'katkı sağlamaktadır')
    return rf"\b{re.escape(k)}" if " " in k or len(k) > 6 else rf"\b{re.escape(k)}\b"


def paragraf_puanla(govde, dil, ex):
    """Her paragrafa iz puani: A kelime x3, kalip x2, B kelime x1, uzun cumle x1, tire x1."""
    sonuc = []
    satir_no = 0
    for p in govde.split("\n"):
        satir_no += 1
        pt = p.strip()
        if len(pt.split()) < 25 or pt.startswith("#") or " | " in pt:
            continue
        isaret = []
        for k in KELIME[dil]["A"]:
            n = say(kelime_deseni(k), pt)
            isaret += [k] * n
        puan = 3 * len(isaret)
        kal = []
        for desen, ad, _ in KALIP[dil]:
            n = say(desen, pt)
            kal += [ad] * n
        puan += 2 * len(kal)
        b = sum(say(kelime_deseni(k), pt) for k in KELIME[dil]["B"])
        puan += b
        puan += sum(1 for s in cumleler(pt) if len(s.split()) > 40)
        puan += pt.count("—") + pt.count("–")
        yog = puan / max(len(pt.split()), 1) * 100
        if puan >= 3:
            sonuc.append((round(yog, 1), satir_no, pt, isaret, kal, b))
    return sorted(sonuc, key=lambda x: -x[0])


def islev_profili(t, dil):
    kel = re.findall(r"\w+", t.lower())
    n = len(kel) or 1
    c = Counter(kel)
    return [c[w] / n for w in ISLEV[dil]]


def kosinus(a, b):
    ab = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return ab / (na * nb) if na and nb else 0.0


def ngramlar(t, n=8):
    k = re.findall(r"\w+", t.lower())
    return {" ".join(k[i:i + n]) for i in range(len(k) - n + 1)}


def onceki_karsilastir(govde, dil, dosyalar):
    r = ["\n## 9. Önceki metinlerle karşılaştırma\n"]
    simdi = olc(govde, dil)
    prof = islev_profili(govde, dil)
    ng = ngramlar(govde)
    r.append("| Metin | Kelime | Cümle ort. | Tire/1000 | Temkin/1000 | Üslup benzerliği | 8-gram ortüşme |")
    r.append("|---|---|---|---|---|---|---|")
    r.append(f"| **Denetlenen** | {simdi['kelime']} | {simdi['cumleOrt']} | {simdi['tire1000']} | {simdi['temkin1000']} | - | - |")
    eski_metinler, ortak_parca = [], []
    for d in dosyalar:
        try:
            m, _ = oku(d)
        except Exception as e:  # okunamayan dosya raporu durdurmasin
            r.append(f"| {os.path.basename(d)} | okunamadı: {e} | | | | | |")
            continue
        m = govde_al(m)
        eski_metinler.append(m)
        o = olc(m, dil)
        benz = kosinus(prof, islev_profili(m, dil))
        ort = ng & ngramlar(m)
        oran = len(ort) / max(len(ng), 1) * 100
        ortak_parca += list(ort)[:3]
        r.append(f"| {os.path.basename(d)[:40]} | {o['kelime']} | {o['cumleOrt']} | {o['tire1000']} | {o['temkin1000']} | {benz:.2f} | %{oran:.1f} |")
    if eski_metinler:
        n = normlar(eski_metinler, dil)
        sapma = []
        for key, ad in [("cumleOrt", "cümle uzunluğu"), ("tire1000", "uzun tire"), ("temkin1000", "temkin dili"),
                        ("biz1000", "'biz' dili"), ("cumleSap", "cümle uzunluğu çeşitliliği")]:
            if n.get(key) and kiyas(simdi[key], n[key]) != "aralıkta":
                sapma.append(f"{ad}: {simdi[key]} (önceki metinler {n[key][0]}-{n[key][2]})")
        r.append("\n- Üslup benzerliği 1'e yakınsa (≥0,95) yazarın önceki sesine yakın; 0,90 altı belirgin üslup değişimi demektir.")
        r.append("- Önceki metinlerden sapan ölçüler: " + ("; ".join(sapma) if sapma else "yok, yazarın kendi aralığında."))
        r.append("- 8-gram örtüşme %2 üstündeyse aynı cümleler tekrar kullanılmış olabilir (kendi-intihal riski). Örnek ortak parçalar: "
                 + (" / ".join(f"'{p}'" for p in ortak_parca[:5]) or "yok"))
    return r


def denetle(metin, tablolu, dil, derlem, onceki):
    ex = excess_listesi() if dil == "en" else set()
    norm = VARSAYILAN[dil]
    if derlem:
        # Derlem yalniz ozetlerden kurulduysa govde icin kaba varsayilana dus
        govde_norm = derlem.get("norm_govde") or norm["govde"]
        ad = derlem.get("ad", "alan derlemi") + ("" if derlem.get("norm_govde") or not govde_norm else
                                                 "; gövde normları: " + norm["ad"])
        norm = {"ad": ad, "ozet": derlem.get("norm_ozet", {}), "govde": govde_norm}
    r = ["# YZ izi denetim raporu\n",
         f"Dil: **{dil}** · Kıyas derlemi: **{norm['ad']}**\n",
         "Tek bir işaret kanıt değildir. Aynı paragrafta üst üste binen işaretler düzeltme önceliğini gösterir.\n"]
    govde = govde_al(metin)
    g = olc(govde, dil)
    veri = {"dil": dil, "genel": g}

    r.append("## 1. Genel ölçüler (kaynakça hariç)\n")
    r.append("| Ölçü | Metin | Derlem (Q1 / medyan / Q3) | Durum |\n|---|---|---|---|")
    adlar = {"cumleOrt": "Ortalama cümle (kelime)", "cumleSap": "Cümle uzunluğu sapması", "biz1000": "'Biz/we' dili /1000",
             "temkin1000": "Temkin dili /1000", "tire1000": "Uzun tire /1000", "sayi1000": "Sayı /1000"}
    for key, ad in adlar.items():
        n = norm["govde"].get(key)
        r.append(f"| {ad} | {g[key]} | {' / '.join(map(str, n[:3])) if n else '-'} | {kiyas(g[key], n)} |")
    r.append(f"\n{g['kelime']} kelime, {g['cumle']} cümle, 40 kelimeyi aşan {g['uzun40']} cümle.")
    if g["cumleSap"] and g["cumleOrt"] and g["cumleSap"] / g["cumleOrt"] < 0.35:
        r.append("Cümle uzunlukları birbirine çok yakın (tekdüze ritim). İnsan metninde kısa ve uzun cümleler karışır.")
    if tablolu is not None:
        r.append(f"Tablolar dahil {len(govde_al(tablolu).split())} kelime (tablo hücreleri cümle sayılmaz).")

    bol = bolumle(metin)
    ozet = next((gv for a, gv in bol if re.match(r"(abstract|özet|öz)\b", a.lower())), None)
    if ozet:
        ozet = "\n".join(l for l in ozet.split("\n") if not re.match(r"\s*(keywords|anahtar)", l.lower()))
        o = olc(ozet, dil)
        veri["ozet"] = o
        r.append("\n## 2. Özet\n")
        for key, ad in [("kelime", "Kelime"), ("cumleOrt", "Ortalama cümle"), ("sayi1000", "Sayı /1000")]:
            n = norm["ozet"].get(key)
            r.append(f"- {ad}: **{o[key]}**" + (f" (derlem Q1 {n[0]}, medyan {n[1]}, Q3 {n[2]}, en yüksek {n[3]}) -> {kiyas(o[key], n)}" if n else ""))
        r.append(f"- 40 kelimeyi aşan cümle: {o['uzun40']}")

    r.append("\n## 3. Bölümlere göre\n")
    r.append("| Bölüm | Kelime | Cümle ort. | >40 kelime | Biz/1000 | Temkin/1000 | Tire/1000 |\n|---|---|---|---|---|---|---|")
    for a, gv in bol:
        o = olc(gv, dil)
        if o["kelime"] < 40 or re.match(r"(references|kaynak)", a.lower()):
            continue
        r.append(f"| {a[:40]} | {o['kelime']} | {o['cumleOrt']} | {o['uzun40']} | {o['biz1000']} | {o['temkin1000']} | {o['tire1000']} |")

    k = len(govde.split()) / 1000 or 1
    r.append("\n## 4. Kelime izleri\n")
    sa = Counter({w: say(kelime_deseni(w), govde) for w in KELIME[dil]["A"]})
    sb = Counter({w: say(kelime_deseni(w), govde) for w in KELIME[dil]["B"]})
    sa, sb = +sa, +sb
    r.append(f"- Güçlü işaret (her biri düzeltilmeli): {sum(sa.values())} -> " + (", ".join(f"{w} x{n}" for w, n in sa.most_common()) or "yok"))
    r.append(f"- Orta işaret: {sum(sb.values())} ({round(sum(sb.values()) / k, 1)}/1000; 15/1000 üstü mekanik ses verir) -> "
             + (", ".join(f"{w} x{n}" for w, n in sb.most_common(20)) or "yok"))
    if ex:
        sc = Counter(w for w in re.findall(r"[a-z]+", govde.lower()) if w in ex)
        sc = Counter({w: n for w, n in sc.items() if w not in sa and w not in sb})
        r.append(f"- Kobak vd. 2025 aşırı üslup kelimeleri (ek liste): {sum(sc.values())} ({round(sum(sc.values()) / k, 1)}/1000) -> "
                 + (", ".join(f"{w} x{n}" for w, n in sc.most_common(15)) or "yok"))
    veri["kelimeA"], veri["kelimeB"] = dict(sa), dict(sb)

    r.append("\n## 5. Kalıp yapılar (satır numarasıyla)\n")
    r.append("| Satır | Kalıp | Bağlam | Yerine |\n|---|---|---|---|")
    kal_say = Counter()
    for desen, ad, oneri in KALIP[dil]:
        for m in re.finditer(desen, govde, re.I):
            bas = max(0, m.start() - 45)
            baglam = govde[bas:m.end() + 25].replace("\n", " ").replace("|", "/")
            r.append(f"| {govde.count(chr(10), 0, m.start()) + 1} | {ad} | ...{baglam}... | {oneri} |")
            kal_say[ad] += 1
    if not kal_say:
        r.append("| - | Kalıp bulunmadı | | |")
    veri["kaliplar"] = dict(kal_say)

    r.append("\n## 6. Ritim\n")
    uclu = re.findall(UCLU[dil], govde)
    r.append(f"- 'A, B ve C' üçlü sayım: {len(uclu)} ({round(len(uclu) / k, 1)}/1000). 10/1000 üstü ritmi mekanikleştirir.")
    acilis = Counter(" ".join(p.strip().split(" ")[:2]) for p in govde.split("\n") if len(p.split()) > 5 and p.strip()[:1].isalpha())
    tekrar = [(a, n) for a, n in acilis.most_common(8) if n > 2]
    r.append("- Aynı iki kelimeyle başlayan paragraflar: " + (", ".join(f"'{a}' x{n}" for a, n in tekrar) or "tekrar yok"))
    kalin = sum(1 for p in govde.split("\n") if re.match(r"\s*(\*\*[^*]+\*\*|[-•*]\s)", p))
    paragraf = sum(1 for p in govde.split("\n") if len(p.split()) > 5)
    if paragraf and kalin / paragraf > 0.3:
        r.append(f"- Paragrafların %{round(kalin / paragraf * 100)}'i kalın başlık ya da madde imiyle başlıyor; düzyazıda olağan değil.")
    veri["uclu1000"] = round(len(uclu) / k, 1)

    r.append("\n## 7. Öncelikli paragraflar (işaretler üst üste biniyor)\n")
    pp = paragraf_puanla(govde, dil, ex)
    if not pp:
        r.append("- Üst üste binen işaret yok.")
    for yog, sat, pt, isaret, kal, b in pp[:8]:
        r.append(f"- **satır {sat}**, yoğunluk {yog}: " + ", ".join(filter(None, [
            ("kelime: " + ", ".join(isaret)) if isaret else "", ("kalıp: " + ", ".join(kal)) if kal else "",
            f"orta kelime x{b}" if b else ""])) + f"\n  > {pt[:260]}{'...' if len(pt) > 260 else ''}")
    veri["oncelikli"] = [{"satir": s, "yogunluk": y, "metin": p[:400]} for y, s, p, *_ in pp[:8]]

    r.append("\n## 8. En uzun cümleler (bölme adayı)\n")
    for s in sorted(cumleler(govde), key=lambda x: -len(x.split()))[:6]:
        r.append(f"- ({len(s.split())} kelime) {s[:220]}{'...' if len(s) > 220 else ''}")

    if onceki:
        r += onceki_karsilastir(govde, dil, onceki)
    return "\n".join(r), veri


def md_docx(md, yol):
    """Raporun Markdown'ini sade bir Word belgesine cevirir (baslik, madde, tablo, alinti)."""
    import docx
    d = docx.Document()
    satirlar = md.split("\n")
    i = 0
    temiz = lambda s: re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    while i < len(satirlar):
        s = satirlar[i]
        if s.startswith("|"):
            blok = []
            while i < len(satirlar) and satirlar[i].startswith("|"):
                if not re.match(r"^\|[-| ]+\|$", satirlar[i]):
                    blok.append([temiz(c.strip()) for c in satirlar[i].strip("|").split("|")])
                i += 1
            t = d.add_table(rows=len(blok), cols=max(len(b) for b in blok))
            t.style = "Table Grid"
            for ri, b in enumerate(blok):
                for ci, c in enumerate(b):
                    t.cell(ri, ci).text = c
            continue
        if s.startswith("#"):
            d.add_heading(s.lstrip("# ").strip(), level=min(s.count("#", 0, 4), 3))
        elif s.strip().startswith("> "):
            d.add_paragraph(temiz(s.strip()[2:]), style="Quote")
        elif s.startswith("- "):
            d.add_paragraph(temiz(s[2:]), style="List Bullet")
        elif s.strip():
            d.add_paragraph(temiz(s))
        i += 1
    d.save(yol)


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    ap = argparse.ArgumentParser()
    ap.add_argument("metin")
    ap.add_argument("--cikti")
    ap.add_argument("--derlem")
    ap.add_argument("--onceki", nargs="*", default=[])
    ap.add_argument("--dil", choices=["tr", "en"])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    metin, tablolu = oku(a.metin)
    dil = a.dil or dil_bul(metin)
    derlem = json.load(open(a.derlem, encoding="utf-8")) if a.derlem else None
    rapor, veri = denetle(metin, tablolu, dil, derlem, a.onceki)
    if a.cikti:
        if a.cikti.lower().endswith(".docx"):
            md_docx(rapor, a.cikti)
        else:
            open(a.cikti, "w", encoding="utf-8").write(rapor)
        print("Rapor yazıldı:", a.cikti)
        if a.json:
            jy = os.path.splitext(a.cikti)[0] + ".json"
            json.dump(veri, open(jy, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print("Ölçüler:", jy)
    else:
        print(rapor)
        if a.json:
            print(json.dumps(veri, ensure_ascii=False))


if __name__ == "__main__":
    main()
