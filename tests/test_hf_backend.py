"""Opt-in: downloads a 135M-parameter chat model (~270 MB) and runs it on CPU.

    RUN_HF_TESTS=1 pytest tests/test_hf_backend.py
Checks the code path Kaggle uses: chat template, left-padded batching, per-request token budgets.
"""
import os

import pytest

pytest.importorskip("transformers")
pytest.importorskip("torch")
pytestmark = pytest.mark.skipif(not os.environ.get("RUN_HF_TESTS"), reason="set RUN_HF_TESTS=1 to run")

TINY = "HuggingFaceTB/SmolLM2-135M-Instruct"


def test_hf_backend_batches_and_trims():
    from arabculture_eval.backends.hf import HFBackend

    b = HFBackend(TINY, load_in_4bit=False, batch_size=3)
    reqs = [("Reply with one letter only.", "Pick one:\nA. tea\nB. coffee", 4),
            ("أجب بإيجاز.", "ما عاصمة الأردن؟", 12),
            ("Be brief.", "Say hello.", 1)]
    outs = b.generate(reqs)
    assert len(outs) == 3 and all(isinstance(o, str) for o in outs)
    assert len(b.tok(outs[2], add_special_tokens=False)["input_ids"]) <= 1   # budget of 1 token respected

    # batching must not change greedy outputs
    single = [b.generate([r])[0] for r in reqs]
    assert single == outs
