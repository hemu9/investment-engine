"""Annual-period RFC stage 1: `ReportedPeriodIdentity`, its validation and repository, the numeric-token
rule and the D5 matrix (docs/METHOD_CHANGE_RFC_ANNUAL_PERIOD_RECOGNITION_52_53_WEEK.md §6.2-§6.5; §12
cases 3, 5-13, 41-48 and the D5 entries). Records are produced by the REAL producer into real, bound
repositories wherever a case allows; hand-built records are used only to show a validator rejecting them.
All XBRL facts are SYNTHETIC fixtures, not market evidence."""

from __future__ import annotations

import dataclasses
import datetime as dt
import unittest

from investment_engine.point_in_time import market_data
from investment_engine.point_in_time.documents import RawDocumentContent, SourceDocument
from investment_engine.point_in_time.market_data import decode_sec_json
from investment_engine.point_in_time.metrics import MetricValueCategory
from investment_engine.point_in_time.period_identity import (
    AnnualBasePolicy,
    AnnualLengthClass,
    JsonNonNumericConstant,
    JsonNumberToken,
    NumericTokenOrigin,
    PeriodComparability,
    PeriodIdentityValidationError,
    PeriodIdentityVariant,
    ReportedPeriodIdentity,
    ReportedPeriodKind,
    annual_base_policy,
    annual_classes_comparable,
    annual_length_class,
    canonical_decimal,
    classify_elapsed_days,
    compare_reported_periods,
    fact_value_token,
    parse_canonical_fact,
    requires_period_identity,
    validate_fact_duration_record,
)
from investment_engine.point_in_time.temporal import AsOfMode
from tests.point_in_time.period_identity_fixtures import (
    COMPANY,
    K24,
    SHARES,
    TOTAL,
    add_manual_fact,
    fact,
    ingest,
    interrupted_ingest,
    new_bundle,
    record_of,
    utc,
    visible,
)

RECORDED = utc(2026, 9, 1)


def _one_revenue(bundle, start="2024-01-01", end="2024-12-31", val=1000, accn=K24, unit="USD", **metadata):
    ingest(bundle, [(TOTAL, unit, fact(start, end, val, accn, **metadata))], recorded_at=RECORDED)
    (observation,) = [o for o in bundle["observations"].research_as_of("REVENUE", COMPANY, utc(2030, 1, 1))
                      if o.effective_at.date().isoformat() == end and o.reported_value == float(val)]
    return observation


def _chunk_fact(bundle, observation) -> dict:
    return parse_canonical_fact(bundle["chunks"].get(observation.source_chunk_id).raw_text.text)


class RecognitionAndRecordsTests(unittest.TestCase):
    def test_case_3_calendar_years_get_their_neutral_length_classes(self) -> None:
        bundle = new_bundle()
        for start, end in (("2023-01-01", "2023-12-31"), ("2024-01-01", "2024-12-31"), ("2024-12-31", "2026-01-01")):
            ingest(bundle, [(TOTAL, "USD", fact(start, end, 1000, f"0007070-26-{end[:4]}{start[5:7]}"))],
                   recorded_at=RECORDED, accepted_at={f"0007070-26-{end[:4]}{start[5:7]}": utc(2026, 3, 1, 21)})
        classes = sorted((r.elapsed_days, r.annual_length_class)
                         for r in (record_of(bundle, o) for o in visible(bundle, "REVENUE")))
        self.assertEqual(classes, [(364, AnnualLengthClass.ELAPSED_364_365), (365, AnnualLengthClass.ELAPSED_364_365),
                                   (366, AnnualLengthClass.ELAPSED_366)])
        self.assertTrue(all(record_of(bundle, o).period_kind is ReportedPeriodKind.ANNUAL for o in visible(bundle, "REVENUE")))

    def test_case_5_quarter_and_ytd_windows_are_unchanged(self) -> None:
        self.assertEqual([classify_elapsed_days(d) for d in (90, 181, 272)], ["QUARTER", "YTD_HALF", "YTD_THREE_QUARTER"])
        self.assertEqual([classify_elapsed_days(d) for d in (97, 188, 279)], ["OTHER"] * 3)
        # Rule version 1 (stage 1) keeps its 364-366-day annual window; version 2 (stage 2, the current rule)
        # adds exactly 363 and 370. Quarter and YTD windows are identical under both versions.
        self.assertEqual([classify_elapsed_days(d, rule_version="1") for d in (363, 364, 366, 367, 370)],
                         ["OTHER", "ANNUAL", "ANNUAL", "OTHER", "OTHER"])
        self.assertEqual([classify_elapsed_days(d) for d in (362, 363, 364, 365, 366, 367, 369, 370, 371)],
                         ["OTHER", "ANNUAL", "ANNUAL", "ANNUAL", "ANNUAL", "OTHER", "OTHER", "ANNUAL", "OTHER"])
        for version in ("1", "2"):
            self.assertEqual([classify_elapsed_days(d, rule_version=version) for d in (89, 92, 180, 183, 271, 275, 97, 188, 279)],
                             ["QUARTER", "QUARTER", "YTD_HALF", "YTD_HALF", "YTD_THREE_QUARTER", "YTD_THREE_QUARTER",
                              "OTHER", "OTHER", "OTHER"])

    def test_case_6_instants_and_net_debt_carry_no_record_and_one_submitted_is_rejected(self) -> None:
        bundle = new_bundle()
        # N1′ (owner authorization 2026-10-12): a combined total is never the sole basis for net debt, so the
        # fixture adds a complete component representation (400 + 100) that the combined total agrees with.
        result = ingest(bundle, [
            (("us-gaap", "DebtLongtermAndShorttermCombinedAmount"), "USD", fact(None, "2024-12-31", 500, K24)),
            (("us-gaap", "LongTermDebtNoncurrent"), "USD", fact(None, "2024-12-31", 400, K24)),
            (("us-gaap", "DebtCurrent"), "USD", fact(None, "2024-12-31", 100, K24)),
            (("us-gaap", "CashAndCashEquivalentsAtCarryingValue"), "USD", fact(None, "2024-12-31", 100, K24)),
        ], recorded_at=RECORDED)
        produced = {o.metric_id: o for o in result.observations}
        self.assertEqual(set(produced), {"DEBT_TOTAL_LONGTERM_AND_SHORTTERM", "LONG_TERM_DEBT_NONCURRENT", "DEBT_CURRENT",
                                         "CASH_AND_EQUIVALENTS", "NET_DEBT"})
        for observation in produced.values():
            self.assertIsNone(bundle["period_identities"].get_exact(observation.observation_id))
        debt = produced["DEBT_TOTAL_LONGTERM_AND_SHORTTERM"]
        forged = ReportedPeriodIdentity(
            period_identity_id="PERIOD-" + debt.observation_id, observation_id=debt.observation_id,
            variant=PeriodIdentityVariant.FACT_DURATION, period_kind=ReportedPeriodKind.ANNUAL,
            period_start=dt.date(2024, 1, 1), period_end=dt.date(2024, 12, 31), elapsed_days=365,
            annual_length_class=AnnualLengthClass.ELAPSED_364_365, classification_rule_id="XBRL_ELAPSED_DAYS_PERIOD_KIND",
            classification_rule_version="1", publicly_available_at=debt.publicly_available_at, ingested_at=RECORDED,
            recorded_at=RECORDED, source_chunk_id="XBRL-FACT-x", source_content_hash="x", source_taxonomy="us-gaap",
            source_concept="DebtLongtermAndShorttermCombinedAmount", source_unit="USD", source_accession=K24,
        )
        with self.assertRaises(PeriodIdentityValidationError) as raised:
            bundle["period_identities"].add(forged)
        self.assertTrue(any(f.startswith("S1:") for f in raised.exception.failures))
        self.assertIsNone(bundle["period_identities"].get_exact(debt.observation_id))

    def test_case_7_a_record_for_another_producers_observation_is_rejected(self) -> None:
        bundle = new_bundle()
        manual = add_manual_fact(bundle, "MANUAL-REV", "REVENUE", 1000.0, effective_at=utc(2024, 12, 31),
                                 publicly_available_at=utc(2025, 2, 1))
        self.assertFalse(requires_period_identity(manual, bundle["documents"]))
        record = ReportedPeriodIdentity(
            period_identity_id="PERIOD-MANUAL-REV", observation_id="MANUAL-REV", variant=PeriodIdentityVariant.FACT_DURATION,
            period_kind=ReportedPeriodKind.ANNUAL, period_start=dt.date(2024, 1, 1), period_end=dt.date(2024, 12, 31),
            elapsed_days=365, annual_length_class=AnnualLengthClass.ELAPSED_364_365,
            classification_rule_id="XBRL_ELAPSED_DAYS_PERIOD_KIND", classification_rule_version="1",
            publicly_available_at=utc(2025, 2, 1), ingested_at=RECORDED, recorded_at=RECORDED,
            source_chunk_id="XBRL-FACT-none", source_content_hash="none", source_taxonomy="us-gaap", source_concept="Revenues",
            source_unit="USD", source_accession=K24,
        )
        with self.assertRaises(PeriodIdentityValidationError) as raised:
            bundle["period_identities"].add(record)
        failures = raised.exception.failures
        self.assertTrue(any(f.startswith("V1:") for f in failures), failures)
        self.assertIsNone(bundle["period_identities"].get_exact("MANUAL-REV"))


class SourceBindingTests(unittest.TestCase):
    def test_case_8_correct_binding_verifies(self) -> None:
        bundle = new_bundle()
        observation = _one_revenue(bundle)
        record = record_of(bundle, observation)
        chunk = bundle["chunks"].get(observation.source_chunk_id)
        self.assertEqual(chunk.content_hash, observation.source_content_hash)
        self.assertEqual(chunk.document_version_id, observation.source_id)
        self.assertEqual((record.source_taxonomy, record.source_concept, record.source_unit, record.source_accession),
                         (*TOTAL, "USD", K24))
        self.assertEqual(validate_fact_duration_record(
            record, observation=observation, chunk=chunk, document=bundle["documents"].get_version(observation.source_id),
        ), ())

    def _rejects(self, bundle, observation, check: str, **changes) -> None:
        record = dataclasses.replace(record_of(bundle, observation), **changes)
        failures = validate_fact_duration_record(
            record, observation=observation, chunk=bundle["chunks"].get(record.source_chunk_id),
            document=bundle["documents"].get_version(observation.source_id),
        )
        self.assertTrue(any(f.startswith(check) for f in failures), (check, changes, failures))

    def test_case_9_incorrect_metadata_is_rejected(self) -> None:
        bundle = new_bundle()
        observation = _one_revenue(bundle)
        self._rejects(bundle, observation, "V3:", period_start=dt.date(2024, 1, 2), elapsed_days=364)
        self._rejects(bundle, observation, "V3:", source_concept="RevenueFromContractWithCustomerExcludingAssessedTax")
        self._rejects(bundle, observation, "V3:", source_unit="EUR")
        self._rejects(bundle, observation, "V3:", source_accession="0000000000-00-000000")
        self._rejects(bundle, observation, "V1:", source_content_hash="0" * 64)
        record = record_of(bundle, observation)
        chunk = bundle["chunks"].get(observation.source_chunk_id)
        foreign = SourceDocument(
            document_version_id=observation.source_id, source_id=observation.source_id, source_type="PRESS_RELEASE",
            document_location="x", raw_content=RawDocumentContent("x"), content_hash=RawDocumentContent("x").content_hash(),
            publicly_available_at=observation.publicly_available_at, ingested_at=RECORDED, recorded_at=RECORDED,
        )
        self.assertTrue(any(f.startswith("V2:") for f in validate_fact_duration_record(
            record, observation=observation, chunk=chunk, document=foreign)))
        wrong_value = dataclasses.replace(observation, reported_value=999.0)
        self.assertTrue(any(f.startswith("V4:") for f in validate_fact_duration_record(
            record, observation=wrong_value, chunk=chunk, document=bundle["documents"].get_version(observation.source_id))))
        other_variant = dataclasses.replace(observation, observation_id=f"XBRL-7070-REVENUE-V-{'a' * 64}", claim_id=None)
        self.assertTrue(any(f.startswith("V5:") for f in validate_fact_duration_record(
            dataclasses.replace(record, observation_id=other_variant.observation_id,
                                period_identity_id="PERIOD-" + other_variant.observation_id),
            observation=other_variant, chunk=chunk, document=bundle["documents"].get_version(observation.source_id))))
        # The repository runs the same validators: for an observation left without its record, a record with
        # the wrong unit is rejected and nothing is written.
        orphan = interrupted_ingest(
            bundle, [(TOTAL, "USD", fact("2023-01-01", "2023-12-31", 900, "0007070-24-000001"))], recorded_at=RECORDED,
            predicate=lambda o: o is not None and o.reported_value == 900.0,
        )
        orphan_record = dataclasses.replace(
            record, observation_id=orphan.observation_id, period_identity_id="PERIOD-" + orphan.observation_id,
            source_chunk_id=orphan.source_chunk_id, source_content_hash=orphan.source_content_hash,
            period_start=dt.date(2023, 1, 1), period_end=dt.date(2023, 12, 31), elapsed_days=364,
            source_accession="0007070-24-000001", publicly_available_at=orphan.publicly_available_at, source_unit="EUR",
        )
        with self.assertRaises(PeriodIdentityValidationError) as raised:
            bundle["period_identities"].add(orphan_record)
        self.assertTrue(any(f.startswith("V3:") for f in raised.exception.failures), raised.exception.failures)
        self.assertIsNone(bundle["period_identities"].get_exact(orphan.observation_id))
        bundle["period_identities"].add(dataclasses.replace(orphan_record, source_unit="USD"))  # the correct one verifies
        self.assertIsNotNone(bundle["period_identities"].get_exact(orphan.observation_id))

    def test_case_10_structural_failures_are_rejected(self) -> None:
        bundle = new_bundle()
        observation = _one_revenue(bundle)
        self._rejects(bundle, observation, "S2:", period_end=dt.date(2024, 12, 30), elapsed_days=364)
        self._rejects(bundle, observation, "S3:", elapsed_days=364)
        self._rejects(bundle, observation, "S4:", period_kind=ReportedPeriodKind.QUARTER, annual_length_class=None)
        self._rejects(bundle, observation, "S6:", annual_length_class=AnnualLengthClass.ELAPSED_366)
        early = utc(2020, 1, 1)
        self._rejects(bundle, observation, "S7:", ingested_at=early, recorded_at=early)
        quarterly = dataclasses.replace(observation, metric_id="REVENUE_QUARTERLY")
        failures = validate_fact_duration_record(
            record_of(bundle, observation), observation=quarterly,
            chunk=bundle["chunks"].get(observation.source_chunk_id),
            document=bundle["documents"].get_version(observation.source_id),
        )
        self.assertTrue(any(f.startswith("S5:") for f in failures), failures)


class NumericTokenTests(unittest.TestCase):
    def test_the_token_wrapper_is_not_a_string_and_is_immutable(self) -> None:
        token = decode_sec_json(b'{"val": 1e3}')["val"]
        self.assertIsInstance(token, JsonNumberToken)
        self.assertNotIsInstance(token, str)
        self.assertEqual((token.text, float(token)), ("1e3", 1000.0))
        with self.assertRaises(AttributeError):
            token.text = "2"  # type: ignore[misc]
        with self.assertRaises(ValueError):
            JsonNumberToken("abc")
        self.assertIsInstance(decode_sec_json('{"val": "1e3"}')["val"], str)
        self.assertIsInstance(decode_sec_json('{"val": NaN}')["val"], JsonNonNumericConstant)

    def test_case_11_a_raw_numeric_token_is_kept_with_its_origin_and_matches_1000s_variant(self) -> None:
        raw = decode_sec_json(b'{"units": {"USD": [{"start": "2024-01-01", "end": "2024-12-31", "val": 1e3, '
                              b'"accn": "0007070-25-000001"}]}}')
        bundle = new_bundle()
        ingest(bundle, [(TOTAL, "USD", raw["units"]["USD"][0])], recorded_at=RECORDED)
        (observation,) = visible(bundle, "REVENUE")
        chunk_fact = _chunk_fact(bundle, observation)
        self.assertEqual((chunk_fact["val_token"], chunk_fact["val_token_origin"]), ("1e3", NumericTokenOrigin.RAW_JSON_TOKEN.value))
        self.assertEqual(observation.reported_value, 1000.0)
        parsed = new_bundle()
        ingest(parsed, [(TOTAL, "USD", fact("2024-01-01", "2024-12-31", 1000, K24))], recorded_at=RECORDED)
        self.assertEqual(visible(parsed, "REVENUE")[0].observation_id, observation.observation_id)

    def test_case_12_an_already_parsed_number_is_canonicalized_without_an_original_token_claim(self) -> None:
        for value, expected in ((1000, "1000"), (1000.0, "1000"), (2.5e9, "2500000000"), (0.1, "0.1")):
            token = fact_value_token(value)
            self.assertEqual((token.text, token.origin), (expected, NumericTokenOrigin.PARSED_VALUE_CANONICALIZED))
        bundle = new_bundle()
        observation = _one_revenue(bundle, val=1000.0)
        self.assertEqual(_chunk_fact(bundle, observation)["val_token_origin"], NumericTokenOrigin.PARSED_VALUE_CANONICALIZED.value)

    def test_case_13_a_frame_only_change_keeps_the_same_chunk_and_observation(self) -> None:
        bundle = new_bundle()
        first = ingest(bundle, [(TOTAL, "USD", fact("2024-01-01", "2024-12-31", 1000, K24, frame="CY2024"))], recorded_at=RECORDED)
        second = ingest(bundle, [(TOTAL, "USD", fact("2024-01-01", "2024-12-31", 1000, K24, frame="CY2024Q4"))],
                        recorded_at=utc(2026, 9, 2))
        self.assertEqual(len(first.observations), 1)
        self.assertEqual(second.observations, ())
        self.assertEqual([s for s in second.skipped if s.startswith("REVENUE:")], [])
        self.assertEqual(len(visible(bundle, "REVENUE")), 1)
        self.assertNotIn("frame", _chunk_fact(bundle, first.observations[0]))

    def test_case_45_a_quoted_numeric_string_is_refused(self) -> None:
        raw = decode_sec_json('{"start": "2024-01-01", "end": "2024-12-31", "val": "1e3", "accn": "0007070-25-000001"}')
        bundle = new_bundle()
        result = ingest(bundle, [(TOTAL, "USD", raw)], recorded_at=RECORDED)
        self.assertEqual(visible(bundle, "REVENUE"), ())
        self.assertTrue(any("refused (STRING_VALUE)" in s for s in result.skipped), result.skipped)
        self.assertEqual(bundle["chunks"].for_document_version("SEC-XBRL-FILING-" + K24), ())
        self.assertIsNone(bundle["documents"].get_version("SEC-XBRL-FILING-" + K24))

    def test_case_46_a_caller_supplied_string_is_refused(self) -> None:
        for value in ("1e3", "1000"):
            bundle = new_bundle()
            result = ingest(bundle, [(TOTAL, "USD", fact("2024-01-01", "2024-12-31", value, K24))], recorded_at=RECORDED)
            self.assertEqual(visible(bundle, "REVENUE"), ())
            self.assertTrue(any("refused (STRING_VALUE)" in s for s in result.skipped))

    def test_case_47_other_malformed_values_are_refused_with_a_reason_never_raised(self) -> None:
        cases = {
            "abc": "STRING_VALUE", True: "NON_NUMERIC_VALUE", float("nan"): "NON_FINITE_VALUE",
            float("inf"): "NON_FINITE_VALUE", JsonNonNumericConstant("NaN"): "NON_FINITE_VALUE",
            JsonNonNumericConstant("Infinity"): "NON_FINITE_VALUE", JsonNumberToken("1e400"): "NON_FINITE_VALUE",
            10 ** 400: "NON_FINITE_VALUE",
        }
        for value, reason in cases.items():
            bundle = new_bundle()
            result = ingest(bundle, [(TOTAL, "USD", fact("2024-01-01", "2024-12-31", value, K24))], recorded_at=RECORDED)
            self.assertEqual(visible(bundle, "REVENUE"), (), value)
            self.assertTrue(any(f"refused ({reason})" in s for s in result.skipped), (value, result.skipped))
        bundle = new_bundle()
        result = ingest(bundle, [(TOTAL, "USD", fact("2024-01-01", "2024-12-31", None, K24))], recorded_at=RECORDED)
        self.assertTrue(any("malformed XBRL fact (missing accn/end/val)" in s for s in result.skipped))

    def test_instants_keep_todays_value_handling(self) -> None:
        # Revised for net-debt N2-B (owner approval 2026-10-13): the S0b-5 component instants now follow this value
        # rule too. Before N2 the string "100" was coerced to 100.0 (instants were outside stage 1's coverage); it is
        # now refused with a typed skip and never written. Instants remain outside period-identity coverage.
        bundle = new_bundle()
        result = ingest(bundle, [(("us-gaap", "CashAndCashEquivalentsAtCarryingValue"), "USD",
                                  fact(None, "2024-12-31", "100", K24))], recorded_at=RECORDED)
        self.assertEqual(bundle["observations"].research_as_of("CASH_AND_EQUIVALENTS", COMPANY, utc(2030, 1, 1)), ())
        self.assertTrue(any("refused (STRING_VALUE)" in s for s in result.skipped), result.skipped)

    def test_case_48_replay_across_origins_never_upgrades_or_replaces_a_binding(self) -> None:
        raw_row = decode_sec_json(b'{"start": "2024-01-01", "end": "2024-12-31", "val": 1000, "accn": "0007070-25-000001"}')
        parsed_row = fact("2024-01-01", "2024-12-31", 1000, K24)
        # Raw first: a raw replay is a no-op; a parsed replay keeps the observation and is refused, recorded.
        bundle = new_bundle()
        ingest(bundle, [(TOTAL, "USD", raw_row)], recorded_at=RECORDED)
        (observation,) = visible(bundle, "REVENUE")
        record = record_of(bundle, observation)
        raw_replay = ingest(bundle, [(TOTAL, "USD", raw_row)], recorded_at=utc(2026, 9, 2))
        self.assertEqual((raw_replay.observations, [s for s in raw_replay.skipped if s.startswith("REVENUE:")]), ((), []))
        replay = ingest(bundle, [(TOTAL, "USD", parsed_row)], recorded_at=utc(2026, 9, 3))
        self.assertTrue(any("same variant was retrieved with different metadata" in s for s in replay.skipped))
        self.assertEqual(visible(bundle, "REVENUE"), (observation,))
        self.assertIs(record_of(bundle, observation), record)
        self.assertEqual(_chunk_fact(bundle, observation)["val_token_origin"], "RAW_JSON_TOKEN")
        # Parsed first: a later raw retrieval never upgrades the binding.
        bundle = new_bundle()
        ingest(bundle, [(TOTAL, "USD", parsed_row)], recorded_at=RECORDED)
        (observation,) = visible(bundle, "REVENUE")
        upgrade = ingest(bundle, [(TOTAL, "USD", raw_row)], recorded_at=utc(2026, 9, 2))
        self.assertTrue(any("same variant was retrieved with different metadata" in s for s in upgrade.skipped))
        self.assertEqual(_chunk_fact(bundle, observation)["val_token_origin"], "PARSED_VALUE_CANONICALIZED")

    def test_canonical_decimal(self) -> None:
        for text, expected in (("1e3", "1000"), ("1000.00", "1000"), ("-0.0", "0"), ("0.000120", "0.00012"),
                               ("1.5E-3", "0.0015"), ("123456789012345678901234567890.5", "123456789012345678901234567890.5")):
            self.assertEqual(canonical_decimal(text), expected)
        with self.assertRaises(ValueError):
            canonical_decimal("NaN")


class CanonicalDecimalImplementationIndependenceTests(unittest.TestCase):
    """CPython built without libmpdec falls back to the pure-Python `decimal` (`_pydecimal`), which converts digit
    strings through `int()` and so is subject to CPython's integer-string limit (4,300 digits by default). GitHub's
    Python 3.15 is such a build. `canonical_decimal` must give the same exact text under either implementation."""

    def under_pure_python_decimal(self):
        import _pydecimal
        from unittest import mock
        from investment_engine.point_in_time import period_identity
        return mock.patch.object(period_identity, "decimal", _pydecimal)

    def test_long_json_numbers_are_exact_under_the_pure_python_decimal(self) -> None:
        cases = {
            "1e-5000": "0." + "0" * 4999 + "1",
            "-12.5e-4400": "-0." + "0" * 4398 + "125",
            "0." + "3" * 4301: "0." + "3" * 4301,
            "9" * 9000: "9" * 9000,
            "-" + "1" * 5000 + "." + "2" * 5000 + "00e-3": "-" + "1" * 4997 + "." + "111" + "2" * 5000,
        }
        for text, expected in cases.items():
            with self.subTest(text=text[:24]):
                self.assertEqual(canonical_decimal(text), expected)
                with self.under_pure_python_decimal():
                    self.assertEqual(canonical_decimal(text), expected)

    def test_other_numeric_text_is_still_read_by_the_decimal_module(self) -> None:
        cases = {" 1": "1", "1_0": "10", "+1": "1", ".5": "0.5", "5.": "5", "1e0000000005": "100000"}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(canonical_decimal(text), expected)
                with self.under_pure_python_decimal():
                    self.assertEqual(canonical_decimal(text), expected)
        for text in ("inf", "NaN", "abc", "1e9999999999999999999"):
            with self.subTest(text=text), self.assertRaises((ValueError, ArithmeticError)):
                canonical_decimal(text)


class IsoDateParsingVersionDependenceTests(unittest.TestCase):
    """Pins a known limitation (public-maturity plan D4; audit finding E3). `_parse_iso_date` delegates to
    `date.fromisoformat`, whose accepted forms widened in Python 3.11. A canonical date parses everywhere, but a week
    date or the basic format parses only on 3.11 and later. SEC data uses canonical dates, so nothing observed so far
    depends on this. Making the parser strict changes a module that draft PR #59's preregistration pins by hash, so
    it waits until #59 is resolved. This test records the current behaviour so that change, when made, is deliberate."""

    def test_canonical_dates_parse_on_every_version(self) -> None:
        from investment_engine.point_in_time.period_identity import _parse_iso_date
        self.assertEqual(_parse_iso_date("2024-01-15"), dt.date(2024, 1, 15))
        self.assertIsNone(_parse_iso_date("2024-02-30"))
        self.assertIsNone(_parse_iso_date(20240115))

    def test_wider_iso_forms_parse_only_from_python_3_11(self) -> None:
        import sys
        from investment_engine.point_in_time.period_identity import _parse_iso_date
        wider = {"2026-W01-1": dt.date(2025, 12, 29), "20260101": dt.date(2026, 1, 1)}
        for text, value in wider.items():
            with self.subTest(text=text):
                self.assertEqual(_parse_iso_date(text), value if sys.version_info >= (3, 11) else None)


class CrossCuttingTests(unittest.TestCase):
    def test_case_41_records_follow_both_point_in_time_modes(self) -> None:
        bundle = new_bundle()
        observation = _one_revenue(bundle)  # public 2025-02-20 (filing acceptance), recorded 2026-09-01 (backfill)
        identities = bundle["period_identities"]
        self.assertIsNone(identities.get(observation.observation_id, utc(2025, 2, 20), AsOfMode.RESEARCH))
        self.assertIsNotNone(identities.get(observation.observation_id, utc(2025, 2, 21), AsOfMode.RESEARCH))
        self.assertIsNone(identities.get(observation.observation_id, utc(2026, 8, 31), AsOfMode.OPERATIONAL_REPLAY))
        self.assertIsNotNone(identities.get(observation.observation_id, RECORDED, AsOfMode.OPERATIONAL_REPLAY))

    def test_case_42_form_fy_fp_and_frame_never_affect_classification_or_variant(self) -> None:
        bundle = new_bundle()
        first = _one_revenue(bundle, form="10-K", fy=2024, fp="FY", frame="CY2024")
        replay = ingest(bundle, [(TOTAL, "USD", fact("2024-01-01", "2024-12-31", 1000, K24, form="10-K/A", fy=2025, fp="Q4"))],
                        recorded_at=utc(2026, 9, 2))
        self.assertEqual(visible(bundle, "REVENUE"), (first,))  # same variant: not a new observation
        self.assertIs(record_of(bundle, first).period_kind, ReportedPeriodKind.ANNUAL)
        self.assertTrue(any("same variant was retrieved with different metadata" in s for s in replay.skipped))

    def test_case_43_records_are_immutable_and_never_overwritten(self) -> None:
        bundle = new_bundle()
        observation = _one_revenue(bundle)
        record = record_of(bundle, observation)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            record.source_unit = "EUR"  # type: ignore[misc]
        bundle["period_identities"].add(record)  # identical content: a no-op
        with self.assertRaises(ValueError):
            bundle["period_identities"].add(dataclasses.replace(record, recorded_at=utc(2026, 9, 5), ingested_at=utc(2026, 9, 5)))
        self.assertIs(record_of(bundle, observation), record)

    def test_case_44_values_are_exactly_the_tokens_float(self) -> None:
        bundle = new_bundle()
        row = decode_sec_json('{"start": "2024-01-01", "end": "2024-12-31", "val": 1234567.891, "accn": "0007070-25-000001"}')
        ingest(bundle, [(TOTAL, "USD", row)], recorded_at=RECORDED)
        (observation,) = visible(bundle, "REVENUE")
        self.assertEqual(observation.reported_value, float("1234567.891"))
        self.assertEqual(_chunk_fact(bundle, observation)["val_token"], "1234567.891")

    def test_governed_predicate(self) -> None:
        bundle = new_bundle()
        xbrl = _one_revenue(bundle)
        documents = bundle["documents"]
        self.assertTrue(requires_period_identity(xbrl, documents))
        self.assertTrue(requires_period_identity(xbrl, None))  # no documents: fail closed
        manual = add_manual_fact(bundle, "M-2", "REVENUE", 1.0, effective_at=utc(2024, 12, 31),
                                 publicly_available_at=utc(2025, 2, 1))
        self.assertFalse(requires_period_identity(manual, documents))
        self.assertTrue(requires_period_identity(manual, None))
        instant = add_manual_fact(bundle, "M-3", "CASH_AND_EQUIVALENTS", 1.0, effective_at=utc(2024, 12, 31),
                                  publicly_available_at=utc(2025, 2, 1))
        self.assertFalse(requires_period_identity(instant, None))
        derived_ttm = dataclasses.replace(xbrl, category=MetricValueCategory.DERIVED, metric_id="REVENUE_TTM", source_id=None,
                                          source_chunk_id=None, source_content_hash=None,
                                          derivation=market_data.DerivationInfo((xbrl.observation_id,), "v", "f"))
        self.assertTrue(requires_period_identity(derived_ttm, None))

    def test_concept_families_equal_the_producers(self) -> None:
        from investment_engine.point_in_time import period_identity
        self.assertEqual(period_identity._REVENUE_FAMILY, frozenset(market_data.REVENUE_CONCEPTS))
        self.assertEqual(period_identity._DILUTED_SHARES_FAMILY, frozenset(market_data.DILUTED_SHARES_CONCEPTS))
        self.assertIn(SHARES, period_identity._DILUTED_SHARES_FAMILY)


class MatrixAndBasePolicyTests(unittest.TestCase):
    """D5 as adopted by the owner: COMPARABLE only for 363<->363, 364/365<->364/365 and 370<->370; every
    comparison involving 366 is NOT_COMPARABLE; 364/365 and 366 bases consumable. The 363/370 entries are
    pinned here as pure functions: ANNUAL records with those classes cannot exist in stage 1."""

    def test_the_comparison_matrix(self) -> None:
        classes = list(AnnualLengthClass)
        comparable = {(a, b) for a in classes for b in classes if annual_classes_comparable(a, b)}
        self.assertEqual(comparable, {
            (AnnualLengthClass.ELAPSED_363, AnnualLengthClass.ELAPSED_363),
            (AnnualLengthClass.ELAPSED_364_365, AnnualLengthClass.ELAPSED_364_365),
            (AnnualLengthClass.ELAPSED_370, AnnualLengthClass.ELAPSED_370),
        })

    def test_the_base_policy(self) -> None:
        self.assertEqual({c: annual_base_policy(c) for c in AnnualLengthClass}, {
            AnnualLengthClass.ELAPSED_363: AnnualBasePolicy.CONSUMABLE,
            AnnualLengthClass.ELAPSED_364_365: AnnualBasePolicy.CONSUMABLE,
            AnnualLengthClass.ELAPSED_366: AnnualBasePolicy.CONSUMABLE,
            AnnualLengthClass.ELAPSED_370: AnnualBasePolicy.REFUSED,
        })

    def test_length_classes_are_elapsed_days_only(self) -> None:
        self.assertEqual([annual_length_class(d) for d in (362, 363, 364, 365, 366, 367, 370, 371)], [
            None, AnnualLengthClass.ELAPSED_363, AnnualLengthClass.ELAPSED_364_365, AnnualLengthClass.ELAPSED_364_365,
            AnnualLengthClass.ELAPSED_366, None, AnnualLengthClass.ELAPSED_370, None,
        ])

    def test_kind_and_unit_must_match_and_ttms_are_never_compared(self) -> None:
        bundle = new_bundle()
        annual = record_of(bundle, _one_revenue(bundle))
        eur = dataclasses.replace(annual, source_unit="EUR")
        quarter = dataclasses.replace(annual, period_kind=ReportedPeriodKind.QUARTER, annual_length_class=None)
        self.assertEqual(compare_reported_periods(annual, annual), (PeriodComparability.COMPARABLE, "MATCH"))
        self.assertEqual(compare_reported_periods(annual, eur), (PeriodComparability.NOT_COMPARABLE, "UNIT_MISMATCH"))
        self.assertEqual(compare_reported_periods(annual, quarter), (PeriodComparability.NOT_COMPARABLE, "PERIOD_KIND_MISMATCH"))
        ttm = ReportedPeriodIdentity(
            period_identity_id="PERIOD-T", observation_id="T", variant=PeriodIdentityVariant.DERIVED_TTM,
            period_kind=ReportedPeriodKind.TTM, period_start=dt.date(2024, 4, 1), period_end=dt.date(2025, 3, 31),
            elapsed_days=364, annual_length_class=AnnualLengthClass.ELAPSED_364_365,
            classification_rule_id="S0B_TTM_CONSTRUCTION", classification_rule_version="2",
            publicly_available_at=utc(2025, 5, 1), ingested_at=RECORDED, recorded_at=RECORDED,
            ttm_fiscal_year_observation_id="a", ttm_prior_comparable_observation_id="b", ttm_current_observation_id="c",
        )
        self.assertEqual(compare_reported_periods(ttm, ttm), (PeriodComparability.UNKNOWN, "TTM_COMPARISON_NOT_APPROVED"))


if __name__ == "__main__":
    unittest.main()
