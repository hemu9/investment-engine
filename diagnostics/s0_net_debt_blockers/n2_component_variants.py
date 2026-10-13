"""S0 data-blocker investigation, part J: N2, preserving every distinct debt and cash component value across
ingestion runs (C09). Measured against the current producer and engine (master `0338f5c`). APPENDED: parts A-I
and their outputs are read only and never rewritten. Proposal: docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md.

    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/n2_component_variants.py

Read-only diagnostic. Nothing is persisted, and production modules are never edited.

**Everything labelled REFERENCE MODEL below is the UNIMPLEMENTED N2 proposal**:
- `ReferenceComponentProducer` in mode "N2";
- the `n2_consumer` overlay.
They exist only to measure the proposal; N2 is unapproved.

**Policies:**
- PRODUCTION: the baseline.
- CURRENT: the reference transcription of the baseline (control K1).
- N2: the proposal.
- N2_DIGEST (N2-ALT-2): input-digest NET_DEBT ids.
- N2_FILING_TIME (N2-ALT-3): every variant public at its filing's acceptance time.
- N2_UNIT_REQUIRED (N2-ALT-4): a consumer that requires a recorded unit on every input.

**Baseline.** The current production producer (`metric_observations_from_xbrl_facts`) and reverse DCF (C1, N1b,
COMPARISON_ONLY).

**Controls** (any failure stops the run):
- **K1.** In mode "CURRENT", the reference producer reproduces production exactly: every observation,
  document and chunk fingerprint and every component and NET_DEBT skip, on every real-data store and every
  synthetic case. The N2 measurements therefore differ from production only where the proposal does.
- **K2.** The N2 consumer overlay is the production C1 with added findings only. On a store holding no
  chunk-bound instant, it reproduces the production engine row for row.
- **K3.** The inputs are the hash-verified #24 DEVELOPMENT files (`stage1_comparison._load_inputs`) and part H's
  master export, whose hashes are checked against part H's record.
- **K4.** The legacy-store rows under the current engine equal part I's repaired rows.

**What is measured:**
- **real-data incidence** of the conditions N2 distinguishes: unit arrays, duplicates within one response,
  numeric spellings and non-finite tokens;
- **synthetic cases J1-J12** under the current code and the reference model, every step checked for
  immutability of earlier observations and stored evaluations;
- **the 13-issuer, 19-date sample in three layouts**, with fresh stores (built per policy) and legacy stores
  (rebuilt from master's export; read as they are, then after one more ingestion run) reported separately.
  Each reports stored claims, usable rows, statuses and refusal types, evidence (by id and by id-free
  descriptor) and layout dependence.

No VALIDATION or reserve evidence is read. C09's real-data occurrence cannot be measured on one fetched snapshot:
every layout replays the same responses, so a cross-run differing value never arises in it.
"""

from __future__ import annotations

import contextlib
import dataclasses
import datetime as dt
import hashlib
import importlib.util
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = HERE / "n2_component_variants.json"
BASE_MASTER = "0338f5c64bfcfb72ffd81a4baa42f08a0d7a8018"
LAYOUTS = ("SINGLE", "COMBINED_FIRST", "COMPONENTS_FIRST")
REINGEST_OFFSET = dt.timedelta(days=10)


def _part_h():
    name = "s0_net_debt_implementation_comparison"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HERE / "implementation_comparison.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# =============================================================================================================
# REFERENCE MODEL (UNIMPLEMENTED PROPOSAL): instant variant identity, provenance and verification (N2-2..N2-5)
# =============================================================================================================

INSTANT_FIELDS = ("taxonomy", "concept", "unit", "start", "end", "accn", "form", "filed", "fy", "fp", "val_token",
                  "val_token_origin")


def instant_canonical_text(*, taxonomy, concept, unit, end, accn, form, filed, fy, fp, token) -> str:
    """N2-4: stage 1's canonical fact text with `start` = null (an instant)."""
    from investment_engine.point_in_time.period_identity import canonical_fact_text
    return canonical_fact_text(taxonomy=taxonomy, concept=concept, unit=unit, start=None, end=end, accn=accn, form=form,
                               filed=filed, fy=fy, fp=fp, val_token=token.text, val_token_origin=token.origin)


def parse_instant_fact(text: str) -> Optional[dict]:
    """N2-4: exactly one canonical instant fact (stage 1's parser accepts durations only)."""
    try:
        parsed = json.loads(text)
    except ValueError:
        return None
    if not isinstance(parsed, dict) or set(parsed) != set(INSTANT_FIELDS) or parsed["start"] is not None:
        return None
    if any(type(parsed[k]) is not str for k in ("taxonomy", "concept", "unit", "end", "accn", "val_token", "val_token_origin")):
        return None
    return parsed


def instant_variant_key(*, taxonomy, concept, unit, end, accn, val_token_text) -> str:
    """N2-3: stage 1's `fact_variant_key` with start = null; the value is the canonical decimal."""
    from investment_engine.point_in_time.period_identity import fact_variant_key
    return fact_variant_key(taxonomy=taxonomy, concept=concept, unit=unit, start=None, end=end, accn=accn,
                            val_token=val_token_text)


@dataclasses.dataclass(frozen=True)
class VariantProvenance:
    unit: str
    decimal: str
    concept: tuple[str, str]
    accn: str


def verify_variant(observation, chunks) -> "VariantProvenance | str":
    """N2-5 verification of a chunk-bound instant, by recomputation only. No identifier is parsed for meaning:
    the observation id is compared with the id recomputed from the stored chunk."""
    from investment_engine.point_in_time import market_data as md
    from investment_engine.point_in_time.period_identity import canonical_decimal, fact_chunk_id, fact_observation_id  # noqa: F401
    if chunks is None:
        return "NO_CHUNK_REPOSITORY"
    chunk = chunks.get(observation.source_chunk_id)
    if chunk is None:
        return "CHUNK_MISSING"
    if chunk.content_hash != observation.source_content_hash or chunk.chunk_id != fact_chunk_id(chunk.raw_text.text):
        return "CHUNK_HASH_OR_ID_MISMATCH"
    if chunk.document_version_id != observation.source_id:
        return "CHUNK_OF_ANOTHER_DOCUMENT"
    fact = parse_instant_fact(chunk.raw_text.text)
    if fact is None:
        return "NOT_ONE_CANONICAL_INSTANT_FACT"
    if md.DEBT_COMPONENT_METRIC_IDS.get((fact["taxonomy"], fact["concept"])) != observation.metric_id:
        return "CONCEPT_NOT_THIS_COMPONENT"
    effective = observation.effective_at
    if not (isinstance(effective, dt.datetime) and effective.utcoffset() == dt.timedelta(0)
            and effective.time() == dt.time(0) and effective.date().isoformat() == fact["end"]):
        return "END_NOT_THE_OBSERVATION_DATE"
    if observation.source_id != f"SEC-XBRL-FILING-{fact['accn']}":
        return "NOT_THE_ACCESSIONS_FILING_DOCUMENT"
    try:
        decimal_text = canonical_decimal(fact["val_token"])
        value = float(fact["val_token"])
    except Exception:  # noqa: BLE001 -- any malformed token fails verification
        return "VALUE_TOKEN_NOT_FINITE"
    if not math.isfinite(value) or value != observation.reported_value:
        return "VALUE_NOT_THE_OBSERVATIONS"
    key = instant_variant_key(taxonomy=fact["taxonomy"], concept=fact["concept"], unit=fact["unit"], end=fact["end"],
                              accn=fact["accn"], val_token_text=decimal_text)
    if not (observation.observation_id.startswith("XBRL-") and observation.observation_id.endswith(f"-{observation.metric_id}-V-{key}")):
        return "VARIANT_ID_NOT_RECOMPUTED"
    return VariantProvenance(unit=fact["unit"], decimal=decimal_text, concept=(fact["taxonomy"], fact["concept"]),
                             accn=fact["accn"])


# =============================================================================================================
# The component producer: mode "CURRENT" reproduces production (control K1); mode "N2" is the REFERENCE MODEL.
# =============================================================================================================

class ReferenceComponentProducer:
    """The debt/cash instant block and the NET_DEBT block of `metric_observations_from_xbrl_facts`, run after
    production has ingested every other concept of the same run.
    - mode "CURRENT": a transcription of master's code, verified by K1 against production itself.
    - mode "N2" (REFERENCE MODEL, unimplemented): N2-2..N2-8 of the RFC.
    - net_debt_ids "PER_KEY": today's id, one per (accession, date).
    - net_debt_ids "INPUT_DIGEST": alternative N2-ALT-2, an id per input set.
    - availability "LATE_BOUND" (N2-10): a variant that first appears in a later retrieval than a stored, differing
      claim of the same component, filing and date is public no earlier than that retrieval.
    - availability "FILING": alternative N2-ALT-3, the filing's acceptance time for every variant."""

    def __init__(self, mode: str = "CURRENT", net_debt_ids: str = "PER_KEY", availability: str = "LATE_BOUND") -> None:
        assert mode in ("CURRENT", "N2") and net_debt_ids in ("PER_KEY", "INPUT_DIGEST")
        assert availability in ("LATE_BOUND", "FILING")
        assert mode == "N2" or (net_debt_ids == "PER_KEY" and availability == "LATE_BOUND")
        self.mode, self.net_debt_ids, self.availability = mode, net_debt_ids, availability

    def run(self, *, company_id, cik, concept_responses, filing_accepted_at, documents, metric_observations, chunks,
            methodology_version, ingested_at, recorded_at):
        from investment_engine.point_in_time import market_data as md
        from investment_engine.point_in_time.documents import RawDocumentContent, SourceChunk, SourceDocument
        from investment_engine.point_in_time.metrics import DerivationInfo, MetricObservation, MetricValueCategory
        from investment_engine.point_in_time.net_debt_components import (
            CASH_PRIORITY, COMPONENT_METRIC_IDS, R1_COMBINED_TOTAL, RepresentationOutcome, assess_component_values,
            is_finite_number,
        )
        from investment_engine.point_in_time.period_identity import (
            SEC_XBRL_FILING_SOURCE_TYPE, FactValueRefusal, canonical_decimal, fact_chunk_id, fact_observation_id,
            fact_value_token,
        )
        from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
        observations: list = []
        skipped: list[str] = []
        inconsistent_ids: set[str] = set()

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

        # ---- CURRENT: master's `_make_fact_observation` (transcribed) --------------------------------------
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

        # ---- N2 (REFERENCE MODEL): one observation per distinct (concept, unit, accession, date, decimal) --------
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
                text = instant_canonical_text(taxonomy=concept_pair[0], concept=concept_pair[1], unit=unit, end=end,
                                              accn=accn, form=fact.get("form"), filed=fact.get("filed"), fy=fact.get("fy"),
                                              fp=fact.get("fp"), token=token)
                key = instant_variant_key(taxonomy=concept_pair[0], concept=concept_pair[1], unit=unit, end=end, accn=accn,
                                          val_token_text=canonical_decimal(token.text))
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
                return None, existing  # replay: never a second write
            doc_id = f"SEC-XBRL-FILING-{accn}"
            stored_document = documents.get_version(doc_id)
            document = stored_document if stored_document is not None else filing_document(accn, accepted_at)
            public_at = document.publicly_available_at
            if self.availability == "LATE_BOUND":
                # N2-10: claims of this component, filing and date recorded by EARLIER runs. If any exists and none
                # states this value (in this unit, when the unit is recorded), the value was not in that earlier
                # retrieval, so its public availability is bounded only by this retrieval: the latest plausible bound.
                earlier = [o for o in metric_observations.operational_replay_as_of_at_period(
                               metric_id, company_id, recorded_at, effective_at=md._period_effective_at(end))
                           if o.source_id == doc_id and o.recorded_at < recorded_at]
                decimal_text = canonical_decimal(token.text)

                def states_this_value(o):
                    if o.source_chunk_id is None:
                        return o.reported_value == token.value
                    verified = verify_variant(o, chunks)
                    return not isinstance(verified, str) and (verified.unit, verified.decimal) == (unit, decimal_text)
                if earlier and not any(states_this_value(o) for o in earlier):
                    public_at = max(public_at, ingested_at)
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
                except Exception as exc:  # noqa: BLE001 -- written only if every check passes
                    skipped.append(f"{label} not written -- {exc}")
                    return None, None
            if stored_document is None:
                documents.add(document)
            if stored_chunk is None:
                chunks.add(chunk)
            metric_observations.add(observation)
            return observation, observation

        # ---- current evidence by (accession, date) ----------------------------------------------------------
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

                def order(item):  # N2-5: within one response, facts are taken in canonical-text order
                    unit, f = item
                    token = fact_value_token(f.get("val")) if f.get("val") is not None else None
                    try:
                        return (0, instant_canonical_text(taxonomy=concept_pair[0], concept=concept_pair[1], unit=unit,
                                                          end=f.get("end"), accn=f.get("accn"), form=f.get("form"),
                                                          filed=f.get("filed"), fy=f.get("fy"), fp=f.get("fp"), token=token))
                    except Exception:  # noqa: BLE001 -- unencodable facts keep response order, after the rest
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
            if self.mode == "N2" and obs.source_chunk_id is not None:  # N2-7: chunk-bound evidence must verify
                verified = verify_variant(obs, chunks)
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
            multiple = sorted(m for m, observed in evidence.items() if len({o.reported_value for o in observed.values()}) > 1)
            if self.mode == "N2":  # N2-7: decimals and recorded units, never floats alone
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
            assessment = assess_component_values({m: o.reported_value for m, o in chosen.items()})
            totals = dict(assessment.complete)
            checks = list(assessment.cross_checks)
            if assessment.outcome in (RepresentationOutcome.NO_DEBT_COMPONENT, RepresentationOutcome.NO_COMPLETE_REPRESENTATION):
                refuse(f"no complete debt representation (reported: {debt_reported}); a missing debt component is never "
                       "assumed to be zero")
                continue
            if assessment.outcome is RepresentationOutcome.COMBINED_TOTAL_WITHOUT_COMPONENT_REPRESENTATION:
                refuse(f"combined total uncorroborated: {R1_COMBINED_TOTAL} is the only complete representation "
                       f"(reported: {debt_reported}); a combined total is never the sole basis for net debt (N1′), so no "
                       "net debt is derived")
                continue
            if assessment.outcome is RepresentationOutcome.NO_UNRESTRICTED_CASH:
                refuse("no unrestricted cash concept reported")
                continue
            if assessment.outcome is RepresentationOutcome.REPRESENTATIONS_DISAGREE:
                refuse(f"conflicting debt representations {totals} / cross-checks {checks}; the relationship cannot be "
                       "established, so no net debt is derived")
                continue
            basis = assessment.basis
            cash_obs = chosen[assessment.cash_metric]
            debt_obs = [chosen[m] for m in assessment.basis_members]
            value = sum(o.reported_value for o in debt_obs) - cash_obs.reported_value
            input_ids = tuple(o.observation_id for o in (*debt_obs, cash_obs))
            if self.net_debt_ids == "INPUT_DIGEST":
                net_debt_id = f"XBRL-{cik}-NET_DEBT-V-" + _sha256(json.dumps(sorted(input_ids)).encode())
                prior = metric_observations.get(net_debt_id)
                if prior is not None:
                    continue  # the same input set: a replay by construction
            else:
                net_debt_id = per_key_id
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
            base_formula = (f"net_debt = {' + '.join(m.lower() for m in assessment.basis_members)} - "
                            f"{assessment.cash_metric.lower()} [{basis}]")
            agreeing = [name for name, _t in assessment.complete if name not in (basis, R1_COMBINED_TOTAL)]
            formula = (base_formula + (f"; agrees with {', '.join(agreeing)}" if agreeing else "")
                       + (f"; same-filing consistency check passed: {R1_COMBINED_TOTAL} agrees (not corroboration)"
                          if R1_COMBINED_TOTAL in totals else "")
                       + (f"; cross-check passed: {'; '.join(c for c, _ in checks)}" if checks else ""))
            net_debt = MetricObservation(
                observation_id=net_debt_id, metric_id="NET_DEBT", company_id=company_id,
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
        return observations, skipped


# =============================================================================================================
# REFERENCE MODEL (UNIMPLEMENTED PROPOSAL): the N2 consumer additions to C1 (N2-9), as an overlay
# =============================================================================================================

@contextlib.contextmanager
def n2_consumer(chunks, *, unit_required: bool = False):
    """Production C1 with N2-9's added findings. The production functions run first and unchanged. The overlay
    only adds findings to a candidate production already validated, and only removes chunk-bound evidence that
    fails verification. `unit_required` is alternative N2-ALT-4: every input must carry a verified unit."""
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.net_debt_components import COMPONENT_METRIC_IDS
    original_c1, original_eligible = rd._c1_finding, rd._NetDebtView.eligible
    cache: dict = {}

    def provenance(observation):
        if observation.observation_id not in cache:
            cache[observation.observation_id] = verify_variant(observation, chunks)
        return cache[observation.observation_id]

    def eligible(self, observation):
        if not original_eligible(self, observation):
            return False
        return observation.source_chunk_id is None or not isinstance(provenance(observation), str)

    def c1(candidate, inputs, view):
        if any(i is not None and i.source_chunk_id is not None and isinstance(provenance(i), str) for i in inputs):
            return "UNVERIFIED_VARIANT_PROVENANCE", None, None, None
        result = original_c1(candidate, inputs, view)
        if result[0] is not None:
            return result
        if unit_required and any(i.source_chunk_id is None for i in inputs):
            return "INPUT_UNIT_UNRECORDED", None, None, None
        filing = inputs[0].source_id
        recorded = {}
        for metric_id in COMPONENT_METRIC_IDS:
            recorded[metric_id] = {(p.unit, p.decimal) for o in view.visible(metric_id)
                                   if o.source_chunk_id is not None and view.eligible(o) and o.source_id == filing
                                   for p in [provenance(o)]}
        if any(len({u for u, _d in pairs}) > 1 for pairs in recorded.values()):
            return "COMPONENT_UNITS_DIFFER", None, None, None
        if any(len(pairs) > 1 for pairs in recorded.values()):
            return "INCONSISTENT_COMPONENT_VISIBLE", None, None, None
        if len({u for pairs in recorded.values() for u, _d in pairs}) > 1:
            return "MIXED_UNITS", None, None, None
        return result

    rd._c1_finding, rd._NetDebtView.eligible = c1, eligible
    try:
        yield
    finally:
        rd._c1_finding, rd._NetDebtView.eligible = original_c1, original_eligible


# =============================================================================================================
# Store construction
# =============================================================================================================

def _new_store():
    from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
    from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository
    from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository
    docs = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(docs)
    metrics = InMemoryMetricObservationRepository(docs, chunks)
    identities = InMemoryReportedPeriodIdentityRepository(documents=docs, chunks=chunks, metric_observations=metrics)
    return docs, chunks, metrics, identities


def ingest(store, *, policy, company_id, cik, responses, accepted, recorded_at, run_id, split_components=None):
    """One ingestion run. policy "PRODUCTION": production alone (the baseline). Otherwise production for every
    non-component concept, then the reference component producer in the given mode."""
    from investment_engine.point_in_time import market_data as md
    docs, chunks, metrics, identities = store
    common = dict(company_id=company_id, cik=cik, filing_accepted_at=accepted, documents=docs, metric_observations=metrics,
                  methodology_version="methodology_v2.4", ingested_at=recorded_at, recorded_at=recorded_at)
    if policy == "PRODUCTION":
        result = md.metric_observations_from_xbrl_facts(concept_responses=responses, run_id=run_id, chunks=chunks,
                                                        period_identities=identities, **common)
        return list(result.observations), [s for s in result.skipped if _component_skip(s)]
    non_component = {p: r for p, r in responses.items() if p not in md.DEBT_COMPONENT_METRIC_IDS}
    md.metric_observations_from_xbrl_facts(concept_responses=non_component, run_id=run_id, chunks=chunks,
                                           period_identities=identities, **common)
    mode, ids, availability = {"CURRENT": ("CURRENT", "PER_KEY", "LATE_BOUND"), "N2": ("N2", "PER_KEY", "LATE_BOUND"),
                               "N2_DIGEST": ("N2", "INPUT_DIGEST", "LATE_BOUND"),
                               "N2_FILING_TIME": ("N2", "PER_KEY", "FILING")}[policy]
    component = {p: r for p, r in responses.items() if p in md.DEBT_COMPONENT_METRIC_IDS}
    written, skipped = ReferenceComponentProducer(mode, ids, availability).run(concept_responses=component, chunks=chunks,
                                                                               **common)
    return written, skipped


def _component_skip(message: str) -> bool:
    from investment_engine.point_in_time.net_debt_components import COMPONENT_METRIC_IDS
    return message.startswith("NET_DEBT") or any(message.startswith(f"{m}:") for m in COMPONENT_METRIC_IDS)


def fingerprints(store) -> dict:
    H = _part_h()
    docs, chunks, metrics, _identities = store
    return {
        "observations": sorted(H._fingerprint(H._observation_record(o)) for o in metrics._by_id.values()),
        "documents": sorted(json.dumps([d.document_version_id, d.source_id, d.source_type, d.content_hash,
                                        d.publicly_available_at.isoformat(), d.recorded_at.isoformat()])
                            for d in docs._by_version.values()),
        "chunks": sorted(json.dumps([c.chunk_id, c.document_version_id, c.content_hash, c.recorded_at.isoformat()])
                         for c in chunks._chunks.values()),
    }


def stored_claims(store) -> dict:
    """Stored component and NET_DEBT claims, classified from fields only (never from identifiers)."""
    from investment_engine.point_in_time.net_debt_components import COMPONENT_METRIC_IDS
    docs, chunks, metrics, _identities = store
    components = [o for o in metrics._by_id.values() if o.metric_id in COMPONENT_METRIC_IDS]
    late = sum(1 for o in components if o.source_id is not None and docs.get_version(o.source_id) is not None
               and o.publicly_available_at != docs.get_version(o.source_id).publicly_available_at)
    groups = defaultdict(list)
    for o in components:
        groups[(o.metric_id, o.source_id, o.effective_at)].append(o)
    return {
        "component_observations": len(components),
        "chunk_bound_component_observations": sum(1 for o in components if o.source_chunk_id is not None),
        "unit_unrecorded_component_observations": sum(1 for o in components if o.source_chunk_id is None),
        "component_groups_(metric,filing,date)": len(groups),
        "groups_with_more_than_one_distinct_value": sum(1 for g in groups.values() if len({o.reported_value for o in g}) > 1),
        "groups_with_repeated_equal_value_claims": sum(1 for g in groups.values()
                                                       if len(g) > 1 and len({o.reported_value for o in g}) == 1),
        "net_debt_observations": sum(1 for o in metrics._by_id.values() if o.metric_id == "NET_DEBT"),
        "component_observations_public_later_than_their_filing": late,
        "chunks": len(chunks._chunks),
    }


def descriptor(store, observation_id) -> str:
    """An id-free description of one evidence item: metric, filing, date and value (prices and others by id)."""
    _docs, _chunks, metrics, _identities = store
    o = metrics.get(observation_id)
    if o is None:
        return f"OTHER:{observation_id}"
    return f"{o.metric_id}|{o.source_id}|{o.effective_at.date().isoformat()}|{o.reported_value!r}|{o.category.value}"


# =============================================================================================================
# Synthetic cases J1-J12 (SYNTHETIC fixtures; not market evidence)
# =============================================================================================================

SYN_COMPANY, SYN_CIK, SYN_ACCN, SYN_END = "SYNCO", 9999, "0009999-26-000001", "2025-12-31"
SYN_E = dt.datetime(2025, 12, 31, tzinfo=dt.timezone.utc)
SYN_OTHER_ACCN = "0009999-26-000002"
SYN_ACCEPTED = {SYN_ACCN: dt.datetime(2026, 2, 20, 21, tzinfo=dt.timezone.utc),
                SYN_OTHER_ACCN: dt.datetime(2026, 5, 1, 21, tzinfo=dt.timezone.utc)}
T = lambda *a: dt.datetime(*a, tzinfo=dt.timezone.utc)  # noqa: E731


def _tok(text: str):
    from investment_engine.point_in_time.period_identity import JsonNumberToken
    return JsonNumberToken(text)


def _responses(spec: dict, accn: str = SYN_ACCN) -> dict:
    """spec: concept -> list of (unit, value text). Values are JSON number tokens, exactly as the SEC decoder
    produces them; a value that is not a JSON number is passed through as given."""
    out = {}
    for concept, facts in spec.items():
        units = defaultdict(list)
        for unit, value in facts:
            val = _tok(value) if isinstance(value, str) and value[:1] in "-0123456789" else value
            units[unit].append({"end": SYN_END, "val": val, "accn": accn, "form": "10-K", "filed": "2026-02-20",
                                "fy": 2025, "fp": "FY"})
        out[("us-gaap", concept)] = {"units": dict(units)}
    return out


R2_BASE = {"LongTermDebtNoncurrent": [("USD", "700")], "DebtCurrent": [("USD", "100")],
           "CashAndCashEquivalentsAtCarryingValue": [("USD", "200")]}


def _with(**changes) -> dict:
    spec = {k: list(v) for k, v in R2_BASE.items()}
    spec.update(changes)
    return spec


def _syn_store():
    from investment_engine.expectations import InMemoryExpectationsGapRepository, ReverseDCFEngine
    from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
    from investment_engine.point_in_time.documents import RawDocumentContent, SourceDocument
    from investment_engine.point_in_time.metrics import MetricObservation, MetricValueCategory
    from investment_engine.repricing.prices import InMemoryPriceObservationRepository
    store = _new_store()
    docs, chunks, metrics, identities = store
    raw = RawDocumentContent("synthetic manual fundamentals record")
    docs.add(SourceDocument(document_version_id="MANUAL-SYN", source_id="MANUAL-SYN", source_type="PRESS_RELEASE",
                            document_location="synthetic://n2", raw_content=raw, content_hash=raw.content_hash(),
                            publicly_available_at=T(2026, 2, 21), ingested_at=T(2026, 8, 1), recorded_at=T(2026, 8, 1)))
    for oid, metric, value in (("SYN-REV", "REVENUE", 1000.0), ("SYN-SHARES", "DILUTED_SHARES_OUTSTANDING", 100.0)):
        metrics.add(MetricObservation(observation_id=oid, metric_id=metric, company_id=SYN_COMPANY,
                                      category=MetricValueCategory.FACT, reported_value=value, effective_at=SYN_E,
                                      publicly_available_at=T(2026, 2, 21), ingested_at=T(2026, 8, 1),
                                      recorded_at=T(2026, 8, 1), source_id="MANUAL-SYN"))
    gaps = InMemoryExpectationsGapRepository()
    engine = ReverseDCFEngine(metric_observations=metrics, prices=InMemoryPriceObservationRepository(docs, chunks),
                              data_health=InMemoryDataHealthRunRepository(), expectations_gaps=gaps,
                              methodology_version="methodology_v2.4", run_id="J-SYN", documents=docs,
                              period_identities=identities)
    return store, engine, gaps


def _evaluate(engine, store, as_of, consumer: str) -> dict:
    H = _part_h()
    from investment_engine.expectations import reverse_dcf as rd
    docs, chunks, metrics, _i = store
    context = n2_consumer(chunks, unit_required=(consumer == "N2_UNIT_REQUIRED")) if consumer != "CURRENT" else contextlib.nullcontext()
    with context:
        gap = engine.evaluate(company_id=SYN_COMPANY, security_id="SYN-SEC", as_of=as_of, assumptions=H._assumptions())
        resolution = rd._resolve_net_debt(metrics, docs, "NET_DEBT", SYN_COMPANY, as_of, SYN_E)
    return {"as_of": as_of.isoformat(), "status": gap.gap_status.value,
            "net_debt": H._value(gap.assumptions.get("net_debt")),
            "net_debt_reason": resolution.reason.value if resolution.reason else None,
            "evidence": [descriptor(store, i) for i in sorted(gap.evidence)],
            "notes": gap.uncertainty.notes or "", "gap_id": gap.expectations_gap_id}


def _gap_fingerprint(gap) -> str:
    from investment_engine._immutable import to_plain
    return json.dumps({f.name: to_plain(getattr(gap, f.name)) for f in dataclasses.fields(gap)}, sort_keys=True,
                      default=repr)


def run_case(case: dict, policy: str, consumer: str) -> dict:
    """Runs the case's steps: ingestion runs and evaluations, interleaved. After every step, checks that every
    observation and every stored evaluation from earlier steps is unchanged."""
    store, engine, gaps = _syn_store()
    _d, _c, metrics, _i = store
    steps = []
    immutability_violations = []
    snapshot_obs: dict = {}
    snapshot_gaps: dict = {}
    for step in case["steps"]:
        if step[0] == "ingest":
            recorded_at, spec = step[1], step[2]
            accn = step[3] if len(step) > 3 else SYN_ACCN
            written, skipped = ingest(store, policy=policy, company_id=SYN_COMPANY, cik=SYN_CIK,
                                      responses=_responses(spec, accn), accepted=SYN_ACCEPTED, recorded_at=recorded_at,
                                      run_id=f"J-{recorded_at:%m%d}")
            steps.append({"ingest": recorded_at.isoformat(), "accession": accn,
                          "written": sorted(f"{o.metric_id}={o.reported_value!r}" for o in written),
                          "skips": skipped})
        elif step[0] == "evaluate":
            steps.append({"evaluate": _evaluate(engine, store, step[1], consumer)})
        elif step[0] == "operational_read":
            _kind, at = step
            steps.append({"operational_read": at.isoformat(), "DEBT_CURRENT_values": sorted(
                o.reported_value for o in metrics.operational_replay_as_of_at_period("DEBT_CURRENT", SYN_COMPANY, at, effective_at=SYN_E))})
        for oid, fingerprint in snapshot_obs.items():
            current = metrics.get(oid)
            if current is None or _part_h()._fingerprint(_part_h()._observation_record(current)) != fingerprint:
                immutability_violations.append(f"observation {oid} changed")
        for gid, fingerprint in snapshot_gaps.items():
            current = gaps.get(gid)
            if current is None or _gap_fingerprint(current) != fingerprint:
                immutability_violations.append(f"evaluation {gid} changed")
        snapshot_obs = {o.observation_id: _part_h()._fingerprint(_part_h()._observation_record(o)) for o in metrics._by_id.values()}
        snapshot_gaps = {g.expectations_gap_id: _gap_fingerprint(g) for g in gaps.for_security("SYN-SEC")}
    return {"steps": steps, "stored_claims": stored_claims(store), "immutability_violations": immutability_violations,
            "fingerprints": fingerprints(store)}


def synthetic_cases() -> dict:
    r1, r2, r3 = T(2026, 9, 1), T(2026, 10, 1), T(2026, 11, 1)
    before, between, after = T(2026, 9, 15), T(2026, 9, 20), T(2026, 10, 15)
    differing = _with(DebtCurrent=[("USD", "150")])
    return {
        "J1_C09_differing_value_after_net_debt_and_an_evaluation": {
            "what": "Run 1 stores R2 and NET_DEBT 600; an evaluation is stored; run 2's response reports DebtCurrent "
                    "150 for the same filing, date and unit; evaluations after run 2, including a re-evaluation at the "
                    "first evaluation's own as-of (RESEARCH_AS_OF).",
            "steps": [("ingest", r1, R2_BASE), ("evaluate", before), ("ingest", r2, differing), ("evaluate", after),
                      ("evaluate", before)]},
        "J2_C09_reversed_order": {
            "what": "J1 with the values arriving in the opposite order (150 first, 100 second).",
            "steps": [("ingest", r1, differing), ("evaluate", before), ("ingest", r2, R2_BASE), ("evaluate", after)]},
        "J3_two_values_within_one_response": {
            "what": "One response reports DebtCurrent 100 and 150 (same filing, date and unit); a later identical run.",
            "steps": [("ingest", r1, _with(DebtCurrent=[("USD", "100"), ("USD", "150")])), ("evaluate", before),
                      ("ingest", r2, _with(DebtCurrent=[("USD", "100"), ("USD", "150")])), ("evaluate", after)]},
        "J4_identical_replay": {
            "what": "The same response twice: no new claim may be written.",
            "steps": [("ingest", r1, R2_BASE), ("ingest", r2, R2_BASE), ("evaluate", after)]},
        "J5_equivalent_numeric_spellings": {
            "what": "DebtCurrent spelled 100, 100.0 and 1e2: one value, so one variant; the later spellings are recorded "
                    "as skips, never as new claims.",
            "steps": [("ingest", r1, _with(DebtCurrent=[("USD", "100"), ("USD", "100.0")])),
                      ("ingest", r2, _with(DebtCurrent=[("USD", "1e2")])), ("evaluate", after)]},
        "J6_equal_numbers_in_different_units": {
            "what": "DebtCurrent 100 USD and 100 EUR in one response. Equal numbers in different units are not "
                    "agreement; nothing is converted.",
            "steps": [("ingest", r1, _with(DebtCurrent=[("USD", "100"), ("EUR", "100")])), ("evaluate", after)]},
        "J7_mixed_units_across_components": {
            "what": "Debt in USD, cash only in EUR.",
            "steps": [("ingest", r1, _with(CashAndCashEquivalentsAtCarryingValue=[("EUR", "200")])), ("evaluate", after)]},
        "J8_research_and_operational_boundaries": {
            "what": "J1's store read at system times before and after run 2 (OPERATIONAL_REPLAY_AS_OF), and evaluated "
                    "before the filing was public (RESEARCH_AS_OF).",
            "steps": [("ingest", r1, R2_BASE), ("ingest", r2, differing), ("operational_read", between),
                      ("operational_read", after), ("evaluate", T(2026, 2, 1)), ("evaluate", T(2026, 3, 1)),
                      ("evaluate", between), ("evaluate", after)]},
        "J9_non_finite_token": {
            "what": "DebtCurrent read as the JSON constant Infinity.",
            "steps": [("ingest", r1, _with(DebtCurrent=[("USD", _nonfinite("Infinity"))])), ("evaluate", after)]},
        "J10_distinct_decimals_with_equal_floats": {
            "what": "DebtCurrent 9007199254740993 and 9007199254740992: different reported decimals, one float.",
            "steps": [("ingest", r1, _with(DebtCurrent=[("USD", "9007199254740992")])),
                      ("ingest", r2, _with(DebtCurrent=[("USD", "9007199254740993")])), ("evaluate", after)]},
        "J11_a_later_component_makes_an_existing_derivation_unusable_then_reverts": {
            "what": "J1, followed by a third run whose response again reports only 100: the 150 claim stays stored.",
            "steps": [("ingest", r1, R2_BASE), ("ingest", r2, differing), ("ingest", r3, R2_BASE),
                      ("evaluate", T(2026, 11, 15))]},
        "J12_same_value_other_filing_is_not_corroboration": {
            "what": "Two filings repeat DebtCurrent 100 for the same date: two claims of the same issuer, never counted "
                    "as corroboration (the derivation uses one filing's components only).",
            "steps": [("ingest", r1, R2_BASE), ("ingest", r2, R2_BASE, SYN_OTHER_ACCN), ("evaluate", after)]},
    }


def _nonfinite(name: str):
    from investment_engine.point_in_time.period_identity import JsonNonNumericConstant
    return JsonNonNumericConstant(name)


# =============================================================================================================
# Real data
# =============================================================================================================

def incidence(responses) -> dict:
    """Conditions N2 distinguishes, counted in the hash-verified DEVELOPMENT responses."""
    from investment_engine.point_in_time import market_data as md
    from investment_engine.point_in_time.period_identity import FactValueRefusal, canonical_decimal, fact_value_token
    H = _part_h()
    out = Counter()
    unit_sets = Counter()
    for ticker in sorted(H.s0b3.SAMPLE):
        for pair in md.DEBT_COMPONENT_METRIC_IDS:
            response = responses[ticker].get(pair)
            if not response:
                continue
            out["concept_responses"] += 1
            unit_sets[",".join(sorted(response.get("units", {})))] += 1
            groups = defaultdict(list)
            for unit, facts in response.get("units", {}).items():
                for f in facts:
                    out["facts"] += 1
                    if f.get("start") is not None:
                        out["duration_facts"] += 1
                        continue
                    token = fact_value_token(f["val"])
                    if isinstance(token, FactValueRefusal):
                        out[f"refused_{token.value}"] += 1
                        continue
                    if token.text != canonical_decimal(token.text):
                        out["non_canonical_spellings"] += 1
                    groups[(f["accn"], f["end"])].append((unit, canonical_decimal(token.text)))
            for members in groups.values():
                if len(members) > 1:
                    pairs = set(members)
                    out["duplicate_groups_(accn,end)"] += 1
                    if len({u for u, _ in pairs}) > 1:
                        out["duplicate_groups_in_different_units"] += 1
                    elif len(pairs) > 1:
                        out["duplicate_groups_with_different_values"] += 1
                    else:
                        out["duplicate_groups_identical"] += 1
    return {"counts": dict(sorted(out.items())), "unit_arrays": dict(unit_sets)}


def _runs(layout, R2):
    H = _part_h()
    all_pairs = list(H.s0b3.CONCEPTS)
    return {"SINGLE": [all_pairs],
            "COMBINED_FIRST": [[p for p in all_pairs if p not in R2.DEBT_PAIRS], sorted(R2.DEBT_PAIRS | R2.CASH_PAIRS)],
            "COMPONENTS_FIRST": [[p for p in all_pairs if p != R2.COMBINED_PAIR], sorted({R2.COMBINED_PAIR} | R2.CASH_PAIRS)]}[layout]


def evaluate_rows(store, ticker, consumer, label) -> list[dict]:
    H = _part_h()
    docs, chunks, metrics, _i = store
    context = n2_consumer(chunks, unit_required=(consumer == "N2_UNIT_REQUIRED")) if consumer != "CURRENT" else contextlib.nullcontext()
    with context:
        rows = H._engine_rows(ticker, *store, label)
        for row, as_of in zip(rows, H.s0b3.GRID):
            anchor = dt.datetime.fromisoformat(row["anchor"] + "T00:00:00+00:00") if row["anchor"] else None
            row["category"] = H._category(row["status"], row["notes"])
            row["net_debt_input"] = H._engine_net_debt(metrics, docs, ticker, as_of, anchor)
            row["evidence_descriptors"] = sorted(descriptor(store, i) for i in row["evidence"])
    return rows


def _summarize_rows(rows_by_issuer: dict) -> dict:
    flat = [(t, r) for t, rs in rows_by_issuer.items() for r in rs]
    return {"status_counts": dict(sorted(Counter(r["status"] for _t, r in flat).items())),
            "usable_set": sorted(f"{t} {r['as_of']}" for t, r in flat if r["status"] == "SOLVED"),
            "net_debt_conditions": dict(sorted(Counter(f"{t}:{r['net_debt_input']['condition']}" for t, r in flat).items()))}


def _compare_rows(base: dict, other: dict) -> dict:
    changes = Counter()
    examples = []
    for ticker, rows in base.items():
        for a, b in zip(rows, other[ticker]):
            fields = [f for f in ("status", "category", "net_debt") if a[f] != b[f]]
            if a["net_debt_input"]["condition"] != b["net_debt_input"]["condition"] or a["net_debt_input"]["value"] != b["net_debt_input"]["value"]:
                fields.append("net_debt_input")
            if a["evidence"] != b["evidence"]:
                fields.append("evidence_ids")
            if a["evidence_descriptors"] != b["evidence_descriptors"]:
                fields.append("evidence_descriptors")
            if a["notes"] != b["notes"]:
                fields.append("notes")
            for f in fields:
                changes[f] += 1
            if fields and len(examples) < 6 and set(fields) - {"evidence_ids", "notes"}:
                examples.append({"ticker": ticker, "as_of": a["as_of"], "fields": fields,
                                 "base": [a["status"], a["net_debt_input"]], "other": [b["status"], b["net_debt_input"]]})
    return {"rows_changed_by_field": dict(sorted(changes.items())), "examples_beyond_ids_and_notes": examples}


def real_data(responses, accepted, H, R2) -> dict:
    exports = {layout: json.loads((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in LAYOUTS}
    out = {"fresh_stores": {}, "legacy_stores": {}}
    controls = {"K1_reference_CURRENT_equals_production": True, "K2_overlay_without_variants_equals_engine": True,
                "K4_legacy_rows_equal_part_I": True}
    part_i = json.loads((HERE / "repair_comparison.json").read_text())
    fresh_rows: dict = {}
    for layout in LAYOUTS:
        runs = _runs(layout, R2)
        per_policy_rows = {}
        per_policy_claims = {}
        for policy, consumer in (("PRODUCTION", "CURRENT"), ("CURRENT", "CURRENT"), ("N2", "N2"), ("N2_DIGEST", "N2"),
                                 ("N2", "N2_UNIT_REQUIRED")):
            key = policy if consumer in ("CURRENT", "N2") else f"{policy}+{consumer}"
            rows, claims = {}, Counter()
            skips_by_ticker = {}
            prints = {}
            for ticker, cik in sorted(H.s0b3.SAMPLE.items()):
                store = _new_store()
                skips = []
                for n, pairs in enumerate(runs):
                    _w, s = ingest(store, policy=policy, company_id=ticker, cik=cik,
                                   responses={p: responses[ticker].get(p) for p in pairs}, accepted=accepted[ticker],
                                   recorded_at=H.s1.RECORDED + dt.timedelta(days=n), run_id=f"S0-ND-{layout}-{n}")
                    skips.append(s)
                rows[ticker] = evaluate_rows(store, ticker, consumer, f"J-{key}-{layout}")
                for k, v in stored_claims(store).items():
                    claims[k] += v
                skips_by_ticker[ticker] = skips
                prints[ticker] = fingerprints(store)
            per_policy_rows[key] = rows
            per_policy_claims[key] = dict(claims)
            if policy == "PRODUCTION":
                production_prints, production_skips = prints, skips_by_ticker
            if policy == "CURRENT":
                if prints != production_prints or skips_by_ticker != production_skips:
                    controls["K1_reference_CURRENT_equals_production"] = False
        fresh_rows[layout] = per_policy_rows
        out["fresh_stores"][layout] = {
            "stored_claims": per_policy_claims,
            "summary": {k: _summarize_rows(v) for k, v in per_policy_rows.items()},
            "changes_vs_production": {k: _compare_rows(per_policy_rows["PRODUCTION"], v)
                                      for k, v in per_policy_rows.items() if k != "PRODUCTION"},
        }
    out["fresh_stores"]["layout_dependence"] = _layout_dependence(fresh_rows)

    legacy_rows: dict = {}
    for layout in LAYOUTS:
        per = {}
        claims = {}
        for scenario, consumer, reingest in (("legacy_as_is", "CURRENT", None), ("legacy_as_is", "N2", None),
                                             ("legacy_as_is", "N2_UNIT_REQUIRED", None),
                                             ("legacy_plus_one_run", "CURRENT", "PRODUCTION"),
                                             ("legacy_plus_one_run", "N2", "N2")):
            key = f"{scenario}|{consumer}"
            rows, claim_totals = {}, Counter()
            for ticker, cik in sorted(H.s0b3.SAMPLE.items()):
                store = H._legacy_store(ticker, cik, responses, accepted, exports[layout]["issuers"][ticker])
                if reingest is not None:
                    ingest(store, policy=reingest, company_id=ticker, cik=cik,
                           responses={p: responses[ticker].get(p) for p in H.s0b3.CONCEPTS}, accepted=accepted[ticker],
                           recorded_at=H.s1.RECORDED + REINGEST_OFFSET, run_id=f"J-REINGEST-{layout}")
                rows[ticker] = evaluate_rows(store, ticker, consumer, f"J-{key}-{layout}")
                for k, v in stored_claims(store).items():
                    claim_totals[k] += v
            per[key] = rows
            claims[key] = dict(claim_totals)
        legacy_rows[layout] = per
        part_i_counts = part_i["repaired_summary"]["status_counts"][f"{layout}|legacy"]
        if _summarize_rows(per["legacy_as_is|CURRENT"])["status_counts"] != part_i_counts:
            controls["K4_legacy_rows_equal_part_I"] = False
        if _compare_rows(per["legacy_as_is|CURRENT"], per["legacy_as_is|N2"])["rows_changed_by_field"]:
            controls["K2_overlay_without_variants_equals_engine"] = False
        out["legacy_stores"][layout] = {
            "stored_claims": claims,
            "summary": {k: _summarize_rows(v) for k, v in per.items()},
            "changes": {
                "as_is: N2 consumer vs current engine": _compare_rows(per["legacy_as_is|CURRENT"], per["legacy_as_is|N2"]),
                "as_is: N2 consumer requiring units (N2-ALT-4) vs current engine": _compare_rows(
                    per["legacy_as_is|CURRENT"], per["legacy_as_is|N2_UNIT_REQUIRED"]),
                "plus one run: current producer and engine vs as is": _compare_rows(
                    per["legacy_as_is|CURRENT"], per["legacy_plus_one_run|CURRENT"]),
                "plus one run: N2 vs current producer and engine": _compare_rows(
                    per["legacy_plus_one_run|CURRENT"], per["legacy_plus_one_run|N2"]),
            },
        }
    out["legacy_stores"]["layout_dependence"] = _layout_dependence(legacy_rows)
    return out, controls


def _layout_dependence(rows_by_layout: dict) -> dict:
    result = {}
    policies = rows_by_layout[LAYOUTS[0]].keys()
    for policy in policies:
        def signature(layout):
            return {(t, r["as_of"]): (r["status"], r["net_debt_input"]["condition"])
                    for t, rs in rows_by_layout[layout][policy].items() for r in rs}
        reference = signature("SINGLE")
        entry = {}
        for layout in LAYOUTS[1:]:
            current = signature(layout)
            entry[layout] = {
                "rows_with_different_status": sum(1 for k in reference if reference[k][0] != current[k][0]),
                "rows_with_different_net_debt_condition": sum(1 for k in reference if reference[k][1] != current[k][1]),
                "usable_set_identical": ({k for k, v in reference.items() if v[0] == "SOLVED"}
                                         == {k for k, v in current.items() if v[0] == "SOLVED"}),
                "issuers_differing": dict(Counter(k[0] for k in reference if reference[k] != current[k])),
            }
        result[policy] = entry
    return result


# =============================================================================================================

def main() -> None:
    from investment_engine.point_in_time import market_data as md
    H = _part_h()
    R2 = H._local("contract_simulation")
    part_h = json.loads((HERE / "implementation_comparison.json").read_text())
    master_hashes = {layout: _sha256((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in LAYOUTS}
    if master_hashes != part_h["master_export_sha256"]:
        raise SystemExit("K3: the master export differs from the one part H measured")
    _manifest, responses, accepted = H.s1._load_inputs(md.decode_sec_json)  # K3: every raw file hash-verified

    cases = synthetic_cases()
    synthetic = {}
    k1_synthetic = True
    for name, case in cases.items():
        results = {}
        for policy, consumer in (("PRODUCTION", "CURRENT"), ("CURRENT", "CURRENT"), ("N2", "N2"), ("N2_DIGEST", "N2"),
                                 ("N2_FILING_TIME", "N2")):
            results[f"{policy}|{consumer}"] = run_case(case, policy, consumer)
        if (results["CURRENT|CURRENT"]["fingerprints"] != results["PRODUCTION|CURRENT"]["fingerprints"]
                or [s.get("skips") for s in results["CURRENT|CURRENT"]["steps"]]
                != [s.get("skips") for s in results["PRODUCTION|CURRENT"]["steps"]]):
            k1_synthetic = False
        for r in results.values():
            r.pop("fingerprints")
        synthetic[name] = {"what": case["what"], "baseline (current production)": results["PRODUCTION|CURRENT"],
                           "reference model N2": results["N2|N2"],
                           "reference model N2 with input-digest NET_DEBT ids (N2-ALT-2)": results["N2_DIGEST|N2"],
                           "reference model N2 with filing-time availability for every variant (N2-ALT-3)":
                               results["N2_FILING_TIME|N2"]}
    real, controls = real_data(responses, accepted, H, R2)
    controls["K1_reference_CURRENT_equals_production"] = controls["K1_reference_CURRENT_equals_production"] and k1_synthetic
    controls["K3_inputs_hash_verified"] = True
    if not all(controls.values()):
        raise SystemExit(f"a control failed: {controls}")
    out = {
        "label": "S0 data-blocker investigation, part J (APPENDED): N2 component value variants. The N2 behaviour is an "
                 "UNIMPLEMENTED REFERENCE MODEL; the baseline is current production (master 0338f5c). Read-only.",
        "base_master": BASE_MASTER,
        "script_sha256": _sha256(Path(__file__).read_bytes()),
        "inputs_sha256": {"master_export": master_hashes,
                          **{n: _sha256((HERE / n).read_bytes()) for n in (
                              "implementation_comparison.json", "repair_comparison.json", "implementation_comparison.py",
                              "contract_simulation.py")}},
        "controls": controls,
        "real_data_incidence": incidence(responses),
        "synthetic_cases": synthetic,
        "real_data": real,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"controls": controls, "incidence": out["real_data_incidence"]}, indent=1))


if __name__ == "__main__":
    main()
