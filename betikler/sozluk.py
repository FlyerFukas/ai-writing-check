"""
YZ izleri sozlugu (Turkce ve Ingilizce), kaynak etiketli.

Kaynak kodlari (ayrinti: KAYNAKLAR.txt):
  W  Wikipedia "Signs of AI writing" (WikiProject AI Cleanup, 2026-12 surumu, donem listeleri dahil)
  K  Kobak vd. 2025 Science Advances, asiri kelime listesi (veri/excess_words.csv)
  L  Liang vd. 2024 (ICLR hakem yorumlari; arXiv ozetleri)
  R  Reinhart vd. 2025 PNAS (Biber ozellikleri: cumle sonu sifat-fiil, adlastirma)
  M  Munoz-Ortiz vd. 2023 (haber metni: daha dar cumle uzunlugu dagilimi, daha cok sayi/zamir)
  A  Paech vd. 2025 Antislop (asiri tekrarlanan kalip ifadeler, veri/antislop_ifadeler.txt)
  S  Shaib vd. 2025 "Measuring AI Slop in Text" (taksonomi: alaka, tutarlilik, yogunluk, ton)
  U  Uygulayici gozlemi (editor, guvenlik raporu, yazim rehberi); zayif kanit, tek basina kullanma
  T  Turkce gozlem: ayni kategorilerin Turkce LLM ciktisindaki karsiligi; olculmus derlem yok

Her kalip: (regex, ad, oneri, kaynak, turler). turler: '*' tum turler, yoksa virgullu liste
(akademik, teknik, is, gundelik, web, sosyal, anlati). Rapor yalniz metnin turune uyan kaliplari oncelikli sayar.
"""

KELIME = {
    "en": {
        # A: guclu isaret, tek tek bile duzeltilmeli [W, K, L]
        "A": [
            "delve", "delves", "delving", "tapestry", "testament", "pivotal", "intricate", "intricacies",
            "meticulous", "meticulously", "commendable", "showcase", "showcases", "showcasing", "underscore",
            "underscores", "underscoring", "realm", "paramount", "groundbreaking", "game-changer",
            "unlock", "unlocks", "unlocking", "harness", "harnessing", "embark", "navigate the",
            "ever-evolving", "ever-changing", "fast-paced", "seamless", "seamlessly", "transformative",
            "multifaceted", "holistic", "synergy", "boasts", "vibrant", "nuanced", "interplay",
            "elucidate", "elucidates", "garner", "garnered", "bolster", "bolstered", "burgeoning",
            "invaluable", "noteworthy", "spearhead", "cutting-edge", "deep dive", "beacon",
            "indelible", "deeply rooted", "focal point", "evolving landscape", "key turning point",
            "setting the stage", "resonate with", "resonates with", "plethora", "myriad",
        ],
        # B: orta isaret, yogunlukta sorun [W, K]
        "B": [
            "crucial", "robust", "comprehensive", "leverage", "leverages", "leveraging", "foster",
            "fosters", "fostering", "enhance", "enhances", "enhancing", "facilitate", "facilitates",
            "notably", "furthermore", "moreover", "additionally", "landscape", "valuable", "key",
            "align with", "aligns with", "highlight", "highlights", "highlighting", "emphasize", "emphasizes",
            "emphasizing", "ensure", "ensures", "ensuring", "insights", "novel", "innovative", "significant",
            "streamline", "empower", "empowers", "enduring", "evolving", "dynamic", "utilize", "utilizes",
            "utilization", "encompass", "encompasses", "encompassing", "cultivate", "cultivating",
        ],
        # C: 2026 donemi kelimeleri [W 'GPT-6 donemi'; sayfada 'unreliable source' notlu, orta isaret]
        "C": [
            "dependable", "echoed", "prioritize", "quietly", "steady", "universally", "clearer",
            "practical", "matters",
        ],
    },
    "tr": {
        "A": [
            "kritik öneme sahip", "hayati öneme sahip", "büyük önem taşı", "vazgeçilmez", "çığır açan",
            "devrim niteliğinde", "paradigma değişimi", "sinerji", "bütüncül bir yaklaşım", "çok boyutlu bir",
            "yol haritası", "ışık tut", "zemin hazırla", "kapı arala", "yeni ufuklar", "altını çiz",
            "göz ardı edilmemeli", "unutulmamalıdır ki", "şunu belirtmek gerekir", "belirtmek gerekir ki",
            "dikkat çekici bir şekilde", "son derece önemli", "derinlemesine", "titizlikle",
            "kusursuz", "sorunsuz bir şekilde", "dönüştürücü", "eşsiz", "benzersiz bir",
            "dinamik bir yapı", "nüanslı", "mihenk taşı", "kilit rol", "silinmez bir iz",
            "derin izler bırak", "köklü bir", "odak noktası", "dönüm noktası", "oyunun kurallarını",
            "bir sonraki seviyeye", "zirveye taşı", "değer kat", "fark yarat",
        ],
        "B": [
            "kapsamlı", "etkili bir şekilde", "önemli bir rol", "katkı sağla", "bu bağlamda",
            "bu doğrultuda", "bununla birlikte", "ayrıca", "öte yandan", "dolayısıyla", "nitekim",
            "yenilikçi", "inovatif", "sürdürülebilir", "verimli", "optimize", "güçlü bir", "temel bir",
            "değerli", "önemli ölçüde", "dikkat çek", "vurgula", "ortaya koy", "gözler önüne ser",
            "farkındalık", "dinamik", "stratejik", "entegre", "göz önünde bulundur", "ele alınmaktadır",
            "önemli bir yere sahip", "büyük bir öneme", "etkileyici", "anlamlı bir",
        ],
        "C": [],
    },
}

KALIP = {
    "en": [
        # --- dil ve dilbilgisi [W]
        (r"\bnot (just|only|merely|simply) [^.;]{1,60}?,? but (also )?", "Negative parallelism 'not just X but Y'",
         "Olumlu cümle kur: 'X also does Y'.", "W", "*"),
        (r"\bnot (just|only|merely|simply) (a|an) (?:(?!\bbut\b)[^.;]){1,60}[.;]", "Defining by negation 'not only a tool for...'",
         "Ne olduğunu söyle; ne olmadığını söylemek tanıtım gibi okunur.", "W", "*"),
        (r"\bis not [^.;]{1,50}?; (it|this) is\b|\bis not [^.;]{1,50}?\. (It|This) is\b|\bit'?s not about [^.;]{1,50}?[.;,] it'?s about\b",
         "'X is not A; it is B'", "Neyse onu doğrudan söyle.", "W", "*"),
        (r"\b\w+ rather than \w+ing\b|, rather than\b", "'Y rather than X'", "Karşıtlık gerekmiyorsa yalnız Y'yi söyle.", "W", "*"),
        (r"\b(serves|stands|acts|functions|operates) as (a|an|the)\b", "Copula avoidance 'serves as'",
         "'is' ya da ne yaptığını söyleyen fiil.", "W", "*"),
        (r"\b(is|stands as|serves as) a (testament|reminder) to\b", "'a testament to'", "Sil; olguyu söyle.", "W", "*"),
        (r"\bplays? an? (key|vital|crucial|pivotal|important|significant) role\b", "'plays a key role'",
         "Rolün ne olduğunu yaz ya da sil.", "W", "*"),
        (r"\b(marks?|represents?) a (shift|turning point|milestone)\b", "'marks a shift'", "Neyin değiştiğini ölçüyle söyle.", "W", "*"),
        (r"\b(has|have) shaped (the )?(conversations?|discussions?|debates?) (about|around|on)\b", "'has shaped conversations about'",
         "Kim, nerede tartıştı? Atıf ver ya da sil.", "W", "*"),
        (r"\b(in connection with|connected (with|to)|in association with|associated with)\b", "Vague association",
         "İlişkiyi doğrudan söyle: 'X taught at Y'.", "W", "akademik,web,is"),
        (r"\bit is (important|worth|crucial|essential) (to note|noting|to highlight|to emphasize)\b",
         "Filler 'it is important to note'", "Sil, notu yaz.", "W", "*"),
        (r"\b(in today's|in an era of|in the age of|in recent years,|in the ever)\b", "Stock opener",
         "Olgunun kendisiyle başla.", "W", "*"),
        (r"\bin conclusion\b|\bin summary\b|\bto sum up\b|\boverall, (this|the) (study|paper)\b|\bultimately,|\bin essence,|\bat its core,",
         "Stock closer", "Sonuç: ne bulundu, ne anlama gelir, sınır.", "W", "*"),
        (r"\bthis (study|paper|work|research|project|article) (addresses|fills|bridges) (this|that|the) gap\b", "Gap sentence",
         "Katkının kendisini tek cümleyle yaz.", "U", "akademik"),
        (r"\bpaves? the way\b|\bsheds? (new )?light\b|\bopens? (up )?new avenues\b|\bmarks? a (significant )?step\b|\brepresents? a step towards\b|\bsets? the stage for\b",
         "Inflated contribution", "Kanıt boyu kadar iddia.", "W", "*"),
        (r", (highlighting|underscoring|emphasizing|showcasing|reflecting|symbolizing|demonstrating|ensuring|enabling|offering|providing|making|fostering|cultivating|encompassing|contributing to) \w+",
         "Trailing participle ', highlighting ...'", "Ayrı cümle kur ya da sil (Reinhart: 2-5 kat fazla).", "W,R", "*"),
        (r"\b(a|the) (wide|broad|diverse|rich) (range|array|variety|spectrum) of\b", "'a wide range of'",
         "Sayıyı ya da örnekleri ver.", "U", "*"),
        (r"\bfrom \w+(?: \w+)? to \w+(?: \w+)?, (and )?from\b", "False range 'from X to Y, from A to B'",
         "Gerçek bir aralık değilse örnekleri düz listele.", "W", "*"),
        (r"\b(the )?(complex|dynamic|evolving|intricate) (landscape|interplay|nature) of\b", "Abstract 'landscape of'",
         "Kastedilen şeyi adıyla yaz.", "W", "*"),
        (r"\bremains? (a )?(critical|crucial|key|significant) (challenge|issue|question)\b", "'remains a critical challenge'",
         "Sorunun ne olduğunu ve kanıtını yaz.", "W", "*"),
        (r"\bdespite (its|these|their|this) [^.]{0,40}(challenges|limitations)\b|\bfaces several challenges\b|\bfuture (outlook|prospects|directions)\b",
         "Outline-like challenges/future section", "Somut sınır ve somut sonraki adım.", "W", "*"),
        (r"\bby (leveraging|harnessing|utilizing)\b", "'by leveraging'", "'by using' ya da somut fiil.", "W", "*"),
        (r"\bthe (implementation|utilization|optimization|facilitation|enhancement) of\b", "Nominalization",
         "Fiile çevir: 'we implemented'.", "R", "*"),
        (r"\b(studies|research|experts|scholars|observers|critics|industry reports) (show|suggest|argue|have shown|have cited|note)\b",
         "Vague attribution", "Yazar-yıl atfı ekle ya da sil.", "W", "*"),
        (r"\b(based on (the )?available information|while specific details are (limited|scarce)|not widely (available|documented|disclosed)|in the (provided|available) (sources|search results)|does not by itself establish)\b",
         "Source-availability hedge", "Kaynağı bul ve söyle ya da cümleyi sil.", "W", "*"),
        # --- sohbet kalintisi [W, Cabanac/Retraction Watch]
        (r"\b(certainly|of course|absolutely)[,!]|\bhere is (a|an|the)\b|\bas an ai\b|\bregenerate response\b|\bi hope this helps\b|\bas of my (last|knowledge)\b|\byou'?re absolutely right\b|\bwould you like (me )?to\b|\bis there anything else\b|\blet me know if\b",
         "Chat residue", "Sil. Yayımlanmış metinde geri çekilme sebebi olabildi.", "W", "*"),
        (r"\b(deliberately|truly|genuinely|fundamentally|incredibly|remarkably|undeniably|profoundly)\b", "Intensifier",
         "Sil, olguyu bırak.", "W", "*"),
        # --- retorik soru ve 'ifsa' kaliplari [U]
        (r"(^|[.!?]\s+)(The (result|answer|catch|kicker|best part|truth|reality)\?)|\bHere'?s (why|the thing|what)\b[:.]",
         "Rhetorical reveal 'The result? ...'", "Soru-cevap gösterisi yerine düz cümle.", "U", "*"),
        (r"\bLet'?s (dive|delve) in\b|\bLet that sink in\b|\bAnd (that'?s|honestly,) (okay|the point)\b|\.\s+Period\.",
         "Social/marketing tic", "Sil.", "U", "web,sosyal"),
        # --- is yazismasi [U]
        (r"\bI hope (this|my) (email|message) finds you well\b|\bI wanted to reach out\b|\bplease (don'?t|do not) hesitate to\b|\bfeel free to (reach out|contact)\b|\bthank you for your (understanding|patience)\b|\blooking forward to hearing from you\b|\bI'?d be (happy|glad) to\b|\bcircle back\b|\btouch base\b",
         "Email formula", "Bir kalıp kalsın; geri kalanı doğrudan isteğe geçsin.", "U", "is"),
        (r"\b(actionable insights|best-in-class|value-add|move the needle|low-hanging fruit|win-win|thought leader(ship)?|synergies)\b",
         "Business buzzword", "Somut sonuç ya da sayı yaz.", "U", "is,web,sosyal"),
        # --- web/pazarlama [W tarihsel 'promotional', U]
        (r"\b(elevate|unleash|supercharge|revolutionize|transform) (your|the)\b|\blook no further\b|\bwhether you'?re (a|an) [^.]{1,40} or\b|\btake (it|your \w+) to the next level\b|\bnestled (in|within)\b|\bbreathtaking\b|\bstunning\b",
         "Promotional language", "Ürünün ne yaptığını somut söyle.", "W,U", "web,sosyal"),
        (r"\b(I'?m|We'?re) (thrilled|excited|humbled|honored) to (announce|share)\b|\bAgree\?\s*$|\bThoughts\?\s*$",
         "LinkedIn formula", "Haberi ilk cümlede ver, duygu cümlesini sil.", "U", "sosyal"),
        # --- edit/rapor ozetleri [W 'edit summaries']
        (r"\b(ensured that|refined|streamlined|enriched) (the )?(text|content|document|report|section|flow|clarity)\b|\b(preserving|retaining) (the )?(original|key|core)\b",
         "Procedural self-report", "Ne değiştiğini somut yaz: hangi bölüm, ne kadar.", "W", "is,akademik"),
    ],
    "tr": [
        (r"\b(sadece|yalnızca|yalnız|sırf) [^.;]{1,60}? değil,? (aynı zamanda|ayrıca)?", "Olumsuz koşutluk: 'sadece X değil, Y'",
         "Olumlu cümle: 'X, Y'yi de yapar.'", "W,T", "*"),
        (r"\w+(mekle|makla) kalmay(ıp|arak)", "Kalıp: '-mekle kalmayıp'", "İki ayrı cümle ya da 've'.", "T", "*"),
        (r"\b\w+ değil(dir)?[,;] (aksine )?\w+", "'X değil, Y' tanımlaması", "Neyse onu doğrudan söyle.", "W,T", "*"),
        (r"\bmesele [^.]{1,40} değil[,;.] mesele\b|\bönemli olan [^.]{1,40} değil\b", "'Mesele X değil, Y'", "Asıl söylemek istediğini söyle.", "W,T", "*"),
        (r"\bönemli bir (rol|yer|işlev) (oyna|üstlen|tut)\w*", "Kalıp: 'önemli bir rol oynamaktadır'",
         "Rolün ne olduğunu yaz ya da sil.", "W,T", "*"),
        (r"\b(büyük|kritik|hayati|ayrı bir) önem (taşı|arz)\w*", "Önemi şişirme: 'büyük önem taşımaktadır'",
         "Neden önemli olduğunu kanıtla göster ya da sil.", "W,T", "*"),
        (r"\b\w+ (bir )?(kanıtı|göstergesi|simgesi) (niteliğindedir|olarak durmaktadır)|\bolarak (öne çıkmaktadır|dikkat çekmektedir|karşımıza çıkmaktadır)",
         "Kalıp: 'X'in kanıtı niteliğindedir / olarak öne çıkmaktadır'", "'X, Y'dir.' ya da ne yaptığını söyle.", "W,T", "*"),
        (r"\b(günümüzde|son yıllarda|çağımızda|içinde bulunduğumuz|hızla (değişen|gelişen) (dünyada|çağda)|dijitalleşen dünyada)\b",
         "Kalıp açılış: 'günümüzde / son yıllarda'", "Olgunun kendisiyle başla.", "W,T", "*"),
        (r"\b(sonuç olarak|özetle|toparlamak gerekirse|sonuç itibarıyla|genel olarak değerlendirildiğinde|kısacası|özünde)\b",
         "Kalıp kapanış", "Ne bulundu, ne anlama gelir, sınır.", "W,T", "*"),
        (r"\b(bu çalışma|bu araştırma|bu proje) (bu|söz konusu|literatürdeki) (boşluğu|açığı) (doldur|gider)\w*",
         "Boşluk cümlesi", "Katkının kendisini tek cümleyle yaz.", "T", "akademik"),
        (r"\b(ışık tut|yol göster|zemin hazırla|kapı arala|önünü aç|yol aç)\w*", "Abartılı katkı kalıbı",
         "Kanıt boyu kadar iddia.", "W,T", "*"),
        (r"\b(belirtmek|vurgulamak|eklemek|not etmek) gerekir ki\b|\bunutulmamalıdır ki\b|\bşunu (belirtmek|söylemek) (gerekir|gerekmektedir)",
         "Dolgu: 'belirtmek gerekir ki'", "Sil, notu yaz.", "W,T", "*"),
        (r"\b(geniş|çeşitli|zengin|farklı) (bir )?(yelpaze|yelpazede|spektrum)", "Kalıp: 'geniş bir yelpaze'",
         "Sayıyı ya da örnekleri ver.", "T", "*"),
        (r"\b\w+(dan|den|tan|ten) \w+(a|e|ya|ye)(,| kadar) \w+(dan|den|tan|ten) \w+(a|e|ya|ye)\b",
         "Sahte aralık: 'eğitimden sağlığa, sanattan bilime'", "Gerçek aralık değilse örnekleri düz say.", "W,T", "*"),
        (r"\b(çalışmalar|araştırmalar|uzmanlar|literatür|gözlemciler|eleştirmenler) (göstermektedir|ortaya koymaktadır|belirtmektedir|vurgulamaktadır)\b",
         "Belirsiz atıf: 'çalışmalar göstermektedir'", "Yazar-yıl atfı ekle ya da sil.", "W,T", "*"),
        (r"\b(mevcut bilgilere göre|eldeki kaynaklara göre|ayrıntılar sınırlı olmakla birlikte|kamuya açık bilgi bulunmamakla)\b",
         "Kaynak bulunurluğu çekincesi", "Kaynağı bul ve söyle ya da cümleyi sil.", "W,T", "*"),
        (r"\b(kullanılması|uygulanması|sağlanması|gerçekleştirilmesi|yapılması) (yoluyla|ile|sayesinde)\b",
         "Adlaştırma: 'uygulanması yoluyla'", "Fiile çevir: 'uygulayarak', 'uyguladık'.", "R,T", "*"),
        # 'işte' yalniz cumle basinda ya da 'işte size/bir/güncellenmiş' kalibinda (toplu işte gibi bulunma halini almaz)
        (r"(?:^|(?<=[.!?:]\s))(kesinlikle|elbette|tabii ki|işte)[,!]?\s|\bişte (size|sizin için|güncellenmiş|düzeltilmiş|istediğiniz)\b|\bumarım (bu )?(yardımcı|faydalı)|\byapay zek[aâ] (dil )?modeli olarak\b|\bbaşka bir (şey|konuda) yardımcı olabilir miyim\b|\bharika bir soru\b",
         "Sohbet/istem kalıntısı", "Sil.", "W,T", "*"),
        (r"\b(son derece|muazzam|inanılmaz|olağanüstü)\b", "Vurgu zarfı", "Sil ya da ölçü ver.", "W,T", "*"),
        (r"\b(zorluklar ve (gelecek|fırsatlar)|gelecek (çalışmalar|perspektifler) için|tüm bu zorluklara rağmen)\b", "Kalıp: 'zorluklar ve gelecek çalışmalar'",
         "Somut sınır ve somut sonraki adım.", "W,T", "*"),
        (r"\bbu bağlamda\b|\bbu doğrultuda\b|\bbu çerçevede\b", "Boş bağlaç: 'bu bağlamda'",
         "Sil; cümle bağlantısı içerikten gelsin.", "T", "*"),
        (r"(oldukça|çok|son derece) (önemli|kritik|değerli) (bir|olan)", "Değerlendirme sıfatı",
         "Sıfat yerine ölçü/kanıt.", "T", "*"),
        (r"(^|[.!?]\s+)(Peki,? (bu|neden|nasıl)[^?]{0,50}\?|Sonuç mu\?|Cevap mı\?|Peki ya)", "Retorik soru-cevap: 'Peki bu ne anlama geliyor?'",
         "Soru gösterisi yerine düz cümle.", "U,T", "*"),
        # is yazismasi
        (r"\bumarım (iyisinizdir|her şey yolundadır)\b|\bsize ulaşmak istedim\b|\bçekinmeden (bana )?(ulaşabilirsiniz|iletişime geçebilirsiniz)\b|\banlayışınız (için|ve sabrınız için) teşekkür\b|\bdönüşünüzü (sabırsızlıkla )?bekliyorum\b|\bmemnuniyetle yardımcı olurum\b",
         "E-posta kalıbı", "Bir kalıp kalsın; geri kalanı doğrudan isteğe geçsin.", "U,T", "is"),
        (r"\b(katma değer|kazan-kazan|aksiyon alınabilir|içgörü|sinerji yarat|vizyoner|uçtan uca çözüm)\w*",
         "İş jargonu", "Somut sonuç ya da sayı yaz.", "U,T", "is,web,sosyal"),
        # web/pazarlama ve sosyal
        (r"\b(keşfedin|keşfet)\b|\bister [^.]{1,40} olun,? ister\b|\b(deneyiminizi|işinizi|kariyerinizi) (bir üst seviyeye|zirveye) taşı\w*|\baradığınız (her şey|çözüm) burada\b|\bbüyüleyici\b|\bnefes kesen\b",
         "Tanıtım dili", "Ürünün ne yaptığını somut söyle.", "W,U,T", "web,sosyal"),
        (r"\b(paylaşmaktan|duyurmaktan) (mutluluk|gurur|heyecan) duyuyorum\b|\bne düşünüyorsunuz\?\s*$",
         "LinkedIn kalıbı", "Haberi ilk cümlede ver, duygu cümlesini sil.", "U,T", "sosyal"),
        (r"\b(metni|içeriği|bölümü|akışı) (iyileştirdim|zenginleştirdim|düzenledim)\b|\b(orijinal|temel) (anlam|yapı)\w* korun\w*",
         "Usul anlatısı", "Ne değiştiğini somut yaz: hangi bölüm, ne kadar.", "W,T", "is,akademik"),
    ],
}

# 'A, B ve C' uclu sayim [W]
UCLU = {
    "en": r"\b\w+(?: \w+){0,3}, \w+(?: \w+){0,3},? and \w+(?: \w+){0,3}\b",
    "tr": r"\b\w+(?: \w+){0,3}, \w+(?: \w+){0,3} ve \w+(?: \w+){0,3}\b",
}

# Uslup parmak izi icin islev kelimeleri (konudan bagimsiz)
ISLEV = {
    "en": "the of and to in a is that for it as with was on be by this are or not but from which at an have we our these their its can also however thus".split(),
    "tr": "ve bir bu da de ile için olarak gibi daha çok en ise ama ancak fakat veya ya hem ki her o şu olan olduğu kadar sonra önce göre karşın rağmen yani ayrıca dolayısıyla çünkü".split(),
}

# Insan yazisi isaretleri [W 'Signs of human writing', Biber konusma boyutu]
INSAN = {
    "en": {
        "sade_yuklem": r"\b(there (is|are|was|were) (a|an|some)|it (has|had) (a|an))\b",
        "sade_fiil": r"\b(used|tried|wrote|moved|died|got|made|said)\b",
        "nitelik": r"\b(very|perhaps|tends? to|kind of|sort of|pretty|quite|a bit)\b",
        "uzun_yapi": r"\b(as a result of|in order to|all of the|a part of|the fact that)\b",
        "kisaltma": r"\b\w+'(s|re|ve|ll|d|m|t)\b|\b\w+n't\b",
        "soylem": r"(^|[.!?]\s+)(Well|Anyway|Honestly|Actually|So|OK|Okay),",
    },
    "tr": {
        "sade_yuklem": r"\b(var|yok|vardı|yoktu)\b[.,]",
        "sade_fiil": r"\b(kullandık|denedik|yazdık|bulduk|baktık|dedik|söyledi|yaptı)\b",
        "nitelik": r"\b(galiba|sanırım|herhalde|biraz|epey|baya|bayağı|aşağı yukarı)\b",
        "uzun_yapi": r"\b(olması nedeniyle|amacıyla|sonucunda|olduğu gerçeği)\b",
        "kisaltma": r"\b\w+(?<![sz])(?:ıyo|iyo|uyo|üyo)(?:m|n|z|nuz|lar)?\b|\b\w+[^aeıioöuü\s](?:cam|cem)\b",
        "soylem": r"(^|[.!?]\s+)(Yani|Neyse|Açıkçası|Aslında|Hani|Valla|Bence),?",
    },
}
