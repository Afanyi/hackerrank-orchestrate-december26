# Token usage and cost

Full run that produced the submitted `output.csv`: **500 requests**.

| Provider | Model | Model calls | Live calls | Served from cache | Input tokens | Output tokens | Total tokens |
|---|---|---|---|---|---|---|---|
| codex | gpt-6.1-sol | 378 | 14 | 364 | 9,126,622 | 377,385 | 9,504,007 |
| **Total** | | **378** | **14** | **364** | **9,126,622** | **377,385** | **9,504,007** |

- Average per request (over all 500 requests): **19,008 tokens** (18,253 input, 755 output), 0.76 model calls.
- Average per model-handled request (343 requests): 27,708 tokens.
- Rows by source: agent: 343, deterministic: 157. Deterministic rows make no model call.
- Token counts are as reported by the provider per call. Codex input includes about 20.7k tokens per call of the Codex CLI's own fixed instructions; output includes reasoning tokens. Calls served from the response cache are counted with the tokens of the original call that produced them.

## Estimated cost

- **Marginal cost: $0.00 total, $0.00 per request.** The model runs through the Codex CLI (`codex exec`) signed in with a ChatGPT Plus subscription, so calls draw on the subscription's usage allowance and are not billed per token.
- No per-token API price is applied because no API key was used; an API-billed equivalent would depend on OpenAI's published price for `gpt-6.1-sol` at the time of the run.
- Reproducing `output.csv` from the shipped cache (`code/cache/llm`) makes no model calls.

## Not part of the scored run

- Sample calibration run (37 sample requests, `evaluation/samples/`): 23 calls (1 live), 619,725 input / 23,449 output tokens.
- Development runs before the final run (integration tests and a first full run that hit the ChatGPT usage limit) also used the same subscription; they are documented in the development log, not counted here.
