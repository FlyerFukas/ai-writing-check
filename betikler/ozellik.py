"""
Dil turu (register) profili, ritim, sozcuk cesitliligi, tekrar eden kelime gruplari ve bicim izleri.

Dayanak:
  - Biber (1988) ve Nieth vd. 2026 (register-aware degerlendirme): ayni ozellik farkli turde farkli
    beklenir. Bu yuzden olculer metnin turune gore yorumlanir.
  - Munoz-Ortiz vd. 2023: insan metninde cumle uzunlugu daha dagınık, sozcuk cesitliligi daha fazla.
  - Kendro vd. 2025: LLM sozcuk cesitliligi insandan farkli (yeni modellerde bazen daha yuksek);
    bu yuzden MATTR yalniz derlemle kiyaslanir, tek basina iz sayilmaz.
  - Wikipedia 2026 donemi notu: 8-20 kelimelik siki cumle bandi, kisa ve esit cumleler.
  - Paech vd. 2025 Antislop: tekrar eden kalip ifadeler.
Bantlar kaba yol gostericidir; alan derlemi (derlem_kur.py) her zaman daha iyidir.
"""
import os
import re
import statistics
from collections import Counter

from ortak import temizle, cumleler, paragraflar
from sozluk import INSAN, ISLEV

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TURLER = {
    "akademik": "Akademik (makale, tez, ödev, rapor)",
    "teknik": "Teknik belge (README, kılavuz, API belgesi, ders notu)",
    "is": "İş ve profesyonel (e-posta, rapor, teklif, sunum notu)",
    "gundelik": "Gündelik (mesaj, blog, kişisel yazı)",
    "web": "Web ve pazarlama (site metni, ürün tanıtımı)",
    "sosyal": "Sosyal medya (LinkedIn, X, Instagram)",
    "anlati": "Anlatı ve yaratıcı yazı (öykü, deneme)",
}

# (olcu, alt, ust) kaba beklenti bantlari; None sinirsiz. Deger bant disindaysa turle uyumsuz sayilir.
BANT = {
    "akademik": {"cumleOrt": (16, 30), "kisaltma1000": (None, 2), "ikinci1000": (None, 3), "soru1000": (None, 2),
                 "unlem1000": (None, 0.5), "cumleCV": (0.35, None)},
    "teknik": {"cumleOrt": (8, 24), "cumleCV": (0.35, None), "unlem1000": (None, 1), "mektedir1000": (None, 6)},
    "is": {"cumleOrt": (10, 24), "ikinci1000": (5, None), "unlem1000": (None, 4), "cumleCV": (0.35, None)},
    "gundelik": {"cumleOrt": (6, 18), "birinci1000": (10, None), "insan1000": (3, None), "cumleCV": (0.45, None),
                 "mektedir1000": (None, 3)},
    "web": {"cumleOrt": (8, 20), "ikinci1000": (8, None), "cumleCV": (0.35, None)},
    "sosyal": {"cumleOrt": (5, 18), "birinci1000": (8, None), "cumleCV": (0.4, None), "mektedir1000": (None, 2)},
    "anlati": {"cumleCV": (0.5, None), "mektedir1000": (None, 2)},
}

AD = {
    "cumleOrt": "Ortalama cümle (kelime)", "cumleCV": "Cümle uzunluğu çeşitliliği (CV)",
    "ortaBant": "8-20 kelimelik cümle payı", "kisaCumle": "8 kelimeden kısa cümle payı",
    "paragrafCV": "Paragraf uzunluğu çeşitliliği (CV)", "mattr": "Sözcük çeşitliliği (MATTR-50)",
    "kisaltma1000": "Kısaltma/konuşma eki /1000", "birinci1000": "1. kişi /1000", "ikinci1000": "2. kişi (sen/siz/you) /1000",
    "soru1000": "Soru /1000", "unlem1000": "Ünlem /1000", "adlastirma1000": "Adlaştırma /1000",
    "edilgen1000": "Edilgen (yaklaşık) /1000", "sonekCumle1000": "Cümle sonu ', -ing / -arak' /1000",
    "mektedir1000": "'-mektedir/-maktadır' /1000", "insan1000": "İnsan yazısı işaretleri /1000",
}

BIRINCI = {"en": r"\b(I|me|my|mine|we|us|our|ours)\b",
           "tr": r"\b(ben|benim|bana|beni|bence|biz|bizim|bize|bizi)\b|\b\w+(ıyorum|iyorum|uyorum|üyorum|acağım|eceğim|dım|dim|dum|düm|tım|tim|tum|tüm)\b"}
_TR_ISIM_TIM = re.compile(r"[aeıioöuü]t[ıiuü]m$")  # egitim, uretim, yonetim: gecmis zaman degil
IKINCI = {"en": r"\b(you|your|yours|yourself)\b", "tr": r"\b(sen|senin|sana|seni|siz|sizin|size|sizi)\b|\b\w+(sınız|siniz|sunuz|sünüz|ınız|iniz|unuz|ünüz)\b"}
ADLASTIRMA = {"en": r"\b\w{3,}(tion|tions|ment|ments|ness|ity|ities|ance|ances|ence|ences)\b",
              "tr": r"\b\w{2,}(ması|mesi|masının|mesinin|masına|mesine|masını|mesini|masında|mesinde|mak|mek)\b"}
EDILGEN = {"en": r"\b(is|are|was|were|be|been|being)\s+(\w+ly\s+)?\w+(ed|en)\b",
           "tr": r"\b\w+(ıl|il|ul|ül)(dı|di|du|dü|mış|miş|muş|müş|ır|ir|ur|ür|maktadır|mektedir|abilir|ebilir|acak|ecek|ması|mesi)\w*"}
SONEK = {"en": r", \w+ing\b", "tr": r", \w+(arak|erek)\b"}


def _say(desen, t, bayrak=re.I):
    return len(re.findall(desen, t, bayrak))


def birinci_say(t, dil):
    if dil == "en":
        return _say(BIRINCI["en"], t, re.NOFLAG)
    return sum(1 for m in re.finditer(BIRINCI["tr"], t, re.I) if not _TR_ISIM_TIM.search(m.group(0).lower()))


def mattr(t, pencere=50):
    k = re.findall(r"\w+", t.lower())
    if len(k) < pencere:
        return round(len(set(k)) / max(len(k), 1), 3)
    oran = [len(set(k[i:i + pencere])) / pencere for i in range(0, len(k) - pencere + 1, 5)]
    return round(sum(oran) / len(oran), 3)


def profil(t, dil):
    """Turden bagimsiz ham ozellikler (1000 kelimede ya da oran)."""
    t = temizle(t)
    w = len(t.split()) or 1
    k = w / 1000
    s = cumleler(t)
    sl = [len(x.split()) for x in s] or [0]
    ort = sum(sl) / len(sl)
    pl = [len(p.split()) for _, p in paragraflar(t)]
    insan = sum(_say(d, t, re.I | re.M) for d in INSAN[dil].values())
    return {
        "cumleOrt": round(ort, 1),
        "cumleCV": round(statistics.pstdev(sl) / ort, 2) if len(sl) > 1 and ort else 0.0,
        "ortaBant": round(sum(8 <= x <= 20 for x in sl) / len(sl), 2),
        "kisaCumle": round(sum(x < 8 for x in sl) / len(sl), 2),
        "paragrafCV": round(statistics.pstdev(pl) / (sum(pl) / len(pl)), 2) if len(pl) > 2 else None,
        "mattr": mattr(t),
        "kisaltma1000": round(_say(INSAN[dil]["kisaltma"], t) / k, 1),
        "birinci1000": round(birinci_say(t, dil) / k, 1),
        "ikinci1000": round(_say(IKINCI[dil], t) / k, 1),
        "soru1000": round(t.count("?") / k, 1),
        "unlem1000": round(t.count("!") / k, 1),
        "adlastirma1000": round(_say(ADLASTIRMA[dil], t) / k, 1),
        "edilgen1000": round(_say(EDILGEN[dil], t) / k, 1),
        "sonekCumle1000": round(_say(SONEK[dil], t) / k, 1),
        "mektedir1000": round(_say(r"\w+(maktadır|mektedir|maktadırlar|mektedirler)\b", t) / k, 1) if dil == "tr" else 0.0,
        "insan1000": round(insan / k, 1),
    }


def tur_bul(metin, dil):
    """Metnin turunu kaba olarak tahmin eder. (tur, gerekce)"""
    t = temizle(metin)
    w = len(t.split()) or 1
    p = profil(metin, dil)
    puan = Counter()
    if re.search(r"\b(abstract|introduction|methods?|results|discussion|references|keywords|özet|giriş|kaynakça|anahtar kelimeler|yöntem|bulgular|tartışma)\b", metin, re.I):
        puan["akademik"] += 3
    puan["akademik"] += min(len(re.findall(r"\([A-ZÇĞİÖŞÜ][\w-]+(?: et al\.| vd\.| ve [A-Z]\w+)?,? \d{4}[a-z]?\)", metin)), 6)
    kod = len(re.findall(r"^```", metin, re.M)) // 2 + len(re.findall(r"`[^`\n]+`", metin)) // 4
    if kod or re.search(r"\b(install|kurulum|usage|kullanım|parametre|fonksiyon|function|npm|pip|git clone|library\()\b", t, re.I):
        puan["teknik"] += 2 + min(kod, 3)
    if re.search(r"^(dear|hi|hello|sayın|merhaba|selam)\b|\b(best regards|kind regards|saygılarımla|iyi çalışmalar)\b", t, re.I | re.M):
        puan["is"] += 4
    if re.search(r"\b(toplantı|teklif|müşteri|proje takvimi|meeting|proposal|client|deadline|stakeholder)\b", t, re.I):
        puan["is"] += 1
    if re.search(r"#\w+", metin) and not re.search(r"^#+\s", metin, re.M) or re.search(r"\b(linkedin|takipçi|follower)\b", t, re.I):
        puan["sosyal"] += 3
    if re.search(r"\b(keşfedin|hemen (al|başla|dene)|sepete|ücretsiz dene|get started|sign up|buy now|learn more|try (it )?free)\b", t, re.I):
        puan["web"] += 3
    if p["ikinci1000"] > 15:
        puan["web"] += 1
        puan["is"] += 1
    if t.count("“") + t.count('"') > w / 60 and p["birinci1000"] > 5:
        puan["anlati"] += 2
    if p["kisaltma1000"] > 10 or p["insan1000"] > 6 or (p["birinci1000"] > 20 and p["soru1000"] > 3):
        puan["gundelik"] += 2
    if not puan:
        return ("akademik" if p["cumleOrt"] > 18 else "gundelik"), "belirgin ipucu yok, cümle uzunluğuna göre"
    tur, _ = puan.most_common(1)[0]
    return tur, ", ".join(f"{a}:{b}" for a, b in puan.most_common(3))


def tur_karsilastir(p, tur):
    """Profil degerlerini turun bandiyla kiyaslar. [(olcu, deger, bant, yorum)]"""
    sonuc = []
    for olcu, (alt, ust) in BANT.get(tur, {}).items():
        d = p.get(olcu)
        if d is None:
            continue
        if alt is not None and d < alt:
            sonuc.append((olcu, d, (alt, ust), "beklenenden DÜŞÜK"))
        elif ust is not None and d > ust:
            sonuc.append((olcu, d, (alt, ust), "beklenenden YÜKSEK"))
    return sonuc


def genel_iz_sinyalleri(p, dil, paragraf_sayisi):
    """Turden bagimsiz LLM sinyalleri (kanit dayanakli). [(ad, aciklama)]"""
    s = []
    if p["cumleCV"] and p["cumleCV"] < 0.35:
        s.append(("Tekdüze cümle ritmi", f"Cümle uzunluğu çeşitliliği {p['cumleCV']}; insan metninde genelde 0,45 üstü (Muñoz-Ortiz vd. 2023)."))
    if p["ortaBant"] > 0.75:
        s.append(("Sıkı 8-20 kelime bandı", f"Cümlelerin %{round(p['ortaBant'] * 100)}'i 8-20 kelime arasında; 2026 model çıktısının bilinen izi (Wikipedia)."))
    if p["paragrafCV"] is not None and paragraf_sayisi >= 6 and p["paragrafCV"] < 0.25:
        s.append(("Eşit boylu paragraflar", f"Paragraf uzunluğu çeşitliliği {p['paragrafCV']}; paragraflar neredeyse aynı boyda."))
    if p["sonekCumle1000"] > 4:
        s.append(("Cümle sonu sıfat-fiil eki", f"{p['sonekCumle1000']}/1000; Reinhart vd. 2025'e göre talimatlı modeller bunu insandan 2-5 kat fazla kullanır."))
    if dil == "tr" and p["mektedir1000"] > 15:
        s.append(("'-mektedir' yığılması", f"{p['mektedir1000']}/1000; akademik Türkçede bile cümlelerin çoğu '-mektedir' ile bitmez."))
    return s


# ------------------------------------------------------------------ tekrar

# Kalip ifadeler fiil, zamir ya da baglac tasir; 'the source layer' gibi ad obekleri terimdir.
KALIP_KELIME = {
    "en": set("is are was were be been being has have had can could will would may might it this these that we they "
              "not but rather than also while both only just more most very such its their our plays serves allows".split()),
    "tr": set("değil olarak olan olduğu bu bu da şu ise ancak ama gibi daha çok en hem ki kadar sadece yalnızca "
              "önemli büyük oldukça sağlar sağlamaktadır göstermektedir bulunmaktadır yer".split()),
}


def tekrar_eden_gruplar(metin, dil, n_aralik=(3, 6), en_az=3, ust=12):
    """Metin icinde tekrar eden 3-5 kelimelik KALIP ifadeler. Terimler ayiklanir: gruptaki tum
    icerik kelimeleri metnin en sik 40 icerik kelimesindense (ör. 'the report sample',
    'esch sur alzette') bu bir terimdir, kalip degil. Islev kelimesi icermeyen gruplar da terim sayilir."""
    t = temizle(metin).lower()
    kel = re.findall(r"[a-zçğıöşüâîû']+", t)
    islev = set(ISLEV[dil]) | ({"a", "an", "to", "of", "in", "on", "for", "by", "as", "at", "with"} if dil == "en" else {"bir", "ve", "ile", "için"})
    icerik = Counter(w for w in kel if w not in islev and len(w) > 2)
    terim = {w for w, _ in icerik.most_common(40)}
    sayac = {}
    for n in range(n_aralik[0], n_aralik[1]):
        c = Counter(" ".join(kel[i:i + n]) for i in range(len(kel) - n + 1))
        for g, adet in c.items():
            parca = g.split()
            ic = [p for p in parca if p not in islev]
            if adet < (en_az if n < 5 else 2) or len(ic) < 2:
                continue
            if all(p in terim for p in ic) or not any(p in KALIP_KELIME[dil] for p in parca):
                continue
            sayac[g] = adet
    secili = []
    for g, adet in sorted(sayac.items(), key=lambda x: (-len(x[0].split()), -x[1])):
        if any(g in s and adet <= sayac[s] + 1 for s, _ in secili):
            continue
        secili.append((g, adet))
    return sorted(secili, key=lambda x: -x[1] * len(x[0].split()))[:ust]


KAPANIS = {"en": r"^(This|These|Overall|Ultimately|In short|Together|Such|Thus|Taken together)\b",
           "tr": r"^(Bu|Böylece|Sonuç olarak|Kısacası|Dolayısıyla|Bu da|Tüm bunlar|Özetle)\b"}


def ritim_tekrari(metin, dil):
    """Cumle acilislari ve paragraf kapanislari. dict"""
    s = cumleler(metin)
    acilis = Counter(" ".join(x.split()[:2]) for x in s if len(x.split()) > 3)
    tekrar_acilis = [(a, n) for a, n in acilis.most_common(6) if n >= 3 and n / max(len(s), 1) > 0.03]
    ps = paragraflar(metin)
    kapanan = 0
    for _, p in ps:
        son = cumleler(p)
        if son and re.match(KAPANIS[dil], son[-1].strip()) and len(son) > 1:
            kapanan += 1
    return {"acilis": tekrar_acilis,
            "kapanisOrani": round(kapanan / len(ps), 2) if len(ps) >= 4 else None,
            "paragraf": len(ps)}


_ANTISLOP = None


def antislop_ifadeler():
    global _ANTISLOP
    if _ANTISLOP is None:
        yol = os.path.join(KOK, "veri", "antislop_ifadeler.txt")
        _ANTISLOP = [l.strip() for l in open(yol, encoding="utf-8") if l.strip() and not l.startswith("#")] if os.path.exists(yol) else []
    return _ANTISLOP


def antislop_tara(metin):
    t = " " + re.sub(r"\s+", " ", temizle(metin).lower()) + " "
    c = Counter()
    for ifade in antislop_ifadeler():
        n = t.count(" " + ifade + " ") + t.count(" " + ifade + ",") + t.count(" " + ifade + ".")
        if n:
            c[ifade] = n
    return c


# ------------------------------------------------------------------ bicim

EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF]")


def bicim_izleri(metin, dil):
    """Bicim izleri [W 'Style']: kalin yazi, satir ici baslikli liste, basliklarda emoji, title case.
    (Coklu H1 ve kivrik/duz tirnak karisimi Word belgelerinde dogal oldugu icin kontrol edilmez.)"""
    satir = metin.split("\n")
    basliklar = [s.lstrip("# ").strip() for s in satir if re.match(r"^#{1,6}\s", s)]
    duz = [s for s in satir if len(s.split()) > 8 and not s.lstrip().startswith(("#", "|", "-", "*", "•"))]
    madde = [s for s in satir if re.match(r"^\s*([-*•]|\d+[.)])\s", s)]
    sonuc = []
    kalin = sum(len(re.findall(r"\*\*[^*\n]{2,80}\*\*", s)) for s in duz)
    if duz and kalin / len(duz) > 0.3:
        sonuc.append(f"Düzyazıda kalın yazı yoğun: {kalin} vurgu / {len(duz)} paragraf.")
    satir_ici = [m for m in madde if re.match(r"^\s*([-*•]|\d+[.)])\s+(\*\*)?[^:*\n]{2,40}(\*\*)?:\s", m)]
    if len(madde) >= 4 and len(satir_ici) / len(madde) > 0.5:
        sonuc.append(f"Maddelerin %{round(len(satir_ici) / len(madde) * 100)}'i 'Başlık: açıklama' biçiminde (satır içi başlıklı liste).")
    emojili = [b for b in basliklar + madde if EMOJI.search(b[:6] if b else "")]
    if emojili:
        sonuc.append(f"Başlık ya da madde başında emoji: {len(emojili)} yerde.")
    if dil == "en" and len(basliklar) >= 3:
        tc = [b for b in basliklar if len(b.split()) >= 3 and all(w[:1].isupper() for w in b.split() if len(w) > 3)]
        if len(tc) / len(basliklar) > 0.6:
            sonuc.append(f"Başlıkların %{round(len(tc) / len(basliklar) * 100)}'i Title Case; çoğu akademik ve Wikipedia üslubu cümle düzeni ister.")
    return sonuc
