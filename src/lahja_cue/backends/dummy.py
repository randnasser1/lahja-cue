"""Deterministic fake model for tests and dry runs. Picks a seeded-random letter or says 'I don't know'."""
from __future__ import annotations

import hashlib


class DummyBackend:
    batch_size = 4

    def __init__(self, name: str = "dummy", seed: int = 0):
        self.name, self.seed = name, seed

    def generate(self, requests: list[tuple[str, str, int]]) -> list[str]:
        outs = []
        for system, user, _ in requests:
            letters = [line[0] for line in user.splitlines() if len(line) > 2 and line[1:3] == ". " and line[0] in "ABCDEFGH"]
            h = int(hashlib.sha256(f"{self.seed}|{system}|{user}".encode()).hexdigest(), 16)
            outs.append(letters[h % len(letters)] if letters else "لا أعرف")
        return outs
