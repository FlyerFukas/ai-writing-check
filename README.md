# yz-iz-denetimi

Claude Code becerisi: Türkçe ve İngilizce metinlerde (makale, ödev, rapor, tez, e-posta, web metni, sosyal medya, öykü, README) yapay zekâ izlerini (AI slop) tarar. Ölçüleri metnin dil türüne göre yorumlar (akademik, teknik, iş, gündelik, web, sosyal, anlatı), tekrar eden kalıp ifadeleri ve biçim izlerini bulur, alan derlemi ve yazarın önceki metinleriyle kıyaslar, DOI'leri doğrular ve "iz, neden sorun, yerine ne" biçiminde öneri raporu (.docx) üretir. Dayanaklar: `KAYNAKLAR.txt`.

Kurulum: bu klasörü `~/.claude/skills/yz-iz-denetimi/` olarak klonla.

    git clone https://github.com/FlyerFukas/yz-iz-denetimi ~/.claude/skills/yz-iz-denetimi
    py -m pip install python-docx pypdf requests

Ayrıntı: `SKILL.md`. Betikler: `betikler/denetle.py`, `derlem_kur.py`, `kaynak_denetle.py`, `ozellik.py` (tür profili, ritim, tekrar, biçim), `sozluk.py` (kaynak etiketli kalıplar).

Testler:

    py testler/calistir.py
