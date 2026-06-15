# Contributing to OFP

OFP is an open protocol. Contributions to the specification, documentation, conformance cases, and ecosystem adapters are welcome.

---

## What You Can Contribute

| Type | Examples |
|---|---|
| Protocol clarifications | Ambiguous wording in state machine, schemas, or event contract |
| Conformance cases | New test scenarios that expose edge cases |
| Example transcripts | Real interaction flows that demonstrate protocol behavior |
| Adapter implementations | Memory Adapters, UOM Adapters for new backends |
| Translations | Non-English documentation |
| Bug reports | Inconsistencies between documents |

---

## What Requires an RFC

Changes to these documents require a formal RFC (Request for Comments) process before merging:

- `docs/state-machine.md` — any new state or transition
- `docs/events.md` — any new event type or change to payload schema
- `docs/schemas.md` — any breaking change to `Session`, `GoalLock`, `GoalPreview`, or `OutcomeLearningRecord`
- `docs/conformance.md` — new P1 test cases
- Core protocol invariants (execution gate, Goal Lock dual conditions, Goal Preview mandatory)

For RFC-required changes, open an issue with the label `rfc` before submitting a PR.

---

## How to Contribute

### Documentation fixes and clarifications

1. Fork the repository
2. Make your changes
3. Open a pull request with a clear description of what changed and why

### New conformance cases

Each conformance case must include:
- Scenario description
- Input transcript
- Expected event sequence
- Pass condition
- At least one fail example

See `docs/conformance.md` for the format.

### New example transcripts

Transcripts must:
- Show a complete session from input to terminal event
- Include the full event sequence
- Include the OLR output
- Include a "Notes" section explaining what makes this scenario notable

See `examples/transcripts/` for the format.

### Adapter contributions

Adapters belong in separate repositories under the naming convention `ofp-adapter-{name}`. To register your adapter in the OFP ecosystem, open a PR adding it to the table in `docs/adapters.md`.

Adapter repositories must:
- Implement the interface defined in `docs/adapters.md`
- Include conformance test results
- Include a `README.md` with installation and configuration instructions

---

## Protocol Governance

OFP uses a lightweight RFC process for protocol-level changes:

1. **Open an issue** labeled `rfc` describing the proposed change and motivation.
2. **Discussion period:** 14 days for community feedback.
3. **Resolution:** maintainers summarize feedback and decide to accept, revise, or reject.
4. **Implementation:** accepted RFCs are merged via PR and reflected in `CHANGELOG.md` with a version bump.

Minor clarifications and documentation improvements do not require the RFC process.

---

## Code of Conduct

All contributors are expected to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

---

## Questions

Open an issue with the label `question`. Response time target: 48 hours.
