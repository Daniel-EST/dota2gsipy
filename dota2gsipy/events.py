import json
from dataclasses import dataclass
from typing import Self

from ._parsing import Payload, get_bool, get_float, get_int, get_numbered, get_signed, get_str


@dataclass(frozen=True, slots=True, kw_only=True)
class EventMessage:
    """The details of a ``generic_event``. What the values mean depends on the type."""

    type: str | None = None
    """Such as ``CHAT_MESSAGE_HERO_KILL``, ``CHAT_MESSAGE_TOWER_KILL``,
    ``CHAT_MESSAGE_MINIBOSS_KILL`` (Tormentor) or ``CHAT_MESSAGE_ITEM_PURCHASE``."""
    time: float | None = None
    """Seconds on the in-game clock."""
    player_ids: tuple[int, ...] = ()
    """The players involved, where -1 is nobody. For a hero kill: the victim, then the killer."""
    value: int | None = None
    value2: int | None = None
    value3: int | None = None

    @classmethod
    def from_json(cls, text: str) -> Self | None:
        """The game sends the details as JSON inside a string."""
        try:
            data = json.loads(text)
        except ValueError, RecursionError:
            return None
        if not isinstance(data, dict):
            return None
        return cls(
            type=get_str(data, "type"),
            time=get_float(data, "time"),
            player_ids=tuple(
                player for _, player in get_numbered(data, "playerid") if isinstance(player, int)
            ),
            value=get_signed(data, "value"),
            value2=get_signed(data, "value2"),
            value3=get_signed(data, "value3"),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Event:
    """Something that happened in the match. Which fields are set depends on the type.

    The game repeats each event in the updates that follow it. Events compare by value, so
    a set of the ones already seen is enough to skip repeats.
    """

    game_time: int | None = None
    """Compare it with ``map.game_time``, not with ``map.clock_time``."""
    event_type: str | None = None
    """Such as ``courier_killed``, ``bounty_rune_pickup``, ``chat_message`` or ``generic_event``."""
    team: str | None = None
    """The team that killed Roshan or took the rune, or that owned the courier."""
    player_id: int | None = None
    """The player who acted. For a tip, the sender."""
    killer_player_id: int | None = None
    owning_player_id: int | None = None
    """The owner of a killed courier."""
    receiver_player_id: int | None = None
    snatched: bool | None = None
    tip_amount: int | None = None
    bounty_value: int | None = None
    team_gold: int | None = None
    chat_text: str | None = None
    """What the player wrote, for a ``chat_message``."""
    channel_type: int | None = None
    """The game's number for the chat channel."""
    message: EventMessage | None = None
    """The details of a ``generic_event``."""

    @classmethod
    def from_payload(cls, event: Payload) -> Self:
        team_key = next((key for key in ("courier_team", "killed_by_team") if key in event), "team")
        player_key = "sender_player_id" if "sender_player_id" in event else "player_id"
        data = event.get("data")
        return cls(
            game_time=get_int(event, "game_time"),
            event_type=get_str(event, "event_type"),
            team=get_str(event, team_key),
            player_id=get_int(event, player_key),
            killer_player_id=get_int(event, "killer_player_id"),
            owning_player_id=get_int(event, "owning_player_id"),
            receiver_player_id=get_int(event, "receiver_player_id"),
            snatched=get_bool(event, "snatched"),
            tip_amount=get_int(event, "tip_amount"),
            bounty_value=get_int(event, "bounty_value"),
            team_gold=get_int(event, "team_gold"),
            chat_text=get_str(event, "message"),
            channel_type=get_int(event, "channel_type"),
            message=EventMessage.from_json(data) if isinstance(data, str) else None,
        )


def events_from_payload(payload: Payload) -> tuple[Event, ...]:
    events = payload.get("events")
    if not isinstance(events, list):
        return ()
    return tuple(Event.from_payload(event) for event in events if isinstance(event, dict))
