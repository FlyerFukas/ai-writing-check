---
name: yz-iz-denetimi
description: Uçtan uca YZ izi (AI slop) denetimi ve düzeltme önerisi. Makale, ödev, proje raporu, tez, başvuru metni, e-posta, teklif, sunum notu, web sayfası, sosyal medya gönderisi, öykü, README gibi her türlü Türkçe ya da İngilizce metinde yapay zekâ kokan kelime, kalıp, ritim, tekrar eden ifade ve biçim izlerini tarar; ölçüleri metnin dil türüne (akademik, teknik, iş, gündelik, web, sosyal, anlatı) göre yorumlar; metni aynı türdeki yayımlanmış metinlerden kurulan bir derlemle ve yazarın önceki metinleriyle kıyaslar; kaynakçadaki DOI'leri doğrular; gerekirse web'de arama yapar (alan derlemi, dergi ya da ders kuralları, YZ politikası, şüpheli kaynak); sonunda "iz, neden sorun, yerine ne" biçiminde önceliklendirilmiş öneri raporu (.docx) verir. Tetikleyiciler: "AI slop", "yapay zekâ izi", "YZ kokuyor mu", "insan yazısı gibi mi", "makaleyi denetle", "ödevi kontrol et", "metni temizle", "önceki makalelerle benzer mi", "üslup tutarlı mı", "kendi-intihal", "hakem ne der", "teslimden önce son kontrol".
---

# YZ izi denetimi

Amaç: metnin yapay zekâ ürünü gibi okunmasına yol açan izleri bulmak, nedenini göstermek ve yazara somut öneri vermek. Bu bir "YZ dedektörü" değildir. Tek bir işaret kanıt sayılmaz; aynı paragrafta üst üste binen işaretler düzeltme önceliğini gösterir. Rapor ve cevapta asla "bunu yapay zekâ yazmış" denmez.

Betikler: `~/.claude/skills/yz-iz-denetimi/betikler/`. Python için `py` kullan (python-docx, pypdf, requests orada kurulu).

## Akış

### 1. Bağlamı çıkar (soru sormadan, makul varsayılanla)
- Metin dosyası (.docx, .pdf, .txt, .md). Metin sohbete yapıştırıldıysa çalışma klasörüne `.txt` olarak kaydet.
- Dil türü: `akademik` (makale, tez, ödev), `teknik` (README, kılavuz, ders notu), `is` (e-posta, teklif, iş raporu), `gundelik` (mesaj, blog), `web` (site, ürün metni), `sosyal` (LinkedIn, X), `anlati` (öykü, deneme). Betik tahmin eder; emin olduğunda `--tur` ile ver. Aynı ölçü türe göre farklı okunur: akademik metinde "siz" dili ve ünlem iz, web metninde doğal; gündelik metinde "-mektedir" iz, akademikte değil.
- Hedef: dergi, ders, hoca, kurum, site. Dosya adından, klasörden ve proje notlarından çıkar.
- Yazarın önceki metinleri: aynı projedeki eski sürümler, yazarın yayımlanmış makaleleri, önceki ödevler. Varsa `--onceki` ile kullan.

### 2. Web'de ara (gerektiğinde)
Aşağıdakilerden işe yarayanı yap, hepsini değil:
- **Alan derlemi** (akademik metinde varsayılan): `derlem_kur.py --sorgu` ile OpenAlex'ten 30-40 benzer yayımlanmış özet çek. LLM etkisinden arınmış taban için `--yil-ust 2022` kullan. Türkçe için `--dil tr`. Ders ödevinde ise dersin örnek okumalarını ya da hocanın makalelerini indirip `--klasor` ile derlem kur (firecrawl ile bul, `firecrawl-download` ya da `firecrawl_scrape` ile al).
- **Hedefin kuralları**: dergi ya da dersin kelime sınırı, özet sınırı, bölüm düzeni ve **YZ kullanım politikası** (beyan zorunlu mu, nereye yazılır). `firecrawl_search` ile "<dergi> author guidelines generative AI" ya da ders sayfası.
- **Şüpheli kaynak**: DOI'siz ya da başlığı uyuşmayan kaynakların gerçekten var olup olmadığını ara. Uydurma kaynak en ağır izdir.
- **İz listesini tazele**: sözlük 2026-12 tarihli. Yeni bir kalıp şüphesi varsa Wikipedia "Signs of AI writing" sayfasına ve güncel çalışmalara bak, gerekirse `betikler/sozluk.py`'ye ekle.

### 3. Betikleri çalıştır
```
py ~/.claude/skills/yz-iz-denetimi/betikler/derlem_kur.py --sorgu "<konu, İngilizce anahtar kelimeler>" --adet 40 --yil-ust 2022 --cikti denetim/derlem.json
py ~/.claude/skills/yz-iz-denetimi/betikler/denetle.py METIN [--tur akademik] --derlem denetim/derlem.json --onceki ESKI1 ESKI2 --cikti denetim/olcum.md --json
py ~/.claude/skills/yz-iz-denetimi/betikler/kaynak_denetle.py METIN --doi
```
- Derlem yoksa `denetle.py` İngilizce akademik için kaba bir norm kullanır; diğer türlerde türün kaba bandıyla kıyaslar. Derlem artık tür profili ölçülerini de (cümle çeşitliliği, sözcük çeşitliliği, adlaştırma, 1./2. kişi...) saklar; akademik olmayan türde de aynı türden örneklerle `--klasor` derlemi kurmak en iyisidir (ör. şirketin eski e-postaları, sitenin eski metinleri).
- Web metni, README gibi akademik olmayan metinde derlem ve kaynak denetimini atla; kelime, kalıp ve ritim bölümleri yeter.
- Rapordaki bölümler: 0 kısa tablo (iz düzeyi DÜŞÜK/ORTA/YÜKSEK), 1 genel ölçüler ve derlem kıyası, 2 dil türü profili ve türden bağımsız sinyaller (tekdüze cümle ritmi, 8-20 kelime bandı, eşit paragraflar, cümle sonu sıfat-fiil, "-mektedir" yığılması), 3 özet, 4 bölümler, 5 kelime izleri (güçlü, orta, 2026 dönemi, Kobak listesi), 6 kalıplar (satır, bağlam, öneri, kaynak kodu), 7 tekrar eden kalıp ifadeler ve ritim, 8 biçim izleri, 9 öncelikli paragraflar, 10 en uzun cümleler, 11 tür dışı kalıplar, 12 önceki metinlerle kıyas.
- Kaynak kodları ve araştırma dayanakları: `KAYNAKLAR.txt`. Uygulayıcı gözlemi (U) ve Türkçe gözlem (T) kodlu kalıplar zayıf kanıttır; raporda tek başına gerekçe yapma.

### 4. Bulguları bağlamında oku (asıl iş)
Betik aday üretir, karar senindir. Öncelikli paragrafları ve kalıp satırlarını metnin içinde oku:
- Yanlış alarmı ele: terim olarak geçen "framework", alıntı içindeki kalıp, içeriğin gerçekten üç öğe gerektirdiği sayım.
- Betiğin göremediğini ekle: içi boş genelleme, kanıttan büyük iddia, her paragrafın aynı ritimle bitmesi, tanıtım tonu, metnin konusu yerine aracı özne yapması, ölçü yerine sıfat ("güçlü uyum" yerine "ρ = 0,97"), sayıların yorumsuz bırakılması.
- Derlem kıyasında "ÜSTÜNDE / ALTINDA" çıkan ölçünün nedenini bul (ör. özette sayı yoğunluğu: kapasite rakamları analiz verisine karışmış).
- Önceki metinlerle kıyas: üslup benzerliği 0,90 altına düştüyse ya da tire, temkin, cümle uzunluğu yazarın aralığından çıktıysa bunu ayrı bulgu yap. 8-gram örtüşme %2 üstündeyse ve önceki metin yayımlanmışsa kendi-intihal riski olarak yaz. Aynı çalışmanın eski sürümüyle yüksek örtüşme normaldir.

### 5. Öneri raporu
Proje klasöründe `denetim/YZ_iz_denetimi_<tarih>.docx` yaz (kullanıcıya .md verilmez). Yapı:
1. **Kısa hüküm** (3-5 cümle): metin genel olarak nasıl okunuyor, en büyük üç sorun.
2. **Öncelikli düzeltmeler**: tablo, sütunlar `Yer (satır/bölüm) | İz | Neden sorun | Yerine (örnek yeniden yazım)`. Yeniden yazımı metnin kendi dilinde ve yazarın sesinde ver. En etkili olandan başla, 10-15 satırı geçme.
3. **Derlemle ve önceki metinlerle kıyas**: yalnız sapan ölçüler, her birine bir cümle neden.
4. **Koru**: metnin iyi yaptığı ve dokunulmaması gerekenler. Her denetimde en az iki madde.
5. **Bütünlük**: kaynak denetimi sonucu, hedefin YZ politikası ve gerekiyorsa önerilen beyan cümlesi.
6. **Ek**: betiğin ham raporu (`olcum.md` içeriği).

Sohbette kısa özet ver: en önemli 3-5 öneri ve rapor yolu. Metni baştan yeniden yazma; istenirse önerileri metne uygula (docx ise izlenen değişiklikle ya da yeni sürüm dosyasıyla, aslını bozmadan).

## Yazım kuralları (öneri yazarken)
- Önerinin kendisi de YZ izi taşımasın: uzun tire yok, "sadece X değil Y" yok, şişirme yok.
- Her öneri somut olsun: "daha akıcı yap" değil, hangi cümlenin nasıl değişeceği.
- Temkin kanıtla orantılı: güçlü bulguda temkin yok, zayıf bulguda bir tane.
- Türkçe metinde Türkçe akademik gelenek esas: edilgen yapı tek başına iz değildir; "-mektedir" yığılması ve boş bağlaçlar ("bu bağlamda", "ayrıca") izdir.

## Sistemi geliştirme
- Yeni yanlış alarm ya da kaçan iz bulunca: örneği `testler/ornekler/` altına koy, beklentiyi `testler/calistir.py`'ye ekle, sözlüğü ya da ölçüyü düzelt, `py testler/calistir.py` hepsi geçmeden gönderme.
- Yeni kalıp: `sozluk.py`'de `(regex, ad, öneri, kaynak, türler)` biçiminde ekle; kaynağını `KAYNAKLAR.txt`'ye yaz.
- Değişiklikten sonra depoya commit ve push: `github.com/FlyerFukas/ai-writing-check`.

## Ölçü eşikleri (yol gösterici)
- Güçlü işaret kelimesi: her biri düzeltilir.
- Orta işaret kelimesi: 1000 kelimede 15 üstü mekanik ses.
- Üçlü sayım: 1000 kelimede 10 üstü ritim mekanikleşir.
- Cümle uzunluğu sapması / ortalama < 0,35: tekdüze ritim.
- 40 kelimeyi aşan cümle: bölme adayı.
- Uzun tire: zayıf gösterge, ama yoğunsa (1000 kelimede 3 üstü) virgül, iki nokta ya da parantezle değiştir.
- Cümle uzunluğu çeşitliliği (CV) 0,35 altı: tekdüze ritim. Cümlelerin %75'inden fazlası 8-20 kelime: 2026 model izi.
- İz düzeyi puanı: 1000 kelimede ağırlıklı (güçlü kelime x3, türe uyan kalıp x2, 2026 kelimesi x1, orta kelime x0,5) + sinyal ve tür uyumsuzluğu. 3 altı düşük, 3-8 orta, 8 üstü yüksek.

## Dayanaklar
Ayrıntı `KAYNAKLAR.txt`: Wikipedia "Signs of AI writing" (2026-12, dönem listeleri), Kobak vd. 2025, Liang vd. 2024, Reinhart vd. 2025 PNAS, Muñoz-Ortiz vd. 2023, Nieth vd. 2026 (türe duyarlı değerlendirme), Kendro vd. 2025 (sözcük çeşitliliği), Paech vd. 2025 Antislop, Shaib vd. 2025 (slop taksonomisi), uygulayıcı gözlemleri.
