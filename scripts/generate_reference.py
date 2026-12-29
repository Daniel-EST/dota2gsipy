"""Generate docs/reference.md from the models and the recorded updates.

Run it after changing a model: uv run scripts/generate_reference.py
"""

import ast
import dataclasses
import inspect
import json
import re
import textwrap
from collections.abc import Iterator
from enum import Enum
from pathlib import Path
from typing import Any

import dota2gsipy
from dota2gsipy import DOTA2GameState, GameState

ROOT = Path(__file__).parent.parent
OUTPUT = ROOT / "docs" / "reference.md"

# Section title: {class name: (where it is on a state, where it comes from in the raw data)}
GROUPS: dict[str, dict[str, tuple[str, str]]] = {
    "The update": {
        "GameState": ("state", "the whole update"),
        "Provider": ("state.provider", "`provider`"),
    },
    "The match": {
        "Map": ("state.map", "`map`"),
        "DOTA2GameState": ("state.map.state", "`map.game_state`"),
        "Watcher": ("state.map.watchers", "`map.watchers.watcherN`"),
        "Buildings": ("state.buildings", "`buildings`"),
        "TeamBuildings": ("state.buildings.radiant", "`buildings.radiant`, `buildings.dire`"),
        "Building": ("state.buildings.radiant.towers", "`buildings.radiant.<name>`"),
        "Event": ("state.events", "`events[]`"),
        "EventMessage": ("state.events[0].message", "`events[].data`, which is JSON in a string"),
        "Roshan": ("state.roshan", "`roshan`"),
        "Courier": ("state.couriers", "`couriers.courierN`"),
        "CourierItem": ("state.couriers[0].items", "`couriers.courierN.items.itemN`"),
        "NeutralItems": ("state.neutral_items", "`neutralitems`"),
        "NeutralTier": ("state.neutral_items.tiers", "`neutralitems.tierN`"),
        "MinimapElement": ("state.minimap", "`minimap.oN`"),
        "Position": ("state.hero.position", "the `xpos` and `ypos` of its section"),
    },
    "Players and heroes": {
        "SpectatedPlayer": ("state.spectated_players", "`<section>.teamN.playerN`"),
        "Player": ("state.player", "`player`, or `player.teamN.playerN`"),
        "Hero": ("state.hero", "`hero`, or `hero.teamN.playerN`"),
        "Ability": ("state.hero.abilities", "`abilities.abilityN`"),
        "Item": ("state.hero.inventory", "`items.slotN` and the other slots"),
        "Wearable": ("state.wearables", "`wearables`"),
        "PlayerNeutralItems": (
            "state.spectated_players[0].neutral_items",
            "`neutralitems.teamN.playerN`",
        ),
        "PlayerNeutralTier": (
            "state.spectated_players[0].neutral_items.tiers",
            "`neutralitems.teamN.playerN.tierN`",
        ),
        "NeutralChoice": (
            "state.spectated_players[0].neutral_items.tiers[0].trinket_choices",
            "`trinket_choices.choiceN`, `enchantment_choices.choiceN`",
        ),
    },
    "Drafts and tournaments": {
        "Draft": ("state.draft", "`draft`"),
        "TeamDraft": ("state.draft.radiant", "`draft.team2`, `draft.team3`"),
        "DraftPick": (
            "state.draft.radiant.picks",
            "`pickN_id`, `pickN_class`, `banN_id`, `banN_class`",
        ),
        "League": ("state.league", "`league`"),
        "LeagueTeam": ("state.league.radiant", "`league.radiant`, `league.dire`"),
        "SelectionPriority": ("state.league.selection_priority", "`league.selection_priority`"),
        "Stream": ("state.league.streams", "`league.streams`"),
    },
}

# Keys that cannot be found by looking for a get_*(section, "key") call.
KEYS = {
    "GameState.is_spectating": "—",
    "GameState.spectated_players": "`teamN.playerN` in several sections",
    "GameState.raw": "everything except `auth`",
    "GameState.map": "`map`",
    "GameState.player": "`player`",
    "GameState.hero": "`hero`, `abilities`, `items`",
    "GameState.provider": "`provider`",
    "GameState.buildings": "`buildings`",
    "GameState.draft": "`draft`",
    "GameState.events": "`events`",
    "GameState.roshan": "`roshan`",
    "GameState.couriers": "`couriers`",
    "GameState.neutral_items": "`neutralitems`",
    "GameState.minimap": "`minimap`",
    "GameState.league": "`league`",
    "GameState.wearables": "`wearables`",
    "Map.state": "`game_state`",
    "Map.watchers": "`watchers.watcherN`",
    "TeamBuildings.towers": "`*_towerN_<lane>`",
    "TeamBuildings.barracks": "`*_rax_<type>_<lane>`",
    "TeamBuildings.ancient": "`*_fort`",
    "TeamBuildings.other": "any other name",
    "Building.name": "the key itself",
    "Building.lane": "from the name",
    "Building.tier": "from the name",
    "Building.barracks_type": "from the name",
    "Event.team": "`team`, `courier_team` or `killed_by_team`",
    "Event.player_id": "`player_id` or `sender_player_id`",
    "Event.message": "`data`",
    "EventMessage.player_ids": "`playeridN`",
    "Roshan.items_drop": "`items_drop.itemN`",
    "Courier.items": "`items.itemN`",
    "NeutralItems.tiers": "`tierN`",
    "PlayerNeutralItems.tiers": "`tierN`",
    "PlayerNeutralTier.trinket_choices": "`trinket_choices.choiceN`",
    "PlayerNeutralTier.enchantment_choices": "`enchantment_choices.choiceN`",
    "SpectatedPlayer.team": "`team2` or `team3`",
    "SpectatedPlayer.player_id": "`playerN`",
    "SpectatedPlayer.player": "`player`",
    "SpectatedPlayer.hero": "`hero`, `abilities`, `items`",
    "SpectatedPlayer.neutral_items": "`neutralitems`",
    "SpectatedPlayer.wearables": "`wearables`",
    "Player.kill_list": "`kill_list.victimid_N`",
    "Hero.permanent_buffs": "`permanent_buffs.<name>.stack_count`",
    "Hero.talents": "`talent_1` to `talent_8`",
    "Hero.abilities": "`abilities.abilityN`",
    "Hero.inventory": "`items.slotN`",
    "Hero.stash": "`items.stashN`",
    "Hero.teleport": "`items.teleport0`",
    "Hero.neutral": "`items.neutralN`",
    "Hero.preserved_neutral": "`items.preserved_neutralN`",
    "Wearable.slot": "the N in `wearableN`",
    "Wearable.item_id": "`wearableN`",
    "Wearable.style": "`styleN`",
    "TeamDraft.picks": "`pickN_id`, `pickN_class`",
    "TeamDraft.bans": "`banN_id`, `banN_class`",
    "DraftPick.slot": "the N in `pickN_id` or `banN_id`",
    "DraftPick.hero_id": "`pickN_id` or `banN_id`",
    "DraftPick.hero_class": "`pickN_class` or `banN_class`",
    "League.streams": "`streams`",
}
POSITION_KEYS = {"Watcher": "`location_x`, `location_y`"}


def recorded_states() -> list[GameState]:
    fixtures = ROOT / "tests" / "fixtures"
    return [
        GameState.from_payload(json.loads((fixtures / name).read_text(encoding="utf-8")))
        for name in ("playing.json", "spectating.json")
    ]


def instances(value: Any) -> Iterator[Any]:
    """Every model inside a value, including itself."""
    if dataclasses.is_dataclass(value):
        yield value
        for field in dataclasses.fields(value):
            yield from instances(getattr(value, field.name))
    elif isinstance(value, tuple):
        for item in value:
            yield from instances(item)


def is_present(value: Any) -> bool:
    if value is None or value in ((), {}) or value is DOTA2GameState.Undefined:
        return False
    if dataclasses.is_dataclass(value):
        return any(is_present(getattr(value, field.name)) for field in dataclasses.fields(value))
    return True


def clean(docstring: str) -> str:
    return re.sub(r"\s+", " ", docstring.replace("``", "`")).strip()


def raw_key(cls: type, field: str, tree: ast.ClassDef) -> str:
    """The key that from_payload() reads for a field, found in its source."""
    name = f"{cls.__name__}.{field}"
    if name in KEYS:
        return KEYS[name]
    if field == "position":
        return POSITION_KEYS.get(cls.__name__, "`xpos`, `ypos`")
    if cls.__name__ == "Position":
        return f"`{field}pos`"
    for call in ast.walk(tree):
        if isinstance(call, ast.Call) and ast.unparse(call.func) == "cls":
            for keyword in call.keywords:
                if keyword.arg == field:
                    for node in ast.walk(keyword.value):
                        if (
                            isinstance(node, ast.Call)
                            and ast.unparse(node.func).startswith("get_")
                            and isinstance(node.args[1], ast.Constant)
                            and isinstance(node.args[1].value, str)
                        ):
                            return f"`{node.args[1].value}`"
    raise LookupError(f"Add the raw key of {name} to KEYS")


def link_types(annotation: str) -> str:
    """Show an annotation, linking to the models it mentions."""
    name = re.sub(r"tuple\[(\w+), \.\.\.\]|(\w+) \| None", r"\1\2", annotation)
    if name not in {known for group in GROUPS.values() for known in group}:
        return f"`{annotation}`".replace("|", "\\|")
    link = f"[`{name}`](#{name.lower()})"
    if annotation.startswith("tuple"):
        return f"tuple of {link}"
    return f"{link} or `None`" if "None" in annotation else link


def example(values: list[Any]) -> str:
    """A recorded value, preferring one that is not zero, false or empty."""
    simple = [value for value in values if isinstance(value, bool | int | float | str)]
    if not simple:
        return ""
    best = next((value for value in simple if value and value != "empty"), simple[0])
    return ("`" + repr(best) + "`").replace("|", "\\|")


def model_table(cls: type, recorded: list[Any]) -> Iterator[str]:
    tree = ast.parse(textwrap.dedent(inspect.getsource(cls))).body[0]
    assert isinstance(tree, ast.ClassDef)
    yield "| Attribute | Type | Raw key | Example | Notes |"
    yield "| --- | --- | --- | --- | --- |"
    for index, node in enumerate(tree.body):
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            field, annotation = node.target.id, ast.unparse(node.annotation)
            key = raw_key(cls, field, tree)
        elif isinstance(node, ast.FunctionDef) and any(
            ast.unparse(decorator) == "property" for decorator in node.decorator_list
        ):
            assert node.returns is not None
            field, annotation, key = node.name, ast.unparse(node.returns), "—"
        else:
            continue

        following = tree.body[index + 1] if index + 1 < len(tree.body) else None
        notes = ""
        if (
            isinstance(following, ast.Expr)
            and isinstance(following.value, ast.Constant)
            and isinstance(following.value.value, str)
        ):
            notes = clean(following.value.value).replace("|", "\\|")
        shown = example([value for item in recorded if is_present(value := getattr(item, field))])
        row = f"| `{field}` | {link_types(annotation)} | {key} | {shown} | {notes} |"
        yield row.replace("|  |", "| |")


def generate() -> str:
    found = [item for state in recorded_states() for item in instances(state)]
    lines = [
        "# Class reference",
        "",
        "<!-- Generated by scripts/generate_reference.py. Do not edit by hand. -->",
        "",
        "Every class you can reach from a `GameState`. All of them can be imported from",
        "`dota2gsipy`. For the server, see [Receiving updates](server.md).",
        "",
        "- **Raw key** is the name Dota 2 uses, inside the section given above each table. `N` is",
        "  a number.",
        "- **Example** is a value from a real update.",
        "- A type with `None` means the game may leave the value out.",
        "",
        "## Contents",
        "",
    ]
    for title, group in GROUPS.items():
        links = ", ".join(f"[{name}](#{name.lower()})" for name in group)
        lines.append(f"- **{title}:** {links}")
    lines.append("- **Other:** [Type aliases](#type-aliases)")

    for title, group in GROUPS.items():
        lines += ["", f"## {title}"]
        for name, (access, source) in group.items():
            cls = getattr(dota2gsipy, name)
            lines += ["", f"### {name}", ""]
            if issubclass(cls, Enum):
                lines += [
                    "The phase of the match. `Undefined` means missing or unknown.",
                    "",
                    f"Found at `{access}`, from {source}.",
                    "",
                    *(f"- `{member.name}`" for member in cls),
                ]
                continue
            assert cls.__doc__ is not None
            if not cls.__doc__.startswith(f"{name}("):  # The default of a dataclass.
                lines += [clean(cls.__doc__), ""]
            lines += [f"Found at `{access}`, from {source}.", ""]
            lines += model_table(cls, [item for item in found if type(item) is cls])

    lines += ["", "## Type aliases", "", "Use these to annotate your own functions.", ""]
    for name in dota2gsipy.__all__:
        value = getattr(getattr(dota2gsipy, name), "__value__", None)
        if value is not None:
            choices = ", ".join(f"`{choice!r}`" for choice in value.__args__)
            lines.append(f"- `{name}`: {choices}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    OUTPUT.write_text(generate(), encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
