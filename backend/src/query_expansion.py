
import hashlib
import json
import os
import re
import uuid
from functools import lru_cache

import config as cfg
from llm import generate_text


EXPANSION_PROMPT = """You are a multilingual search query reformulation system.

Generate exactly {n} alternative search queries for the given question.

Rules:
1. Preserve the original meaning and information request.
2. Include English and Hindi alternative phrasings.
3. Do not answer the question.
4. Do not introduce possible answers, dates, numbers, names,
   formulas or factual claims absent from the original question.
5. Preserve numbers and entities already present in the question.
6. Do not generate duplicate queries.
7. Return only a valid JSON array of strings.

Question: {question}
"""


def _extract_json_array(text):
    text = text.strip()

    match = re.search(r"\[.*\]", text, flags=re.DOTALL)

    if match:
        text = match.group(0)

    return json.loads(text)


def parse_variants(text, question, n=cfg.NUM_QUERY_VARIANTS):
    variants = _extract_json_array(text)

    if not isinstance(variants, list):
        raise ValueError("Expansion response must be a JSON list")

    seen = {question.strip().casefold()}
    result = [question]

    for variant in variants:
        if len(result) >= n + 1:
            break

        if not isinstance(variant, str):
            continue

        variant = variant.strip()

        if not variant or len(variant) > 2000:
            continue

        if variant.casefold() in seen:
            continue

        seen.add(variant.casefold())
        result.append(variant)

    return result


def _cache_key(question, n):
    payload = {
        "question": question,
        "variant_count": n,
        "model": cfg.GEMINI_MODEL,
        "prompt": EXPANSION_PROMPT,
        "temperature": 0.0,
        "max_output_tokens": 512,
        "version": 2
    }

    serialized = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def _cache_path(question, n):
    return (
        cfg.QUERY_EXPANSION_CACHE_DIR
        / f"{_cache_key(question, n)}.json"
    )


def _read_cache(question, n):
    path = _cache_path(question, n)

    if not path.exists():
        return None

    try:
        data = json.loads(
            path.read_text(encoding="utf-8")
        )

        variants = data["variants"]

        if not isinstance(variants, list):
            return None

        if len(variants) != n + 1:
            return None

        if variants[0] != question:
            return None

        if not all(
            isinstance(v, str) and 0 < len(v.strip()) <= 2000
            for v in variants
        ):
            return None

        if len({v.strip().casefold() for v in variants}) != n + 1:
            return None

        if data.get("cache_key") != _cache_key(question, n):
            return None

        return variants

    except (OSError, ValueError, KeyError, TypeError):
        return None


def _write_cache(question, n, variants):
    path = _cache_path(question, n)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    data = {
        "cache_key": _cache_key(question, n),
        "question": question,
        "model": cfg.GEMINI_MODEL,
        "variant_count": n,
        "variants": variants
    }

    temporary = path.with_name(
        f"{path.stem}.{uuid.uuid4().hex}.tmp"
    )

    try:
        temporary.write_text(
            json.dumps(
                data,
                ensure_ascii=False,
                indent=2
            ),
            encoding="utf-8"
        )

        os.replace(temporary, path)

    finally:
        temporary.unlink(missing_ok=True)


@lru_cache(maxsize=512)
def _expanded(question, n):

    cached = _read_cache(question, n)

    if cached is not None:
        print("[expansion] Disk cache hit")
        return tuple(cached)

    if cfg.QUERY_EXPANSION_CACHE_ONLY:
        raise RuntimeError(
            "Required query expansion is missing from cache"
        )

    result = [question]
    seen = {question.strip().casefold()}

    for attempt in range(cfg.QUERY_EXPANSION_ATTEMPTS):

        remaining = n - (len(result) - 1)

        if remaining <= 0:
            break

        print(
            f"[expansion] Attempt "
            f"{attempt + 1}/{cfg.QUERY_EXPANSION_ATTEMPTS}; "
            f"requesting {remaining} alternatives"
        )

        prompt = EXPANSION_PROMPT.format(
            n=remaining,
            question=question
        )

        if len(result) > 1:
            existing = json.dumps(
                result,
                ensure_ascii=False
            )

            prompt += (
                "\n\nExisting queries:\n"
                + existing
                + "\nDo not repeat any existing query."
                + f"\nGenerate exactly {remaining} "
                + "additional unique alternatives."
            )

        text = generate_text(
            prompt,
            max_output_tokens=512,
            temperature=0.0
        )

        try:
            variants = parse_variants(
                text,
                question,
                n=remaining + len(result)
            )

        except (ValueError, TypeError):
            print("[expansion] Invalid response format")
            continue

        for variant in variants[1:]:

            key = variant.strip().casefold()

            if key in seen:
                continue

            seen.add(key)
            result.append(variant)

            if len(result) == n + 1:
                break

        print(
            f"[expansion] Collected "
            f"{len(result) - 1}/{n} alternatives"
        )

        if len(result) == n + 1:
            break

    if len(result) != n + 1:
        raise ValueError(
            f"Expected {n} alternatives, "
            f"received {len(result) - 1} "
            f"after {cfg.QUERY_EXPANSION_ATTEMPTS} attempts"
        )

    _write_cache(question, n, result)

    print("[expansion] Saved to persistent cache")

    return tuple(result)



def expand_query(
    question,
    n=cfg.NUM_QUERY_VARIANTS,
    strict=False,
    warnings=None
):
    if n == 0:
        return [question]

    try:
        return list(_expanded(question, n))

    except Exception as e:
        if strict:
            raise RuntimeError(
                f"Query expansion failed: {type(e).__name__}"
            ) from e

        if warnings is not None:
            warnings.append(
                "Query expansion unavailable; original query only."
            )

        return [question]
