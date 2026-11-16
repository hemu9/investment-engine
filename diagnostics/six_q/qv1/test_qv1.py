"""QV-1 unit tests on synthetic data (plan §5.1): ranks, tiers, outcome window and guard, Δ timing."""
import datetime as dt
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import qv1  # noqa: E402

MONTHS = {(y, m): 100.0 for y in range(2005, 2027) for m in range(1, 13)}  # flat CPI: real = nominal


def fact(start, end, val, filed, form="10-K"):
    return {"start": start, "end": end, "val": val, "filed": filed, "form": form, "fy": int(end[:4]), "fp": "FY", "accn": f"a{end}{filed}"}


def cf_rev(rows, concept="Revenues"):
    return {"facts": {"us-gaap": {concept: {"units": {"USD": [fact(a, b, v, f) for a, b, v, f in rows]}}}}}


class T(unittest.TestCase):
    def test_ranks_and_ties(self):
        p = qv1.pct_ranks({"a": 1.0, "b": 2.0, "c": 2.0, "d": 3.0}, True)
        self.assertEqual((p["a"], p["b"], p["c"], p["d"]), (0.0, 0.5, 0.5, 1.0))
        self.assertEqual(qv1.pct_ranks({"a": 1.0, "b": 3.0}, False), {"a": 1.0, "b": 0.0})

    def test_tiers_thirds_and_minimum(self):
        rows = {i: {"status": "ok", "n_measures": 5, "M1": i, "M2": i, "M3": i, "M4": -i, "M5": -i} for i in range(9)}
        rows[99] = {"status": "ok", "n_measures": 3, "M1": 1, "M2": 1, "M3": 1, "M4": None, "M5": None}
        score, tier = qv1.tiers(rows)
        self.assertNotIn(99, tier)
        self.assertEqual([tier[i] for i in range(9)], ["Weak"] * 3 + ["Middle"] * 3 + ["Strong"] * 3)

    def test_outcome_cagr_ended_early_and_break(self):
        rows = [(f"{y - 1}-01-01", f"{y - 1}-12-31", 100.0 * 1.1 ** (y - 2012), f"{y}-02-20") for y in range(2012, 2018)]
        g, why = qv1.outcome(cf_rev(rows), "2011-12-31", MONTHS)
        self.assertEqual(why, "ok")
        self.assertAlmostEqual(g, 0.10, places=3)
        g, why = qv1.outcome(cf_rev(rows[:-1]), "2011-12-31", MONTHS)
        self.assertEqual(why, "ended early")
        cf = cf_rev(rows[:3])
        cf["facts"]["us-gaap"]["SalesRevenueNet"] = {"units": {"USD": [fact(a, b, v * 5, f) for a, b, v, f in rows[3:]]}}
        g, why = qv1.outcome(cf, "2011-12-31", MONTHS)
        self.assertEqual(why, "revenue concept break")

    def test_pit_rev_cutoff(self):
        rows = [("2015-01-01", "2015-12-31", 1.0, "2016-02-20"), ("2016-01-01", "2016-12-31", 2.0, "2017-02-20")]
        cut = qv1.pit_rev(cf_rev(rows), dt.date(2016, 12, 31))
        self.assertEqual(len(cut["facts"]["us-gaap"]["Revenues"]["units"]["USD"]), 1)

    def test_delta_timing(self):
        A = {"dates": {S.isoformat(): {"1": {"tier": "Strong", "growth5": 0.1, "why": "ok", "by_cutoff": {}}} for S in qv1.S_DATES}}
        for S in qv1.S_DATES:
            for T in qv1.T_DATES:
                if S.replace(year=S.year + 5) <= T:
                    A["dates"][S.isoformat()]["1"]["by_cutoff"][T.isoformat()] = [0.1, "ok"]
        _, used = qv1.delta_for(A, dt.date(2017, 11, 10))
        self.assertEqual(used, ["2012-11-09"])
        _, used = qv1.delta_for(A, dt.date(2021, 11, 10))
        self.assertEqual(len(used), 5)
        for T in qv1.T_DATES:
            _, used = qv1.delta_for(A, T)
            self.assertTrue(all(dt.date.fromisoformat(w).replace(year=int(w[:4]) + 5) <= T for w in used))

    def test_sector_variant_ranks_within_division(self):
        self.assertEqual((qv1.division("7372"), qv1.division("3711"), qv1.division("4911"), qv1.division(None)), ("I", "D", "E", "?"))
        rows = {}
        for i in range(15):  # software: all high M1; industrial: all low M1 -> primary puts all software on top
            rows[f"s{i}"] = {"status": "ok", "sic": "7372", "M1": 1.0 + i, "M2": i, "M3": i, "M4": -i, "M5": -i}
            rows[f"m{i}"] = {"status": "ok", "sic": "3711", "M1": 0.01 * i, "M2": i, "M3": i, "M4": -i, "M5": -i}
        _, tp = qv1.tiers(rows)
        _, ts = qv1.tiers(rows, "sector")
        strong_m_primary = sum(1 for k, t in tp.items() if k.startswith("m") and t == "Strong")
        strong_m_sector = sum(1 for k, t in ts.items() if k.startswith("m") and t == "Strong")
        self.assertLess(strong_m_primary, strong_m_sector)
        self.assertEqual(strong_m_sector, 5)

    def test_upkeep_variant_uses_upkeep_fields(self):
        rows = {i: {"status": "ok", "M1": -i, "M2": -i, "M1u": i, "M2u": i, "M3": 0, "M4": 0, "M5": 0} for i in range(9)}
        _, tp = qv1.tiers(rows)
        _, tu = qv1.tiers(rows, "upkeep_score")
        self.assertEqual(tp[0], "Strong")
        self.assertEqual(tu[8], "Strong")


if __name__ == "__main__":
    unittest.main()
