from enum import Enum
from pydantic import BaseModel, Field


class HubType(str, Enum):
    start = "start"
    middle = "middle"
    end = "end"


class ZoneType(str, Enum):
    normal = "normal"
    blocked = "blocked"
    restricted = "restricted"
    priority = "priority"


class Hub(BaseModel):
    name: str
    type: HubType
    coords: tuple[int, int]
    zone: ZoneType = Field(default=ZoneType.normal)
    colour: str = Field(default="none")
    max_drones: int = Field(default=1)
