"""Source locations shared by the frontend and the Lean driver."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Location:
    line: int
    column: int


class FrontendError(Exception):
    def __init__(self, location: Location, message: str):
        super().__init__(message)
        self.location = location


@dataclass(frozen=True)
class Generated:
    source: str
    # One source anchor per generated line, including unmapped scaffolding.
    locations: tuple[Location | None, ...]

    def location(self, line: int) -> Location | None:
        if 1 <= line <= len(self.locations):
            return self.locations[line - 1]
        return None
