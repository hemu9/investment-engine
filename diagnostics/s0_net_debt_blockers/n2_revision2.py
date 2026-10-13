"""S0 data-blocker investigation, part K: N2 Revision 2, after the owner's review of Revision 1 (2026-10-12).
APPENDED: part J (`n2_component_variants.py` → `.json`), parts A–I and every earlier output are read only and
never rewritten. Proposal: docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md, Revision 2.

    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/n2_revision2.py

Read-only. Nothing is persisted and no production module is edited. **Everything labelled REFERENCE MODEL
is the UNIMPLEMENTED, UNAPPROVED N2 proposal.**

**The three gaps the owner reproduced in Revision 1, each reproduced here first and then measured under
Revision 2:**
1. **Exact decimals.** The Revision 1 model compared representation totals, cross-checks and guard sums as
   floats. Noncurrent debt 9007199254740992 + current debt 0 "agreed" with a combined total of
   9007199254740993, so NET_DEBT was written and C1 accepted it.
2. **Units in the guard and cash comparison.** A validated USD derivation, beside another filing's EUR combined
   total and EUR cash, returned CASH_VALUE_CONFLICT, although the chunks record incompatible units.
3. **Availability evidence.** Revision 1's late-variant rule used a legacy record's float equality as proof
   of an earlier identical claim. It also treated an earlier stored claim as proof that an earlier retrieval
   lacked a value, which partial ingestion breaks.

**Policies:**
- PRODUCTION: current production, the baseline.
- CURRENT: this file's transcription of production (control K1).
- N2_R1: this file's transcription of part J's Revision 1 model (control K5).
- N2_R2: the Revision 2 REFERENCE MODEL.

**Consumers:** CURRENT (the engine), N2_R1 (part J's overlay), N2_R2 (Revision 2's overlay: exact checks, the
unit comparability matrix in C1 and the guard, and candidate comparability).

**Controls** (any failure stops the run):
- **K1.** CURRENT reproduces production exactly: fingerprints and component and NET_DEBT skips.
- **K2.** With no chunk-bound instant, the N2_R2 overlay reproduces the engine row for row.
- **K3.** Inputs are hash-verified (#24 manifest), and the master export against part H.
- **K4.** Legacy rows under the engine equal part I's.
- **K5.** N2_R1 reproduces part J's N2 model exactly: stores and skips.
- **K6.** On real data, no Revision 2 condition label differs from the engine's resolution unless its evidence is
  cross-unit, or its exact comparison is unestablished or different.
"""

from __future__ import annotations

import contextlib
import dataclasses
import datetime as dt
import decimal
import hashlib
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
OUT = HERE / "n2_revision2.json"
LAYOUTS = ("SINGLE", "COMBINED_FIRST", "COMPONENTS_FIRST")


def _load(name: str, file: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HERE / file)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


J = _load("s0_net_debt_n2_component_variants", "n2_component_variants.py")  # part J, read only
H = J._part_h()


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# =============================================================================================================
# REFERENCE MODEL (Revision 2): exact numbers and the comparison matrix (RFC §3.12, §3.13)
# =============================================================================================================

EQUAL = "EQUAL"                                      # both exact decimals recorded and equal
EQUAL_AT_FLOAT_PRECISION = "EQUAL_AT_FLOAT_PRECISION"  # no exact disagreement is established; exactness unknown
DIFFERENT = "DIFFERENT"                              # a value difference is established
UNESTABLISHED = "UNESTABLISHED"                      # floats coincide but a recorded decimal shows precision was lost
NOT_COMPARABLE = "NOT_COMPARABLE"                    # recorded units differ: neither agreement nor conflict


@dataclasses.dataclass(frozen=True)
class Num:
    """A reported quantity. `exact` is the recorded canonical decimal (a verified chunk), else None (legacy, or a
    computed sum with a float-only member). `value` is the float the engine uses for valuation arithmetic."""
    exact: Optional[decimal.Decimal]
    value: float
    unit: Optional[str]  # recorded unit, else None (unrecorded: legacy)


def num_of(observation, chunks) -> Num:
    if observation.source_chunk_id is not None:
        verified = J.verify_variant(observation, chunks)
        if not isinstance(verified, str):
            return Num(decimal.Decimal(verified.decimal), observation.reported_value, verified.unit)
    return Num(None, observation.reported_value, None)


def total(nums) -> Num:
    """Valuation arithmetic stays the engine's float sum (in member order). The exact total exists only when
    every member has a recorded decimal. The unit is known only when every member records the same unit."""
    nums = list(nums)
    value = sum(n.value for n in nums)
    exact = sum((n.exact for n in nums), decimal.Decimal(0)) if all(n.exact is not None for n in nums) else None
    units = {n.unit for n in nums}
    unit = next(iter(units)) if len(units) == 1 and None not in units else None
    return Num(exact, value, unit)


def compare(a: Num, b: Num) -> str:
    """The Revision 2 matrix: units first (known and different → NOT_COMPARABLE), then exact decimals when both
    are recorded, else float values, with precision loss detected against any recorded decimal. Never a
    tolerance."""
    if a.unit is not None and b.unit is not None and a.unit != b.unit:
        return NOT_COMPARABLE
    if a.exact is not None and b.exact is not None:
        return EQUAL if a.exact == b.exact else DIFFERENT
    if a.value != b.value:
        return DIFFERENT
    if a.exact is None and b.exact is None:
        return EQUAL_AT_FLOAT_PRECISION
    known, float_only = (a.exact, b.value) if a.exact is not None else (b.exact, a.value)
    return EQUAL_AT_FLOAT_PRECISION if decimal.Decimal(float_only) == known else UNESTABLISHED


def assess_exact(values: dict):
    """`assess_component_values` with Revision 2's comparisons. `values`: metric -> Num (one per component).
    Returns (outcome, complete, basis, basis_members, cash_metric, findings)."""
    from investment_engine.point_in_time.net_debt_components import (
        CASH_PRIORITY, DEBT_COMPONENT_IDS, DEBT_REPRESENTATIONS, LONG_TERM_DEBT_CROSS_CHECK, R1_COMBINED_TOTAL,
    )
    complete = [(name, total(values[m] for m in members)) for name, members in DEBT_REPRESENTATIONS
                if all(m in values for m in members)]
    cash_metric = next((m for m in CASH_PRIORITY if m in values), None)
    basis = next((name for name, _t in complete if name != R1_COMBINED_TOTAL), None)
    members = dict(DEBT_REPRESENTATIONS)[basis] if basis else ()
    findings = []
    for i, (name_a, a) in enumerate(complete):
        for name_b, b in complete[i + 1:]:
            findings.append((f"{name_a} vs {name_b}", compare(a, b)))
    if all(m in values for m in LONG_TERM_DEBT_CROSS_CHECK):
        ltd, noncurrent, current = (values[m] for m in LONG_TERM_DEBT_CROSS_CHECK)
        findings.append(("LONG_TERM_DEBT == LONG_TERM_DEBT_NONCURRENT + LONG_TERM_DEBT_CURRENT",
                         compare(ltd, total([noncurrent, current]))))
    if not any(m in DEBT_COMPONENT_IDS for m in values):
        outcome = "NO_DEBT_COMPONENT"
    elif not complete:
        outcome = "NO_COMPLETE_REPRESENTATION"
    elif basis is None:
        outcome = "COMBINED_TOTAL_WITHOUT_COMPONENT_REPRESENTATION"
    elif cash_metric is None:
        outcome = "NO_UNRESTRICTED_CASH"
    elif any(r in (DIFFERENT,) for _l, r in findings):
        outcome = "REPRESENTATIONS_DISAGREE"
    elif any(r == NOT_COMPARABLE for _l, r in findings):
        outcome = "NOT_COMPARABLE"
    elif any(r == UNESTABLISHED for _l, r in findings):
        outcome = "EXACT_AGREEMENT_UNESTABLISHED"
    else:
        outcome = "DERIVABLE"
    return outcome, complete, basis, members, cash_metric, findings


def component_consistency(claims_by_metric: dict) -> tuple[list, list, list]:
    """Pairwise comparison of every eligible claim of each component: (different, not_comparable, unestablished)."""
    different, not_comparable, unestablished = set(), set(), set()
    for metric, nums in claims_by_metric.items():
        nums = list(nums)
        for i, a in enumerate(nums):
            for b in nums[i + 1:]:
                result = compare(a, b)
                {DIFFERENT: different, NOT_COMPARABLE: not_comparable, UNESTABLISHED: unestablished}.get(
                    result, set()).add(metric)
    return sorted(different), sorted(not_comparable), sorted(unestablished)


def component_num(nums) -> Num:
    """The value a component contributes to an assessment, once its claims are known to be consistent: a claim
    with a recorded decimal when one exists (all such claims are then EQUAL), else the float-only claim. This
    chooses what is KNOWN about the value, never which claim is cited (citation stays the engine's lowest id)."""
    nums = list(nums)
    return next((n for n in nums if n.exact is not None), nums[0])


def availability_is_uncertain(fact: dict, acceptance: dt.datetime) -> bool:
    """RFC §3.8 (Revision 2): filing-time availability rests on the variant's own accession attribution. It is
    uncertain only when the variant's own canonical fact contradicts it: `filed` missing or unparseable, or a
    `filed` date whose earliest instant anywhere (00:00 at UTC+14) is after the accession's acceptance."""
    filed = fact.get("filed")
    if type(filed) is not str:
        return True
    try:
        filed_date = dt.date.fromisoformat(filed)
    except ValueError:
        return True
    earliest = dt.datetime.combine(filed_date, dt.time(0), tzinfo=dt.timezone(dt.timedelta(hours=14)))
    return earliest > acceptance


# =============================================================================================================
# Component producer: CURRENT (control), N2_R1 (control against part J), N2_R2 (REFERENCE MODEL)
# =============================================================================================================

class Producer:
    def __init__(self, policy: str) -> None:
        assert policy in ("CURRENT", "N2_R1", "N2_R2")
        self.policy = policy
        self.mode = "CURRENT" if policy == "CURRENT" else "N2"
        self.exact = policy == "N2_R2"
        self.availability = {"CURRENT": None, "N2_R1": "LATE_BOUND", "N2_R2": "ATTRIBUTION"}[policy]

    def run(self, *, company_id, cik, concept_responses, filing_accepted_at, documents, metric_observations, chunks,
            methodology_version, ingested_at, recorded_at):
        from investment_engine.point_in_time import market_data as md
        from investment_engine.point_in_time.documents import RawDocumentContent, SourceChunk, SourceDocument
        from investment_engine.point_in_time.metrics import DerivationInfo, MetricObservation, MetricValueCategory
        from investment_engine.point_in_time.net_debt_components import (
            CASH_PRIORITY, COMPONENT_METRIC_IDS, R1_COMBINED_TOTAL, assess_component_values,
            is_finite_number,
        )
        from investment_engine.point_in_time.period_identity import (
            SEC_XBRL_FILING_SOURCE_TYPE, FactValueRefusal, canonical_decimal, fact_chunk_id, fact_observation_id,
            fact_value_token,
        )
        from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
        observations, skipped, inconsistent_ids = [], [], set()
        availability_classes = Counter()

        def filing_document(accn, accepted_at):
            doc_id = f"SEC-XBRL-FILING-{accn}"
            raw = RawDocumentContent(f"SEC XBRL-tagged filing, accession {accn}, CIK {cik}")
            return SourceDocument(
                document_version_id=doc_id, source_id=doc_id, source_type=SEC_XBRL_FILING_SOURCE_TYPE,
                document_location=f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&accession_number={accn}",
                raw_content=raw, content_hash=raw.content_hash(), publicly_available_at=accepted_at,
                ingested_at=ingested_at, recorded_at=recorded_at)

        def ensure_filing_document(accn):
            accepted_at = filing_accepted_at.get(accn)
            if accepted_at is None:
                return None
            require_timezone_aware("filing_accepted_at", accepted_at)
            doc_id = f"SEC-XBRL-FILING-{accn}"
            if documents.get_version(doc_id) is None:
                documents.add(filing_document(accn, accepted_at))
            return doc_id

        def legacy_fact_id(metric_id, fact):
            return f"XBRL-{cik}-{metric_id}-{fact['accn']}-{fact.get('start') or 'INSTANT'}-{fact['end']}"

        def make_current(metric_id, fact):
            accn, end, val = fact.get("accn"), fact.get("end"), fact.get("val")
            if accn is None or end is None or val is None:
                skipped.append(f"{metric_id}: malformed XBRL fact (missing accn/end/val): {fact!r}")
                return None
            doc_id = ensure_filing_document(accn)
            if doc_id is None:
                skipped.append(f"{metric_id}: skipped fact for accession {accn!r} (period end {end!r}) -- no real "
                               "filing_accepted_at timestamp was supplied for this accession")
                return None
            document = documents.get_version(doc_id)
            obs_id = legacy_fact_id(metric_id, fact)
            existing = metric_observations.get(obs_id)
            if existing is not None:
                if existing.reported_value != float(val):
                    inconsistent_ids.add(obs_id)
                    skipped.append(
                        f"{metric_id}: inconsistent duplicate fact for accession {accn!r}, period {end!r} -- "
                        f"{existing.reported_value!r} already recorded vs {float(val)!r}; marked unusable for derivations")
                return None
            observation = MetricObservation(
                observation_id=obs_id, metric_id=metric_id, company_id=company_id, category=MetricValueCategory.FACT,
                reported_value=float(val), effective_at=md._period_effective_at(end),
                publicly_available_at=document.publicly_available_at, ingested_at=ingested_at, recorded_at=recorded_at,
                source_id=doc_id)
            metric_observations.add(observation)
            return observation

        def make_variant(metric_id, concept_pair, unit, fact):
            accn, end, val = fact.get("accn"), fact.get("end"), fact.get("val")
            label = f"{metric_id}: instant {end!r} (accn {accn!r}, concept {concept_pair[0]}:{concept_pair[1]}, unit {unit!r})"
            if accn is None or end is None or val is None:
                skipped.append(f"{metric_id}: malformed XBRL fact (missing accn/end/val): {fact!r}")
                return None, None
            token = fact_value_token(val)
            if isinstance(token, FactValueRefusal):
                skipped.append(f"{label} refused ({token.value}): value {val!r} is never coerced")
                return None, None
            accepted_at = filing_accepted_at.get(accn)
            if accepted_at is None:
                skipped.append(f"{metric_id}: skipped fact for accession {accn!r} (period end {end!r}) -- no real "
                               "filing_accepted_at timestamp was supplied for this accession")
                return None, None
            require_timezone_aware("filing_accepted_at", accepted_at)
            try:
                text = J.instant_canonical_text(taxonomy=concept_pair[0], concept=concept_pair[1], unit=unit, end=end,
                                                accn=accn, form=fact.get("form"), filed=fact.get("filed"),
                                                fy=fact.get("fy"), fp=fact.get("fp"), token=token)
                key = J.instant_variant_key(taxonomy=concept_pair[0], concept=concept_pair[1], unit=unit, end=end,
                                            accn=accn, val_token_text=canonical_decimal(token.text))
            except (TypeError, ValueError) as exc:
                skipped.append(f"{label}: malformed XBRL fact (a field cannot be canonically encoded: {exc})")
                return None, None
            obs_id = fact_observation_id(cik, metric_id, key)
            chunk_id = fact_chunk_id(text)
            existing = metric_observations.get(obs_id)
            if existing is not None:
                if existing.source_chunk_id != chunk_id:
                    skipped.append(f"{label}: the same variant was retrieved with a different spelling or metadata; the "
                                   "new chunk is not attached and the stored observation is unchanged")
                return None, existing
            doc_id = f"SEC-XBRL-FILING-{accn}"
            stored_document = documents.get_version(doc_id)
            document = stored_document if stored_document is not None else filing_document(accn, accepted_at)
            public_at = document.publicly_available_at
            if self.availability == "LATE_BOUND":  # Revision 1 (transcribed from part J, control K5)
                earlier = [o for o in metric_observations.operational_replay_as_of_at_period(
                               metric_id, company_id, recorded_at, effective_at=md._period_effective_at(end))
                           if o.source_id == doc_id and o.recorded_at < recorded_at]
                decimal_text = canonical_decimal(token.text)

                def states_this_value(o):
                    if o.source_chunk_id is None:
                        return o.reported_value == token.value
                    verified = J.verify_variant(o, chunks)
                    return not isinstance(verified, str) and (verified.unit, verified.decimal) == (unit, decimal_text)
                if earlier and not any(states_this_value(o) for o in earlier):
                    public_at = max(public_at, ingested_at)
            elif self.availability == "ATTRIBUTION":  # Revision 2 (RFC §3.8)
                if availability_is_uncertain(fact, document.publicly_available_at):
                    public_at = max(public_at, ingested_at)
                    availability_classes["UNCERTAIN_LATEST_BOUND"] += 1
                else:
                    availability_classes["FILING_ATTRIBUTED"] += 1
            stored_chunk = chunks.get(chunk_id)
            raw_text = RawDocumentContent(text)
            chunk = stored_chunk if stored_chunk is not None else SourceChunk(
                chunk_id=chunk_id, document_version_id=doc_id,
                locator=f"companyconcept {concept_pair[0]}:{concept_pair[1]} units[{unit}] INSTANT {end} accn {accn}",
                raw_text=raw_text, content_hash=raw_text.content_hash(),
                publicly_available_at=public_at, ingested_at=ingested_at, recorded_at=recorded_at)
            observation = MetricObservation(
                observation_id=obs_id, metric_id=metric_id, company_id=company_id, category=MetricValueCategory.FACT,
                reported_value=token.value, effective_at=md._period_effective_at(end),
                publicly_available_at=public_at, ingested_at=ingested_at, recorded_at=recorded_at,
                source_id=doc_id, source_chunk_id=chunk.chunk_id, source_content_hash=chunk.content_hash)
            for dependent, dependency, a, b in ((chunk, document, "chunk", "its document"),
                                                (observation, document, "observation", "its document"),
                                                (observation, chunk, "observation", "its chunk")):
                try:
                    require_dependent_not_before_dependency(
                        dependent_publicly_available_at=dependent.publicly_available_at, dependent_recorded_at=dependent.recorded_at,
                        dependency_publicly_available_at=dependency.publicly_available_at,
                        dependency_recorded_at=dependency.recorded_at, dependent_label=a, dependency_label=b)
                except Exception as exc:  # noqa: BLE001
                    skipped.append(f"{label} not written -- {exc}")
                    return None, None
            if stored_document is None:
                documents.add(document)
            if stored_chunk is None:
                chunks.add(chunk)
            metric_observations.add(observation)
            return observation, observation

        by_key: dict = {}
        for concept_pair, metric_id in md.DEBT_COMPONENT_METRIC_IDS.items():
            response = concept_responses.get(concept_pair)
            if self.mode == "CURRENT":
                facts = [f for unit_facts in ((response or {}).get("units", {}) or {}).values() for f in unit_facts] if response else []
                for fact in facts:
                    if fact.get("start") is not None:
                        skipped.append(f"{metric_id}: skipped duration fact; balance-sheet items are instants: {fact!r}")
                        continue
                    obs = make_current(metric_id, fact)
                    if obs is not None:
                        observations.append(obs)
                    elif all(fact.get(k) is not None for k in ("accn", "end", "val")):
                        obs = metric_observations.get(legacy_fact_id(metric_id, fact))
                    if obs is not None:
                        by_key.setdefault((fact["accn"], fact["end"]), {})[metric_id] = {obs.observation_id: obs}
            else:
                unit_facts = [(unit, f) for unit, fs in ((response or {}).get("units", {}) or {}).items() for f in fs] if response else []

                def order(item, _pair=concept_pair):
                    unit, f = item
                    token = fact_value_token(f.get("val")) if f.get("val") is not None else None
                    try:
                        return (0, J.instant_canonical_text(taxonomy=_pair[0], concept=_pair[1], unit=unit,
                                                            end=f.get("end"), accn=f.get("accn"), form=f.get("form"),
                                                            filed=f.get("filed"), fy=f.get("fy"), fp=f.get("fp"), token=token))
                    except Exception:  # noqa: BLE001
                        return (1, "")
                for unit, fact in sorted(unit_facts, key=order):
                    if fact.get("start") is not None:
                        skipped.append(f"{metric_id}: skipped duration fact; balance-sheet items are instants: {fact!r}")
                        continue
                    written, obs = make_variant(metric_id, concept_pair, unit, fact)
                    if written is not None:
                        observations.append(written)
                    if obs is not None:
                        by_key.setdefault((fact["accn"], fact["end"]), {}).setdefault(metric_id, {})[obs.observation_id] = obs
        if not by_key:
            skipped.append(f"NET_DEBT: no derivation attempted -- no usable debt or cash instant fact for CIK {cik}")

        stored_components: dict = {}

        def stored_at(metric_id, effective_at):
            if (metric_id, effective_at) not in stored_components:
                stored_components[(metric_id, effective_at)] = metric_observations.operational_replay_as_of_at_period(
                    metric_id, company_id, recorded_at, effective_at=effective_at)
            return stored_components[(metric_id, effective_at)]

        def document_exclusion(filing_document_id):
            document = documents.get_version(filing_document_id)
            if document is None:
                return "FILING_DOCUMENT_MISSING"
            if document.source_type != SEC_XBRL_FILING_SOURCE_TYPE:
                return "FILING_DOCUMENT_NOT_SEC"
            current = documents.operational_replay_as_of_lineage(document.source_id, recorded_at)
            if current is None or current.document_version_id != filing_document_id:
                return "FILING_DOCUMENT_NOT_VISIBLE_AT_THIS_RUN"
            return None

        provenance: dict = {}

        def component_exclusion(metric_id, obs, filing_document_id, effective_at):
            if obs.category is not MetricValueCategory.FACT:
                return "NOT_A_FACT"
            if obs.company_id != company_id:
                return "OTHER_COMPANY"
            if obs.source_id != filing_document_id:
                return "NOT_BOUND_TO_THIS_FILING_DOCUMENT"
            if obs.effective_at != effective_at:
                return "OTHER_BALANCE_SHEET_DATE"
            if not is_finite_number(obs.reported_value):
                return "NON_FINITE_VALUE"
            if all(o.observation_id != obs.observation_id for o in stored_at(metric_id, effective_at)):
                return "NOT_VISIBLE_AT_THIS_RUN"
            if self.mode == "N2" and obs.source_chunk_id is not None:
                verified = J.verify_variant(obs, chunks)
                if isinstance(verified, str):
                    return f"UNVERIFIED_VARIANT_PROVENANCE:{verified}"
                provenance[obs.observation_id] = verified
            return None

        cash_only = []
        for key in sorted(by_key):
            accn, end = key
            effective_at = md._period_effective_at(end)
            per_key_id = f"XBRL-{cik}-NET_DEBT-{accn}-{end}"
            existing = metric_observations.get(per_key_id)

            def refuse(reason, *, _end=end, _accn=accn, _existing=existing, _id=per_key_id):
                skipped.append(f"NET_DEBT: skipped period {_end!r} (accn {_accn!r}) -- {reason}")
                if _existing is not None:
                    skipped.append(
                        f"NET_DEBT: stored {_id!r} is not reproduced by the current evidence set for period {_end!r} "
                        f"(accn {_accn!r}); it is left unchanged, and its use is governed by consumer validation (C1)")

            filing_document_id = f"SEC-XBRL-FILING-{accn}"
            exclusion = document_exclusion(filing_document_id)
            if exclusion is not None:
                refuse(f"{filing_document_id!r} is not a visible SEC filing document at this run ({exclusion}); no "
                       "component bound to it is evidence, so no net debt is derived")
                continue
            touched: dict = {}
            for metric_id, observed in by_key[key].items():
                touched.setdefault(metric_id, {}).update(observed)
            for metric_id in sorted(COMPONENT_METRIC_IDS):
                for stored in stored_at(metric_id, effective_at):
                    if stored.source_id == filing_document_id:
                        touched.setdefault(metric_id, {})[stored.observation_id] = stored
            evidence: dict = {}
            excluded = []
            for metric_id in sorted(touched):
                for observation_id, obs in sorted(touched[metric_id].items()):
                    reason = component_exclusion(metric_id, obs, filing_document_id, effective_at)
                    if reason is None:
                        evidence.setdefault(metric_id, {})[observation_id] = obs
                    else:
                        excluded.append(f"{observation_id} ({metric_id}: {reason})")
            if excluded:
                skipped.append(f"NET_DEBT: period {end!r} (accn {accn!r}) -- excluded from the evidence set by P0 eligibility, "
                               f"never used and never assumed to be zero: {'; '.join(excluded)}")
            if all(m in CASH_PRIORITY for m in touched):
                cash_only.append(key)
                if existing is not None:
                    refuse("no debt concept in the evidence set")
                continue
            if self.mode == "CURRENT":
                inconsistent = sorted(m for m, observed in by_key[key].items()
                                      if any(o.observation_id in inconsistent_ids for o in observed.values()))
                if inconsistent:
                    refuse(f"inconsistent duplicate component(s) {inconsistent}; the filing's debt and cash relationships "
                           "cannot be established, so no net debt is derived")
                    continue
            if self.exact:
                # RFC §3.12-§3.13: every pair of eligible claims of a component, under the comparison matrix.
                nums = {m: [num_of(o, chunks) for o in observed.values()] for m, observed in evidence.items()}
                different, not_comparable, unestablished = component_consistency(nums)
                if different:
                    refuse(f"inconsistent component values {different} in the evidence set (current responses plus stored "
                           "components); no value is chosen, so no net debt is derived")
                    continue
                if not_comparable:
                    refuse(f"COMPONENT_UNITS_DIFFER: {not_comparable} carry values in more than one recorded unit; no "
                           "unit is converted or preferred, so no net debt is derived")
                    continue
                if unestablished:
                    refuse(f"EXACT_COMPARISON_UNESTABLISHED: {unestablished} hold a recorded decimal and a float-only "
                           "claim whose floats coincide although the float cannot represent that decimal; no value is "
                           "chosen, so no net debt is derived")
                    continue
                recorded_units = sorted({n.unit for ns in nums.values() for n in ns if n.unit is not None})
                if len(recorded_units) > 1:
                    refuse(f"MIXED_UNITS: the filing's components at this date carry recorded units {recorded_units}; no "
                           "unit is converted or preferred, so no net debt is derived")
                    continue
            else:
                multiple = sorted(m for m, observed in evidence.items() if len({o.reported_value for o in observed.values()}) > 1)
                if self.mode == "N2":
                    same_float_other_decimal = sorted(
                        m for m, observed in evidence.items() if m not in multiple
                        and len({(provenance[i].unit, provenance[i].decimal) for i in observed if i in provenance}) > 1
                        and len({provenance[i].unit for i in observed if i in provenance}) == 1)
                    multiple = sorted(set(multiple) | set(same_float_other_decimal))
                if multiple:
                    refuse(f"inconsistent component values {multiple} in the evidence set (current responses plus stored "
                           "components); no value is chosen, so no net debt is derived")
                    continue
                if self.mode == "N2":
                    units_by_component = {m: {provenance[i].unit for i in observed if i in provenance} for m, observed in evidence.items()}
                    split = sorted(m for m, units in units_by_component.items() if len(units) > 1)
                    if split:
                        refuse(f"COMPONENT_UNITS_DIFFER: {split} carry values in more than one recorded unit; no unit is "
                               "converted or preferred, so no net debt is derived")
                        continue
                    all_units = sorted(set().union(*units_by_component.values())) if units_by_component else []
                    if len(all_units) > 1:
                        refuse(f"MIXED_UNITS: the filing's components at this date carry recorded units {all_units}; no unit "
                               "is converted or preferred, so no net debt is derived")
                        continue
            debt_reported = sorted(m for m in evidence if m not in CASH_PRIORITY)
            chosen = {m: sorted(observed.values(), key=lambda o: o.observation_id)[0] for m, observed in evidence.items()}
            if self.exact:
                outcome, complete, basis, basis_members, cash_metric, findings = assess_exact(
                    {m: component_num(num_of(o, chunks) for o in evidence[m].values()) for m in chosen})
                totals = {name: (str(t.exact) if t.exact is not None else t.value) for name, t in complete}
                checks = [(label, result) for label, result in findings]
            else:
                assessment = assess_component_values({m: o.reported_value for m, o in chosen.items()})
                outcome = assessment.outcome.value
                complete, basis, basis_members, cash_metric = assessment.complete, assessment.basis, assessment.basis_members, assessment.cash_metric
                totals = dict(assessment.complete)
                checks = list(assessment.cross_checks)
            if outcome in ("NO_DEBT_COMPONENT", "NO_COMPLETE_REPRESENTATION"):
                refuse(f"no complete debt representation (reported: {debt_reported}); a missing debt component is never "
                       "assumed to be zero")
                continue
            if outcome == "COMBINED_TOTAL_WITHOUT_COMPONENT_REPRESENTATION":
                refuse(f"combined total uncorroborated: {R1_COMBINED_TOTAL} is the only complete representation "
                       f"(reported: {debt_reported}); a combined total is never the sole basis for net debt (N1′), so no "
                       "net debt is derived")
                continue
            if outcome == "NO_UNRESTRICTED_CASH":
                refuse("no unrestricted cash concept reported")
                continue
            if outcome == "REPRESENTATIONS_DISAGREE":
                refuse(f"conflicting debt representations {totals} / cross-checks {checks}; the relationship cannot be "
                       "established, so no net debt is derived")
                continue
            if outcome in ("NOT_COMPARABLE", "EXACT_AGREEMENT_UNESTABLISHED"):
                refuse(f"{outcome}: representations {totals} / cross-checks {checks}; agreement cannot be established "
                       "exactly, so no net debt is derived")
                continue
            cash_obs = chosen[cash_metric]
            debt_obs = [chosen[m] for m in basis_members]
            value = sum(o.reported_value for o in debt_obs) - cash_obs.reported_value  # valuation arithmetic: float
            input_ids = tuple(o.observation_id for o in (*debt_obs, cash_obs))
            if existing is not None:
                if (existing.category is MetricValueCategory.DERIVED and existing.derivation is not None
                        and set(existing.derivation.input_observation_ids) == set(input_ids)
                        and existing.reported_value == value):
                    continue
                skipped.append(
                    f"NET_DEBT: stored {per_key_id!r} is not reproduced for period {end!r} (accn {accn!r}) -- the "
                    f"re-derivation gives {value!r} from {basis} (inputs {sorted(input_ids)}); the stored "
                    "observation is left unchanged, and its use is governed by consumer validation (C1)")
                continue
            base_formula = (f"net_debt = {' + '.join(m.lower() for m in basis_members)} - {cash_metric.lower()} [{basis}]")
            names = [name for name, _t in complete]
            agreeing = [name for name in names if name not in (basis, R1_COMBINED_TOTAL)]
            cross = [c for c, _ in checks if c.startswith("LONG_TERM_DEBT ==")] if self.exact else [c for c, _ in checks]
            formula = (base_formula + (f"; agrees with {', '.join(agreeing)}" if agreeing else "")
                       + (f"; same-filing consistency check passed: {R1_COMBINED_TOTAL} agrees (not corroboration)"
                          if R1_COMBINED_TOTAL in names else "")
                       + (f"; cross-check passed: {'; '.join(cross)}" if cross else ""))
            net_debt = MetricObservation(
                observation_id=per_key_id, metric_id="NET_DEBT", company_id=company_id,
                category=MetricValueCategory.DERIVED, reported_value=value, effective_at=effective_at,
                publicly_available_at=max(o.publicly_available_at for o in (*debt_obs, cash_obs)), ingested_at=ingested_at,
                recorded_at=recorded_at, derivation=DerivationInfo(input_observation_ids=input_ids,
                                                                   methodology_version=methodology_version, formula=formula))
            metric_observations.add(net_debt)
            observations.append(net_debt)
        if cash_only:
            skipped.append(
                f"NET_DEBT: {len(cash_only)} balance-sheet date(s) reported cash but no debt concept "
                f"{[f'{end} (accn {accn})' for accn, end in cash_only]}; a missing debt concept is never assumed to be zero")
        self.availability_classes = availability_classes
        return observations, skipped


def ingest(store, *, policy, company_id, cik, responses, accepted, recorded_at, run_id):
    """One ingestion run: PRODUCTION alone, PART_J_N2 (part J's own model, for control K5), or production for every
    non-component concept followed by this file's component producer."""
    from investment_engine.point_in_time import market_data as md
    if policy in ("PRODUCTION", "PART_J_N2"):
        written, skipped = J.ingest(store, policy={"PRODUCTION": "PRODUCTION", "PART_J_N2": "N2"}[policy],
                                    company_id=company_id, cik=cik, responses=responses, accepted=accepted,
                                    recorded_at=recorded_at, run_id=run_id)
        return written, skipped, Counter()
    docs, chunks, metrics, identities = store
    common = dict(company_id=company_id, cik=cik, filing_accepted_at=accepted, documents=docs, metric_observations=metrics,
                  methodology_version="methodology_v2.4", ingested_at=recorded_at, recorded_at=recorded_at)
    md.metric_observations_from_xbrl_facts(concept_responses={p: r for p, r in responses.items() if p not in md.DEBT_COMPONENT_METRIC_IDS},
                                           run_id=run_id, chunks=chunks, period_identities=identities, **common)
    producer = Producer(policy)
    written, skipped = producer.run(concept_responses={p: r for p, r in responses.items() if p in md.DEBT_COMPONENT_METRIC_IDS},
                                    chunks=chunks, **common)
    return written, skipped, producer.availability_classes


# =============================================================================================================
# REFERENCE MODEL (Revision 2) consumer overlay: C1 exact and unit checks, the guard matrix, candidate comparability
# =============================================================================================================

@contextlib.contextmanager
def n2_r2_consumer(chunks, record: dict):
    """Production C1 and N1b with Revision 2's comparisons. The production functions run unchanged; the overlay
    adds C1 findings, replaces the guard's numeric comparisons with the matrix, and records which guard outcomes
    were NOT_COMPARABLE or UNESTABLISHED so the model can label them (`record`)."""
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.net_debt_components import (
        CASH_PRIORITY, COMPONENT_METRIC_IDS, DEBT_COMPONENT_IDS, DEBT_TOTAL_LONGTERM_AND_SHORTTERM,
    )
    from investment_engine.point_in_time.metrics import MetricValueCategory
    original_c1, original_eligible, original_guard = rd._c1_finding, rd._NetDebtView.eligible, rd._net_debt_guard
    cache: dict = {}

    def verified(o):
        if o.observation_id not in cache:
            cache[o.observation_id] = J.verify_variant(o, chunks)
        return cache[o.observation_id]

    def eligible(self, o):
        return original_eligible(self, o) and (o.source_chunk_id is None or not isinstance(verified(o), str))

    structural = {"INPUT_MISSING", "INPUT_NOT_FACT", "INPUT_COMPANY_MISMATCH", "INPUT_DATE_MISMATCH", "INPUT_NOT_FINITE",
                  "INPUT_NOT_BOUND_TO_A_VISIBLE_SEC_FILING", "INPUTS_FROM_MORE_THAN_ONE_FILING", "INPUT_NOT_VISIBLE",
                  "NOT_EXACTLY_ONE_REPRESENTATION_AND_ONE_CASH_INPUT"}

    def c1(candidate, inputs, view):
        """Production C1's structural checks unchanged; its numeric steps transcribed in the same order with
        Revision 2's comparisons (RFC §3.12). VALUE_NOT_REPRODUCED stays valuation arithmetic (floats)."""
        from investment_engine.point_in_time.net_debt_components import (
            DEBT_REPRESENTATIONS, LONG_TERM_DEBT_CROSS_CHECK, R1_COMBINED_TOTAL, is_finite_number,
        )
        if any(i is not None and i.source_chunk_id is not None and isinstance(verified(i), str) for i in inputs):
            return "UNVERIFIED_VARIANT_PROVENANCE", None, None, None
        result = original_c1(candidate, inputs, view)
        if result[0] in structural:
            return result
        filing = inputs[0].source_id
        claims = {m: [num_of(o, chunks) for o in view.visible(m) if view.eligible(o) and o.source_id == filing]
                  for m in COMPONENT_METRIC_IDS}
        claims = {m: v for m, v in claims.items() if v}
        different, not_comparable, unestablished = component_consistency(claims)
        consistent = {m: component_num(v) for m, v in claims.items()
                      if m not in different and m not in not_comparable and m not in unestablished}
        complete = {name: total(consistent[m] for m in members) for name, members in DEBT_REPRESENTATIONS
                    if all(m in consistent for m in members)}
        debt_sum = total(num_of(i, chunks) for i in inputs if i.metric_id in DEBT_COMPONENT_IDS)
        debt_in = sorted(i.metric_id for i in inputs if i.metric_id in DEBT_COMPONENT_IDS)
        basis = next((name for name, members in DEBT_REPRESENTATIONS if sorted(members) == debt_in), None)
        if basis == R1_COMBINED_TOTAL and not any(
                name != R1_COMBINED_TOTAL and compare(t, debt_sum) in (EQUAL, EQUAL_AT_FLOAT_PRECISION)
                for name, t in complete.items()):
            return "R1_WITHOUT_A_CONSISTENT_COMPONENT_REPRESENTATION_IN_THE_SAME_FILING", None, None, None
        if different:
            return "INCONSISTENT_COMPONENT_VISIBLE", None, None, None
        if not_comparable:
            return "COMPONENT_UNITS_DIFFER", None, None, None
        if unestablished:
            return "EXACT_COMPARISON_UNESTABLISHED", None, None, None
        if len({n.unit for ns in claims.values() for n in ns if n.unit is not None}) > 1:
            return "MIXED_UNITS", None, None, None
        totals = list(complete.values())
        pairs = [compare(a, b) for i, a in enumerate(totals) for b in totals[i + 1:]]
        if DIFFERENT in pairs:
            return "REPRESENTATIONS_DISAGREE", None, None, None
        ltd, noncurrent, current = LONG_TERM_DEBT_CROSS_CHECK
        cross = (compare(consistent[ltd], total([consistent[noncurrent], consistent[current]]))
                 if all(m in consistent for m in LONG_TERM_DEBT_CROSS_CHECK) else None)
        if cross == DIFFERENT:
            return "LONG_TERM_DEBT_CROSS_CHECK_FAILED", None, None, None
        if UNESTABLISHED in pairs or cross == UNESTABLISHED:
            return "EXACT_COMPARISON_UNESTABLISHED", None, None, None
        if NOT_COMPARABLE in pairs or cross == NOT_COMPARABLE:
            return "MIXED_UNITS", None, None, None
        cash_in = [i for i in inputs if i.metric_id in CASH_PRIORITY]
        if cash_in[0].metric_id != next((m for m in CASH_PRIORITY if m in claims), None):
            return "CASH_NOT_PRIORITY", None, None, None
        float_debt_sum = sum(i.reported_value for i in inputs if i.metric_id in DEBT_COMPONENT_IDS)
        cash_value = cash_in[0].reported_value
        if not is_finite_number(candidate.reported_value) or candidate.reported_value != float_debt_sum - cash_value:
            return "VALUE_NOT_REPRODUCED", None, None, None
        return None, float_debt_sum, cash_in[0].metric_id, cash_value

    def candidate_parts(view, candidate):
        inputs = [view.get(i) for i in candidate.observation.derivation.input_observation_ids]
        debt = total(num_of(i, chunks) for i in inputs if i.metric_id in DEBT_COMPONENT_IDS)
        cash = next(num_of(i, chunks) for i in inputs if i.metric_id in CASH_PRIORITY)
        return debt, cash

    def guard(view, validated):
        """N1b with the Revision 2 matrix (RFC §3.13). Same inputs and outputs as the production guard."""
        if not validated:
            return [], [], []
        combined_all = [o for o in view.visible(DEBT_TOTAL_LONGTERM_AND_SHORTTERM) if o.category is MetricValueCategory.FACT]
        combined = [o for o in combined_all if view.eligible(o)]
        notes = []
        if len(combined) != len(combined_all):
            notes.append("ineligible combined-total evidence is present and is not used by the guard")
        cash_conflicts, unreconciled, matrix = [], [], []
        for total_obs in combined:
            t = num_of(total_obs, chunks)
            for candidate in validated:
                debt, cash_used = candidate_parts(view, candidate)
                result = compare(t, debt)
                matrix.append(("combined_total", total_obs.observation_id, candidate.observation.observation_id, result))
                if result != EQUAL and result != EQUAL_AT_FLOAT_PRECISION and total_obs not in unreconciled:
                    unreconciled.append(total_obs)
                for cash in view.visible(candidate.cash_metric):
                    if view.eligible(cash) and cash.source_id == total_obs.source_id:
                        cash_result = compare(num_of(cash, chunks), cash_used)
                        matrix.append(("cash", cash.observation_id, candidate.observation.observation_id, cash_result))
                        if cash_result == DIFFERENT:
                            cash_conflicts.append((cash, total_obs, candidate))
                        elif cash_result == NOT_COMPARABLE:
                            notes.append("COMBINED-TOTAL FILING CASH NOT COMPARABLE: recorded units differ; neither "
                                         "agreement nor a value conflict")
                        elif cash_result == UNESTABLISHED:
                            notes.append("COMBINED-TOTAL FILING CASH: exact comparison unestablished")
                            if total_obs not in unreconciled:
                                unreconciled.append(total_obs)
                other_cash = [m for m in CASH_PRIORITY if m != candidate.cash_metric]
                if any(view.eligible(x) and x.source_id == total_obs.source_id for m in other_cash for x in view.visible(m)):
                    notes.append("a combined-total filing reports cash under a different cash concept, which is not compared")
        labels = {r for kind, _a, _b, r in matrix if kind == "combined_total"}
        if NOT_COMPARABLE in labels:
            notes.append("COMBINED_TOTAL_NOT_COMPARABLE: a visible combined total carries a recorded unit different from "
                         "the validated candidate's; comparability cannot be established (not a value difference)")
        if UNESTABLISHED in labels:
            notes.append("EXACT_COMPARISON_UNESTABLISHED: a combined total and a validated debt sum coincide only as floats")
        if combined and not unreconciled:
            notes.append("visible combined total(s) equal the validated debt sum: numerical equality only (scope and "
                         "independence unknown); not corroboration")
        record.setdefault("guard", []).extend(matrix)
        return cash_conflicts, unreconciled, sorted(set(notes))

    rd._c1_finding, rd._NetDebtView.eligible, rd._net_debt_guard = c1, eligible, guard
    try:
        yield
    finally:
        rd._c1_finding, rd._NetDebtView.eligible, rd._net_debt_guard = original_c1, original_eligible, original_guard


def model_condition(metrics, docs, chunks, ticker, as_of, anchor, engine_condition: dict, record: dict) -> dict:
    """The Revision 2 model's net-debt condition. It equals the engine's resolution under the overlay, except:
    - candidates in different recorded units (RFC §3.13): NOT_COMPARABLE (INSUFFICIENT), never a value conflict
      or agreement; a value difference among comparable candidates stays a conflict;
    - a guard insufficiency whose only cause was NOT_COMPARABLE or UNESTABLISHED is labelled so."""
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.net_debt_components import DEBT_COMPONENT_IDS, CASH_PRIORITY
    facts = rd._visible_facts(metrics, "NET_DEBT", ticker, as_of, rd._NET_DEBT_CATEGORIES)
    period = anchor if anchor is not None else (max((o.effective_at for o in facts), default=None))
    group = [o for o in facts if o.effective_at == period]
    candidates = []
    for o in group:
        unit, exact = None, None
        if o.derivation is not None:
            inputs = [metrics.get(i) for i in o.derivation.input_observation_ids]
            if all(i is not None for i in inputs):
                nums = [num_of(i, chunks) for i in inputs]
                debt = total(n for n, i in zip(nums, inputs) if i.metric_id in DEBT_COMPONENT_IDS)
                cash = [n for n, i in zip(nums, inputs) if i.metric_id in CASH_PRIORITY]
                if len(cash) == 1:
                    units = {debt.unit, cash[0].unit}
                    unit = next(iter(units)) if len(units) == 1 and None not in units else None
                    exact = (debt.exact - cash[0].exact) if debt.exact is not None and cash[0].exact is not None else None
        candidates.append(Num(exact, o.reported_value, unit))
    pairs = [compare(a, b) for i, a in enumerate(candidates) for b in candidates[i + 1:]]
    condition = dict(engine_condition)
    if NOT_COMPARABLE in pairs:
        if DIFFERENT in pairs:
            condition.update(condition="CONFLICT", label="VALUE_CONFLICT among comparable candidates; others NOT_COMPARABLE")
        else:
            condition.update(condition="INSUFFICIENT:NET_DEBT_CANDIDATES_NOT_COMPARABLE", value=None,
                             label="candidates carry different recorded units")
        return condition
    if DIFFERENT in pairs and engine_condition["condition"] != "CONFLICT":
        condition.update(condition="CONFLICT", value=None,
                         label="candidates differ exactly although their floats coincide")
        return condition
    if engine_condition["reason"] == "UNRECONCILED_COMBINED_DEBT_TOTAL":
        results = {r for kind, _a, _b, r in record.get("guard", []) if kind == "combined_total"}
        if results and DIFFERENT not in results:
            if NOT_COMPARABLE in results:
                condition.update(condition="INSUFFICIENT:COMBINED_TOTAL_NOT_COMPARABLE")
            elif UNESTABLISHED in results:
                condition.update(condition="INSUFFICIENT:EXACT_COMPARISON_UNESTABLISHED")
    return condition


# =============================================================================================================
# Synthetic cases (SYNTHETIC fixtures; not market evidence)
# =============================================================================================================

K_ACCN, K_OTHER, K_END = J.SYN_ACCN, J.SYN_OTHER_ACCN, J.SYN_END
T = J.T


def responses(spec: dict, accn: str) -> dict:
    """spec: concept -> list of (unit, value text[, filed])."""
    out = {}
    for concept, facts in spec.items():
        units = defaultdict(list)
        for fact in facts:
            unit, value = fact[0], fact[1]
            filed = fact[2] if len(fact) > 2 else ("2026-02-20" if accn == K_ACCN else "2026-05-01")
            val = J._tok(value) if isinstance(value, str) and value[:1] in "-0123456789" else value
            units[unit].append({"end": K_END, "val": val, "accn": accn, "form": "10-K", "filed": filed, "fy": 2025, "fp": "FY"})
        out[("us-gaap", concept)] = {"units": dict(units)}
    return out


def _condition(reason):
    """Part H's net-debt condition vocabulary."""
    return {None: "RESOLVED", "VALUE_CONFLICT": "CONFLICT", "CASH_VALUE_CONFLICT": "CONFLICT", "MISSING": "MISSING",
            "INCOHERENT_SNAPSHOT": "INCOHERENT_SNAPSHOT"}.get(reason, f"INSUFFICIENT:{reason}")


def evaluate(engine, store, as_of, consumer) -> dict:
    from investment_engine.expectations import reverse_dcf as rd
    docs, chunks, metrics, _i = store
    record: dict = {}
    if consumer == "N2_R2":
        context = n2_r2_consumer(chunks, record)
    elif consumer == "N2_R1":
        context = J.n2_consumer(chunks)
    else:
        context = contextlib.nullcontext()
    with context:
        gap = engine.evaluate(company_id=J.SYN_COMPANY, security_id="SYN-SEC", as_of=as_of, assumptions=H._assumptions())
        resolution = rd._resolve_net_debt(metrics, docs, "NET_DEBT", J.SYN_COMPANY, as_of, J.SYN_E)
    reason = resolution.reason.value if resolution.reason else None
    engine_condition = {"reason": reason, "condition": _condition(reason),
                        "value": H._value(resolution.observation.reported_value) if resolution.observation else None}
    row = {"as_of": as_of.isoformat(), "engine_status": gap.gap_status.value, "engine_net_debt": engine_condition,
           "notes": gap.uncertainty.notes or ""}
    if consumer == "N2_R2":
        model = model_condition(metrics, docs, chunks, J.SYN_COMPANY, as_of, J.SYN_E, engine_condition, record)
        row["model_net_debt"] = model
        row["model_status"] = (gap.gap_status.value if model["condition"] == engine_condition["condition"] else
                               "CONFLICTING_EVIDENCE" if model["condition"] == "CONFLICT" else "INSUFFICIENT_EVIDENCE")
        row["guard_matrix"] = sorted({f"{k}:{r}" for k, _a, _b, r in record.get("guard", [])})
    return row


def run_case(case: dict, consumer: str, default_policy: str) -> dict:
    store, engine, gaps = J._syn_store()
    _d, chunks, metrics, _i = store
    steps, violations, snap_obs, snap_gaps = [], [], {}, {}
    availability = Counter()
    for step in case["steps"]:
        kind = step[0]
        if kind == "ingest":
            recorded_at, spec = step[1], step[2]
            accn = step[3] if len(step) > 3 and step[3] else K_ACCN
            policy = step[4] if len(step) > 4 else default_policy
            written, skipped, classes = ingest(store, policy=policy, company_id=J.SYN_COMPANY, cik=J.SYN_CIK,
                                               responses=responses(spec, accn), accepted=J.SYN_ACCEPTED,
                                               recorded_at=recorded_at, run_id=f"K-{recorded_at:%m%d}")
            availability.update(classes)
            steps.append({"ingest": recorded_at.isoformat(), "policy": policy, "accession": accn,
                          "written": sorted(f"{o.metric_id}={o.reported_value!r}@{o.publicly_available_at.date()}" for o in written),
                          "skips": skipped})
        elif kind == "evaluate":
            steps.append({"evaluate": evaluate(engine, store, step[1], consumer)})
        elif kind == "operational_read":
            steps.append({"operational_read": step[1].isoformat(), "DEBT_CURRENT": sorted(
                f"{o.reported_value!r}" for o in metrics.operational_replay_as_of_at_period("DEBT_CURRENT", J.SYN_COMPANY, step[1], effective_at=J.SYN_E))})
        for oid, fp in snap_obs.items():
            current = metrics.get(oid)
            if current is None or H._fingerprint(H._observation_record(current)) != fp:
                violations.append(f"observation {oid} changed")
        for gid, fp in snap_gaps.items():
            if gaps.get(gid) is None or J._gap_fingerprint(gaps.get(gid)) != fp:
                violations.append(f"evaluation {gid} changed")
        snap_obs = {o.observation_id: H._fingerprint(H._observation_record(o)) for o in metrics._by_id.values()}
        snap_gaps = {g.expectations_gap_id: J._gap_fingerprint(g) for g in gaps.for_security("SYN-SEC")}
    return {"steps": steps, "availability_classes": dict(availability), "pair_labels": pair_labels(store),
            "immutability_violations": violations, "fingerprints": J.fingerprints(store)}


def pair_labels(store) -> dict:
    """Every pair of stored claims of one component, filing and date, labelled from fields and chunks only. A
    verified duplicate needs two verified claims with the same unit and exact decimal, which N2 identity makes
    one observation; a legacy/new pair is never a verified duplicate."""
    from investment_engine.point_in_time.net_debt_components import COMPONENT_METRIC_IDS
    _d, chunks, metrics, _i = store
    groups = defaultdict(list)
    for o in metrics._by_id.values():
        if o.metric_id in COMPONENT_METRIC_IDS:
            groups[(o.metric_id, o.source_id, o.effective_at)].append(o)
    labels = Counter()
    for members in groups.values():
        for i, a in enumerate(members):
            for b in members[i + 1:]:
                na, nb = num_of(a, chunks), num_of(b, chunks)
                kinds = "+".join(sorted(("verified" if n.exact is not None else "unit-unrecorded") for n in (na, nb)))
                result = compare(na, nb)
                if result == EQUAL:
                    result = "VERIFIED_DUPLICATE"
                labels[f"{kinds}:{result}"] += 1
    return dict(sorted(labels.items()))


def cases() -> dict:
    r1, r2 = T(2026, 9, 1), T(2026, 10, 1)
    sept, octo = T(2026, 9, 15), T(2026, 10, 15)
    big = "9007199254740992"
    usd_r2 = {"LongTermDebtNoncurrent": [("USD", "700")], "DebtCurrent": [("USD", "100")],
              "CashAndCashEquivalentsAtCarryingValue": [("USD", "200")]}
    eur_r2_600 = {"LongTermDebtNoncurrent": [("EUR", "700")], "DebtCurrent": [("EUR", "100")],
                  "CashAndCashEquivalentsAtCarryingValue": [("EUR", "200")]}

    def combined(unit, value, cash=None):
        spec = {"DebtLongtermAndShorttermCombinedAmount": [(unit, value)]}
        if cash is not None:
            spec["CashAndCashEquivalentsAtCarryingValue"] = [(unit, cash)]
        return spec

    return {
        # ---- gap 1: exact decimals ------------------------------------------------------------------------------
        "X1_owner_case_R1_and_R2_equal_only_as_floats": {
            "what": "Noncurrent 9007199254740992, current 0, cash 0, combined total 9007199254740993, one response.",
            "steps": [("ingest", r1, {"LongTermDebtNoncurrent": [("USD", big)], "DebtCurrent": [("USD", "0")],
                                      "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")],
                                      "DebtLongtermAndShorttermCombinedAmount": [("USD", "9007199254740993")]}),
                      ("evaluate", octo)]},
        "X2_long_term_debt_cross_check_equal_only_as_floats": {
            "what": "R3 (noncurrent 9007199254740992, current maturities 0, short-term 0), LongTermDebt 9007199254740993.",
            "steps": [("ingest", r1, {"LongTermDebtNoncurrent": [("USD", big)], "LongTermDebtCurrent": [("USD", "0")],
                                      "ShortTermBorrowings": [("USD", "0")], "LongTermDebt": [("USD", "9007199254740993")],
                                      "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]}),
                      ("evaluate", octo)]},
        "X3_exact_agreement_where_floats_disagree": {
            "what": "Noncurrent 0.1, current 0.2, combined 0.3, cash 0: exact decimals agree, floats do not (0.1+0.2). "
                    "The NET_DEBT value stays valuation arithmetic (a float).",
            "steps": [("ingest", r1, {"LongTermDebtNoncurrent": [("USD", "0.1")], "DebtCurrent": [("USD", "0.2")],
                                      "DebtLongtermAndShorttermCombinedAmount": [("USD", "0.3")],
                                      "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]}),
                      ("evaluate", octo)]},
        "X4_consumer_rejects_a_stored_float_only_agreement": {
            "what": "X1's store written by Revision 1's model (no exact check), then evaluated by each consumer.",
            "steps": [("ingest", r1, {"LongTermDebtNoncurrent": [("USD", big)], "DebtCurrent": [("USD", "0")],
                                      "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")],
                                      "DebtLongtermAndShorttermCombinedAmount": [("USD", "9007199254740993")]},
                       None, "N2_R1"),
                      ("evaluate", octo)]},
        "X5_legacy_float_against_a_colliding_recorded_decimal": {
            "what": "A legacy (production) DebtCurrent 9007199254740992 and NET_DEBT; a later N2 retrieval reports "
                    "9007199254740993: the floats coincide, the legacy record cannot show which decimal it held.",
            "steps": [("ingest", r1, {"LongTermDebtNoncurrent": [("USD", "0")], "DebtCurrent": [("USD", big)],
                                      "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]}, None, "PRODUCTION"),
                      ("ingest", r2, {"LongTermDebtNoncurrent": [("USD", "0")], "DebtCurrent": [("USD", "9007199254740993")],
                                      "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]}),
                      ("evaluate", octo)]},
        "X6_legacy_and_new_equal_values": {
            "what": "A legacy R2 store re-ingested under N2 with the same values: consistent at float precision, "
                    "never a verified duplicate; the stored NET_DEBT replays.",
            "steps": [("ingest", r1, usd_r2, None, "PRODUCTION"), ("ingest", r2, usd_r2), ("evaluate", octo)]},
        "X7_guard_exact": {
            "what": "A USD R2 derivation with debt 9007199254740992 (filing K); another filing's USD combined total "
                    "9007199254740993.",
            "steps": [("ingest", r1, {"LongTermDebtNoncurrent": [("USD", big)], "DebtCurrent": [("USD", "0")],
                                      "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]}),
                      ("ingest", r2, combined("USD", "9007199254740993"), K_OTHER), ("evaluate", octo)]},
        # ---- gap 2: units in the guard, the cash check and candidates --------------------------------------------
        "U1_owner_case_EUR_combined_800_and_EUR_cash_250": {
            "what": "Validated USD R2 (debt 800, cash 200) in filing K; filing Q2 reports EUR combined 800, EUR cash 250.",
            "steps": [("ingest", r1, usd_r2), ("ingest", r2, combined("EUR", "800", "250"), K_OTHER), ("evaluate", octo)]},
        "U2_EUR_combined_equal_number_no_cash": {
            "what": "Filing Q2: EUR combined 800 only (an equal number in another unit).",
            "steps": [("ingest", r1, usd_r2), ("ingest", r2, combined("EUR", "800"), K_OTHER), ("evaluate", octo)]},
        "U3_EUR_combined_unequal_EUR_cash_equal_number": {
            "what": "Filing Q2: EUR combined 850, EUR cash 200.",
            "steps": [("ingest", r1, usd_r2), ("ingest", r2, combined("EUR", "850", "200"), K_OTHER), ("evaluate", octo)]},
        "U4_control_USD_combined_850": {
            "what": "Filing Q2: USD combined 850 (same unit, different value).",
            "steps": [("ingest", r1, usd_r2), ("ingest", r2, combined("USD", "850"), K_OTHER), ("evaluate", octo)]},
        "U5_control_USD_combined_800_cash_250": {
            "what": "Filing Q2: USD combined 800, USD cash 250 (same unit, cash differs).",
            "steps": [("ingest", r1, usd_r2), ("ingest", r2, combined("USD", "800", "250"), K_OTHER), ("evaluate", octo)]},
        "U6_unit_unrecorded_combined_800_cash_250": {
            "what": "Filing Q2 ingested by current production (unit unrecorded): combined 800, cash 250.",
            "steps": [("ingest", r1, usd_r2), ("ingest", r2, combined("USD", "800", "250"), K_OTHER, "PRODUCTION"),
                      ("evaluate", octo)]},
        "U7_candidates_USD_600_and_EUR_600": {
            "what": "Two validated derivations of the same date: USD 600 (filing K), EUR 600 (filing Q).",
            "steps": [("ingest", r1, usd_r2), ("ingest", r2, eur_r2_600, K_OTHER), ("evaluate", octo)]},
        "U8_candidates_USD_600_and_EUR_650": {
            "what": "USD 600 (filing K), EUR 650 (filing Q).",
            "steps": [("ingest", r1, usd_r2),
                      ("ingest", r2, {**eur_r2_600, "DebtCurrent": [("EUR", "150")]}, K_OTHER), ("evaluate", octo)]},
        "X8_candidates_equal_only_as_floats": {
            "what": "Two USD derivations in two filings: debt 9007199254740992 and 9007199254740993, cash 0.",
            "steps": [("ingest", r1, {"LongTermDebtNoncurrent": [("USD", big)], "DebtCurrent": [("USD", "0")],
                                      "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]}),
                      ("ingest", r2, {"LongTermDebtNoncurrent": [("USD", "9007199254740993")], "DebtCurrent": [("USD", "0")],
                                      "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]}, K_OTHER),
                      ("evaluate", octo)]},
        "U9_control_candidates_USD_600_and_USD_650": {
            "what": "USD 600 (filing K), USD 650 (filing Q).",
            "steps": [("ingest", r1, usd_r2),
                      ("ingest", r2, {**usd_r2, "DebtCurrent": [("USD", "150")]}, K_OTHER), ("evaluate", octo)]},
        # ---- gap 3: availability evidence ------------------------------------------------------------------------
        "A1_partial_ingestion": {
            "what": "Run 1 retrieves only part of the response (DebtCurrent 100); run 2 retrieves the full response "
                    "(100 and 150), which the filing contained all along.",
            "steps": [("ingest", r1, usd_r2), ("ingest", r2, {**usd_r2, "DebtCurrent": [("USD", "100"), ("USD", "150")]}),
                      ("operational_read", sept), ("evaluate", sept), ("evaluate", octo)]},
        "A2_owner_case_legacy_unknown_unit_then_EUR": {
            "what": "Legacy store (production): R2 and NET_DEBT 600. A later N2 retrieval: DebtCurrent 100 EUR, "
                    "noncurrent 700 USD, cash 200 USD. September is re-evaluated after the October retrieval.",
            "steps": [("ingest", r1, usd_r2, None, "PRODUCTION"), ("evaluate", sept),
                      ("ingest", r2, {**usd_r2, "DebtCurrent": [("EUR", "100")]}),
                      ("operational_read", sept), ("evaluate", sept), ("evaluate", octo)]},
        "A2b_legacy_unknown_unit_then_only_EUR_DebtCurrent": {
            "what": "As A2, but the later retrieval holds only DebtCurrent 100 EUR.",
            "steps": [("ingest", r1, usd_r2, None, "PRODUCTION"), ("ingest", r2, {"DebtCurrent": [("EUR", "100")]}),
                      ("evaluate", sept), ("evaluate", octo)]},
        "A3_uncertain_availability": {
            "what": "A later retrieval reports DebtCurrent 150 whose own `filed` date (2026-06-01) is after the "
                    "accession's acceptance (2026-02-20): its filing-time availability is not established.",
            "steps": [("ingest", r1, usd_r2), ("ingest", r2, {**usd_r2, "DebtCurrent": [("USD", "100"), ("USD", "150", "2026-06-01")]}),
                      ("evaluate", sept), ("evaluate", octo)]},
        "A4_attributed_backfill_C09": {
            "what": "Part J's J1 under Revision 2: a later retrieval reports 150 under the same accession. The research "
                    "re-evaluation of September legitimately changes; the stored evaluation does not; operational "
                    "replay shows what the system held.",
            "steps": [("ingest", r1, usd_r2), ("evaluate", sept), ("ingest", r2, {**usd_r2, "DebtCurrent": [("USD", "150")]}),
                      ("operational_read", sept), ("evaluate", sept), ("evaluate", octo)]},
    }


# =============================================================================================================
# Real data
# =============================================================================================================

def evaluate_rows(store, ticker, consumer, label) -> list[dict]:
    """Part H's engine evaluation, one date at a time, so each evaluation's guard outcomes are recorded alone."""
    from investment_engine.expectations import InMemoryExpectationsGapRepository, ReverseDCFEngine
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
    from investment_engine.repricing.prices import InMemoryPriceObservationRepository
    docs, chunks, metrics, identities = store
    out = []
    for as_of in H.s0b3.GRID:
        record: dict = {}
        if consumer == "N2_R2":
            context = n2_r2_consumer(chunks, record)
        elif consumer == "N2_R1":
            context = J.n2_consumer(chunks)
        else:
            context = contextlib.nullcontext()
        anchor = max((d for d in (rd._latest_effective_at(metrics, "REVENUE", ticker, as_of),
                                  rd._latest_effective_at(metrics, "DILUTED_SHARES_OUTSTANDING", ticker, as_of)) if d),
                     default=None)
        with context:
            engine = ReverseDCFEngine(
                metric_observations=metrics, prices=InMemoryPriceObservationRepository(docs, chunks),
                data_health=InMemoryDataHealthRunRepository(), expectations_gaps=InMemoryExpectationsGapRepository(),
                methodology_version="methodology_v2.4", run_id=f"K-{label}-{ticker}-{as_of:%Y%m%d}", documents=docs,
                period_identities=identities)
            gap = engine.evaluate(company_id=ticker, security_id=f"{ticker}-SEC", as_of=as_of, assumptions=H._assumptions())
            engine_condition = H._engine_net_debt(metrics, docs, ticker, as_of, anchor)
        notes = gap.uncertainty.notes or ""
        row = {"as_of": as_of.date().isoformat(), "status": gap.gap_status.value,
               "category": H._category(gap.gap_status.value, notes), "net_debt_input": engine_condition,
               "evidence": sorted(gap.evidence), "evidence_descriptors": sorted(J.descriptor(store, i) for i in gap.evidence)}
        if consumer == "N2_R2":
            model = model_condition(metrics, docs, chunks, ticker, as_of, anchor,
                                    {"reason": engine_condition["reason"], "condition": engine_condition["condition"],
                                     "value": engine_condition["value"]}, record)
            row["model_condition"] = model["condition"]
            row["guard_results"] = sorted({r for _k, _a, _b, r in record.get("guard", [])})
        out.append(row)
    return out


def _summary(rows_by_issuer: dict) -> dict:
    flat = [(t, r) for t, rs in rows_by_issuer.items() for r in rs]
    return {"status_counts": dict(sorted(Counter(r["status"] for _t, r in flat).items())),
            "usable": sorted(f"{t} {r['as_of']}" for t, r in flat if r["status"] == "SOLVED"),
            "net_debt_conditions": dict(sorted(Counter(r["net_debt_input"]["condition"] for _t, r in flat).items())),
            "model_condition_differs_from_engine": sum(1 for _t, r in flat if "model_condition" in r
                                                       and r["model_condition"] != r["net_debt_input"]["condition"]),
            "guard_results": dict(sorted(Counter(g for _t, r in flat for g in r.get("guard_results", [])).items()))}


def _diff(base: dict, other: dict) -> dict:
    changes = Counter()
    for ticker, rows in base.items():
        for a, b in zip(rows, other[ticker]):
            for field in ("status", "category"):
                if a[field] != b[field]:
                    changes[field] += 1
            if (a["net_debt_input"]["condition"], a["net_debt_input"]["value"]) != (b["net_debt_input"]["condition"], b["net_debt_input"]["value"]):
                changes["net_debt_input"] += 1
            if a["evidence"] != b["evidence"]:
                changes["evidence_ids"] += 1
            if a["evidence_descriptors"] != b["evidence_descriptors"]:
                changes["evidence_descriptors"] += 1
    return dict(sorted(changes.items()))


def _layout_dependence(rows_by_layout: dict, key: str) -> dict:
    def sig(layout):
        return {(t, r["as_of"]): (r["status"], r["net_debt_input"]["condition"]) for t, rs in rows_by_layout[layout][key].items() for r in rs}
    ref = sig("SINGLE")
    return {layout: {"rows_with_different_status": sum(1 for k in ref if ref[k][0] != sig(layout)[k][0]),
                     "rows_with_different_net_debt_condition": sum(1 for k in ref if ref[k][1] != sig(layout)[k][1]),
                     "issuers_differing": dict(Counter(k[0] for k in ref if ref[k] != sig(layout)[k]))}
            for layout in LAYOUTS[1:]}


def real_data(responses_by_ticker, accepted) -> tuple[dict, dict]:
    exports = {layout: json.loads((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in LAYOUTS}
    part_i = json.loads((HERE / "repair_comparison.json").read_text())
    R2 = H._local("contract_simulation")
    controls = {"K1_CURRENT_equals_production": True, "K5_N2_R1_equals_part_J": True,
                "K2_overlay_without_variants_equals_engine": True, "K4_legacy_rows_equal_part_I": True,
                "K6_real_data_labels_only_where_evidence_requires": True}
    fresh, legacy, fresh_rows, legacy_rows = {}, {}, {}, {}
    for layout in LAYOUTS:
        runs = J._runs(layout, R2)
        rows, claims, prints, skips, availability, labels = {}, {}, {}, {}, {}, {}
        for policy, consumer in (("PRODUCTION", "CURRENT"), ("CURRENT", "CURRENT"), ("PART_J_N2", "N2_R1"),
                                 ("N2_R1", "N2_R1"), ("N2_R2", "N2_R2")):
            rows[policy], prints[policy], skips[policy] = {}, {}, {}
            claim_totals, classes, pair_counts = Counter(), Counter(), Counter()
            for ticker, cik in sorted(H.s0b3.SAMPLE.items()):
                store = J._new_store()
                run_skips = []
                for n, pairs in enumerate(runs):
                    _w, s, c = ingest(store, policy=policy, company_id=ticker, cik=cik,
                                      responses={p: responses_by_ticker[ticker].get(p) for p in pairs}, accepted=accepted[ticker],
                                      recorded_at=H.s1.RECORDED + dt.timedelta(days=n), run_id=f"S0-ND-{layout}-{n}")
                    run_skips.append(s)
                    classes.update(c)
                prints[policy][ticker], skips[policy][ticker] = J.fingerprints(store), run_skips
                if policy in ("PRODUCTION", "N2_R2"):
                    rows[policy][ticker] = evaluate_rows(store, ticker, consumer, f"{layout}-{policy}")
                    claim_totals.update(J.stored_claims(store))
                    pair_counts.update(pair_labels(store))
            claims[policy], availability[policy], labels[policy] = dict(claim_totals), dict(classes), dict(pair_counts)
        if prints["CURRENT"] != prints["PRODUCTION"] or skips["CURRENT"] != skips["PRODUCTION"]:
            controls["K1_CURRENT_equals_production"] = False
        if prints["N2_R1"] != prints["PART_J_N2"] or skips["N2_R1"] != skips["PART_J_N2"]:
            controls["K5_N2_R1_equals_part_J"] = False
        summary = {k: _summary(v) for k, v in rows.items() if v}
        if summary["N2_R2"]["model_condition_differs_from_engine"]:
            controls["K6_real_data_labels_only_where_evidence_requires"] = False
        fresh_rows[layout] = rows
        fresh[layout] = {"summary": summary, "stored_claims": {k: v for k, v in claims.items() if v},
                         "availability_classes_N2_R2": availability["N2_R2"], "pair_labels_N2_R2": labels["N2_R2"],
                         "changes_N2_R2_vs_production": _diff(rows["PRODUCTION"], rows["N2_R2"])}
    fresh["layout_dependence"] = {"PRODUCTION": _layout_dependence(fresh_rows, "PRODUCTION"),
                                  "N2_R2": _layout_dependence(fresh_rows, "N2_R2")}

    for layout in LAYOUTS:
        rows, claims, labels, availability = {}, {}, {}, {}
        for key, consumer, reingest in (("as_is|CURRENT", "CURRENT", None), ("as_is|N2_R2", "N2_R2", None),
                                        ("plus_one_run|CURRENT", "CURRENT", "PRODUCTION"),
                                        ("plus_one_run|N2_R2", "N2_R2", "N2_R2")):
            rows[key] = {}
            claim_totals, pair_counts, classes = Counter(), Counter(), Counter()
            for ticker, cik in sorted(H.s0b3.SAMPLE.items()):
                store = H._legacy_store(ticker, cik, responses_by_ticker, accepted, exports[layout]["issuers"][ticker])
                if reingest:
                    _w, _s, c = ingest(store, policy=reingest, company_id=ticker, cik=cik,
                                       responses={p: responses_by_ticker[ticker].get(p) for p in H.s0b3.CONCEPTS},
                                       accepted=accepted[ticker], recorded_at=H.s1.RECORDED + J.REINGEST_OFFSET,
                                       run_id=f"K-REINGEST-{layout}")
                    classes.update(c)
                rows[key][ticker] = evaluate_rows(store, ticker, consumer, f"{layout}-{key}")
                claim_totals.update(J.stored_claims(store))
                pair_counts.update(pair_labels(store))
            claims[key], labels[key], availability[key] = dict(claim_totals), dict(pair_counts), dict(classes)
        summary = {k: _summary(v) for k, v in rows.items()}
        if summary["as_is|CURRENT"]["status_counts"] != part_i["repaired_summary"]["status_counts"][f"{layout}|legacy"]:
            controls["K4_legacy_rows_equal_part_I"] = False
        if _diff(rows["as_is|CURRENT"], rows["as_is|N2_R2"]):
            controls["K2_overlay_without_variants_equals_engine"] = False
        if summary["as_is|N2_R2"]["model_condition_differs_from_engine"] or summary["plus_one_run|N2_R2"]["model_condition_differs_from_engine"]:
            controls["K6_real_data_labels_only_where_evidence_requires"] = False
        legacy_rows[layout] = rows
        legacy[layout] = {"summary": summary, "stored_claims": claims, "pair_labels": labels,
                          "availability_classes": availability,
                          "changes": {"as_is: N2_R2 consumer vs engine": _diff(rows["as_is|CURRENT"], rows["as_is|N2_R2"]),
                                      "plus one run: N2_R2 vs current producer and engine": _diff(rows["plus_one_run|CURRENT"],
                                                                                                  rows["plus_one_run|N2_R2"])}}
    legacy["layout_dependence"] = {key: _layout_dependence(legacy_rows, key) for key in ("as_is|CURRENT", "plus_one_run|N2_R2")}
    return {"fresh_stores": fresh, "legacy_stores": legacy}, controls


def real_data_exactness(responses_by_ticker) -> dict:
    """Whether any real-data decimal is not exactly representable as a float (where Revision 1 and 2 could differ)."""
    from investment_engine.point_in_time import market_data as md
    from investment_engine.point_in_time.period_identity import canonical_decimal, fact_value_token, FactValueRefusal
    counts = Counter()
    for ticker in sorted(H.s0b3.SAMPLE):
        for pair in md.DEBT_COMPONENT_METRIC_IDS:
            for facts in ((responses_by_ticker[ticker].get(pair) or {}).get("units", {}) or {}).values():
                for f in facts:
                    token = fact_value_token(f["val"])
                    if isinstance(token, FactValueRefusal):
                        continue
                    counts["facts"] += 1
                    exact = decimal.Decimal(canonical_decimal(token.text))
                    if decimal.Decimal(token.value) != exact:
                        counts["decimal_not_exactly_a_float"] += 1
                    if abs(exact) >= 2 ** 53:
                        counts["magnitude_at_or_above_2^53"] += 1
                    if exact != exact.to_integral_value():
                        counts["non_integer"] += 1
    return dict(sorted(counts.items()))


def main() -> None:
    from investment_engine.point_in_time import market_data as md
    part_h = json.loads((HERE / "implementation_comparison.json").read_text())
    master_hashes = {layout: _sha256((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in LAYOUTS}
    if master_hashes != part_h["master_export_sha256"]:
        raise SystemExit("K3: the master export differs from the one part H measured")
    _manifest, responses_by_ticker, accepted = H.s1._load_inputs(md.decode_sec_json)

    synthetic = {}
    k1_syn = k5_syn = True
    for name, case in cases().items():
        results = {
            "baseline (current production)": run_case(case, "CURRENT", "PRODUCTION"),
            "_reference transcription of production (K1)": run_case(case, "CURRENT", "CURRENT"),
            "_part J model (K5)": run_case(case, "N2_R1", "PART_J_N2"),
            "Revision 1 model (transcribed)": run_case(case, "N2_R1", "N2_R1"),
            "Revision 2 model (proposed)": run_case(case, "N2_R2", "N2_R2"),
        }
        mixed_policy = any(len(s) > 4 for s in case["steps"])
        if not mixed_policy:
            a, b = results["baseline (current production)"], results["_reference transcription of production (K1)"]
            if a["fingerprints"] != b["fingerprints"] or [s.get("skips") for s in a["steps"]] != [s.get("skips") for s in b["steps"]]:
                k1_syn = False
        a, b = results["_part J model (K5)"], results["Revision 1 model (transcribed)"]
        if not mixed_policy and (a["fingerprints"] != b["fingerprints"] or [s.get("skips") for s in a["steps"]] != [s.get("skips") for s in b["steps"]]):
            k5_syn = False
        for key in list(results):
            results[key].pop("fingerprints")
            if key.startswith("_"):
                results.pop(key)
        synthetic[name] = {"what": case["what"], **results}
    # Part J's cases J1-J12, re-run under the Revision 2 model (part J's own outputs stay as recorded).
    part_j_cases = {}
    for name, case in J.synthetic_cases().items():
        result = run_case(case, "N2_R2", "N2_R2")
        result.pop("fingerprints")
        part_j_cases[name] = {"what": case["what"], "Revision 2 model (proposed)": result}
    real, controls = real_data(responses_by_ticker, accepted)
    controls["K1_CURRENT_equals_production"] = controls["K1_CURRENT_equals_production"] and k1_syn
    controls["K5_N2_R1_equals_part_J"] = controls["K5_N2_R1_equals_part_J"] and k5_syn
    controls["K3_inputs_hash_verified"] = True
    if not all(controls.values()):
        raise SystemExit(f"a control failed: {controls}")
    out = {
        "label": "S0 data-blocker investigation, part K (APPENDED): N2 Revision 2. The N2 behaviour is an UNIMPLEMENTED, "
                 "UNAPPROVED REFERENCE MODEL; the baseline is current production (master 0338f5c). Read-only.",
        "script_sha256": _sha256(Path(__file__).read_bytes()),
        "inputs_sha256": {"master_export": master_hashes,
                          **{n: _sha256((HERE / n).read_bytes()) for n in (
                              "n2_component_variants.py", "n2_component_variants.json", "implementation_comparison.json",
                              "repair_comparison.json", "implementation_comparison.py", "contract_simulation.py")}},
        "controls": controls,
        "real_data_exactness": real_data_exactness(responses_by_ticker),
        "synthetic_cases": synthetic,
        "part_J_cases_under_revision_2": part_j_cases,
        "real_data": real,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"controls": controls, "exactness": out["real_data_exactness"]}, indent=1))


if __name__ == "__main__":
    main()
