"""Hugging Face transformers backend for free GPUs (Kaggle T4/P100, Colab T4).

Needs the `hf` extra: pip install -e ".[hf]". Loads in 4-bit NF4 by default.
Greedy decoding, batched with left padding.
"""
from __future__ import annotations


class HFBackend:
    def __init__(self, model: str, load_in_4bit: bool = True, trust_remote_code: bool = False,
                 batch_size: int = 8, temperature: float = 0.0):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.name, self.batch_size, self.temperature = model, batch_size, temperature
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(model, trust_remote_code=trust_remote_code, padding_side="left")
        if self.tok.pad_token is None:
            self.tok.pad_token = self.tok.eos_token
        kwargs = {"trust_remote_code": trust_remote_code}
        if torch.cuda.is_available():
            kwargs["device_map"] = "auto"
            if load_in_4bit:
                from transformers import BitsAndBytesConfig
                kwargs["quantization_config"] = BitsAndBytesConfig(
                    load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)
            else:
                kwargs["torch_dtype"] = torch.float16
        else:  # CPU: only sensible for tiny models (smoke tests)
            kwargs["torch_dtype"] = torch.float32
        self.model = AutoModelForCausalLM.from_pretrained(model, **kwargs)
        self.model.eval()

    def _render(self, system: str, user: str) -> str:
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        if getattr(self.tok, "chat_template", None):
            try:
                return self.tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            except Exception:  # e.g. Gemma-2 rejects the system role: fold it into the user turn
                merged = [{"role": "user", "content": f"{system}\n\n{user}"}]
                return self.tok.apply_chat_template(merged, tokenize=False, add_generation_prompt=True)
        return f"{system}\n\n{user}\n\n"  # base models without a chat template

    def generate(self, requests: list[tuple[str, str, int]]) -> list[str]:
        torch = self.torch
        texts = [self._render(s, u) for s, u, _ in requests]
        max_new = max(m for _, _, m in requests)
        enc = self.tok(texts, return_tensors="pt", padding=True, add_special_tokens=False).to(self.model.device)
        with torch.inference_mode():
            out = self.model.generate(**enc, max_new_tokens=max_new, do_sample=False,
                                      pad_token_id=self.tok.pad_token_id)
        new = out[:, enc["input_ids"].shape[1]:]
        # requests in a batch may have different budgets: trim each to its own max_tokens
        return [self.tok.decode(ids[:m], skip_special_tokens=True).strip()
                for ids, (_, _, m) in zip(new, requests)]
