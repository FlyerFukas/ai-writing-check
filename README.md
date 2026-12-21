# AI Writing Check

<p align="center">
  <img src=".github/kapak.gif" alt="Three signs of AI writing being marked in a short text, each with a reason" width="100%">
</p>

<p align="center"><b>Find the lines in your Turkish or English text that read like AI writing, and see what to write instead.</b></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-PolyForm%20Noncommercial-0b2545" alt="license: PolyForm Noncommercial"></a>
  <a href="SKILL.md"><img src="https://img.shields.io/badge/Claude%20Code-skill-D97757" alt="Claude Code: skill"></a>
  <a href="testler/calistir.py"><img src="https://img.shields.io/badge/checks-40%20passing-2e7d32" alt="checks: 40 passing"></a>
</p>

<p align="center">
  <a href="#install">Install</a> · <a href="#what-it-checks">What it checks</a> · <a href="#limits">Limits</a> · <a href="README.tr.md">Türkçe</a>
</p>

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
git clone https://github.com/FlyerFukas/ai-writing-check ~/.claude/skills/yz-iz-denetimi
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
