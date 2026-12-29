from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Self

from ._parsing import Payload, get_int, get_numbered, get_section, get_str


@dataclass(frozen=True, slots=True, kw_only=True)
class Player:
    """A player's statistics. The game sends some of them only while spectating."""

    steam_id: str | None = None
    account_id: str | None = None
    name: str | None = None
    activity: str | None = None
    """Such as ``playing``."""
    kills: int | None = None
    deaths: int | None = None
    assists: int | None = None
    last_hits: int | None = None
    denies: int | None = None
    kill_streak: int | None = None
    commands_issued: int | None = None
    team_name: str | None = None
    player_slot: int | None = None
    """Not the player id that events and couriers use."""
    team_slot: int | None = None
    """0 to 4 within the team."""
    gold: int | None = None
    """Reliable and unreliable gold together."""
    gold_reliable: int | None = None
    gold_unreliable: int | None = None
    gold_from_hero_kills: int | None = None
    gold_from_creep_kills: int | None = None
    gold_from_income: int | None = None
    gold_from_shared: int | None = None
    gold_per_minute: int | None = None
    experience_per_minute: int | None = None
    net_worth: int | None = None
    hero_damage: int | None = None
    hero_healing: int | None = None
    tower_damage: int | None = None
    wards_purchased: int | None = None
    wards_placed: int | None = None
    wards_destroyed: int | None = None
    runes_activated: int | None = None
    camps_stacked: int | None = None
    support_gold_spent: int | None = None
    consumable_gold_spent: int | None = None
    item_gold_spent: int | None = None
    gold_lost_to_death: int | None = None
    gold_spent_on_buybacks: int | None = None
    gold_from_summon_kills: int | None = None
    bounty_runes_activated: int | None = None
    water_runes_activated: int | None = None
    wisdom_shrines_taken: int | None = None
    damage_outgoing_pre_reduction_physical: int | None = None
    damage_outgoing_pre_reduction_magical: int | None = None
    damage_outgoing_pre_reduction_pure: int | None = None
    damage_outgoing_post_reduction_physical: int | None = None
    damage_outgoing_post_reduction_magical: int | None = None
    damage_outgoing_post_reduction_pure: int | None = None
    damage_received_pre_reduction_physical: int | None = None
    damage_received_pre_reduction_magical: int | None = None
    damage_received_pre_reduction_pure: int | None = None
    damage_received_post_reduction_physical: int | None = None
    damage_received_post_reduction_magical: int | None = None
    damage_received_post_reduction_pure: int | None = None
    kill_list: Mapping[int, int] = field(default_factory=dict)
    """Number of kills by victim id."""

    @classmethod
    def from_payload(cls, payload: Payload) -> Self:
        return cls.from_section(get_section(payload, "player"))

    @classmethod
    def from_section(cls, player: Payload) -> Self:
        kill_list = get_numbered(get_section(player, "kill_list"), "victimid_")
        return cls(
            steam_id=get_str(player, "steamid"),
            account_id=get_str(player, "accountid"),
            name=get_str(player, "name"),
            activity=get_str(player, "activity"),
            kills=get_int(player, "kills"),
            deaths=get_int(player, "deaths"),
            assists=get_int(player, "assists"),
            last_hits=get_int(player, "last_hits"),
            denies=get_int(player, "denies"),
            kill_streak=get_int(player, "kill_streak"),
            commands_issued=get_int(player, "commands_issued"),
            team_name=get_str(player, "team_name"),
            player_slot=get_int(player, "player_slot"),
            team_slot=get_int(player, "team_slot"),
            gold=get_int(player, "gold"),
            gold_reliable=get_int(player, "gold_reliable"),
            gold_unreliable=get_int(player, "gold_unreliable"),
            gold_from_hero_kills=get_int(player, "gold_from_hero_kills"),
            gold_from_creep_kills=get_int(player, "gold_from_creep_kills"),
            gold_from_income=get_int(player, "gold_from_income"),
            gold_from_shared=get_int(player, "gold_from_shared"),
            gold_per_minute=get_int(player, "gpm"),
            experience_per_minute=get_int(player, "xpm"),
            net_worth=get_int(player, "net_worth"),
            hero_damage=get_int(player, "hero_damage"),
            hero_healing=get_int(player, "hero_healing"),
            tower_damage=get_int(player, "tower_damage"),
            wards_purchased=get_int(player, "wards_purchased"),
            wards_placed=get_int(player, "wards_placed"),
            wards_destroyed=get_int(player, "wards_destroyed"),
            runes_activated=get_int(player, "runes_activated"),
            camps_stacked=get_int(player, "camps_stacked"),
            support_gold_spent=get_int(player, "support_gold_spent"),
            consumable_gold_spent=get_int(player, "consumable_gold_spent"),
            item_gold_spent=get_int(player, "item_gold_spent"),
            gold_lost_to_death=get_int(player, "gold_lost_to_death"),
            gold_spent_on_buybacks=get_int(player, "gold_spent_on_buybacks"),
            gold_from_summon_kills=get_int(player, "gold_from_summon_kills"),
            bounty_runes_activated=get_int(player, "bounty_runes_activated"),
            water_runes_activated=get_int(player, "water_runes_activated"),
            wisdom_shrines_taken=get_int(player, "wisdom_shrines_taken"),
            damage_outgoing_pre_reduction_physical=get_int(
                player, "damage_outgoing_pre_reduction_physical"
            ),
            damage_outgoing_pre_reduction_magical=get_int(
                player, "damage_outgoing_pre_reduction_magical"
            ),
            damage_outgoing_pre_reduction_pure=get_int(
                player, "damage_outgoing_pre_reduction_pure"
            ),
            damage_outgoing_post_reduction_physical=get_int(
                player, "damage_outgoing_post_reduction_physical"
            ),
            damage_outgoing_post_reduction_magical=get_int(
                player, "damage_outgoing_post_reduction_magical"
            ),
            damage_outgoing_post_reduction_pure=get_int(
                player, "damage_outgoing_post_reduction_pure"
            ),
            damage_received_pre_reduction_physical=get_int(
                player, "damage_received_pre_reduction_physical"
            ),
            damage_received_pre_reduction_magical=get_int(
                player, "damage_received_pre_reduction_magical"
            ),
            damage_received_pre_reduction_pure=get_int(
                player, "damage_received_pre_reduction_pure"
            ),
            damage_received_post_reduction_physical=get_int(
                player, "damage_received_post_reduction_physical"
            ),
            damage_received_post_reduction_magical=get_int(
                player, "damage_received_post_reduction_magical"
            ),
            damage_received_post_reduction_pure=get_int(
                player, "damage_received_post_reduction_pure"
            ),
            kill_list={victim: kills for victim, kills in kill_list if isinstance(kills, int)},
        )
