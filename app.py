
import streamlit as st

from analyzer import analyze_request, update_brief
from utils.validator import ConstraintItem, ProjectBrief


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="BriefReady | AI Project Brief Analyzer",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# =========================================================
# DESIGN SYSTEM
# =========================================================

st.markdown("""
<style>

/* Main background */
.stApp {
    background: #000000 !important;
    color: #ffffff !important;
}

/* Remove Streamlit top white header */
header[data-testid="stHeader"],
.stAppHeader,
[data-testid="stToolbar"],
[data-testid="stDecoration"] {
    background: #000000 !important;
}

/* Main content */
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1200px;
}

/* Headings */
h1 {
    font-size: 42px !important;
    color: #ffffff !important;
}

h2 {
    font-size: 32px !important;
    color: #ffffff !important;
}

h3 {
    font-size: 25px !important;
    color: #ffffff !important;
}

/* Normal text and labels */
p, label, li, .stMarkdown {
    font-size: 19px !important;
    color: #ffffff !important;
}

/* =========================================
   NORMAL TEXT AREAS
   ========================================= */

.stTextArea textarea {
    background-color: #222222 !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-size: 20px !important;
    caret-color: #ffffff !important;
    border: 1px solid #666666 !important;
    border-radius: 8px !important;
    opacity: 1 !important;
}

/* Placeholder text */
.stTextArea textarea::placeholder {
    color: #aaaaaa !important;
    -webkit-text-fill-color: #aaaaaa !important;
    opacity: 1 !important;
}

/* Focused text area */
.stTextArea textarea:focus {
    border: 1px solid #aaaaaa !important;
    box-shadow: 0 0 0 1px #aaaaaa !important;
}

/* =========================================
   INPUT FIELDS
   ========================================= */

.stTextInput input {
    background-color: #222222 !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    font-size: 20px !important;
    border: 1px solid #666666 !important;
}

/* Input placeholders */
.stTextInput input::placeholder {
    color: #aaaaaa !important;
    -webkit-text-fill-color: #aaaaaa !important;
}

/* =========================================
   BUTTONS
   ========================================= */


/* BUTTONS */
.stButton button,
.stDownloadButton button {
    background-color: #2563eb !important;
    color: #ffffff !important;
    border: 1px solid #3b82f6 !important;
    border-radius: 10px !important;

    font-size: 19px !important;
    font-weight: 700 !important;

    padding: 12px 24px !important;
    min-height: 52px !important;

    width: 100% !important;
}

/* Force button text to remain visible */
.stButton button p,
.stDownloadButton button p,
.stButton button span,
.stDownloadButton button span {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

/* Hover effect */
.stButton button:hover,
.stDownloadButton button:hover {
    background-color: #1d4ed8 !important;
    border-color: #60a5fa !important;
}

/* Disabled buttons */
.stButton button:disabled,
.stDownloadButton button:disabled {
    background-color: #333333 !important;
    color: #aaaaaa !important;
}


/* =========================================
   METRICS
   ========================================= */

[data-testid="stMetricValue"] {
    font-size: 32px !important;
}

[data-testid="stMetricLabel"] {
    font-size: 18px !important;
}

/* =========================================
   EXPANDERS
   ========================================= */

[data-testid="stExpander"] {
    background-color: #111111 !important;
    border: 1px solid #444444 !important;
}

/* =========================================
   FIX ALL STREAMLIT NOTIFICATIONS
   ========================================= */

div[data-testid="stAlert"],
div[data-testid="stAlert"] > div,
div[role="alert"],
.stAlert {
    background: #1c1c1c !important;
    background-color: #1c1c1c !important;
    border: 1px solid #555555 !important;
    border-radius: 10px !important;
    opacity: 1 !important;
}

/* Force every notification element to use white text */
div[data-testid="stAlert"] *,
div[role="alert"] *,
.stAlert * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    opacity: 1 !important;
}

/* Keep notification icons visible */
div[data-testid="stAlert"] svg,
div[role="alert"] svg {
    opacity: 1 !important;
}

/* Notification text size */
div[data-testid="stAlert"] p,
div[role="alert"] p {
    font-size: 18px !important;
}

/* =========================================
   CHECKBOXES
   ========================================= */

.stCheckbox label {
    font-size: 19px !important;
    color: #ffffff !important;
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# CONSTANTS
# =========================================================

CONSTRAINT_LABELS = [
    ("budget", "Budget & Currency"),
    ("original_deadline", "Original Deadline"),
    ("deadline_updates", "Deadline Updates"),
    ("expected_traffic", "Expected Traffic / Users"),
    ("target_audience", "Target Audience"),
    ("supported_devices", "Supported Devices"),
    ("required_languages", "Required Languages"),
    ("preferred_colors", "Branding Colours"),
    ("existing_assets", "Existing Branding Assets"),
    ("security", "Security Requirements"),
    ("user_capacity", "User Capacity"),
    ("technical_limitations", "Technical Limitations"),
    ("other_constraints", "Other Constraints"),
]


# =========================================================
# MARKDOWN EXPORT
# =========================================================

def build_markdown_brief(brief: ProjectBrief) -> str:

    lines = [
        "# PROJECT BRIEF",
        "",
        "## Project Summary",
        brief.project_summary,
        "",
        "## Project Constraints",
    ]

    for field_name, label in CONSTRAINT_LABELS:
        item: ConstraintItem = getattr(brief.constraints, field_name)

        lines.append(f"- **{label}:** {item.value}")

        if item.previous_value:
            lines.append(f"  Previous value: {item.previous_value}")

        if item.evidence:
            lines.append(f"  Evidence: \"{item.evidence}\"")

        if item.change_note:
            lines.append(f"  Change: {item.change_note}")

    lines.extend(["", "## Confirmed Requirements"])

    if brief.confirmed_requirements:
        for item in brief.confirmed_requirements:
            lines.extend([
                f"- {item.requirement}",
                f"  Evidence: \"{item.evidence}\"",
                f"  Explanation: {item.explanation}",
            ])
    else:
        lines.append("- None identified.")

    lines.extend(["", "## Unclear Requirements"])

    if brief.unclear_requirements:
        for item in brief.unclear_requirements:
            lines.extend([
                f"- {item.requirement}",
                f"  Evidence: \"{item.evidence}\"",
                f"  Explanation: {item.explanation}",
            ])
    else:
        lines.append("- None identified.")

    lines.extend(["", "## Missing Decisions"])

    if brief.missing_decisions:
        for item in brief.missing_decisions:
            lines.append(f"- {item}")
    else:
        lines.append("- None identified.")

    lines.extend(["", "## Contradictions"])

    if brief.contradictions:
        for item in brief.contradictions:
            lines.extend([
                f"- **{item.topic}** ({item.resolution_status})",
                f"  Original: {item.original_statement}",
                f"  Original evidence: {item.original_evidence}",
                f"  Updated: {item.updated_statement}",
                f"  Updated evidence: {item.updated_evidence}",
                f"  Explanation: {item.explanation}",
            ])
    else:
        lines.append("- None detected.")

    lines.extend(["", "## Scope Changes"])

    if brief.scope_changes:
        for item in brief.scope_changes:
            lines.extend([
                f"- **[{item.change_type}] {item.new_requirement}**",
                f"  Original scope: {item.original_scope}",
                f"  Original evidence: {item.original_evidence}",
                f"  New evidence: {item.new_evidence}",
                f"  Approval needed: {item.approval_needed}",
                f"  Explanation: {item.explanation}",
            ])
    else:
        lines.append("- None detected.")

    lines.extend(["", "## Requested Deliverables"])

    if brief.requested_deliverables:
        for item in brief.requested_deliverables:
            lines.append(f"- [ ] {item.name}: {item.description}")
    else:
        lines.append("- None explicitly requested.")

    lines.extend(["", "## Suggested Deliverables"])

    if brief.suggested_deliverables:
        for item in brief.suggested_deliverables:
            lines.append(
                f"- [ ] [AI Suggestion] {item.name}: {item.description}"
            )
    else:
        lines.append("- None.")

    lines.extend(["", "## Questions for the Client"])

    if brief.client_questions:
        for item in brief.client_questions:
            lines.append(
                f"- {item.question} (Priority: {item.priority})"
            )
    else:
        lines.append("- No open questions.")

    return "\n".join(lines)


# =========================================================
# SESSION STATE
# =========================================================

def clear_project_state():

    keys_to_remove = [
        "brief",
        "original_request",
        "update_history",
        "update_success",
        "deliverable_revision",
        "client_update_input",
    ]

    for key in keys_to_remove:
        st.session_state.pop(key, None)

    for key in list(st.session_state.keys()):
        if (
            key.startswith("requested_deliverable_")
            or key.startswith("suggested_deliverable_")
        ):
            st.session_state.pop(key, None)


# =========================================================
# HEADER
# =========================================================

st.markdown("""
<div class="hero">
    <div class="hero-title">📋 BriefReady</div>
    <div class="hero-subtitle">
        Turn vague client requests into clear, structured,
        actionable project briefs.
    </div>
</div>
""", unsafe_allow_html=True)

header_left, header_right = st.columns([3, 1])

with header_left:
    st.markdown("### AI-Powered Requirement Analysis")
    st.caption(
        "Understand client requirements, identify missing decisions, "
        "and track project changes."
    )

with header_right:
    st.markdown("### 🟢 Ready")
    st.caption("Brief analysis workspace")

st.divider()


# =========================================================
# ORIGINAL CLIENT REQUEST
# =========================================================

st.markdown(
    '<div class="section-label">01 / New Project</div>',
    unsafe_allow_html=True,
)

st.markdown("## Create a project brief")

st.write(
    "Paste the original message from your client. "
    "The AI will extract requirements, constraints, deliverables, "
    "and unanswered questions."
)

client_request = st.text_area(
    "Original client request",
    key="original_request_input",
    height=190,
    placeholder=(
        "Example: Build a modern website for our business. "
        "It should look professional, work on mobile, "
        "and support online payments. We need it completed "
        "within 30 days."
    ),
)

analyze_button = st.button(
    "✨ Analyze Client Request",
    use_container_width=True,
)

if analyze_button:

    if not client_request.strip():
        st.warning("Please enter a client request first.")

    else:
        clear_project_state()

        try:
            with st.spinner("Analyzing the client request..."):

                brief = analyze_request(client_request)

                st.session_state["brief"] = brief
                st.session_state["original_request"] = client_request
                st.session_state["update_history"] = []
                st.session_state["deliverable_revision"] = 0

            st.success("Project brief created successfully.")

        except Exception as error:
            st.error(f"Analysis failed: {error}")


# =========================================================
# CLIENT UPDATE WORKFLOW
# =========================================================

if "brief" in st.session_state:

    st.divider()

    st.markdown(
        '<div class="section-label">02 / Client Updates</div>',
        unsafe_allow_html=True,
    )

    st.markdown("## Update the project brief")

    st.write(
        "When the client sends new information, paste it below. "
        "BriefReady will compare it with the existing project brief."
    )

    update_history = st.session_state.get("update_history", [])

    if update_history:

        st.success(
            f"{len(update_history)} client update(s) have been applied."
        )

        with st.expander("View client update history"):

            for index, message in enumerate(update_history, 1):
                st.markdown(f"**Update {index}**")
                st.write(message)

    else:
        st.info("No client updates have been applied yet.")

    client_update_text = st.text_area(
        "New client update message",
        key="client_update_input",
        height=130,
        placeholder=(
            "Example: We have decided to use Razorpay for payments. "
            "We can extend the deadline to 45 days if required."
        ),
    )

    update_button = st.button(
        "🔄 Apply Client Update",
        use_container_width=True,
    )

    if update_button:

        if not client_update_text.strip():
            st.warning("Please enter a client update.")

        else:

            try:
                with st.spinner("Updating and comparing the project brief..."):

                    updated = update_brief(
                        existing_brief=st.session_state["brief"],
                        original_request=st.session_state["original_request"],
                        update_history=update_history,
                        new_update=client_update_text,
                    )

                    st.session_state["brief"] = updated

                    st.session_state["update_history"] = [
                        *update_history,
                        client_update_text,
                    ]

                    st.session_state["deliverable_revision"] = (
                        st.session_state.get("deliverable_revision", 0) + 1
                    )

                    st.session_state["update_success"] = True

                st.rerun()

            except Exception as error:
                st.error(f"Update failed: {error}")


# =========================================================
# RESULTS DASHBOARD
# =========================================================

if "brief" in st.session_state:

    brief: ProjectBrief = st.session_state["brief"]

    st.divider()

    st.markdown(
        '<div class="section-label">03 / Analysis</div>',
        unsafe_allow_html=True,
    )

    st.markdown("# Project Analysis")

    if st.session_state.pop("update_success", False):
        st.success("The project brief has been updated successfully.")

    if brief.validation_warnings:

        with st.expander("⚠️ Validation warnings", expanded=True):

            for warning in brief.validation_warnings:
                st.warning(warning)

    # PROJECT SUMMARY

    st.markdown("## Project Summary")
    st.info(brief.project_summary)

    # METRICS

    st.markdown("## Requirement Overview")

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Confirmed", len(brief.confirmed_requirements))
    c2.metric("Unclear", len(brief.unclear_requirements))
    c3.metric("Missing", len(brief.missing_decisions))
    c4.metric("Contradictions", len(brief.contradictions))
    c5.metric("Scope Changes", len(brief.scope_changes))

    st.divider()

    # PROJECT CONSTRAINTS

    st.markdown("## 📌 Project Constraints")

    constraint_columns = st.columns(2)

    for index, (field_name, label) in enumerate(CONSTRAINT_LABELS):

        item: ConstraintItem = getattr(brief.constraints, field_name)

        with constraint_columns[index % 2]:

            with st.container(border=True):

                st.markdown(f"**{label}**")
                st.write(item.value)

                if item.previous_value:
                    st.caption(f"Previous: {item.previous_value}")

                if item.evidence:
                    st.caption(f"Evidence: \"{item.evidence}\"")

                if item.change_note:
                    st.caption(f"Change: {item.change_note}")

    st.divider()

    # CONFIRMED REQUIREMENTS

    st.markdown("## 🟢 Confirmed Requirements")

    if brief.confirmed_requirements:

        for index, item in enumerate(brief.confirmed_requirements, 1):

            with st.expander(
                f"{index}. {item.requirement}",
                expanded=True,
            ):

                st.markdown("**Client evidence**")
                st.success(item.evidence)

                if item.source_message:
                    st.caption(f"Source: {item.source_message}")

                st.markdown("**Explanation**")
                st.write(item.explanation)

    else:
        st.info("No explicitly confirmed requirements identified.")

    # UNCLEAR REQUIREMENTS

    st.markdown("## 🟡 Unclear Requirements")

    if brief.unclear_requirements:

        for index, item in enumerate(brief.unclear_requirements, 1):

            with st.expander(
                f"{index}. {item.requirement}",
                expanded=True,
            ):

                st.markdown("**Original client quotation**")
                st.warning(item.evidence)

                if item.source_message:
                    st.caption(f"Source: {item.source_message}")

                st.markdown("**Why clarification is needed**")
                st.write(item.explanation)

    else:
        st.info("No unclear requirements identified.")

    # MISSING DECISIONS

    st.markdown("## 🔴 Missing Decisions")

    if brief.missing_decisions:

        for decision in brief.missing_decisions:
            st.markdown(f"- {decision}")

    else:
        st.success("No missing decisions identified.")

    st.divider()

    # CONTRADICTIONS

    st.markdown("## ⚠️ Contradictions & Conflicts")

    if brief.contradictions:

        for index, item in enumerate(brief.contradictions, 1):

            with st.expander(
                f"{index}. {item.topic} | {item.resolution_status}",
                expanded=True,
            ):

                st.markdown("**Original statement**")
                st.write(item.original_statement)

                if item.original_evidence:
                    st.caption(f"Original evidence: {item.original_evidence}")

                st.markdown("**Updated statement**")
                st.write(item.updated_statement)

                if item.updated_evidence:
                    st.caption(f"Updated evidence: {item.updated_evidence}")

                st.markdown("**Explanation**")
                st.write(item.explanation)

    else:
        st.success("No contradictions detected.")

    # SCOPE CHANGES

    st.markdown("## 🔀 Scope Changes")

    has_updates = bool(st.session_state.get("update_history"))

    if not has_updates and not brief.scope_changes:

        st.info(
            "Scope comparison will be available after the first client update."
        )

    elif brief.scope_changes:

        for index, item in enumerate(brief.scope_changes, 1):

            approval = (
                "Approval needed"
                if item.approval_needed
                else "No approval needed"
            )

            with st.expander(
                f"{index}. [{item.change_type}] {item.new_requirement}",
                expanded=True,
            ):

                st.markdown(f"**Approval:** {approval}")

                st.markdown("**Original scope**")
                st.write(item.original_scope)

                if item.original_evidence:
                    st.caption(f"Original evidence: {item.original_evidence}")

                if item.new_evidence:
                    st.caption(f"New evidence: {item.new_evidence}")

                if item.explanation:
                    st.markdown("**Explanation**")
                    st.write(item.explanation)

    else:
        st.success("No scope changes detected.")

    st.divider()

    # DELIVERABLES

    st.markdown(
        '<div class="section-label">04 / Project Tracking</div>',
        unsafe_allow_html=True,
    )

    st.markdown("## 📦 Deliverables")

    revision = st.session_state.get("deliverable_revision", 0)

    st.markdown("### Client-Requested Deliverables")
    st.caption("These were explicitly requested by the client.")

    if brief.requested_deliverables:

        for index, item in enumerate(brief.requested_deliverables):

            st.checkbox(
                f"**{item.name}** - {item.description}",
                key=f"requested_deliverable_{revision}_{index}",
            )

    else:
        st.info("No client-requested deliverables identified.")

    st.markdown("### AI-Suggested Deliverables")
    st.caption(
        "Optional recommendations. These are not client-confirmed commitments."
    )

    if brief.suggested_deliverables:

        for index, item in enumerate(brief.suggested_deliverables):

            st.checkbox(
                f"**{item.name}** - {item.description}",
                key=f"suggested_deliverable_{revision}_{index}",
            )

    else:
        st.info("No additional suggestions.")

    st.divider()

    # CLIENT QUESTIONS

    st.markdown("## 💬 Questions for the Client")

    if brief.client_questions:

        for index, item in enumerate(brief.client_questions, 1):

            with st.expander(
                f"{index}. {item.question}",
                expanded=True,
            ):

                st.write(item.reason)
                st.caption(f"Priority: {item.priority}")

    else:
        st.success("No open questions for the client.")

    st.divider()

    # EXPORT

    st.markdown(
        '<div class="section-label">05 / Export</div>',
        unsafe_allow_html=True,
    )

    st.markdown("## 📄 Export Project Brief")

    st.write(
        "Download the complete project brief, including requirements, "
        "constraints, contradictions, scope changes, and client questions."
    )

    markdown_brief = build_markdown_brief(brief)

    st.download_button(
        label="⬇️ Download Complete Project Brief",
        data=markdown_brief,
        file_name="BriefReady_Project_Brief.md",
        mime="text/markdown",
        use_container_width=True,
    )

    st.divider()

    if st.button("🆕 Start a New Project", use_container_width=True):

        clear_project_state()
        st.session_state.pop("original_request_input", None)
        st.rerun()


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.markdown(
    "<div style='text-align:center;color:#94a3b8;"
    "padding:15px;'>"
    "BriefReady · AI-Powered Project Requirement Analysis"
    "</div>",
    unsafe_allow_html=True,
)
