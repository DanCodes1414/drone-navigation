from models.link import Link
from models.map import Map
from models.hub import HubType
from models.path import Path


class Pathfinder:
    """
    Responsible for finding all possible paths a drone can take through the map.
    Paths are sorted by total cost, cheapest first. Priority zones are a preference, not a rule: between paths
    of the same cost, the one with more priority zones comes first. Remaining ties are broken by turn cost
    and then by parallelism.
    """
    def __init__(self, map: Map):
        self.map = map
        self.links_for_hubs = self.map.get_hub_links()
        self.paths: list[Path] = []

    def find_paths(self) -> list[Path]:
        start_hub = self.map.get_start_hub()
        end_hub = self.map.get_end_hub()
        path = Path(start=start_hub)

        self._find_path_recursive(start_hub, end_hub, path)

        self.paths.sort(key=lambda p: (p.total_cost, -p.priority_hubs, p.turn_cost, -p.parallelism))
        return self.paths

    def _find_path_recursive(self, current_hub: str, end_hub: str, path: Path) -> None:
        """Recursively find all paths from the current hub to the end hub."""
        if current_hub == end_hub:
            path_parallelism = min(
                [self.map.hubs[link.destination].max_drones for link in path.links] + [
                    link.connection.max_link_capacity for link in path.links
                ]
            )
            self.paths.append(Path(
                start=path.start,
                links=path.links.copy(),
                total_cost=path.turn_cost - (path.parallelism - 1),
                parallelism=path_parallelism
            ))
            return

        hub_links = self.links_for_hubs.get(current_hub, [])
        links = self._get_linked_hubs(hub_links, [link.destination for link in path.links])
        for link in links:
            path.links.append(link)
            self._find_path_recursive(link.destination, end_hub, path)
            path.links.pop()

    def _get_linked_hubs(self, links: list[Link], trodden_path: list[str]) -> list[Link]:
        """
        Filters the neighbours of the current hub to find connected hubs that are not in the trodden path.
        Destination hubs that are blocked are excluded.
        """
        linked_hubs = []
        for link in links:
            if link.destination not in trodden_path and not link.is_blocked:
                linked_hubs.append(link)
        return linked_hubs
