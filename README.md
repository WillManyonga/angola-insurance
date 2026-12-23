# Angola Insurance Data

Angola's insurance market, life and non-life, 2017 to 2025, rebuilt from the annual market reports of the regulator,
ARSEG. Renamed, merged and exited companies sit on one continuous line, with a dated, sourced note for every change.

It follows the method of the Kenya repository: every figure traces to its report and page, lines are checked against
the printed totals, and every printed name maps to one stable id. The code and output schema are shared with
`uganda-insurance`, `tanzania-insurance` and `botswana-insurance`, so the outputs can be stacked (`docs/schema.md`).

## What is in it

| Data | Years | Level |
|---|---|---|
| Gross premium and gross claims by line (life and eight non-life classes; accidents, health and travel split from 2022) | 2017–2025 | Market |
| Claims paid by line | 2022–2025 | Market |
| Reinsurance premium ceded by line | 2017–2024 (2025: all classes only) | Market |
| Commission by line, direct business | 2018–2022 | Market |
| Expenses, financial result and net result | Net result 2017–2025; the rest 2023 or 2024 onward | Market, all classes |
| Share of premium | All classes 2017–2025; life and non-life 2023–2025 | Insurer |
| Net result | 2022–2025 | Insurer |

**Premium by insurer is derived.** ARSEG prints only shares, so premium = printed share × printed market total. Many
2024 and 2025 shares are rounded to 0.1 or a whole percentage point, so treat those as approximate. Claims and
business lines by insurer are not published.

**Loss ratio is gross**: claims incurred before reinsurance ÷ gross written premium, the basis ARSEG uses
(`gross_loss_ratio`). The Kenya-style risk loss ratio needs net figures and a group, individual and credit life split,
and ARSEG publishes neither.

## Checks

`validation/arseg_lines_check.csv` adds up the lines of every table and compares them with the printed total. 34 of 35
agree within 0.1%. The exception is in the report itself: the 2024 premium lines are 0.12% short.

Known oddities in ARSEG's reports:
- The 2021 report swaps the transport and petrochemical labels in the ceded premium table, so 2021 is read from the 2022 report.
- In the 2022 commission table, accidents, health and travel add up to less than their printed combined figure, so the combined figure is kept.
- Printed insurer shares add up to 103–104% in 2017–2019 and 103% in 2023. They are not rescaled.
- Master, Sol and Tranquilidade are missing from the 2020 report, and Sol is printed as 0% in 2025.

## Files

| File | What it holds |
|---|---|
| `data/processed/life_annual_by_company.csv` | Per insurer, year and line: premium, share, rank, net result |
| `data/processed/life_market_by_line.csv` | The market per year and line |
| `data/processed/life_standard.csv.gz` | Every value on a standard line and measure, in AOA and US$, with its source page |
| `data/processed/life_consolidated.xlsx` | All of the above for Excel |
| `reference/arseg_tables.csv` | Which page and column of each report holds which table and year |
| `reference/arseg_items.csv` | Single figures typed in from the reports, with page |
| `reference/corporate_events.csv` | Renames, licence withdrawals and the Global Seguros transfer |
| `site/` | The explorer page |

File names start with `life_` in every country repository, but they hold all segments. The `line` column says which:
`total` is life, `nl_*` non-life and `all_classes` both. Money is in kwanza; US$ uses World Bank annual average rates
(`config/fx_usd.csv`).

## Updating

`.github/workflows/refresh.yml` downloads and rebuilds twice a month. ARSEG changes its page numbers every year, so a new
annual report also needs its rows added to `reference/arseg_tables.csv`; the check file shows at once if a page or column is wrong.

```bash
pip install -r requirements.txt     # also needs poppler (pdftotext)
./run_all.sh --offline              # rebuild from files already in data/raw
PYTHONPATH=src python -m pytest -q tests
```

`src/lifedata/asan_workbooks.py` can add insurer figures by line from ASAN member workbooks. They are not public, so
they are read only from `private/asan/`, which git ignores. To keep the results out of the repository as well, build into
another folder with `LIFEDATA_ROOT=/some/folder`.

The explorer goes live at `https://willmanyonga.github.io/angola-insurance/` once Pages is switched on (Settings → Pages →
Source: GitHub Actions).

## Gaps

1. ARSEG's quarterly indicators are downloaded but not read; they are infographics with few market figures.
2. How Global Seguros' book was split across ENSA, Nossa, Fidelidade Angola and A Mundial (authorised 18 May 2026) is not published.
