from dataclasses import dataclass
from typing import Self

from .._parsing import Payload, get_bool, get_int, get_str


@dataclass(frozen=True, slots=True, kw_only=True)
class Ability:
    """One of a hero's abilities."""

    name: str | None = None
    level: int | None = None
    can_cast: bool | None = None
    passive: bool | None = None
    ability_active: bool | None = None
    cooldown: int | None = None
    """Seconds left."""
    max_cooldown: int | None = None
    """Seconds the current cooldown started from."""
    ultimate: bool | None = None
    charges: int | None = None
    max_charges: int | None = None
    charge_cooldown: int | None = None
    """Seconds until the next charge."""

    @classmethod
    def from_payload(cls, ability: Payload) -> Self:
        return cls(
            name=get_str(ability, "name"),
            level=get_int(ability, "level"),
            can_cast=get_bool(ability, "can_cast"),
            passive=get_bool(ability, "passive"),
            ability_active=get_bool(ability, "ability_active"),
            cooldown=get_int(ability, "cooldown"),
            max_cooldown=get_int(ability, "max_cooldown"),
            ultimate=get_bool(ability, "ultimate"),
            charges=get_int(ability, "charges"),
            max_charges=get_int(ability, "max_charges"),
            charge_cooldown=get_int(ability, "charge_cooldown"),
        )
