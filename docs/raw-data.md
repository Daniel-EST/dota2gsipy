# Raw data

Dota 2 sends JSON. The library parses it into classes, and also keeps the original in `state.raw`.

## Getting it

```python
from dota2gsipy import GameState, GSIServer

server = GSIServer(token="TOKENHERE")


@server.on_update
def show(state: GameState) -> None:
    print(state.raw.keys())
    print(state.raw.get("map", {}).get("name"))


server.run()
```

`raw` is a dictionary with everything the game sent except `auth`, so your token does not end up in logs or recordings. Use `.get()`: any key can be missing.

You need `raw` only for data that Dota adds before the library supports it. For everything else, the classes are easier: `state.map.name` does the same as the line above.

## What Dota sends

Each section must be enabled in the `data` block of the cfg file.

| Raw section | Parsed as | While playing | While spectating |
| --- | --- | --- | --- |
| `provider` | [`state.provider`](reference.md#provider) | yes | yes |
| `map` | [`state.map`](reference.md#map) | yes | with more fields |
| `player` | [`state.player`](reference.md#player) | you | every player |
| `hero` | [`state.hero`](reference.md#hero) | yours | every player's |
| `abilities` | [`state.hero.abilities`](reference.md#ability) | yours | every player's |
| `items` | [`state.hero.inventory`](reference.md#item) and other slots | yours | every player's |
| `wearables` | [`state.wearables`](reference.md#wearable) | yours | every player's |
| `buildings` | [`state.buildings`](reference.md#buildings) | your team's | both teams' |
| `events` | [`state.events`](events.md) | yes | yes |
| `minimap` | [`state.minimap`](reference.md#minimapelement) | yes | yes |
| `roshan` | [`state.roshan`](reference.md#roshan) | | yes |
| `couriers` | [`state.couriers`](reference.md#courier) | | yes |
| `neutralitems` | [`state.neutral_items`](reference.md#neutralitems) | | yes |
| `draft` | [`state.draft`](reference.md#draft) | | during the draft |
| `league` | [`state.league`](reference.md#league) | ids | details in tournament matches |
| `previously` | `state.previously` | yes | yes |
| `added` | `state.added` | yes | yes |

Sections that the game does not send are empty.

## Two layouts

While you **play**, player sections describe you:

```json
{
  "player": {"name": "You", "gold": 600},
  "hero": {"name": "npc_dota_hero_axe", "level": 1},
  "abilities": {"ability0": {"name": "axe_berserkers_call"}},
  "items": {"slot0": {"name": "item_tango"}, "stash0": {"name": "empty"}}
}
```

While you **spectate**, the same sections are split by team and player. `team2` is Radiant and `team3` is Dire. Players are numbered 0 to 9 across both.

```json
{
  "player": {
    "team2": {"player0": {"name": "Someone", "gold": 600}},
    "team3": {"player5": {"name": "Someone else", "gold": 750}}
  }
}
```

The library hides the difference: you get the same `Player` and `Hero` classes from `state.player` and `state.hero` while playing, and from `state.spectated_players` while spectating.

```python
from dota2gsipy import GameState, Hero


def heroes(state: GameState) -> list[Hero]:
    if state.is_spectating:
        return [spectated.hero for spectated in state.spectated_players]
    return [state.hero]
```

## What the parser changes

- **Names** are made clearer: `gpm` is `gold_per_minute`, and `xpos` and `ypos` are `position`. The [class reference](reference.md) lists the raw key of every attribute.
- **Numbered keys** such as `slot0`, `slot1` become tuples, in order.
- **Abilities and items** are separate raw sections, but belong to the hero in the parsed classes.
- **Types** are guaranteed: a number sent as text becomes a number, and a value that makes no sense becomes `None`.

## What changed since the last update

Dota includes the old values of whatever changed, laid out like `raw`:

```python
from dota2gsipy import GameState


def show_gold_change(state: GameState) -> None:
    before = state.previously.get("player", {}).get("gold")
    if before is not None:
        print(f"Gold went from {before} to {state.player.gold}")
```

`state.added` has the same layout, with `true` for each key that is new. Often it is simpler to keep the previous `GameState` and compare the two, as [`03_callbacks.py`](../examples/03_callbacks.py) does.

## Recording and replaying

Save what Dota sends to a file, one update per line, until you press Ctrl+C:

```
uv run examples/record_payloads.py
```

| Argument | Default | Meaning |
| --- | --- | --- |
| `file` | `recording.jsonl.zst` | Where to save it. An existing file is never replaced |
| `--no-minimap` | off | Leaves out the minimap, the largest section |

The file is compressed with [Zstandard](https://docs.python.org/3/library/compression.zstd.html), which Python includes. For plain text, choose a name that does not end in `.zst`, such as `recording.jsonl`. It will be much larger: a few minutes of spectating took over 200 MB.

Send a recording to your program, as if Dota were running:

```
uv run examples/replay_payloads.py recording.jsonl.zst
```

Recordings contain the names and Steam IDs of players, so check them before sharing.

## Parsing without a server

`GameState.from_payload()` turns any update into a state, which is handy for tests and for analysing recordings:

```python
import json
from compression import zstd

from dota2gsipy import GameState

with zstd.open("recording.jsonl.zst", "rt", encoding="utf-8") as file:
    for line in file:
        state = GameState.from_payload(json.loads(line))
        print(state.map.clock_time, state.player.gold)
```

## Exporting parsed data

```python
import dataclasses
import json

from dota2gsipy import GameState


def to_json(state: GameState) -> str:
    return json.dumps(dataclasses.asdict(state), default=str)
```

`default=str` is needed for `state.map.state`, which is an enum. The result includes `raw`, which repeats everything. To leave it out, export one section, such as `dataclasses.asdict(state.hero)`.

## Something is missing or wrong

When a patch changes the format, new keys appear in `raw` first. Please [open an issue](https://github.com/Daniel-EST/dota2gsipy/issues) with that part of the JSON, with names and Steam IDs removed.
