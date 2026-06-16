"""Goal Lock Studio: a local OFP-powered AI product prototype.

Run from the repository root:
    python examples/goal-lock-studio/app.py
"""

from __future__ import annotations

import json
import argparse
import re
import sys
import uuid
from dataclasses import dataclass, field
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[2]
REFERENCE_PYTHON = ROOT / "reference" / "python"
STATIC_DIR = Path(__file__).resolve().parent / "static"
sys.path.insert(0, str(REFERENCE_PYTHON))

from ofp.core import OFPProtocolError, OFPSession, OFPSessionState, State  # noqa: E402
from ofp.events import (  # noqa: E402
    ExecutionAuthorized,
    GoalLockConfirmed,
    GoalPreviewReady,
)


def _compact_spaces(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _strip_confirmation_frame(text: str) -> str:
    text = _compact_spaces(text)
    text = re.sub(r"^我理解你的真实目标是[:：]\s*", "", text)
    text = re.sub(r"^你的真实目标是[:：]\s*", "", text)
    text = re.sub(r"\s*。?\s*对吗[？?]$", "", text)
    text = re.sub(r"^I think your real goal is to\s+", "", text, flags=re.I)
    text = re.sub(r"^I think your real goal is\s+", "", text, flags=re.I)
    text = re.sub(r"\.?\s*Is that right\??$", "", text, flags=re.I)
    return text[:1].upper() + text[1:]


TASK_LABELS = {
    "product": "产品规划",
    "content": "内容创作",
    "visual": "图像/视觉设计",
    "career": "求职",
    "learning": "学习",
    "automation": "自动化",
    "other": "其他",
}


TASK_PROFILES: dict[str, dict[str, Any]] = {
    "product": {
        "title": "Authorized Product Planning Brief",
        "goals": [
            "clarify the product outcome, target user, core workflow, and first validation slice before building",
            "turn the product idea into a focused problem statement, user promise, and MVP boundary",
            "lock the product planning outcome before producing a roadmap or implementation plan",
        ],
        "success": "A product brief names the target user, problem, promised outcome, MVP scope, and first validation step.",
        "constraints": [
            "Keep the first version focused on one primary user and one core workflow.",
            "Separate goal discovery from roadmap, feature backlog, and implementation sequencing.",
        ],
        "non_goals": [
            "Building a full product roadmap before the goal is locked",
            "Designing secondary features, pricing, analytics, or growth loops in the first pass",
        ],
        "actions": [
            "State the target user and the job-to-be-done in one sentence.",
            "Define the product promise and the smallest workflow that proves it.",
            "List MVP boundaries, explicit non-goals, and the first validation scenario.",
        ],
        "checks": [
            "The brief has a target user, workflow, success criteria, constraints, and non-goals.",
            "No roadmap or build plan appears before the locked goal is confirmed.",
        ],
    },
    "content": {
        "title": "Authorized Content Creation Brief",
        "goals": [
            "clarify the content topic, audience, platform, angle, and deliverable format before drafting",
            "turn the writing request into a specific audience promise, tone, structure, and publication target",
            "lock the content outcome before generating copy, captions, scripts, or article sections",
        ],
        "success": "A content brief specifies platform, audience, key message, tone, structure, and the first deliverable.",
        "constraints": [
            "Match the platform and audience before choosing format or tone.",
            "Keep the first draft scoped to one piece of content, not a campaign calendar.",
        ],
        "non_goals": [
            "Writing final copy before the audience and angle are confirmed",
            "Creating a broad content calendar or campaign strategy as the first output",
        ],
        "actions": [
            "Identify platform, reader, content promise, and desired reaction.",
            "Choose the content format, hook angle, tone, and structure.",
            "Draft only the confirmed first piece after the Goal Preview is accepted.",
        ],
        "checks": [
            "The brief includes platform, audience, angle, tone, structure, and deliverable format.",
            "The output does not drift into product planning or automation design.",
        ],
    },
    "visual": {
        "title": "Authorized Visual Design Brief",
        "goals": [
            "明确视觉素材的用途、风格、尺寸、受众和交付形式",
            "clarify the visual asset purpose, style direction, dimensions, audience, and production handoff",
            "lock the image design brief before creating prompts, sketches, or production specifications",
        ],
        "success": "A visual design brief defines purpose, style, dimensions, audience, usage context, and delivery format.",
        "constraints": [
            "Clarify where the visual will be used before choosing style or dimensions.",
            "Keep the first output to a design brief or image prompt, not a product roadmap.",
        ],
        "non_goals": [
            "Creating a product roadmap for the artwork request",
            "Generating final production files before style, size, audience, and use case are locked",
        ],
        "actions": [
            "Capture the artwork purpose, space or product context, buyer/viewer, and mood.",
            "Specify style references, dimensions, orientation, materials, and delivery format.",
            "Produce a prompt or creative brief only after the visual goal is confirmed.",
        ],
        "checks": [
            "The brief names purpose, style, dimensions, audience, and handoff format.",
            "The output stays in visual design, not product planning.",
        ],
    },
    "career": {
        "title": "Authorized Job Search Brief",
        "goals": [
            "identify the target role, market, constraints, and application assets before job-search execution",
            "turn the career request into a focused search outcome, positioning, and outreach plan",
            "lock the job-search goal before producing resumes, outreach messages, or application actions",
        ],
        "success": "A job-search brief defines target roles, location or market, positioning, required assets, and first outreach action.",
        "constraints": [
            "Confirm target role and market before rewriting resume or outreach copy.",
            "Keep the first pass focused on one role family and one application channel.",
        ],
        "non_goals": [
            "Applying to jobs before the target role is confirmed",
            "Producing generic resume edits without a role, market, or positioning strategy",
        ],
        "actions": [
            "Define role family, target companies or market, seniority, and constraints.",
            "Summarize positioning, proof points, and missing assets.",
            "Prepare the first resume/outreach/application slice after authorization.",
        ],
        "checks": [
            "The brief has target role, market, positioning, assets, and first search action.",
            "No application execution occurs before execution_authorized.",
        ],
    },
    "learning": {
        "title": "Authorized Learning Plan Brief",
        "goals": [
            "turn the learning intent into a measurable skill outcome, practice path, and evidence of mastery",
            "clarify the learner level, target capability, time budget, and preferred practice format",
            "lock the learning goal before recommending courses, exercises, or projects",
        ],
        "success": "A learning brief defines current level, target skill, time horizon, practice routine, and mastery evidence.",
        "constraints": [
            "Start from the user's current level before selecting materials.",
            "Prefer practice tasks and proof of mastery over a long resource list.",
        ],
        "non_goals": [
            "Listing courses before the target skill and current level are clear",
            "Designing an open-ended curriculum with no mastery checkpoint",
        ],
        "actions": [
            "Identify current level, desired capability, deadline, and practice constraints.",
            "Define a small sequence of practice tasks with evidence of mastery.",
            "Recommend resources only after the learning outcome is locked.",
        ],
        "checks": [
            "The brief includes current level, target capability, schedule, practice tasks, and mastery evidence.",
            "The plan avoids generic course dumping.",
        ],
    },
    "automation": {
        "title": "Authorized Automation Brief",
        "goals": [
            "define the workflow trigger, input, output, guardrails, and failure handling before automation",
            "turn the automation request into a bounded process map with safe execution criteria",
            "lock the automation outcome before designing agents, integrations, or scripts",
        ],
        "success": "An automation brief specifies trigger, inputs, outputs, systems touched, guardrails, and first safe workflow slice.",
        "constraints": [
            "Keep the first automation slice narrow and reversible.",
            "Define failure handling and human approval points before implementation.",
        ],
        "non_goals": [
            "Building a general-purpose agent before the workflow is bounded",
            "Connecting production systems before inputs, outputs, and approval rules are confirmed",
        ],
        "actions": [
            "Map trigger, inputs, systems, expected output, and exception cases.",
            "Define approval gates, rollback behavior, and logging needs.",
            "Implement only the first safe workflow slice after authorization.",
        ],
        "checks": [
            "The brief includes trigger, input, output, guardrails, and failure handling.",
            "The automation does not run without execution_authorized.",
        ],
    },
    "other": {
        "title": "Authorized Outcome Clarification Brief",
        "goals": [
            "clarify the concrete outcome, audience, constraints, and deliverable before execution",
            "turn the request into a specific goal statement with success criteria and boundaries",
            "lock the intended outcome before producing plans, assets, or actions",
        ],
        "success": "An outcome brief defines the desired result, recipient or user, success criteria, constraints, and non-goals.",
        "constraints": [
            "Clarify the intended result before choosing a method or deliverable.",
            "Keep the first output narrow enough to verify with the user.",
        ],
        "non_goals": [
            "Executing from a vague interpretation",
            "Producing a broad plan before the outcome is confirmed",
        ],
        "actions": [
            "Restate the concrete outcome, recipient, and delivery format.",
            "Define success criteria, constraints, and explicit non-goals.",
            "Proceed only after the Goal Preview is confirmed.",
        ],
        "checks": [
            "The brief includes outcome, audience or recipient, success criteria, constraints, and non-goals.",
            "The execution path remains gated by execution_authorized.",
        ],
    },
}


def _contains_cjk(text: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", text))


@dataclass
class ProductContext:
    original_message: str = ""
    latest_message: str = ""
    task_type: str = "other"
    confirmations: list[dict[str, str | None]] = field(default_factory=list)
    rejected_hypotheses: list[str] = field(default_factory=list)
    generated_goals: list[str] = field(default_factory=list)
    last_preview: dict[str, Any] = field(default_factory=dict)


class ProductLLMBackend:
    """Deterministic, replaceable backend for local product behavior.

    This is intentionally dependency-free so the product runs without API keys.
    A production deployment can replace this class with a real LLM backend while
    keeping the same OFP state machine and UI contract.
    """

    def __init__(self) -> None:
        self.context = ProductContext()

    def observe_input(self, message: str) -> None:
        message = _compact_spaces(message)
        if message:
            if not self.context.original_message:
                self.context.original_message = message
                self.context.task_type = self._task_type(message)
            self.context.latest_message = message

    def record_confirmation(self, response: str, qualifier: str | None) -> None:
        self.context.confirmations.append({"response": response, "qualifier": qualifier})
        if response == "NO" and self.context.generated_goals:
            self.context.rejected_hypotheses.append(self.context.generated_goals[-1])

    def generate_hypothesis(self, session_state: OFPSessionState) -> dict:
        base = self.context.original_message or self.context.latest_message or "the request"
        qualifier_text = "; ".join(session_state.confirmed_qualifiers)
        attempt = session_state.hypothesis_version + len(self.context.rejected_hypotheses)
        task_type = self._task_type(base)
        self.context.task_type = task_type
        goal = self._goal_from_message(task_type, qualifier_text, attempt)
        self.context.generated_goals.append(goal)

        confidence = 0.68
        if self._has_specific_signal(base):
            confidence += 0.08
        if qualifier_text:
            confidence += 0.04
        if len(self.context.rejected_hypotheses) > 0:
            confidence -= 0.08
        confidence = max(0.42, min(0.88, confidence))

        return {
            "hypothesis_text": self._format_hypothesis(goal),
            "llm_confidence": confidence,
        }

    def clean_goal(self, hypothesis_text: str) -> str:
        return _strip_confirmation_frame(hypothesis_text)

    def build_preview(self, locked_goal: str, qualifiers: list[str]) -> dict[str, Any]:
        goal = self.clean_goal(locked_goal)
        task_type = self.context.task_type or "other"
        constraints = self._constraints_from(task_type, qualifiers)
        non_goals = self._non_goals_from(task_type)
        preview = {
            "task_type": TASK_LABELS.get(task_type, TASK_LABELS["other"]),
            "goal": goal,
            "success_criteria": self._success_criteria_from(task_type),
            "constraints": constraints,
            "non_goals": non_goals,
        }
        self.context.last_preview = preview
        return preview

    def build_execution_brief(self) -> dict[str, Any]:
        preview = self.context.last_preview
        task_type = self.context.task_type or "other"
        profile = TASK_PROFILES.get(task_type, TASK_PROFILES["other"])
        goal = preview.get("goal", profile["goals"][0])
        return {
            "title": profile["title"],
            "task_type": TASK_LABELS.get(task_type, TASK_LABELS["other"]),
            "goal": goal,
            "next_actions": list(profile["actions"]),
            "acceptance_checks": list(profile["checks"]) + [
                "The product never executes from goal_lock_confirmed.",
                "The Goal Preview includes goal, success criteria, constraints, and non-goals.",
            ],
        }

    def _goal_from_message(self, task_type: str, qualifiers: str, attempt: int) -> str:
        profile = TASK_PROFILES.get(task_type, TASK_PROFILES["other"])
        qualifier_clause = f" while preserving these constraints: {qualifiers}" if qualifiers else ""
        variants = profile["goals"]
        return variants[min(attempt, len(variants) - 1)] + qualifier_clause

    @staticmethod
    def _task_type(message: str) -> str:
        text = message.lower()
        if re.search(r"图画|图片|图像|视觉|设计|海报|插画|壁画|挂饰|装饰|画作|画|logo|image|visual|poster|illustration|mural|artwork|graphic|design", text):
            return "visual"
        if re.search(r"小红书|文章|文案|帖子|脚本|视频号|公众号|内容|写|write|post|copy|caption|script|article|blog|newsletter|content", text):
            return "content"
        if re.search(r"job|career|role|resume|interview|offer|求职|找工作|换工作|面试|岗位|简历|职业", text):
            return "career"
        if re.search(r"learn|study|course|skill|学习|课程|技能", text):
            return "learning"
        if re.search(r"automate|workflow|agent|ops|crm|support|自动化|流程|客服", text):
            return "automation"
        if re.search(r"product|mvp|roadmap|feature|saas|app|产品|应用|功能|路线图|原型|创业|ai 产品|ai产品", text):
            return "product"
        return "other"

    @staticmethod
    def _format_hypothesis(goal: str) -> str:
        if _contains_cjk(goal):
            return f"我理解你的真实目标是：{goal}。对吗？"
        return f"I think your real goal is to {goal}. Is that right?"

    @staticmethod
    def _has_specific_signal(text: str) -> bool:
        return bool(re.search(r"\d|within|for|to|in |面向|为了|在|个月|周", text.lower()))

    @staticmethod
    def _success_criteria_from(task_type: str) -> str:
        return TASK_PROFILES.get(task_type, TASK_PROFILES["other"])["success"]

    @staticmethod
    def _constraints_from(task_type: str, qualifiers: list[str]) -> list[str]:
        constraints = [q for q in qualifiers if q]
        constraints.extend(TASK_PROFILES.get(task_type, TASK_PROFILES["other"])["constraints"])
        return constraints

    @staticmethod
    def _non_goals_from(task_type: str) -> list[str]:
        return list(TASK_PROFILES.get(task_type, TASK_PROFILES["other"])["non_goals"]) + [
            "Executing tasks from an unconfirmed interpretation",
        ]


class ProductConfidenceBackend:
    def __init__(self, llm_backend: ProductLLMBackend) -> None:
        self._llm_backend = llm_backend

    def evaluate(self, session_state: OFPSessionState) -> dict:
        confirmations = self._llm_backend.context.confirmations
        yes_but_count = sum(1 for item in confirmations if item["response"] == "YES_BUT")
        rejection_count = sum(1 for item in confirmations if item["response"] == "NO")

        llm_confidence = 0.76
        protocol_confidence = 0.84
        protocol_confidence -= 0.08 * yes_but_count
        protocol_confidence -= 0.10 * rejection_count
        protocol_confidence += 0.04 if session_state.hypothesis_path else 0

        return {
            "llm_confidence": max(0.45, min(0.90, llm_confidence)),
            "protocol_confidence": max(0.45, min(0.92, protocol_confidence)),
        }


class ProductOFPSession(OFPSession):
    def __init__(self, user_id: str, threshold: float) -> None:
        self.product_backend = ProductLLMBackend()
        self.product_confidence = ProductConfidenceBackend(self.product_backend)
        super().__init__(
            user_id=user_id,
            threshold=threshold,
            llm_backend=self.product_backend,
            confidence_backend=self.product_confidence,
        )

    def process_product_input(self, message: str) -> Iterator[dict]:
        self.product_backend.observe_input(message)
        yield from self.process(message)

    def record_confirmation(self, response: str, qualifier: str | None) -> None:
        self.product_backend.record_confirmation(response, qualifier)

    def _lock_goal(self, final_confidence: float) -> Iterator[dict]:
        self._state.state = State.GOAL_LOCKED
        lock_id = self._state.lock_id = self._state.lock_id or str(uuid.uuid4())
        self._state.locked_goal = self.product_backend.clean_goal(self._state.current_hypothesis_text or "")

        yield self._emit(GoalLockConfirmed(
            session_id=self._sid,
            lock_id=lock_id,
            hypothesis_id=self._state.current_hypothesis_id,
            locked_goal=self._state.locked_goal,
            final_confidence=final_confidence,
        ))
        yield from self._emit_goal_preview()

    def _emit_goal_preview(self) -> Iterator[dict]:
        self._state.state = State.GOAL_PREVIEW
        preview_id = str(uuid.uuid4())
        self._state.current_preview_id = preview_id
        preview = self.product_backend.build_preview(
            self._state.locked_goal or "",
            list(self._state.confirmed_qualifiers),
        )

        yield self._emit(GoalPreviewReady(
            session_id=self._sid,
            preview_id=preview_id,
            lock_id=self._state.lock_id,
            goal=preview["goal"],
            success_criteria=preview["success_criteria"],
            constraints=preview["constraints"],
            non_goals=preview["non_goals"],
        ))

    def _authorize_execution(self) -> Iterator[dict]:
        self._state.state = State.EXECUTE
        preview = self.product_backend.context.last_preview

        yield self._emit(ExecutionAuthorized(
            session_id=self._sid,
            lock_id=self._state.lock_id,
            locked_goal=preview.get("goal", self._state.locked_goal or ""),
            success_criteria=preview.get("success_criteria", ""),
            constraints=preview.get("constraints", []),
            non_goals=preview.get("non_goals", []),
        ))
        yield from self._emit_olr("EXECUTION_AUTHORIZED")


SESSIONS: dict[str, ProductOFPSession] = {}


def _safe_event(event: dict[str, Any]) -> dict[str, Any]:
    event_type = event.get("type", "")
    safe: dict[str, Any] = {"type": event_type}
    if event_type == "hypothesis_ready":
        safe["text"] = event.get("hypothesis_text", "")
        safe["target_type"] = "HYPOTHESIS"
        safe["target_id"] = event.get("hypothesis_id", "")
    elif event_type == "composite_summary_ready":
        safe["text"] = event.get("summary_text", "")
        safe["target_type"] = "COMPOSITE_SUMMARY"
        safe["target_id"] = event.get("summary_id", "")
    elif event_type == "goal_preview_ready":
        safe["preview"] = {
            "preview_id": event.get("preview_id", ""),
            "task_type": event.get("task_type", ""),
            "goal": event.get("goal", ""),
            "success_criteria": event.get("success_criteria", ""),
            "constraints": event.get("constraints", []),
            "non_goals": event.get("non_goals", []),
        }
    elif event_type == "execution_authorized":
        safe["authorized"] = True
    elif event_type == "olr_emitted":
        safe["end_reason"] = event.get("record", {}).get("end_reason", "")
    elif event_type == "exploration_started":
        safe["reason"] = event.get("reason", "")
    elif event_type == "goal_lock_confirmed":
        safe["goal"] = event.get("locked_goal", "")
    elif event_type == "goal_preview_rejected":
        safe["reason"] = event.get("reason", "")
    return safe


def _response_payload(session: ProductOFPSession, events: list[dict[str, Any]]) -> dict[str, Any]:
    safe_events = [_safe_event(event) for event in events]
    payload: dict[str, Any] = {
        "session_id": session._sid,
        "events": safe_events,
        "event_types": [event["type"] for event in safe_events],
        "execution_gate_open": any(event.get("type") == "execution_authorized" for event in events),
    }
    if payload["execution_gate_open"]:
        payload["execution_brief"] = session.product_backend.build_execution_brief()
    return payload


def _continue_after_exploration(session: ProductOFPSession, seed: str, events: list[dict[str, Any]]) -> None:
    if events and events[-1].get("type") in {"exploration_started", "goal_refinement_started"}:
        session.product_backend.observe_input(seed)
        events.extend(list(session.process(seed or "continue goal discovery")))


def start_session(data: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    message = _compact_spaces(str(data.get("message", "")))
    if not message:
        return HTTPStatus.BAD_REQUEST, {"error": "message is required"}

    threshold = float(data.get("threshold", 0.75))
    if threshold <= 0 or threshold >= 1:
        return HTTPStatus.BAD_REQUEST, {"error": "threshold must be greater than 0 and less than 1"}

    session = ProductOFPSession(user_id=str(data.get("user_id") or "local-user"), threshold=threshold)
    events = list(session.process_product_input(message))
    SESSIONS[session._sid] = session
    return HTTPStatus.OK, _response_payload(session, events)


def confirm(data: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    session = SESSIONS.get(str(data.get("session_id", "")))
    if not session:
        return HTTPStatus.NOT_FOUND, {"error": "session not found"}

    response = str(data.get("response", "")).upper()
    qualifier = _compact_spaces(str(data.get("qualifier", ""))) or None
    target_type = str(data.get("target_type", "HYPOTHESIS"))
    target_id = str(data.get("target_id", ""))
    if response not in {"YES", "NO", "NOT_SURE", "YES_BUT"}:
        return HTTPStatus.BAD_REQUEST, {"error": "response must be YES, NO, NOT_SURE, or YES_BUT"}

    try:
        session.record_confirmation(response, qualifier)
        events = list(session.send_confirmation(target_type, target_id, response, qualifier))
        _continue_after_exploration(session, qualifier or response, events)
    except OFPProtocolError as exc:
        return HTTPStatus.CONFLICT, {"error": str(exc)}
    return HTTPStatus.OK, _response_payload(session, events)


def preview_action(data: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    session = SESSIONS.get(str(data.get("session_id", "")))
    if not session:
        return HTTPStatus.NOT_FOUND, {"error": "session not found"}

    preview_id = str(data.get("preview_id", ""))
    action = str(data.get("action", "")).lower()
    try:
        if action == "confirm":
            events = list(session.confirm_goal_preview(preview_id))
        elif action == "reject":
            events = list(session.reject_goal_preview(preview_id))
            _continue_after_exploration(session, "revise goal preview", events)
        else:
            return HTTPStatus.BAD_REQUEST, {"error": "action must be confirm or reject"}
    except OFPProtocolError as exc:
        return HTTPStatus.CONFLICT, {"error": str(exc)}
    return HTTPStatus.OK, _response_payload(session, events)


class Handler(BaseHTTPRequestHandler):
    server_version = "GoalLockStudio/0.1"

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/":
            path = "/index.html"
        file_path = (STATIC_DIR / path.lstrip("/")).resolve()
        if not str(file_path).startswith(str(STATIC_DIR.resolve())) or not file_path.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            return
        content = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", self._content_type(file_path))
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self) -> None:
        routes = {
            "/api/session": start_session,
            "/api/confirm": confirm,
            "/api/preview": preview_action,
        }
        handler = routes.get(urlparse(self.path).path)
        if not handler:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length) or b"{}")
            status, payload = handler(data)
        except Exception as exc:  # pragma: no cover - defensive server boundary
            status, payload = HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)}
        self._send_json(status, payload)

    def log_message(self, format: str, *args: Any) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    @staticmethod
    def _content_type(path: Path) -> str:
        if path.suffix == ".html":
            return "text/html; charset=utf-8"
        if path.suffix == ".css":
            return "text/css; charset=utf-8"
        if path.suffix == ".js":
            return "application/javascript; charset=utf-8"
        return "application/octet-stream"


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Goal Lock Studio")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host, e.g. 0.0.0.0 for LAN access")
    parser.add_argument("--port", default=8765, type=int, help="Bind port")
    args = parser.parse_args()

    host = args.host
    port = args.port
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Goal Lock Studio running at http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
