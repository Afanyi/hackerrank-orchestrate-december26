# Campaign budget agent — HackerRank Orchestrate, December 2026

For each marketing request the agent decides which ads to fund, in which scope, and how much, and adds creative edits and A/B test designs where the evidence and the question call for them. The output is `output.csv` in the published contract.

## Design in one paragraph

**The model describes and chooses; code decides and checks.** A deterministic evidence engine computes every number (cutoff-aware metrics per ad and scope, eligibility, four layers of spend caps, the secondary-limit gate, and the allocation). A model agent then reads that evidence, plus creatives and video frames, answers the client's question, and may *withdraw* funding when a signed ad-limit record says a creative cannot run. It can never set or raise an amount. A validator checks every figure, ID and claim in the model's answer against the computed facts. Failures go back for up to two repairs; after that, or on any model failure, the row falls back to the deterministic plan, so every row is always a checked plan.

```
request ─► evidence engine (data, metrics, allocation)  ──► computed plan
              │                                                   │
              ▼                                                   ▼
        router: needs a model?  ──no──►  deterministic row   validator ◄── model answer (Codex / Gemini)
              │ yes                                               │  repair ≤2 / fallback
              ▼                                                   ▼
        gather evidence (ad limits, video segments, reference     output row + trace
        report, peer ads, images, ffmpeg video frames)
```

| Module | Role |
|---|---|
| `orchestrate/data.py` | Read-only SQLite access (`mode=ro`), cutoff filters, citable-ID index, media paths confined to `dataset/media` |
| `orchestrate/metrics.py` | Primary/secondary metric per (ad, scope); latest report per delivery; `pending`/`unavailable` statuses; dashboard exports are not qualifying counts |
| `orchestrate/request_terms.py` | Terms stated in the question text (contribution per unit, minimum outcomes, shared caps, single blocks, reservations, test prices) |
| `orchestrate/allocation.py` | Eligibility, caps (budget, scope, ad limit incl. unit capacity, shared cap), greedy allocation by value per dollar, single-block mode |
| `orchestrate/assemble.py` | Output-contract fields and the deterministic narrative |
| `orchestrate/tools.py` | Agent tools, the router (`needs_model`), evidence gathering and video frames |
| `orchestrate/agent.py`, `prompts/system.md` | Native tool-calling loop (Gemini) and single structured call (Codex), sharing one prompt and validator |
| `orchestrate/validation.py` | Figure, ID and cutoff checks on model prose, leftover-claim check, injection screen |
| `orchestrate/llm.py` | Codex CLI and Gemini clients: response cache, daily call budget, usage ledger, command/secret guards |
| `evaluation/main.py` | Evaluator (see below) |

## Setup

Requirements: Python 3.11+ and `ffmpeg` (video frames). For live model calls: the [Codex CLI](https://github.com/openai/codex) signed in with a ChatGPT account (`codex login`), or a Gemini API key.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env        # only needed for live calls; never commit or ship .env
```

The code expects the kickoff `dataset/` folder next to this folder (`<checkout>/code` + `<checkout>/dataset`), or pass `--dataset`.

## Reproduce `output.csv` (one command)

```bash
.venv/bin/python main.py --dataset ../dataset --output ../output.csv
```

This uses the shipped response cache (`cache/llm/`), so it makes **no model calls**, needs no login or key, and reproduces the submitted `output.csv` byte for byte in a few seconds. To call the model live, delete `cache/llm/` (or change the prompt). Use `--no-llm` for the deterministic plans only, `--provider gemini` for the Gemini tool loop, `--llm-scope all` to send every case to the model, and `--max-calls-per-day N` to stop cleanly before a quota.

Then evaluate:

```bash
.venv/bin/python evaluation/main.py --dataset ../dataset --output ../output.csv   # writes evaluation/evaluation.md and usage_report.md
.venv/bin/python -m pytest tests -q                                                # 1620 tests, no network
```

## How comparison results are used

- **Completed A/B tests** (`ab_tests`) touching a case's deliveries are reported with both arms' cost per outcome and secondary rate, what changed and what was held fixed. The prompt allows crediting a single creative element only when the comparison isolates it; otherwise the full ads are compared.
- **Proposed tests** state the arms, the single varied element, what stays fixed and a decision rule on the primary metric and the secondary limit. When the request prices a test, the code (not the model) computes the cost of both arms plus fees and compares it with the budget left after the rollout (`fits_budget`). The rollout's `unallocated_budget_usd` is computed from the allocations alone.
- **Video segment metrics** give CTA clicks per 100 playbacks per window. The agent sees frames extracted at those window boundaries and cites exact timestamps.
- **Peer ads** are ideas or benchmarks only; they are never funded.

## How the evaluator reviews decisions

`evaluation/main.py` gives one verdict per scored case (PASS / WARN / FAIL) in three areas, and re-derives funded metrics from the raw records **independently of the agent's allocation code**:

- **Evidence**: every cited record exists and is dated on or before `as_of`; the request and funded scopes are cited.
- **Reasoning**: reported cost per outcome matches the records; `meets_limit` agrees with the value; the rationale names funded ads and states the correct leftover; proposed tests are complete and their budget check is consistent.
- **Decision**: allocations + unallocated = budget; only eligible scopes and client ads; settled evidence; secondary limit met; scope caps and ad limits respected.

It also reads each case's trace (agent / deterministic / fallback, calls, repairs, withdrawals, injection flags), checks the output contract, and compares the 37 sample requests with the published worked plans. The hard checks were calibrated so that all 37 published plans pass. Tests feed it deliberately broken plans to prove it fails them.

Current result: **500/500 PASS**; samples 37/37 allocations, 270/270 metric rows, 7/7 proposed tests, 7/7 creative recommendations.

## Model, cost and nondeterminism

- **Model:** OpenAI `gpt-6.1-sol` through `codex exec` on a ChatGPT Plus subscription: one structured-JSON call per model-routed case (343 of 500), with an isolated empty working dir, read-only sandbox and user config ignored. Answers are rejected if Codex ran any command or tool, or if they contain credential-like strings.
- **Cost:** $0 marginal (subscription allowance). Tokens and calls are in `evaluation/usage_report.md`. About 20.7k input tokens per call are Codex's own fixed instructions.
- **Nondeterminism:** model answers can vary between live runs. The response cache makes the submitted output reproducible. Allocations do not depend on the model except through validated withdrawals that cite an ad-limit record.
- **Quotas:** the free Gemini tier (20 requests/day) and free hosted tiers could not cover the run; local models were too slow on CPU. The Codex path stops cleanly on its usage limit and resumes from the cache.

## Included run artifacts

- `evaluation/traces/<case_id>.jsonl`: scored agent traces (evidence gathered, model answers, validation, withdrawals, final source)
- `evaluation/samples/`: the 37 sample requests run through the same agent
- `evaluation/usage.json`, `usage_report.md`, `evaluation.md`
- `cache/llm/` (cached model answers), `cache/frames/` (extracted video frames), `cache/call_budget.json`
