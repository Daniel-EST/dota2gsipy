"""Print your gold on every update."""

from dota2gsipy import GameState, GSIServer

server = GSIServer(token="TOKENHERE")


@server.on_update
def show(state: GameState) -> None:
    print(f"{state.hero.name}: {state.player.gold} gold")


server.run()
