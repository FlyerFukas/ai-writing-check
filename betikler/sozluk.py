"""
YZ izleri sozlugu (Turkce ve Ingilizce).

Kaynaklar (Ingilizce): Kobak vd. 2025 Science Advances (asiri kelime listesi, veri/excess_words.csv),
Liang vd. 2024 (ICLR hakem yorumlari, arXiv CS ozetleri), Reinhart vd. 2025 PNAS (cumle sonu
sifat-fiil, adlastirma), Wikipedia "Signs of AI writing", Retraction Watch (sohbet kalintilari).
Turkce liste: ayni kategorilerin Turkce akademik/kurumsal metindeki karsiliklari; Turkce LLM
ciktilarinda sik gorulen kaliplar. Turkce icin olculmus bir derlem listesi yok, bu yuzden
Turkce bulgular 'isaret' olarak okunmali.

Her kalip: (regex, ad, oneri). Oneri, rapordaki 'yerine ne' sutunudur.
"""

KELIME = {
    "en": {
        "A": [  # guclu isaret: tek tek bile duzeltilmeli
            "delve", "delves", "delving", "tapestry", "testament", "pivotal", "intricate", "intricacies",
            "meticulous", "meticulously", "commendable", "showcase", "showcases", "showcasing", "underscore",
            "underscores", "underscoring", "realm", "paramount", "groundbreaking", "game-changer",
            "unlock", "unlocks", "unlocking", "harness", "harnessing", "embark", "navigate the",
            "ever-evolving", "ever-changing", "fast-paced", "seamless", "seamlessly", "transformative",
            "multifaceted", "holistic", "synergy", "boasts", "vibrant", "nuanced", "interplay",
            "elucidate", "elucidates", "garner", "garnered", "bolster", "bolstered", "burgeoning",
            "invaluable", "noteworthy", "profound", "spearhead", "cutting-edge", "state-of-the-art",
            "rich tapestry", "beacon", "symphony", "embrace", "embracing", "resonate", "resonates",
        ],
        "B": [  # orta isaret: yogunlukta sorun
            "crucial", "robust", "comprehensive", "leverage", "leverages", "leveraging", "foster",
            "fosters", "fostering", "enhance", "enhances", "enhancing", "facilitate", "facilitates",
            "notably", "furthermore", "moreover", "additionally", "landscape", "valuable", "key",
            "align", "aligns", "highlight", "highlights", "highlighting", "emphasize", "emphasizes",
            "ensure", "ensures", "ensuring", "insights", "novel", "innovative", "significant",
            "streamline", "empower", "empowers", "enduring", "evolving", "framework", "dynamic",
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
            "dinamik bir yapı", "nüanslı", "yolculuğ", "serüven", "mihenk taşı", "kilit rol",
        ],
        "B": [
            "kapsamlı", "etkili bir şekilde", "önemli bir rol", "katkı sağla", "bu bağlamda",
            "bu doğrultuda", "bununla birlikte", "ayrıca", "öte yandan", "dolayısıyla", "nitekim",
            "yenilikçi", "inovatif", "sürdürülebilir", "verimli", "optimize", "güçlü bir", "temel bir",
            "değerli", "önemli ölçüde", "dikkat çek", "vurgula", "ortaya koy", "gözler önüne ser",
            "alanında", "süreçlerin", "farkındalık", "dinamik", "stratejik", "entegre",
        ],
    },
}

KALIP = {
    "en": [
        (r"\bnot (just|only|merely|simply) [^.;]{1,60}?,? but (also )?", "Negative parallelism 'not just X but Y'",
         "Olumlu cumle kur: 'X also does Y'."),
        (r"\bnot (just|only|merely|simply) (a|an) (?:(?!\bbut\b)[^.;]){1,60}[.;]", "Defining by negation 'not only a tool for...'",
         "Ne oldugunu soyle; ne olmadigini tanitim gibi okunur."),
        (r"\bis not [^.;]{1,50}?; (it|this) is\b|\bis not [^.;]{1,50}?\. (It|This) is\b", "'X is not A; it is B'",
         "Neyse onu dogrudan soyle."),
        (r"\b(serves|stands|acts|functions|operates) as (a|an|the)\b", "Copula avoidance 'serves as'",
         "'is' ya da ne yaptigini soyleyen fiil."),
        (r"\bplays? an? (key|vital|crucial|pivotal|important|significant) role\b", "'plays a key role'",
         "Rolun ne oldugunu yaz ya da sil."),
        (r"\bit is (important|worth|crucial|essential) (to note|noting|to highlight|to emphasize)\b",
         "Filler 'it is important to note'", "Sil, notu yaz."),
        (r"\b(in today's|in an era of|in the age of|in recent years,|in the ever)\b", "Stock opener",
         "Olgunun kendisiyle basla."),
        (r"\bin conclusion\b|\bin summary\b|\bto sum up\b|\boverall, (this|the) (study|paper)\b", "Stock closer",
         "Sonuc: ne bulundu, ne anlama gelir, sinir."),
        (r"\bthis (study|paper|work) (addresses|fills|bridges) (this|that|the) gap\b", "Gap sentence",
         "Katkinin kendisini tek cumleyle yaz."),
        (r"\bpaves? the way\b|\bsheds? (new )?light\b|\bopens? (up )?new avenues\b|\bmarks? a (significant )?step\b|\brepresents? a step towards\b",
         "Inflated contribution", "Kanit boyu kadar iddia."),
        (r", (highlighting|underscoring|emphasizing|showcasing|reflecting|demonstrating|ensuring|enabling|offering|providing|making|fostering) \w+",
         "Trailing participle ', highlighting ...'", "Ayri cumle kur ya da sil (Reinhart: 2-5 kat fazla)."),
        (r"\b(a|the) (wide|broad|diverse|rich) (range|array|variety|spectrum) of\b", "'a wide range of'",
         "Sayiyi ya da ornekleri ver."),
        (r"\b(the )?(complex|dynamic|evolving|intricate) (landscape|interplay|nature) of\b", "Abstract 'landscape of'",
         "Kastedilen seyi adiyla yaz."),
        (r"\bremains? (a )?(critical|crucial|key|significant) (challenge|issue|question)\b", "'remains a critical challenge'",
         "Sorunun ne oldugunu ve kanitini yaz."),
        (r"\bby (leveraging|harnessing|utilizing)\b", "'by leveraging'", "'by using' ya da somut fiil."),
        (r"\bthe (implementation|utilization|optimization|facilitation) of\b", "Nominalization",
         "Fiile cevir: 'we implemented'."),
        (r"\b(studies|research|experts|scholars) (show|suggest|argue|have shown)\b", "Vague attribution",
         "Yazar-yil atfi ekle ya da sil."),
        (r"\b(certainly|of course)[,!]|\bhere is (a|an|the)\b|\bas an ai\b|\bregenerate response\b|\bi hope this helps\b|\bas of my (last|knowledge)\b",
         "Chat residue", "Sil. Geri cekilme sebebi olabilir."),
        (r"\b(deliberately|truly|genuinely|fundamentally|incredibly|remarkably|undeniably)\b", "Intensifier",
         "Sil, olguyu birak."),
        (r"\b(challenges and (future )?(directions|prospects|opportunities))\b", "'challenges and future directions'",
         "Somut sinir ve somut sonraki adim."),
    ],
    "tr": [
        (r"\b(sadece|yalnızca|yalnız|sırf) [^.;]{1,60}? değil,? (aynı zamanda|ayrıca)?", "Olumsuz koşutluk: 'sadece X değil, Y'",
         "Olumlu cümle: 'X, Y'yi de yapar.'"),
        (r"\w+(mekle|makla) kalmay(ıp|arak)", "Kalıp: '-mekle kalmayıp'", "İki ayrı cümle ya da 've'."),
        (r"\b\w+ değil(dir)?[,;] (aksine )?\w+", "'X değil, Y' tanımlaması", "Neyse onu doğrudan söyle."),
        (r"\bönemli bir (rol|yer|işlev) (oyna|üstlen|tut)\w*", "Kalıp: 'önemli bir rol oynamaktadır'",
         "Rolün ne olduğunu yaz ya da sil."),
        (r"\b(büyük|kritik|hayati|ayrı bir) önem (taşı|arz)\w*", "Önemi şişirme: 'büyük önem taşımaktadır'",
         "Neden önemli olduğunu kanıtla göster ya da sil."),
        (r"\b(günümüzde|son yıllarda|çağımızda|içinde bulunduğumuz|hızla (değişen|gelişen) (dünyada|çağda))\b",
         "Kalıp açılış: 'günümüzde / son yıllarda'", "Olgunun kendisiyle başla."),
        (r"\b(sonuç olarak|özetle|toparlamak gerekirse|sonuç itibarıyla|genel olarak değerlendirildiğinde)\b",
         "Kalıp kapanış", "Ne bulundu, ne anlama gelir, sınır."),
        (r"\b(bu çalışma|bu araştırma|bu proje) (bu|söz konusu|literatürdeki) (boşluğu|açığı) (doldur|gider)\w*",
         "Boşluk cümlesi", "Katkının kendisini tek cümleyle yaz."),
        (r"\b(ışık tut|yol göster|zemin hazırla|kapı arala|önünü aç|yol aç)\w*", "Abartılı katkı kalıbı",
         "Kanıt boyu kadar iddia."),
        (r"\b(belirtmek|vurgulamak|eklemek|not etmek) gerekir ki\b|\bunutulmamalıdır ki\b|\bşunu (belirtmek|söylemek) (gerekir|gerekmektedir)",
         "Dolgu: 'belirtmek gerekir ki'", "Sil, notu yaz."),
        (r"\b(geniş|çeşitli|zengin|farklı) (bir )?(yelpaze|yelpazede|spektrum)", "Kalıp: 'geniş bir yelpaze'",
         "Sayıyı ya da örnekleri ver."),
        (r"\b(çalışmalar|araştırmalar|uzmanlar|literatür) (göstermektedir|ortaya koymaktadır|belirtmektedir)\b",
         "Belirsiz atıf: 'çalışmalar göstermektedir'", "Yazar-yıl atfı ekle ya da sil."),
        (r"\b(kullanılması|uygulanması|sağlanması|gerçekleştirilmesi|yapılması) (yoluyla|ile|sayesinde)\b",
         "Adlaştırma: 'uygulanması yoluyla'", "Fiile çevir: 'uygulayarak', 'uyguladık'."),
        (r"\b(kesinlikle|elbette|tabii ki|işte)\b|\bumarım (bu )?(yardımcı|faydalı)|\byapay zeka (dil )?modeli olarak\b|\bişte (size|bir|güncellenmiş)",
         "Sohbet/istem kalıntısı", "Sil."),
        (r"\b(son derece|oldukça|gerçekten|tamamen|kesinlikle|muazzam|inanılmaz)\b", "Vurgu zarfı",
         "Sil ya da ölçü ver."),
        (r"\b(zorluklar ve (gelecek|fırsatlar)|gelecek (çalışmalar|perspektifler) için)\b", "Kalıp: 'zorluklar ve gelecek çalışmalar'",
         "Somut sınır ve somut sonraki adım."),
        (r"\bbu bağlamda\b|\bbu doğrultuda\b|\bbu çerçevede\b", "Boş bağlaç: 'bu bağlamda'",
         "Sil; cümle bağlantısı içerikten gelsin."),
        (r"(oldukça|çok|son derece) (önemli|kritik|değerli) (bir|olan)", "Değerlendirme sıfatı",
         "Sıfat yerine ölçü/kanıt."),
    ],
}

# 'A, B ve C' uclu sayim
UCLU = {
    "en": r"\b\w+(?: \w+){0,3}, \w+(?: \w+){0,3},? and \w+(?: \w+){0,3}\b",
    "tr": r"\b\w+(?: \w+){0,3}, \w+(?: \w+){0,3} ve \w+(?: \w+){0,3}\b",
}

# Uslup karsilastirmasi icin islev kelimeleri (konudan bagimsiz parmak izi)
ISLEV = {
    "en": "the of and to in a is that for it as with was on be by this are or not but from which at an have we our these their its can also however thus".split(),
    "tr": "ve bir bu da de ile için olarak gibi daha çok en ise ama ancak fakat veya ya hem ki her o şu olan olduğu kadar sonra önce göre karşın rağmen yani ayrıca dolayısıyla çünkü".split(),
}
