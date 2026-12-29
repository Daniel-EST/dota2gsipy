from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Self

from .._parsing import (
    Payload,
    get_bool,
    get_int,
    get_numbered_sections,
    get_section,
    get_str,
)
from ..position import Position
from .ability import Ability
from .item import Item


def _items(section: Payload, prefix: str) -> tuple[Item, ...]:
    return tuple(Item.from_payload(item) for item in get_numbered_sections(section, prefix))


def _permanent_buffs(hero: Payload) -> dict[str, int]:
    buffs = get_section(hero, "permanent_buffs")
    stacks = {name: get_int(get_section(buffs, name), "stack_count") for name in buffs}
    return {name: count for name, count in stacks.items() if count is not None}


@dataclass(frozen=True, slots=True, kw_only=True)
class Hero:
    """A player's hero, with its abilities and items."""

    id: int | None = None
    """The game's number for the hero."""
    name: str | None = None
    """Such as ``npc_dota_hero_axe``."""
    level: int | None = None
    experience: int | None = None
    """Total experience points."""
    alive: bool | None = None
    respawn_seconds: int | None = None
    """0 while alive."""
    buyback_cost: int | None = None
    buyback_cooldown: int | None = None
    health: int | None = None
    max_health: int | None = None
    health_percent: int | None = None
    """0 to 100."""
    mana: int | None = None
    max_mana: int | None = None
    mana_percent: int | None = None
    """0 to 100."""
    silenced: bool | None = None
    stunned: bool | None = None
    disarmed: bool | None = None
    magic_immune: bool | None = None
    hexed: bool | None = None
    muted: bool | None = None
    broken: bool | None = None
    """Whether passive abilities are disabled."""
    aghanims_scepter: bool | None = None
    aghanims_shard: bool | None = None
    smoked: bool | None = None
    debuffed: bool | None = None
    selected_unit: bool | None = None
    attributes_level: int | None = None
    facet: int | None = None
    permanent_buffs: Mapping[str, int] = field(default_factory=dict)
    """Stack count by the name of the buff's modifier."""
    position: Position = Position()
    talents: tuple[bool | None, ...] = (None,) * 8
    """Whether each of the eight talents is taken."""
    abilities: tuple[Ability, ...] = ()
    inventory: tuple[Item, ...] = ()
    """The six main slots, then the three backpack slots."""
    stash: tuple[Item, ...] = ()
    teleport: Item | None = None
    """The Town Portal Scroll slot."""
    neutral: tuple[Item, ...] = ()
    """The neutral item, then its enchantment."""
    preserved_neutral: tuple[Item, ...] = ()

    @classmethod
    def from_payload(cls, payload: Payload) -> Self:
        """Build the hero from the full payload: abilities and items are sections of their own."""
        return cls.from_sections(
            get_section(payload, "hero"),
            get_section(payload, "abilities"),
            get_section(payload, "items"),
        )

    @classmethod
    def from_sections(cls, hero: Payload, abilities: Payload, items: Payload) -> Self:
        return cls(
            id=get_int(hero, "id"),
            name=get_str(hero, "name"),
            level=get_int(hero, "level"),
            experience=get_int(hero, "xp"),
            alive=get_bool(hero, "alive"),
            respawn_seconds=get_int(hero, "respawn_seconds"),
            buyback_cost=get_int(hero, "buyback_cost"),
            buyback_cooldown=get_int(hero, "buyback_cooldown"),
            health=get_int(hero, "health"),
            max_health=get_int(hero, "max_health"),
            health_percent=get_int(hero, "health_percent"),
            mana=get_int(hero, "mana"),
            max_mana=get_int(hero, "max_mana"),
            mana_percent=get_int(hero, "mana_percent"),
            silenced=get_bool(hero, "silenced"),
            stunned=get_bool(hero, "stunned"),
            disarmed=get_bool(hero, "disarmed"),
            magic_immune=get_bool(hero, "magicimmune"),
            hexed=get_bool(hero, "hexed"),
            muted=get_bool(hero, "muted"),
            broken=get_bool(hero, "break"),
            aghanims_scepter=get_bool(hero, "aghanims_scepter"),
            aghanims_shard=get_bool(hero, "aghanims_shard"),
            smoked=get_bool(hero, "smoked"),
            debuffed=get_bool(hero, "has_debuff"),
            selected_unit=get_bool(hero, "selected_unit"),
            attributes_level=get_int(hero, "attributes_level"),
            facet=get_int(hero, "facet"),
            permanent_buffs=_permanent_buffs(hero),
            position=Position.from_payload(hero),
            talents=tuple(get_bool(hero, f"talent_{number}") for number in range(1, 9)),
            abilities=tuple(
                Ability.from_payload(ability)
                for ability in get_numbered_sections(abilities, "ability")
            ),
            inventory=_items(items, "slot"),
            stash=_items(items, "stash"),
            teleport=next(iter(_items(items, "teleport")), None),
            neutral=_items(items, "neutral"),
            preserved_neutral=_items(items, "preserved_neutral"),
        )
