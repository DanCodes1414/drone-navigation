from pydantic import BaseModel, Field
from models.connection import Connection


class Link(BaseModel):
    """
    One direction of travel along a connection, as seen from the hub the drone is leaving.

    Each Connection produces two Links, one per direction. Both Links refer to the same
    Connection object, so the link capacity and occupancy are shared by both directions.

    Attributes:
    - destination: The name of the hub this link leads to.
    - turn_cost: Turns needed to reach the destination (2 for a restricted hub, otherwise 1).
    - is_priority: Whether the destination is a priority hub.
    - connection: The shared Connection this link travels along.
    """
    destination: str
    turn_cost: int = Field(default=1)
    is_priority: bool = Field(default=False)
    is_blocked: bool = Field(default=False)
    connection: Connection
