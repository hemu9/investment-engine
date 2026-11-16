"""EFF-1 tests: sanity flags (synthetic S4 + stored-data S1-S3), CPI gaps, privacy guard (P1-P3)."""
import datetime as dt
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
REPO = SQ.parent.parent
sys.path[:0] = [str(HERE), str(SQ), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sanity  # noqa: E402


def sub(names=(), rows=(), sic="7372", files=False):
    r = {"form": [x[0] for x in rows], "filingDate": [x[1] for x in rows], "reportDate": [x[2] for x in rows], "items": [x[3] for x in rows]}
    return {"formerNames": [{"name": n} for n in names], "sic": sic, "filings": {"recent": r, "files": [{"name": "x"}] if files else []}}


def cf(cash=0.0, cover=None, dil=None):
    g = {"CashAndCashEquivalentsAtCarryingValue": {"units": {"USD": [{"end": "2026-06-30", "val": cash, "filed": "2026-08-01", "form": "10-Q"}]}}}
    if dil:
        g["WeightedAverageNumberOfDilutedSharesOutstanding"] = {"units": {"shares": [{"start": "2026-04-01", "end": "2026-06-30", "val": dil, "filed": "2026-08-01"}]}}
    dei = {"EntityCommonStockSharesOutstanding": {"units": {"shares": [{"end": "2026-07-30", "val": cover, "filed": "2026-08-01"}]}}} if cover else {}
    return {"facts": {"us-gaap": g, "dei": dei}}


def names(fl):
    return {x["flag"] for x in fl}


class Synthetic(unittest.TestCase):
    T = dt.date(2026, 11, 16)

    def test_cash_and_net_cash(self):
        sq = {"market_value_usd_b": 1.0, "Q4": {"net_cash_usd_m": 1500}, "price": {"session": "2026-11-13"}}
        fl = names(sanity.flags(sq, sub(files=True), cf(cash=2e9), run_date=self.T))
        self.assertTrue({"cash_above_market_value", "net_cash_above_market_value"} <= fl)
        self.assertNotIn("stale_price", fl)

    def test_despac_and_history(self):
        s = sub(names=("Example Acquisition Corp",), rows=[("8-K", "2026-03-01", "", "2.01,9.01"), ("10-K", "2026-02-01", "2025-12-31", "")])
        s["formerNames"][0]["to"] = "2026-03-01T00:00:00.000Z"
        fl = names(sanity.flags({"market_value_usd_b": 1}, s, cf(), run_date=self.T))
        self.assertTrue({"possible_despac", "short_filing_history"} <= fl)
        self.assertNotIn("possible_despac", names(sanity.flags({"market_value_usd_b": 1}, sub(files=True), cf(), run_date=self.T)))

    def test_spike_shares_basis_stale(self):
        uw = {"uw2": {"S2_ttm_over_mean3": 2.4}}
        s = sub(rows=[("10-K", "2026-09-20", "2026-07-31", ""), ("10-Q", "2026-05-30", "2026-04-30", "")], files=True)
        sq = {"market_value_usd_b": 1, "basis": "FY0", "price": {"session": "2026-11-01"}}
        fl = sanity.flags(sq, s, cf(cover=200e6, dil=100e6), uw, self.T)
        self.assertTrue({"owner_cash_spike", "shares_mismatch", "annual_basis_kind", "stale_price"} <= names(fl))
        self.assertIn("current annual", next(x["detail"] for x in fl if x["flag"] == "annual_basis_kind"))

    def test_cpi_gaps(self):
        months = {(y, m): 1.0 for y in (2021, 2022, 2024) for m in range(1, 13)}
        months[(2025, 1)] = 1.0
        self.assertEqual(sanity.cpi_gaps(months, 2021, 2025), [2023])


def stored(url_end, kind):
    best = None
    for e in s1.manifest():
        if e["http_status"] == 200 and e["url"].endswith(url_end) and kind in e["url"] and (best is None or e["fetched_at_utc"] > best["fetched_at_utc"]):
            best = e
    return json.loads(s1.load_verified(best["local_file"])) if best else None


class Stored(unittest.TestCase):
    """S1-S3 on stored files (no requests)."""
    T = dt.date(2026, 11, 16)

    def run_rec(self, t):
        ps = sorted((SQ / "uwb" / "runs").glob(f"{t}_*.json"))
        return json.loads(ps[-1].read_text()) if ps else None

    def flags_for(self, t):
        o = self.run_rec(t)
        s = stored(f"CIK{o['cik']:010d}.json", "submissions")
        c = stored(f"CIK{o['cik']:010d}.json", "companyfacts")
        return sanity.flags(o["sq"], s, c, o["uw"], self.T)

    def test_S1_despac(self):
        self.assertIn("possible_despac", names(self.flags_for("SHAZ")))
        agl = stored("CIK0002074973.json", "submissions")
        self.assertTrue(sanity.despac_signals(agl, self.T))
        for t in ("UBER", "ADBE"):
            self.assertNotIn("possible_despac", names(self.flags_for(t)))
        P = json.loads((SQ / "wl1" / "wl1_pool.json").read_text())["companies"]
        for t in ("BDC", "VST", "PRIM", "SMR"):  # ordinary acquisitions; SPAC mergers long before the latest 10-K
            sb = stored(f"CIK{P[t]['cik']:010d}.json", "submissions")
            self.assertFalse(sanity.despac_signals(sb, self.T), t)

    def test_S2_cash(self):
        self.assertIn("cash_above_market_value", names(self.flags_for("SHAZ")))

    def test_S3_basis(self):
        intu = [x for x in self.flags_for("INTU") if x["flag"] == "annual_basis_kind"]
        snps = [x for x in self.flags_for("SNPS") if x["flag"] == "annual_basis_kind"]
        self.assertIn("current annual", intu[0]["detail"])
        self.assertIn("fallback", snps[0]["detail"])


@unittest.skipUnless(sorted((Path.home() / "investment-engine-private").glob("holdings_*.txt")), "no private holdings file")
class Privacy(unittest.TestCase):
    """P1-P3 in a throwaway git repo; the guard reads the real private holdings file (nothing is printed or committed)."""

    def run_guard(self, files):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d], check=True)
            for name, text in files.items():
                p = Path(d) / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text)
            subprocess.run(["git", "-C", d, "add", "-A"], check=True)
            return subprocess.run([sys.executable, "-I", "-B", str(REPO / "tools" / "privacy_guard.py"), "--staged", "--repo", d],
                                  capture_output=True, text=True)

    def holding(self):
        line = sorted((Path.home() / "investment-engine-private").glob("holdings_*.txt"))[-1].read_text().splitlines()
        big = [x.split() for x in line if len(x.split()) == 3 and float(x.split()[2].replace("$", "").replace(",", "")) >= 1000]
        return big[0]

    def test_P1_value_blocked(self):
        t, sh, v = self.holding()
        r = self.run_guard({"notes.md": f"position worth {v} today\n"})
        self.assertEqual(r.returncode, 1)
        self.assertNotIn(v, r.stdout)  # the guard never prints the value

    def test_P2_tickers_alone_pass(self):
        t, _, _ = self.holding()
        r = self.run_guard({"research.md": f"Underwriting {t}: owner cash $1.2B, bear case +3%.\n"})
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_P3_private_name_blocked(self):
        r = self.run_guard({"diagnostics/watchlist.json": "{}\n"})
        self.assertEqual(r.returncode, 1)


if __name__ == "__main__":
    unittest.main()
