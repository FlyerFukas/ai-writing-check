# yz-iz-denetimi

**A Claude Code skill that marks the lines in your text that read like AI writing, and suggests what to write instead. Works in Turkish and English.** · [Türkçe](README.md)

Give it a paper, an email or a README. It returns the line, the reason it was marked and a suggestion. It never says "an AI wrote this", because no single sign can prove that.

Scores on the sample texts in this repo (weighted signs per 1,000 words):

| Sample | Score | Level |
|---|---|---|
| [Everyday English note](testler/ornekler/insan_en.txt) | 0.0 | low |
| [Business email full of stock phrases, Turkish](testler/ornekler/is_tr.txt) | 63.2 | high |
| [English text written in AI patterns](testler/ornekler/ai_en.txt) | 290.2 | high |

These samples were picked to test the tool. The table is not an accuracy rate.

## Install

```bash
git clone https://github.com/FlyerFukas/yz-iz-denetimi ~/.claude/skills/yz-iz-denetimi
python -m pip install python-docx pypdf requests
```

Open a new Claude Code session and ask it to check a text for AI writing signs. It also runs without Claude:

```bash
python betikler/denetle.py text.docx --tur akademik --cikti report.md
```

Code, comments and reports are in Turkish.

## What it checks

- **Words and phrases** from Wikipedia's "Signs of AI writing", the excess vocabulary list by Kobak et al. and Turkish equivalents. Each pattern carries its source.
- **Rhythm:** how much sentence length varies and which phrases repeat.
- **Text type:** a phrase that is normal in a paper can look odd in a chat message. There are separate expectations for seven types.
- **Your own voice:** pass in your older texts and it measures how far the style has moved.
- **References:** whether each DOI exists and matches its title.

## Limits

I found no measured list of AI vocabulary for Turkish, so the Turkish patterns rest on observation. [KAYNAKLAR.txt](KAYNAKLAR.txt) separates strong evidence from weak. Please don't use the result to accuse anyone.

## Licence

Free for personal use, research and education under [PolyForm Noncommercial 1.0.0](LICENSE). Commercial use needs a licence, see [COMMERCIAL.md](COMMERCIAL.md). Two word lists in `veri/` belong to others and keep [their own licences](veri/UCUNCU-TARAF-LISANSLAR.txt).
