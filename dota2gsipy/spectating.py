from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Literal, Self

from ._parsing import Payload, get_numbered, get_section
from .hero import Hero
from .neutral_items import PlayerNeutralItems
from .player import Player
from .wearables import Wearable, wearables_from_section

type Team = Literal["radiant", "dire"]

_TEAM_KEYS: dict[str, Team] = {"team2": "radiant", "team3": "dire"}


@dataclass(frozen=True, slots=True, kw_only=True)
class SpectatedPlayer:
    """One of the players of a match you are spectating."""

    team: Team
    player_id: int
    """The id that events and couriers use to refer to the player."""
    player: Player = field(default_factory=Player)
    hero: Hero = field(default_factory=Hero)
    neutral_items: PlayerNeutralItems = field(default_factory=PlayerNeutralItems)
    wearables: tuple[Wearable, ...] = ()

    @classmethod
    def from_payload(cls, payload: Payload, team_key: str, player_id: int) -> Self:
        def section(name: str) -> Payload:
            team = get_section(get_section(payload, name), team_key)
            return get_section(team, f"player{player_id}")

        return cls(
            team=_TEAM_KEYS[team_key],
            player_id=player_id,
            player=Player.from_section(section("player")),
            hero=Hero.from_sections(section("hero"), section("abilities"), section("items")),
            neutral_items=PlayerNeutralItems.from_payload(section("neutralitems")),
            wearables=wearables_from_section(section("wearables")),
        )


def is_spectating(payload: Payload) -> bool:
    """Whether the player and hero data is per team, instead of about the local player."""
    return any(
        get_numbered(get_section(payload, section), "team") for section in ("player", "hero")
    )


def spectated_players_from_payload(payload: Payload) -> Iterator[SpectatedPlayer]:
    for team_key in _TEAM_KEYS:
        player_ids = {
            player_id
            for section in ("player", "hero")
            for player_id, _ in get_numbered(
                get_section(get_section(payload, section), team_key), "player"
            )
        }
        for player_id in sorted(player_ids):
            yield SpectatedPlayer.from_payload(payload, team_key, player_id)
