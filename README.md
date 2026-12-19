# 📋 BriefReady

**BriefReady** is an AI-powered project requirements analyst built with Streamlit and the Groq API. It turns vague or evolving client messages into structured, evidence-backed project briefs—separating confirmed requirements from ambiguities, missing decisions, contradictions, scope changes, and AI-suggested deliverables.

---

## ✨ Key Features

- **Strict Evidence-Based Requirement Classification**
  - **Confirmed Requirements:** Only explicitly requested features, constraints, and numerical estimates—each backed by a verbatim quotation and traced to its exact source (`Original Request` or `Client Update`).
  - **Unclear Requirements:** Identifies vague or subjective terms (e.g., *"modern"*, *"professional"*, *"load quickly"*) and explains what needs clarification.
  - **Missing Decisions:** Lists important unprovided decisions without inventing client commitments.
- **Deterministic Evidence Validation**
  - Validates every quotation in Python against the actual client messages using Pydantic models (`utils/validator.py`).
  - Automatically flags and demotes any unverified claims instead of presenting them as confirmed.
  - Performs semantic deduplication so overlapping requirements are not listed twice.
- **Mandatory Project Constraints Tracking**
  - Extracts budget and currency, original deadline, deadline extensions/updates, expected traffic, target audience, supported devices, required languages, preferred branding colours, existing assets, security requirements, user capacity, and technical limitations.
- **Sequential Client Update Workflow**
  - Paste follow-up client messages and click **🔄 Update Brief** to merge new details while preserving original requirements, constraints, and evidence quotations.
  - Detects **Contradictions** (e.g., timeline or budget changes) and **Scope Changes** (`Addition`, `Modification`, `Removal`) between the original scope and updates.
- **Separated Deliverables**
  - **Requested Deliverables:** Individual, actionable tasks explicitly requested by the client.
  - **Suggested Deliverables:** Optional AI recommendations clearly labelled as `[AI Suggestion]` and not client commitments.
- **Prioritized Client Questions**
  - Generates `High`, `Medium`, and `Low` priority questions for genuinely unresolved decisions, removing questions once answered.
- **Single Editable Brief with Copy & Export**
  - Edit the generated Markdown brief directly in one place, copy the latest edited text with **📋 Copy Brief**, or export it with **⬇️ Download Markdown**.

---

## 🛠️ Tech Stack

- **Python 3.13**
- **Streamlit** (UI)
- **Groq API** (`groq` SDK)
- **Pydantic** (structured output & evidence validation)
- **python-dotenv** (environment configuration)

---

## 📁 Project Structure

```text
BriefReady/
├── app.py                 # Streamlit UI, client update workflow, and brief editor/exporter
├── analyzer.py            # Groq API integration, prompts, and update merging logic
├── utils/
│   └── validator.py       # Pydantic schemas, semantic deduplication, and verbatim evidence validation
├── requirements.txt       # Python dependencies
└── .env                   # Local environment variables (not committed to Git)
```

---

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/sungjinwoo0001/BriefReady-AI
cd BriefReady-AI
```

### 2. Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root with your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key_here
# Optional: defaults to openai/gpt-oss-120b if omitted
GROQ_MODEL=openai/gpt-oss-120b
```

### 5. Run the application

```bash
streamlit run app.py
```

Or using the virtual environment directly on Windows:

```powershell
.\venv\Scripts\python.exe -m streamlit run app.py
```

---

## 🧪 Running Verification Checks

You can verify syntax compilation and the Streamlit UI / validator checks locally:

```powershell
.\venv\Scripts\python.exe -m py_compile app.py analyzer.py utils/validator.py
```

---

## 🔒 Security Note

Never commit your `.env` file or expose your `GROQ_API_KEY` in public repositories. Ensure `.env` is listed in `.gitignore`.
