from collections.abc import Callable
from dataclasses import dataclass

from domain.event.event_queries import EventView


def _no_data(_: EventView) -> None:
    return None


@dataclass(frozen=True, slots=True)
class ManageSection:
    """Uma secao da pagina de gestao do evento.

    O template recebe `event`, `section.data` (o que `load` devolver) e o que toda pagina recebe.
    `load` so roda depois de conferida a posse: `event.organizer_id` e quem fez a requisicao.
    """

    template: str
    load: Callable[[EventView], object] = _no_data
