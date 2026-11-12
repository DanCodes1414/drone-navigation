from models.map import Map
from models.hub import Hub, HubType, ZoneType
from models.connection import Connection
from models.drone import Drone
from parsing_errors import (
    ParsingError,
    InvalidLineError,
    InvalidDroneCountError,
    InvalidHubError,
    DuplicateHubError,
    MissingHubError,
    InvalidMetadataError,
    InvalidConnectionError,
)


HUB_PREFIXES: dict[str, HubType] = {
    "start_hub:": HubType.start,
    "hub:": HubType.middle,
    "end_hub:": HubType.end,
}
HUB_METADATA_KEYS: set[str] = {"zone", "color", "max_drones"}
CONNECTION_METADATA_KEYS: set[str] = {"max_link_capacity"}


class MapParser:
    def __init__(self) -> None:
        """Initialise an empty parser state."""
        self.drone_count: int = 0
        self.hubs: dict[str, Hub] = {}
        self.connections: list[Connection] = []
        self.start_hub: Hub | None = None
        self.end_hub: Hub | None = None
        self.line_number: int = 0

    def parse(self, file_name: str) -> Map:
        """Read and parse a map file.

        Args:
            file_name: Path to the map file.

        Returns:
            The parsed Map with its hubs, connections and drones.

        Raises:
            ParsingError: If the file cannot be read or contains any error.
        """
        try:
            with open(file_name, "r", encoding="utf-8") as map_file:
                map_lines: list[str] = map_file.read().splitlines()
        except Exception as e:
            raise ParsingError(f"Cannot read map file '{file_name}': {e}")

        for idx, raw_line in enumerate(map_lines):
            self.line_number = idx + 1
            line = raw_line.split("#", 1)[0].strip()
            if not line:
                continue
            self._parse_line(line)

        if self.drone_count == 0:
            raise InvalidDroneCountError("Missing nb_drones definition")
        if self.start_hub is None:
            raise MissingHubError(HubType.start)
        if self.end_hub is None:
            raise MissingHubError(HubType.end)

        drones = [Drone(id=i, current_hub=self.start_hub.name) for i in range(1, self.drone_count + 1)]
        return Map(hubs=self.hubs, connections=self.connections, drones=drones)

    def _parse_line(self, line: str) -> None:
        """Dispatch a single non-empty, comment-free line to its parser."""
        if line.startswith("nb_drones:"):
            if self.drone_count != 0:
                raise InvalidDroneCountError("nb_drones is defined more than once", self.line_number)
            if self.hubs or self.connections:
                raise InvalidDroneCountError("nb_drones must be the first definition", self.line_number)
            self.drone_count = self._parse_drone_count(line)
            return

        if self.drone_count == 0:
            raise InvalidDroneCountError("The first line must define nb_drones", self.line_number)

        for hub_prefix, hub_type in HUB_PREFIXES.items():
            if line.startswith(hub_prefix):
                parsed_hub = self._parse_hub(line[len(hub_prefix):], hub_type)
                self._add_hub(parsed_hub)
                return

        if line.startswith("connection:"):
            parsed_connection = self._parse_connection(line[len("connection:"):])
            self._add_connection(parsed_connection)
            return

        raise InvalidLineError(f"Unknown line syntax '{line.split()[0]}'", self.line_number)

    def _parse_drone_count(self, line: str) -> int:
        """Parse 'nb_drones: <positive_integer>'."""
        value = line[len("nb_drones:"):].strip()
        drone_count = self._parse_int(value)
        if drone_count is None or drone_count < 1:
            raise InvalidDroneCountError(f"nb_drones must be a positive integer, got '{value}'", self.line_number)
        return drone_count

    def _parse_hub(self, body: str, hub_type: HubType) -> Hub:
        """Parse '<name> <x> <y> [metadata]' into a Hub."""
        fields, metadata = self._split_metadata(body, HUB_METADATA_KEYS)
        if len(fields) != 3:
            raise InvalidHubError("Hub fields must contain '<name> <x> <y>'", self.line_number)
        name, raw_x, raw_y = fields
        self._validate_name(name)
        x = self._parse_int(raw_x, allow_negative=True)
        y = self._parse_int(raw_y, allow_negative=True)
        if x is None or y is None:
            raise InvalidHubError(f"Invalid integer coordinates '{raw_x} {raw_y}' for hub '{name}'", self.line_number)

        colour = metadata.get("color", "none")
        if not (colour.isascii() and colour.isalpha()):
            raise InvalidMetadataError(f"color must contain letters only, got '{colour}'", self.line_number)

        zone = ZoneType.normal
        if "zone" in metadata:
            try:
                zone = ZoneType(metadata["zone"])
            except ValueError:
                allowed_zones = ", ".join(z.value for z in ZoneType)
                raise InvalidMetadataError(
                    f"Invalid zone type '{metadata['zone']}' (expected one of: {allowed_zones})", self.line_number)

        # start and end hubs have no capacity limit: max_drones is ignored
        if hub_type in (HubType.start, HubType.end):
            max_drones = self.drone_count
        elif "max_drones" in metadata:
            max_drones = self._parse_capacity("max_drones", metadata["max_drones"])
        else:
            max_drones = 1

        return Hub(
            name=name,
            type=hub_type,
            coords=(x, y),
            zone=zone,
            colour=colour,
            max_drones=max_drones
        )

    def _add_hub(self, hub: Hub) -> None:
        """Add a hub, rejecting duplicate names and duplicate start/end."""
        if hub.name in self.hubs:
            raise DuplicateHubError(f"Hub '{hub.name}' is already defined", self.line_number)
        if hub.type == HubType.start:
            if self.start_hub is not None:
                raise DuplicateHubError("start_hub is defined more than once", self.line_number)
            self.start_hub = hub
        elif hub.type == HubType.end:
            if self.end_hub is not None:
                raise DuplicateHubError("end_hub is defined more than once", self.line_number)
            self.end_hub = hub
        self.hubs[hub.name] = hub

    def _parse_connection(self, body: str) -> Connection:
        """Parse '<name1>-<name2> [metadata]' into a Connection."""
        fields, metadata = self._split_metadata(body, CONNECTION_METADATA_KEYS)
        if len(fields) != 1 or fields[0].count("-") != 1:
            raise InvalidConnectionError("Connection must be '<zone1>-<zone2> [metadata]'", self.line_number)
        hub1, hub2 = fields[0].split("-")
        for name in (hub1, hub2):
            if name not in self.hubs:
                raise InvalidConnectionError(f"Connection uses undefined hub '{name}'", self.line_number)
        if hub1 == hub2:
            raise InvalidConnectionError(f"Hub '{hub1}' cannot be connected to itself", self.line_number)

        capacity = 1
        if "max_link_capacity" in metadata:
            capacity = self._parse_capacity("max_link_capacity", metadata["max_link_capacity"])
        return Connection(hub1=hub1, hub2=hub2, max_link_capacity=capacity)

    def _add_connection(self, connection: Connection) -> None:
        """Register a connection, rejecting duplicates in either direction."""
        for existing_connection in self.connections:
            if {connection.hub1, connection.hub2} == {existing_connection.hub1, existing_connection.hub2}:
                raise InvalidConnectionError(
                    f"Duplicate connection between '{connection.hub1}' and '{connection.hub2}'",
                    self.line_number
                )
        self.connections.append(connection)

    def _split_metadata(self, body: str, allowed_keys: set[str]) -> tuple[list[str], dict[str, str]]:
        """Split a line body into its fields and its [key=value] metadata.

        Returns:
            The whitespace-separated fields before the metadata block, and
            the metadata as a dict (empty if there is no block).
        """
        if "[" not in body:
            if "]" in body:
                raise InvalidMetadataError("Unmatched ']'", self.line_number)
            return body.split(), {}

        metadata_start = body.index("[")
        fields_part, metadata_part = body[:metadata_start], body[metadata_start:].strip()
        if not metadata_part.endswith("]") or metadata_part.count("[") != 1 or metadata_part.count("]") != 1:
            raise InvalidMetadataError("Metadata must be a single [] block at the end of the line", self.line_number)

        metadata: dict[str, str] = {}
        for tag in metadata_part[1:-1].split():
            key, sep, value = tag.partition("=")
            if not sep or not key or not value or "=" in value:
                raise InvalidMetadataError(f"Invalid metadata tag '{tag}' (expected key=value)", self.line_number)
            if key not in allowed_keys:
                raise InvalidMetadataError(
                    f"Unknown metadata key '{key}' (expected one of: {', '.join(allowed_keys)})", self.line_number)
            if key in metadata:
                raise InvalidMetadataError(f"Duplicate metadata key '{key}'", self.line_number)
            metadata[key] = value
        return fields_part.split(), metadata

    def _parse_capacity(self, key: str, value: str) -> int:
        """Parse a capacity value that must be a positive integer."""
        capacity = self._parse_int(value)
        if capacity is None or capacity < 1:
            raise InvalidMetadataError(f"{key} must be a positive integer, got '{value}'", self.line_number)
        return capacity

    def _validate_name(self, name: str) -> None:
        """Reject zone names containing dashes or brackets."""
        if "-" in name:
            raise InvalidHubError(f"Hub name '{name}' must not contain dashes", self.line_number)
        if "[" in name or "]" in name:
            raise InvalidHubError(f"Hub name '{name}' must not contain brackets", self.line_number)

    @staticmethod
    def _parse_int(value: str, allow_negative: bool = False) -> int | None:
        """Parse an integer, returning None if it is invalid.

        Unlike int(), this rejects forms such as '+3', '1_000' or ' 4'.
        """
        digits = value[1:] if allow_negative and value.startswith("-") else value
        if not digits.isascii() or not digits.isdigit():
            return None
        return int(value)
