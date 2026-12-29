"""Alert you when one of your towers is attacked or falls, and report match events."""

from dota2gsipy import Building, Event, GameState, GSIServer

server = GSIServer(token="TOKENHERE")


class ObjectiveAlerts:
    def __init__(self) -> None:
        self.match_id: str | None = None
        self.towers: dict[str, Building] = {}
        self.seen_events: set[Event] = set()

    def __call__(self, state: GameState) -> None:
        if state.map.match_id != self.match_id:
            self.match_id = state.map.match_id
            self.towers = {}
            self.seen_events = set()
        self.check_towers(state)
        self.check_events(state)

    def check_towers(self, state: GameState) -> None:
        dire = state.player.team_name == "dire"
        buildings = state.buildings.dire if dire else state.buildings.radiant
        # A destroyed building has no health at first, and is then left out. An Ancient always
        # stands during a match.
        # Without one, the update has no building data at all.
        if buildings.ancient is None:
            return

        towers = {tower.name: tower for tower in buildings.towers if tower.health}
        for name, before in self.towers.items():
            label = f"Your {before.lane} tier {before.tier} tower"
            now = towers.get(name)
            if now is None:
                print(f"{label} has fallen")
            elif (now.health or 0) < (before.health or 0):
                print(f"{label} is under attack: {now.health}/{now.max_health}")
        self.towers = towers

    def check_events(self, state: GameState) -> None:
        for event in state.events:
            if event not in self.seen_events:
                self.seen_events.add(event)
                # Most events are generic, and say what happened in their message.
                name = (event.message and event.message.type) or event.event_type or "unknown"
                name = name.removeprefix("CHAT_MESSAGE_").replace("_", " ").lower()
                # The Tormentor is called a miniboss in the game's files.
                name = name.replace("miniboss", "tormentor")
                print(f"Event: {name}" + (f" ({event.team})" if event.team else ""))


server.on_update(ObjectiveAlerts())
server.run()
