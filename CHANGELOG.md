# Changelog

All notable changes to the OFP specification are documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
OFP uses [Semantic Versioning](https://semver.org/):
- **Major:** breaking changes to event contract, core schemas, or protocol invariants
- **Minor:** new events, new optional fields, new adapter interfaces
- **Patch:** clarifications, wording fixes, conformance case additions

---

## [Unreleased] — Design Phase

### Added
- `docs/problem-statement.md` — three-level problem definition (P1/P2/P3)
- `docs/philosophy.md` — core beliefs and design principles
- `docs/outcome-hypothesis.md` — hypothesis generation, scoring, and confirmation
- `docs/goal-lock.md` — dual conditions, confidence formula, post-lock flow
- `docs/user-outcome-model.md` — UOM as ecosystem adapter; OLR as seed data
- `docs/boundary-conditions.md` — edge cases and system responses
- `docs/state-machine.md` — complete state diagram with events, guards, variables
- `docs/schemas.md` — all data structures for compliant implementations
- `docs/mvp-scope.md` — explicit in/out scope with success criteria
- `docs/review-checklist.md` — 66-point compliance checklist
- `docs/architecture-overview.md` — stack position, four integration boundaries, Memory Adapter Layer
- `docs/events.md` — canonical event contract (all event types, payloads, ordering rules)
- `docs/integration-guide.md` — main loop pseudocode, execution gate, common mistakes
- `docs/conformance.md` — P1/P2 test cases, non-compliant patterns, compliance criteria
- `docs/adapters.md` — Memory Adapter and UOM Adapter specification
- `docs/quickstart.md` — 5-minute overview and 15-minute integration guide
- `examples/transcripts/01-successful-goal-lock.md`
- `examples/transcripts/02-repeated-rejection-to-exploration.md`
- `examples/transcripts/03-yes-but-composite-confirmation.md`

### Key Design Decisions (recorded for history)
- UOM classified as **ecosystem adapter**, not OFP Core — OFP Core defines only the `read_uom_signals` interface
- Memory Adapter Layer extracted from Core — OFP emits OLR as an event; storage is the adapter's responsibility
- `execution_authorized` is the sole execution permission signal — `goal_lock_confirmed` is not
- Composite Confirmation Summary introduced as a named mechanism for yes-but depth overflow — does not bypass Goal Lock
- OutcomeLearningRecord replaces UOMSeedEntry — adds `hypothesis_path` as the primary learning signal
- Final Confidence formula: 0.4 × LLM + 0.6 × Protocol — Protocol weighted higher for explainability
- Default Goal Lock threshold: 0.75; configurable per use case (0.60 / 0.75 / 0.90)

---

## Future Versioning

When the protocol reaches v1.0.0:
- This changelog will be split by version
- RFC references will be linked per change
- Breaking changes will include a migration guide
