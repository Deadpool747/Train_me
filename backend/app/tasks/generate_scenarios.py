import json
from dataclasses import dataclass
from hashlib import sha256
from typing import Any


@dataclass
class GenerationConfig:
    category: str
    profession: str
    country: str
    difficulty: int
    count: int


def scenario_prompt(config: GenerationConfig) -> str:
    return f"""
Generate {config.count} JSON scenarios for behavioral training.
Category: {config.category}
Profession: {config.profession}
Country context: {config.country}
Difficulty: {config.difficulty}
Requirements:
- 120-180 words
- 4 options
- one best, one risky
- include rubric deltas for six traits
- no stereotypes, no clinical diagnosis, no illegal advice
Output: strict JSON array
""".strip()


def quality_score(item: dict[str, Any]) -> float:
    text_len = len(item.get("scenario_text", ""))
    has_options = len(item.get("options", [])) == 4
    has_traits = bool(item.get("trait_targets"))
    return round(min(1.0, (text_len / 180.0) * 0.4 + (0.3 if has_options else 0) + (0.3 if has_traits else 0)), 3)


def fingerprint(item: dict[str, Any]) -> str:
    base = (item.get("title", "") + "|" + item.get("scenario_text", "")).lower().strip()
    return sha256(base.encode("utf-8")).hexdigest()


def dedupe(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen = set()
    unique = []
    for i in items:
        fp = fingerprint(i)
        if fp in seen:
            continue
        seen.add(fp)
        unique.append(i)
    return unique


def validate(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    valid = []
    for i in items:
        if not i.get("title") or not i.get("scenario_text"):
            continue
        if len(i.get("options", [])) != 4:
            continue
        i["quality_score"] = quality_score(i)
        if i["quality_score"] < 0.65:
            continue
        valid.append(i)
    return valid


def save_jsonl(path: str, items: list[dict[str, Any]]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
