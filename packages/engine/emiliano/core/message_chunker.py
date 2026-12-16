from __future__ import annotations

import re
from typing import Callable, List

_SEPARATORS = re.compile(r"(\n\s*\n|\n|(?<=[.!?])\s+|\s+)")
_WORDS = re.compile(r"\S+\s*")


def _hard_split(text: str, count_tokens: Callable[[str], int], max_tokens: int) -> List[str]:
    parts: List[str] = []
    start = 0
    while start < len(text):
        low, high = start + 1, len(text)
        end = start + 1
        while low <= high:
            mid = (low + high) // 2
            if count_tokens(text[start:mid]) <= max_tokens:
                end = mid
                low = mid + 1
            else:
                high = mid - 1
        parts.append(text[start:end])
        start = end
    return parts


def _split_unit(text: str, count_tokens: Callable[[str], int], max_tokens: int) -> List[str]:
    parts: List[str] = []
    current = ""
    for word in _WORDS.findall(text):
        if count_tokens(word.strip()) > max_tokens:
            if current.strip():
                parts.append(current.strip())
                current = ""
            parts.extend(_hard_split(word.strip(), count_tokens, max_tokens))
            continue
        candidate = current + word
        if current.strip() and count_tokens(candidate.strip()) > max_tokens:
            parts.append(current.strip())
            current = word
        else:
            current = candidate
    if current.strip():
        parts.append(current.strip())
    return parts


def split_message(text: str, count_tokens: Callable[[str], int], max_tokens: int) -> List[str]:
    stripped = text.strip()
    if not stripped or max_tokens <= 0:
        return []
    if count_tokens(stripped) <= max_tokens:
        return [stripped]

    chunks: List[str] = []
    current = ""
    for unit in _SEPARATORS.split(text):
        if not unit:
            continue
        if count_tokens(unit.strip()) > max_tokens:
            if current.strip():
                chunks.append(current.strip())
                current = ""
            chunks.extend(_split_unit(unit, count_tokens, max_tokens))
            continue
        candidate = current + unit
        if current.strip() and count_tokens(candidate.strip()) > max_tokens:
            chunks.append(current.strip())
            current = unit.lstrip()
        else:
            current = candidate
    if current.strip():
        chunks.append(current.strip())
    return chunks


def labeled_chunks(text: str, count_tokens: Callable[[str], int], max_tokens: int) -> List[str]:
    parts = split_message(text, count_tokens, max_tokens)
    if len(parts) <= 1:
        return [text]
    total = len(parts)
    return [f"[Ingested part {index}/{total} of a long message]\n{part}" for index, part in enumerate(parts, 1)]


def chunk_limit(context_limit: int, reserve_tokens: int, safety_margin: float) -> int:
    reserve = min(reserve_tokens, context_limit // 4)
    effective = int(context_limit * safety_margin) - reserve
    return max(512, effective // 2)
