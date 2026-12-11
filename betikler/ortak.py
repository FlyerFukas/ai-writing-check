"""
Ortak araclar: dosya okuma (docx, pdf, txt, md), dil tespiti, cumle bolme, olculer.
Diger betikler buradan alir.
"""
import re
import statistics

# ------------------------------------------------------------------ okuma

def oku(yol):
    """Dosyayi okur. (metin, tablolu) dondurur. tablolu yalniz docx icin dolu, digerlerinde None.
    docx basliklari '#' ile isaretlenir; tablo hucreleri ' | ' ile birlesir."""
    k = yol.lower()
    if k.endswith(".docx"):
        return _docx_oku(yol)
    if k.endswith(".pdf"):
        from pypdf import PdfReader
        sayfalar = [p.extract_text() or "" for p in PdfReader(yol).pages]
        t = "\n".join(sayfalar)
        t = re.sub(r"-\n(?=[a-zçğıöşü])", "", t)          # satir sonu hece bolmesi
        t = re.sub(r"(?<![.!?:])\n(?=[a-zçğıöşü])", " ", t)  # paragraf ici satir kirilmasi
        return t, None
    with open(yol, encoding="utf-8", errors="replace") as f:
        return f.read(), None


def _docx_oku(yol):
    import docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    d = docx.Document(yol)
    haric, dahil = [], []
    for el in d.element.body.iterchildren():
        etiket = el.tag.split("}")[-1]
        if etiket == "p":
            par = Paragraph(el, d)
            t = par.text.strip()
            if not t:
                continue
            stil = (par.style.name if par.style is not None else "").lower()
            if stil.startswith(("heading", "başlık", "baslik")) or stil == "title":
                sev = re.findall(r"\d", stil)
                t = "#" * (int(sev[0]) if sev else 1) + " " + t
            haric.append(t)
            dahil.append(t)
        elif etiket == "tbl":
            for satir in Table(el, d).rows:
                hucreler = []
                for h in satir.cells:
                    ht = h.text.strip()
                    if ht and (not hucreler or hucreler[-1] != ht):
                        hucreler.append(ht)
                if hucreler:
                    dahil.append(" | ".join(hucreler))
    return "\n".join(haric) + "\n", "\n".join(dahil) + "\n"


# ------------------------------------------------------------------ dil

TR_IPUCU = r"\b(ve|bir|bu|için|ile|olarak|olan|da|de|daha|gibi|çok|ancak|veya|ise)\b"
EN_IPUCU = r"\b(the|and|of|to|in|is|that|for|with|as|are|this|by|on)\b"


def dil_bul(t):
    tr = len(re.findall(TR_IPUCU, t, re.I)) + 3 * len(re.findall(r"[çğışöüÇĞİŞÖÜ]", t[:20000])) / 10
    en = len(re.findall(EN_IPUCU, t, re.I))
    return "tr" if tr > en else "en"


# ------------------------------------------------------------------ cumle / bolum

KISALTMA = r"\b(e\.g|i\.e|et al|vs|cf|Fig|Eq|No|vb|vd|örn|bkz|Dr|Prof|Doç|s|ss|yy)\."


def cumleler(t):
    """Satir sonu her zaman cumle siniri. Baslik satirlari ('#') atlanir."""
    sonuc = []
    for satir in t.split("\n"):
        satir = re.sub(r"\s+", " ", satir).strip()
        if not satir or satir.startswith("#") or " | " in satir:
            continue
        satir = re.sub(KISALTMA, lambda m: m.group(0).replace(".", "§"), satir)
        parca = re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ(\"'“])", satir)
        sonuc += [s.replace("§", ".") for s in parca if len(s.split()) > 2]
    return sonuc


BOLUM_ADLARI = (r"Abstract|Introduction|Background|Related [Ww]ork|Literature [Rr]eview|Data|Methods?|"
                r"Methodology|Materials and [Mm]ethods|Results|Discussion|Limitations|Conclusions?|"
                r"References|Keywords|Özet|Öz|Giriş|Kuramsal Çerçeve|Literatür|Alanyazın|Yöntem|"
                r"Gereç ve Yöntem|Veri|Bulgular|Tartışma|Sonuç|Sonuçlar|Sınırlılıklar|Kaynakça|"
                r"Kaynaklar|Anahtar [Kk]elimeler")


def bolumle(metin):
    desen = re.compile(rf"^(#+\s*.+|(\d+(\.\d+)*\.?\s+)?({BOLUM_ADLARI})[^\n]{{0,60}})\s*$", re.M)
    parca, son, ad = [], 0, "Başlangıç"
    for m in desen.finditer(metin):
        parca.append((ad, metin[son:m.start()]))
        ad, son = m.group(1).strip("# ").strip(), m.end()
    parca.append((ad, metin[son:]))
    return [(a, g) for a, g in parca if g.strip()]


KAYNAKCA = re.compile(r"^\s*#*\s*(\d+\.?\s*)?(References|Bibliography|Kaynakça|Kaynaklar)\s*$", re.M | re.I)


def govde_al(metin):
    return KAYNAKCA.split(metin)[0]


# ------------------------------------------------------------------ olculer

TEMKIN = {
    "en": r"\b(may|might|could|suggests?|appears?|likely|potentially|possibly|indicates?)\b",
    "tr": r"(\w+(abil|ebil)\w*|\bolası\b|\bmuhtemel\w*|\bgörünmektedir\b|\bişaret etmektedir\b|\bdüşündürmektedir\b)",
}
BIZ = {"en": r"\b(we|our|us)\b",
       "tr": r"\b(biz|bizim|\w+(dık|dik|duk|dük|tık|tik|tuk|tük)(ımız|imiz|umuz|ümüz)?\b|\w+(ıyoruz|iyoruz|uyoruz|üyoruz|ırız|iriz))"}


def olc(t, dil):
    s = cumleler(t)
    w = len(t.split()) or 1
    k = w / 1000
    sl = [len(x.split()) for x in s] or [0]
    return {
        "kelime": w, "cumle": len(s),
        "cumleOrt": round(sum(sl) / len(sl), 1),
        "cumleSap": round(statistics.pstdev(sl), 1) if len(sl) > 1 else 0.0,
        "uzun40": sum(x > 40 for x in sl),
        "biz1000": round(len(re.findall(BIZ[dil], t, re.I)) / k, 1),
        "temkin1000": round(len(re.findall(TEMKIN[dil], t, re.I)) / k, 1),
        "tire1000": round((t.count("—") + t.count("–")) / k, 1),
        "sayi1000": round(len(re.findall(r"\b\d[\d,.]*%?", t)) / k, 1),
    }


def ceyrekler(degerler):
    d = sorted(degerler)
    if len(d) < 4:
        return [d[0], statistics.median(d), d[-1], d[-1]] if d else None
    q = statistics.quantiles(d, n=4)
    return [round(q[0], 1), round(q[1], 1), round(q[2], 1), round(d[-1], 1)]


def normlar(metinler, dil):
    """Bir metin listesinden ceyrek normlari: {olcu: [Q1, medyan, Q3, en yuksek]}."""
    olcumler = [olc(t, dil) for t in metinler if len(t.split()) > 40]
    if not olcumler:
        return {}
    return {key: ceyrekler([o[key] for o in olcumler])
            for key in ["kelime", "cumleOrt", "cumleSap", "biz1000", "temkin1000", "tire1000", "sayi1000"]}
