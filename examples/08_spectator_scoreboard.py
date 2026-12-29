"""While spectating, show a live scoreboard of all the players in the terminal."""

from dota2gsipy import GameState, GSIServer, SpectatedPlayer

CLEAR_SCREEN = "\x1b[2J\x1b[H"


def hero_name(player: SpectatedPlayer) -> str:
    # This only tidies the internal name, so Wraith King shows as "Skeleton King". For the real
    # names, see https://github.com/odota/dotaconstants/blob/master/build/heroes.json
    name = player.hero.name or "no hero"
    return name.removeprefix("npc_dota_hero_").replace("_", " ").title()


def row(spectated: SpectatedPlayer) -> str:
    player, hero = spectated.player, spectated.hero
    score = f"{player.kills}/{player.deaths}/{player.assists}"
    status = f"{hero.health_percent}%" if hero.alive else f"dead {hero.respawn_seconds}s"
    return (
        f"{hero_name(spectated):<20}{hero.level or 0:>3}{score:>10}"
        f"{player.last_hits or 0:>5}{player.net_worth or 0:>8}  {status}"
    )


def render(state: GameState) -> str:
    if not state.is_spectating:
        return "Spectate a match to see the scoreboard"
    game = state.map
    lines = [f"Radiant {game.radiant_score} - {game.dire_score} Dire"]
    if game.radiant_win_chance is not None:
        lines.append(f"Radiant win chance: {game.radiant_win_chance}%")
    if game.tormentor_state:
        lines.append(
            f"Tormentor: {game.tormentor_state.replace('_', ' ')} ({game.tormentor_state_location})"
        )

    header = f"{'':<20}{'Lvl':>3}{'K/D/A':>10}{'LH':>5}{'Worth':>8}"
    for team in ("radiant", "dire"):
        players = [player for player in state.spectated_players if player.team == team]
        worth = sum(player.player.net_worth or 0 for player in players)
        lines += ["", f"{team.title()}: {worth} net worth", header, *map(row, players)]
    return "\n".join(lines)


server = GSIServer(token="TOKENHERE")


@server.on_update
def show(state: GameState) -> None:
    print(CLEAR_SCREEN + render(state), flush=True)


server.run()
