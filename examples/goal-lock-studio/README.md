# Goal Lock Studio

Goal Lock Studio is a local AI product example built on top of the Outcome First Protocol.
It demonstrates how OFP becomes a product-level execution gate: the product can discuss,
preview, and prepare an execution brief, but it cannot authorize downstream work until
the user confirms the Goal Preview.

![Goal Lock Studio screenshot](assets/screenshot.svg)

## What It Shows

Goal Lock Studio turns a vague request into a locked execution brief:

1. The user enters an initial intent.
2. OFP generates one goal hypothesis at a time.
3. The user responds with `YES`, `NO`, `NOT_SURE`, or `YES_BUT`.
4. OFP locks the goal only when confirmation and confidence conditions are met.
5. The product renders a mandatory Goal Preview.
6. Only `execution_authorized` opens the execution gate and generates the product brief.

## Run

From the repository root:

```bash
python3 examples/goal-lock-studio/app.py
```

Open:

```text
http://127.0.0.1:8765
```

For phone testing on the same Wi-Fi:

```bash
python3 examples/goal-lock-studio/app.py --host 0.0.0.0 --port 8765
```

Then open `http://<your-computer-lan-ip>:8765` on the phone.

## OFP to Product Relationship

OFP remains the protocol layer. It owns the state machine, confirmation loop, Goal Lock,
Goal Preview, execution authorization event, and OLR emission.

Goal Lock Studio is the product layer. It owns:

- the web UI;
- the local HTTP API;
- the demo hypothesis and confidence backends;
- the Goal Preview rendering;
- the downstream execution brief shown after authorization.

The product deliberately treats `goal_lock_confirmed` as insufficient for execution.
Only `execution_authorized` opens the gate.

## Demo Boundaries

This example is intentionally dependency-free. The local backend in `app.py` is a
deterministic demo backend, not a real LLM. It uses local heuristics to classify
the request as product planning, content creation, visual design, job search,
learning, automation, or other, then generates task-specific hypotheses and
briefs so the example runs without API keys.

`SESSIONS` is an in-memory local store for the demo server only. Replace it with
persistent session storage and session cleanup before long-running or multi-user use.

Real:

- OFP reference state machine integration;
- event ordering;
- execution gate behavior;
- Goal Preview confirmation requirement;
- browser UI and local API.

Demo:

- hypothesis generation;
- LLM confidence;
- execution brief generation;
- memory persistence.

Replace `ProductLLMBackend` and `ProductConfidenceBackend` with production backends to connect
a real model while keeping the OFP event contract unchanged.

## Files

```text
examples/goal-lock-studio/
  app.py
  mobile-lan-launcher.html
  README.md
  assets/screenshot.svg
  static/index.html
  static/styles.css
  static/app.js
```
