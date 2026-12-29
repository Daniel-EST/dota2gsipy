from dataclasses import dataclass, field
from typing import Self

from ._parsing import Payload, get_bool, get_int, get_section, get_str


@dataclass(frozen=True, slots=True, kw_only=True)
class LeagueTeam:
    """A team in a tournament match."""

    team_id: int | None = None
    team_tag: str | None = None
    name: str | None = None
    series_wins: int | None = None

    @classmethod
    def from_payload(cls, team: Payload) -> Self:
        return cls(
            team_id=get_int(team, "team_id"),
            team_tag=get_str(team, "team_tag"),
            name=get_str(team, "name"),
            series_wins=get_int(team, "series_wins"),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class SelectionPriority:
    """Which team chooses its side or pick order first."""

    rules: str | None = None
    previous_priority_team_id: int | None = None
    current_priority_team_id: int | None = None
    priority_team_choice: str | None = None
    non_priority_team_choice: str | None = None
    used_coin_toss: bool | None = None

    @classmethod
    def from_payload(cls, priority: Payload) -> Self:
        return cls(
            rules=get_str(priority, "rules"),
            previous_priority_team_id=get_int(priority, "previous_priority_team_id"),
            current_priority_team_id=get_int(priority, "current_priority_team_id"),
            priority_team_choice=get_str(priority, "priority_team_choice"),
            non_priority_team_choice=get_str(priority, "non_priority_team_choice"),
            used_coin_toss=get_bool(priority, "used_coin_toss"),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Stream:
    """A broadcast of the match."""

    stream_id: int | None = None
    language: int | None = None
    name: str | None = None
    broadcast_provider: int | None = None
    stream_url: str | None = None
    vod_url: str | None = None

    @classmethod
    def from_payload(cls, stream: Payload) -> Self:
        return cls(
            stream_id=get_int(stream, "stream_id"),
            language=get_int(stream, "language"),
            name=get_str(stream, "name"),
            broadcast_provider=get_int(stream, "broadcast_provider"),
            stream_url=get_str(stream, "stream_url"),
            vod_url=get_str(stream, "vod_url"),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class League:
    """The tournament a match belongs to."""

    league_id: int | None = None
    match_id: str | None = None
    series_id: int | None = None
    series_type: str | None = None
    name: str | None = None
    tier: int | None = None
    region: int | None = None
    url: str | None = None
    description: str | None = None
    notes: str | None = None
    status: int | None = None
    start_time: int | None = None
    start_timestamp: int | None = None
    end_timestamp: int | None = None
    most_recent_activity: int | None = None
    registration_period: int | None = None
    base_prize_pool: int | None = None
    total_prize_pool: int | None = None
    pro_circuit_points: int | None = None
    image_bits: int | None = None
    league_node_id: int | None = None
    team_id_1: int | None = None
    team_id_2: int | None = None
    selection_priority: SelectionPriority = field(default_factory=SelectionPriority)
    radiant: LeagueTeam = field(default_factory=LeagueTeam)
    dire: LeagueTeam = field(default_factory=LeagueTeam)
    streams: tuple[Stream, ...] = ()

    @classmethod
    def from_payload(cls, payload: Payload) -> Self:
        league = get_section(payload, "league")
        streams = league.get("streams")
        if isinstance(streams, dict):
            streams = list(streams.values())
        elif not isinstance(streams, list):
            streams = []
        return cls(
            league_id=get_int(league, "league_id"),
            match_id=get_str(league, "match_id"),
            series_id=get_int(league, "series_id"),
            series_type=get_str(league, "series_type"),
            name=get_str(league, "name"),
            tier=get_int(league, "tier"),
            region=get_int(league, "region"),
            url=get_str(league, "url"),
            description=get_str(league, "description"),
            notes=get_str(league, "notes"),
            status=get_int(league, "status"),
            start_time=get_int(league, "start_time"),
            start_timestamp=get_int(league, "start_timestamp"),
            end_timestamp=get_int(league, "end_timestamp"),
            most_recent_activity=get_int(league, "most_recent_activity"),
            registration_period=get_int(league, "registration_period"),
            base_prize_pool=get_int(league, "base_prize_pool"),
            total_prize_pool=get_int(league, "total_prize_pool"),
            pro_circuit_points=get_int(league, "pro_circuit_points"),
            image_bits=get_int(league, "image_bits"),
            league_node_id=get_int(league, "league_node_id"),
            team_id_1=get_int(league, "team_id_1"),
            team_id_2=get_int(league, "team_id_2"),
            selection_priority=SelectionPriority.from_payload(
                get_section(league, "selection_priority")
            ),
            radiant=LeagueTeam.from_payload(get_section(league, "radiant")),
            dire=LeagueTeam.from_payload(get_section(league, "dire")),
            streams=tuple(
                Stream.from_payload(stream) for stream in streams if isinstance(stream, dict)
            ),
        )
