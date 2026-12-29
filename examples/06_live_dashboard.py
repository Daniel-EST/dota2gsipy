"""A live dashboard in the terminal, using the loop interface and the standard library only."""

from dota2gsipy import GameState, GSIServer

BAR_WIDTH = 30
CLEAR_SCREEN = "\x1b[2J\x1b[H"


def bar(label: str, value: int | None, maximum: int | None) -> str:
    if value is None or not maximum:
        return f"{label:<8}{'-' * BAR_WIDTH}"
    filled = min(BAR_WIDTH, max(0, round(BAR_WIDTH * value / maximum)))
    return f"{label:<8}{'█' * filled}{'░' * (BAR_WIDTH - filled)} {value}/{maximum}"


def clock(seconds: int | None) -> str:
    if seconds is None:
        return "--:--"
    minutes, rest = divmod(abs(seconds), 60)
    return f"{'-' if seconds < 0 else ''}{minutes}:{rest:02}"


def render(state: GameState) -> str:
    game, player, hero = state.map, state.player, state.hero
    if state.is_spectating:
        return "Spectating: use 08_spectator_scoreboard.py instead"
    if not hero.name:
        return "Waiting for a hero..."

    items = [item.name for item in hero.inventory if item.name and not item.is_empty]
    lines = [
        f"{hero.name}  level {hero.level}{'' if hero.alive else '  (dead)'}",
        f"{clock(game.clock_time)}  Radiant {game.radiant_score} - {game.dire_score} Dire"
        + ("  [paused]" if game.paused else ""),
        "",
        bar("Health", hero.health, hero.max_health),
        bar("Mana", hero.mana, hero.max_mana),
        "",
        f"K/D/A   {player.kills}/{player.deaths}/{player.assists}",
        f"CS      {player.last_hits}/{player.denies}",
        f"Gold    {player.gold}  ({player.gold_per_minute} GPM)",
        "",
        *(f"{ability.name}: {ability.cooldown or 'ready'}" for ability in hero.abilities),
        "",
        f"Items   {', '.join(items) or 'none'}",
    ]
    return "\n".join(lines)


def main() -> None:
    with GSIServer(token="TOKENHERE") as server:
        print("Waiting for Dota 2...")
        for state in server.states():
            print(CLEAR_SCREEN + render(state), flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nBye!")
