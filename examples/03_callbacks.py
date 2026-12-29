"""Announce kills, deaths and level-ups by comparing each update with the previous one."""

from dota2gsipy import GameState, GSIServer

server = GSIServer(token="TOKENHERE")


def increased(before: int | None, now: int | None) -> bool:
    return before is not None and now is not None and now > before


class Announcer:
    def __init__(self) -> None:
        self.previous: GameState | None = None

    def __call__(self, state: GameState) -> None:
        previous, self.previous = self.previous, state
        if previous is None or previous.map.match_id != state.map.match_id:
            return
        if increased(previous.player.kills, state.player.kills):
            print(f"Kill! You now have {state.player.kills}")
        if increased(previous.player.deaths, state.player.deaths):
            print(f"You died. Back in {state.hero.respawn_seconds} seconds")
        if increased(previous.hero.level, state.hero.level):
            print(f"Level up! You are level {state.hero.level}")


# Any callable works, and several callbacks can share one server.
server.on_update(Announcer())
server.run()
