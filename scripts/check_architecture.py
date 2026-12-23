#!/usr/bin/env python3
"""Gate 4: regras estruturais que ruff, mypy e import-linter nao expressam.

Uso: python scripts/check_architecture.py [diretorio_src]
Sai com codigo 1 se houver violacao. Usa apenas a biblioteca padrao.
"""

import ast
import re
import sys
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "src")
SHARED_ALLOWED = {"id_vo.py", "errors.py", "unit_of_work.py", "pagination.py", "event.py"}
FORBIDDEN_USECASE_DIRS = {"_shared", "cross", "multi", "common", "shared"}
# Submodulos de I/O da stdlib que o import-linter nao consegue proibir isoladamente.
STDLIB_IO = ("http.client", "http.server", "urllib.request", "ftplib", "smtplib", "shutil")

# (regex do diretorio, sufixos aceitos)
NAMING = [
    (r"domain/(?!_shared$)[^/]+",
     r"(_entity|_vo|_repository|_queries|_gateway)\.py|errors\.py|events\.py"),
    (r"usecase/[^/]+", r".+(_usecase|_dto)\.py"),
    (r"infra/repository/[^/]+", r".+(_repository|_mapper)\.py"),
    (r"infra/queries/[^/]+", r".+_queries\.py"),
    (r"infra/http/(?!middleware$)[^/]+", r".+(_handler|_routes)\.py"),
]

violations: list[tuple[Path, str, str]] = []


def report(path: Path, rule: str, message: str) -> None:
    violations.append((path, rule, message))


def imported_modules(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
            names.update(f"{node.module}.{alias.name}" for alias in node.names)
    return names


def decorator_names(node: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    return {
        ast.unparse(d.func if isinstance(d, ast.Call) else d) for d in node.decorator_list
    }


def methods(cls: ast.ClassDef) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    return [n for n in cls.body if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)]


def classes(tree: ast.Module) -> list[ast.ClassDef]:
    return [n for n in tree.body if isinstance(n, ast.ClassDef)]


if not SRC.is_dir():
    sys.exit(f"check_architecture: diretorio '{SRC}' nao existe")

files = sorted(p for p in SRC.rglob("*.py") if "__pycache__" not in p.parts)
trees: dict[Path, ast.Module] = {}
for path in files:
    try:
        trees[path] = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except SyntaxError as error:
        report(path, "syntax", str(error))

# Entidades e VOs so podem ser instanciados no proprio modulo (equivale a construtor privado).
guarded = {
    cls.name: path
    for path, tree in trees.items()
    if path.name.endswith(("_entity.py", "_vo.py"))
    for cls in classes(tree)
}

for path, tree in trees.items():
    rel = path.relative_to(SRC)
    posix = rel.as_posix()
    parent = rel.parent.as_posix()
    name = path.name
    layer = rel.parts[0]
    is_test = name.endswith("_test.py")
    is_init = name == "__init__.py"

    if not re.fullmatch(r"_{0,2}[a-z0-9]+(_[a-z0-9]+)*(__)?\.py", name):
        report(path, "snake-case", "Nome de arquivo deve ser snake_case.")

    if is_init:
        if tree.body and posix != "infra/http/__init__.py":
            report(path, "no-barrel", "__init__.py deve ficar vazio; importe do modulo especifico.")
        continue

    if is_test:
        source = path.with_name(name.removesuffix("_test.py") + ".py")
        if not source.exists():
            report(path, "orphan-test", f"Teste sem modulo irmao: {source.name}.")
        continue

    if parent == "domain/_shared" and name not in SHARED_ALLOWED:
        report(path, "shared-whitelist", f"domain/_shared aceita apenas {sorted(SHARED_ALLOWED)}.")

    for directory, pattern in NAMING:
        if re.fullmatch(directory, parent):
            matcher = rf".*({pattern})" if parent.startswith("domain/") else pattern
            if not re.fullmatch(matcher, name):
                report(path, "naming-suffix", f"Arquivo nao esperado em {parent}/.")
            break

    if layer == "usecase" and len(rel.parts) > 2 and rel.parts[1] in FORBIDDEN_USECASE_DIRS:
        report(path, "usecase-forbidden-folder", f"usecase/{rel.parts[1]}/ e proibido.")

    imports = imported_modules(tree)

    if posix != "config/env.py":
        for node in ast.walk(tree):
            direct = isinstance(node, ast.Attribute) and ast.unparse(node) in {
                "os.environ", "os.getenv",
            }
            aliased = isinstance(node, ast.ImportFrom) and node.module == "os" and any(
                a.name in {"environ", "getenv"} for a in node.names
            )
            if direct or aliased:
                report(path, "env-outside-config", "Variaveis de ambiente so em config/env.py.")

    if layer in {"domain", "usecase"}:
        for module in sorted(imports):
            if any(module == m or module.startswith(m + ".") for m in STDLIB_IO):
                report(path, "io-in-core", f"{layer}/ nao pode importar '{module}'.")
        if any(isinstance(n, ast.Call) and ast.unparse(n.func) == "open" for n in ast.walk(tree)):
            report(path, "io-in-core", f"{layer}/ nao pode usar open().")

    if layer == "domain":
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and (
                node.name in {"__set__", "__setattr__"}
                or any(d.endswith(".setter") for d in decorator_names(node))
            ):
                report(path, "no-setter-in-domain", "Use um metodo com nome de dominio.")
        if name.endswith(("_entity.py", "_vo.py")):
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Attribute)
                    and isinstance(node.ctx, ast.Store)
                    and ast.unparse(node.value) == "self"
                    and not node.attr.startswith("_")
                ):
                    report(path, "public-attribute", f"self.{node.attr} deve ser privado (_).")

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            called = ast.unparse(node.func)
            if called in guarded and guarded[called] != path:
                report(path, "private-constructor", f"Use {called}.create() ou .restore().")

    required = {"_entity.py": {"create", "restore"}, "_vo.py": {"create"}}
    for suffix, factories in required.items():
        if name.endswith(suffix) and name != "id_vo.py":
            for cls in classes(tree):
                found = {m.name for m in methods(cls) if "classmethod" in decorator_names(m)}
                for missing in sorted(factories - found):
                    report(path, "factory", f"{cls.name} precisa de @classmethod {missing}().")

    if name.endswith("_usecase.py"):
        use_cases = [c for c in classes(tree) if c.name.endswith("UseCase")]
        if not use_cases:
            report(path, "usecase-shape", "Nenhuma classe *UseCase encontrada.")
        for cls in use_cases:
            public = [m.name for m in methods(cls) if not m.name.startswith("_")]
            if public != ["execute"]:
                report(path, "single-execute", f"{cls.name}: metodos publicos {public}.")
        if not path.with_name(name.removesuffix("_usecase.py") + "_dto.py").exists():
            report(path, "missing-dto", "Falta o arquivo _dto.py correspondente.")
        if name.startswith(("list_", "search_")):
            dto = path.with_name(name.removesuffix("_usecase.py") + "_dto.py")
            if dto.exists() and "PageInput" not in dto.read_text(encoding="utf-8"):
                report(dto, "list-page-input", "Entrada de list/search precisa de PageInput.")

    is_handler = name.endswith("_handler.py") and layer == "infra" and parent != "infra/http"
    if is_handler:
        if not any(m.name == "handle" for c in classes(tree) for m in methods(c)):
            report(path, "handler-method", "Handler precisa do metodo handle().")
        if any(isinstance(n, ast.Try | ast.TryStar) for n in ast.walk(tree)):
            report(path, "try-in-handler", "Deixe o erro subir para o error_handler.")
        for module in sorted(imports):
            if module.startswith(("infra.repository", "infra.queries", "infra.gateway")):
                report(path, "handler-imports-infra", f"Receba um use case, nao '{module}'.")

    for kind in ("repository", "queries"):
        match = re.fullmatch(rf"infra/{kind}/([^/]+)/\1_(?!in_memory_)\w+_{kind}\.py", posix)
        if match:
            fake = path.with_name(f"{match[1]}_in_memory_{kind}.py")
            if not fake.exists():
                report(path, "missing-in-memory", f"Falta o fake {fake.name}.")

    # DTOs, erros e dataclasses/schemas nao contam para "uma classe por arquivo".
    if name != "errors.py" and not name.endswith(("_dto.py", "_handler.py")) and name != "types.py":
        counted = [
            c for c in classes(tree)
            if not any(d.endswith("dataclass") for d in decorator_names(c))
        ]
        if len(counted) > 1:
            report(path, "one-class-per-file", f"{len(counted)} classes no mesmo arquivo.")


def module_name(path: Path) -> str:
    parts = path.relative_to(SRC).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


modules = {module_name(p): p for p in trees}
graph = {
    module: imported_modules(trees[path]) & modules.keys() - {module}
    for module, path in modules.items()
}
try:
    TopologicalSorter(graph).prepare()
except CycleError as error:
    cycle: list[str] = error.args[1]
    report(modules[cycle[0]], "circular-import", " -> ".join(reversed(cycle)))

if not violations:
    print("check_architecture: sem violacoes")
    sys.exit(0)

print(f"check_architecture: {len(violations)} violacao(oes)", file=sys.stderr)
for path, rule, message in violations:
    print(f"  [{rule}] {path}: {message}", file=sys.stderr)
sys.exit(1)
