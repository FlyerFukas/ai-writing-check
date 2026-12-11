"""
YZ izi (AI slop) denetimi: her turlu metin icin (makale, odev, rapor, tez, e-posta, web metni,
sosyal medya, oyku, README). Turkce ve Ingilizce.

Kullanim:
  py denetle.py METIN [--tur akademik|is|gundelik|web|sosyal|anlati] [--cikti rapor.docx|rapor.md]
                      [--derlem derlem.json] [--onceki dosya1 dosya2 ...] [--dil tr|en] [--json]

  --tur     : metnin dil turu; verilmezse tahmin edilir. Olculer bu ture gore yorumlanir.
  --derlem  : derlem_kur.py ile kurulmus alan derlemi; olculer derlemin ceyrekleriyle kiyaslanir
  --onceki  : yazarin onceki metinleri; uslup benzerligi ve metin ortusmesi (kendi-intihal) olculur
  --json    : ham olculeri JSON olarak da yazar

Hicbir bulgu tek basina "bunu yapay zeka yazdi" demek degildir. Ayni paragrafta ust uste binen
isaretler duzeltme onceligini gosterir.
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
from ortak import oku, dil_bul, cumleler, bolumle, govde_al, olc, normlar, temizle, paragraflar, uyar  # noqa: E402
from sozluk import KELIME, KALIP, UCLU, ISLEV  # noqa: E402
import ozellik  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Derlem verilmezse kullanilan kaba normlar: 41 makalelik Ingilizce sosyal bilim/veri derlemi
# (ilk uygulama, 2026-11). Yalniz akademik Ingilizce icin yol gosterir.
VARSAYILAN = {
    "en": {"ad": "genel İngilizce akademik (41 makale, kaba)",
           "ozet": {"kelime": [154, 189, 225, 325], "cumleOrt": [22.2, 24.7, 28.5, 40], "sayi1000": [4.2, 6.2, 11.4, 30]},
           "govde": {"cumleOrt": [15.6, 20.6, 24.9, 30], "biz1000": [8.4, 14.8, 26.9, 40],
                     "temkin1000": [1.2, 4.0, 8.7, 15], "tire1000": [0.0, 0.6, 3.7, 8]}},
    "tr": {"ad": "yok (Türkçe için derlem kurun)", "ozet": {}, "govde": {}},
}


def excess_listesi():
    yol = os.path.join(KOK, "veri", "excess_words.csv")
    if not os.path.exists(yol):
        return set()
    siradan = {"across", "within", "between", "through", "research", "findings", "analysis", "conditions",
               "address", "addresses", "showed", "including", "provide", "provides", "potential", "particularly"}
    with open(yol, encoding="utf-8") as f:
        return {r["word"] for r in csv.DictReader(f)
                if r.get("type") == "style" and r.get("part_of_speech", "")[:3] in ("ver", "adj", "adv")
                and len(r["word"]) >= 6 and r["word"] not in siradan}


def kiyas(deger, norm):
    if not norm or deger is None:
        return "-"
    if deger > norm[2]:
        return "ÜSTÜNDE" + (" (en yükseğinden de)" if len(norm) > 3 and deger > norm[3] else "")
    if deger < norm[0]:
        return "ALTINDA"
    return "aralıkta"


def say(desen, t):
    return len(re.findall(desen, t, re.I | re.M))


def kelime_deseni(k):
    # Turkce kokler ekle birlikte gecer: sonda \b koyma ('katkı sağla' -> 'katkı sağlamaktadır')
    return rf"\b{re.escape(k)}" if " " in k or len(k) > 6 else rf"\b{re.escape(k)}\b"


def tur_uyar(turler, tur):
    return turler == "*" or tur in turler.split(",")


def paragraf_puanla(govde, dil, tur):
    """Her paragrafa iz puani: A kelime x3, tur-uyumlu kalip x2, C kelime x1, B kelime x1, uzun cumle x1, tire x1."""
    sonuc = []
    for satir_no, pt in paragraflar(govde):
        if len(pt.split()) < 25:
            continue
        isaret = [k for k in KELIME[dil]["A"] for _ in range(say(kelime_deseni(k), pt))]
        puan = 3 * len(isaret)
        kal = [ad for desen, ad, _, _, turler in KALIP[dil] if tur_uyar(turler, tur) for _ in range(say(desen, pt))]
        puan += 2 * len(kal)
        b = sum(say(kelime_deseni(k), pt) for k in KELIME[dil]["B"] + KELIME[dil]["C"])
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
    k = re.findall(r"\w+", temizle(t).lower())
    return {" ".join(k[i:i + n]) for i in range(len(k) - n + 1)}


def onceki_karsilastir(govde, dil, dosyalar):
    r = ["\n## 12. Önceki metinlerle karşılaştırma\n"]
    simdi = olc(govde, dil)
    prof = islev_profili(govde, dil)
    ng = ngramlar(govde)
    r.append("| Metin | Kelime | Cümle ort. | Tire/1000 | Temkin/1000 | Üslup benzerliği | 8-gram örtüşme |")
    r.append("|---|---|---|---|---|---|---|")
    r.append(f"| **Denetlenen** | {simdi['kelime']} | {simdi['cumleOrt']} | {simdi['tire1000']} | {simdi['temkin1000']} | - | - |")
    eski_metinler, ortak_parca = [], []
    for d in dosyalar:
        if not os.path.exists(d):
            uyar(f"önceki metin bulunamadı: {d}")
            r.append(f"| {os.path.basename(d)} | BULUNAMADI | | | | | |")
            continue
        try:
            m, _ = oku(d)
        except Exception as e:  # okunamayan dosya raporu durdurmasin
            uyar(f"önceki metin okunamadı: {d}: {e}")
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


def iz_duzeyi(puan1000):
    if puan1000 < 3:
        return "DÜŞÜK"
    if puan1000 < 8:
        return "ORTA"
    return "YÜKSEK"


def denetle(metin, tablolu, dil, derlem, onceki, tur=None):
    ex = excess_listesi() if dil == "en" else set()
    norm = VARSAYILAN[dil]
    if derlem:
        govde_norm = derlem.get("norm_govde") or norm["govde"]
        ad = derlem.get("ad", "alan derlemi") + ("" if derlem.get("norm_govde") or not govde_norm else
                                                 "; gövde normları: " + norm["ad"])
        norm = {"ad": ad, "ozet": derlem.get("norm_ozet", {}), "govde": govde_norm}
    govde = govde_al(metin)
    tur_gerekce = "kullanıcı verdi"
    if not tur:
        tur, tur_gerekce = ozellik.tur_bul(govde, dil)
    if tur != "akademik" and not derlem:
        norm = {"ad": "yok (akademik olmayan tür; derlem önerilir)", "ozet": {}, "govde": {}}
    g = olc(govde, dil)
    p = ozellik.profil(govde, dil)
    k = g["kelime"] / 1000 or 1
    kp = max(k, 0.3)  # kisa metinde tek isaret puani sisirmesin: payda en az 300 kelime
    veri = {"dil": dil, "tur": tur, "genel": g, "profil": p}

    # ---- sayimlar (ozet tablo icin once hesapla)
    sa = +Counter({w: say(kelime_deseni(w), govde) for w in KELIME[dil]["A"]})
    sb = +Counter({w: say(kelime_deseni(w), govde) for w in KELIME[dil]["B"]})
    sc = +Counter({w: say(kelime_deseni(w), govde) for w in KELIME[dil]["C"]})
    kal_satir, kal_say, kal_dis = [], Counter(), Counter()
    tg = temizle(govde)
    for desen, ad, oneri, kaynak, turler in KALIP[dil]:
        for m in re.finditer(desen, tg, re.I | re.M):
            uygun = tur_uyar(turler, tur)
            bas = max(0, m.start() - 45)
            baglam = tg[bas:m.end() + 25].replace("\n", " ").replace("|", "/")
            kal_satir.append((tg.count("\n", 0, m.start()) + 1, ad + ("" if uygun else " (tür dışı)"), baglam, oneri, kaynak))
            (kal_say if uygun else kal_dis)[ad] += 1
    tekrar = ozellik.tekrar_eden_gruplar(govde, dil)
    ritim = ozellik.ritim_tekrari(govde, dil)
    sinyal = ozellik.genel_iz_sinyalleri(p, dil, ritim["paragraf"])
    tur_fark = ozellik.tur_karsilastir(p, tur)
    bicim = ozellik.bicim_izleri(govde, dil)
    antislop = ozellik.antislop_tara(govde) if dil == "en" else Counter()
    puan = (3 * sum(sa.values()) + 2 * sum(kal_say.values()) + sum(sc.values()) + 0.5 * sum(sb.values())
            + sum(antislop.values())) / kp + 1.0 * len(sinyal) + 0.5 * len(tur_fark)
    veri.update({"kelimeA": dict(sa), "kelimeB": dict(sb), "kelimeC": dict(sc), "kaliplar": dict(kal_say),
                 "tekrar": tekrar, "sinyal": [a for a, _ in sinyal], "turFark": [f[0] for f in tur_fark],
                 "bicim": bicim, "izPuani1000": round(puan, 1), "izDuzeyi": iz_duzeyi(puan)})

    r = ["# YZ izi denetim raporu\n",
         f"Dil: **{dil}** · Tür: **{ozellik.TURLER.get(tur, tur)}** ({tur_gerekce}) · Kıyas derlemi: **{norm['ad']}**\n",
         "Tek bir işaret kanıt değildir. Aynı paragrafta üst üste binen işaretler düzeltme önceliğini gösterir.\n"]

    r.append("## 0. Kısa tablo\n")
    r.append("| Gösterge | Değer |\n|---|---|")
    r.append(f"| İz düzeyi (ağırlıklı, 1000 kelimede) | **{iz_duzeyi(puan)}** ({round(puan, 1)}) |")
    r.append(f"| Güçlü işaret kelimesi | {sum(sa.values())} |")
    r.append(f"| Türe uyan kalıp | {sum(kal_say.values())} |")
    r.append(f"| Genel ritim/yapı sinyali | {len(sinyal)}: {', '.join(a for a, _ in sinyal) or 'yok'} |")
    r.append(f"| Türle uyumsuz ölçü | {len(tur_fark)}: {', '.join(ozellik.AD.get(f[0], f[0]) for f in tur_fark) or 'yok'} |")
    r.append(f"| Tekrar eden kelime grubu | {len(tekrar)} |")
    r.append(f"| Biçim izi | {len(bicim)} |")
    r.append("\nEşik: 3 altı düşük, 3-8 orta, 8 üstü yüksek. Düzey yalnız düzeltme önceliği içindir.")

    r.append("\n## 1. Genel ölçüler (kaynakça hariç)\n")
    r.append("| Ölçü | Metin | Derlem (Q1 / medyan / Q3) | Durum |\n|---|---|---|---|")
    adlar = {"cumleOrt": "Ortalama cümle (kelime)", "cumleSap": "Cümle uzunluğu sapması", "biz1000": "'Biz/we' dili /1000",
             "temkin1000": "Temkin dili /1000", "tire1000": "Uzun tire /1000", "sayi1000": "Sayı /1000"}
    for key, ad in adlar.items():
        n = norm["govde"].get(key)
        r.append(f"| {ad} | {g[key]} | {' / '.join(map(str, n[:3])) if n else '-'} | {kiyas(g[key], n)} |")
    r.append(f"\n{g['kelime']} kelime, {g['cumle']} cümle, 40 kelimeyi aşan {g['uzun40']} cümle. Kod, formül, tablo ve bağlantılar ölçüme katılmadı.")
    if tablolu is not None:
        r.append(f"Tablolar dahil {len(govde_al(tablolu).split())} kelime (tablo hücreleri cümle sayılmaz).")

    r.append("\n## 2. Dil türü profili\n")
    r.append(f"Tür: **{ozellik.TURLER.get(tur, tur)}**. Bantlar kaba yol göstericidir (Biber boyutları ve tür gözlemleri); "
             "kesin karşılaştırma için aynı türden derlem kur.\n")
    r.append("| Ölçü | Metin | Türün beklentisi | Durum |\n|---|---|---|---|")
    bant = ozellik.BANT.get(tur, {})
    for key, ad in ozellik.AD.items():
        d = p.get(key)
        if d is None:
            continue
        alt, ust = bant.get(key, (None, None))
        bek = "-" if alt is None and ust is None else f"{alt if alt is not None else ''}–{ust if ust is not None else ''}"
        durum = next((f[3] for f in tur_fark if f[0] == key), "uygun" if key in bant else "-")
        dn = (norm["govde"] or {}).get(key)
        if dn:
            durum += f"; derlem {dn[0]}-{dn[2]}: {kiyas(d, dn)}"
        r.append(f"| {ad} | {d} | {bek} | {durum} |")
    if sinyal:
        r.append("\nTürden bağımsız sinyaller:")
        for a, aciklama in sinyal:
            r.append(f"- **{a}**: {aciklama}")

    bol = bolumle(metin)
    ozet = next((gv for a, gv in bol if re.match(r"(abstract|özet|öz)\b", a.lower())), None)
    r.append("\n## 3. Özet\n")
    if ozet:
        ozet = "\n".join(l for l in ozet.split("\n") if not re.match(r"\s*(keywords|anahtar)", l.lower()))
        o = olc(ozet, dil)
        veri["ozet"] = o
        for key, ad in [("kelime", "Kelime"), ("cumleOrt", "Ortalama cümle"), ("sayi1000", "Sayı /1000")]:
            n = norm["ozet"].get(key)
            r.append(f"- {ad}: **{o[key]}**" + (f" (derlem Q1 {n[0]}, medyan {n[1]}, Q3 {n[2]}, en yüksek {n[3]}) -> {kiyas(o[key], n)}" if n else ""))
        r.append(f"- 40 kelimeyi aşan cümle: {o['uzun40']}")
    else:
        r.append("- Özet bölümü yok.")

    r.append("\n## 4. Bölümlere göre\n")
    r.append("| Bölüm | Kelime | Cümle ort. | >40 kelime | Biz/1000 | Temkin/1000 | Tire/1000 |\n|---|---|---|---|---|---|---|")
    for a, gv in bol:
        o = olc(gv, dil)
        if o["kelime"] < 40 or re.match(r"(references|kaynak)", a.lower()):
            continue
        r.append(f"| {a[:40]} | {o['kelime']} | {o['cumleOrt']} | {o['uzun40']} | {o['biz1000']} | {o['temkin1000']} | {o['tire1000']} |")

    r.append("\n## 5. Kelime izleri\n")
    r.append(f"- Güçlü işaret (her biri düzeltilmeli): {sum(sa.values())} -> " + (", ".join(f"{w} x{n}" for w, n in sa.most_common()) or "yok"))
    r.append(f"- Orta işaret: {sum(sb.values())} ({round(sum(sb.values()) / k, 1)}/1000; 15/1000 üstü mekanik ses verir) -> "
             + (", ".join(f"{w} x{n}" for w, n in sb.most_common(20)) or "yok"))
    if KELIME[dil]["C"]:
        r.append(f"- 2026 dönemi kelimeleri (Wikipedia, zayıf kanıt): {sum(sc.values())} -> " + (", ".join(f"{w} x{n}" for w, n in sc.most_common()) or "yok"))
    if ex:
        sx = Counter(w for w in re.findall(r"[a-z]+", tg.lower()) if w in ex)
        sx = Counter({w: n for w, n in sx.items() if w not in sa and w not in sb and w not in sc})
        r.append(f"- Kobak vd. 2025 aşırı üslup kelimeleri (ek liste): {sum(sx.values())} ({round(sum(sx.values()) / k, 1)}/1000) -> "
                 + (", ".join(f"{w} x{n}" for w, n in sx.most_common(15)) or "yok"))

    r.append("\n## 6. Kalıp yapılar (satır numarasıyla)\n")
    r.append("Kaynak kodları: W Wikipedia, R Reinhart, U uygulayıcı gözlemi, T Türkçe gözlem (ayrıntı KAYNAKLAR.txt).\n")
    r.append("| Satır | Kalıp | Bağlam | Yerine | Kaynak |\n|---|---|---|---|---|")
    for sat, ad, baglam, oneri, kaynak in sorted(kal_satir)[:60]:
        r.append(f"| {sat} | {ad} | ...{baglam}... | {oneri} | {kaynak} |")
    if not kal_satir:
        r.append("| - | Kalıp bulunmadı | | | |")
    if len(kal_satir) > 60:
        r.append(f"\n({len(kal_satir) - 60} kalıp daha var; JSON çıktısında tamamı.)")

    r.append("\n## 7. Tekrar eden kelime grupları ve ritim\n")
    if tekrar:
        r.append("Metin içinde tekrar eden 3-5 kelimelik gruplar (aynı ifade kalıbının dönmesi Antislop çalışmasının ana bulgusu):")
        for gr, n in tekrar:
            r.append(f"- '{gr}' x{n}")
    else:
        r.append("- Tekrar eden kelime grubu yok.")
    uclu = re.findall(UCLU[dil], tg)
    r.append(f"- 'A, B ve C' üçlü sayım: {len(uclu)} ({round(len(uclu) / k, 1)}/1000). 10/1000 üstü ritmi mekanikleştirir.")
    r.append("- Aynı iki kelimeyle başlayan cümleler: " + (", ".join(f"'{a}' x{n}" for a, n in ritim["acilis"]) or "tekrar yok"))
    if ritim["kapanisOrani"] is not None:
        r.append(f"- Özetleyici cümleyle ('Bu…', 'Overall…') kapanan paragraf payı: %{round(ritim['kapanisOrani'] * 100)}"
                 + (" (yüksek: paragraflar aynı ritimle bitiyor)" if ritim["kapanisOrani"] > 0.4 else ""))
    if antislop:
        r.append("- Antislop listesinden kalıp ifadeler (anlatı metninde önemli): " + ", ".join(f"'{a}' x{n}" for a, n in antislop.most_common(10)))

    r.append("\n## 8. Biçim izleri\n")
    r.extend(f"- {b}" for b in bicim) if bicim else r.append("- Biçim izi yok.")

    r.append("\n## 9. Öncelikli paragraflar (işaretler üst üste biniyor)\n")
    pp = paragraf_puanla(govde, dil, tur)
    if not pp:
        r.append("- Üst üste binen işaret yok.")
    for yog, sat, pt, isaret, kal, b in pp[:8]:
        r.append(f"- **satır {sat}**, yoğunluk {yog}: " + ", ".join(filter(None, [
            ("kelime: " + ", ".join(isaret)) if isaret else "", ("kalıp: " + ", ".join(kal)) if kal else "",
            f"orta kelime x{b}" if b else ""])) + f"\n  > {pt[:260]}{'...' if len(pt) > 260 else ''}")
    veri["oncelikli"] = [{"satir": s, "yogunluk": y, "metin": p_[:400]} for y, s, p_, *_ in pp[:8]]
    veri["kalipSatirlari"] = [{"satir": s, "kalip": a, "baglam": bg, "oneri": o, "kaynak": kn} for s, a, bg, o, kn in kal_satir]

    r.append("\n## 10. En uzun cümleler (bölme adayı)\n")
    for s in sorted(cumleler(govde), key=lambda x: -len(x.split()))[:6]:
        r.append(f"- ({len(s.split())} kelime) {s[:220]}{'...' if len(s) > 220 else ''}")

    if kal_dis:
        r.append("\n## 11. Tür dışı kalıplar (düşük öncelik)\n")
        r.append("- " + ", ".join(f"{a} x{n}" for a, n in kal_dis.most_common()))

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
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    ap = argparse.ArgumentParser(description="YZ izi denetimi")
    ap.add_argument("metin")
    ap.add_argument("--cikti")
    ap.add_argument("--derlem")
    ap.add_argument("--onceki", nargs="*", default=[])
    ap.add_argument("--dil", choices=["tr", "en"])
    ap.add_argument("--tur", choices=list(ozellik.TURLER), help="dil türü; verilmezse tahmin edilir")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(a.metin):
        sys.exit(f"Dosya bulunamadı: {a.metin}")
    metin, tablolu = oku(a.metin)
    dil = a.dil or dil_bul(metin)
    derlem = json.load(open(a.derlem, encoding="utf-8")) if a.derlem else None
    rapor, veri = denetle(metin, tablolu, dil, derlem, a.onceki, a.tur)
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
