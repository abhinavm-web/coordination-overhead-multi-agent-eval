from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ModelResponse:
    content: str
    model_name: str
    model_provider: str
    model_version: str | None
    temperature: float
    max_tokens: int
    input_tokens: int
    output_tokens: int
    latency_seconds: float


class ModelClient(Protocol):
    def complete(self, prompt: str) -> ModelResponse:
        ...


class OfflineModelClient:
    def __init__(self, *, model_name: str = "deterministic-offline-runner", max_tokens: int = 2048) -> None:
        self.model_name = model_name
        self.max_tokens = max_tokens

    def complete(self, prompt: str) -> ModelResponse:
        start = time.monotonic()
        content = "offline_model_ack"
        return ModelResponse(
            content=content,
            model_name=self.model_name,
            model_provider="offline",
            model_version="v0.1",
            temperature=0.0,
            max_tokens=self.max_tokens,
            input_tokens=max(1, len(prompt.split())),
            output_tokens=max(1, len(content.split())),
            latency_seconds=round(time.monotonic() - start, 6) or 0.001,
        )


class GeminiModelClient:
    def __init__(
        self,
        *,
        model_name: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        api_key: str | None = None,
    ) -> None:
        self.model_name = model_name or os.getenv("MODEL_NAME", "gemini-1.5-pro")
        self.temperature = float(temperature if temperature is not None else os.getenv("TEMPERATURE", "0.0"))
        self.max_tokens = int(max_tokens if max_tokens is not None else os.getenv("MAX_TOKENS", "2048"))
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY is required for --model-provider gemini")
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError as exc:
            raise RuntimeError(
                "langchain-google-genai is required for --model-provider gemini. "
                "Install dependencies from requirements.txt."
            ) from exc
        self._client = ChatGoogleGenerativeAI(
            model=self.model_name,
            temperature=self.temperature,
            max_output_tokens=self.max_tokens,
            google_api_key=self.api_key,
        )

    def complete(self, prompt: str) -> ModelResponse:
        start = time.monotonic()
        response = self._client.invoke(prompt)
        latency = time.monotonic() - start
        content = getattr(response, "content", str(response))
        usage = getattr(response, "usage_metadata", None) or {}
        response_metadata = getattr(response, "response_metadata", None) or {}
        usage = usage or response_metadata.get("usage_metadata", {}) or response_metadata.get("token_usage", {})
        input_tokens = int(
            usage.get("input_tokens")
            or usage.get("prompt_token_count")
            or usage.get("prompt_tokens")
            or max(1, len(prompt.split()))
        )
        output_tokens = int(
            usage.get("output_tokens")
            or usage.get("candidates_token_count")
            or usage.get("completion_tokens")
            or max(1, len(str(content).split()))
        )
        return ModelResponse(
            content=str(content),
            model_name=self.model_name,
            model_provider="google",
            model_version=response_metadata.get("model_name") or self.model_name,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_seconds=round(latency, 6),
        )


def create_model_client(provider: str) -> ModelClient:
    if provider == "offline":
        return OfflineModelClient()
    if provider == "gemini":
        return GeminiModelClient()
    raise ValueError(f"Unknown model provider: {provider}")

