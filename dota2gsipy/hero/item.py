from dataclasses import dataclass
from typing import Self

from .._parsing import Payload, get_bool, get_int, get_str


@dataclass(frozen=True, slots=True, kw_only=True)
class Item:
    """An item slot. The game names an unused slot ``empty``."""

    name: str | None = None
    purchaser: int | None = None
    """The id of the player who bought it."""
    item_level: int | None = None
    contains_rune: str | None = None
    """The rune in a Bottle, or ``empty``."""
    can_cast: bool | None = None
    cooldown: int | None = None
    """Seconds left."""
    max_cooldown: int | None = None
    """Seconds the current cooldown started from."""
    passive: bool | None = None
    charges: int | None = None
    item_charges: int | None = None
    ability_charges: int | None = None
    max_charges: int | None = None
    charge_cooldown: int | None = None

    @property
    def is_empty(self) -> bool:
        return self.name is None or self.name == "empty"

    @classmethod
    def from_payload(cls, item: Payload) -> Self:
        return cls(
            name=get_str(item, "name"),
            purchaser=get_int(item, "purchaser"),
            item_level=get_int(item, "item_level"),
            contains_rune=get_str(item, "contains_rune"),
            can_cast=get_bool(item, "can_cast"),
            cooldown=get_int(item, "cooldown"),
            max_cooldown=get_int(item, "max_cooldown"),
            passive=get_bool(item, "passive"),
            charges=get_int(item, "charges"),
            item_charges=get_int(item, "item_charges"),
            ability_charges=get_int(item, "ability_charges"),
            max_charges=get_int(item, "max_charges"),
            charge_cooldown=get_int(item, "charge_cooldown"),
        )
