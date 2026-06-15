"""
OFP Conformance Runner

Validates event sequences against the OFP protocol rules.
Supports two fixture modes:
  "exact"      — validates the full event sequence as-is
  "subsequence"— validates that these events appear in order (gaps allowed)

Usage:
    ofp conformance run spec/conformance/
    ofp conformance validate my-session-events.json
    python -m ofp.conformance run spec/conformance/
"""

from __future__ import annotations
import json
import pathlib
import sys
from typing import Sequence


# ── Protocol rules ─────────────────────────────────────────────────────────────

REQUIRED_FIRST_EVENT = "session_started"
REQUIRED_LAST_EVENT  = "olr_emitted"
EXECUTION_EVENT      = "execution_authorized"

# Pairs where A must appear before B in any compliant event log
MUST_PRECEDE_PAIRS = [
    ("goal_lock_confirmed",    "goal_preview_ready"),
    ("goal_preview_ready",     "goal_preview_confirmed"),
    ("goal_preview_confirmed", "execution_authorized"),
    ("confidence_evaluated",   "goal_lock_confirmed"),
]

# If A appears, B must also appear before it
REQUIRES_PRIOR_ANY = {
    "confirmation_received": ["hypothesis_ready", "composite_summary_ready"],
    "execution_authorized":  ["goal_preview_confirmed"],
    "goal_lock_confirmed":   ["confidence_evaluated"],
    "goal_preview_ready":    ["goal_lock_confirmed"],
    "goal_preview_confirmed":["goal_preview_ready"],
}

OLR_VALID_END_REASONS = {
    "EXECUTION_AUTHORIZED", "RESET", "EXPIRED", "ABANDONED"
}


# ── Result ─────────────────────────────────────────────────────────────────────

class ConformanceResult:
    def __init__(self, tc_id: str = ""):
        self.tc_id = tc_id
        self.violations: list[dict] = []
        self.passed: list[str] = []

    @property
    def ok(self) -> bool:
        return len(self.violations) == 0

    def fail(self, rule: str, detail: str):
        self.violations.append({"rule": rule, "detail": detail})

    def pass_(self, rule: str):
        self.passed.append(rule)


# ── Core validator ─────────────────────────────────────────────────────────────

def validate_event_log(events: list[dict], mode: str = "exact") -> ConformanceResult:
    """
    Validate a sequence of OFP events.

    mode="exact":      full sequence; checks first event, last event, ordering
    mode="subsequence":partial sequence; only checks that these events appear
                       in the given order within a valid log (relaxed first/last check)
    """
    result = ConformanceResult()
    types = [e.get("type", "") for e in events]

    if not types:
        result.fail("NON_EMPTY", "Event log must not be empty")
        return result

    # ── First / last event ─────────────────────────────────────────────────────
    if mode == "exact":
        if types[0] != REQUIRED_FIRST_EVENT:
            result.fail(
                "FIRST_EVENT",
                f"First event must be '{REQUIRED_FIRST_EVENT}', got '{types[0]}'"
            )
        else:
            result.pass_("FIRST_EVENT")

        if types[-1] != REQUIRED_LAST_EVENT:
            result.fail(
                "LAST_EVENT",
                f"Last event must be '{REQUIRED_LAST_EVENT}', got '{types[-1]}'"
            )
        else:
            result.pass_("LAST_EVENT")

    # ── Ordering: A must precede B (both modes — if both appear, order matters) ─
    for a, b in MUST_PRECEDE_PAIRS:
        if a in types and b in types:
            if types.index(a) >= types.index(b):
                result.fail(
                    f"ORDER_{a.upper()}_{b.upper()}",
                    f"'{a}' must appear before '{b}'"
                )
            else:
                result.pass_(f"ORDER_{a.upper()}_{b.upper()}")

    # ── Requires-prior rules (exact mode only — subsequence is a partial view) ──
    if mode == "exact":
        for i, ev in enumerate(events):
            etype = ev.get("type", "")
            if etype in REQUIRES_PRIOR_ANY:
                prior_types = set(e.get("type", "") for e in events[:i])
                required_any = REQUIRES_PRIOR_ANY[etype]
                if not any(r in prior_types for r in required_any):
                    result.fail(
                        f"REQUIRES_PRIOR_{etype.upper()}",
                        f"'{etype}' requires a prior event in {required_any}, none found before index {i}"
                    )
                else:
                    result.pass_(f"REQUIRES_PRIOR_{etype.upper()}")
                break  # only check the first occurrence

    # ── Execution gate ─────────────────────────────────────────────────────────
    if EXECUTION_EVENT in types:
        ea_idx = types.index(EXECUTION_EVENT)
        prior = set(types[:ea_idx])
        if "goal_preview_confirmed" not in prior:
            result.fail(
                "EXECUTION_GATE",
                "execution_authorized emitted without a preceding goal_preview_confirmed — Goal Preview bypassed"
            )
        else:
            result.pass_("EXECUTION_GATE")

    # ── goal_lock_confirmed must have threshold_met=true ───────────────────────
    if "goal_lock_confirmed" in types:
        ce_before_lock = [
            e for e in events[:types.index("goal_lock_confirmed")]
            if e.get("type") == "confidence_evaluated"
        ]
        if ce_before_lock:
            last_eval = ce_before_lock[-1]
            if last_eval.get("threshold_met") is False:
                result.fail(
                    "LOCK_REQUIRES_THRESHOLD",
                    "goal_lock_confirmed emitted after confidence_evaluated with threshold_met=false"
                )
            else:
                result.pass_("LOCK_REQUIRES_THRESHOLD")

    # ── OLR validation ─────────────────────────────────────────────────────────
    olr_events = [e for e in events if e.get("type") == "olr_emitted"]
    if olr_events:
        olr = olr_events[-1]
        record = olr.get("record", {})

        # end_reason must be valid
        end_reason = record.get("end_reason", "")
        if end_reason not in OLR_VALID_END_REASONS:
            result.fail(
                "OLR_END_REASON",
                f"olr.record.end_reason='{end_reason}' must be one of {OLR_VALID_END_REASONS}"
            )
        else:
            result.pass_("OLR_END_REASON")

        # hypothesis_path must be present (may be empty only if no confirmations occurred)
        hypothesis_path = record.get("hypothesis_path")
        if hypothesis_path is None:
            result.fail(
                "OLR_HYPOTHESIS_PATH_FIELD",
                "olr.record.hypothesis_path field is missing"
            )
        else:
            result.pass_("OLR_HYPOTHESIS_PATH_FIELD")

            # If YES or YES_BUT confirmations appear in the log, hypothesis_path must be non-empty
            yes_confirmations = [
                e for e in events
                if e.get("type") == "confirmation_received"
                and e.get("response") in ("YES", "YES_BUT")
            ]
            if yes_confirmations and len(hypothesis_path) == 0:
                result.fail(
                    "OLR_HYPOTHESIS_PATH_CONTENT",
                    "olr.record.hypothesis_path is empty but YES/YES_BUT confirmations occurred"
                )
            else:
                result.pass_("OLR_HYPOTHESIS_PATH_CONTENT")

    return result


def validate_subsequence(events: list[dict], full_sequence_types: list[str]) -> ConformanceResult:
    """Check that the events in `events` appear in order within `full_sequence_types`."""
    result = ConformanceResult()
    cursor = 0
    for ev in events:
        etype = ev.get("type", "")
        found = False
        while cursor < len(full_sequence_types):
            if full_sequence_types[cursor] == etype:
                cursor += 1
                found = True
                break
            cursor += 1
        if not found:
            result.fail(
                "SUBSEQUENCE_ORDER",
                f"Event '{etype}' not found in expected order within the sequence"
            )
            return result
    result.pass_("SUBSEQUENCE_ORDER")
    return result


# ── Fixture runner ─────────────────────────────────────────────────────────────

def run_fixture(fixture_path: pathlib.Path) -> tuple[str, ConformanceResult]:
    with open(fixture_path) as f:
        fixture = json.load(f)

    tc_id    = fixture.get("id", fixture_path.stem)
    mode     = fixture.get("mode", "exact")
    result   = ConformanceResult(tc_id)

    # Support both "events" (new canonical key) and legacy keys
    if "events" in fixture:
        events = fixture["events"]
    elif "expected_events" in fixture:
        events = fixture["expected_events"]
        mode = "exact"
    elif "expected_event_subsequence" in fixture:
        events = fixture["expected_event_subsequence"]
        mode = "subsequence"
    elif "scenarios" in fixture:
        # TC-07-style: validate each scenario independently
        for scenario in fixture["scenarios"]:
            s_events = scenario.get("events", [])
            if not s_events:
                continue
            s_result = validate_event_log(s_events, mode="subsequence")
            for v in s_result.violations:
                result.fail(v["rule"], f"[scenario={scenario.get('name','')}] {v['detail']}")
            result.passed.extend(s_result.passed)
        return tc_id, result
    else:
        result.fail("FIXTURE_FORMAT", "No 'events', 'expected_events', 'expected_event_subsequence', or 'scenarios' key found")
        return tc_id, result

    # Apply extra fixture-level checks
    checks = fixture.get("checks", {})

    sub_result = validate_event_log(events, mode=mode)
    result.violations.extend(sub_result.violations)
    result.passed.extend(sub_result.passed)

    # must_contain
    types = [e.get("type", "") for e in events]
    for required in checks.get("must_contain", []):
        if required not in types:
            result.fail("MUST_CONTAIN", f"Required event '{required}' not found in sequence")
        else:
            result.pass_(f"MUST_CONTAIN_{required}")

    # must_not_contain
    for forbidden in checks.get("must_not_contain", []):
        if forbidden in types:
            result.fail("MUST_NOT_CONTAIN", f"Forbidden event '{forbidden}' found in sequence")
        else:
            result.pass_(f"MUST_NOT_CONTAIN_{forbidden}")

    return tc_id, result


# ── Public API ─────────────────────────────────────────────────────────────────

def run_directory(path: pathlib.Path) -> bool:
    fixtures = sorted(path.glob("tc-*.json"))
    if not fixtures:
        print(f"No tc-*.json files found in {path}")
        return False

    all_ok = True
    total_pass = 0
    total_fail = 0

    for f in fixtures:
        tc_id, result = run_fixture(f)
        status = "PASS" if result.ok else "FAIL"
        total_pass += len(result.passed)
        total_fail += len(result.violations)
        print(f"  {status}  {tc_id}")
        for v in result.violations:
            print(f"        VIOLATION [{v['rule']}]: {v['detail']}")
        if not result.ok:
            all_ok = False

    print(f"\n  {len(fixtures)} fixtures  |  {total_pass} checks passed  |  {total_fail} violations")
    return all_ok


def validate_file(path: pathlib.Path) -> bool:
    with open(path) as f:
        events = json.load(f)
    result = validate_event_log(events, mode="exact")
    if result.ok:
        print(f"PASS — {len(result.passed)} checks passed")
    else:
        print(f"FAIL — {len(result.violations)} violation(s):")
        for v in result.violations:
            print(f"  [{v['rule']}] {v['detail']}")
    return result.ok


# ── __main__ ───────────────────────────────────────────────────────────────────

def main():
    import argparse
    parser = argparse.ArgumentParser(description="OFP Conformance Runner")
    sub = parser.add_subparsers(dest="command")

    run_p = sub.add_parser("run", help="Run fixtures from a directory")
    run_p.add_argument("path", help="Directory containing tc-*.json fixture files")

    val_p = sub.add_parser("validate", help="Validate a recorded event log")
    val_p.add_argument("file", help="JSON file containing an array of OFP events")

    args = parser.parse_args()

    if args.command == "run":
        ok = run_directory(pathlib.Path(args.path))
        sys.exit(0 if ok else 1)
    elif args.command == "validate":
        ok = validate_file(pathlib.Path(args.file))
        sys.exit(0 if ok else 1)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
