from dataclasses import dataclass
from typing import Self

from ._parsing import Payload, get_int


@dataclass(frozen=True, slots=True)
class Position:
    """A place on the map."""

    x: int | None = None
    y: int | None = None

    @classmethod
    def from_payload(cls, section: Payload) -> Self:
        return cls(get_int(section, "xpos"), get_int(section, "ypos"))
