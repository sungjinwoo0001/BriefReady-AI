from typing import List, Literal
from pydantic import BaseModel, Field, field_validator


class Requirement(BaseModel):
    requirement: str
    evidence: str
    explanation: str
    evidence_verified: bool = True
    source_message: str = ""

    @field_validator("requirement", "explanation")
    @classmethod
    def must_not_be_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Requirement and explanation must not be empty.")
        return cleaned

    @field_validator("evidence")
    @classmethod
    def strip_evidence(cls, value: str) -> str:
        return value.strip()


class ConstraintItem(BaseModel):
    value: str = "Not specified"
    evidence: str = ""
    previous_value: str = ""
    change_note: str = ""
    source_message: str = ""

    @field_validator("value", "evidence", "previous_value", "change_note", "source_message", mode="before")
    @classmethod
    def normalize_text(cls, value: object) -> str:
        if value is None:
            return ""
        return str(value).strip()


class ProjectConstraints(BaseModel):
    budget: ConstraintItem = Field(default_factory=ConstraintItem)
    original_deadline: ConstraintItem = Field(default_factory=ConstraintItem)
    deadline_updates: ConstraintItem = Field(default_factory=ConstraintItem)
    expected_traffic: ConstraintItem = Field(default_factory=ConstraintItem)
    target_audience: ConstraintItem = Field(default_factory=ConstraintItem)
    supported_devices: ConstraintItem = Field(default_factory=ConstraintItem)
    required_languages: ConstraintItem = Field(default_factory=ConstraintItem)
    preferred_colors: ConstraintItem = Field(default_factory=ConstraintItem)
    existing_assets: ConstraintItem = Field(default_factory=ConstraintItem)
    security: ConstraintItem = Field(default_factory=ConstraintItem)
    user_capacity: ConstraintItem = Field(default_factory=ConstraintItem)
    technical_limitations: ConstraintItem = Field(default_factory=ConstraintItem)
    other_constraints: ConstraintItem = Field(default_factory=ConstraintItem)


class Contradiction(BaseModel):
    topic: str
    original_statement: str
    original_evidence: str = ""
    updated_statement: str
    updated_evidence: str = ""
    explanation: str
    resolution_status: str = "Unresolved - requires client confirmation"


class ScopeChange(BaseModel):
    original_scope: str
    new_requirement: str
    change_type: Literal["Addition", "Modification", "Removal"] = "Addition"
    original_evidence: str = ""
    new_evidence: str = ""
    approval_needed: bool = True
    explanation: str = ""

    @field_validator("change_type", mode="before")
    @classmethod
    def normalize_change_type(cls, value: object) -> str:
        if isinstance(value, str):
            normalized = value.strip().capitalize()
            if normalized in {"Addition", "Modification", "Removal"}:
                return normalized
        return "Addition"


class Deliverable(BaseModel):
    name: str
    description: str
    completed: bool = False

    @field_validator("name", "description")
    @classmethod
    def deliverable_fields_not_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Deliverable name and description must not be empty.")
        return cleaned


class ClientQuestion(BaseModel):
    question: str
    reason: str
    priority: Literal["High", "Medium", "Low"] = "Medium"

    @field_validator("priority", mode="before")
    @classmethod
    def normalize_priority(cls, value: object) -> str:
        if isinstance(value, str):
            normalized = value.strip().capitalize()
            if normalized in {"High", "Medium", "Low"}:
                return normalized
        return "Medium"


class ProjectBrief(BaseModel):
    project_summary: str

    confirmed_requirements: List[Requirement] = Field(
        default_factory=list
    )

    unclear_requirements: List[Requirement] = Field(
        default_factory=list
    )

    missing_decisions: List[str] = Field(
        default_factory=list
    )

    constraints: ProjectConstraints = Field(
        default_factory=ProjectConstraints
    )

    contradictions: List[Contradiction] = Field(
        default_factory=list
    )

    scope_changes: List[ScopeChange] = Field(
        default_factory=list
    )

    requested_deliverables: List[Deliverable] = Field(
        default_factory=list
    )

    suggested_deliverables: List[Deliverable] = Field(
        default_factory=list
    )

    client_questions: List[ClientQuestion] = Field(
        default_factory=list
    )

    validation_warnings: List[str] = Field(
        default_factory=list
    )


def _find_source_label(
    evidence: str,
    source_messages: List[tuple[str, str]],
) -> str:
    if not evidence or not evidence.strip():
        return ""
    for label, msg in source_messages:
        if msg and evidence in msg:
            return label
    return ""


def _evidence_exists(
    evidence: str,
    source_messages: List[tuple[str, str]],
) -> bool:
    return bool(_find_source_label(evidence, source_messages))


_STOP_WORDS = {
    "a", "an", "and", "the", "to", "for", "of", "in", "on", "with", "at",
    "by", "from", "as", "is", "are", "be", "must", "should", "will", "can",
    "website", "site", "page", "system", "include", "support", "allow",
    "customers", "users", "able", "add", "build", "create", "implement",
    "provide", "require", "required", "requirement", "feature", "initial",
    "initially", "launch", "use", "using",
}


def _stem_token(token: str) -> str:
    if token.startswith("registr") or token == "register":
        return "register"
    for suffix in ("ation", "ment", "ing", "ies", "es", "ed", "s"):
        if len(token) > len(suffix) + 2 and token.endswith(suffix):
            return token[:-len(suffix)]
    return token


def _meaning_tokens(text: str) -> set[str]:
    cleaned = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    tokens = {_stem_token(t) for t in cleaned.split() if t and t not in _STOP_WORDS}
    return tokens or {_stem_token(t) for t in cleaned.split() if t}


def _is_semantic_duplicate(a: Requirement, b: Requirement) -> bool:
    if a.requirement.strip().lower() == b.requirement.strip().lower():
        return True
    ta = _meaning_tokens(a.requirement)
    tb = _meaning_tokens(b.requirement)
    if not ta or not tb:
        return False
    intersection = len(ta & tb)
    union = len(ta | tb)
    jaccard = intersection / union if union else 0.0
    if jaccard >= 0.65:
        return True
    if a.evidence.strip().lower() == b.evidence.strip().lower() and (ta <= tb or tb <= ta):
        return True
    return False


def _deduplicate_requirements(items: List[Requirement]) -> List[Requirement]:
    unique: List[Requirement] = []
    for item in items:
        if not any(_is_semantic_duplicate(item, existing) for existing in unique):
            unique.append(item)
    return unique


def _deduplicate_strings(items: List[str]) -> List[str]:
    seen: set[str] = set()
    unique: List[str] = []
    for item in items:
        cleaned = item.strip()
        key = cleaned.lower()
        if cleaned and key not in seen:
            seen.add(key)
            unique.append(cleaned)
    return unique


def _deduplicate_questions(items: List[ClientQuestion]) -> List[ClientQuestion]:
    seen: set[str] = set()
    unique: List[ClientQuestion] = []
    for item in items:
        key = item.question.strip().lower()
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def find_evidence_errors(
    brief: ProjectBrief,
    source_messages: List[tuple[str, str]],
) -> List[str]:
    """Return a list of evidence validation error descriptions."""
    errors: List[str] = []

    for category_name, items in [
        ("confirmed", brief.confirmed_requirements),
        ("unclear", brief.unclear_requirements),
    ]:
        for item in items:
            if not item.evidence or not item.evidence.strip():
                errors.append(
                    f"Missing evidence quotation for {category_name} "
                    f"requirement '{item.requirement}'."
                )
            elif not _evidence_exists(item.evidence, source_messages):
                errors.append(
                    f"Evidence quotation '{item.evidence}' for {category_name} "
                    f"requirement '{item.requirement}' was not found verbatim "
                    "in the client messages."
                )

    for field_name, constraint in brief.constraints:
        if isinstance(constraint, ConstraintItem):
            if constraint.value and constraint.value.lower() != "not specified":
                if not constraint.evidence or not constraint.evidence.strip():
                    errors.append(
                        f"Constraint '{field_name}' has value '{constraint.value}' "
                        "but is missing a verbatim evidence quotation."
                    )
                elif not _evidence_exists(constraint.evidence, source_messages):
                    errors.append(
                        f"Constraint '{field_name}' has evidence '{constraint.evidence}' "
                        "not found verbatim in the client messages."
                    )
        # Validate contradiction evidence
    for contradiction in brief.contradictions:
        for field_name, evidence in [
            ("original", contradiction.original_evidence),
            ("updated", contradiction.updated_evidence),
        ]:
            if not evidence or not _evidence_exists(evidence, source_messages):
                errors.append(
                    f"Invalid or missing {field_name} evidence for "
                    f"contradiction '{contradiction.topic}': '{evidence}'"
                )

    # Validate scope change evidence
    for change in brief.scope_changes:
        if change.new_evidence and not _evidence_exists(
            change.new_evidence, source_messages
        ):
            errors.append(
                f"Invalid new evidence for scope change "
                f"'{change.new_requirement}': '{change.new_evidence}'"
            )

        if change.original_evidence and not _evidence_exists(
            change.original_evidence, source_messages
        ):
            errors.append(
                f"Invalid original evidence for scope change "
                f"'{change.new_requirement}': '{change.original_evidence}'"
            )
    return errors


def sanitize_and_flag_brief(
    brief: ProjectBrief,
    source_messages: List[tuple[str, str]],
) -> ProjectBrief:
    """
    Deduplicate items, attribute each verified quotation to its exact source
    message, and flag/demote any requirement or constraint whose evidence
    cannot be verified verbatim.
    """
    warnings: List[str] = list(brief.validation_warnings)

    verified_confirmed: List[Requirement] = []
    demoted_unclear: List[Requirement] = []

    for item in brief.confirmed_requirements:
        source_label = _find_source_label(item.evidence, source_messages)
        if source_label:
            item.evidence_verified = True
            item.source_message = source_label
            verified_confirmed.append(item)
        else:
            item.evidence_verified = False
            reason = (
                "Missing evidence quotation."
                if not item.evidence
                else f"Quoted evidence '{item.evidence}' was not found verbatim in client messages."
            )
            warnings.append(
                f"Flagged '{item.requirement}' (moved from Confirmed to Unclear): {reason}"
            )
            demoted_unclear.append(
                Requirement(
                    requirement=item.requirement,
                    evidence=item.evidence or "[No verbatim evidence provided]",
                    explanation=f"[Unverified Evidence - Needs Confirmation] {item.explanation}",
                    evidence_verified=False,
                    source_message="Unverified",
                )
            )

    verified_unclear: List[Requirement] = []
    for item in brief.unclear_requirements:
        source_label = _find_source_label(item.evidence, source_messages)
        if source_label:
            item.evidence_verified = True
            item.source_message = source_label
            verified_unclear.append(item)
        else:
            item.evidence_verified = False
            if not item.evidence:
                warnings.append(
                    f"Unclear requirement '{item.requirement}' is missing a verbatim quotation."
                )
            else:
                warnings.append(
                    f"Unclear requirement '{item.requirement}' has unverified quotation '{item.evidence}'."
                )
            verified_unclear.append(
                Requirement(
                    requirement=item.requirement,
                    evidence=item.evidence or "[No verbatim evidence provided]",
                    explanation=item.explanation,
                    evidence_verified=False,
                    source_message="Unverified",
                )
            )

    for field_name, constraint in brief.constraints:
        if isinstance(constraint, ConstraintItem):
            if not constraint.value:
                constraint.value = "Not specified"
            if constraint.value.lower() != "not specified":
                source_label = _find_source_label(constraint.evidence, source_messages)
                if source_label:
                    constraint.source_message = source_label
                else:
                    constraint.source_message = "Unverified"
                    if not constraint.evidence:
                        warnings.append(
                            f"Constraint '{field_name}' ('{constraint.value}') is missing a verbatim quotation."
                        )
                    else:
                        warnings.append(
                            f"Constraint '{field_name}' quotation '{constraint.evidence}' "
                            "was not found verbatim in client messages."
                        )

    for c in brief.contradictions:
        if c.original_evidence and not _evidence_exists(c.original_evidence, source_messages):
            warnings.append(
                f"Contradiction '{c.topic}' original quotation '{c.original_evidence}' not found verbatim."
            )
        if c.updated_evidence and not _evidence_exists(c.updated_evidence, source_messages):
            warnings.append(
                f"Contradiction '{c.topic}' updated quotation '{c.updated_evidence}' not found verbatim."
            )

    for sc in brief.scope_changes:
        if sc.original_evidence and not _evidence_exists(sc.original_evidence, source_messages):
            warnings.append(
                f"Scope change '{sc.new_requirement}' original quotation '{sc.original_evidence}' not found verbatim."
            )
        if sc.new_evidence and not _evidence_exists(sc.new_evidence, source_messages):
            warnings.append(
                f"Scope change '{sc.new_requirement}' update quotation '{sc.new_evidence}' not found verbatim."
            )

    brief.confirmed_requirements = _deduplicate_requirements(verified_confirmed)
    brief.unclear_requirements = _deduplicate_requirements(verified_unclear + demoted_unclear)
    brief.missing_decisions = _deduplicate_strings(brief.missing_decisions)
    brief.client_questions = _deduplicate_questions(brief.client_questions)
    brief.validation_warnings = _deduplicate_strings(warnings)
    return brief
