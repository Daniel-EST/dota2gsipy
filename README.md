# dota2gsipy

A Python library to interface the Game State Integration in Dota 2.

Dota 2 can send the state of your game to a local address as it changes. dota2gsipy listens for those updates and turns each one into a typed `GameState` object. It has no dependencies.

```python
from dota2gsipy import GameState, GSIServer

server = GSIServer(token="TOKENHERE")


@server.on_update
def show(state: GameState) -> None:
    print(f"{state.hero.name}: {state.player.gold} gold")


server.run()  # Ctrl+C stops it cleanly
```

## Installation

Requires Python 3.15 or newer.

```
pip install dota2gsipy
```

## Setting up Dota 2

1. In Steam, open Dota 2's properties and add `-gamestateintegration` to the launch options.
2. Copy [`gamestate_integration_dota2gsi.cfg`](https://github.com/Daniel-EST/dota2gsipy/blob/master/examples/gamestate_integration/gamestate_integration_dota2gsi.cfg) to the `gamestate_integration` folder for your system, listed below. Create the folder if it does not exist. The file name must start with `gamestate_integration_`.
3. Change `TOKENHERE` to a token of your own, and pass the same one to `GSIServer`.
4. Restart Dota 2.

Default location of the folder:

| System | Folder |
| --- | --- |
| Windows | `C:\Program Files (x86)\Steam\steamapps\common\dota 2 beta\game\dota\cfg\gamestate_integration\` |
| macOS | `~/Library/Application Support/Steam/steamapps/common/dota 2 beta/game/dota/cfg/gamestate_integration/` |
| Linux | `~/.local/share/Steam/steamapps/common/dota 2 beta/game/dota/cfg/gamestate_integration/` |

If Dota 2 is installed somewhere else, right-click it in Steam and choose Manage > Browse local files. That opens the `dota 2 beta` folder, and the rest of the path is the same.

The contents of the file:

```
"Dota 2 Integration Configuration"
{
    "uri"           "http://localhost:4000/"
    "timeout"       "5.0"
    "buffer"        "0.1"
    "throttle"      "0.1"
    "heartbeat"     "30.0"
    "auth"
    {
        "token"      "TOKENHERE"
    }
    "data"
    {
        "provider"      "1"
        "map"           "1"
        "player"        "1"
        "hero"          "1"
        "abilities"     "1"
        "items"         "1"
        "buildings"     "1"
        "draft"         "1"
        "events"        "1"
        "roshan"        "1"
        "couriers"      "1"
        "neutralitems"  "1"
        "minimap"       "1"
        "league"        "1"
        "wearables"     "1"
    }
}
```

| Setting | Meaning |
| --- | --- |
| `uri` | Where to send updates. Must match the server's `host` and `port` |
| `timeout` | Seconds Dota waits for your program before it gives up on a request and tries again |
| `buffer` | Seconds Dota collects changes before sending them together |
| `throttle` | Minimum seconds between an answered request and the next one |
| `heartbeat` | Seconds after which Dota sends an update even if nothing changed |

## Usage

### Callbacks

`run()` calls every function registered with `on_update` once per update, until you press Ctrl+C or call `server.close()`. An exception in a callback is logged and does not stop the server.

### Loop

For more control, use the server as a context manager. It always closes at the end.

```python
with GSIServer(token="TOKENHERE") as server:
    for state in server.states():
        print(state.player.gold)
```

`server.latest` is the last state received, or `None`. `server.wait_for_state(timeout=30)` waits for the next one and raises `TimeoutError` if none arrives.

### Address

The server listens on `127.0.0.1:4000`. Change it with `GSIServer(token="...", host="...", port=...)`.

### What is in a state

| Attribute | Contents |
| --- | --- |
| `map` | Match id, clock, score, phase of the game |
| `player` | Your kills, last hits, gold and other statistics |
| `hero` | Your hero's health, mana, status, abilities and items |
| `provider` | The game client that sent the update |
| `buildings` | Health of towers, barracks and Ancients, by team |
| `draft` | The hero pick phase: active team, time left, picks, bans |
| `events` | Kills, item purchases, runes, wards, tips and more |
| `roshan` | Health, position, respawn phase and drops |
| `couriers` | Each courier's health, position, owner and items |
| `neutral_items` | Neutral item tiers and their madstone costs |
| `minimap` | Every icon on the minimap |
| `league` | Tournament, series, teams, prize pool and streams |
| `wearables` | The cosmetic items your hero wears |
| `spectated_players` | Every player in the match, while spectating |

Dota sends only the sections enabled in the `data` block of the cfg file, and may leave some out, such as information about the enemy team while you play. `minimap` makes updates much larger, so turn it off if you do not use it.

### Missing data

Every section always exists. A value the game did not send is `None`, and collections such as `hero.abilities` or `events` are empty tuples. Unused item slots are items whose `is_empty` is true.

### Spectating

While you spectate, `state.is_spectating` is true, `state.player` and `state.hero` are empty, and `state.spectated_players` has every player in the match:

```python
for spectated in state.spectated_players:
    print(spectated.team, spectated.hero.name, spectated.player.net_worth)
```

Each one also has a `player_id`, `neutral_items` and `wearables`. The game sends some data only while spectating, such as `state.map.radiant_win_chance`, `state.map.tormentor_state`, `state.roshan` and both teams' buildings.

### Events

The game repeats each event in the updates that follow it. Events compare by value, so keep a set of the ones you have handled.

Most have the type `generic_event`, with the details in `event.message`. Its `type` says what happened, such as `CHAT_MESSAGE_HERO_KILL`, `CHAT_MESSAGE_TOWER_KILL` or `CHAT_MESSAGE_MINIBOSS_KILL` for the Tormentor. The meaning of `player_ids` and the values depends on the type and is not documented by Valve. For a hero kill, the first two ids are the victim and the killer.

### Raw data

`state.raw` is the update as the game sent it, without the token. Use it for anything new that Dota adds before this library supports it. `state.previously` holds the old values of what changed since the last update, and `state.added` the keys that are new.

### Item, hero and ability names

Dota uses internal names, such as `item_bfury` for Battle Fury and `npc_dota_hero_skeleton_king` for Wraith King. [dotaconstants](https://github.com/odota/dotaconstants), maintained by the OpenDota project, lists them with their IDs, display names, costs and images:

| File | Look up |
| --- | --- |
| [`items.json`](https://github.com/odota/dotaconstants/blob/master/build/items.json) | `item.name`, without the `item_` prefix |
| [`item_ids.json`](https://github.com/odota/dotaconstants/blob/master/build/item_ids.json) | The item ID of a purchase event |
| [`heroes.json`](https://github.com/odota/dotaconstants/blob/master/build/heroes.json) | `hero.id` |
| [`abilities.json`](https://github.com/odota/dotaconstants/blob/master/build/abilities.json) | `ability.name` |

For match history and statistics, see the [OpenDota API](https://docs.opendota.com/).

## Documentation

- [Receiving updates](https://github.com/Daniel-EST/dota2gsipy/blob/master/docs/server.md): the server, callbacks, loops, errors and logging
- [Raw data](https://github.com/Daniel-EST/dota2gsipy/blob/master/docs/raw-data.md): the JSON that Dota sends, how it maps to classes, and recording it
- [Events](https://github.com/Daniel-EST/dota2gsipy/blob/master/docs/events.md): kills, purchases, runes and other things that happen
- [Class reference](https://github.com/Daniel-EST/dota2gsipy/blob/master/docs/reference.md): every class and attribute, with its raw key and a real example
- [Examples](https://github.com/Daniel-EST/dota2gsipy/blob/master/examples/README.md): complete programs, which can also run on a recording

## Migrating from 0.1

```python
# 0.1
server = GSIServer(("127.0.0.1", 4000), "TOKENHERE")
server.start_server()
while True:
    print(server.game_state.player.gold)

# 0.2
with GSIServer(token="TOKENHERE") as server:
    for state in server.states():
        print(state.player.gold)
```

- `server.game_state` is now `server.latest`.
- `hero.pos` is now `hero.position`, with `x` and `y`.
- `hero.teleport` is a single item or `None`.
- Lists are now tuples, and empty instead of `None`.
- `map.matchid` is gone. Use `map.match_id`.
- `player.kill_list` maps each victim's id to the number of kills.

## Credits

- [antonpup](https://github.com/antonpup/) for the C# [Dota2GSI](https://github.com/antonpup/Dota2GSI) library.
- [mdhedelund](https://github.com/mdhedelund) for a CS:GO GSI Python library.
