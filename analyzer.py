import json
import os
import time
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from groq import BadRequestError, Groq, RateLimitError
from pydantic import ValidationError

from utils.validator import (
    ProjectBrief,
    find_evidence_errors,
    sanitize_and_flag_brief,
)

load_dotenv(
    dotenv_path=Path(__file__).resolve().parent / ".env",
    override=True
)


SYSTEM_PROMPT = (
    "You are BriefReady, a senior project requirements analyst. "
    "You preserve all client information across updates, never invent client commitments, "
    "never fabricate quotations, and always copy evidence verbatim from the client messages."
)


SCHEMA_GUIDE = """Return ONLY valid JSON matching this schema:
{
  "project_summary": "string",
  "confirmed_requirements": [{"requirement": "string", "evidence": "verbatim substring", "explanation": "string"}],
  "unclear_requirements": [{"requirement": "string", "evidence": "verbatim substring", "explanation": "string"}],
  "missing_decisions": ["string"],
  "constraints": {
    "budget": {"value": "Not specified", "evidence": "", "previous_value": "", "change_note": ""},
    "original_deadline": {"value": "Not specified", "evidence": "", "previous_value": "", "change_note": ""},
    "deadline_updates": {"value": "Not specified", "evidence": "", "previous_value": "", "change_note": ""},
    "expected_traffic": {"value": "Not specified", "evidence": "", "previous_value": "", "change_note": ""},
    "target_audience": {"value": "Not specified", "evidence": "", "previous_value": "", "change_note": ""},
    "supported_devices": {"value": "Not specified", "evidence": "", "previous_value": "", "change_note": ""},
    "required_languages": {"value": "Not specified", "evidence": "", "previous_value": "", "change_note": ""},
    "preferred_colors": {"value": "Not specified", "evidence": "", "previous_value": "", "change_note": ""},
    "existing_assets": {"value": "Not specified", "evidence": "", "previous_value": "", "change_note": ""},
    "security": {"value": "Not specified", "evidence": "", "previous_value": "", "change_note": ""},
    "user_capacity": {"value": "Not specified", "evidence": "", "previous_value": "", "change_note": ""},
    "technical_limitations": {"value": "Not specified", "evidence": "", "previous_value": "", "change_note": ""},
    "other_constraints": {"value": "Not specified", "evidence": "", "previous_value": "", "change_note": ""}
  },
  "contradictions": [{"topic": "string", "original_statement": "string", "original_evidence": "verbatim", "updated_statement": "string", "updated_evidence": "verbatim", "explanation": "string", "resolution_status": "Unresolved - requires client confirmation"}],
  "scope_changes": [{"original_scope": "string", "new_requirement": "string", "change_type": "Addition|Modification|Removal", "original_evidence": "verbatim", "new_evidence": "verbatim", "approval_needed": true, "explanation": "string"}],
  "requested_deliverables": [{"name": "string", "description": "string", "completed": false}],
  "suggested_deliverables": [{"name": "string", "description": "string", "completed": false}],
  "client_questions": [{"question": "string", "reason": "string", "priority": "High|Medium|Low"}]
}"""


CLASSIFICATION_RULES = """RULES:
1. Confirmed: Include ONLY functional requirements, constraints, or numerical estimates explicitly stated in the provided client text.
   - NEVER invent or assume any language, feature, budget, deadline, security requirement, traffic estimate, or technical constraint not present in the client text.
   - Existing assets (e.g., an existing logo) belong in `constraints.existing_assets`, NOT as functional requirements in `confirmed_requirements` unless an explicit implementation task is requested.
   - General quality/non-functional mandates (e.g., security, handling many users) are confirmed as required, while their specific technical/concurrency targets go in `unclear_requirements`.
   - Numerical estimates explicitly supplied by the client are CONFIRMED constraints, NEVER unclear.
   - Conditional deadline extensions confirm only that an extension is permitted, NOT that the extended date is the confirmed final deadline.
   - Undecided features or uncertain future intentions ("may need X", "might add Y later") are NOT confirmed launch requirements; record them in `unclear_requirements` / `missing_decisions`.
   - Never output duplicate requirements with the same meaning (e.g., list each feature once).
2. Unclear: Mentioned by the client but insufficiently defined (e.g., subjective design/usability adjectives, missing measurable targets for performance/security/concurrency, uncertain future intentions, or whether a conditional deadline extension will be used).
3. Missing Decisions: Only genuinely unresolved decisions not supplied by the client. NEVER list already-supplied info.
4. Constraints: Extract ALL stated constraints (`budget`, `original_deadline`, `deadline_updates`, `expected_traffic`, `supported_devices`, `required_languages`, `preferred_colors`, `existing_assets`, `security`, `user_capacity`, etc.), preserving exact currency, numbers, dates, names, and a single verbatim sentence/clause in `evidence` (never concatenate sentences from different messages). Use "Not specified" with "" evidence when unprovided.
5. Deliverables:
   - `requested_deliverables`: ONLY concrete features, pages, systems, or tasks explicitly requested by the client. Never turn design preferences, traffic estimates, unrequested analytics, unrequested payment gateways, or unrequested security products into requested deliverables.
   - `suggested_deliverables`: Optional AI recommendations ONLY.
6. Questions: Ask ONLY genuinely unresolved client decisions. Use sensible priorities (`High` = blocks implementation/major planning, `Medium` = important product/design/operational decision, `Low` = can be decided later) — do NOT mark every question High. Never ask about already-supplied info.
7. Evidence:
   - Every evidence field MUST be copied as one continuous substring
     from exactly one client message.
   - Never combine separate sentences, even if both are relevant.
   - Never remove words from the middle of a quotation.
   - Preserve original punctuation and wording.
   - For contradiction evidence, quote the original and updated
     messages separately.
   - For scope changes, quote the new client instruction exactly.
8.- When the client changes the order placement method from online checkout
  to contact-based ordering, record it as a Modification scope change.
- Removing Razorpay is a separate Removal scope change.
- Do not remove customer accounts or order tracking unless explicitly cancelled.
   """

def _get_groq_client() -> tuple[Groq, str]:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY is missing. Check your .env file.")
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    return Groq(api_key=api_key), model


def _extract_json_text(raw_output: str) -> str:
    text = raw_output.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end >= start:
        return text[start:end + 1]
    return text


def _run_brief_completion(
    messages: list[dict[str, str]],
    source_messages: List[tuple[str, str]],
) -> ProjectBrief:
    client, model = _get_groq_client()
    last_error: Exception | None = None
    last_brief: ProjectBrief | None = None
    use_json_mode = True

    for attempt in range(3):
        try:
            kwargs: dict = {
                "model": model,
                "messages": messages,
                "temperature": 0.1,
                "max_tokens": 5500,
            }
            if use_json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            response = client.chat.completions.create(**kwargs)
            raw_output = response.choices[0].message.content
            if not raw_output:
                raise ValueError("AI returned an empty response. Please try again.")

            data = json.loads(_extract_json_text(raw_output))
            brief = ProjectBrief.model_validate(data)
            last_brief = brief

            evidence_errors = find_evidence_errors(brief, source_messages)
            if evidence_errors and attempt < 2:
                messages.append({
                    "role": "user",
                    "content": (
                        "Your previous JSON had evidence quotation issues:\n- "
                        + "\n- ".join(evidence_errors)
                        + "\nFix these so every `evidence` string is copied verbatim "
                        "from the provided client messages, while preserving all "
                        "requirements, constraints, contradictions, and scope changes."
                    ),
                })
                continue

            return sanitize_and_flag_brief(brief, source_messages)

        except RateLimitError as error:
            last_error = error
            if attempt < 2:
                time.sleep(5)
                continue
            raise RuntimeError(f"AI analysis failed: {error}") from error

        except BadRequestError as error:
            last_error = error
            if use_json_mode and attempt < 2:
                use_json_mode = False
                continue
            raise RuntimeError(f"AI analysis failed: {error}") from error

        except (ValueError, ValidationError, json.JSONDecodeError) as error:
            last_error = error
            if attempt < 2:
                messages.append({
                    "role": "user",
                    "content": (
                        f"Your previous JSON failed schema validation: {error}. "
                        "Return ONLY valid JSON matching the exact schema with verbatim evidence."
                    ),
                })
                continue
        except Exception as error:
            raise RuntimeError(f"AI analysis failed: {error}") from error

    if last_brief is not None:
        return sanitize_and_flag_brief(last_brief, source_messages)

    raise ValueError(
        f"AI response could not be parsed cleanly: {last_error}. Please try analyzing again."
    )


def analyze_request(client_request: str) -> ProjectBrief:
    if not client_request or not client_request.strip():
        raise ValueError("Please enter a client request.")

    prompt = (
        f"Analyze the client's original request.\n\n"
        f"{SCHEMA_GUIDE}\n\n"
        f"{CLASSIFICATION_RULES}\n\n"
        f"ORIGINAL CLIENT REQUEST:\n{client_request}"
    )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]

    return _run_brief_completion(messages, [("Original Request", client_request)])


def _format_existing_brief_summary(brief: ProjectBrief) -> str:
    lines = [f"Summary: {brief.project_summary}", "", "Confirmed Requirements:"]
    for r in brief.confirmed_requirements:
        lines.append(f"- {r.requirement} (Evidence: \"{r.evidence}\")")

    lines.append("\nUnclear Requirements:")
    for r in brief.unclear_requirements:
        lines.append(f"- {r.requirement} (Evidence: \"{r.evidence}\")")

    lines.append("\nMissing Decisions:")
    for m in brief.missing_decisions:
        lines.append(f"- {m}")

    lines.append("\nCurrent Constraints:")
    for k, v in brief.constraints.model_dump().items():
        if v.get("value", "").lower() != "not specified":
            lines.append(f"- {k}: {v['value']} (Evidence: \"{v.get('evidence', '')}\")")

    lines.append("\nRequested Deliverables:")
    for d in brief.requested_deliverables:
        lines.append(f"- {d.name}: {d.description}")

    lines.append("\nOpen Questions:")
    for q in brief.client_questions:
        lines.append(f"- {q.question}")

    return "\n".join(lines)


def update_brief(
    
    existing_brief: ProjectBrief,
    original_request: str,
    update_history: List[str],
    new_update: str,
) -> ProjectBrief:
    if not new_update or not new_update.strip():
        raise ValueError("Please enter a client update message.")

    prior_updates_text = (
        "\n\n".join(
            f"Update {idx}:\n{msg}" for idx, msg in enumerate(update_history, 1)
        )
        if update_history
        else "None"
    )

    existing_summary = _format_existing_brief_summary(existing_brief)

    update_instructions = f"""
Update the EXISTING project brief using the NEW client update message.
Preserve ALL previously confirmed requirements, constraints, and evidence quotations.

EXISTING BRIEF STATE:
{existing_summary}

ORIGINAL CLIENT REQUEST:
{original_request}

PREVIOUS UPDATES:
{prior_updates_text}

NEW CLIENT UPDATE MESSAGE:
{new_update}

{SCHEMA_GUIDE}

{CLASSIFICATION_RULES}

CRITICAL UPDATE RULES:
1. Preserve Context: Keep ALL original confirmed requirements, pages/features, devices, languages, budget, assets, and requested deliverables unless explicitly cancelled by the client.
2. Constraints with History:
   - Keep `original_deadline` as the original target.
    - Record conditional extensions in `deadline_updates` and clearly label them as conditional.
    - Never treat a permitted extension as a confirmed final deadline.
    - Keep the exact deadline as a missing decision until the client confirms it.
   - For a revised constraint, set `previous_value` to the old value, `value` to the revised value, `evidence` to the new verbatim sentence, and explain in `change_note`.
   - For additive constraints (e.g., adding a second language), preserve BOTH in `required_languages`.
   - Record traffic estimates in `expected_traffic` as a confirmed constraint, NOT as a requested deliverable or unclear estimate.
   - Record color preferences in `preferred_colors` as a confirmed design constraint, NOT as a requested deliverable.
3. Resolve Answered Items: Move newly confirmed items into `confirmed_requirements` and remove answered questions/missing decisions.
4. Contradictions (`contradictions`):
   - Preserve the original and updated statements as an audit history.
   - If the latest client message clearly replaces or cancels
     an earlier requirement, mark it:
     "Resolved by latest client instruction".
   - If the latest message is ambiguous, mark it:
     "Unresolved - requires client confirmation".
   - Never mark an explicitly resolved conflict as unresolved.
   - Never silently discard the original requirement.
5. Scope Changes (`scope_changes`): Compare every client update against the original project scope and previous updates:
   - Adding a new requirement -> record as Addition.
   - Changing an existing feature or workflow -> record as Modification.
   - Removing an existing feature -> record as Removal.
   - Removing Razorpay payment integration is a Removal.
   - Changing order placement from online checkout to contact-based ordering is a Modification.
   - Do not treat pure clarifications as scope changes.
   - Preserve customer accounts and order tracking unless explicitly cancelled.
   - Use exact, continuous quotations from the relevant client messages.
   - Set approval_needed to false when the client explicitly instructs the change.
   - Set approval_needed to true when the change is only proposed and awaits client approval.
6. Populate ALL schema fields completely (`constraints`, `requested_deliverables`, `suggested_deliverables`, `client_questions`, `unclear_requirements`, `missing_decisions`, `contradictions`, `scope_changes`). Keep explanations concise so all arrays are fully populated.
7. Preserve independent requirements:
   - Cancelling online payments does NOT automatically cancel
     customer accounts or order tracking.
   - If the client changes the order placement method,
     preserve order tracking unless explicitly cancelled.
   - Ask whether order tracking should remain if the new
     ordering process makes its implementation unclear.
"""

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": update_instructions},
    ]

    source_messages: List[tuple[str, str]] = [("Original Request", original_request)]
    all_updates = [*update_history, new_update]
    for idx, msg in enumerate(all_updates, 1):
        label = "Client Update" if idx == 1 else f"Client Update {idx}"
        source_messages.append((label, msg))

    updated = _run_brief_completion(messages, source_messages)
    if not updated.requested_deliverables and existing_brief.requested_deliverables:
        updated.requested_deliverables = list(existing_brief.requested_deliverables)
    if not updated.suggested_deliverables and existing_brief.suggested_deliverables:
        updated.suggested_deliverables = list(existing_brief.suggested_deliverables)
    return updated
