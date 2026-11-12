from pydantic import BaseModel, Field
from models.link import Link
from models.path import Path


class Flight(BaseModel):
    """
    One link of a path, flown by a drone starting at a specific simulation turn.

    Attributes:
    - link: The link being flown.
    - depart_turn: The turn on which the drone leaves its current hub.
    """
    link: Link
    depart_turn: int

    @property
    def arrive_turn(self) -> int:
        """The turn on which the drone reaches the destination hub.

        Drones cannot wait on a connection, so this is fixed by the link's turn cost.
        """
        return self.depart_turn + self.link.turn_cost - 1

    @property
    def is_restricted(self) -> int:
        """Returns if the link leads to a restricted hub"""
        return (self.depart_turn + 1) == self.arrive_turn

    def from_hub(flight: Flight) -> str:
        """Return the hub the flight departs from"""
        connected_hubs = {flight.link.connection.hub1, flight.link.connection.hub2}
        return (connected_hubs - {flight.link.destination}).pop()


class DroneSchedule(BaseModel):
    """
    The path one drone flies from the start to the end hub, with the turn each link is flown on.

    A gap between one Flight's arrive_turn and the next Flight's depart_turn means the drone waits in that hub.

    Attributes:
    - drone_id: The unique identifier of the drone.
    - path: The path being flown.
    - flights: One Flight per link in the path, in order.
    """
    drone_id: int
    path: Path
    flights: list[Flight] = Field(default_factory=list)

    @property
    def start_turn(self) -> int:
        """The turn on which the drone leaves the start hub."""
        return self.flights[0].depart_turn

    @property
    def end_turn(self) -> int:
        """The turn on which the drone reaches the end hub."""
        return self.flights[-1].arrive_turn
