from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


@dataclass(frozen=True)
class MoneyNormalization:
    raw_value: str | None
    normalized_value: str | None
    numeric_value: str | None
    normalization_error: str | None
    applicable: bool
    numeric_applicable: bool


def _failure(raw: str | None, reason: str) -> MoneyNormalization:
    normalized = None if raw is None else " ".join(unicodedata.normalize("NFC", raw).split())
    return MoneyNormalization(raw, normalized, None, reason, raw is not None, False)


def normalize_cord_money(value: object) -> MoneyNormalization:
    if value is None or not str(value).strip():
        return _failure(None if value is None else str(value), "missing")
    raw = str(value).strip()
    string_normalized = " ".join(unicodedata.normalize("NFC", raw).split())
    cleaned = re.sub(r"^(?:rp|idr)\s*", "", raw, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*(?:rp|idr)$", "", cleaned, flags=re.IGNORECASE).strip()
    cleaned = cleaned.replace(" ", "")
    if not re.fullmatch(r"[+-]?[0-9][0-9.,]*", cleaned):
        return _failure(raw, "invalid_characters")

    sign = ""
    if cleaned[0] in "+-":
        sign, cleaned = cleaned[0], cleaned[1:]
    comma_count, dot_count = cleaned.count(","), cleaned.count(".")
    decimal_separator: str | None = None
    if comma_count and dot_count:
        decimal_separator = "," if cleaned.rfind(",") > cleaned.rfind(".") else "."
        if len(cleaned.rsplit(decimal_separator, 1)[1]) not in (1, 2):
            return _failure(raw, "ambiguous_mixed_separators")
    elif comma_count or dot_count:
        separator = "," if comma_count else "."
        parts = cleaned.split(separator)
        if len(parts) == 2 and len(parts[1]) in (1, 2):
            decimal_separator = separator
        elif all(len(group) == 3 for group in parts[1:]):
            return _failure(raw, "ambiguous_single_separator")
        else:
            return _failure(raw, "ambiguous_single_separator")

    if decimal_separator:
        thousands_separator = "." if decimal_separator == "," else ","
        canonical = cleaned.replace(thousands_separator, "").replace(decimal_separator, ".")
    else:
        canonical = cleaned.replace(",", "").replace(".", "")
    canonical = sign + canonical
    try:
        normalized = format(Decimal(canonical), "f")
    except InvalidOperation:
        return _failure(raw, "invalid_decimal")
    return MoneyNormalization(raw, string_normalized, normalized, None, True, True)
