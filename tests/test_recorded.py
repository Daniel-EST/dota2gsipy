"""Parse updates recorded from Dota 2 in December 2026.

Names and ids are replaced, and most minimap icons removed.
"""

import json
import re
from pathlib import Path
from typing import Any

import pytest

from dota2gsipy import GameState

FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str) -> dict[str, Any]:
    payload: dict[str, Any] = json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
    return payload


@pytest.fixture(scope="module")
def spectating() -> GameState:
    return GameState.from_payload(load("spectating"))


def test_menu() -> None:
    state = GameState.from_payload(load("menu"))
    assert state.provider.name == "Dota 2"
    assert state.hero.name is None
    assert not state.is_spectating
    assert state.spectated_players == ()


def test_playing() -> None:
    state = GameState.from_payload(load("playing"))
    assert not state.is_spectating
    assert state.spectated_players == ()
    assert state.player.name == "Player 0"
    assert state.player.gold_from_summon_kills == 0
    assert state.hero.name == "npc_dota_hero_phantom_assassin"
    assert state.hero.facet == 0
    assert state.hero.abilities[0].max_cooldown is not None
    assert len(state.hero.preserved_neutral) == 5
    assert "npc_dota_miniboss" in [icon.unit_name for icon in state.minimap]
    messages = [event.message for event in state.events if event.message]
    assert "CHAT_MESSAGE_MINIBOSS_KILL" in [message.type for message in messages]


def test_spectated_players(spectating: GameState) -> None:
    assert spectating.is_spectating
    assert spectating.player.name is None
    players = spectating.spectated_players
    assert [player.player_id for player in players] == list(range(10))
    assert [player.team for player in players] == ["radiant"] * 5 + ["dire"] * 5

    ringmaster = players[1]
    assert ringmaster.player.name == "Player 1"
    assert ringmaster.player.net_worth
    assert ringmaster.player.damage_received_pre_reduction_physical
    assert ringmaster.hero.name == "npc_dota_hero_ringmaster"
    assert ringmaster.hero.abilities
    assert len(ringmaster.hero.inventory) == 9
    assert ringmaster.wearables
    assert any(player.hero.permanent_buffs for player in players)


def test_spectated_neutral_items(spectating: GameState) -> None:
    assert spectating.neutral_items.max_madstone == 6
    assert [tier.madstone_required for tier in spectating.neutral_items.tiers][:1] == [6]
    neutral = spectating.spectated_players[0].neutral_items
    assert neutral.total_madstone is not None
    assert len(neutral.tiers) == 4
    assert neutral.tiers[0].trinket_choices[0].item_name
    assert neutral.tiers[0].enchantment_choices[0].item_level == 1


def test_spectated_map(spectating: GameState) -> None:
    game = spectating.map
    assert game.tormentor_state == "has_not_spawned"
    assert game.tormentor_state_location == "bottom"
    assert game.radiant_win_chance is not None
    assert game.dire_glyph_cooldown is not None
    assert game.radiant_scan_charges is not None
    assert len(game.watchers) == 10
    assert game.watchers[0].position.x is not None


def test_hero_kill_message_names_the_victim_then_the_killer(spectating: GameState) -> None:
    kills = [
        event.message.player_ids[:2]
        for event in spectating.events
        if event.message and event.message.type == "CHAT_MESSAGE_HERO_KILL"
    ]
    assert (9, 1) in kills


def test_changes(spectating: GameState) -> None:
    assert spectating.previously
    assert spectating.previously == spectating.raw["previously"]


class Recorder(dict[str, Any]):
    """A dict that notes which keys are read from it."""

    def __init__(self, data: dict[str, Any], path: str, seen: set[str]) -> None:
        super().__init__({key: wrap(value, f"{path}.{key}", seen) for key, value in data.items()})
        self.path, self.seen = path, seen

    def get(self, key: str, default: Any = None) -> Any:
        self.seen.add(f"{self.path}.{key}")
        return super().get(key, default)


def wrap(value: Any, path: str, seen: set[str]) -> Any:
    if isinstance(value, dict):
        return Recorder(value, path, seen)
    if isinstance(value, list):
        return [wrap(item, path, seen) for item in value]
    return value


def leaves(value: Any, path: str) -> set[str]:
    if isinstance(value, dict):
        return {leaf for key, item in value.items() for leaf in leaves(item, f"{path}.{key}")}
    if isinstance(value, list):
        return {leaf for item in value for leaf in leaves(item, path)}
    return {path}


@pytest.mark.parametrize("name", ["menu", "playing", "spectating"])
def test_every_recorded_value_is_read(name: str) -> None:
    payload = load(name)
    # These two are exposed as they are.
    payload.pop("previously", None)
    payload.pop("added", None)
    seen: set[str] = set()
    GameState.from_payload(Recorder(payload, "", seen))
    unread = {re.sub(r"\d+", "N", leaf) for leaf in leaves(payload, "") - seen}
    # Collections read by iterating, rather than by key.
    iterated = {
        ".roshan.items_drop.itemN",
        ".player.kill_list.victimid_N",
        ".player.teamN.playerN.kill_list.victimid_N",
    }
    assert unread - iterated == set()
