from collections import defaultdict
from functools import lru_cache
from models.hub import HubType
from models.link import Link
from models.map import Map
from models.path import Path
from models.schedule import DroneSchedule, Flight
from errors import SchedulingError


class BacktrackingScheduler:
    """
    Responsible for assigning a path to each drone and the turn on which each of its flights departs.

    Drones are planned one at a time. A drone's plan is checked against the hubs and connections already
    reserved by earlier drones, but nothing is reserved until the plan reaches the end hub to allow backtracking.
    If the drone gets stuck, the planner backtracks and changes an earlier decision.
    """
    def __init__(self, map: Map, paths: list[Path]) -> None:
        self.map = map
        self.possible_paths = paths
        self.drone_schedules: list[DroneSchedule] = []
        self.hub_load: defaultdict[tuple[str, int], int] = defaultdict(int)
        self.link_load: defaultdict[tuple[str, str, int], int] = defaultdict(int)
        self.unlimited_capacity_hubs = {
            hub.name for hub in map.hubs.values() if hub.type in (HubType.start, HubType.end)
        }
        self.longest_path_cost = max(path.turn_cost for path in paths)
        # (path index, link index, turn) states already known to lead nowhere for the current drone
        self.failed_flights: set[tuple[int, int, int]] = set()
        # This is the maximum number of turns before we know for sure the drone's path has failed.
        self.max_turn = 0

    def assign_drone_schedule(self) -> list[DroneSchedule]:
        """Plan every drone in order and return their schedules.

        Raises:
            SchedulingError: If a drone cannot be scheduled. This should not happen, since a drone can always
                wait in the start hub until every hub and connection is free.
        """
        for drone in self.map.drones:
            self.max_turn = self._last_reserved_turn() + self.longest_path_cost + 1
            self.failed_flights = set()
            result = self._plan(0, 0, 1, [])
            if result is None:
                raise SchedulingError(f"No valid schedule found for D{drone.id}")
            path, flights = result
            self._reserve(flights)
            self.drone_schedules.append(DroneSchedule(drone_id=drone.id, path=path, flights=flights))
        return self.drone_schedules

    def _plan(
        self, path_idx: int, link_idx: int, turn: int, flights: list[Flight]
    ) -> tuple[Path, list[Flight]] | None:
        """
        Find the flights that take a drone from its current hub to the end hub.

        Args:
            path_idx: Index in possible_paths of the path the drone is following.
            link_idx: Index of the next link to fly, so the drone is in path.hubs[link_idx].
            turn: The earliest turn the drone can depart on.
            flights: The flights taken so far. Never modified, so a failed attempt leaves it unchanged.

        Returns:
            The drone's path and all of its flights, or None if no valid schedule exists from this state.
        """
        path = self.possible_paths[path_idx]
        if link_idx == len(path.links):
            return (path, flights)
        if turn > self.max_turn or (path_idx, link_idx, turn) in self.failed_flights:
            return None

        # Find the best link with capacity
        for next_path_idx, link in self._candidate_links(path_idx, link_idx):
            if self._has_capacity(link, turn):
                result = self._plan(
                    next_path_idx, link_idx + 1, turn + link.turn_cost, flights + [Flight(link=link, depart_turn=turn)]
                )
                if result is not None:
                    return result

        # Or wait in hub for a turn
        if self._hub_has_capacity(path.hubs[link_idx], turn):
            result = self._plan(path_idx, link_idx, turn + 1, flights)
            if result is not None:
                return result

        self.failed_flights.add((path_idx, link_idx, turn))
        return None

    @lru_cache(maxsize=None)
    def _candidate_links(self, path_idx: int, link_idx: int) -> list[tuple[int, Link]]:
        """
        Return the links a drone can take from its current hub, in order of preference, with their path indexes.

        Only paths that visit the same hubs as the drone so far are considered, and only if they cost no more than
        the cheapest of those paths, so the drone waits instead of taking a more expensive route. The links keep
        the pathfinder's order, so between paths of the same cost the one with more priority zones is tried
        first.
        """
        trodden_path = self.possible_paths[path_idx].hubs[:link_idx + 1]
        matching_paths = [
            (idx, path) for idx, path in enumerate(self.possible_paths)
            if path.hubs[:link_idx + 1] == trodden_path
        ]
        best_cost = min(path.total_cost for _, path in matching_paths)
        candidate_links: list[tuple[int, Link]] = []
        candidate_hubs: set[str] = set()
        for idx, path in matching_paths:
            link = path.links[link_idx]
            if link.destination not in candidate_hubs and path.total_cost <= best_cost:
                candidate_links.append((idx, link))
                candidate_hubs.add(link.destination)
        return candidate_links

    def _has_capacity(self, link: Link, turn: int) -> bool:
        """
        Check the connection has capacity on the departure turn, and the destination hub on the arrival turn.

        A drone only counts against a connection on the turn it departs. On the arrival turn of a restricted
        flight it is entering the destination hub, so another drone may start along the same connection.
        """
        connection = link.connection
        if self.link_load.get((connection.hub1, connection.hub2, turn), 0) >= connection.max_link_capacity:
            return False
        return self._hub_has_capacity(link.destination, turn + link.turn_cost - 1)

    def _hub_has_capacity(self, hub_name: str, turn: int) -> bool:
        """Check the hub can hold one more drone at the end of the turn. Start and end hubs are unlimited."""
        if hub_name in self.unlimited_capacity_hubs:
            return True
        return self.hub_load.get((hub_name, turn), 0) < self.map.hubs[hub_name].max_drones

    def _reserve(self, flights: list[Flight]) -> None:
        """
        Reserve every connection and hub a drone's flights use.

        Each connection is reserved on the turn the drone departs along it. Each hub is reserved from the turn
        the drone arrives until the turn before it departs again, which covers any turns spent waiting there.
        """
        for idx, flight in enumerate(flights):
            connection = flight.link.connection
            self.link_load[connection.hub1, connection.hub2, flight.depart_turn] += 1
            is_last_flight = idx + 1 == len(flights)
            leave_turn = flight.arrive_turn + 1 if is_last_flight else flights[idx + 1].depart_turn
            for turn in range(flight.arrive_turn, leave_turn):
                self.hub_load[flight.link.destination, turn] += 1

    def _last_reserved_turn(self) -> int:
        """Return the latest turn any hub or connection is reserved for, or 0 if nothing is reserved."""
        hub_turns = [turn for _, turn in self.hub_load]
        link_turns = [turn for _, _, turn in self.link_load]
        return max(hub_turns + link_turns, default=0)
