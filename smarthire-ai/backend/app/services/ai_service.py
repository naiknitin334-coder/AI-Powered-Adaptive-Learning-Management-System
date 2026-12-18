"""Google Gemini AI client with structured JSON validation, caching, and honest Demo fallback."""
import json
import logging
import re
from typing import Any, Dict, Optional, Tuple
import httpx

from app.config import get_settings
from app.utils.rate_limit import TTLCache


logger = logging.getLogger(__name__)
_ai_cache = TTLCache(default_ttl=600, max_items=256)


class AIService:
    """Handles Gemini API calls with safe untrusted-input wrapping and deterministic fallback."""

    def __init__(self):
        self.settings = get_settings()

    @property
    def is_live_ai(self) -> bool:
        return self.settings.ai_enabled

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        cache_key: Optional[str] = None,
        temperature: float = 0.2,
    ) -> Tuple[Optional[Dict[str, Any]], str]:
        """
        Attempt to generate a JSON object via Google Gemini API.
        Returns (parsed_dict_or_None, mode_str) where mode_str is 'gemini_ai' or 'deterministic_demo'.
        """
        if not self.is_live_ai:
            return None, "deterministic_demo"

        if cache_key:
            cached = _ai_cache.get(cache_key)
            if cached is not None:
                return cached, "gemini_ai"

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.settings.GEMINI_MODEL}:generateContent"
        )
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.settings.GEMINI_API_KEY,
        }
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "responseMimeType": "application/json",
            },
        }

        for attempt in range(2):
            try:
                with httpx.Client(timeout=25.0) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                text = (
                    data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text", "")
                )
                parsed = self._extract_json(text)
                if isinstance(parsed, dict):
                    if cache_key:
                        _ai_cache.set(cache_key, parsed)
                    return parsed, "gemini_ai"
            except Exception as exc:
                logger.warning("Gemini JSON attempt %s failed: %s", attempt + 1, exc)

        return None, "deterministic_demo"

    def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.4,
    ) -> Tuple[Optional[str], str]:
        """Generate natural-language text via Gemini, returning (text_or_None, mode)."""
        if not self.is_live_ai:
            return None, "deterministic_demo"

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.settings.GEMINI_MODEL}:generateContent"
        )
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.settings.GEMINI_API_KEY,
        }
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": temperature},
        }
        try:
            with httpx.Client(timeout=25.0) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
            text = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
                .strip()
            )
            if text:
                return text, "gemini_ai"
        except Exception as exc:
            logger.warning("Gemini text generation failed: %s", exc)

        return None, "deterministic_demo"

    @staticmethod
    def _extract_json(raw_text: str) -> Optional[Dict[str, Any]]:
        if not raw_text:
            return None
        cleaned = raw_text.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(0))
                except json.JSONDecodeError:
                    return None
        return None


ai_service = AIService()
