# 🛡️ ScrapeShield

**The self-healing web scraper.**

ScrapeShield detects when saved CSS selectors stop matching a webpage, finds replacement selectors, validates them, and updates its extraction rules.

## Demo

- `demo_site/version1.html` = original site
- `demo_site/version2.html` = redesigned site

Run V1 → scrape successfully → switch to V2 → old selectors fail → click **Repair scraper automatically** → new selectors are discovered and validated.

## Run locally

```bash
python -m venv .venv
```

Windows:
```bash
.venv\Scripts\activate
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Install:
```bash
pip install -r requirements.txt
```

Run:
```bash
streamlit run app.py
```

## Optional LLM repair

The included DOM heuristic works without an API key. For an LLM fallback, copy `.env.example` to `.env` and add your API key. Never commit `.env`.

## Hackathon demo

1. Select Version 1.
2. Run scraper.
3. Select Version 2.
4. Run scraper and show failure.
5. Click Repair scraper automatically.
6. Show the new selectors.
7. Show validation and recovered data.

**Pitch:** Traditional scrapers assume websites are stable. ScrapeShield treats website changes as expected failures and automatically repairs its extraction strategy.

## Responsible use

Only scrape sites you are allowed to access. Follow terms, robots rules, rate limits, privacy requirements, and applicable laws. The included local demo is the recommended judging environment.
