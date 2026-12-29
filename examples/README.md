# Examples

## While playing

From simplest to most complete:

| Example | What it does |
| --- | --- |
| `01_current_gold.py` | Prints your gold on every update |
| `02_hero_status.py` | Prints health, mana, abilities and items, and handles missing data |
| `03_callbacks.py` | Announces kills, deaths and level-ups by comparing updates |
| `04_rune_timer.py` | Reminds you before runes appear |
| `05_match_logger.py` | Saves gold, experience and last hits to a CSV file per match |
| `06_live_dashboard.py` | Shows a live dashboard in the terminal |
| `07_objective_alerts.py` | Alerts you when a tower is attacked or falls, and reports match events |

## While spectating

| Example | What it does |
| --- | --- |
| `08_spectator_scoreboard.py` | Shows a live scoreboard of all the players |
| `09_spectator_feed.py` | Prints kills, fallen buildings, bounty runes, Roshan and Tormentor |

`04_rune_timer.py` works in both cases.

## With Dota 2

Set up the game as described in the [main README](../README.md#setting-up-dota-2), then run an example from the repository root:

```
uv run examples/01_current_gold.py
```

## Without Dota 2

Record a match once, while Dota 2 is open:

```
uv run examples/record_payloads.py
```

Later, start an example and send it the recording from a second terminal:

```
uv run examples/replay_payloads.py recording.jsonl.zst
```

Recordings are compressed. Add `--no-minimap` to make them smaller still. They leave out the auth token but include player names and Steam IDs.
