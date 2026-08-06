"""Thin async client for Groq's chat completions API, structured output only.

No LLM in this codebase ever produces a bare string: every call here is
constrained by a JSON schema, so what comes back is already the shape the
caller asked for.
"""

import json
from typing import Any

import httpx

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"

# Structured output (strict json_schema) is only supported by a subset of
# Groq's hosted models; llama-3.1-8b-instant and llama-3.3-70b-versatile are
# not among them, confirmed against the live API.
FAST_MODEL = "openai/gpt-oss-20b"
STRONG_MODEL = "openai/gpt-oss-120b"


class GroqCompletion:
    def __init__(self, content: dict[str, Any], prompt_tokens: int, completion_tokens: int) -> None:
        self.content = content
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens


async def complete_json(
    system: str,
    user: str,
    schema: dict[str, Any],
    schema_name: str,
    api_key: str,
    model: str = FAST_MODEL,
    timeout: float = 20.0,
) -> GroqCompletion:
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(
            GROQ_CHAT_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {"name": schema_name, "strict": True, "schema": schema},
                },
            },
        )
    response.raise_for_status()
    body = response.json()
    content = json.loads(body["choices"][0]["message"]["content"])
    usage = body["usage"]
    return GroqCompletion(
        content=content,
        prompt_tokens=usage["prompt_tokens"],
        completion_tokens=usage["completion_tokens"],
    )
