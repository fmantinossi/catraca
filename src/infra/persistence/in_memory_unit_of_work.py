from collections.abc import Callable


class InMemoryUnitOfWork:
    """Fake: executa direto, sem desfazer nada em caso de erro."""

    def run[T](self, work: Callable[[], T]) -> T:
        return work()
