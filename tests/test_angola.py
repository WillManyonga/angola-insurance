import os

import pytest

from lifedata import arseg_reports as a
from lifedata import asan_workbooks


def test_portuguese_numbers_and_pairs():
    label, vals, pcts = a.cells("  Acidentes, Doenças e Viagens   115 739 162   51,72%   135 257 046   48,65%")
    assert vals == [115739162, 135257046] and pcts == [51.72, 48.65]
    assert a.line_of(label) == "nl_accident_health"
    assert a.cells("Viagens   n/d  n/d   1 523 213   0,49%")[1] == [None, 1523213]
    assert a.cells("Lucro   - 17 035 807")[1] == [-17035807]


def test_lines_do_not_confuse_life_and_non_life():
    assert a.line_of("Vida") == "total" and a.line_of("Não Vida") == "nl_total" and a.line_of("Acidentes") == "nl_accident"


def test_reports_agree_with_printed_totals(monkeypatch):
    monkeypatch.setattr(a, "RAW", os.path.join(os.path.dirname(__file__), "..", "data", "raw"))
    monkeypatch.setattr(a, "REF", os.path.join(os.path.dirname(__file__), "..", "reference"))
    recs = a.records()
    if not recs or not any(r["table_key"] == "arseg_lines" for r in recs):
        pytest.skip("reports not downloaded")
    bad = {(c["measure"], c["year"]) for c in a.checks(recs) if c["diff_pct"] == "" or abs(c["diff_pct"]) > 0.1}
    assert bad <= {("gross_premium", 2024)}


def test_asan_lines_add_up_by_insurer(monkeypatch):
    monkeypatch.setattr(asan_workbooks, "REF", os.path.join(os.path.dirname(__file__), "..", "reference"))
    recs = [r for r in asan_workbooks.records() if r["measure"] == "gross_premium"]
    assert recs
    v = {(r["source"], r["company"], r["year"], r["line"]): r["value"] for r in recs}
    for (src, co, y, line), total in v.items():
        if line == "all_classes":
            parts = v.get((src, co, y, "total"), 0) + v.get((src, co, y, "nl_total"), 0)
            assert abs(parts - total) <= max(5e6, 0.01 * abs(total)), (src, co, y)
