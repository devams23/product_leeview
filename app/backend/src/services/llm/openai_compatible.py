"""Any OpenAI-compatible chat completions API: OpenAI, Groq, Together, DeepSeek, Ollama, LM Studio, ...

The user gives the base URL (ending before /chat/completions), a key and the model name.
"""
from typing import Any, AsyncIterator, Optional

from services.llm.base import LLMProvider
from services.llm.streaming import parse_sse_line

# OpenAI's reasoning models take max_completion_tokens and only their default temperature.
_REASONING_PREFIXES = ("o1", "o3", "o4", "gpt-5")


def _is_reasoning_model(model: str) -> bool:
    name = model.lower().rsplit("/", 1)[-1]
    return name.startswith(_REASONING_PREFIXES)


class OpenAICompatibleProvider(LLMProvider):
    def __init__(self, base_url: str, api_key: str, model: str):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.headers = {"Content-Type": "application/json"}
        if api_key:  # a local server (Ollama, LM Studio) may need no key
            self.headers["Authorization"] = f"Bearer {api_key}"

    @property
    def provider_name(self) -> str:
        return "openai_compatible"

    def _payload(self, messages: list[dict[str, str]], temperature: float, max_tokens: int) -> dict[str, Any]:
        payload: dict[str, Any] = {"model": self.model, "messages": messages}
        if _is_reasoning_model(self.model):
            payload["max_completion_tokens"] = max_tokens
        else:
            payload["max_tokens"] = max_tokens
            payload["temperature"] = temperature
        return payload

    async def generate(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        response_format: Optional[dict[str, Any]] = None,
        max_tokens: int = 1024,
    ) -> str:
        payload = self._payload(messages, temperature, max_tokens)
        if response_format:
            payload["response_format"] = response_format
        response = await self._http().post(f"{self.base_url}/chat/completions", headers=self.headers, json=payload)
        response.raise_for_status()
        data = response.json()
        self.record_usage(data.get("usage"))
        return data["choices"][0]["message"].get("content") or ""

    async def stream(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.6,
        max_tokens: int = 400,
    ) -> AsyncIterator[str]:
        payload = self._payload(messages, temperature, max_tokens)
        payload["stream"] = True
        payload["stream_options"] = {"include_usage": True}
        async with self._http().stream(
            "POST", f"{self.base_url}/chat/completions", headers=self.headers, json=payload
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                event = parse_sse_line(line)
                if event is None:
                    continue
                if event.get("usage"):
                    self.record_usage(event["usage"])
                choices = event.get("choices") or []
                content = (choices[0].get("delta") or {}).get("content") if choices else None
                if content:
                    yield content
