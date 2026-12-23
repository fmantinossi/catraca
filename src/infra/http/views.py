from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from infra.http.formats import brl, date_time, date_time_input, price_input
from infra.http.types import HttpRequest


class Views:
    """Renderiza templates/.

    Todo template recebe `user`, `form`, `form_error`, `notice` e `section_message`.
    """

    def __init__(self, directory: Path) -> None:
        self._environment = Environment(
            loader=FileSystemLoader(directory),
            autoescape=True,
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self._environment.filters.update(
            brl=brl, date_time=date_time, date_time_input=date_time_input, price_input=price_input
        )

    def render(self, template: str, req: HttpRequest, **context: object) -> str:
        return self._environment.get_template(template).render(
            user=req.user,
            form=req.form,
            form_error=req.form_error,
            notice=req.notice,
            section_message=req.section_message,
            **context,
        )
