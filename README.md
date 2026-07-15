# Career Navigator — AI Intern Technical Assignment

A small multi-agent web app: you answer a few questions about your interests,
skills, and work style, and three separate agents — a **Profile Analyst**, a
**Career Matcher**, and a **Critic / Verifier** — hand structured data to
each other to produce (and sanity-check) career guidance.

Built by Varun Goyal for the Leapath AI Intern assignment.

---

## 1. Stack and why

| Layer | Choice | Why |
|---|---|---|
| Backend | Python + FastAPI | My actual multi-agent experience (the Signity Solutions recruitment system referenced in the assignment) was in Python, and this assignment is specifically about demonstrating that same agent-orchestration thinking — so I wanted to reason about the orchestration in the language I actually built it in before, not translate it into Node on the fly. FastAPI's native support for streaming responses also made the live agent-status feature straightforward (see §5). |
| LLM | openrouter (`deepseek`) | This is the API key I had available. All three agents call the same `call_llm()` wrapper in `app/agents/llm_client.py`, so swapping providers later is a one-file change. |
| Frontend | React + TypeScript + Vite | Per the brief. |
| Database | MySQL (via SQLAlchemy + PyMySQL) | Per the brief's preferred stack. |
| Auth | Email + bcrypt-hashed password, single JWT access token | Kept intentionally minimal — no refresh flow, no email verification, per the brief's "keep it simple" guidance. |

---

## 2. Setup

You need Python 3.12+, Node 18+, and MySQL..

### 2.1 Database

```sql
CREATE DATABASE career_navigator;
```

### 2.2 Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8003
cp .env.example .env
# then edit .env:
#   DATABASE_URL   -> your MySQL connection string
#   OPENROUTER_API_KEY -> your OpenRouter API key
#  OPENROUTER_MODEL -> selected OpenRouter model
#   JWT_SECRET_KEY -> any long random string


```

Tables are created automatically on startup from the SQLAlchemy models
(`Base.metadata.create_all`) — no separate migration step needed for this
assignment's scope.

Backend runs at **http://localhost:8003**. Health check: `GET /api/health`.

### 2.3 Frontend

In a second terminal:

```bash
cd frontend
npm install
cp .env.example .env
# VITE_API_URL should already point to http://localhost:8003

npm run dev
```

Frontend runs at **http://localhost:5175**. Both servers must be running
simultaneously.

### 2.4 Getting in

There's no seeded test account — sign up from the app itself:
1. Open http://localhost:5175, you'll be redirected to `/signup`.
2. Any email + password (8+ characters) works; nothing is verified.

### 2.5 Running backend tests

```bash
cd backend
pytest
```

Covers the JSON-recovery logic (markdown-fenced JSON, prose-wrapped JSON,
unparseable garbage) and agent output validation against malformed/missing
fields.

---

## 3. How the three agents connect

```
raw form answers
      |
      v
+-------------------+  structured JSON   +-------------------+  structured JSON   +-------------------+
|  Profile Analyst    | ------------------> |  Career Matcher     | ------------------> |      Critic          |
|  (interprets raw     |  {interest_tags,    |  (proposes 3-5       |  {matches:[...]}    |  (re-checks each      |
|   answers only)       |   skill_tags, ...}  |   directions)         |                      |   match against the    |
+-------------------+                       +-------------------+                      |   ORIGINAL raw answers, |
                                                                                          |   not the Analyst's     |
                                                                                          |   interpretation)        |
                                                                                          +-------------------+
                                                                                                    |
                                                                                                    v
                                                                                        reconciliation step
                                                                                        (plain backend code, not
                                                                                         an LLM call) merges
                                                                                         Matcher + Critic into one
                                                                                         final, honest result
```

Each stage is a **separate module with its own system prompt** in
`backend/app/agents/` — `profile_analyst.py`, `career_matcher.py`,
`critic.py` — each calling the shared `llm_client.call_llm()` independently.
They are not three headers in one prompt: the Career Matcher's prompt
literally never sees the user's raw text, only the Profile Analyst's JSON
output, and the Critic's prompt receives the *raw answers again* alongside
the Matcher's output specifically so it can catch cases where the Profile
Analyst's interpretation itself drifted from what the user said — a
Matcher-only critic would just be re-checking the Analyst's assumptions
against themselves.

Every agent's raw LLM output is parsed via `agents/json_utils.py` (handles
the markdown-fence case, see §4) and then validated against a Pydantic
schema in `agents/schemas.py` before being passed downstream — an agent
that returns malformed or incomplete JSON never reaches the next agent.

`agents/orchestrator.py` runs the three agents in sequence as a Python
generator, yielding a progress event after each step
(`{"type": "status", "agent": "...", "state": "running"|"done", ...}`).
`routers/career_router.py` streams those events to the browser over
Server-Sent Events at `POST /api/career/analyze`, which is what drives the
live "which agent is working" trail in the UI — it's a genuine reflection
of three sequential backend calls, not a fake animated timer.

### Reconciling disagreement

The reconciliation step (`orchestrator._reconcile`, plain Python, not
another LLM call) is where "the Critic disagrees with the Matcher" is
handled visibly: for every match, the Critic returns a verdict —
`confirmed`, `revised` (with a corrected fit score), or `rejected`. All
three outcomes stay in the final results list; nothing is silently
discarded. `revised` and `rejected` matches are visually flagged in the UI
(amber/red badges, a "Critic's note" panel, and a banner at the top of the
results if *any* disagreement occurred), and rejected matches show
"not recommended" instead of a score rather than just disappearing.

---

## 4. Edge cases — what's handled, what isn't

**Handled:**
- **Markdown-fenced JSON** (an agent wraps its output in ` ```json ... ``` `):
  `agents/json_utils.strip_code_fences()` strips it before parsing. Covered
  by `tests/test_agent_validation.py`.
- **Prose-wrapped JSON** (model adds a sentence before/after the object,
  fence or no fence): `extract_first_json_object()` does a balanced-brace
  scan to find the JSON even without a fence. Also covered by tests.
- **Invalid/incomplete JSON that survives parsing but fails the schema**
  (e.g. missing a required field, `fit_score` out of 0-100 range): caught
  by Pydantic validation in each agent module and surfaced as an SSE
  `error` event naming which agent failed — the pipeline stops rather than
  passing bad data to the next agent.
- **The Critic genuinely disagreeing** — see §3 above; never silently
  overwritten.
- **A Critic verdict that references a match title the Matcher didn't
  actually propose** (title mismatch): reconciliation treats any Matcher
  output the Critic didn't address as `"unverified"` rather than assuming
  it's fine, so it's still flagged to the user instead of silently passing
  through unchecked.
- **A failed pipeline run is still saved** (with an `error_message`, no
  `final_output`) so it shows up honestly in the user's history instead of
  vanishing.

**Not handled** (by design, given the assignment's scope):
- Retries/backoff on Gemini API failures — a failed call surfaces
  immediately as an error rather than silently retrying. For a real
  product I'd add at least one retry with backoff before giving up,
  especially for rate-limit errors.
- Rate limiting or per-user request throttling.
- Concurrent-request handling on a single submission (if a user opens two
  tabs and submits twice, both pipelines run independently — no locking).
- The Critic's own JSON could theoretically be internally inconsistent
  (e.g. `verdict: "confirmed"` but a hostile `note`) — I validate
  *structure*, not the semantic coherence of the LLM's reasoning.

---

## 5. The extra feature: push back + a version trail

Beyond the spec, the app lets you tell the agents your recommendations
missed the mark, and re-runs **only** the Career Matcher and Critic (the
Profile Analyst's output is reused, since your underlying profile didn't
change — only your reaction to the suggestions did). Your feedback is
injected directly into both agents' prompts.

I went a step further than "just re-run it": each re-run is stored as its
own `Submission` row linked to its parent via `parent_submission_id`, so
your history page shows an actual trail of how the recommendations evolved
across rounds of feedback, rather than overwriting the previous result.
Clicking into a past submission shows the feedback that produced it and
lets you push back again from there.

This pairs with the live agent-status trail (the waypoint UI shown while
the pipeline runs) — together they're meant to make a genuinely uncertain
user feel like they're steering an ongoing conversation with a reasoning
process they can see, not receiving a single opaque verdict.

---

## 6. AI tools used

- **Claude** (Anthropic) was used throughout: scaffolding the FastAPI
  project structure, writing the SSE streaming plumbing on both backend and
  frontend, the JSON-recovery/validation logic in `agents/json_utils.py`,
  the React components and design system, and drafting most of this
  README.
- I reviewed, adjusted, and can explain every part of the orchestration
  logic — in particular the reconciliation function in `orchestrator.py`,
  the SSE event framing in `career_router.py` and `api/client.ts`, and the
  agent prompt design — and expect to walk through it line-by-line in the
  follow-up conversation.

---

## 7. Where I got stuck

- Python environment and dependency issues: Initially, the project was running on Python 3.14, which caused compatibility issues with packages like pydantic-core. I migrated the backend environment to Python 3.12 and recreated the virtual environment to resolve dependency conflicts.
- OpenRouter LLM integration: The agent pipeline initially failed because the OpenRouter model configuration was incorrect. I debugged API requests, tested the OpenRouter endpoint separately, and updated the model configuration to use a supported model.
- Frontend–Backend connection issues: The React frontend was unable to communicate with the FastAPI backend due to incorrect API ports and CORS configuration. I fixed the API URL configuration and updated backend CORS settings.
- Environment configuration: Managing .env variables was challenging because the project initially used Gemini API variables while I migrated to OpenRouter. I updated the configuration layer and aligned backend settings with the new provider.
- Multi-agent workflow debugging: During agent execution, one of the agents stalled due to LLM API failures. I added isolated testing for the LLM layer and verified each agent's handoff flow individually.

---

## 8. Self-critique 

Looking back at the Multi-Agent AI Recruitment Assistant I built at Signity Solutions, one architectural decision I would change is the way I initially designed the communication between different agents. In the first version, each agent was responsible for completing its own task and passing the output directly to the next agent. For example, the Resume Screening Agent extracted candidate information, the Skill Matching Agent compared it with the job description, and the Ranking Agent generated the final score.

While this approach worked for the MVP, I realized that the agents were tightly dependent on each other's output format. A small change in one agent's response structure could affect the entire pipeline. If I rebuilt the system today, I would introduce a shared state object earlier. During development, I noticed that passing outputs directly between agents made debugging harder because I had to trace where a wrong recommendation was introduced

I would also improve observability from the beginning by adding better logging for each agent's input, output, execution time, and failures. During development, debugging LLM responses and API failures took significant time because understanding which agent caused the issue was difficult.

The system successfully demonstrated how multiple AI agents can collaborate for recruitment automation, but a more modular architecture with better state management and monitoring would make it easier to scale with additional features like interview analysis, recruiter feedback loops, and candidate communication agents.
