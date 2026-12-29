from dataclasses import dataclass
from typing import Self

from ._parsing import Payload, get_int, get_numbered, get_section


@dataclass(frozen=True, slots=True, kw_only=True)
class Wearable:
    """A cosmetic item a hero is wearing."""

    slot: int
    item_id: int | None = None
    """The game's number for the cosmetic item."""
    style: int | None = None

    @classmethod
    def from_payload(cls, wearables: Payload, slot: int) -> Self:
        return cls(
            slot=slot,
            item_id=get_int(wearables, f"wearable{slot}"),
            style=get_int(wearables, f"style{slot}"),
        )


def wearables_from_payload(payload: Payload) -> tuple[Wearable, ...]:
    return wearables_from_section(get_section(payload, "wearables"))


def wearables_from_section(wearables: Payload) -> tuple[Wearable, ...]:
    return tuple(
        Wearable.from_payload(wearables, slot) for slot, _ in get_numbered(wearables, "wearable")
    )
