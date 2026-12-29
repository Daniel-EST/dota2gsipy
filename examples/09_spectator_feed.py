"""While spectating, print a feed of kills, fallen buildings, Roshan and Tormentor."""

from dota2gsipy import Event, GameState, GSIServer, TeamBuildings

server = GSIServer(token="TOKENHERE")


def standing(team: TeamBuildings) -> set[str]:
    return {building.name for building in (*team.towers, *team.barracks) if building.health}


class Feed:
    def __init__(self) -> None:
        self.previous: GameState | None = None
        self.seen_events: set[Event] = set()

    def __call__(self, state: GameState) -> None:
        if not state.is_spectating:
            return
        previous, self.previous = self.previous, state
        if previous is None or previous.map.match_id != state.map.match_id:
            self.seen_events = set()
            previous = state

        # Internal names, such as "skeleton_king" for Wraith King. For the real names, see
        # https://github.com/odota/dotaconstants/blob/master/build/heroes.json
        heroes = {
            player.player_id: (player.hero.name or "").removeprefix("npc_dota_hero_")
            for player in state.spectated_players
        }
        for event in state.events:
            if event not in self.seen_events:
                self.seen_events.add(event)
                self.report_event(state, event, heroes)

        for team, before, now in (
            ("Radiant", previous.buildings.radiant, state.buildings.radiant),
            ("Dire", previous.buildings.dire, state.buildings.dire),
        ):
            for name in sorted(standing(before) - standing(now)):
                self.report(state, f"{team} lost {name}")

        for boss, old, new in (
            ("Roshan", previous.map.roshan_state, state.map.roshan_state),
            ("Tormentor", previous.map.tormentor_state, state.map.tormentor_state),
        ):
            if new and new != old:
                self.report(state, f"{boss}: {new.replace('_', ' ')}")

    def report_event(self, state: GameState, event: Event, heroes: dict[int, str]) -> None:
        message = event.message
        if message and message.type == "CHAT_MESSAGE_HERO_KILL" and len(message.player_ids) >= 2:
            victim, killer = message.player_ids[:2]
            # Creeps and towers have no player id.
            name = heroes.get(killer, "the map")
            self.report(state, f"{heroes.get(victim, 'someone')} was killed by {name}")
        elif event.event_type == "bounty_rune_pickup" and event.player_id is not None:
            self.report(state, f"{heroes.get(event.player_id, 'someone')} took a bounty rune")

    def report(self, state: GameState, text: str) -> None:
        minutes, seconds = divmod(max(0, state.map.clock_time or 0), 60)
        print(f"[{minutes}:{seconds:02}] {text}")


server.on_update(Feed())
server.run()
