"""Print your hero's health, mana, abilities and items."""

from dota2gsipy import GameState, GSIServer

server = GSIServer(token="TOKENHERE")


@server.on_update
def show(state: GameState) -> None:
    hero = state.hero
    if state.is_spectating:
        print("Spectating: there is no local hero")
        return
    if not hero.name:
        print("No hero yet")
        return

    print(f"{hero.name} (level {hero.level})")
    print(f"  Health: {hero.health}/{hero.max_health}  Mana: {hero.mana}/{hero.max_mana}")

    # Lists are empty, never None, when the game sends no abilities or items.
    for ability in hero.abilities:
        status = f"{ability.cooldown}s cooldown" if ability.cooldown else "no cooldown"
        print(f"  Ability: {ability.name} (level {ability.level}, {status})")

    items = [item.name for item in hero.inventory if item.name and not item.is_empty]
    print(f"  Items: {', '.join(items) or 'none'}")


server.run()
