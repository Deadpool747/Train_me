import asyncio
import hashlib
import json
import time
from typing import Any

import httpx

from app.core.config import settings


_cache: dict[str, tuple[float, str]] = {}


def llm_provider() -> str:
    return "huggingface"


def llm_enabled() -> bool:
    return bool(settings.hf_api_key and settings.hf_model)


def _cache_key(model: str, system_text: str, user_text: str) -> str:
    return hashlib.sha256(f"{model}|{system_text}|{user_text}".encode("utf-8")).hexdigest()


def _cache_get(key: str) -> str | None:
    row = _cache.get(key)
    if not row:
        return None

    expires_at, value = row
    if time.time() > expires_at:
        _cache.pop(key, None)
        return None
    return value


def _cache_set(key: str, value: str) -> None:
    _cache[key] = (time.time() + max(30, settings.hf_cache_ttl_seconds), value)


async def _hf_chat_completion(system_text: str, user_text: str, max_tokens: int) -> str | None:
    if not llm_enabled():
        return None

    key = _cache_key(settings.hf_model, system_text, user_text)
    cached = _cache_get(key)
    if cached:
        return cached

    url = f"{settings.hf_base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.hf_api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": settings.hf_model,
        "messages": [
            {"role": "system", "content": system_text},
            {"role": "user", "content": user_text},
        ],
        "temperature": 0.4,
        "max_tokens": max_tokens,
    }

    backoffs = [0.5, 1.2, 2.5]
    async with httpx.AsyncClient(timeout=max(10, settings.hf_timeout_seconds)) as client:
        for idx, backoff in enumerate(backoffs):
            try:
                response = await client.post(url, headers=headers, json=body)

                if response.status_code in (401, 403):
                    return None
                if response.status_code == 429 or response.status_code >= 500:
                    if idx < len(backoffs) - 1:
                        await asyncio.sleep(backoff)
                        continue
                    return None
                if response.status_code >= 400:
                    return None

                payload = response.json()
                choices = payload.get("choices", [])
                if not choices:
                    return None

                text = choices[0].get("message", {}).get("content")
                if isinstance(text, str) and text.strip():
                    cleaned = text.strip()
                    _cache_set(key, cleaned)
                    return cleaned
                return None

            except (httpx.TimeoutException, httpx.RequestError):
                if idx < len(backoffs) - 1:
                    await asyncio.sleep(backoff)
                    continue
                return None
            except Exception:
                return None

    return None


def _extract_json_object(raw_text: str) -> dict | None:
    if not raw_text:
        return None

    text = raw_text.strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass

    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        try:
            parsed = json.loads(text[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            return None
    return None


async def generate_scenario_mcq(
    age: int | None,
    gender: str | None,
    country: str | None,
    profession: str | None,
    goal: str,
    experience_level: str | None,
    stress_level: str | None,
    category: str,
    difficulty: int,
    context_hint: str,
) -> dict | None:
    system_text = (
        "You are a behavioral psychologist and decision-making expert. "
        "Return ONLY valid JSON with scenario, category, difficulty, options(4), correct_option, explanation."
    )

    user_text = f"""
Create one realistic scenario for a psychological training app.
User profile:
- age: {age or 'unspecified'}
- gender: {gender or 'unspecified'}
- country: {country or 'unspecified'}
- profession: {profession or 'unspecified'}
- goal: {goal}
- experience_level: {experience_level or 'unspecified'}
- stress_level: {stress_level or 'unspecified'}

Scenario category target: {category}
Difficulty target (1-5): {difficulty}
Context hint: {context_hint}

Output JSON schema:
{{
  "scenario": "3-5 lines",
  "category": "workplace|social|emotional|leadership",
  "difficulty": "easy|medium|hard",
  "options": [
    {{
      "id": "A",
      "text": "...",
      "traits": {{
        "emotional_intelligence": 0,
        "decision_making": 0,
        "communication": 0,
        "leadership": 0,
        "risk_awareness": 0,
        "self_control": 0
      }},
      "is_best": false,
      "reasoning": "..."
    }},
    {{"id":"B","text":"...","traits":{{"emotional_intelligence":0,"decision_making":0,"communication":0,"leadership":0,"risk_awareness":0,"self_control":0}},"is_best":false,"reasoning":"..."}},
    {{"id":"C","text":"...","traits":{{"emotional_intelligence":0,"decision_making":0,"communication":0,"leadership":0,"risk_awareness":0,"self_control":0}},"is_best":false,"reasoning":"..."}},
    {{"id":"D","text":"...","traits":{{"emotional_intelligence":0,"decision_making":0,"communication":0,"leadership":0,"risk_awareness":0,"self_control":0}},"is_best":false,"reasoning":"..."}}
  ],
  "correct_option": "A|B|C|D",
  "explanation": "practical explanation"
}}

Rules:
- Exactly 4 options.
- Exactly one option is_best=true.
- Trait values must be integers in range -2..+2.
- The scenario must explicitly include the user's profession and country context.
- Avoid harmful, biased, culturally insensitive content.
- Do not create extreme or unrealistic options.
- Keep content culturally appropriate for the user profile.
- No markdown.
"""

    raw = await _hf_chat_completion(system_text, user_text, max_tokens=900)
    parsed = _extract_json_object(raw or "")
    return parsed


async def generate_explanation_with_llm(
    scenario_category: str,
    scenario_text: str,
    option_text: str,
    free_text: str | None,
    retrieved_knowledge: list[dict[str, Any]],
) -> str | None:
    knowledge_lines = "\n".join(
        f"- {item.get('framework', 'framework')}: {item.get('text', '')}" for item in retrieved_knowledge[:4]
    )
    learner_reason = free_text or "No learner rationale provided."

    prompt = (
        "Write a concise explanation (max 90 words) for a psychological scenario training app. "
        "Explain why the response is strong or weak, and include one practical improvement suggestion. "
        "Do not diagnose or give unsafe advice.\n\n"
        f"Category: {scenario_category}\n"
        f"Scenario: {scenario_text}\n"
        f"Chosen option: {option_text}\n"
        f"Learner rationale: {learner_reason}\n"
        f"Knowledge snippets:\n{knowledge_lines}\n"
    )

    return await _hf_chat_completion(
        system_text="You are a safe, supportive behavioral coach.",
        user_text=prompt,
        max_tokens=180,
    )


async def generate_option_rewrite_with_llm(
    original_text: str,
    profile_context: dict[str, Any],
    focus_trait: str,
) -> str | None:
    prompt = json.dumps(
        {
            "task": "Rewrite one MCQ option in plain language while keeping the same behavioral intent.",
            "original_option": original_text,
            "profile": profile_context,
            "focus_trait": focus_trait,
            "constraints": [
                "Return only the rewritten option text.",
                "Keep meaning equivalent.",
                "No diagnosis.",
            ],
        }
    )

    return await _hf_chat_completion(
        system_text="You rewrite educational response options safely and clearly.",
        user_text=prompt,
        max_tokens=80,
    )
