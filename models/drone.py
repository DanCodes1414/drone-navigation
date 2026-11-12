from pydantic import BaseModel


class Drone(BaseModel):
    id: int
    current_hub: str
