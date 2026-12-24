# Angola Insurance Data

Angola's insurance market, life and non-life, 2017 to 2025 and the first halves of 2025 and 2026. Market figures come from
the annual reports of the regulator, ARSEG; figures by insurer and line come from the member statistics of ASAN, the
insurers' association. Renamed, merged and exited companies sit on one continuous line, with a dated, sourced note for every change.

It follows the method of the Kenya repository: every figure traces to its report and page, lines are checked against
the printed totals, and every printed name maps to one stable id. The code and output schema are shared with
`uganda-insurance`, `tanzania-insurance` and `botswana-insurance`, so the outputs can be stacked (`docs/schema.md`).

**Country profile:** [COUNTRY_PROFILE.md](COUNTRY_PROFILE.md) has the main indicators, premium by class and every insurer's premium for the latest two years, in local currency and US dollars. The [explorer](https://claude.ai/artifact/3tPHbMhL5x6E7hvjkLS7sy)'s Country profile page shows the same for every year, and `data/processed/country_profile.csv` holds the table. Rebuild with `python tools/country_profile.py`.

**Registered companies:** the explorer lists insurers and reinsurers by year on one page, and brokers and other licensed firms on another, one type at a time. `reference/register.csv` holds the names as printed, with the source; `reference/register_counts.csv` holds the numbers the regulator (or insurers' federation) published; `data/processed/register.csv` is the joined table. `reference/register_aliases.csv` holds the names joined by hand (renames and spellings); correct it there if a link is wrong. The `basis` column says where a name comes from: `register` is a printed list for that year, `filings` or `returns` means the insurer reported figures for the year (used when no list is available, so a licensed company that did not report is missing), and `licence_date` means the year was worked out from the licence date on a later list (so companies that have since closed are missing). Individual agents are counted, not named. Rebuild with `python tools/register.py`.

**Filled gaps (asterisk):** for a year with no published list of a type of company, a company is added when it is on both the last list before the gap and the first list after it. These rows have the basis `filled` and carry an asterisk in the explorer. Gaps longer than two years are left empty; the limit is in `reference/register_options.csv`. A firm that joined or left inside the gap is missing, so the filled number is a minimum. An insurer left off a published list is also added if it reported figures for that year and is in the data before and after. Filled rows are never used to work out who joined or left. No year qualifies so far.

## What is in it

| Data | Years | Level |
|---|---|---|
| Gross premium and gross claims by line (life and eight non-life classes; accidents, health and travel split from 2022) | 2017–2025 | Market |
| Claims paid by line | 2022–2025 | Market |
| Reinsurance premium ceded by line | 2017–2024 (2025: all classes only) | Market |
| Commission by line, direct business | 2018–2022 | Market |
| Expenses, financial result and net result | Net result 2017–2025; the rest 2023 or 2024 onward | Market, all classes |
| Gross premium, claims paid, change in claims provision and gross claims by line (ASAN) | 2021–2025, H1 2025, H1 2026 | Insurer |
| Share of premium | All classes 2017–2025; life and non-life 2023–2025 | Insurer |
| Net result | 2022–2025 | Insurer |

**Two sources by insurer.** ASAN's members make up about 90% of ARSEG's market premium in 2021–2022 and 95–96% in
2023–2025 (`validation/asan_vs_arseg.csv`). ASAN's statistics are not an ARSEG publication. For 2017–2020, and for
insurers outside ASAN, premium is derived: ARSEG's printed share × its printed market total. Many 2024 and 2025 shares
are rounded to 0.1 or a whole percentage point, so treat those as approximate. The `table_key` column says which source a
value has: `asan` or `arseg_shares`. Full-year market totals are ARSEG's; half-year totals are ASAN's members added up.

**Loss ratio is gross**: claims incurred before reinsurance ÷ gross written premium, the basis ARSEG uses
(`gross_loss_ratio`). The Kenya-style risk loss ratio needs net figures and a group, individual and credit life split,
and ARSEG publishes neither.

## Checks

`validation/arseg_lines_check.csv` adds up the lines of every table and compares them with the printed total. 34 of 35
agree within 0.1%. The exception is in the report itself: the 2024 premium lines are 0.12% short.

`validation/asan_market_check.csv` adds up the insurers in each ASAN workbook and compares them with its market sheet:
696 of 712 totals agree.

Known oddities in ARSEG's reports:
- The 2021 report swaps the transport and petrochemical labels in the ceded premium table, so 2021 is read from the 2022 report.
- In the 2022 commission table, accidents, health and travel add up to less than their printed combined figure, so the combined figure is kept.
- Printed insurer shares add up to 103–104% in 2017–2019 and 103% in 2023. They are not rescaled.
- Master, Sol and Tranquilidade are missing from the 2020 report, and Sol is printed as 0% in 2025.

## Files

| File | What it holds |
|---|---|
| `data/processed/life_annual_by_company.csv` | Per insurer, year and line: premium, claims, loss ratio, share, rank, net result |
| `data/processed/life_market_by_line.csv` | The market per year and line |
| `data/processed/life_standard.csv.gz` | Every value on a standard line and measure, in AOA and US$, with its source page |
| `data/processed/life_consolidated.xlsx` | All of the above for Excel |
| `reference/arseg_tables.csv` | Which page and column of each report holds which table and year |
| `reference/arseg_items.csv` | Single figures typed in from the reports, with page |
| `reference/asan_figures.csv` | ASAN figures by insurer, line and period, in kwanza, with the workbook they came from |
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

ASAN's figures are read from `reference/asan_figures.csv`. To add a new workbook, put it with the earlier ones in
`private/asan/` (git-ignored) and run `PYTHONPATH=src python -m lifedata.asan_workbooks`, which rewrites that file.

The explorer goes live at `https://willmanyonga.github.io/angola-insurance/` once Pages is switched on (Settings → Pages →
Source: GitHub Actions).

## Gaps

1. ARSEG's quarterly indicators are downloaded but not read; they are infographics with few market figures.
2. How Global Seguros' book was split across ENSA, Nossa, Fidelidade Angola and A Mundial (authorised 18 May 2026) is not published.
