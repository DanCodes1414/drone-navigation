from typing import Self
from pydantic import BaseModel, model_validator
from models.hub import Hub, HubType, ZoneType
from models.connection import Connection
from models.link import Link
from models.drone import Drone


class Map(BaseModel):
    """The network of hubs and connections, plus the drones flying it."""
    hubs: dict[str, Hub]
    connections: list[Connection]
    drones: list[Drone]

    @model_validator(mode="after")
    def validation_rules(self) -> Self:
        """Ensure the map has exactly one start hub and one end hub and at least one drone."""
        for hub_type in (HubType.start, HubType.end):
            count = len([hub for hub in self.hubs.values() if hub.type == hub_type])
            if count != 1:
                raise ValueError(f"Map must have exactly one {hub_type.value} hub, found {count}")
        if not self.drones:
            raise ValueError("Map must have at least one drone")
        return self

    def get_hub_colors(self) -> dict[str, str]:
        """Return the colour for every hub, keyed by hub name."""
        hub_colours: dict[str, str] = {hub_name: str() for hub_name in self.hubs}
        for name, hub in self.hubs.items():
            hub_colours[name] = hub.colour
        return hub_colours

    def get_start_hub(self) -> str:
        """Return the start hub name."""
        start_hub = next(hub for hub in self.hubs.values() if hub.type == HubType.start)
        return start_hub.name

    def get_end_hub(self) -> str:
        """Return the end hub name."""
        end_hub = next(hub for hub in self.hubs.values() if hub.type == HubType.end)
        return end_hub.name

    def get_hub_links(self) -> dict[str, list[Link]]:
        """
        Return the outgoing links for every hub, keyed by hub name.

        Each connection produces two links, one per direction, sharing the same Connection.
        Links into blocked hubs are included; callers decide whether to skip them.
        """
        hub_neighbours: dict[str, list[Link]] = {hub_name: [] for hub_name in self.hubs}
        for connection in self.connections:
            hub_neighbours[connection.hub1].append(self._create_link(connection.hub2, connection))
            hub_neighbours[connection.hub2].append(self._create_link(connection.hub1, connection))
        return hub_neighbours

    def _create_link(self, destination: str, connection: Connection) -> Link:
        """Build the link that travels along the connection towards the destination hub."""
        zone = self.hubs[destination].zone
        return Link(
            destination=destination,
            turn_cost=2 if zone == ZoneType.restricted else 1,
            is_priority=zone == ZoneType.priority,
            is_blocked=zone == ZoneType.blocked,
            connection=connection
        )
