from dataclasses import dataclass

from domain._shared.pagination import PageInput


@dataclass(frozen=True, slots=True)
class ListStorefrontEventsInput:
    page: PageInput
