"""ARSEG's annual market reports (PDF): market figures by line, insurers' shares and net results.

reference/arseg_tables.csv lists each table: report year, PDF page, kind, measure, unit and which printed value column
belongs to which year. reference/arseg_items.csv holds single market figures typed in from the reports, with page.

ARSEG publishes insurers' premium only as shares. Their premium here is DERIVED: printed share x printed market total.
Shares are rounded (to 0.01 point up to 2023; many to 0.1 or 1 point in 2024-2025), so it is approximate.
"""
import os
import re
import subprocess

from .common import RAW, REF, norm, read_csv, strip_accents

LINES = [(r"^VIDA", "total"), (r"^NAO VIDA", "nl_total"), (r"^(TOTAL|MERCADO)", "all_classes"),
         (r"^ACIDENTES,? (DOENCAS? E VIAGENS|E DOENCAS?)", "nl_accident_health"), (r"^ACIDENTES$", "nl_accident"),
         (r"^DOENCAS?$", "nl_health"), (r"^VIAGENS", "nl_travel"), (r"^INCENDIO", "nl_property"),
         (r"^OUTROS DANOS", "nl_other_damage"), (r"^AUTOMOVE", "nl_motor"), (r"^(AEREO|TRANSPORTES)", "nl_marine_aviation"),
         (r"^PETROQUIMIC", "nl_oil_gas"), (r"^RESPONSABILIDADE CIVIL", "nl_liability"), (r"^DIVERSOS", "nl_other")]
NON_LIFE = ["nl_accident_health", "nl_property", "nl_other_damage", "nl_motor", "nl_marine_aviation", "nl_oil_gas",
            "nl_liability", "nl_other"]
TOK = re.compile(r"(?<![\w,.])(?:[-] ?)?\d{1,3}(?: \d{3})+(?:,\d+)?%?(?![\w])|(?<![\w,.])(?:[-] ?)?\d+(?:,\d+)?%?(?![\w])|\bn/d\b|(?<=\s)-(?=\s|$)")


def page_lines(year, page):
    path = os.path.join(RAW, "annual_report", str(year), f"AGO_{year}_annual_report.pdf")
    if not os.path.exists(path):
        return None
    t = subprocess.run(["pdftotext", "-layout", "-f", str(page), "-l", str(page), path, "-"], capture_output=True, text=True).stdout
    return [x.replace("\u00ad", "-").replace("\u2010", "-") for x in t.split("\n")]


def number(t):
    return float(t.replace(" ", "").replace("%", "").replace(",", "."))


def cells(line):
    """(label, plain values, percentages); 'n/d' pairs (value, share) count once."""
    toks = list(TOK.finditer(line))
    if not toks:
        return norm(line), [], []
    label = norm(line[: toks[0].start()])
    vals, pcts, nd = [], [], 0
    for m in toks:
        t = m.group(0)
        if t == "n/d":
            nd += 1
            if nd % 2:
                vals.append(None)
        elif t.endswith("%"):
            pcts.append(number(t))
        elif t.strip() == "-":
            vals.append(None)
        else:
            vals.append(number(t))
    return label, vals, pcts


def line_of(label):
    u = re.sub(r"[*\d.]+$", "", strip_accents(label).upper()).strip()
    return next((ln for rx, ln in LINES if re.search(rx, u)), "")


def records():
    """Dicts: year, company (printed name or '_MARKET'), line, measure, value, table_key, source, label."""
    out, prem = [], {}
    specs = read_csv(os.path.join(REF, "arseg_tables.csv"))
    add = lambda **k: out.append(k)  # noqa: E731
    for s in [x for x in specs if x["kind"] == "lines"]:
        lines = page_lines(s["report"], s["page"])
        if lines is None:
            continue
        got, prev, unit = {}, "", float(s["unit"])
        cols = {int(y): int(c) for y, c in (p.split(":") for p in s["columns"].split("|"))}
        for raw in lines:
            label, vals, _ = cells(raw)
            ln = line_of(label)
            if not label and prev == "nl_marine_aviation" and len(vals) >= 3:
                ln = "nl_oil_gas"  # the 2022 claims table prints this row without its label
            if not ln or ln in got or len(vals) <= max(cols.values()):
                continue
            got[ln], prev = (vals, label), ln
        for y, c in cols.items():
            v = {ln: x[0][c] * unit for ln, x in got.items() if x[0][c] is not None}
            if "nl_total" not in v and "all_classes" in v and "total" in v:
                v["nl_total"] = v["all_classes"] - v["total"]
            kids, parent = ("nl_accident", "nl_health", "nl_travel"), v.get("nl_accident_health")
            split = all(k in v for k in kids) and (parent is None or abs(sum(v[k] for k in kids) / parent - 1) < 0.02)
            for ln, x in v.items():
                if (ln == "nl_accident_health" and split) or (ln in kids and not split):
                    x = None  # keep the three rows, or their printed parent where they do not add up to it
                if x is not None:
                    add(year=y, company="_MARKET", line=ln, measure=s["measure"], value=x, table_key="arseg_lines",
                        report=s["report"], page=s["page"], label=got[ln][1] if ln in got else "Não Vida (total less Vida)")
            if s["measure"] == "gross_premium":
                prem[y] = v
    for s in [x for x in specs if x["kind"] in ("shares", "results")]:
        lines = page_lines(s["report"], s["page"])
        if lines is None:
            continue
        cols = {int(y): int(c) for y, c in (p.split(":") for p in s["columns"].split("|"))}
        for raw in lines:
            raw = re.sub(r"^\s*\d{1,2}\s+(?=[A-ZÀ-Ú])", "", raw)
            label, vals, pcts = cells(raw)
            name = re.sub(r"\s*\*$", "", label)
            if len(name) < 3 or not re.match(r"^[A-ZÀ-Ú]", name) or name.upper() != name or re.search(r"TOTAL|POSI|SEGURADORA$|TAXA|RENTAB", name):
                continue
            for y, c in cols.items():
                if s["kind"] == "results":
                    if vals and vals[0] is not None and pcts:
                        add(year=y, company=name, line="all_classes", measure="profit_after_tax", value=vals[0] * float(s["unit"]),
                            table_key="arseg_results", report=s["report"], page=s["page"], label=name)
                    continue
                pairs = [("total", 0), ("nl_total", 1), ("all_classes", 2)] if s["measure"] == "split" else [("all_classes", c)]
                for ln, k in pairs:
                    if len(pcts) > k and pcts[k] and ln in prem.get(y, {}):
                        add(year=y, company=name, line=ln, measure="gross_premium", value=pcts[k] / 100 * prem[y][ln],
                            table_key="arseg_shares", report=s["report"], page=s["page"], label=f"{name}: {pcts[k]}% (derived)")
    for r in read_csv(os.path.join(REF, "arseg_items.csv")):
        add(year=int(r["year"]), company="_MARKET", line=r["line"], measure=r["measure"], value=float(r["value"]) * float(r["unit"]),
            table_key="arseg_items", report=r["report"], page=r["page"], label=r["notes"] or r["measure"])
    return out


def checks(recs):
    """Lines against the printed total, per year and measure."""
    res = []
    keys = sorted({(r["measure"], r["year"]) for r in recs if r["table_key"] == "arseg_lines"})
    for m, y in keys:
        v = {r["line"]: r["value"] for r in recs if r["table_key"] == "arseg_lines" and r["measure"] == m and r["year"] == y}
        kids = sum(x for ln, x in v.items() if ln not in ("nl_total", "all_classes"))
        t = v.get("all_classes")
        res.append(dict(measure=m, year=y, lines=len(v), sum_of_lines=kids, printed_total=t, diff_pct=round((kids / t - 1) * 100, 2) if t else ""))
    return res
