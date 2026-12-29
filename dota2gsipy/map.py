from dataclasses import dataclass
from enum import Enum
from typing import Self

from ._parsing import (
    Payload,
    get_bool,
    get_float,
    get_int,
    get_numbered_sections,
    get_section,
    get_str,
)
from .position import Position


class DOTA2GameState(Enum):
    Undefined = 0
    DOTA_GAMERULES_STATE_DISCONNECT = 1
    DOTA_GAMERULES_STATE_GAME_IN_PROGRESS = 2
    DOTA_GAMERULES_STATE_HERO_SELECTION = 3
    DOTA_GAMERULES_STATE_INIT = 4
    DOTA_GAMERULES_STATE_LAST = 5
    DOTA_GAMERULES_STATE_POST_GAME = 6
    DOTA_GAMERULES_STATE_PRE_GAME = 7
    DOTA_GAMERULES_STATE_STRATEGY_TIME = 8
    DOTA_GAMERULES_STATE_WAIT_FOR_PLAYERS_TO_LOAD = 9
    DOTA_GAMERULES_STATE_CUSTOM_GAME_SETUP = 10
    DOTA_GAMERULES_STATE_TEAM_SHOWCASE = 11
    DOTA_GAMERULES_STATE_WAIT_FOR_MAP_TO_LOAD = 12


@dataclass(frozen=True, slots=True, kw_only=True)
class Watcher:
    """One of the Watchers on the map, which teams can capture for vision."""

    position: Position = Position()
    capture_state: str | None = None
    """``not_captured``, or the team that holds it."""

    @classmethod
    def from_payload(cls, watcher: Payload) -> Self:
        return cls(
            position=Position(get_int(watcher, "location_x"), get_int(watcher, "location_y")),
            capture_state=get_str(watcher, "capture_state"),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Map:
    """The current match.

    The game sends the Roshan, Tormentor and per-team fields only while spectating.
    """

    name: str | None = None
    match_id: str | None = None
    """``0`` outside of real matches, such as in hero demo."""
    game_time: int | None = None
    """Seconds on a timer that starts before the in-game clock. Events use this one."""
    clock_time: int | None = None
    """Seconds on the in-game clock, negative before the game starts."""
    daytime: bool | None = None
    nightstalker_night: bool | None = None
    radiant_score: int | None = None
    dire_score: int | None = None
    state: DOTA2GameState = DOTA2GameState.Undefined
    paused: bool | None = None
    custom_game_name: str | None = None
    win_team: str | None = None
    """``none`` until the match ends."""
    ward_purchase_cooldown: int | None = None
    radiant_ward_purchase_cooldown: int | None = None
    dire_ward_purchase_cooldown: int | None = None
    roshan_state: str | None = None
    """Such as ``alive``."""
    roshan_state_end_seconds: int | None = None
    radiant_glyph_cooldown: float | None = None
    """Seconds left."""
    dire_glyph_cooldown: float | None = None
    """Seconds left."""
    radiant_scan_cooldown: float | None = None
    """Seconds left."""
    dire_scan_cooldown: float | None = None
    """Seconds left."""
    radiant_scan_charges: int | None = None
    dire_scan_charges: int | None = None
    radiant_lotus_pool_count: int | None = None
    dire_lotus_pool_count: int | None = None
    radiant_wisdom_shrine: bool | None = None
    dire_wisdom_shrine: bool | None = None
    radiant_win_chance: int | None = None
    """0 to 100."""
    tormentor_state: str | None = None
    """Such as ``has_not_spawned``."""
    tormentor_state_end_seconds: int | None = None
    """Seconds until the state changes."""
    tormentor_state_location: str | None = None
    """Such as ``bottom``."""
    watchers: tuple[Watcher, ...] = ()

    @classmethod
    def from_payload(cls, payload: Payload) -> Self:
        section = get_section(payload, "map")
        state = get_str(section, "game_state") or ""
        return cls(
            name=get_str(section, "name"),
            match_id=get_str(section, "matchid"),
            game_time=get_int(section, "game_time"),
            clock_time=get_int(section, "clock_time"),
            daytime=get_bool(section, "daytime"),
            nightstalker_night=get_bool(section, "nightstalker_night"),
            radiant_score=get_int(section, "radiant_score"),
            dire_score=get_int(section, "dire_score"),
            state=DOTA2GameState.__members__.get(state, DOTA2GameState.Undefined),
            paused=get_bool(section, "paused"),
            custom_game_name=get_str(section, "customgamename"),
            win_team=get_str(section, "win_team"),
            ward_purchase_cooldown=get_int(section, "ward_purchase_cooldown"),
            radiant_ward_purchase_cooldown=get_int(section, "radiant_ward_purchase_cooldown"),
            dire_ward_purchase_cooldown=get_int(section, "dire_ward_purchase_cooldown"),
            roshan_state=get_str(section, "roshan_state"),
            roshan_state_end_seconds=get_int(section, "roshan_state_end_seconds"),
            radiant_glyph_cooldown=get_float(section, "radiant_glyph_cooldown"),
            dire_glyph_cooldown=get_float(section, "dire_glyph_cooldown"),
            radiant_scan_cooldown=get_float(section, "radiant_scan_cooldown"),
            dire_scan_cooldown=get_float(section, "dire_scan_cooldown"),
            radiant_scan_charges=get_int(section, "radiant_scan_charges"),
            dire_scan_charges=get_int(section, "dire_scan_charges"),
            radiant_lotus_pool_count=get_int(section, "radiant_lotus_pool_count"),
            dire_lotus_pool_count=get_int(section, "dire_lotus_pool_count"),
            radiant_wisdom_shrine=get_bool(section, "radiant_wisdom_shrine"),
            dire_wisdom_shrine=get_bool(section, "dire_wisdom_shrine"),
            radiant_win_chance=get_int(section, "radiant_win_chance"),
            tormentor_state=get_str(section, "tormentor_state"),
            tormentor_state_end_seconds=get_int(section, "tormentor_state_end_seconds"),
            tormentor_state_location=get_str(section, "tormentor_state_location"),
            watchers=tuple(
                Watcher.from_payload(watcher)
                for watcher in get_numbered_sections(get_section(section, "watchers"), "watcher")
            ),
        )
