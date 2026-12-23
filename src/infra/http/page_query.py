"""Paginacao das listas pela query string: ?page=2."""

import re

from domain._shared.pagination import PageInput
from infra.http.types import HttpRequest

_PAGE_SIZE = 100
_PAGE = re.compile(r"[1-9][0-9]{0,5}")


def page_input(req: HttpRequest) -> PageInput:
    """Valor ausente ou invalido abre a primeira pagina."""
    raw = req.query.get("page", "")
    return PageInput(page=int(raw) if _PAGE.fullmatch(raw) else 1, page_size=_PAGE_SIZE)
