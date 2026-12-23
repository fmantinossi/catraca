from sqlalchemy import Engine, create_engine

# Threads de requisicao do Starlette (limite padrao do anyio). Cada uma usa uma conexao por vez.
REQUEST_THREADS = 40
_IDLE_CONNECTIONS = 10


def build_engine(database_url: str) -> Engine:
    """O pool comporta todas as threads de requisicao sem fila por conexao.

    A soma dos processos precisa caber no max_connections do Postgres (compose.yaml).
    """
    return create_engine(
        database_url,
        pool_size=_IDLE_CONNECTIONS,
        max_overflow=REQUEST_THREADS - _IDLE_CONNECTIONS,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )
