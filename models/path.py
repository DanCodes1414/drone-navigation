from pydantic import BaseModel, Field
from models.link import Link


class Path(BaseModel):
    """
    A path represents a sequence of links that a drone can traverse to go from the start to the end.

    Attributes:
    - start: The name of the hub the path starts at.
    - links: The links taken in order, each leading to the next hub in the path.
    - parallelism: The number of drones that can fly this path in parallel.
    - total_cost: The total cost of the path, weighting the turn cost against the parallelism.
    """
    start: str
    links: list[Link] = Field(default_factory=list)
    parallelism: int = Field(default=1)
    total_cost: int = Field(default=0)

    @property
    def hubs(self) -> list[str]:
        """The names of every hub in the path, starting with the start hub."""
        return [self.start] + [link.destination for link in self.links]

    @property
    def turn_cost(self) -> int:
        """The number of turns needed to fly the path without waiting."""
        return sum(link.turn_cost for link in self.links)

    @property
    def priority_hubs(self) -> int:
        """The number of priority hubs the path passes through."""
        return sum(1 for link in self.links if link.is_priority)
