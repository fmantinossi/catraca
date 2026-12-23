from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from infra.http.types import HttpRequest


class Views:
    """Renderiza templates/. Todo template recebe `user`, `form` e `form_error`."""

    def __init__(self, directory: Path) -> None:
        self._environment = Environment(
            loader=FileSystemLoader(directory),
            autoescape=True,
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def render(self, template: str, req: HttpRequest, **context: object) -> str:
        return self._environment.get_template(template).render(
            user=req.user, form=req.form, form_error=req.form_error, **context
        )
