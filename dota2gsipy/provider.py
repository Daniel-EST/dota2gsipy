from dataclasses import dataclass
from typing import Self

from ._parsing import Payload, get_int, get_section, get_str


@dataclass(frozen=True, slots=True, kw_only=True)
class Provider:
    """The game client that sent the update."""

    name: str | None = None
    appid: int | None = None
    version: int | None = None
    timestamp: int | None = None

    @classmethod
    def from_payload(cls, payload: Payload) -> Self:
        provider = get_section(payload, "provider")
        return cls(
            name=get_str(provider, "name"),
            appid=get_int(provider, "appid"),
            version=get_int(provider, "version"),
            timestamp=get_int(provider, "timestamp"),
        )
