"""Model backends. Each takes a list of (system, user, max_tokens) and returns a list of strings."""
from __future__ import annotations

from typing import Protocol


class Backend(Protocol):
    name: str
    batch_size: int

    def generate(self, requests: list[tuple[str, str, int]]) -> list[str]: ...


def make_backend(spec: dict, temperature: float = 0.0, seed: int = 0) -> Backend:
    kind = spec.get("backend")
    if kind == "ollama":
        from .ollama import OllamaBackend
        return OllamaBackend(spec["model"], host=spec.get("host", "http://localhost:11434"),
                             temperature=temperature, seed=seed, num_ctx=spec.get("num_ctx"))
    if kind == "hf":
        from .hf import HFBackend
        return HFBackend(spec["model"], load_in_4bit=spec.get("load_in_4bit", True),
                         trust_remote_code=spec.get("trust_remote_code", False),
                         batch_size=spec.get("batch_size", 8), temperature=temperature)
    if kind == "dummy":
        from .dummy import DummyBackend
        return DummyBackend(spec.get("model", "dummy"), seed=seed)
    raise ValueError(f"unknown backend {kind!r} (expected ollama | hf | dummy)")
