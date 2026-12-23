from collections.abc import Callable
from typing import Protocol


class UnitOfWork(Protocol):
    def run[T](self, work: Callable[[], T]) -> T:
        """Executa `work` em uma transacao: tudo e gravado, ou nada."""
        ...
