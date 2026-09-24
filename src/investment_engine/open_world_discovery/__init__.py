"""Open-World Discovery V1 capture slice, per
docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md.

Discovery & Attention domain (docs/ENGINE_SPEC.md §82.1), alongside --
not merged with -- `change_discovery`. Answers Discovery's own question
("what may deserve investigation?") for states that do not map to any
existing monitored metric/company-state, which `change_discovery`
structurally cannot represent (its `metric_id`/`change_family` are
required fields).

    OpenWorldDiscoveryLead                        -- one permanent,
                                                      immutable discovery
                                                      observation: an
                                                      evidence-grounded
                                                      claim that an
                                                      unmodeled state was
                                                      observed
    OpenWorldDiscoveryLeadRepository /
    InMemoryOpenWorldDiscoveryLeadRepository       -- add(lead)/get(id)
                                                      only; enforces
                                                      evidence-reference
                                                      existence, PIT
                                                      ordering, and
                                                      exact-source replay
                                                      idempotency
    extract_state_inception_leads /
    StateInceptionSemanticFn /
    StateInceptionExtractionInputs                 -- the one narrow V1
                                                      producer: an
                                                      LLM-assisted
                                                      extraction pass over
                                                      one already-ingested
                                                      SourceDocument

Deliberately NOT implemented, and why (see each module's own docstring
for full detail): any validation/promotion/rejection lifecycle on the
lead itself (a confirmed, separate design gap --
docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md §7 -- a future, separate
assessment record will consume a lead once promotion methodology is
defined); any Attention/Causal-Analysis/Thesis-Watch/portfolio
integration; any discovery-type discriminator (every V1 lead is
definitionally STATE_INCEPTION; not stored, §6); any cross-source
same-state deduplication (§8, genuinely unresolved); any document
ingestion/crawling infrastructure (the producer consumes
already-ingested `SourceDocument`s only).
"""

from investment_engine.open_world_discovery.lead import (
    InMemoryOpenWorldDiscoveryLeadRepository,
    OpenWorldDiscoveryLead,
    OpenWorldDiscoveryLeadRepository,
)
from investment_engine.open_world_discovery.state_inception import (
    StateInceptionExtractionInputs,
    StateInceptionSemanticFn,
    extract_state_inception_leads,
)

__all__ = [
    "InMemoryOpenWorldDiscoveryLeadRepository",
    "OpenWorldDiscoveryLead",
    "OpenWorldDiscoveryLeadRepository",
    "StateInceptionExtractionInputs",
    "StateInceptionSemanticFn",
    "extract_state_inception_leads",
]
