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


@dataclass(frozen=True, slots=True, kw_only=True)
class NeutralTier:
    """The rules for crafting neutral items of one tier. The game counts tiers from 0."""

    tier: int | None = None
    drop_after_time: int | None = None
    madstone_required: int | None = None
    escalating_recraft_cost: int | None = None

    @classmethod
    def from_payload(cls, tier: Payload) -> Self:
        return cls(
            tier=get_int(tier, "tier"),
            drop_after_time=get_int(tier, "drop_after_time"),
            madstone_required=get_int(tier, "madstone_required"),
            escalating_recraft_cost=get_int(tier, "escalating_recraft_cost"),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class NeutralItems:
    """The match's neutral item rules, sent while spectating.

    Each player's own choices are in ``SpectatedPlayer.neutral_items``.
    """

    max_madstone: int | None = None
    tiers: tuple[NeutralTier, ...] = ()

    @classmethod
    def from_payload(cls, payload: Payload) -> Self:
        section = get_section(payload, "neutralitems")
        tiers = get_numbered_sections(section, "tier")
        return cls(
            max_madstone=get_int(section, "max_madstone"),
            tiers=tuple(NeutralTier.from_payload(tier) for tier in tiers),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class NeutralChoice:
    """A neutral item or enchantment offered to a player."""

    item_name: str | None = None
    item_level: int | None = None
    """Only for enchantments."""
    selected: bool | None = None

    @classmethod
    def from_payload(cls, choice: Payload) -> Self:
        return cls(
            item_name=get_str(choice, "item_name"),
            item_level=get_int(choice, "item_level"),
            selected=get_bool(choice, "selected"),
        )


def _choices(tier: Payload, key: str) -> tuple[NeutralChoice, ...]:
    choices = get_numbered_sections(get_section(tier, key), "choice")
    return tuple(NeutralChoice.from_payload(choice) for choice in choices)


@dataclass(frozen=True, slots=True, kw_only=True)
class PlayerNeutralTier:
    """What a player was offered in one tier, and what they chose."""

    tier: int | None = None
    times_crafted: int | None = None
    trinket_choices: tuple[NeutralChoice, ...] = ()
    enchantment_choices: tuple[NeutralChoice, ...] = ()

    @classmethod
    def from_payload(cls, tier: Payload) -> Self:
        return cls(
            tier=get_int(tier, "tier"),
            times_crafted=get_int(tier, "times_crafted"),
            trinket_choices=_choices(tier, "trinket_choices"),
            enchantment_choices=_choices(tier, "enchantment_choices"),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class PlayerNeutralItems:
    """A player's madstone and the neutral items they can craft."""

    current_madstone: int | None = None
    total_madstone: int | None = None
    crafting_tier: int | None = None
    tiers: tuple[PlayerNeutralTier, ...] = ()

    @classmethod
    def from_payload(cls, player: Payload) -> Self:
        tiers = get_numbered_sections(player, "tier")
        return cls(
            current_madstone=get_int(player, "current_madstone"),
            total_madstone=get_int(player, "total_madstone"),
            crafting_tier=get_int(player, "crafting_tier"),
            tiers=tuple(PlayerNeutralTier.from_payload(tier) for tier in tiers),
        )
