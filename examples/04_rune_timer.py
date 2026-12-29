"""Remind you shortly before runes appear."""

from dataclasses import dataclass

from dota2gsipy import GameState, GSIServer

WARN_SECONDS = 15


@dataclass
class Rune:
    name: str
    first: int  # In-game seconds.
    every: int


# Rune times change between patches. Adjust these to the current one.
RUNES = [
    Rune("Bounty", first=4 * 60, every=4 * 60),
    Rune("Power", first=6 * 60, every=2 * 60),
]

server = GSIServer(token="TOKENHERE")


class RuneTimer:
    def __init__(self) -> None:
        self.match_id: str | None = None
        self.clock: int | None = None

    def __call__(self, state: GameState) -> None:
        clock = state.map.clock_time
        if clock is None:
            return
        if state.map.match_id != self.match_id:
            self.match_id, self.clock = state.map.match_id, None
        previous, self.clock = self.clock, clock
        if previous is None:
            return

        for rune in RUNES:
            # The next spawn, seen from just after the previous update's warning time.
            elapsed = previous + WARN_SECONDS - rune.first
            spawn = rune.first + max(0, elapsed // rune.every + 1) * rune.every
            if previous < spawn - WARN_SECONDS <= clock < spawn:
                print(f"{rune.name} rune in {spawn - clock} seconds ({spawn // 60}:00)")


server.on_update(RuneTimer())
server.run()
