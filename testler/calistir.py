"""
Regresyon testleri. Calistirma:  py testler/calistir.py
Her test bir beklentiyi dogrular; basarisiz olanlar sonda listelenir, cikis kodu 1 olur.
Yeni yanlis alarm ya da kacan iz bulundugunda buraya ornek ve beklenti ekle.
"""
import os
import subprocess
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "betikler"))
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]

from ortak import oku, olc, cumleler, biz_say, temizle  # noqa: E402
from denetle import denetle  # noqa: E402

ORN = os.path.join(KOK, "testler", "ornekler")
hatalar, gecen = [], 0


def kontrol(ad, kosul, ayrinti: object = ""):
    global gecen
    if kosul:
        gecen += 1
        print("  ok  ", ad)
    else:
        hatalar.append(f"{ad} {ayrinti}")
        print("  HATA", ad, ayrinti)


def calistir(dosya, dil, tur=None):
    metin, tablolu = oku(os.path.join(ORN, dosya))
    return denetle(metin, tablolu, dil, None, [], tur)


print("1. YZ kokan İngilizce metin yakalanmalı")
r, v = calistir("ai_en.txt", "en")
kontrol("iz düzeyi YÜKSEK", v["izDuzeyi"] == "YÜKSEK", v["izPuani1000"])
kontrol("güçlü kelime >= 8", sum(v["kelimeA"].values()) >= 8, v["kelimeA"])
for k in ["Negative parallelism 'not just X but Y'", "Copula avoidance 'serves as'", "Chat residue", "Stock opener",
          "Vague attribution", "Inflated contribution", "Gap sentence", "Outline-like challenges/future section"]:
    kontrol(f"kalıp: {k}", k in v["kaliplar"], list(v["kaliplar"]))

print("2. Sade insan metni düşük çıkmalı")
r, v = calistir("insan_en.txt", "en")
kontrol("iz düzeyi DÜŞÜK", v["izDuzeyi"] == "DÜŞÜK", v["izPuani1000"])
kontrol("tür gündelik", v["tur"] == "gundelik", v["tur"])
kontrol("güçlü kelime yok", not v["kelimeA"], v["kelimeA"])
kontrol("cümle çeşitliliği yüksek", v["profil"]["cumleCV"] >= 0.45, v["profil"]["cumleCV"])

print("3. YZ kokan Türkçe metin yakalanmalı")
r, v = calistir("ai_tr.txt", "tr")
kontrol("iz düzeyi YÜKSEK", v["izDuzeyi"] == "YÜKSEK", v["izPuani1000"])
for k in ["Olumsuz koşutluk: 'sadece X değil, Y'", "Kalıp: '-mekle kalmayıp'", "Sahte aralık: 'eğitimden sağlığa, sanattan bilime'",
          "Retorik soru-cevap: 'Peki bu ne anlama geliyor?'", "Sohbet/istem kalıntısı", "Belirsiz atıf: 'çalışmalar göstermektedir'"]:
    kontrol(f"kalıp: {k}", k in v["kaliplar"], list(v["kaliplar"]))

print("4. İstatistik notunda yanlış alarm olmamalı (biyoistatistik oturumunun bulguları)")
metin, _ = oku(os.path.join(ORN, "istatistik_notu.md"))
r, v = denetle(metin, None, "tr", None, [], None)
kontrol("'istatistik/matematik/kritik/pratik/etik' biz dili değil", biz_say("istatistik matematik kritik pratik etik taktik.", "tr") == 0)
kontrol("gerçek biz dili sayılıyor", biz_say("Veriyi topladık ve analiz ettik. Yaptığımız işte bulduk.", "tr") == 4)
kontrol("'toplu işte' sohbet kalıntısı değil", "Sohbet/istem kalıntısı" not in v["kaliplar"], v["kaliplar"])
kontrol("'olabilirlik/olasılık' temkin değil", olc("Olabilirlik fonksiyonu ve olasılık dağılımı tanımlıdır burada.", "tr")["temkin1000"] == 0)
kontrol("'gerçekten' tanımda vurgu zarfı değil", "Vurgu zarfı" not in v["kaliplar"], v["kaliplar"])
uzun = " ".join(cumleler(metin))
kontrol("kod bloğu cümle sayılmıyor", "glm(" not in uzun and "summary" not in uzun)
kontrol("LaTeX cümle sayılmıyor", "\\hat" not in uzun and "P(A|B)" not in uzun)
kontrol("tablo cümle sayılmıyor", "Ortalama | SS" not in temizle(metin))
kontrol("iz düzeyi DÜŞÜK", v["izDuzeyi"] == "DÜŞÜK", v["izPuani1000"])

print("4b. Teknik belge ve konuşma eki")
import re as _re  # noqa: E402
from sozluk import INSAN  # noqa: E402
kontrol("'fonksiyon/entegrasyon/versiyon' konuşma eki değil",
        not any(_re.search(INSAN["tr"]["kisaltma"], w) for w in ["fonksiyon", "entegrasyon", "versiyon", "misyon"]))
kontrol("'yapıyom/gelcem' konuşma eki", all(_re.search(INSAN["tr"]["kisaltma"], w) for w in ["yapıyom", "gelcem"]))
kontrol("kod bloklu not teknik tür", v["tur"] == "teknik", v["tur"])

print("5. İş e-postası: tür ve kalıplar")
r, v = calistir("is_tr.txt", "tr")
kontrol("tür iş", v["tur"] == "is", v["tur"])
kontrol("e-posta kalıbı bulundu", "E-posta kalıbı" in v["kaliplar"], list(v["kaliplar"]))
kontrol("iş jargonu bulundu", "İş jargonu" in v["kaliplar"], list(v["kaliplar"]))

print("6. Komut satırı")
py = sys.executable
d = os.path.join(KOK, "betikler")
p = subprocess.run([py, os.path.join(d, "kaynak_denetle.py"), "-h"], capture_output=True, text=True, encoding="utf-8", errors="replace")
kontrol("kaynak_denetle -h çalışıyor", p.returncode == 0 and "usage" in p.stdout)
p = subprocess.run([py, os.path.join(d, "denetle.py"), os.path.join(ORN, "ai_tr.txt"), "--onceki", "yok_boyle_dosya.docx"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
kontrol("--onceki eksik dosyada uyarı", "bulunamadı" in p.stderr, p.stderr[-200:])
kontrol("rapor başlığında Türkçe karakter", "Türkçe için" in p.stdout or "tür" in p.stdout)
p = subprocess.run([py, os.path.join(d, "denetle.py"), "yok.txt"], capture_output=True, text=True, encoding="utf-8", errors="replace")
kontrol("olmayan metin dosyasında anlaşılır hata", p.returncode != 0 and "bulunamadı" in (p.stderr + p.stdout))

print(f"\n{gecen} geçti, {len(hatalar)} hata")
for h in hatalar:
    print(" -", h)
sys.exit(1 if hatalar else 0)
