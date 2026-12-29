from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Self

from ._parsing import Payload, get_section
from .buildings import Buildings
from .couriers import Courier, couriers_from_payload
from .draft import Draft
from .events import Event, events_from_payload
from .hero import Hero
from .league import League
from .map import Map
from .minimap import MinimapElement, minimap_from_payload
from .neutral_items import NeutralItems
from .player import Player
from .provider import Provider
from .roshan import Roshan
from .spectating import (
    SpectatedPlayer,
    is_spectating,
    spectated_players_from_payload,
)
from .wearables import Wearable, wearables_from_payload


@dataclass(frozen=True, slots=True, kw_only=True)
class GameState:
    """One update from the game.

    Every section is always present. Data the game did not send is ``None`` on its field.
    """

    map: Map = field(default_factory=Map)
    player: Player = field(default_factory=Player)
    hero: Hero = field(default_factory=Hero)
    provider: Provider = field(default_factory=Provider)
    buildings: Buildings = field(default_factory=Buildings)
    draft: Draft = field(default_factory=Draft)
    events: tuple[Event, ...] = ()
    roshan: Roshan = field(default_factory=Roshan)
    couriers: tuple[Courier, ...] = ()
    neutral_items: NeutralItems = field(default_factory=NeutralItems)
    minimap: tuple[MinimapElement, ...] = ()
    league: League = field(default_factory=League)
    wearables: tuple[Wearable, ...] = ()
    is_spectating: bool = False
    """While spectating, ``player`` and ``hero`` are empty. See ``spectated_players``."""
    spectated_players: tuple[SpectatedPlayer, ...] = ()
    """Every player in the match, Radiant first. Empty unless spectating."""
    previously: Mapping[str, Any] = field(default_factory=dict, repr=False)
    """The old values of what changed since the last update, laid out like ``raw``."""
    added: Mapping[str, Any] = field(default_factory=dict, repr=False)
    """The keys that are new since the last update, laid out like ``raw``."""
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False)
    """The JSON as the game sent it, without the auth token."""

    @classmethod
    def from_payload(cls, payload: Payload) -> Self:
        return cls(
            map=Map.from_payload(payload),
            player=Player.from_payload(payload),
            hero=Hero.from_payload(payload),
            provider=Provider.from_payload(payload),
            buildings=Buildings.from_payload(payload),
            draft=Draft.from_payload(payload),
            events=events_from_payload(payload),
            roshan=Roshan.from_payload(payload),
            couriers=couriers_from_payload(payload),
            neutral_items=NeutralItems.from_payload(payload),
            minimap=minimap_from_payload(payload),
            league=League.from_payload(payload),
            wearables=wearables_from_payload(payload),
            is_spectating=is_spectating(payload),
            spectated_players=tuple(spectated_players_from_payload(payload)),
            previously=get_section(payload, "previously"),
            added=get_section(payload, "added"),
            raw={key: value for key, value in payload.items() if key != "auth"},
        )
