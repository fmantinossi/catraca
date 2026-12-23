"""Processo que aplica as respostas do gateway: raiz de composicao e laco.

As cobrancas pendentes ficam no banco; parar e subir de novo retoma de onde parou.
"""

import logging
import signal
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from threading import Event as StopSignal

from compose_shared import build_shared
from config.env import Config, load_config
from domain.payment.charge_id_vo import ChargeId
from domain.payment.charge_repository import ChargeRepository
from infra.repository.event.event_sqlalchemy_repository import EventSqlAlchemyRepository
from infra.repository.payment.charge_sqlalchemy_repository import ChargeSqlAlchemyRepository
from infra.repository.ticket.ticket_sqlalchemy_repository import TicketSqlAlchemyRepository
from usecase.ticket.settle_charge_dto import SettleChargeInput
from usecase.ticket.settle_charge_usecase import SettleChargeUseCase

_POLL_SECONDS = 0.2
_RETRY_AFTER = timedelta(seconds=1)
# Atualizado enquanto o laco anda e o banco responde; o healthcheck do Compose confere a idade.
_HEARTBEAT = Path("/tmp/worker-heartbeat")

_logger = logging.getLogger("catraca.worker")


class ChargeWorker:
    def __init__(
        self,
        charges: ChargeRepository,
        settle_charge: SettleChargeUseCase,
        clock: Callable[[], datetime],
        heartbeat: Path,
    ) -> None:
        self._charges = charges
        self._settle_charge = settle_charge
        self._clock = clock
        self._heartbeat = heartbeat
        # Cobrancas que falharam e quando tentar de novo, para nao repetir o erro a cada volta.
        self._retry_at: dict[ChargeId, datetime] = {}

    def run(self, stop: StopSignal) -> None:
        """Repete ate `stop`. Nem banco fora do ar nem erro inesperado encerram o laco."""
        while not stop.is_set():
            try:
                self._settle_due(stop)
            except Exception:
                _logger.exception("Falha ao buscar cobrancas; nova tentativa em instantes")
                stop.wait(1)
            stop.wait(_POLL_SECONDS)

    def _settle_due(self, stop: StopSignal) -> None:
        now = self._clock()
        due = self._charges.list_due_ids(now)
        self._heartbeat.touch()
        self._retry_at = {key: at for key, at in self._retry_at.items() if key in set(due)}
        for charge_id in due:
            if stop.is_set():
                return
            if now < self._retry_at.get(charge_id, now):
                continue
            try:
                # Uma transacao por cobranca: o erro de uma nao desfaz nem impede as outras.
                self._settle_charge.execute(SettleChargeInput(charge_id.value))
            except Exception:
                _logger.exception("Falha ao aplicar a cobranca %s", charge_id.value)
                self._retry_at[charge_id] = now + _RETRY_AFTER
            self._heartbeat.touch()


def build_worker(config: Config, heartbeat: Path = _HEARTBEAT) -> ChargeWorker:
    shared = build_shared(config)
    charges = ChargeSqlAlchemyRepository(shared.engine)
    settle_charge = SettleChargeUseCase(
        shared.unit_of_work,
        EventSqlAlchemyRepository(shared.engine),
        TicketSqlAlchemyRepository(shared.engine),
        charges,
        shared.clock,
    )
    return ChargeWorker(charges, settle_charge, shared.clock, heartbeat)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    stop = StopSignal()
    for received in (signal.SIGTERM, signal.SIGINT):
        signal.signal(received, lambda *_: stop.set())
    _logger.info("Worker do gateway no ar")
    build_worker(load_config()).run(stop)
    _logger.info("Worker do gateway encerrado")


if __name__ == "__main__":
    main()
