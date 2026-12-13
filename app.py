import json
import streamlit as st
import streamlit.components.v1 as components

from analyzer import analyze_request, update_brief
from utils.validator import ConstraintItem, ProjectBrief


st.set_page_config(
    page_title="BriefReady | AI Brief Reviewer",
    page_icon="📋",
    layout="wide"
)


# ---------- DESIGN ----------

st.markdown("""
<style>
.stApp {
    background: #0b1020;
    color: #f8fafc;
}

.block-container {
    max-width: 1150px;
    padding-top: 2rem;
}

h1, h2, h3 {
    color: #f8fafc;
}

p, label {
    color: #cbd5e1;
}

div.stButton > button {
    background: #7c3aed;
    color: white;
    border-radius: 9px;
    border: none;
    padding: 0.6rem 1.2rem;
    font-weight: 600;
}

div.stButton > button:hover {
    background: #6d28d9;
    color: white;
}
</style>
""", unsafe_allow_html=True)


CONSTRAINT_LABELS = [
    ("budget", "Budget & Currency"),
    ("original_deadline", "Original Deadline"),
    ("deadline_updates", "Possible Deadline Extension / Updates"),
    ("expected_traffic", "Expected Traffic / Users"),
    ("target_audience", "Target Audience"),
    ("supported_devices", "Supported Devices & Platforms"),
    ("required_languages", "Required Languages"),
    ("preferred_colors", "Preferred Branding Colours"),
    ("existing_assets", "Existing Branding Assets"),
    ("security", "Security Requirement"),
    ("user_capacity", "User Capacity / Concurrency"),
    ("technical_limitations", "Technical Limitations"),
    ("other_constraints", "Other Explicit Constraints"),
]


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
        line = f"- **{label}:** {item.value}"
        if item.previous_value:
            line += f" (Previous: {item.previous_value})"
        lines.append(line)
        if item.evidence:
            lines.append(f"  Evidence: \"{item.evidence}\"")
        if item.change_note:
            lines.append(f"  Change Note: {item.change_note}")

    lines.extend(["", "## Confirmed Requirements"])
    if brief.confirmed_requirements:
        for item in brief.confirmed_requirements:
            lines.extend([
                f"- {item.requirement}",
                f"  Evidence: \"{item.evidence}\"",
                f"  Explanation: {item.explanation}",
            ])
    else:
        lines.append("- None explicitly confirmed.")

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

    if brief.contradictions:
        lines.extend(["", "## Contradictions & Timeline/Budget Conflicts"])
        for c in brief.contradictions:
            lines.extend([
                f"- **{c.topic}** ({c.resolution_status})",
                f"  Original: {c.original_statement} (Evidence: \"{c.original_evidence}\")",
                f"  Updated: {c.updated_statement} (Evidence: \"{c.updated_evidence}\")",
                f"  Explanation: {c.explanation}",
            ])

    if brief.scope_changes:
        lines.extend(["", "## Scope Changes"])
        for sc in brief.scope_changes:
            approval = "Yes" if sc.approval_needed else "No"
            lines.extend([
                f"- **[{sc.change_type}] {sc.new_requirement}** (Client approval needed: {approval})",
                f"  Original Scope: {sc.original_scope}",
                f"  Evidence: Original \"{sc.original_evidence}\" | Update \"{sc.new_evidence}\"",
            ])
            if sc.explanation:
                lines.append(f"  Explanation: {sc.explanation}")

    lines.extend(["", "## Requested Deliverables"])
    if brief.requested_deliverables:
        for item in brief.requested_deliverables:
            lines.append(f"- [ ] {item.name}: {item.description}")
    else:
        lines.append("- None explicitly requested.")

    lines.extend([
        "",
        "## Suggested Deliverables (AI Recommendations - Not Client Commitments)",
    ])
    if brief.suggested_deliverables:
        for item in brief.suggested_deliverables:
            lines.append(f"- [ ] [AI Suggestion] {item.name}: {item.description}")
    else:
        lines.append("- None.")

    lines.extend(["", "## Questions for the Client"])
    if brief.client_questions:
        for item in brief.client_questions:
            lines.append(f"- {item.question} (Priority: {item.priority})")
    else:
        lines.append("- No open questions.")

    return "\n".join(lines)


# ---------- HEADER ----------

col1, col2 = st.columns([3, 1])

with col1:
    st.markdown("# 📋 BriefReady")
    st.caption(
        "Turn vague client requests into clear, actionable project briefs."
    )

with col2:
    st.markdown("### AI Powered")
    st.caption("Requirement Analysis")


st.divider()


# ---------- INPUT ----------

st.markdown("## Create a project brief")

st.write(
    "Paste the original client request below. "
    "BriefReady will analyze its requirements, constraints, and missing information."
)

client_request = st.text_area(
    "Original client request",
    key="original_request_input",
    height=200,
    placeholder=(
        "Example: Build a modern website quickly "
        "for our business. It should look professional "
        "and work on mobile."
    )
)

analyze_button = st.button(
    "✨ Analyze Client Request",
    use_container_width=True
)


# ---------- ANALYSIS ----------

def _clear_project_state() -> None:
    for key in list(st.session_state.keys()):
        if key in {
            "brief",
            "original_request",
            "update_history",
            "editable_brief",
            "client_update_input",
        } or key.startswith("requested_deliverable_") or key.startswith("suggested_deliverable_"):
            st.session_state.pop(key, None)


if analyze_button:
    if not client_request.strip():
        st.warning("Please enter a client request.")
    else:
        _clear_project_state()
        try:
            with st.spinner("Analyzing requirements with AI..."):
                brief = analyze_request(client_request)
                st.session_state["brief"] = brief
                st.session_state["original_request"] = client_request
                st.session_state["update_history"] = []
                st.session_state["editable_brief"] = None
        except Exception as error:
            st.error(str(error))


# ---------- CLIENT UPDATE WORKFLOW ----------

if "brief" in st.session_state:
    st.divider()
    st.markdown("## 🔄 Client Update")
    st.write(
        "Paste a follow-up message from the client to update the brief while "
        "preserving all original requirements, constraints, and evidence."
    )

    update_history = st.session_state.get("update_history", [])
    if st.session_state.pop("update_success", False):
        st.success("Client update applied while preserving existing context.")
    if update_history:
        st.caption(f"Client updates applied: {len(update_history)}")
        with st.expander("View applied client updates", expanded=False):
            for idx, msg in enumerate(update_history, 1):
                label = "Client Update" if idx == 1 else f"Client Update {idx}"
                st.markdown(f"**{label}:** {msg}")
    else:
        st.info("No client update applied yet.")

    client_update_text = st.text_area(
        "New client update message",
        key="client_update_input",
        height=130,
        placeholder=(
            "Example: We have decided to use Razorpay for online payments. "
            "We can extend the deadline to 45 days if required."
        )
    )

    update_brief_button = st.button(
        "🔄 Update Brief",
        use_container_width=True
    )

    if update_brief_button:
        if not client_update_text.strip():
            st.warning("Please enter a client update message.")
        else:
            try:
                with st.spinner("Merging client update with existing brief..."):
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
                    st.session_state["editable_brief"] = None
                    st.session_state["update_success"] = True
                st.rerun()
            except Exception as error:
                st.error(str(error))


# ---------- RESULTS ----------

if "brief" in st.session_state:
    brief: ProjectBrief = st.session_state["brief"]

    st.divider()
    st.markdown("# Analysis Results")

    if brief.validation_warnings:
        for warning in brief.validation_warnings:
            st.warning(warning)

    st.markdown("### Project Summary")
    st.info(brief.project_summary)

    # Summary metrics
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Confirmed", len(brief.confirmed_requirements))
    c2.metric("Unclear", len(brief.unclear_requirements))
    c3.metric("Missing", len(brief.missing_decisions))
    c4.metric("Contradictions", len(brief.contradictions))
    c5.metric("Scope Changes", len(brief.scope_changes))

    st.divider()

    # Project Constraints (Mandatory)
    st.markdown("## 📌 Project Constraints")
    for field_name, label in CONSTRAINT_LABELS:
        item: ConstraintItem = getattr(brief.constraints, field_name)
        with st.container():
            if item.value.lower() == "not specified":
                st.markdown(f"- **{label}:** Not specified")
            else:
                details = f"**{label}:** {item.value}"
                if item.previous_value:
                    details += f" _(Previous: {item.previous_value})_"
                st.markdown(f"- {details}")
                if item.evidence:
                    src = f" [{item.source_message}]" if item.source_message else ""
                    st.caption(f"Evidence{src}: \"{item.evidence}\"")
                if item.change_note:
                    st.caption(f"Change: {item.change_note}")

    st.divider()

    # Confirmed requirements
    st.markdown("## 🟢 Confirmed Requirements")
    if brief.confirmed_requirements:
        for index, item in enumerate(brief.confirmed_requirements, 1):
            with st.expander(f"{index}. {item.requirement}", expanded=True):
                st.write("**Evidence from client:**")
                st.success(item.evidence)
                if item.source_message:
                    st.caption(f"Source: {item.source_message}")
                st.write("**Explanation:**")
                st.write(item.explanation)
    else:
        st.info("No explicitly confirmed requirements found.")

    # Unclear requirements
    st.markdown("## 🟡 Unclear Requirements")
    if brief.unclear_requirements:
        for index, item in enumerate(brief.unclear_requirements, 1):
            with st.expander(f"{index}. {item.requirement}", expanded=True):
                st.write("**Original quotation:**")
                st.warning(item.evidence)
                if item.source_message:
                    st.caption(f"Source: {item.source_message}")
                st.write("**Why it is unclear:**")
                st.write(item.explanation)
    else:
        st.info("No unclear requirements identified.")

    # Missing decisions
    st.markdown("## 🔴 Missing Decisions")
    if brief.missing_decisions:
        for decision in brief.missing_decisions:
            st.markdown(f"- {decision}")
    else:
        st.info("No missing decisions identified.")

    # Contradictions
    st.divider()
    st.markdown("## ⚠️ Contradictions & Conflicts")
    if brief.contradictions:
        for index, c in enumerate(brief.contradictions, 1):
            with st.expander(
                f"{index}. {c.topic} — {c.resolution_status}",
                expanded=True
            ):
                st.write(f"**Original:** {c.original_statement}")
                if c.original_evidence:
                    st.caption(f"Original quotation: \"{c.original_evidence}\"")
                st.write(f"**Updated:** {c.updated_statement}")
                if c.updated_evidence:
                    st.caption(f"Updated quotation: \"{c.updated_evidence}\"")
                st.write(f"**Explanation:** {c.explanation}")
    else:
        st.info("No contradictions detected.")

    # Scope changes
    st.markdown("## 🔀 Scope Changes")
    has_updates = bool(st.session_state.get("update_history"))
    if not has_updates and not brief.scope_changes:
        st.info("Scope comparison unavailable: no previous project scope.")
    elif brief.scope_changes:
        for index, sc in enumerate(brief.scope_changes, 1):
            approval_text = "Approval needed" if sc.approval_needed else "No approval needed"
            with st.expander(
                f"{index}. [{sc.change_type}] {sc.new_requirement} ({approval_text})",
                expanded=True
            ):
                st.write(f"**Original scope:** {sc.original_scope}")
                if sc.original_evidence:
                    st.caption(f"Original quotation: \"{sc.original_evidence}\"")
                if sc.new_evidence:
                    st.caption(f"Update quotation: \"{sc.new_evidence}\"")
                if sc.explanation:
                    st.write(f"**Details:** {sc.explanation}")
    else:
        st.info("No scope changes detected compared to the previous project scope.")

    st.divider()

    # Deliverables
    st.markdown("## 📦 Deliverables")

    st.markdown("### A. Requested Deliverables")
    st.caption("Explicitly requested by the client.")
    if brief.requested_deliverables:
        for index, item in enumerate(brief.requested_deliverables):
            st.checkbox(
                f"**{item.name}** - {item.description}",
                key=f"requested_deliverable_{index}"
            )
    else:
        st.info("No deliverables were explicitly requested by the client.")

    st.markdown("### B. Suggested Deliverables (AI Recommendations)")
    st.caption(
        "Optional AI recommendations to help complete the project. "
        "Not client-confirmed commitments."
    )
    if brief.suggested_deliverables:
        for index, item in enumerate(brief.suggested_deliverables):
            st.checkbox(
                f"**[AI Suggestion] {item.name}** - {item.description}",
                key=f"suggested_deliverable_{index}"
            )
    else:
        st.info("No additional suggested deliverables.")

    st.divider()

    # Client questions
    st.markdown("## 💬 Questions for the Client")
    if brief.client_questions:
        for index, item in enumerate(brief.client_questions, 1):
            with st.expander(f"{index}. {item.question}", expanded=True):
                st.write("**Why ask this?**")
                st.write(item.reason)
                st.caption(f"Priority: {item.priority}")
    else:
        st.info("No open questions for the client.")

    st.divider()

    # Editable final brief (single brief, no duplicate preview)
    st.markdown("## 📝 Final Editable Brief")

    if st.session_state.get("editable_brief") is None:
        st.session_state["editable_brief"] = build_markdown_brief(brief)

    edited_brief = st.text_area(
        "Edit your final project brief",
        key="editable_brief",
        height=500
    )

    col_copy, col_download = st.columns(2)

    with col_copy:
        brief_json = json.dumps(edited_brief or "")
        components.html(
            f"""
            <style>
            body {{
                margin: 0;
                padding: 0;
                background: transparent;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            }}
            #copy-brief-btn {{
                width: 100%;
                background: #7c3aed;
                color: #ffffff;
                border: none;
                border-radius: 9px;
                padding: 0.58rem 1.2rem;
                font-size: 0.95rem;
                font-weight: 600;
                cursor: pointer;
                transition: background 0.15s ease;
            }}
            #copy-brief-btn:hover {{
                background: #6d28d9;
            }}
            </style>
            <button id="copy-brief-btn" type="button">📋 Copy Brief</button>
            <script>
            const fallbackText = {brief_json};
            const btn = document.getElementById("copy-brief-btn");

            function getLatestBriefText() {{
                try {{
                    const textarea = window.parent.document.querySelector(
                        'textarea[aria-label="Edit your final project brief"]'
                    );
                    if (textarea && typeof textarea.value === "string") {{
                        return textarea.value;
                    }}
                }} catch (err) {{}}
                return fallbackText;
            }}

            function fallbackCopy(text) {{
                const temp = document.createElement("textarea");
                temp.value = text;
                temp.style.position = "fixed";
                temp.style.opacity = "0";
                document.body.appendChild(temp);
                temp.focus();
                temp.select();
                document.execCommand("copy");
                document.body.removeChild(temp);
            }}

            btn.addEventListener("click", async () => {{
                const text = getLatestBriefText();
                try {{
                    if (navigator.clipboard && navigator.clipboard.writeText) {{
                        await navigator.clipboard.writeText(text);
                    }} else {{
                        fallbackCopy(text);
                    }}
                    btn.textContent = "✅ Copied!";
                    setTimeout(() => {{
                        btn.textContent = "📋 Copy Brief";
                    }}, 2000);
                }} catch (err) {{
                    fallbackCopy(text);
                    btn.textContent = "✅ Copied!";
                    setTimeout(() => {{
                        btn.textContent = "📋 Copy Brief";
                    }}, 2000);
                }}
            }});
            </script>
            """,
            height=48,
        )

    with col_download:
        st.download_button(
            "⬇️ Download Markdown",
            data=edited_brief,
            file_name="BriefReady_Project_Brief.md",
            mime="text/markdown",
            use_container_width=True
        )

    if st.button("Start a New Analysis"):
        _clear_project_state()
        st.session_state.pop("original_request_input", None)
        st.rerun()


st.divider()

st.caption(
    "BriefReady | AI-powered project requirement analysis"
)
