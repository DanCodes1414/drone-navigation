from models.hub import HubType


class ParsingError(Exception):
    """Base class for parsing errors.

    Args:
        cause: Description of what went wrong.
        line_number: Line in the map file, if the error is tied to one.
    """
    def __init__(self, cause: str, line_number: int | None = None) -> None:
        self.cause = cause
        self.line_number = line_number
        if line_number is None:
            super().__init__(cause)
        else:
            super().__init__(f"Line {line_number}: {cause}")


class InvalidLineError(ParsingError):
    """Raised when a line in the map file is syntactically invalid."""
    pass


class InvalidDroneCountError(ParsingError):
    """Raised when nb_drones is missing or not a positive integer."""
    pass


class InvalidHubError(ParsingError):
    """Raised when a hub has an invalid name or coordinates."""
    pass


class DuplicateHubError(ParsingError):
    """Raised when a hub name, start_hub or end_hub is defined twice."""
    pass


class MissingHubError(ParsingError):
    """Raised when a required start or end hub is missing in the map file."""
    def __init__(self, hub_type: HubType) -> None:
        super().__init__(f"Missing {hub_type.value}_hub definition")


class InvalidMetadataError(ParsingError):
    """Raised when a [metadata] block is malformed or has invalid values."""
    pass


class InvalidConnectionError(ParsingError):
    """Raised when a connection is malformed, unknown or duplicated."""
    pass
