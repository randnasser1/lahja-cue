"""Ollama backend (local CPU/GPU), using only the standard library."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request


class OllamaBackend:
    batch_size = 1

    def __init__(self, model: str, host: str = "http://localhost:11434", temperature: float = 0.0,
                 seed: int = 0, num_ctx: int | None = None, timeout: int = 600):
        # num_ctx: leave None. Any value different from the loaded runner's context makes
        # Ollama reload the model on every request (measured: +24-39 s per prompt on CPU).
        self.name, self.model, self.host = model, model, host.rstrip("/")
        self.temperature, self.seed, self.num_ctx, self.timeout = temperature, seed, num_ctx, timeout
        try:
            tags = self._request("GET", "/api/tags")
        except urllib.error.URLError as e:
            raise RuntimeError(f"Ollama is not reachable at {self.host}. Start it with `ollama serve`.") from e
        names = {m["name"] for m in tags.get("models", [])}
        if model not in names and f"{model}:latest" not in names:
            raise RuntimeError(f"Model {model!r} not pulled. Run `ollama pull {model}`. Available: {sorted(names)}")

    def _request(self, method: str, path: str, body: dict | None = None) -> dict:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(self.host + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def generate(self, requests: list[tuple[str, str, int]]) -> list[str]:
        outs = []
        for system, user, max_tokens in requests:
            body = {
                "model": self.model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "stream": False,
                "options": {"temperature": self.temperature, "seed": self.seed, "num_predict": max_tokens},
            }
            if self.num_ctx:
                body["options"]["num_ctx"] = self.num_ctx
            for attempt in range(3):
                try:
                    outs.append(self._request("POST", "/api/chat", body)["message"]["content"])
                    break
                except (urllib.error.URLError, TimeoutError, KeyError):
                    if attempt == 2:
                        raise
                    time.sleep(2 * (attempt + 1))
        return outs
