"""ASAN (Associação de Seguradoras de Angola) member statistics by insurer and line: premiums and claims workbooks.

The figures are kept in reference/asan_figures.csv (kwanza, one row per insurer, line, measure and period), which every
build reads. The workbooks themselves are not in the repository: to add a new one, put it with the earlier ones in
private/asan/ (git-ignored) or the folder in LIFEDATA_ASAN and run `python -m lifedata.asan_workbooks`.

Each insurer has a sheet: classes down, prior year and current year across, millions of kwanza, accumulated from January to
the month in the header. The sheets 'MERCADO - ...' repeat every insurer and print the total, used here as a check.
"""
import glob
import json
import os
import re

from .common import REF, ROOT, VALIDATION, read_csv, write_csv, norm, strip_accents

FOLDER = os.environ.get("LIFEDATA_ASAN", os.path.join(ROOT, "private", "asan"))
TOP = [(r"^VIDA$", "total"), (r"^NAO VIDA$", "nl_total"), (r"^TOTAL GERAL$", "all_classes"), (r"^INCENDIO", "nl_property"),
       (r"^OUTROS DANOS", "nl_other_damage"), (r"^AUTOMOVEL$", "nl_motor"), (r"TRANSPORTES$", "nl_marine_aviation"),
       (r"^PETROQUIMICA$", "nl_oil_gas"), (r"^RESPONSABILIDADE CIVIL", "nl_liability"), (r"^DIVERSOS$", "nl_other")]
SUB = [("total", r"EM CASO DE VIDA", "life_survival"), ("total", r"EM CASO DE MORTE", "life_risk"),
       ("total", r"^SEGUROS LIGADOS|CAPITALIZACAO", "investments"), ("total", r"^OUTROS", "other_life"),
       ("AH", r"ACIDENTES DE TRABALHO", "nl_workers_comp"), ("AH", r"ACIDENTES PESSOAIS|PESSOAS TRANSPORTADAS", "nl_personal_accident"),
       ("AH", r"DOENCA", "nl_health"), ("AH", r"VIAGENS", "nl_travel")]


def private_config():
    """Explorer notes and known typing errors in the workbooks."""
    p = os.path.join(REF, "asan_notes.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def sheet_rows(sh):
    """[(line, row)] using the parent class above each '-' sub-row."""
    out, parent = [], ""
    for i in range(5, sh.nrows):
        lab = next((norm(sh.cell_value(i, j)) for j in (0, 1) if isinstance(sh.cell_value(i, j), str) and norm(sh.cell_value(i, j))), "")
        u = strip_accents(lab).upper()
        if not u:
            continue
        if u.startswith("-"):
            s = u.lstrip("- ").strip()
            ln = next((x for p, rx, x in SUB if p == parent and re.search(rx, s)), "")
        elif u.startswith("ACIDENTES, DOENCA"):
            parent, ln = "AH", ""
        else:
            ln = next((x for rx, x in TOP if re.search(rx, u)), "")
            parent = ln
        if ln:
            out.append((ln, i))
    return out


def val(sh, i, j):
    c = sh.cell(i, j)
    return float(c.value) if c.ctype == 2 else 0.0


def month(sh):
    return next((int(sh.cell_value(i, j)) for i in range(2, 5) for j in range(min(4, sh.ncols))
                 if sh.cell(i, j).ctype == 2 and 1 <= sh.cell_value(i, j) <= 12), 12)


FIELDS = ["year", "file_year", "month", "company", "line", "measure", "value", "table_key", "source", "label"]


def records():
    """The stored figures."""
    p = os.path.join(REF, "asan_figures.csv")
    if not os.path.exists(p):
        return []
    return [dict(r, year=int(r["year"]), file_year=int(r["file_year"]), month=int(r["month"]), value=float(r["value"]))
            for r in read_csv(p)]


def read_workbooks():
    import xlrd
    out, checks = [], []
    for path in sorted(glob.glob(os.path.join(FOLDER, "*.xls"))):
        wb = xlrd.open_workbook(path)
        claims = strip_accents(os.path.basename(path)).upper().startswith("INDEMNIZ")
        sums, src = {}, os.path.basename(path)
        hdr = 6 if claims else 5
        # Some sheets keep last year's headers over this year's figures (e.g. December 2024 claims), so the years
        # come from the most recent header in the whole workbook; the MERCADO check confirms the columns.
        latest = max(int(float(sh.cell_value(hdr, 3))) for sh in wb.sheets()
                     if not sh.visibility and not re.match(r"MERCADO|QUOTAS|MAPA", sh.name, re.I))
        stale = []
        for sh in wb.sheets():
            if sh.visibility or re.match(r"MERCADO|QUOTAS|MAPA", sh.name, re.I):
                continue
            if int(float(sh.cell_value(hdr, 3))) != latest:
                stale.append(sh.name)
            years = [latest - 1, latest]
            mon = month(sh)
            groups = [("claims_paid", 2), ("claims_provision_change", 5), ("gross_claims", 8)] if claims else [("gross_premium", 2)]
            for meas, c0 in groups:
                acc = {}
                for ln, i in sheet_rows(sh):
                    for k, y in enumerate(years):
                        acc[(ln, y)] = acc.get((ln, y), 0.0) + val(sh, i, c0 + k)
                for x in private_config().get("swap", []):  # rows known to be typed on each other's line
                    if x["file"] in src and x["sheet"] == sh.name.strip() and x["measure"] == meas:
                        a, b = ((ln, x["year"]) for ln in x["lines"])
                        acc[a], acc[b] = acc.get(b, 0.0), acc.get(a, 0.0)
                for y in years:  # ARSEG prints accidents at work and personal accidents as one line
                    acc[("nl_accident", y)] = acc.get(("nl_workers_comp", y), 0.0) + acc.get(("nl_personal_accident", y), 0.0)
                for (ln, y), v in acc.items():
                    sums[(meas, ln, y)] = sums.get((meas, ln, y), 0.0) + v
                    out.append(dict(year=y, file_year=years[1], month=mon, company=sh.name, line=ln, measure=meas, value=v * 1e6,
                                    table_key="asan", source=src, label=f"{sh.name} | {ln}"))
        if stale:
            print(f"  {src}: headers not updated on {', '.join(stale)}; read as {latest - 1}/{latest}")
        checks += market_check(wb, claims, sums, src)
    return out, checks


def market_check(wb, claims, sums, src):
    """Sum of insurer sheets against the MERCADO column printed in the workbook."""
    name = next((n for n in wb.sheet_names() if n.startswith("MERCADO - INDEMN" if claims else "MERCADO - PR")), None)
    sh = wb.sheet_by_name(name)
    row = next(i for i in range(3, 6) if any(norm(sh.cell_value(i, j)) == "MERCADO" for j in range(sh.ncols)))
    c = next(j for j in range(sh.ncols) if norm(sh.cell_value(row, j)) == "MERCADO")
    res = []
    for meas, off in ([("claims_paid", 0), ("claims_provision_change", 3), ("gross_claims", 6)] if claims else [("gross_premium", 0)]):
        printed = {}
        for ln, i in sheet_rows(sh):
            for k in (0, 1):
                printed[(ln, k)] = printed.get((ln, k), 0.0) + val(sh, i, c + off + k)
        ys = sorted({y for m, _, y in sums if m == meas})
        for (ln, k), p in printed.items():
            s = sums.get((meas, ln, ys[k]), 0.0)
            res.append(dict(source=src, measure=meas, line=ln, year=ys[k], sum_of_insurers=round(s, 3), printed_market=round(p, 3),
                            diff=round(s - p, 3), status="ok" if abs(s - p) <= max(1, abs(p) * 0.001) else "check"))
    return res


def main():
    recs, checks = read_workbooks()
    if not recs:
        print(f"no workbooks in {FOLDER}")
        return
    for r in recs:
        r["value"] = round(r["value"], 2)
    write_csv(os.path.join(REF, "asan_figures.csv"), recs, FIELDS)
    write_csv(os.path.join(VALIDATION, "asan_market_check.csv"), checks, list(checks[0]))
    print(f"{len(recs)} figures; {sum(c['status'] == 'ok' for c in checks)} of {len(checks)} market totals agree")


if __name__ == "__main__":
    main()
