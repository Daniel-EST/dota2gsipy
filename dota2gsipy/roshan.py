from dataclasses import dataclass
from typing import Self

from ._parsing import (
    Payload,
    get_bool,
    get_float,
    get_int,
    get_numbered,
    get_section,
)
from .position import Position


@dataclass(frozen=True, slots=True, kw_only=True)
class Roshan:
    """Roshan's state, sent while spectating."""

    position: Position = Position()
    yaw: int | None = None
    """The direction he faces, in degrees."""
    health: int | None = None
    max_health: int | None = None
    alive: bool | None = None
    spawn_phase: int | None = None
    phase_time_remaining: float | None = None
    items_drop: tuple[str, ...] = ()
    """Names of the items he will drop."""

    @classmethod
    def from_payload(cls, payload: Payload) -> Self:
        roshan = get_section(payload, "roshan")
        items = get_numbered(get_section(roshan, "items_drop"), "item")
        return cls(
            position=Position.from_payload(roshan),
            yaw=get_int(roshan, "yaw"),
            health=get_int(roshan, "health"),
            max_health=get_int(roshan, "max_health"),
            alive=get_bool(roshan, "alive"),
            spawn_phase=get_int(roshan, "spawn_phase"),
            phase_time_remaining=get_float(roshan, "phase_time_remaining"),
            items_drop=tuple(name for _, name in items if isinstance(name, str)),
        )
