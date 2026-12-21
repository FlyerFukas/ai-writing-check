# YZ İzi Denetimi

<p align="center">
  <img src=".github/kapak.gif" alt="Kısa bir metinde üç YZ izi işaretleniyor, her birinin nedeni var" width="100%">
</p>

**Metindeki yapay zekâ izlerini satır satır gösteren ve yerine ne yazılacağını öneren Claude Code skill'i. Türkçe ve İngilizce çalışır.** · [English](README.md)

Makaleyi, ödevi, e-postayı ya da README'yi veriyorsun. Araç izi bulduğu satırı, nedenini ve önerisini yazıyor. "Bunu yapay zekâ yazdı" demez, çünkü tek bir işaretten böyle bir sonuç çıkmaz.

Depodaki örnek metinlerde ölçtüğü iz düzeyi (1000 kelimede, ağırlıklı):

| Örnek | Puan | Düzey |
|---|---|---|
| [Gündelik bir İngilizce yazı](testler/ornekler/insan_en.txt) | 0,0 | düşük |
| [Kalıplarla dolu bir iş e-postası](testler/ornekler/is_tr.txt) | 63,2 | yüksek |
| [YZ kalıplarıyla yazılmış Türkçe metin](testler/ornekler/ai_tr.txt) | 210,8 | yüksek |

Örnekler aracı sınamak için seçildi. Bu tablo bir doğruluk oranı vermez.

## Kurulum

```bash
git clone https://github.com/FlyerFukas/ai-writing-check ~/.claude/skills/yz-iz-denetimi
python -m pip install python-docx pypdf requests
```

Claude Code'da yeni oturum açıp "şu metni YZ izi için denetle" yazman yeterli. Claude olmadan da çalışır:

```bash
python betikler/denetle.py metin.docx --tur akademik --cikti olcum.md
```

## Neye bakıyor?

- **Kelime ve kalıp:** Wikipedia'nın "Signs of AI writing" sayfası, Kobak ve arkadaşlarının kelime listesi ve Türkçe karşılıkları. Her kalıbın yanında kaynağı yazar.
- **Ritim:** cümle uzunluğu ne kadar değişiyor, aynı ifade kaç kez dönüyor?
- **Metnin türü:** "-mektedir" makalede olağan, gündelik mesajda iz sayılır. Yedi tür için ayrı beklenti var.
- **Senin sesin:** önceki metinlerini verirsen üslubun ne kadar değiştiğini ölçer.
- **Kaynaklar:** DOI'ler gerçekten var mı, başlıkla uyuşuyor mu?

Skill olarak çalıştığında sonucu düzeltme önerileriyle birlikte bir Word dosyasına yazar.

## Sınırları

Türkçe için ölçülmüş bir YZ kelime listesi bulamadım, bu yüzden Türkçe kalıplar gözleme dayanıyor. [KAYNAKLAR.txt](KAYNAKLAR.txt) hangi kalıbın güçlü, hangisinin zayıf kanıta dayandığını ayırıyor. Sonucu birini suçlamak için kullanma.

## Test

```bash
python testler/calistir.py   # 40 geçti, 0 hata
```

Kaçırdığı ya da yanlış işaretlediği bir cümle bulursan [issue aç](https://github.com/FlyerFukas/ai-writing-check/issues), örneği teste ekleyeyim.

## Lisans

Kişisel kullanım, araştırma ve eğitim ücretsiz ([PolyForm Noncommercial 1.0.0](LICENSE)). Ticari kullanım için [COMMERCIAL.md](COMMERCIAL.md). `veri/` altındaki iki liste başkalarının çalışması, [kendi lisanslarıyla](veri/UCUNCU-TARAF-LISANSLAR.txt) duruyor.
