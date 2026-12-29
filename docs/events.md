# Events

`state.events` lists things that happened in the last 30 seconds or so. Each is an [`Event`](reference.md#event).

## Handling each event once

The same event is in every update until it is too old. Keep the ones you have handled:

```python
from dota2gsipy import Event, GameState, GSIServer

server = GSIServer(token="TOKENHERE")
seen: set[Event] = set()


@server.on_update
def show(state: GameState) -> None:
    for event in state.events:
        if event not in seen:
            seen.add(event)
            print(event.game_time, event.message.type if event.message else event.event_type)


server.run()
```

`event.game_time` follows `state.map.game_time`, which is ahead of the in-game clock. For a generic event, `event.message.time` is the time on the clock.

## Event types

| `event_type` | Attributes it sets |
| --- | --- |
| `generic_event` | `message` |
| `bounty_rune_pickup` | `player_id`, `team`, `bounty_value`, `team_gold` |
| `courier_killed` | `team` (the courier's), `killer_player_id`, `owning_player_id` |
| `tip` | `player_id` (the sender), `receiver_player_id`, `tip_amount` |
| `roshan_killed` | `team` (the killers'), `killer_player_id` |
| `aegis_picked_up` | `player_id`, `snatched` |
| `aegis_denied` | `player_id` |
| `chat_message` | `player_id`, `chat_text`, `channel_type` |

## Generic events

Most events are generic. Their details are in `event.message`, an [`EventMessage`](reference.md#eventmessage), whose meaning depends on its `type`. Valve does not document them. The common types are:

| `message.type` | `player_ids` | `value` |
| --- | --- | --- |
| `CHAT_MESSAGE_HERO_KILL` | victim, killer | |
| `CHAT_MESSAGE_STREAK_KILL` | killer first, victim fourth | |
| `CHAT_MESSAGE_TOWER_KILL` | killer | team that destroyed it (2 or 3) |
| `CHAT_MESSAGE_MINIBOSS_KILL` (Tormentor) | | |
| `CHAT_MESSAGE_COURIER_LOST` | killer, team of the courier (2 or 3), owner | |
| `CHAT_MESSAGE_COURIER_RESPAWNED` | owner | |
| `CHAT_MESSAGE_ITEM_PURCHASE` | buyer | [item ID](../README.md#item-hero-and-ability-names) |
| `CHAT_MESSAGE_RUNE_BOTTLE` | who took the rune | rune number |
| `CHAT_MESSAGE_SCAN_USED` | | team (2 or 3) |
| `CHAT_MESSAGE_SMOKE_ACTIVATED` | who used it | |
| `CHAT_MESSAGE_OBSERVER_WARD_KILLED` | | |
| `CHAT_MESSAGE_SENTRY_WARD_KILLED` | | |

There are more types than these. An id of -1 means nobody.

## Example: hero kills

While spectating, look the ids up in `spectated_players`:

```python
from dota2gsipy import Event, GameState


def describe_kill(state: GameState, event: Event) -> str | None:
    message = event.message
    if message is None or message.type != "CHAT_MESSAGE_HERO_KILL" or len(message.player_ids) < 2:
        return None
    heroes = {player.player_id: player.hero.name for player in state.spectated_players}
    victim, killer = message.player_ids[:2]
    return f"{heroes.get(victim)} was killed by {heroes.get(killer, 'the map')}"
```

For complete programs, see [`07_objective_alerts.py`](../examples/07_objective_alerts.py) and [`09_spectator_feed.py`](../examples/09_spectator_feed.py).
