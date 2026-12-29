import json
from dataclasses import fields
from typing import Any

import pytest

from dota2gsipy import CourierItem, DraftPick, EventMessage, GameState, Position


def parse(**payload: Any) -> GameState:
    return GameState.from_payload(payload)


def test_buildings() -> None:
    names = [
        "dota_badguys_tower4_top",
        "bad_rax_range_bot",
        "dota_badguys_fort",
        "dota_badguys_healers",
    ]
    team = {name: {"health": 10, "max_health": 20} for name in names}
    buildings = parse(buildings={"dire": team}).buildings
    dire = buildings.dire
    assert [(tower.tier, tower.lane, tower.health) for tower in dire.towers] == [(4, "top", 10)]
    assert [(rax.barracks_type, rax.lane) for rax in dire.barracks] == [("range", "bot")]
    assert dire.ancient is not None
    assert dire.ancient.name == "dota_badguys_fort"
    assert [building.name for building in dire.other] == ["dota_badguys_healers"]
    assert buildings.radiant.towers == ()


def test_draft_bans() -> None:
    team = {"ban0_id": 106, "ban0_class": "ember_spirit", "ban1_id": 0, "ban1_class": ""}
    team |= {"ban2_id": 15, "ban2_class": "razor", "pick0_id": 109, "pick0_class": "terrorblade"}
    draft = parse(draft={"team2": team}).draft
    assert draft.radiant.bans == (
        DraftPick(slot=0, hero_id=106, hero_class="ember_spirit"),
        DraftPick(slot=2, hero_id=15, hero_class="razor"),
    )
    assert draft.radiant.picks == (DraftPick(slot=0, hero_id=109, hero_class="terrorblade"),)
    assert draft.dire.bans == ()


def test_draft_leaves_out_open_slots() -> None:
    team = {"home_team": True, "pick1_id": 5, "pick1_class": "cm", "pick0_id": 2, "pick2_id": 0}
    draft = parse(draft={"activeteam": 3, "pick": False, "team2": team}).draft
    assert (draft.active_team, draft.pick) == (3, False)
    assert draft.radiant.home_team is True
    assert draft.radiant.picks == (
        DraftPick(slot=0, hero_id=2),
        DraftPick(slot=1, hero_id=5, hero_class="cm"),
    )
    assert draft.dire.picks == ()


def test_events_read_the_keys_of_each_type() -> None:
    kill = {"event_type": "roshan_killed", "killed_by_team": "dire", "killer_player_id": 7}
    tip = {"event_type": "tip", "sender_player_id": 1, "receiver_player_id": 2, "tip_amount": 50}
    courier = {"event_type": "courier_killed", "courier_team": "radiant"}
    events = parse(events=[kill, tip, "junk", courier, kill]).events
    assert [event.team for event in events] == ["dire", None, "radiant", "dire"]
    assert events[0].killer_player_id == 7
    assert (events[1].player_id, events[1].receiver_player_id) == (1, 2)
    assert len(set(events)) == 3


def test_roshan() -> None:
    drops = {"item1": "item_cheese", "item0": "item_aegis"}
    roshan = parse(
        roshan={"xpos": 1, "ypos": 2, "phase_time_remaining": 1.5, "items_drop": drops}
    ).roshan
    assert roshan.position == Position(1, 2)
    assert roshan.phase_time_remaining == 1.5
    assert roshan.items_drop == ("item_aegis", "item_cheese")


def test_couriers() -> None:
    courier = {"owner": 3, "shield": True, "items": {"item0": {"owner": 4, "name": "item_flask"}}}
    couriers = parse(couriers={"courier0": courier}).couriers
    assert couriers[0].owner_id == 3
    assert couriers[0].shielded is True
    assert couriers[0].items == (CourierItem(name="item_flask", owner_id=4),)


def test_chat_messages() -> None:
    chat = {"event_type": "chat_message", "game_time": 64, "player_id": 0, "channel_type": 12}
    first, second = parse(events=[chat | {"message": "hi"}, chat | {"message": "gl"}]).events
    assert (first.chat_text, first.channel_type, first.player_id) == ("hi", 12, 0)
    assert first.message is None
    # Events are compared to skip repeats, so different texts must not be equal.
    assert first != second


def test_event_message() -> None:
    data = '{"type":"X","value":3,"value2":7,"playerid2":-1,"playerid1":4,"time":1.5}'
    event = parse(events=[{"event_type": "generic_event", "data": data}]).events[0]
    assert event.message == EventMessage(
        type="X", time=1.5, player_ids=(4, -1), value=3, value2=7, value3=None
    )


@pytest.mark.parametrize(
    ("sent", "expected"),
    [(4294967295, -1), (2**31, -(2**31)), (2**31 - 1, 2**31 - 1), (2**32, 2**32), (-1, -1)],
)
@pytest.mark.parametrize("key", ["value", "value2", "value3"])
def test_event_message_values_are_signed(key: str, sent: int, expected: int) -> None:
    message = parse(events=[{"data": json.dumps({key: sent})}]).events[0].message
    assert message is not None
    assert getattr(message, key) == expected


@pytest.mark.parametrize("data", ["", "{", "[1]", "[" * 200_000, 5, None])
def test_malformed_event_messages_are_none(data: Any) -> None:
    assert parse(events=[{"data": data}]).events[0].message is None


def test_minimap() -> None:
    element = {"xpos": 1, "ypos": 2, "team": 2, "unitname": "npc_x", "remainingtime": 0.5}
    minimap = parse(minimap={"o10": {}, "o2": element, "other": {}}).minimap
    assert len(minimap) == 2
    assert (minimap[0].unit_name, minimap[0].remaining_time) == ("npc_x", 0.5)


@pytest.mark.parametrize("streams", [[{"name": "en"}], {"0": {"name": "en"}}])
def test_league(streams: object) -> None:
    league = parse(
        league={
            "league_id": 9,
            "match_id": 123,
            "radiant": {"name": "A", "series_wins": 1},
            "selection_priority": {"used_coin_toss": True},
            "streams": streams,
        }
    ).league
    assert (league.league_id, league.match_id) == (9, "123")
    assert league.radiant.name == "A"
    assert league.selection_priority.used_coin_toss is True
    assert [stream.name for stream in league.streams] == ["en"]


def test_wearables() -> None:
    wearables = parse(wearables={"wearable1": 8, "wearable0": 7, "style0": 2}).wearables
    assert [(item.slot, item.item_id, item.style) for item in wearables] == [
        (0, 7, 2),
        (1, 8, None),
    ]


SECTIONS = [
    *("buildings", "draft", "events", "roshan", "couriers"),
    *("neutralitems", "minimap", "league", "wearables"),
]


@pytest.mark.parametrize("junk", [None, [], [1], "text", 5, {"team2": 1, "radiant": [], "o1": 2}])
def test_malformed_sections_never_raise(junk: Any) -> None:
    state = GameState.from_payload(dict.fromkeys(SECTIONS, junk))
    empty = GameState()
    for section in fields(GameState):
        if section.name != "raw":
            assert getattr(state, section.name) == getattr(empty, section.name)
