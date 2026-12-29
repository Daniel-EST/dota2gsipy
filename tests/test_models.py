from typing import Any

import pytest

from dota2gsipy import DOTA2GameState, GameState, Position


@pytest.fixture
def playing() -> GameState:
    return GameState.from_payload(
        {
            "provider": {"name": "Dota 2"},
            "map": {
                "matchid": "1234567890",
                "game_state": "DOTA_GAMERULES_STATE_GAME_IN_PROGRESS",
            },
            "player": {"gpm": 410, "kill_list": {"victimid_5": 1}},
            "hero": {"xpos": -1200, "ypos": 800, "break": False},
            "abilities": {
                "ability0": {"name": "axe_berserkers_call"},
                "ability1": {"name": "axe_battle_hunger"},
                "attributes": {"level": 0},
            },
            "items": {
                "slot0": {"name": "item_blink"},
                "slot1": {"name": "empty"},
                "stash0": {"name": "empty"},
                "teleport0": {"name": "item_tpscroll", "charges": 1},
            },
        }
    )


def test_reads_each_section(playing: GameState) -> None:
    assert playing.provider.name == "Dota 2"
    assert playing.map.match_id == "1234567890"
    assert playing.map.state is DOTA2GameState.DOTA_GAMERULES_STATE_GAME_IN_PROGRESS
    assert playing.player.gold_per_minute == 410
    assert playing.player.kill_list == {5: 1}
    assert playing.hero.position == Position(-1200, 800)
    assert playing.hero.broken is False
    assert not playing.is_spectating


def test_abilities_come_from_their_own_section_without_attributes(playing: GameState) -> None:
    names = [ability.name for ability in playing.hero.abilities]
    assert names == ["axe_berserkers_call", "axe_battle_hunger"]


def test_items_come_from_their_own_section(playing: GameState) -> None:
    hero = playing.hero
    assert [(item.name, item.is_empty) for item in hero.inventory] == [
        ("item_blink", False),
        ("empty", True),
    ]
    assert len(hero.stash) == 1
    assert hero.teleport is not None
    assert hero.teleport.charges == 1


def test_item_keys_match_exactly_and_sort_by_number() -> None:
    keys = ["neutral1", "neutral0", "preserved_neutral6", "slot10", "slot2"]
    hero = GameState.from_payload({"items": {key: {"name": key} for key in keys}}).hero
    assert [item.name for item in hero.neutral] == ["neutral0", "neutral1"]
    assert [item.name for item in hero.inventory] == ["slot2", "slot10"]


@pytest.mark.parametrize("section", [None, [], "text", {}])
def test_missing_or_malformed_sections_are_empty(section: Any) -> None:
    keys = ("map", "player", "hero", "provider", "abilities", "items")
    state = GameState.from_payload(dict.fromkeys(keys, section))
    assert state.player.gold is None
    assert state.hero.position.x is None
    assert state.hero.abilities == ()
    assert state.hero.teleport is None
    assert state.map.state is DOTA2GameState.Undefined


@pytest.mark.parametrize(
    ("value", "expected"),
    [(5, 5), (5.0, 5), ("5", 5), (True, None), ("x", None), (float("nan"), None), ([], None)],
)
def test_integers_are_read_leniently(value: Any, expected: int | None) -> None:
    assert GameState.from_payload({"player": {"gold": value}}).player.gold == expected


@pytest.mark.parametrize("name", ["TEAM_SHOWCASE", "WAIT_FOR_MAP_TO_LOAD"])
def test_knows_newer_map_states(name: str) -> None:
    full_name = f"DOTA_GAMERULES_STATE_{name}"
    state = GameState.from_payload({"map": {"game_state": full_name}})
    assert state.map.state.name == full_name


def test_detects_spectating() -> None:
    payload = {"player": {"team2": {"player0": {"gold": 5}}}}
    state = GameState.from_payload(payload)
    assert state.is_spectating
    assert state.raw == payload


def test_raw_leaves_out_the_token() -> None:
    state = GameState.from_payload({"auth": {"token": "secret"}, "draft": {}})
    assert state.raw == {"draft": {}}
