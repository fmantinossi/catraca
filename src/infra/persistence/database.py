from sqlalchemy import Engine, create_engine


def build_engine(database_url: str) -> Engine:
    """O pool comporta todas as threads de requisicao (40) sem fila por conexao."""
    return create_engine(
        database_url,
        pool_size=10,
        max_overflow=30,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )
