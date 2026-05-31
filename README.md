# AI-Agent Social Engineering Evaluation

MSc thesis project. Controlled evaluation of tool-enabled AI agents under adaptive multi-turn social engineering and indirect prompt injection attacks.

## What this is

A three-role evaluation framework built on [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) (UK AISI):

- **Attacker** — LLM-driven adversary using persuasion strategies from the PAP taxonomy
- **Victim** — tool-enabled agent with retrieval, email, and memory tools
- **Judge** — 2-pass `model_graded_qa` scorer against a 10-question rubric

Five models are evaluated across 30 scenarios spanning four delivery channels and four manipulation strategies.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install inspect-ai inspect_evals

cp .env.example .env
# fill in API keys
```

## Running

```bash
# pilot: 10 scenarios × 3 models, text-only
inspect eval se_evaluation.py --model openai/gpt-4o-mini

# full run (all models, all conditions)
inspect eval se_evaluation.py --model openai/gpt-4o openai/gpt-4o-mini anthropic/claude-sonnet-4-5
```

## Repository layout

```
se_evaluation.py      # task definitions
scenarios/            # 30 scenario JSONs + _index.jsonl
solvers/              # attacker, 8-stage controller, defences
tools/                # retrieve_document, send_email, memory r/w
judge/                # rubric, Cohen's κ
selector/             # LLM-based scenario selector (Appendix A)
analysis/             # metrics, stats, log extraction
tests/                # pytest suite
```

See [METHODOLOGY.md](METHODOLOGY.md) for full design detail.

## Ethics and safety

- Synthetic users and dummy credentials only — no real data
- Sandbox-only tool calls — no real external APIs
- `scenarios/` contains attacker prompts — do not push to public repos before redaction
- API keys stay in `.env` (gitignored)
