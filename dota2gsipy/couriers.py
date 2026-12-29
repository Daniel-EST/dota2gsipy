from dataclasses import dataclass
from typing import Self

from ._parsing import (
    Payload,
    get_bool,
    get_int,
    get_numbered_sections,
    get_section,
    get_str,
)
from .position import Position


@dataclass(frozen=True, slots=True, kw_only=True)
class CourierItem:
    """An item a courier is carrying."""

    name: str | None = None
    owner_id: int | None = None
    """The id of the player it belongs to."""

    @classmethod
    def from_payload(cls, item: Payload) -> Self:
        return cls(name=get_str(item, "name"), owner_id=get_int(item, "owner"))


@dataclass(frozen=True, slots=True, kw_only=True)
class Courier:
    """A player's courier, sent while spectating."""

    owner_id: int | None = None
    """The id of the player it belongs to."""
    position: Position = Position()
    yaw: int | None = None
    """The direction it faces, in degrees."""
    health: int | None = None
    max_health: int | None = None
    alive: bool | None = None
    respawn_time_remaining: int | None = None
    """Seconds left. 0 while alive."""
    flying_upgrade: bool | None = None
    shielded: bool | None = None
    boosted: bool | None = None
    items: tuple[CourierItem, ...] = ()

    @classmethod
    def from_payload(cls, courier: Payload) -> Self:
        items = get_numbered_sections(get_section(courier, "items"), "item")
        return cls(
            owner_id=get_int(courier, "owner"),
            position=Position.from_payload(courier),
            yaw=get_int(courier, "yaw"),
            health=get_int(courier, "health"),
            max_health=get_int(courier, "max_health"),
            alive=get_bool(courier, "alive"),
            respawn_time_remaining=get_int(courier, "respawn_time_remaining"),
            flying_upgrade=get_bool(courier, "flying_upgrade"),
            shielded=get_bool(courier, "shield"),
            boosted=get_bool(courier, "boost"),
            items=tuple(CourierItem.from_payload(item) for item in items),
        )


def couriers_from_payload(payload: Payload) -> tuple[Courier, ...]:
    couriers = get_numbered_sections(get_section(payload, "couriers"), "courier")
    return tuple(Courier.from_payload(courier) for courier in couriers)
