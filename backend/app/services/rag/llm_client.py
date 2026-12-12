from typing import Any, Dict, Optional, Tuple

import httpx

from app.core.config import get_settings


class RuntimeLLMConfig:
    """In-memory runtime override initialized from environment variables."""

    def __init__(self) -> None:
        s = get_settings()
        self.llm_provider: str = s.LLM_PROVIDER
        self.openai_api_key: str = s.OPENAI_API_KEY
        self.openai_base_url: str = s.OPENAI_BASE_URL
        self.openai_model: str = s.OPENAI_MODEL
        self.gemini_api_key: str = s.GEMINI_API_KEY
        self.gemini_model: str = s.GEMINI_MODEL
        self.ollama_base_url: str = s.OLLAMA_BASE_URL
        self.ollama_model: str = s.OLLAMA_MODEL


_RUNTIME_CFG: Optional[RuntimeLLMConfig] = None


def get_runtime_llm_config() -> RuntimeLLMConfig:
    global _RUNTIME_CFG
    if _RUNTIME_CFG is None:
        _RUNTIME_CFG = RuntimeLLMConfig()
    return _RUNTIME_CFG


def generate_grounded_completion(system_prompt: str, user_prompt: str, temperature: float = 0.1) -> Tuple[Optional[str], str]:
    """Call configured LLM provider if available; return (None, 'local_grounded_fallback') when unavailable."""
    cfg = get_runtime_llm_config()
    provider = (cfg.llm_provider or "none").lower().strip()

    if provider == "openai" and cfg.openai_api_key:
        try:
            url = f"{cfg.openai_base_url.rstrip('/')}/chat/completions"
            headers = {"Authorization": f"Bearer {cfg.openai_api_key}", "Content-Type": "application/json"}
            payload = {
                "model": cfg.openai_model,
                "temperature": temperature,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            with httpx.Client(timeout=35.0) as client:
                resp = client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
                data = resp.json()
                content = data["choices"][0]["message"]["content"].strip()
                if content:
                    return content, f"openai:{cfg.openai_model}"
        except Exception:
            pass

    if provider == "gemini" and cfg.gemini_api_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{cfg.gemini_model}:generateContent?key={cfg.gemini_api_key}"
            payload = {
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {"temperature": temperature},
            }
            with httpx.Client(timeout=35.0) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                candidates = data.get("candidates") or []
                if candidates:
                    text = candidates[0]["content"]["parts"][0]["text"].strip()
                    if text:
                        return text, f"gemini:{cfg.gemini_model}"
        except Exception:
            pass

    if provider == "ollama" and cfg.ollama_base_url:
        try:
            url = f"{cfg.ollama_base_url.rstrip('/')}/api/chat"
            payload = {
                "model": cfg.ollama_model,
                "stream": False,
                "options": {"temperature": temperature},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            with httpx.Client(timeout=45.0) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = (data.get("message") or {}).get("content", "").strip()
                if text:
                    return text, f"ollama:{cfg.ollama_model}"
        except Exception:
            pass

    return None, "local_grounded_fallback"
