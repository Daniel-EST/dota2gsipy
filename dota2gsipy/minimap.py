from dataclasses import dataclass
from typing import Self

from ._parsing import (
    Payload,
    get_float,
    get_int,
    get_numbered_sections,
    get_section,
    get_str,
)
from .position import Position


@dataclass(frozen=True, slots=True, kw_only=True)
class MinimapElement:
    """An icon on the minimap."""

    position: Position = Position()
    yaw: int | None = None
    """The direction it faces, in degrees."""
    image: str | None = None
    """The icon, such as ``minimap_creep``."""
    name: str | None = None
    """Set for heroes, such as ``npc_dota_hero_axe``."""
    unit_name: str | None = None
    """Such as ``npc_dota_roshan``, or ``npc_dota_miniboss`` for the Tormentor."""
    team: int | None = None
    """2 is Radiant, 3 is Dire."""
    vision_range: int | None = None
    remaining_time: float | None = None
    """Seconds left, for temporary icons such as pings."""
    event_duration: float | None = None

    @classmethod
    def from_payload(cls, element: Payload) -> Self:
        return cls(
            position=Position.from_payload(element),
            yaw=get_int(element, "yaw"),
            image=get_str(element, "image"),
            name=get_str(element, "name"),
            unit_name=get_str(element, "unitname"),
            team=get_int(element, "team"),
            vision_range=get_int(element, "visionrange"),
            remaining_time=get_float(element, "remainingtime"),
            event_duration=get_float(element, "eventduration"),
        )


def minimap_from_payload(payload: Payload) -> tuple[MinimapElement, ...]:
    elements = get_numbered_sections(get_section(payload, "minimap"), "o")
    return tuple(MinimapElement.from_payload(element) for element in elements)
