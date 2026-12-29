import math
import re
from collections.abc import Mapping
from typing import Any

type Payload = Mapping[str, Any]


def get_section(payload: Payload, key: str) -> Payload:
    value = payload.get(key)
    return value if isinstance(value, dict) else {}


def get_str(section: Payload, key: str) -> str | None:
    value = section.get(key)
    if isinstance(value, str):
        return value
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    return None


def get_int(section: Payload, key: str) -> int | None:
    value = section.get(key)
    if isinstance(value, bool) or not isinstance(value, int | float | str):
        return None
    try:
        return int(value)
    except ValueError, OverflowError:
        return None


def get_signed(section: Payload, key: str) -> int | None:
    """The game sends some negative values as unsigned 32-bit numbers: -1 as 4294967295."""
    value = get_int(section, key)
    if value is not None and 2**31 <= value < 2**32:
        return value - 2**32
    return value


def get_float(section: Payload, key: str) -> float | None:
    value = section.get(key)
    if isinstance(value, bool) or not isinstance(value, int | float | str):
        return None
    try:
        number = float(value)
    except ValueError, OverflowError:
        return None
    return number if math.isfinite(number) else None


def get_bool(section: Payload, key: str) -> bool | None:
    value = section.get(key)
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    return None


def get_numbered(section: Payload, prefix: str, suffix: str = "") -> list[tuple[int, Any]]:
    """Return ``(N, value)`` for every key that is ``<prefix><N><suffix>``, ordered by N."""
    pattern = re.compile(rf"{re.escape(prefix)}([0-9]{{1,9}}){re.escape(suffix)}")
    matches = ((pattern.fullmatch(key), value) for key, value in section.items())
    found = [(int(match[1]), value) for match, value in matches if match]
    return sorted(found, key=lambda pair: pair[0])


def get_numbered_sections(section: Payload, prefix: str) -> list[Payload]:
    return [value for _, value in get_numbered(section, prefix) if isinstance(value, dict)]
