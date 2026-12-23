from typing import Protocol


class DatabaseHealthGateway(Protocol):
    def is_available(self) -> bool: ...
