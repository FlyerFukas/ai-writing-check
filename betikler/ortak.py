"""
Ortak araclar: dosya okuma (docx, pdf, txt, md), temizleme, dil tespiti, cumle bolme, olculer.
Diger betikler buradan alir.
"""
import re
import statistics
import sys

# ------------------------------------------------------------------ okuma

def oku(yol):
    """Dosyayi okur. (metin, tablolu) dondurur. tablolu yalniz docx icin dolu, digerlerinde None."""
    k = yol.lower()
    if k.endswith(".docx"):
        return _docx_oku(yol)
    if k.endswith(".pdf"):
        from pypdf import PdfReader
        t = "\n".join(p.extract_text() or "" for p in PdfReader(yol).pages)
        t = re.sub(r"-\n(?=[a-zçğıöşü])", "", t)
        t = re.sub(r"(?<![.!?:])\n(?=[a-zçğıöşü])", " ", t)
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
            elif stil.startswith(("list", "liste")):
                t = "- " + t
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


def uyar(mesaj):
    print("UYARI:", mesaj, file=sys.stderr)


# ------------------------------------------------------------------ temizleme

def temizle(t):
    """Olcumden once dilsel olmayan parcalari cikarir: kod bloklari, satir ici kod, LaTeX,
    tablo satirlari, HTML, URL. Satir sayisi korunur (satir numaralari bozulmasin diye)."""
    bos = lambda m: "\n" * m.group(0).count("\n")
    t = re.sub(r"```.*?```|~~~.*?~~~", bos, t, flags=re.S)
    t = re.sub(r"\$\$.*?\$\$|\\\[.*?\\\]", bos, t, flags=re.S)
    t = re.sub(r"\\\(.*?\\\)|(?<![\\\w])\$[^$\n]{1,200}\$", " ", t)
    t = re.sub(r"`[^`\n]+`", " ", t)
    t = re.sub(r"<!--.*?-->", bos, t, flags=re.S)
    t = re.sub(r"<[^>\n]{1,200}>", " ", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"https?://\S+|www\.\S+", " ", t)
    satirlar = []
    for s in t.split("\n"):
        k = s.strip()
        if k.startswith("|") or k.count(" | ") >= 1 or re.match(r"^[-=*_]{3,}$", k) or re.match(r"^\s{4,}\S", s):
            satirlar.append("")
        else:
            satirlar.append(s)
    return "\n".join(satirlar)


# ------------------------------------------------------------------ dil

TR_IPUCU = r"\b(ve|bir|bu|için|ile|olarak|olan|da|de|daha|gibi|çok|ancak|veya|ise)\b"
EN_IPUCU = r"\b(the|and|of|to|in|is|that|for|with|as|are|this|by|on)\b"


def dil_bul(t):
    tr = len(re.findall(TR_IPUCU, t, re.I)) + 3 * len(re.findall(r"[çğışöüÇĞİŞÖÜ]", t[:20000])) / 10
    en = len(re.findall(EN_IPUCU, t, re.I))
    return "tr" if tr > en else "en"


# ------------------------------------------------------------------ cumle / bolum

KISALTMA = r"\b(e\.g|i\.e|et al|vs|cf|Fig|Eq|No|vb|vd|örn|bkz|Dr|Prof|Doç|ss|yy|Mr|Mrs|Ms|St)\."


def cumleler(t):
    """Satir sonu her zaman cumle siniri. Baslik satirlari ('#') ve madde isaretleri ayiklanir."""
    sonuc = []
    for satir in temizle(t).split("\n"):
        satir = re.sub(r"\s+", " ", satir).strip()
        if not satir or satir.startswith("#"):
            continue
        satir = re.sub(r"^([-*•]|\d+[.)])\s+", "", satir)
        satir = re.sub(KISALTMA, lambda m: m.group(0).replace(".", "§"), satir)
        satir = re.sub(r"(\d)\.(\d)", r"\1§\2", satir)
        parca = re.split(r"(?<=[.!?…])\s+(?=[A-ZÇĞİÖŞÜ(\"'“‘0-9])", satir)
        sonuc += [s.replace("§", ".") for s in parca if len(s.split()) > 2]
    return sonuc


def paragraflar(t):
    """Duz metin paragraflari (baslik, liste, tablo, kod haric), (satir_no, metin) olarak."""
    sonuc = []
    for i, s in enumerate(temizle(t).split("\n"), 1):
        k = s.strip()
        if len(k.split()) >= 8 and not k.startswith("#"):
            sonuc.append((i, k))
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
    "en": r"\b(may|might|could|suggests?|appears?|likely|potentially|possibly|perhaps|indicates?)\b",
    # 'olabilirlik', 'olasılık' gibi istatistik terimleri temkin sayilmaz
    "tr": r"\b\w+(?:abil|ebil)(?!irlik|irliğ)\w*|\bolası\b|\bmuhtemel\w*|\bgörünmektedir\b|\bişaret etmektedir\b|\bdüşündürmektedir\b",
}

# Turkce 1. cogul: '-dık/-tık' + iyelik ya da cumle/cumlecik sonu. Yabanci kokenli '-tik' sifatlari
# (istatistik, matematik, kritik, pratik, etik, otantik...) disarida.
_TR_YABANCI_TIK = re.compile(r"([aeıioöuü]t[ıiuü]k|[ia]stik|ntik|ptik|taktik)$")
_TR_BIZ = re.compile(r"\b(biz|bizim|bize|bizi|bizce)\b|\b(\w+?(?:d|t)[ıiuü][kğ])(?:(?:ımız|imiz|umuz|ümüz|ça|çe)\b|(?=\s*[.,;!?]|\s+ve\b))"
                     r"|\b\w+(?:ıyoruz|iyoruz|uyoruz|üyoruz|acağız|eceğiz|abiliriz|ebiliriz|malıyız|meliyiz|ırız|iriz|uruz|ürüz)\b",
                     re.I)


def biz_say(t, dil):
    if dil == "en":
        return len(re.findall(r"\b(we|our|us|ours)\b", t, re.I))
    n = 0
    for m in _TR_BIZ.finditer(t):
        kelime = m.group(2)
        if kelime and _TR_YABANCI_TIK.search(kelime.lower()):
            continue
        n += 1
    return n


def olc(t, dil):
    t = temizle(t)
    s = cumleler(t)
    w = len(t.split()) or 1
    k = w / 1000
    sl = [len(x.split()) for x in s] or [0]
    return {
        "kelime": w, "cumle": len(s),
        "cumleOrt": round(sum(sl) / len(sl), 1),
        "cumleSap": round(statistics.pstdev(sl), 1) if len(sl) > 1 else 0.0,
        "uzun40": sum(x > 40 for x in sl),
        "biz1000": round(biz_say(t, dil) / k, 1),
        "temkin1000": round(len(re.findall(TEMKIN[dil], t, re.I)) / k, 1),
        "tire1000": round((t.count("—") + t.count("–")) / k, 1),
        "sayi1000": round(len(re.findall(r"\b\d[\d,.]*%?", t)) / k, 1),
    }


def ceyrekler(degerler):
    d = sorted(degerler)
    if not d:
        return None
    if len(d) < 4:
        return [d[0], statistics.median(d), d[-1], d[-1]]
    q = statistics.quantiles(d, n=4)
    return [round(q[0], 2), round(q[1], 2), round(q[2], 2), round(d[-1], 2)]


def normlar(metinler, dil, ek=None):
    """Bir metin listesinden ceyrek normlari: {olcu: [Q1, medyan, Q3, en yuksek]}.
    ek: metin -> {olcu: deger} donduren ek olcum fonksiyonu (ozellik.profil gibi)."""
    olcumler = []
    for t in metinler:
        if len(t.split()) <= 40:
            continue
        o = olc(t, dil)
        if ek:
            o.update(ek(t, dil))
        olcumler.append(o)
    if not olcumler:
        return {}
    return {key: ceyrekler([o[key] for o in olcumler if isinstance(o.get(key), (int, float))])
            for key in olcumler[0] if key not in ("cumle",)}
