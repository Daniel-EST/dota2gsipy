# dota2gsipy documentation

New here? Follow [Setting up Dota 2](../README.md#setting-up-dota-2) first, then start with an [example](../examples/README.md).

| Page | What it covers |
| --- | --- |
| [Receiving updates](server.md) | `GSIServer`: callbacks, loops, errors, threads, logging |
| [Raw data](raw-data.md) | The JSON that Dota sends, how it maps to classes, and how to record it |
| [Events](events.md) | Kills, purchases, runes and other things that happen in a match |
| [Class reference](reference.md) | Every class and attribute, with its raw key and a real example |

## How it fits together

```
Dota 2 ──POST JSON──▶ GSIServer ──▶ GameState ──▶ your callback or loop
                                      ├── map, player, hero, ...   parsed classes
                                      └── raw                      the JSON itself
```

Dota sends the **whole** state in every update, not only what changed. Each update becomes a new, read-only [`GameState`](reference.md#gamestate).

## Rules that hold everywhere

- **Sections always exist.** `state.hero` is never `None`, even in the menu. Its fields are `None` when the game did not send them.
- **Collections are tuples**, and empty when there is no data. You can always loop over them.
- **States cannot be modified.** It is safe to keep old ones and compare them with new ones.
- **Unexpected data never raises.** A value that is missing or of the wrong type reads as `None`.
- **Names are internal.** Heroes, items and abilities have the names Dota uses, such as `item_bfury` for Battle Fury. See [where to look them up](../README.md#item-hero-and-ability-names).
