"""Angola: turn ARSEG's public reports and (if present) ASAN's private workbooks into long-table rows."""
import os

from . import arseg_reports, asan_workbooks
from .common import PROCESSED, VALIDATION, write_csv


def rows(cfg):
    """ARSEG's public reports, plus ASAN's member workbooks where a private copy is present."""
    def row(year, file_year, q, ptype, kind, src, where, tk, company, line, measure, value, label):
        return dict(country=cfg["iso3"], year=file_year, quarter=q, period_type=ptype, source_kind=kind, source_file=src,
                    source_sha256_12="", where=where, table_key=tk, table_kind="flow", table_title="", raw_name=company,
                    is_total=int(company == "_MARKET"), label_raw=label, line_std=line, measure=measure, label_year=year,
                    comparative=int(year != file_year), unit_multiplier=1, value=value, source_ref=f"{src} {where}")
    out, recs = [], arseg_reports.records()
    for r in recs:
        out.append(row(r["year"], int(r["report"]), 4, "annual", "annual_report", f"ARSEG annual report {r['report']}", f"p{r['page']}",
                       r["table_key"], r["company"], r["line"], r["measure"], r["value"], r["label"]))
    chk = arseg_reports.checks(recs)
    write_csv(os.path.join(VALIDATION, "arseg_lines_check.csv"), chk, list(chk[0]))
    asan, achk = asan_workbooks.records()
    if asan:
        write_csv(os.path.join(VALIDATION, "asan_market_check.csv"), achk, list(achk[0]))
        nov = [r for r in asan if r["month"] not in (3, 6, 9, 12)]
        write_csv(os.path.join(PROCESSED, "asan_other_months.csv"), nov, list(asan[0]))
        half = {}  # ARSEG prints no half-year totals by line, so the half-year market is ASAN's members added up
        for r in asan:
            if r["month"] in (3, 6, 9):
                k = (r["year"], r["file_year"], r["month"], r["line"], r["measure"], r["source"])
                half[k] = half.get(k, 0.0) + r["value"]
        asan = asan + [dict(zip(("year", "file_year", "month", "line", "measure", "source"), k), company="_MARKET", value=v,
                            label="Sum of ASAN members") for k, v in half.items()]
        for r in asan:
            if r["month"] in (3, 6, 9, 12):
                out.append(row(r["year"], r["file_year"], r["month"] // 3, "annual" if r["month"] == 12 else "ytd", "asan_workbook",
                               r["source"], "sheet", "asan", r["company"], r["line"], r["measure"], r["value"], r["label"]))
        print(f"ASAN workbooks: {len(asan)} values, {sum(c['status'] == 'ok' for c in achk)} of {len(achk)} totals agree")
    return out
