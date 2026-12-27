"""Local Ollama LLM client and runtime memory monitor.

Communicates strictly with the local Ollama HTTP daemon (127.0.0.1:11434).
Never connects to any external cloud LLM endpoint or paid API.
"""

from __future__ import annotations

import os
import re
import time
from typing import Dict, List, Optional

import psutil
import requests

from app.config import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OLLAMA_TIMEOUT_SECONDS,
)


def strip_thinking_tags(text: str) -> str:
    """Remove any <think>...</think> reasoning blocks if a model emits them."""
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    return cleaned.strip()


def get_memory_snapshot() -> Dict[str, object]:
    """Measure current application RSS memory and local Ollama process memory.

    Reporting them separately keeps benchmarks honest and transparent.
    """
    current_proc = psutil.Process(os.getpid())
    app_rss_mb = round(current_proc.memory_info().rss / (1024 * 1024), 1)

    ollama_rss_mb = 0.0
    ollama_pids: List[int] = []
    for proc in psutil.process_iter(["pid", "name", "cmdline", "memory_info"]):
        try:
            name = (proc.info.get("name") or "").lower()
            cmdline = " ".join(proc.info.get("cmdline") or []).lower()
            if "ollama" in name or ("ollama" in cmdline and "serve" in cmdline) or "ollama_llama_server" in name:
                mem = proc.info.get("memory_info")
                if mem is not None:
                    ollama_rss_mb += mem.rss / (1024 * 1024)
                    ollama_pids.append(int(proc.info["pid"]))
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    vm = psutil.virtual_memory()
    return {
        "app_rss_mb": app_rss_mb,
        "ollama_rss_mb": round(ollama_rss_mb, 1),
        "combined_rss_mb": round(app_rss_mb + ollama_rss_mb, 1),
        "ollama_pids": ollama_pids,
        "system_total_gb": round(vm.total / (1024 ** 3), 2),
        "system_used_percent": round(vm.percent, 1),
        "system_available_gb": round(vm.available / (1024 ** 3), 2),
    }


class OllamaManager:
    """Manages local LLM health checks, model verification, and chat inference."""

    def __init__(
        self,
        base_url: str = OLLAMA_BASE_URL,
        model_name: str = OLLAMA_MODEL,
        timeout_seconds: int = OLLAMA_TIMEOUT_SECONDS,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds

    def check_status(self) -> Dict[str, object]:
        """Inspect whether Ollama is reachable locally and whether the target model exists."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=5)
            resp.raise_for_status()
            payload = resp.json()
            models = payload.get("models") or []
            available_names = [m.get("name", "") for m in models]

            # Match exact tag (e.g., "qwen3:1.7b") or untagged base name.
            target_found = any(
                name == self.model_name or name.startswith(f"{self.model_name}-")
                for name in available_names
            )

            model_details: Optional[Dict[str, object]] = None
            for m in models:
                if m.get("name") == self.model_name:
                    details = m.get("details") or {}
                    model_details = {
                        "name": m.get("name"),
                        "size_mb": round((m.get("size") or 0) / (1024 * 1024), 1),
                        "parameter_size": details.get("parameter_size", "unknown"),
                        "quantization_level": details.get("quantization_level", "unknown"),
                        "family": details.get("family", "unknown"),
                    }
                    break

            return {
                "ollama_running": True,
                "base_url": self.base_url,
                "target_model": self.model_name,
                "model_available": target_found,
                "model_details": model_details,
                "available_models": available_names,
                "error": None if target_found else (
                    f"Model '{self.model_name}' is not downloaded yet. "
                    f"Run: ollama pull {self.model_name}"
                ),
            }
        except requests.exceptions.ConnectionError:
            return {
                "ollama_running": False,
                "base_url": self.base_url,
                "target_model": self.model_name,
                "model_available": False,
                "model_details": None,
                "available_models": [],
                "error": (
                    "Cannot connect to local Ollama server at "
                    f"{self.base_url}. Start it with: ollama serve"
                ),
            }
        except Exception as exc:
            return {
                "ollama_running": False,
                "base_url": self.base_url,
                "target_model": self.model_name,
                "model_available": False,
                "model_details": None,
                "available_models": [],
                "error": f"Ollama status check failed: {exc}",
            }

    def generate(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int = 512,
        num_ctx: int = 4096,
        disable_thinking: bool = True,
    ) -> Dict[str, object]:
        """Run local chat completion against Ollama `/api/chat`.

        Setting `think=False` for Qwen3 prevents long internal reasoning traces,
        keeping answers concise, fast, and easy to inspect on an 8 GB M3 MacBook Air.
        """
        status = self.check_status()
        if not status["ollama_running"]:
            raise RuntimeError(str(status["error"]))
        if not status["model_available"]:
            raise RuntimeError(str(status["error"]))

        payload: Dict[str, object] = {
            "model": self.model_name,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "num_ctx": num_ctx,
            },
        }
        if disable_thinking:
            payload["think"] = False

        start_time = time.perf_counter()
        try:
            resp = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout_seconds,
            )
            # If an older Ollama build rejects the `think` field, retry once without it.
            if resp.status_code == 400 and disable_thinking:
                payload.pop("think", None)
                resp = requests.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                    timeout=self.timeout_seconds,
                )
            resp.raise_for_status()
        except requests.exceptions.Timeout as exc:
            raise RuntimeError(
                f"Local LLM timed out after {self.timeout_seconds} seconds. "
                "Try reducing chunk size or closing memory-heavy apps."
            ) from exc
        except requests.exceptions.RequestException as exc:
            raise RuntimeError(f"Ollama inference request failed: {exc}") from exc

        elapsed_s = round(time.perf_counter() - start_time, 3)
        data = resp.json()
        raw_content = ((data.get("message") or {}).get("content") or "").strip()
        answer_text = strip_thinking_tags(raw_content)

        return {
            "answer": answer_text,
            "model": data.get("model", self.model_name),
            "llm_latency_s": elapsed_s,
            "prompt_eval_count": data.get("prompt_eval_count", 0),
            "eval_count": data.get("eval_count", 0),
            "total_duration_ms": round((data.get("total_duration") or 0) / 1e6, 1),
        }
