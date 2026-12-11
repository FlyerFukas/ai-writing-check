# yz-iz-denetimi

Claude Code becerisi: Türkçe ve İngilizce metinlerde (makale, ödev, rapor, tez, web metni, README) yapay zekâ izlerini (AI slop) tarar, alan derlemi ve yazarın önceki metinleriyle kıyaslar, DOI'leri doğrular ve "iz, neden sorun, yerine ne" biçiminde öneri raporu (.docx) üretir.

Kurulum: bu klasörü `~/.claude/skills/yz-iz-denetimi/` olarak klonla.

    git clone https://github.com/mrFurkan33333/yz-iz-denetimi ~/.claude/skills/yz-iz-denetimi
    py -m pip install python-docx pypdf requests

Ayrıntı: `SKILL.md`. Betikler: `betikler/denetle.py`, `derlem_kur.py`, `kaynak_denetle.py`.
