"""Client tối giản cho Ollama (HTTP, thư viện chuẩn) dùng cho M2 (LLM trên text layer) và M4.

Tái lập: temperature 0, seed cố định; đầu ra ép theo JSON schema (structured outputs của Ollama).
Mỗi lần gọi trả về nội dung + thống kê token/thời gian để runner ghi vào `_runtime.csv`.
"""
from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass, field

OLLAMA_HOST = os.environ.get("OLLAMA_HOST_URL", "http://localhost:11434")
SEED = 42


@dataclass
class ChatResult:
    content: str
    stats: dict = field(default_factory=dict)


class OllamaClient:
    def __init__(self, model: str, host: str = OLLAMA_HOST, timeout: float = 900.0):
        self.model = model
        self.host = host.rstrip("/")
        self.timeout = timeout

    def _post(self, path: str, payload: dict) -> dict:
        req = urllib.request.Request(
            self.host + path, json.dumps(payload).encode("utf-8"), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read())

    def chat(self, messages: list[dict], schema: dict | None = None, num_ctx: int = 8192) -> ChatResult:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "think": False,
            "keep_alive": "10m",
            "options": {"temperature": 0, "seed": SEED, "num_ctx": num_ctx},
        }
        if schema is not None:
            payload["format"] = schema
        r = self._post("/api/chat", payload)
        stats = {
            "prompt_tokens": r.get("prompt_eval_count"),
            "output_tokens": r.get("eval_count"),
            "load_s": round(r.get("load_duration", 0) / 1e9, 3),
            "prompt_s": round(r.get("prompt_eval_duration", 0) / 1e9, 3),
            "gen_s": round(r.get("eval_duration", 0) / 1e9, 3),
            "num_ctx": num_ctx,
            "done_reason": r.get("done_reason"),
            # > 0 nghĩa là model vẫn "suy nghĩ" dù think=false (gặp ở bản qwen3 hybrid) → tốn token, phải báo cáo
            "thinking_chars": len(r.get("message", {}).get("thinking") or ""),
        }
        return ChatResult(r["message"]["content"], stats)

    def info(self) -> dict:
        """Tên model, cỡ, bản lượng tử — lưu kèm kết quả để tái lập."""
        d = self._post("/api/show", {"model": self.model})
        det = d.get("details", {})
        return {
            "model": self.model,
            "parameter_size": det.get("parameter_size"),
            "quantization": det.get("quantization_level"),
            "family": det.get("family"),
            "ollama_version": self._get_version(),
        }

    def _get_version(self) -> str | None:
        try:
            with urllib.request.urlopen(self.host + "/api/version", timeout=10) as r:
                return json.loads(r.read()).get("version")
        except OSError:
            return None
