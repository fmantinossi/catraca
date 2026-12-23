"""Cookie da sessao. SameSite=Lax impede que outro site envie POSTs autenticados."""

from domain.session.session_entity import SESSION_LIFETIME

SESSION_COOKIE = "catraca_session"
_ATTRIBUTES = "Path=/; HttpOnly; SameSite=Lax"


def start_session_header(token: str) -> dict[str, str]:
    max_age = int(SESSION_LIFETIME.total_seconds())
    return {"Set-Cookie": f"{SESSION_COOKIE}={token}; Max-Age={max_age}; {_ATTRIBUTES}"}


def end_session_header() -> dict[str, str]:
    return {"Set-Cookie": f"{SESSION_COOKIE}=; Max-Age=0; {_ATTRIBUTES}"}
