# Adapter Specification

## Overview

Adapters are ecosystem extensions to OFP Core. They are **not part of the protocol** — they implement optional interfaces that OFP Core defines. An OFP implementation without any adapters is fully compliant. Adapters add capability; they do not change the protocol.

OFP Core defines two adapter interfaces:

| Adapter | Interface | Required? |
|---|---|---|
| Memory Adapter | `on_olr_emitted(record)` | No — OFP functions without it |
| UOM Adapter | `read_uom_signals(user_id)` | No — OFP generates hypotheses without it |

These are the only interfaces OFP Core will ever call on external adapters.

---

## Adapter vs. Core Boundary

The boundary is defined by one rule:

> **Adapters receive from OFP Core. They never instruct OFP Core.**

An adapter that attempts to modify session state, suppress an event, or alter a hypothesis is violating the boundary. Adapters are sinks and sources — they consume OLRs and optionally return UOM signals. They do not have any other influence on the protocol.

```
OFP Core
  │
  ├── emits olr_emitted ────────────────► Memory Adapter
  │                                            │
  └── calls read_uom_signals(user_id) ◄────── UOM Adapter
       (at hypothesis generation time)         (reads from Memory Adapter's store)
```

---

## Memory Adapter

### Purpose

Receives the `OutcomeLearningRecord` at session end and routes it to an external store. What that store is, how it's structured, and how it's queried are entirely the Memory Adapter's concern.

### Interface

```
interface MemoryAdapter {
  // Called by OFP Core at every session end (terminal events)
  on_olr_emitted(record: OutcomeLearningRecord): void
}
```

OFP Core calls `on_olr_emitted` once per ended session. If the call fails (network error, storage unavailable), OFP Core does not retry. The Memory Adapter is responsible for its own retry, queuing, and error handling.

### Failure Handling

```
// Memory Adapter must handle its own failures
class PostgresMemoryAdapter implements MemoryAdapter:

  on_olr_emitted(record):
    try:
      db.insert("outcome_learning_records", record)
    except DatabaseError as e:
      queue.push_for_retry(record, max_attempts=3)
      log_error(e)
    // Never raise to OFP Core — Core does not handle adapter failures
```

### What the Memory Adapter Must Not Do

- Modify the OLR before storing it
- Add fields to the OLR schema
- Call any OFP Core method in response to receiving an OLR
- Block the `on_olr_emitted` call for more than the implementation's defined timeout

### Reference Adapter Shapes

These are illustrative patterns, not implementations:

**PostgreSQL Adapter:**
```
on_olr_emitted(record):
  INSERT INTO olr_records (record_id, session_id, user_id, raw_input,
    hypothesis_path, locked_goal, goal_type, turns_to_lock,
    session_end_reason, final_confidence, created_at)
  VALUES (...)
```

**Obsidian Adapter:**
```
on_olr_emitted(record):
  note_title = "{date} — {goal_type} — {locked_goal[:50]}"
  note_content = format_as_markdown(record)
  write_to_vault(path="OFP/sessions/{note_title}.md", content=note_content)
```

**Vector DB Adapter:**
```
on_olr_emitted(record):
  // Embed the hypothesis path and locked goal for semantic retrieval
  embedding = embed(record.raw_input + " → " + record.locked_goal)
  vector_db.upsert(id=record.record_id, vector=embedding, metadata=record)
```

**MCP Memory Server Adapter:**
```
on_olr_emitted(record):
  mcp_client.call("memory/store", {
    key: record.record_id,
    value: record,
    tags: [record.user_id, record.goal_type, record.session_end_reason]
  })
```

---

## UOM Adapter

### Purpose

Reads historical OLRs from the Memory Adapter's store and computes signals that OFP Core uses at hypothesis generation time to improve first-hypothesis accuracy. The UOM Adapter is the bridge between stored OLRs and the hypothesis generation process.

### Interface

```
interface UOMAdapter {
  // Called by OFP Core before hypothesis generation, when a prior session exists for this user
  // Returns null if no data available, no adapter registered, or user has opted out
  read_uom_signals(user_id: string): UOMSignals | null
}
```

`UOMSignals` is defined in `schemas.md`. OFP Core uses these signals as Layer 4 input to hypothesis generation (v2 only — in MVP, `read_uom_signals` is not called even if a UOM Adapter is registered).

### How the UOM Adapter Computes Signals

The UOM Adapter reads OLRs from the Memory Adapter's store and computes distributions:

```
// Pseudocode — not an implementation
function read_uom_signals(user_id):
  records = memory_store.get_olrs_for_user(user_id, limit=50, order="recency")

  if records.length == 0:
    return null

  // Compute prior distribution from hypothesis_path
  hypothesis_outcomes = {}
  for record in records:
    for step in record.hypothesis_path:
      key = semantic_category(step.hypothesis_text)
      if step.response == "YES" or step.response == "YES_BUT":
        hypothesis_outcomes[key] = hypothesis_outcomes.get(key, 0) + 1

  // Compute common qualifiers
  all_qualifiers = flatten([record.qualifiers for record in records])
  common_qualifiers = top_n(all_qualifiers, n=5)

  return UOMSignals {
    input_pattern_match:     compute_input_similarity(records),
    historical_goal_types:   extract_goal_types(records),
    avg_turns_to_lock:       mean([r.turns_to_lock for r in records if r.turns_to_lock]),
    common_qualifiers:       common_qualifiers,
    rejection_pattern_hints: extract_rejected_hypothesis_patterns(records),
    uom_confidence:          min(1.0, records.length / 20),  // grows with data
    uom_data_points:         records.length
  }
```

### UOM Adapter Constraints

- Must not modify OLRs in the Memory Adapter's store
- Must return null rather than partial data when data is insufficient
- Must respect user opt-out: if the user has opted out of UOM, return null
- Must apply recency weighting — older sessions carry less weight
- Must not use one user's data to compute signals for another user

### Privacy Requirements

UOM Adapters that process personal data must:

1. Honor user deletion requests by removing all OLRs for that user from the store
2. Honor user opt-out by not reading OLRs for opted-out users (return null)
3. Not share signals between users in any form
4. Apply data retention limits defined by the implementor's privacy policy
5. Encrypt PII in storage (at minimum: `raw_input`, `hypothesis_path.hypothesis_text`)

---

## Adapter Registration

Adapters are registered with OFP Core at initialization:

```
ofp = OFPCore(
  threshold=0.75,
  memory_adapter=PostgresMemoryAdapter(connection_string),  // optional
  uom_adapter=MyUOMAdapter(memory_store)                    // optional
)
```

If no adapters are registered:
- `on_olr_emitted` is not called — OLRs are silently dropped
- `read_uom_signals` is not called — hypotheses are generated without historical context
- The protocol continues to function normally

---

## Adapter Failure Isolation

Adapters must never affect protocol execution. Implement this at the OFP Core level:

```
// OFP Core adapter call — wrapped to isolate failures
function call_memory_adapter(record):
  try:
    memory_adapter.on_olr_emitted(record)
  except Exception as e:
    emit_event("protocol_violation", {
      violation_type: "ADAPTER_FAILURE",
      description: str(e)
    })
    // Continue — do not propagate adapter failure to session

function call_uom_adapter(user_id):
  try:
    return uom_adapter.read_uom_signals(user_id)
  except Exception as e:
    log_error(e)
    return null   // Fallback: generate hypothesis without UOM signals
```

An adapter that throws must not cause the session to fail, hypothesis generation to halt, or any protocol event to be skipped.

---

## What Does Not Belong in Adapters

| Belongs in Adapter | Does NOT belong in Adapter |
|---|---|
| Routing OLRs to storage | Modifying OLR content |
| Reading OLRs to compute UOM signals | Injecting data into OFP Core state |
| Storage error handling and retry | Altering the hypothesis or confidence score |
| Privacy and retention enforcement | Sending events on behalf of OFP Core |
| User opt-out enforcement | Calling session methods directly |

---

## Ecosystem Adapter Roadmap (Informational)

The following adapters are candidates for the OFP ecosystem. They are not part of Core and are not committed:

| Adapter | Description | Priority |
|---|---|---|
| `ofp-adapter-postgres` | PostgreSQL Memory Adapter | High |
| `ofp-adapter-sqlite` | SQLite Memory Adapter (local/embedded) | High |
| `ofp-adapter-obsidian` | Obsidian vault Memory Adapter | Medium |
| `ofp-adapter-notion` | Notion database Memory Adapter | Medium |
| `ofp-adapter-chroma` | ChromaDB Vector Memory Adapter | Medium |
| `ofp-adapter-mcp` | MCP Memory Server Adapter | Medium |
| `ofp-uom-basic` | Basic UOM Adapter (frequency-based, no ML) | High |
| `ofp-uom-semantic` | Semantic UOM Adapter (embedding-based) | Low |

Community contributions of adapters are welcome. Adapters must conform to the interfaces defined in this document to be listed in the OFP ecosystem registry.
