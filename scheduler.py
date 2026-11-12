from collections import defaultdict
from models.map import Map
from models.path import Path
from models.schedule import DroneSchedule, Flight
from warnings import deprecated


@deprecated("Use the BacktrackingScheduler class instead.")
class Scheduler:
    """Responsible for assigning a path to each drone and the turn in which the drone starts its journey."""
    def __init__(self, map: Map, paths: list[Path]):
        self.map = map
        self.possible_paths = paths
        self.drone_schedules: list[DroneSchedule] = []
        self.hub_load: dict[tuple[str, int], int] = defaultdict(int)
        self.link_load: dict[tuple[str, str, int], int] = defaultdict(int)

    def assign_drone_schedule(self) -> list[DroneSchedule]:
        drone_ids = [drone.id for drone in self.map.drones]
        for drone_id in drone_ids:
            link_idx = 0
            turn = 1
            path = self.possible_paths[0]
            trodden_path = [path.start]
            flights: list[Flight] = []
            while link_idx < len(path.links):
                link = path.links[link_idx]
                # Check if the destination hub and connection has capacity for the drone
                if self.hub_load.get((link.destination, turn + link.turn_cost - 1), 0) < self.map.hubs[link.destination].max_drones and self.link_load.get((link.connection.hub1, link.connection.hub2, turn), 0) < link.connection.max_link_capacity:
                    trodden_path.append(link.destination)
                    flights.append(Flight(link=link, depart_turn=turn))
                    self.hub_load[link.destination, turn + link.turn_cost - 1] += 1
                    for i in range(link.turn_cost):
                        self.link_load[link.connection.hub1, link.connection.hub2, turn + i] += 1
                    turn += link.turn_cost
                    link_idx += 1
                    continue
                # Otherwise try the other paths from this hub, in the pathfinder's order: cheapest first,
                # and between paths of the same cost, the one with more priority zones first
                alternative_paths = [
                    path
                    for path in self.possible_paths
                    if path.hubs[:(len(trodden_path))] == trodden_path
                ]
                found_alternative_path = False
                for alternative_path in alternative_paths:
                    alternative_link = alternative_path.links[link_idx]
                    # Improve the last "and" condition in the if statement.
                    if self.hub_load.get((alternative_link.destination, turn + alternative_link.turn_cost - 1), 0) < self.map.hubs[alternative_link.destination].max_drones and self.link_load.get((alternative_link.connection.hub1, alternative_link.connection.hub2, turn), 0) < alternative_link.connection.max_link_capacity and alternative_path.total_cost - path.total_cost < 1:
                        found_alternative_path = True
                        link = alternative_link
                        path = alternative_path
                        trodden_path.append(link.destination)
                        flights.append(Flight(link=link, depart_turn=turn))
                        self.hub_load[link.destination, turn + link.turn_cost - 1] += 1
                        for i in range(link.turn_cost):
                            self.link_load[link.connection.hub1, link.connection.hub2, turn + i] += 1
                        break
                if found_alternative_path:
                    turn += link.turn_cost
                    link_idx += 1
                    continue
                # If all suitable destination hubs or connections are at capacity, wait in the current hub for a turn
                if self.hub_load.get((trodden_path[-1], turn), 0) < self.map.hubs[trodden_path[-1]].max_drones:
                    self.hub_load[trodden_path[-1], turn] += 1
                turn += 1
            self.drone_schedules.append(DroneSchedule(drone_id=drone_id, path=path, flights=flights))
        return self.drone_schedules
