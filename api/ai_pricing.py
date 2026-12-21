"""What the AI providers charge, in nano-dollars (USD 1e-9) per token.

Integers, so a budget total never drifts through rounding. One dollar per
million tokens is 1,000 nano-dollars per token.

Checked on 2026-12-21:
- Groq, on-demand list price: https://console.groq.com/docs/models
- Voyage, list price ignoring its free allowance:
  https://docs.voyageai.com/docs/pricing

Free plans and cached-input discounts are not applied. Usage is costed as if
it were billed in full, so the budget errs towards stopping early.
"""

NANO_USD_PER_USD = 1_000_000_000

# model: (input, output)
NANO_USD_PER_TOKEN = {
    "openai/gpt-oss-20b": (170, 360),
    "openai/gpt-oss-120b": (330, 710),
    "voyage-4-lite": (20, 0),
}


def cost_nano_usd(model: str, input_tokens: int, output_tokens: int) -> int:
    input_rate, output_rate = NANO_USD_PER_TOKEN[model]
    return input_tokens * input_rate + output_tokens * output_rate
