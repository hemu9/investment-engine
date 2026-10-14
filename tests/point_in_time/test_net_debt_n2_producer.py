"""Net-debt N2, producer side (`metric_observations_from_xbrl_facts`, P0 under OPERATIONAL_REPLAY_AS_OF). Owner
approval 2026-10-13 of docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md Revision 5 (§11); acceptance tests in
docs/S0_NET_DEBT_N2_IMPLEMENTATION.md §5.

- N2-A/N2-B: one observation per distinct component variant, bound to its canonical instant chunk; strings, booleans
  and non-finite values are refused; equivalent spellings are one variant.
- RFC §3.5: prevalidated, staged writes with no cross-repository transaction; replay; canonical-text order.
- N2-D: availability from the accession's acceptance, or the latest plausible bound on contradicting evidence.
- P0: V-N2 eligibility, exact component comparison, units, and the exact representation checks.
- N2-F: legacy (pre-N2) records are never touched; NET_DEBT ids are unchanged.

All facts are SYNTHETIC, SEC-response-shaped fixtures for one invented filer. They are not market evidence.
"""

from __future__ import annotations

import datetime as dt
import decimal
import unittest
from typing import Any

from investment_engine.point_in_time.documents import RawDocumentContent, SourceChunk
from investment_engine.point_in_time.errors import ProvenanceError
from investment_engine.point_in_time.market_data import metric_observations_from_xbrl_facts
from investment_engine.point_in_time.metrics import MetricValueCategory
from investment_engine.point_in_time.net_debt_variants import (
    VerifiedInstantVariant,
    instant_chunk_locator,
    instant_variant_key,
    parse_instant_fact_text,
    verify_instant_variant,
)
from investment_engine.point_in_time.period_identity import (
    JsonNonNumericConstant,
    JsonNumberToken,
    NumericTokenOrigin,
    fact_chunk_id,
    fact_observation_id,
    fact_value_token,
)
from tests.expectations.fixtures import new_engine_bundle
from tests.point_in_time.fixtures import make_derived_observation, make_document, make_fact_observation, utc

COMPANY, CIK = "N2CO", 7777
K, Q = "0007777-26-000001", "0007777-26-000002"
ACCEPTED = {K: utc(2026, 2, 20, 21), Q: utc(2026, 5, 1, 21)}
FILED = {K: "2026-02-20", Q: "2026-05-01"}
END = "2025-12-31"
E = utc(2025, 12, 31)
R1, R2, R3 = utc(2026, 9, 1), utc(2026, 10, 1), utc(2026, 11, 1)
LATER = utc(2030, 1, 1)
NET_DEBT_ID = f"XBRL-{CIK}-NET_DEBT-{K}-{END}"
R2_BASE = {"LongTermDebtNoncurrent": [("USD", "700")], "DebtCurrent": [("USD", "100")],
           "CashAndCashEquivalentsAtCarryingValue": [("USD", "200")]}
NO_VALUE = object()


def with_(**changes) -> dict:
    return {**R2_BASE, **changes}


def response(spec: dict, accn: str = K) -> dict:
    """spec: concept -> list of (unit, value[, overrides]). A string value is a JSON numeric token, as the SEC decoder
    produces it; anything else is passed as given. `overrides` replaces or (with NO_VALUE) removes fact fields."""
    out: dict = {}
    for concept, facts in spec.items():
        units: dict = {}
        for item in facts:
            unit, value = item[0], item[1]
            fact: dict[str, Any] = {"end": END, "val": JsonNumberToken(value) if isinstance(value, str) else value,
                                    "accn": accn, "form": "10-K", "filed": FILED.get(accn), "fy": 2025, "fp": "FY"}
            for key, override in (item[2] if len(item) > 2 else {}).items():
                if override is NO_VALUE:
                    fact.pop(key, None)
                else:
                    fact[key] = override
            units.setdefault(unit, []).append(fact)
        out[("us-gaap", concept)] = {"units": units}
    return out


def run(bundle, spec: dict, *, recorded_at: dt.datetime = R1, accn: str = K, metric_observations=None, accepted=None):
    result = metric_observations_from_xbrl_facts(
        company_id=COMPANY, cik=CIK, concept_responses=response(spec, accn), filing_accepted_at=accepted or ACCEPTED,
        documents=bundle["documents"], metric_observations=metric_observations or bundle["metric_observations"],
        chunks=bundle["chunks"], period_identities=bundle["period_identities"], run_id=f"n2-{recorded_at:%m%d}",
        methodology_version="n2-test", ingested_at=recorded_at, recorded_at=recorded_at,
    )
    return result, [o for o in result.observations if o.metric_id == "NET_DEBT"]


def visible(bundle, metric_id: str, as_of: dt.datetime = LATER):
    return bundle["metric_observations"].research_as_of(metric_id, COMPANY, as_of)


def variant_id(concept: str, metric_id: str, value: str, unit: str = "USD", accn: str = K) -> str:
    return fact_observation_id(CIK, metric_id, instant_variant_key(
        taxonomy="us-gaap", concept=concept, unit=unit, end=END, accn=accn, val_token=value))


def any_skip(result, *fragments: str) -> bool:
    return any(all(f in s for f in fragments) for s in result.skipped)


class VariantIdentityTests(unittest.TestCase):
    def test_each_written_variant_is_bound_to_its_verified_canonical_chunk(self) -> None:
        bundle = new_engine_bundle()
        result, (net_debt,) = run(bundle, R2_BASE)
        (debt_current,) = visible(bundle, "DEBT_CURRENT")
        self.assertEqual(debt_current.observation_id, variant_id("DebtCurrent", "DEBT_CURRENT", "100"))
        self.assertEqual(debt_current.category, MetricValueCategory.FACT)
        self.assertEqual(debt_current.source_id, f"SEC-XBRL-FILING-{K}")
        chunk = bundle["chunks"].get(debt_current.source_chunk_id)
        self.assertEqual(chunk.locator, instant_chunk_locator(taxonomy="us-gaap", concept="DebtCurrent", unit="USD",
                                                              end=END, accn=K))
        self.assertEqual(chunk.chunk_id, fact_chunk_id(chunk.raw_text.text))
        self.assertEqual(parse_instant_fact_text(chunk.raw_text.text)["val_token"], "100")
        verified = verify_instant_variant(debt_current, bundle["chunks"])
        self.assertIsInstance(verified, VerifiedInstantVariant)
        self.assertEqual((verified.unit, verified.canonical_decimal), ("USD", "100"))
        # NET_DEBT keeps its id, category, formula text and float arithmetic.
        self.assertEqual(net_debt.observation_id, NET_DEBT_ID)
        self.assertEqual(net_debt.category, MetricValueCategory.DERIVED)
        self.assertEqual(net_debt.reported_value, 600.0)
        self.assertEqual(net_debt.derivation.formula,
                         "net_debt = long_term_debt_noncurrent + debt_current - cash_and_equivalents "
                         "[R2_NONCURRENT_PLUS_DEBT_CURRENT]")
        self.assertEqual(result.concepts_used["DEBT_CURRENT"], "us-gaap:DebtCurrent")

    def test_two_values_within_one_response_are_two_stored_variants_and_no_value_is_chosen(self) -> None:
        bundle = new_engine_bundle()
        result, net_debt = run(bundle, with_(DebtCurrent=[("USD", "100"), ("USD", "150")]))
        self.assertEqual(net_debt, [])
        self.assertEqual(sorted(o.reported_value for o in visible(bundle, "DEBT_CURRENT")), [100.0, 150.0])
        self.assertTrue(any_skip(result, "inconsistent component values ['DEBT_CURRENT']"), result.skipped)

    def test_a_later_runs_differing_value_is_stored_and_refuses_the_date_c09(self) -> None:
        bundle = new_engine_bundle()
        _, (stored,) = run(bundle, R2_BASE)
        result, net_debt = run(bundle, with_(DebtCurrent=[("USD", "150")]), recorded_at=R2)
        self.assertEqual(net_debt, [])
        self.assertEqual(sorted(o.reported_value for o in visible(bundle, "DEBT_CURRENT")), [100.0, 150.0])
        self.assertTrue(any_skip(result, "inconsistent component values ['DEBT_CURRENT']"), result.skipped)
        self.assertTrue(any_skip(result, f"stored {NET_DEBT_ID!r} is not reproduced"), result.skipped)
        self.assertIs(bundle["metric_observations"].get(NET_DEBT_ID), stored)
        # A third run reporting only 100 again writes nothing: the 150 claim stays (J11).
        third, net_debt = run(bundle, R2_BASE, recorded_at=R3)
        self.assertEqual((third.observations, net_debt), ((), []))
        self.assertTrue(any_skip(third, "inconsistent component values ['DEBT_CURRENT']"), third.skipped)

    def test_equivalent_spellings_are_one_variant_whose_first_canonical_chunk_stays(self) -> None:
        for order in (["100", "100.0"], ["100.0", "100"]):
            with self.subTest(order=order):
                bundle = new_engine_bundle()
                result, (net_debt,) = run(bundle, with_(DebtCurrent=[("USD", v) for v in order]))
                (debt_current,) = visible(bundle, "DEBT_CURRENT")
                text = bundle["chunks"].get(debt_current.source_chunk_id).raw_text.text
                # Canonical-text order within the response: the same chunk whatever the response order.
                self.assertEqual(parse_instant_fact_text(text)["val_token"], "100")
                self.assertTrue(any_skip(result, "different spelling or metadata"), result.skipped)
                self.assertEqual(net_debt.reported_value, 600.0)
                replay, net_debt = run(bundle, with_(DebtCurrent=[("USD", "1e2")]), recorded_at=R2)
                self.assertEqual((replay.observations, net_debt), ((), []))
                self.assertTrue(any_skip(replay, "different spelling or metadata"), replay.skipped)
                self.assertIs(visible(bundle, "DEBT_CURRENT")[0], debt_current)

    def test_an_identical_replay_writes_and_reports_nothing(self) -> None:
        bundle = new_engine_bundle()
        run(bundle, R2_BASE)
        replay, net_debt = run(bundle, R2_BASE, recorded_at=R2)
        self.assertEqual((replay.observations, net_debt), ((), []))
        self.assertFalse(any_skip(replay, "spelling"), replay.skipped)
        self.assertFalse(any_skip(replay, "not reproduced"), replay.skipped)

    def test_float_colliding_decimals_are_two_variants_that_differ_exactly(self) -> None:
        bundle = new_engine_bundle()
        run(bundle, with_(DebtCurrent=[("USD", "9007199254740992")]))
        result, net_debt = run(bundle, with_(DebtCurrent=[("USD", "9007199254740993")]), recorded_at=R2)
        values = visible(bundle, "DEBT_CURRENT")
        self.assertEqual(len({o.observation_id for o in values}), 2)
        self.assertEqual({o.reported_value for o in values}, {9007199254740992.0})
        self.assertEqual(net_debt, [])
        self.assertTrue(any_skip(result, "inconsistent component values ['DEBT_CURRENT']"), result.skipped)

    def test_an_already_parsed_number_is_canonicalized_without_an_origin_claim(self) -> None:
        bundle = new_engine_bundle()
        run(bundle, with_(DebtCurrent=[("USD", 100.0)], LongTermDebtNoncurrent=[("USD", 700)]))
        for metric_id in ("DEBT_CURRENT", "LONG_TERM_DEBT_NONCURRENT"):
            (observation,) = visible(bundle, metric_id)
            fact = parse_instant_fact_text(bundle["chunks"].get(observation.source_chunk_id).raw_text.text)
            self.assertEqual(fact["val_token_origin"], NumericTokenOrigin.PARSED_VALUE_CANONICALIZED.value)


class ValueRuleTests(unittest.TestCase):
    def test_strings_booleans_and_non_finite_values_are_refused_and_never_written(self) -> None:
        cases = {"STRING_VALUE": "100", "NON_NUMERIC_VALUE": True, "NON_FINITE_VALUE": JsonNonNumericConstant("Infinity")}
        for reason, value in {**cases, "NON_FINITE_VALUE (nan)": float("nan"),
                              "NON_FINITE_VALUE (token)": JsonNumberToken("1e400")}.items():
            with self.subTest(reason):
                bundle = new_engine_bundle()
                spec = with_(DebtCurrent=[("USD", value)])
                if isinstance(value, str):
                    spec = with_(DebtCurrent=[("USD", 0, {"val": value})])
                result, net_debt = run(bundle, spec)
                self.assertEqual(visible(bundle, "DEBT_CURRENT"), ())
                self.assertEqual(net_debt, [])
                self.assertTrue(any_skip(result, f"refused ({reason.split(' ')[0]})"), result.skipped)
                self.assertTrue(any_skip(result, "no complete debt representation"), result.skipped)


class MalformedEvidenceTests(unittest.TestCase):
    def test_malformed_facts_are_typed_skips_and_never_written(self) -> None:
        cases = {
            "missing accn/end/val": ({"accn": NO_VALUE}, "malformed XBRL fact (missing accn/end/val)"),
            "a non-string accession without an acceptance": ({"accn": 7777}, "no real filing_accepted_at timestamp"),
            "a non-string accession with an acceptance": ({"accn": 7777}, "must be strings"),
            "a non-string period end": ({"end": 20251231}, "must be strings"),
            "a period end that is not a date": ({"end": "2025-02-30"}, "malformed XBRL fact"),
            "an unencodable field": ({"form": {"x": 1}}, "cannot be canonically encoded"),
            "a non-numeric constant in a metadata field": ({"fy": JsonNonNumericConstant("NaN")}, "cannot be canonically encoded"),
        }
        for label, (overrides, fragment) in cases.items():
            with self.subTest(label):
                bundle = new_engine_bundle()
                accepted = {**ACCEPTED, 7777: ACCEPTED[K]} if label.endswith("with an acceptance") else None
                result, _ = run(bundle, with_(DebtCurrent=[("USD", "100", overrides)]), accepted=accepted)
                self.assertEqual(visible(bundle, "DEBT_CURRENT"), ())
                self.assertTrue(any_skip(result, "DEBT_CURRENT", fragment), result.skipped)

    def test_a_variant_its_own_chunk_would_not_verify_is_never_written(self) -> None:
        # "2025-1-31" parses as a date, but the observation's date is not the chunk's `end` text: V-N2 would refuse it.
        bundle = new_engine_bundle()
        result, _ = run(bundle, with_(DebtCurrent=[("USD", "100", {"end": "2025-1-31"})]))
        self.assertEqual(bundle["metric_observations"].research_as_of("DEBT_CURRENT", COMPANY, LATER), ())
        self.assertTrue(any_skip(result, "not written", "V-N2: END_NOT_THE_OBSERVATION_DATE"), result.skipped)

    def test_a_stored_component_that_fails_verification_is_excluded_with_its_reason(self) -> None:
        # A chunk-bound DEBT_CURRENT under a variant-shaped id whose chunk states another concept.
        bundle = new_engine_bundle()
        bundle["documents"].add(make_document(f"SEC-XBRL-FILING-{K}", "filing", source_type="SEC_XBRL_FILING",
                                              publicly_available_at=ACCEPTED[K], ingested_at=R1, recorded_at=R1))
        token = fact_value_token(JsonNumberToken("100"))
        from investment_engine.point_in_time.net_debt_variants import instant_fact_text
        text = instant_fact_text(taxonomy="us-gaap", concept="LongTermDebtCurrent", unit="USD", end=END, accn=K,
                                 form="10-K", filed=FILED[K], fy=2025, fp="FY", token=token)
        raw = RawDocumentContent(text)
        chunk = SourceChunk(chunk_id=fact_chunk_id(text), document_version_id=f"SEC-XBRL-FILING-{K}", locator="x",
                            raw_text=raw, content_hash=raw.content_hash(), publicly_available_at=ACCEPTED[K],
                            ingested_at=R1, recorded_at=R1)
        bundle["chunks"].add(chunk)
        bad_id = variant_id("LongTermDebtCurrent", "DEBT_CURRENT", "100")
        bundle["metric_observations"].add(make_fact_observation(
            bad_id, "DEBT_CURRENT", COMPANY, 100.0, effective_at=E, publicly_available_at=ACCEPTED[K], ingested_at=R1,
            recorded_at=R1, source_id=f"SEC-XBRL-FILING-{K}", source_chunk_id=chunk.chunk_id,
            source_content_hash=chunk.content_hash))
        result, net_debt = run(bundle, {"LongTermDebtNoncurrent": [("USD", "700")],
                                        "CashAndCashEquivalentsAtCarryingValue": [("USD", "200")]}, recorded_at=R2)
        self.assertEqual(net_debt, [])
        self.assertTrue(any_skip(result, f"{bad_id} (DEBT_CURRENT: UNVERIFIED_VARIANT_PROVENANCE:CONCEPT_NOT_THIS_COMPONENT)"),
                        result.skipped)
        self.assertTrue(any_skip(result, "no complete debt representation"), result.skipped)


class _FailingObservationAdds:
    """A metric repository whose `add` raises for component instants while `fail` is set; every other call is the
    real repository's."""

    def __init__(self, inner) -> None:
        self._inner = inner
        self.fail = True

    def add(self, observation) -> None:
        if self.fail and observation.metric_id == "DEBT_CURRENT":
            raise RuntimeError("simulated repository failure on the observation write")
        self._inner.add(observation)

    def __getattr__(self, name: str):
        return getattr(self._inner, name)


class StagedWriteTests(unittest.TestCase):
    def test_a_failure_part_way_leaves_document_and_chunk_but_never_an_observation_and_a_rerun_completes(self) -> None:
        bundle = new_engine_bundle()
        failing = _FailingObservationAdds(bundle["metric_observations"])
        with self.assertRaisesRegex(RuntimeError, "simulated repository failure"):
            run(bundle, R2_BASE, metric_observations=failing)
        self.assertEqual(visible(bundle, "DEBT_CURRENT"), ())
        orphan_chunks = [c for c in bundle["chunks"].for_document_version(f"SEC-XBRL-FILING-{K}")
                         if parse_instant_fact_text(c.raw_text.text)["concept"] == "DebtCurrent"]
        self.assertEqual(len(orphan_chunks), 1)  # an orphan chunk is not a claim: nothing reads it but an observation
        failing.fail = False
        result, (net_debt,) = run(bundle, R2_BASE, recorded_at=R2, metric_observations=failing)
        (debt_current,) = visible(bundle, "DEBT_CURRENT")
        self.assertEqual(debt_current.source_chunk_id, orphan_chunks[0].chunk_id)  # the stored chunk is reused
        self.assertEqual(net_debt.reported_value, 600.0)

    def test_the_repository_refuses_an_observation_whose_chunk_does_not_exist(self) -> None:
        bundle = new_engine_bundle()
        bundle["documents"].add(make_document(f"SEC-XBRL-FILING-{K}", "filing", source_type="SEC_XBRL_FILING",
                                              publicly_available_at=ACCEPTED[K], ingested_at=R1, recorded_at=R1))
        with self.assertRaisesRegex(ProvenanceError, "does not exist"):
            bundle["metric_observations"].add(make_fact_observation(
                variant_id("DebtCurrent", "DEBT_CURRENT", "100"), "DEBT_CURRENT", COMPANY, 100.0, effective_at=E,
                publicly_available_at=ACCEPTED[K], ingested_at=R1, recorded_at=R1, source_id=f"SEC-XBRL-FILING-{K}",
                source_chunk_id="XBRL-FACT-" + "0" * 64))


class AvailabilityTests(unittest.TestCase):
    def test_a_variant_is_public_at_its_accessions_acceptance_whether_retrieved_first_or_later(self) -> None:
        bundle = new_engine_bundle()
        run(bundle, R2_BASE)
        run(bundle, with_(DebtCurrent=[("USD", "100"), ("USD", "150")]), recorded_at=R2)  # A1: partial, then full
        late = bundle["metric_observations"].get(variant_id("DebtCurrent", "DEBT_CURRENT", "150"))
        self.assertEqual((late.publicly_available_at, late.recorded_at), (ACCEPTED[K], R2))
        chunk = bundle["chunks"].get(late.source_chunk_id)
        self.assertEqual(chunk.publicly_available_at, ACCEPTED[K])
        # Operational replay at a system time before run 2 sees what the system then held: 100 only.
        before = bundle["metric_observations"].operational_replay_as_of_at_period("DEBT_CURRENT", COMPANY, utc(2026, 9, 15),
                                                                                 effective_at=E)
        self.assertEqual([o.reported_value for o in before], [100.0])

    def test_contradicting_or_missing_filing_dates_take_the_latest_plausible_bound(self) -> None:
        for label, overrides in {"filed after the acceptance (A3)": {"filed": "2026-06-01"},
                                 "filed missing": {"filed": NO_VALUE}, "filed unparseable": {"filed": "2026-02-30"},
                                 "filed not a string": {"filed": 20260220}}.items():
            with self.subTest(label):
                bundle = new_engine_bundle()
                run(bundle, R2_BASE)
                run(bundle, with_(DebtCurrent=[("USD", "150", overrides)]), recorded_at=R2)
                late = bundle["metric_observations"].get(variant_id("DebtCurrent", "DEBT_CURRENT", "150"))
                self.assertEqual(late.publicly_available_at, R2)  # max(acceptance, this run's ingested_at)
                self.assertEqual(bundle["chunks"].get(late.source_chunk_id).publicly_available_at, R2)

    def test_a_derivation_is_public_when_its_latest_input_is(self) -> None:
        bundle = new_engine_bundle()
        _, (net_debt,) = run(bundle, with_(DebtCurrent=[("USD", "100", {"filed": "2026-06-01"})]))
        self.assertEqual(net_debt.publicly_available_at, R1)


class P0ExactComparisonTests(unittest.TestCase):
    def test_units_are_never_converted_or_preferred(self) -> None:
        cases = {
            "J6 equal numbers in two units for one component": (with_(DebtCurrent=[("USD", "100"), ("EUR", "100")]),
                                                                "COMPONENT_UNITS_DIFFER: ['DEBT_CURRENT']"),
            "J7 debt in USD, cash in EUR": (with_(CashAndCashEquivalentsAtCarryingValue=[("EUR", "200")]),
                                            "MIXED_UNITS: the filing's components at this date carry recorded units ['EUR', 'USD']"),
        }
        for label, (spec, fragment) in cases.items():
            with self.subTest(label):
                bundle = new_engine_bundle()
                result, net_debt = run(bundle, spec)
                self.assertEqual(net_debt, [])
                self.assertTrue(any_skip(result, fragment), result.skipped)

    def test_representations_and_the_cross_check_are_compared_exactly(self) -> None:
        big = "9007199254740992"
        cases = {
            "X1 R1 vs R2 equal only as floats": ({"LongTermDebtNoncurrent": [("USD", big)], "DebtCurrent": [("USD", "0")],
                                                  "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")],
                                                  "DebtLongtermAndShorttermCombinedAmount": [("USD", "9007199254740993")]},
                                                 "conflicting debt representations"),
            "X2 the cross-check equal only as floats": ({"LongTermDebtNoncurrent": [("USD", big)],
                                                         "LongTermDebtCurrent": [("USD", "0")],
                                                         "ShortTermBorrowings": [("USD", "0")],
                                                         "LongTermDebt": [("USD", "9007199254740993")],
                                                         "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]},
                                                        "conflicting debt representations"),
            "L1 1E28 + 1 vs 1E28": ({"LongTermDebtNoncurrent": [("USD", "1" + "0" * 28)], "DebtCurrent": [("USD", "1")],
                                     "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")],
                                     "DebtLongtermAndShorttermCombinedAmount": [("USD", "1" + "0" * 28)]},
                                    "conflicting debt representations"),
            "L1b 1E30 + 1E-30 vs 1E30": ({"LongTermDebtNoncurrent": [("USD", "1e30")], "DebtCurrent": [("USD", "1e-30")],
                                          "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")],
                                          "DebtLongtermAndShorttermCombinedAmount": [("USD", "1e30")]},
                                         "conflicting debt representations"),
        }
        for precision in (5, 28, 200):
            for label, (spec, fragment) in cases.items():
                with self.subTest(label, precision=precision), decimal.localcontext() as context:
                    context.prec = precision
                    bundle = new_engine_bundle()
                    result, net_debt = run(bundle, spec)
                    self.assertEqual(net_debt, [])
                    self.assertTrue(any_skip(result, fragment), result.skipped)

    def test_agreement_only_exact_arithmetic_establishes_derives_with_float_valuation_arithmetic(self) -> None:
        cases = {
            "X3 0.1 + 0.2 vs combined 0.3": ({"LongTermDebtNoncurrent": [("USD", "0.1")], "DebtCurrent": [("USD", "0.2")],
                                              "DebtLongtermAndShorttermCombinedAmount": [("USD", "0.3")],
                                              "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]},
                                             0.30000000000000004),
            "L1d ...789.5 + 0.5 vs ...790": ({"LongTermDebtNoncurrent": [("USD", "12345678901234567890123456789.5")],
                                              "DebtCurrent": [("USD", "0.5")],
                                              "DebtLongtermAndShorttermCombinedAmount": [("USD", "12345678901234567890123456790")],
                                              "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]},
                                             12345678901234567890123456789.5 + 0.5),
        }
        for precision in (5, 28, 200):
            for label, (spec, value) in cases.items():
                with self.subTest(label, precision=precision), decimal.localcontext() as context:
                    context.prec = precision
                    bundle = new_engine_bundle()
                    _, (net_debt,) = run(bundle, spec)
                    self.assertEqual(net_debt.reported_value, value)
                    self.assertIn("same-filing consistency check passed: R1_COMBINED_TOTAL agrees (not corroboration)",
                                  net_debt.derivation.formula)


def _legacy_r2(bundle, values=(700.0, 100.0, 200.0), *, net_debt: float | None = 600.0) -> None:
    """A store as the pre-N2 producer left it: legacy-id component FACTs with no chunk, and a NET_DEBT derivation."""
    document_id = f"SEC-XBRL-FILING-{K}"
    if bundle["documents"].get_version(document_id) is None:
        bundle["documents"].add(make_document(document_id, f"SEC XBRL-tagged filing, accession {K}, CIK {CIK}",
                                              source_type="SEC_XBRL_FILING", publicly_available_at=ACCEPTED[K],
                                              ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1)))
    ids = []
    for metric_id, value in zip(("LONG_TERM_DEBT_NONCURRENT", "DEBT_CURRENT", "CASH_AND_EQUIVALENTS"), values):
        legacy_id = f"XBRL-{CIK}-{metric_id}-{K}-INSTANT-{END}"
        bundle["metric_observations"].add(make_fact_observation(
            legacy_id, metric_id, COMPANY, value, effective_at=E, publicly_available_at=ACCEPTED[K],
            ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1), source_id=document_id))
        ids.append(legacy_id)
    if net_debt is not None:
        bundle["metric_observations"].add(make_derived_observation(
            NET_DEBT_ID, "NET_DEBT", COMPANY, net_debt, effective_at=E, publicly_available_at=ACCEPTED[K],
            ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1), input_observation_ids=tuple(ids),
            formula="net_debt = long_term_debt_noncurrent + debt_current - cash_and_equivalents [R2_NONCURRENT_PLUS_DEBT_CURRENT]"))


class LegacyStoreTests(unittest.TestCase):
    def test_x6_re_ingestion_writes_variants_beside_legacy_records_and_the_derivation_replays(self) -> None:
        bundle = new_engine_bundle()
        _legacy_r2(bundle)
        before = {o.observation_id: o for m in ("LONG_TERM_DEBT_NONCURRENT", "DEBT_CURRENT", "CASH_AND_EQUIVALENTS", "NET_DEBT")
                  for o in visible(bundle, m)}
        result, net_debt = run(bundle, R2_BASE, recorded_at=R2)
        self.assertEqual(net_debt, [])
        self.assertFalse(any_skip(result, "not reproduced"), result.skipped)
        self.assertEqual(len(visible(bundle, "DEBT_CURRENT")), 2)  # legacy and variant, never merged or labelled
        for observation_id, observation in before.items():
            self.assertIs(bundle["metric_observations"].get(observation_id), observation)

    def test_x5_a_recorded_decimal_a_legacy_float_cannot_represent_is_unestablished(self) -> None:
        bundle = new_engine_bundle()
        _legacy_r2(bundle, (0.0, 9007199254740992.0, 0.0), net_debt=9007199254740992.0)
        result, net_debt = run(bundle, {"LongTermDebtNoncurrent": [("USD", "0")],
                                        "DebtCurrent": [("USD", "9007199254740993")],
                                        "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]}, recorded_at=R2)
        self.assertEqual(net_debt, [])
        self.assertTrue(any_skip(result, "EXACT_COMPARISON_UNESTABLISHED: ['DEBT_CURRENT']"), result.skipped)
        self.assertTrue(any_skip(result, f"stored {NET_DEBT_ID!r} is not reproduced"), result.skipped)

    def test_a2_a_variant_in_another_unit_beside_legacy_records_is_mixed_units(self) -> None:
        bundle = new_engine_bundle()
        _legacy_r2(bundle)
        result, net_debt = run(bundle, with_(DebtCurrent=[("EUR", "100")]), recorded_at=R2)
        self.assertEqual(net_debt, [])
        self.assertTrue(any_skip(result, "MIXED_UNITS"), result.skipped)

    def test_a2b_a_lone_variant_in_another_unit_cannot_be_checked_against_legacy_evidence(self) -> None:
        # A2b, an accepted limitation: the legacy floats carry no unit, so only one recorded unit exists (EUR) and
        # the legacy derivation replays. N2-ALT-6, which would refuse it, is not authorized.
        bundle = new_engine_bundle()
        _legacy_r2(bundle)
        result, net_debt = run(bundle, {"DebtCurrent": [("EUR", "100")]}, recorded_at=R2)
        self.assertEqual(net_debt, [])
        self.assertFalse(any_skip(result, "not reproduced"), result.skipped)
        self.assertFalse(any_skip(result, "MIXED_UNITS"), result.skipped)


# ---------------------------------------------------------------------------------------------------------------
# Owner review of #35 (2026-10-14): accepted values whose exact digits exceed CPython's integer-string conversion
# limit. Added before the repair as expected failures at 64095e0; the repair removes the markers.
# ---------------------------------------------------------------------------------------------------------------

def _tenth_power(exponent: int):
    from fractions import Fraction
    return Fraction(10) ** exponent


def _exact_of(bundle, metric_id: str):
    (observation,) = visible(bundle, metric_id)
    return verify_instant_variant(observation, bundle["chunks"]).exact


class _FailingAdds:
    """A metric repository whose `add` raises for one metric while `fail` is set (a run interrupted part-way)."""

    def __init__(self, inner, metric_id: str) -> None:
        self._inner, self._metric_id, self.fail = inner, metric_id, True

    def add(self, observation) -> None:
        if self.fail and observation.metric_id == self._metric_id:
            raise RuntimeError(f"simulated interruption before {self._metric_id} is written")
        self._inner.add(observation)

    def __getattr__(self, name: str):
        return getattr(self._inner, name)


class LongExactAmountProducerTests(unittest.TestCase):
    def setUp(self) -> None:
        from tests.point_in_time.test_net_debt_variants import numeric_settings
        self._settings = numeric_settings
        self._before = numeric_settings()

    def tearDown(self) -> None:
        self.assertEqual(self._settings(), self._before)  # no process-wide numeric setting is changed

    @unittest.expectedFailure  # at 64095e0: verification of the 1e-5000 variant raised the integer-string error
    def test_owner_case_1_an_accepted_tiny_value_is_ingested_and_derived(self) -> None:
        bundle = new_engine_bundle()
        result, (net_debt,) = run(bundle, {"LongTermDebtNoncurrent": [("USD", "1e-5000")], "DebtCurrent": [("USD", "0")],
                                           "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]})
        self.assertEqual(net_debt.reported_value, 0.0)  # master's producer also derives 0.0
        self.assertEqual(_exact_of(bundle, "LONG_TERM_DEBT_NONCURRENT"), _tenth_power(-5000))
        self.assertFalse(any_skip(result, "not written"), result.skipped)

    @unittest.expectedFailure  # at 64095e0: rendering the exact representation total raised the integer-string error
    def test_owner_case_2_a_sum_whose_coefficient_exceeds_the_limit_is_derived_and_rendered(self) -> None:
        spec = {"LongTermDebtNoncurrent": [("USD", "1e200")], "DebtCurrent": [("USD", "1e-4200")],
                "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]}
        bundle = new_engine_bundle()
        _, (net_debt,) = run(bundle, spec)
        self.assertEqual(net_debt.reported_value, 1e200)
        self.assertEqual(_exact_of(bundle, "DEBT_CURRENT"), _tenth_power(-4200))
        # A refusal renders the long exact total in full, never truncated.
        bundle = new_engine_bundle()
        result, net_debt = run(bundle, {**spec, "DebtLongtermAndShorttermCombinedAmount": [("USD", "1e200")]})
        self.assertEqual(net_debt, [])
        total = "1" + "0" * 200 + "." + "0" * 4199 + "1"
        self.assertTrue(any_skip(result, "conflicting debt representations",
                                 f"'R2_NONCURRENT_PLUS_DEBT_CURRENT': '{total}'"), [s[:200] for s in result.skipped])

    @unittest.expectedFailure  # at 64095e0: 1e-4301 and the 4,301- and 4,302-digit sums raised
    def test_values_around_the_integer_string_boundary(self) -> None:
        for token in ("1e-4299", "1e-4300", "1e-4301", "1e-4302", "-1e-4301"):
            with self.subTest(token=token):
                bundle = new_engine_bundle()
                _, (net_debt,) = run(bundle, with_(DebtCurrent=[("USD", token)]))
                self.assertEqual(net_debt.reported_value, 500.0)
                expected = _tenth_power(-int(token.split("e-")[1]))
                self.assertEqual(_exact_of(bundle, "DEBT_CURRENT"), -expected if token[0] == "-" else expected)
        for places in (4098, 4099, 4100, 4101):  # coefficients of 4,299 to 4,302 digits; every member fits
            with self.subTest(places=places):
                bundle = new_engine_bundle()
                result, net_debt = run(bundle, {"LongTermDebtNoncurrent": [("USD", "1e200")],
                                                "DebtCurrent": [("USD", f"1e-{places}")],
                                                "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")],
                                                "DebtLongtermAndShorttermCombinedAmount": [("USD", "1e200")]})
                self.assertEqual(net_debt, [])
                total = "1" + "0" * 200 + "." + "0" * (places - 1) + "1"
                self.assertTrue(any_skip(result, f"'R2_NONCURRENT_PLUS_DEBT_CURRENT': '{total}'"), places)

    @unittest.expectedFailure  # at 64095e0: the interrupted run's retry raised the integer-string error
    def test_a_retry_after_partial_ingestion_completes_and_preserves_every_stored_record(self) -> None:
        cases = {
            "interrupted before NET_DEBT (owner case 2)": (
                {"LongTermDebtNoncurrent": [("USD", "1e200")], "DebtCurrent": [("USD", "1e-4200")],
                 "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]}, "NET_DEBT", 1e200),
            "interrupted before cash (a negative exact net amount)": (
                {"LongTermDebtNoncurrent": [("USD", "0")], "DebtCurrent": [("USD", "0")],
                 "CashAndCashEquivalentsAtCarryingValue": [("USD", "1e-5000")]}, "CASH_AND_EQUIVALENTS", 0.0),
        }
        for label, (spec, interrupted, value) in cases.items():
            with self.subTest(label):
                bundle = new_engine_bundle()
                failing = _FailingAdds(bundle["metric_observations"], interrupted)
                with self.assertRaisesRegex(RuntimeError, "simulated interruption"):
                    run(bundle, spec, metric_observations=failing)
                stored = ({o.observation_id: o for o in bundle["metric_observations"]._by_id.values()},
                          dict(bundle["documents"]._by_version), dict(bundle["chunks"]._chunks))
                self.assertEqual(visible(bundle, "NET_DEBT"), ())
                _, (net_debt,) = run(bundle, spec, recorded_at=R2)
                self.assertEqual(net_debt.reported_value, value)
                for observation_id, observation in stored[0].items():
                    self.assertIs(bundle["metric_observations"].get(observation_id), observation)
                for version_id, document in stored[1].items():
                    self.assertIs(bundle["documents"].get_version(version_id), document)
                for chunk_id, chunk in stored[2].items():
                    self.assertIs(bundle["chunks"].get(chunk_id), chunk)


if __name__ == "__main__":
    unittest.main()
