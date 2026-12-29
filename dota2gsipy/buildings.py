import re
from dataclasses import dataclass, field
from typing import Literal, Self, cast

from ._parsing import Payload, get_int, get_section

type Lane = Literal["top", "mid", "bot"]
type TowerTier = Literal[1, 2, 3, 4]
type BarracksType = Literal["melee", "range"]

# The casts below rely on these patterns matching only the values of the types above.
_TOWER = re.compile(r".*tower([1-4])_(top|mid|bot)")
_BARRACKS = re.compile(r".*rax_(melee|range)_(top|mid|bot)")


@dataclass(frozen=True, slots=True, kw_only=True)
class Building:
    """A tower, barracks, Ancient or other building."""

    name: str
    """The game's name for it, such as ``dota_goodguys_tower1_mid``."""
    health: int | None = None
    """0 just after it is destroyed. The game then leaves it out."""
    max_health: int | None = None
    lane: Lane | None = None
    """Only for towers and barracks."""
    tier: TowerTier | None = None
    """Only for towers."""
    barracks_type: BarracksType | None = None
    """Only for barracks."""

    @classmethod
    def from_payload(cls, name: str, building: Payload) -> Self:
        tower = _TOWER.fullmatch(name)
        barracks = _BARRACKS.fullmatch(name)
        lane = tower or barracks
        return cls(
            name=name,
            health=get_int(building, "health"),
            max_health=get_int(building, "max_health"),
            lane=cast(Lane, lane[2]) if lane else None,
            tier=cast(TowerTier, int(tower[1])) if tower else None,
            barracks_type=cast(BarracksType, barracks[1]) if barracks else None,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class TeamBuildings:
    """One team's buildings that are still standing."""

    towers: tuple[Building, ...] = ()
    barracks: tuple[Building, ...] = ()
    ancient: Building | None = None
    other: tuple[Building, ...] = ()

    @classmethod
    def from_payload(cls, team: Payload) -> Self:
        buildings = [
            Building.from_payload(name, value)
            for name, value in team.items()
            if isinstance(value, dict)
        ]
        ancients = [building for building in buildings if building.name.endswith("_fort")]
        return cls(
            towers=tuple(building for building in buildings if building.tier is not None),
            barracks=tuple(building for building in buildings if building.barracks_type),
            ancient=ancients[0] if ancients else None,
            other=tuple(
                building
                for building in buildings
                if building.lane is None and building not in ancients
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Buildings:
    """Towers, barracks and Ancients. While playing, the game may send only your own team's."""

    radiant: TeamBuildings = field(default_factory=TeamBuildings)
    dire: TeamBuildings = field(default_factory=TeamBuildings)

    @classmethod
    def from_payload(cls, payload: Payload) -> Self:
        buildings = get_section(payload, "buildings")
        return cls(
            radiant=TeamBuildings.from_payload(get_section(buildings, "radiant")),
            dire=TeamBuildings.from_payload(get_section(buildings, "dire")),
        )
