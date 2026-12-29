"""Save gold, experience and last hits over time, to one CSV file per match."""

import csv
from pathlib import Path

from dota2gsipy import DOTA2GameState, GameState, GSIServer

OUTPUT_DIRECTORY = Path("matches")
COLUMNS = ["clock_time", "gold", "net_worth", "gpm", "xpm", "level", "last_hits", "denies"]

server = GSIServer(token="TOKENHERE")


class MatchLogger:
    def __init__(self) -> None:
        self.last_row: tuple[str, int] | None = None

    def __call__(self, state: GameState) -> None:
        match_id, clock = state.map.match_id, state.map.clock_time
        if state.map.state is not DOTA2GameState.DOTA_GAMERULES_STATE_GAME_IN_PROGRESS:
            return
        if match_id is None or not match_id.isalnum() or clock is None:
            return
        # The game can send several updates in the same second. Keep one row for each.
        if self.last_row == (match_id, clock):
            return
        self.last_row = (match_id, clock)

        player = state.player
        self.write(
            OUTPUT_DIRECTORY / f"{match_id}.csv",
            [
                clock,
                player.gold,
                player.net_worth,
                player.gold_per_minute,
                player.experience_per_minute,
                state.hero.level,
                player.last_hits,
                player.denies,
            ],
        )

    def write(self, path: Path, row: list[int | None]) -> None:
        path.parent.mkdir(exist_ok=True)
        is_new = not path.exists()
        with path.open("a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            if is_new:
                print(f"Logging to {path}")
                writer.writerow(COLUMNS)
            writer.writerow(row)


server.on_update(MatchLogger())
server.run()
