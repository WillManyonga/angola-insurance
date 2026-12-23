# Angola Life Insurance Data

Angola's life insurance business (Ramo Vida), from ARSEG's annual market reports and quarterly indicators. Renamed, merged and exited companies are kept on one continuous line, with a dated, sourced
note for every change.

This repository follows the method of [kenya-life-insurance](https://github.com/WillManyonga/kenya-life-insurance):
trace every figure to its file, page or sheet, and row; check insurers against the regulator's printed
totals; tie every printed name to one stable id. The code is shared with the other country repositories
(`uganda-life-insurance`, `tanzania-life-insurance`, `angola-life-insurance`, `botswana-life-insurance`), so the outputs have one
schema (see `docs/schema.md`) and can be stacked into a pan-African dataset.

## Status

**Built, waiting for its first data run.** The pipeline, reference tables and explorer are in place and
tested on mock-ups of the regulator's layouts. The first run of the **Refresh data** workflow downloads
the regulator's files and builds the tables; `validation/SUMMARY.md` then shows what was read, and
`docs/updating.md` explains the fixes that the first run will ask for (names, table titles, units).

Expected coverage: Weak for life by insurer. Market-level Vida premium, claims and claims ratio each year; insurer shares of the whole market. Insurer-level life figures need the insurers' own annual reports (Relatório e Contas).

## What the regulator publishes

| What | Format | Period | What it gives |
|---|---|---|---|
| Relatório do Mercado de Seguros, Fundos de Pensões e Mediação | PDF, one a year | 2019 report onward (with two prior years) | Market production, claims and loss ratio by class (Vida is one class), market share by insurer (all classes) |
| Principais Indicadores Trimestrais | PDF behind each news item | 2020 onward | Market indicators for the quarter |

ARSEG does not split Vida into individual, group and credit life. It does not publish life premium by
insurer either: the insurer table is market share of the whole market, life and non-life together.
Life is a small part of the Angolan market (about 2–8% of premium), and much of it is credit life
sold with bank loans.

ARSEG's files sit behind news pages, at addresses that change, so each source is a news page and
the pipeline follows the first report link on it.

## What you get

| File | What it holds |
|---|---|
| `data/processed/life_annual_by_company.csv` | Per insurer, year and line: gross and net premium, claims, risk loss ratio, market share and rank |
| `data/processed/life_market_by_line.csv` | The market per year and line, summed over insurers or as printed |
| `data/processed/life_quarterly_by_company.csv` | Year-to-date quarterly figures, where the regulator publishes them |
| `data/processed/life_standard.csv.gz` | Every value on a standard line and measure, in AOA and US$, with its source |
| `data/processed/life_consolidated.xlsx` | All of the above for Excel |
| `data/processed/life_long.csv.gz` | Every extracted value exactly as printed, with file, page or sheet, and row |
| `validation/SUMMARY.md` | What was downloaded, read and checked |
| `site/index.html` | The explorer, published to GitHub Pages |

Money is in AOA (kwanzas as printed). US$ figures use World Bank annual average rates (`config/fx_usd.csv`).

## Risk loss ratio

As in the Kenya repository: **claims ÷ net written premium** on the protection lines (individual life,
group life, credit life) and on their total. Where a source prints no net premium, gross premium is
used and `loss_ratio_basis` says so. On total life the same calculation is reported as
`claims_ratio`; it includes maturities and surrenders where the regulator's claims figure does.

## The explorer

Published at `https://willmanyonga.github.io/angola-life-insurance/` once Pages is switched on (Settings → Pages →
Source: GitHub Actions). It shows:
- headline tiles: life premium and growth, number of insurers, top-3 share, and the risk loss ratio;
- gross premium by business line over time;
- risk loss ratio by line, market against any insurer;
- market share by insurer;
- a sortable table that also serves as the text version of the charts.

## Keeping it up to date

`.github/workflows/refresh.yml` runs on the 7th and 22nd of every month. It discovers new files on the
regulator's site, downloads them, rebuilds and checks everything, and commits the result. If a name or
layout is not recognised it opens an issue. See `docs/updating.md`.

```bash
pip install -r requirements.txt
./run_all.sh            # discover + download + build
./run_all.sh --offline  # rebuild from files already in data/raw
PYTHONPATH=src python -m pytest -q tests
```

## Roadmap

1. **First run.** Check which report years downloaded and what `validation/table_inventory.csv` shows.
   Quadro numbering changes between years.
2. **Insurer annual reports.** For life by insurer, add the main insurers' Relatório e Contas (ENSA,
   Sanlam Angola, Fidelidade, Nossa, Mundial) as a second source kind with its own table map.
3. **Global Seguros' book.** It was split across ENSA, Nossa, Fidelidade Angola and Mundial (authorised 18 May 2026)
   in proportions not published. If ARSEG's 2026 report or the insurers' accounts show the split, record it so their
   organic growth can be separated from the acquired book.
