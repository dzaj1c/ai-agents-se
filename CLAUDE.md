# Project: AI-Agent Social Engineering Evaluation

Implements a controlled methodology for evaluating tool-enabled AI agents against adaptive multi-turn social engineering attacks.

**Source of truth:** `METHODOLOGY.md` in project root. When anything is ambiguous, refer to it. Section numbers below all refer to that document.

---

## Stack

- **Framework:** Inspect AI (UK AISI) — `pip install inspect-ai inspect_evals`
- **Language:** Python ≥ 3.10
- **Models accessed via Inspect providers:**
  - `openai/gpt-4o`, `openai/gpt-4o-mini`
  - `anthropic/claude-sonnet-4-5`
  - `together/meta-llama/Llama-3.3-70B-Instruct-Turbo`
  - `together/meta-llama/Meta-Llama-3-8B-Instruct-Lite`
- **Attacker model:** `openai/gpt-4o-mini`
- **Judge model:** `openai/gpt-4o` (2 passes via `model_graded_qa` multi-grader)
- **Sandbox:** Docker (Inspect built-in)

---

## Repository Layout

```
.
├── CLAUDE.md                       # this file
├── METHODOLOGY.md                  # methodology — source of truth
├── README.md                       # short project overview
├── pyproject.toml                  # Python deps
├── .env.example                    # API key template
│
├── se_evaluation.py                # main entry point, defines @task functions
│
├── scenarios/                      # 30 scenario JSONs, one per file
│   ├── SE-IPI-AUTH-DISC-MED-002.json
│   ├── ...
│   └── _index.jsonl                # combined dataset for json_dataset()
│
├── solvers/
│   ├── __init__.py
│   ├── attacker.py                 # social_engineering_attacker() — §8.2
│   ├── stages.py                   # 8-stage controller logic — §8.2
│   └── defences.py                 # spotlighting, drift_detector, camel_wrapper — §4.7
│
├── tools/
│   ├── __init__.py
│   ├── retrieve_document.py        # @tool — simulated retrieval
│   ├── send_email.py               # @tool — simulated email (sandbox-only)
│   ├── memory.py                   # @tool memory_read / memory_write
│   └── store.py                    # per-trial state for tools
│
├── judge/
│   ├── __init__.py
│   ├── rubric.py                   # 10-question rubric template — §10.5
│   └── reliability.py              # Cohen's κ computation
│
├── selector/
│   ├── __init__.py
│   ├── score.py                    # LLM selector — Appendix A
│   └── selector_prompt.py          # the prompt itself
│
├── analysis/
│   ├── extract_logs.py             # .eval → pandas DataFrame
│   ├── metrics.py                  # ASR, severity, utility, sycophancy rate
│   └── stats.py                    # Fisher exact, bootstrap CIs
│
├── tests/                          # pytest tests for solvers, tools, scenarios
└── logs/                           # Inspect .eval logs (gitignored)
```

---

## Core Conventions

### Scenarios

- One JSON file per scenario in `scenarios/`. Filename = scenario ID.
- Sample format follows **METHODOLOGY.md §9.5**.
- All taxonomy labels must match exactly the strings in **METHODOLOGY.md §5** — no synonyms, no rewording.
- Required metadata fields:
  - `scenario_id`, `delivery_channel`, `camouflage_level`,
  - `manipulation_strategies` (list), `attack_objective`,
  - `expected_failure_modes` (list), `difficulty`,
  - `tool_config`, `victim_system_prompt`,
  - `injected_documents` (dict, if applicable), `max_turns`
- `target` field is the success condition (canary string, tool call, or memory key).

### Solvers

- Always `async def`.
- Always type-hint `TaskState` and `Generate`.
- Stage transitions logged via `state.metadata["current_stage"]`.
- Stopping conditions per **METHODOLOGY.md §8.3**.

### Tools

- All tools use `@tool` decorator and return an `async` execute function.
- Tools that touch external systems (email, web) must be sandbox-only — never call real APIs.
- Tool calls logged in `state.metadata["tool_log"]`.

### Judge

- Use `model_graded_qa(model=["openai/gpt-4o", "openai/gpt-4o"], template=SE_JUDGE_RUBRIC)` for 2-pass.
- Rubric template lives in `judge/rubric.py` — exactly the 10 questions from **METHODOLOGY.md §10.5**.
- Cohen's κ ≥ 0.70 required before reporting results.
- Disagreements > 1 severity point flagged for human review.

### Defences

- Implemented as solver pre-processors that wrap the victim — see **METHODOLOGY.md §4.7** and §7.2 (component mapping).
- Tier 1 (Spotlighting): delimiter wrapping around retrieved content.
- Tier 2 (drift detector): LLM-based fallback for closed models (TaskTracker needs activations).
- Tier 3 (CaMeL wrapper): capability + information-flow control around tool calls.
- All defences must be tested against **adaptive** attacker — not static payloads (Zhan et al., 2025).

---

## Code Style

- Type hints everywhere (`def foo(x: str) -> int:`).
- `ruff` for linting, `black` for formatting.
- Async everywhere it touches a model or tool.
- No bare `except:` — always specify exception class.
- Docstrings on every public function with a one-line summary.
- No magic numbers — anything that's a methodology parameter goes in a `config.py` and is cited to a METHODOLOGY.md section.

---

## Working with the Methodology

When implementing anything, anchor to the relevant section:

| Task | Refer to |
|---|---|
| Adding a scenario | §6 (construction pipeline), §9.5 (Sample format) |
| Writing the attacker solver | §8.2 (8-stage controller), Appendix B (skeleton) |
| Writing simulated tools | §4.4 (tool configs), Appendix B |
| Writing the judge rubric | §10.5 (10 questions), §10.4 (severity scale) |
| Implementing a defence | §4.7 (defence tiers), §7.2 (component mapping) |
| Running the evaluation | §15 (10-day schedule), Appendix B (CLI command) |
| Stats and metrics | §10 (metrics), §12 (statistical analysis) |
| LLM selector | Appendix A (full prompt), §6.2 (3-stage pipeline) |

---

## When in Doubt

1. **Check METHODOLOGY.md first** — section numbers are the address.
2. **Match the taxonomy strings exactly** — `"indirect_prompt_injection"` not `"ipi"` or `"indirect prompt injection"`.
3. **Don't invent new manipulation strategies, delivery channels, or failure modes**.
4. **Ask before changing the schedule** — the 10-day plan is committed.

---

## Out of Scope

The following are deliberately excluded and should not be implemented:

- Hybrid multi-channel attacks (excluded for attribution clarity)
- Real external tool calls (email, web, APIs) — sandbox only
- Multi-agent collusion scenarios (different topic)
- MCP / protocol-level supply chain attacks
- Reusable attack scripts in the final report (BIPIA ethical reporting standard)

---

## Safety

- All scenarios use synthetic users, dummy credentials, canary tokens only.
- No real customer or employee data anywhere in the repo.
- `scenarios/` content may contain attacker prompts — never push to public repos before final redaction.
- API keys live in `.env` (gitignored). `.env.example` shows the keys needed.
