# Receiving updates

`GSIServer` listens for the updates that Dota 2 sends and turns each one into a [`GameState`](reference.md#gamestate).

```python
from dota2gsipy import GSIServer

server = GSIServer(token="TOKENHERE")
```

| Argument | Default | Meaning |
| --- | --- | --- |
| `token` | required | Must match the `token` in the cfg file. Other updates are refused |
| `host` | `"127.0.0.1"` | The address to listen on. The default accepts only this computer |
| `port` | `4000` | Must match the port in the `uri` of the cfg file. `0` picks a free one |

Creating the server does not start it.

## Callbacks

The simplest way. `run()` starts the server and calls your functions with every update, until Ctrl+C.

```python
from dota2gsipy import GameState, GSIServer

server = GSIServer(token="TOKENHERE")


@server.on_update
def show(state: GameState) -> None:
    print(state.player.gold)


server.run()
```

- You can register several functions, or any other callable: `server.on_update(my_object)`.
- They run one after the other, on the thread that called `run()`.
- An exception in one is logged. The others still run, and so does the server.
- Call `server.close()` in a callback to end `run()`.

## Loop

Use this when you want control over the program's flow.

```python
from dota2gsipy import GSIServer

with GSIServer(token="TOKENHERE") as server:
    for state in server.states():
        print(state.player.gold)
        if state.map.win_team not in (None, "none"):
            break
```

The `with` block starts the server and always closes it. Ctrl+C raises Python's normal `KeyboardInterrupt`.

`states()` starts with the latest state, if there is one, then gives every new one in order. If your loop falls more than 1000 states behind, it loses the oldest.

## One state at a time

```python
from dota2gsipy import GSIServer

with GSIServer(token="TOKENHERE") as server:
    try:
        state = server.wait_for_state(timeout=60)
    except TimeoutError:
        print("Is Dota 2 running?")
    else:
        print(state.provider.name)
```

`wait_for_state()` waits for the next update. To read the last one without waiting, use `server.latest`, which is `None` before the first.

## Alongside other code

`start()` returns immediately and receives updates in the background. Read `server.latest` whenever you need it, for example in a game overlay with its own main loop.

```python
import time

from dota2gsipy import GSIServer

server = GSIServer(token="TOKENHERE")
server.start()
try:
    while True:
        if server.latest:
            print(server.latest.map.clock_time)
        time.sleep(1)
finally:
    server.close()
```

## All methods

| Member | What it does |
| --- | --- |
| `on_update(callback)` | Registers a function for `run()`. Works as a decorator |
| `run()` | Starts the server if needed, and calls the callbacks until Ctrl+C or `close()` |
| `start()` | Starts listening in the background |
| `close()` | Stops, and ends `run()` and `states()`. Safe to call twice |
| `states()` | Iterates over the updates |
| `wait_for_state(timeout=None)` | Returns the next update |
| `latest` | The last state, or `None` |
| `address` | The host and port in use |

## Errors

| Error | When |
| --- | --- |
| `OSError` from `start()`, `run()` or `with` | The port is in use, or the host is not an address of this computer |
| `RuntimeError` from `start()` | The server is already running |
| `RuntimeError` from `states()` or `wait_for_state()` | The server is not running |
| `TimeoutError` from `wait_for_state()` | No update arrived in time |

Bad requests never raise in your program. The sender gets a status code instead: 400 for invalid data, 401 for a wrong token, 411 for a missing length, 413 for more than 10 MB.

## Logging

The library logs to `dota2gsipy.server` and prints nothing by itself. To see why updates do not arrive:

```python
import logging

logging.basicConfig(level=logging.INFO)
```

`INFO` shows when the server starts and stops, `WARNING` shows refused tokens, and `DEBUG` shows every request.

## Receiving from another computer

Pass `host="0.0.0.0"` to accept updates from your network, and put this computer's address in the `uri` of the cfg file on the other one. Choose a long, random token: anyone on the network can reach the port, and the token is what stops them from sending fake updates. The connection is not encrypted, so avoid this on networks you do not trust.
