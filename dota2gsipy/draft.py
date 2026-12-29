from dataclasses import dataclass, field
from typing import Self

from ._parsing import Payload, get_bool, get_int, get_numbered, get_section, get_str


@dataclass(frozen=True, slots=True, kw_only=True)
class DraftPick:
    """A hero picked or banned in the draft."""

    slot: int
    hero_id: int | None = None
    hero_class: str | None = None


def _heroes(team: Payload, kind: str) -> tuple[DraftPick, ...]:
    # Keys look like pick0_id and pick0_class, or ban0_id and ban0_class.
    heroes = (
        DraftPick(
            slot=slot,
            hero_id=get_int(team, f"{kind}{slot}_id"),
            hero_class=get_str(team, f"{kind}{slot}_class"),
        )
        for slot, _ in get_numbered(team, kind, suffix="_id")
    )
    return tuple(hero for hero in heroes if hero.hero_id)


@dataclass(frozen=True, slots=True, kw_only=True)
class TeamDraft:
    """One team's side of the draft."""

    home_team: bool | None = None
    picks: tuple[DraftPick, ...] = ()
    """The heroes picked so far, without the slots still open."""
    bans: tuple[DraftPick, ...] = ()
    """The heroes banned so far, without the slots still open or missed."""

    @classmethod
    def from_payload(cls, team: Payload) -> Self:
        return cls(
            home_team=get_bool(team, "home_team"),
            picks=_heroes(team, "pick"),
            bans=_heroes(team, "ban"),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Draft:
    """The hero pick phase."""

    active_team: int | None = None
    """The team choosing now: 2 is Radiant, 3 is Dire, 0 is neither."""
    pick: bool | None = None
    """Whether the active team is picking, rather than banning."""
    active_team_time_remaining: int | None = None
    radiant_bonus_time: int | None = None
    dire_bonus_time: int | None = None
    radiant: TeamDraft = field(default_factory=TeamDraft)
    dire: TeamDraft = field(default_factory=TeamDraft)

    @classmethod
    def from_payload(cls, payload: Payload) -> Self:
        draft = get_section(payload, "draft")
        return cls(
            active_team=get_int(draft, "activeteam"),
            pick=get_bool(draft, "pick"),
            active_team_time_remaining=get_int(draft, "activeteam_time_remaining"),
            radiant_bonus_time=get_int(draft, "radiant_bonus_time"),
            dire_bonus_time=get_int(draft, "dire_bonus_time"),
            radiant=TeamDraft.from_payload(get_section(draft, "team2")),
            dire=TeamDraft.from_payload(get_section(draft, "team3")),
        )
