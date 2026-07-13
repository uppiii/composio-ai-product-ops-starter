# Composio AI Product Ops Research

A reproducible Python research pipeline for the Composio app ops take-home assignment.

## What this project does

- Loads a 100-app list from `apps.csv`
- Scrapes homepages and inferred docs pages
- Identifies auth method signals, API surface type, self-serve access, and buildability
- Writes structured output to `data/research.json`
- Runs a sampled verification pass to compare refetch results in `data/verification.json`
- Generates a static HTML case study at `website/index.html`

## Key files

- `agent/research_agent.py` — main research pipeline
- `agent/verifier.py` — sample verification runner
- `agent/report_generator.py` — static HTML report builder
- `agent/utils.py` — shared scraping and classification helpers
- `requirements.txt` — Python dependencies
- `apps.csv` — app list input
- `data/research.json` — generated research dataset
- `data/verification.json` — verification summary
- `website/index.html` — final rendered case study

## Run the pipeline

```bash
pip install -r requirements.txt
python -m playwright install
python agent/research_agent.py --output data/research.json
python agent/verifier.py --input data/research.json --output data/verification.json --sample 10
python agent/report_generator.py --research data/research.json --verification data/verification.json --output website/index.html
```

## Notes

- The current static case study is already available at `website/index.html`.
- The research pipeline is designed to be reproducible and transparent, with evidence URLs captured for each app.
- Verification uses refetch logic and a Playwright fallback to validate the original labels.
