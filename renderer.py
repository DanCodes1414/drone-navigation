from collections import defaultdict
from models.map import Map
from models.schedule import DroneSchedule, Flight

COLOURS: dict[str, str] = {
    # Colours used in the maps
    "black": "\033[38;5;0m",
    "blue": "\033[38;5;21m",
    "brown": "\033[38;5;130m",
    "crimson": "\033[38;5;161m",
    "cyan": "\033[38;5;51m",
    "darkred": "\033[38;5;88m",
    "gold": "\033[38;5;220m",
    "green": "\033[38;5;28m",
    "lime": "\033[38;5;46m",
    "magenta": "\033[38;5;201m",
    "maroon": "\033[38;5;52m",
    "orange": "\033[38;5;214m",
    "purple": "\033[38;5;90m",
    "red": "\033[38;5;196m",
    "violet": "\033[38;5;213m",
    "yellow": "\033[38;5;226m",
    # Extra colours
    "white": "\033[38;5;231m",
    "silver": "\033[38;5;250m",
    "gray": "\033[38;5;244m",
    "grey": "\033[38;5;244m",
    "pink": "\033[38;5;218m",
    "hotpink": "\033[38;5;205m",
    "salmon": "\033[38;5;210m",
    "coral": "\033[38;5;209m",
    "tomato": "\033[38;5;203m",
    "firebrick": "\033[38;5;124m",
    "chocolate": "\033[38;5;166m",
    "tan": "\033[38;5;180m",
    "beige": "\033[38;5;230m",
    "khaki": "\033[38;5;186m",
    "peach": "\033[38;5;223m",
    "olive": "\033[38;5;100m",
    "darkgreen": "\033[38;5;22m",
    "mint": "\033[38;5;121m",
    "teal": "\033[38;5;30m",
    "turquoise": "\033[38;5;44m",
    "aquamarine": "\033[38;5;122m",
    "skyblue": "\033[38;5;117m",
    "lightblue": "\033[38;5;153m",
    "steelblue": "\033[38;5;67m",
    "royalblue": "\033[38;5;63m",
    "navy": "\033[38;5;18m",
    "indigo": "\033[38;5;54m",
    "lavender": "\033[38;5;183m",
    "plum": "\033[38;5;182m",
    "orchid": "\033[38;5;170m",
}
RESET: str = "\033[0m"
RAINBOW: list[str] = ["red", "orange", "yellow", "green", "blue", "indigo", "violet"]


class Renderer:
    """
    Renders each drones path turn-by-turn.
    """
    def __init__(self, map: Map, drone_schedules: list[DroneSchedule]) -> None:
        self.map = map
        self.drone_schedules = drone_schedules
        self.hub_colours = self.map.get_hub_colors()
        self.hub_capacities: defaultdict[str, int] = defaultdict(int)
        self.connection_capacities: defaultdict[tuple[str, str], int] = defaultdict(int)

    @staticmethod
    def colour_text(text: str, colour: str) -> str:
        """
        Return the text in the given colour, followed by RESET.

        For "rainbow", each letter takes the next colour in RAINBOW. Unknown colours, such as the default "none",
        leave the text uncoloured.
        """
        if colour == "rainbow":
            rainbow_text = ""
            for idx, letter in enumerate(text):
                rainbow_text += COLOURS[RAINBOW[idx % len(RAINBOW)]] + letter
            return rainbow_text + RESET
        if colour not in COLOURS:
            return text
        return COLOURS[colour] + text + RESET

    def display_simulation(self, tranquil: bool, show_stats: bool) -> None:
        """
        Prints each drones path turn-by-turn.

        Args:
            tranquil: Hides the number of drones at each hub/connection before every turn if set to True.
            show_stats: Shows stats at the end of the simulation once all drones have been delivered.
        """
        drones = len(self.map.drones)
        end_hub = self.map.get_end_hub()
        self.hub_capacities[self.map.get_start_hub()] += drones
        turns = max(drone_schedule.end_turn for drone_schedule in self.drone_schedules)

        arrivals = 0
        for turn in range(1, turns + 1):
            print(f"\nTurn {turn}:")
            turn_flight_string = str()
            for drone_schedule in self.drone_schedules:
                if drone_schedule.end_turn < turn:
                    continue
                if drone_schedule.end_turn == turn:
                    arrivals += 1

                turn_flight_hub = self._find_flight(drone_schedule, depart_turn=turn, is_restricted=False)
                turn_depart_restricted = self._find_flight(drone_schedule, depart_turn=turn, is_restricted=True)
                turn_arrive_restricted = self._find_flight(drone_schedule, depart_turn=turn - 1, is_restricted=True)
                for flight in (turn_flight_hub, turn_depart_restricted, turn_arrive_restricted):
                    if flight:
                        turn_flight_string += self._render_flight(drone_schedule.drone_id, flight, turn, tranquil)

            print(turn_flight_string)
            self.display_capacities(drones=drones, arrivals=arrivals, end_hub=end_hub)

        if show_stats:
            self.display_stats(drones=drones, turns=turns)

    def _render_flight(self, drone_id: int, flight: Flight, turn: int, tranquil: bool) -> str:
        """
        Return the coloured text for a drone's flight on this turn, and update the hub and connection counts.

        A flight to a normal hub takes one turn. A flight to a restricted hub takes two: the drone enters the
        connection on the turn it departs, and enters the hub on the next turn.
        """
        to_hub = flight.link.destination
        from_hub = flight.from_hub()
        if not flight.is_restricted:
            text = f"D{drone_id}-{to_hub}"
            if not tranquil:
                self.hub_capacities[from_hub] -= 1
                self.hub_capacities[to_hub] += 1
        elif flight.depart_turn == turn:
            text = f"D{drone_id}-{from_hub}-{to_hub}"
            if not tranquil:
                self.hub_capacities[from_hub] -= 1
                self.connection_capacities[from_hub, to_hub] += 1
        else:
            text = f"D{drone_id}-{to_hub}"
            if not tranquil:
                self.connection_capacities[from_hub, to_hub] -= 1
                self.hub_capacities[to_hub] += 1
        return f"  {Renderer.colour_text(text=text, colour=self.hub_colours[to_hub])}"

    def _find_flight(self, drone_schedule: DroneSchedule, depart_turn: int, is_restricted: bool) -> Flight | None:
        """Return the drone's flight that departs on the given turn, if it matches is_restricted, else None."""
        return next(
            (
                flight for flight in drone_schedule.flights
                if flight.depart_turn == depart_turn and flight.is_restricted == is_restricted
            ),
            None
        )

    def display_capacities(self, drones: int, arrivals: int, end_hub: str) -> None:
        capacity_string = str()
        for hub, capacity in self.hub_capacities.items():
            if hub == end_hub or capacity == 0:
                continue
            coloured_text = Renderer.colour_text(text=hub, colour=self.hub_colours[hub])
            capacity_string += f"  {coloured_text}={capacity}"

        for hubs, capacity in self.connection_capacities.items():
            if capacity == 0:
                continue
            coloured_text = Renderer.colour_text(text=f"{hubs[0]}-{hubs[1]}", colour=self.hub_colours[hubs[1]])
            capacity_string += f"  {coloured_text}={capacity}"

        capacity_string += f"  |  arrived={arrivals}/{drones}"
        print(capacity_string)

    def display_stats(self, drones: int, turns: int) -> None:
        total_cost = sum([
            sum(flight.link.turn_cost for flight in drone_schedule.flights)
            for drone_schedule in self.drone_schedules
        ])
        average_arrival = sum([drone_schedule.end_turn for drone_schedule in self.drone_schedules]) / drones
        print(f"\nStats: drones={drones} turns={turns} average_arrival={average_arrival} total_cost={total_cost}")
