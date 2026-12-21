"""Reglas puras de arquitectura para AMI NEXT.

Cada funcion recibe {ruta_relativa: codigo_fuente} y devuelve una lista de
Violation con ruta, linea y motivo.
"""

from __future__ import annotations

import ast
import io
import re
import tokenize
from dataclasses import dataclass
from typing import Any, Iterable, Mapping


@dataclass(frozen=True, slots=True)
class Violation:
    ruta: str
    linea: int
    motivo: str


def _normalize_path(path: str) -> str:
    normalized = path.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    for prefix in ("src/ami_next/", "ami_next/"):
        if normalized.startswith(prefix):
            return normalized[len(prefix) :]
    return normalized


def _is_in_package(path: str, package: str) -> bool:
    return _normalize_path(path).startswith(package + "/")


def _parse(source: str) -> ast.Module:
    return ast.parse(source)


def _package_import_bases() -> tuple[str, ...]:
    return (
        "ami_next",
        "ami_next.domain",
        "ami_next.domain.models",
        "ami_next.domain.values",
        "ami_next.domain.services",
        "ami_next.application",
        "ami_next.application.ports",
    )


def _iter_import_targets(tree: ast.AST) -> Iterable[tuple[str, int]]:
    package_bases = _package_import_bases()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name, node.lineno
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level or not base:
                continue
            if base in package_bases:
                for alias in node.names:
                    if alias.name == "*":
                        yield base, node.lineno
                    else:
                        yield f"{base}.{alias.name}", node.lineno
            else:
                yield base, node.lineno


def _matches_module_prefix(module: str, prefix: str) -> bool:
    return module == prefix or module.startswith(prefix + ".")


def _root_name(node: ast.AST) -> str | None:
    current = node
    while isinstance(current, ast.Attribute):
        current = current.value
    if isinstance(current, ast.Name):
        return current.id
    return None


@dataclass(frozen=True, slots=True)
class _CallAliases:
    datetime_names: frozenset[str]
    time_module_names: frozenset[str]
    time_function_names: frozenset[str]
    os_names: frozenset[str]
    os_environ_names: frozenset[str]


def _collect_call_aliases(tree: ast.AST) -> _CallAliases:
    datetime_names = {"datetime"}
    time_module_names = {"time"}
    time_function_names: set[str] = set()
    os_names = {"os"}
    os_environ_names: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                bound = alias.asname or alias.name.split(".")[0]
                if alias.name == "datetime":
                    datetime_names.add(bound)
                elif alias.name == "time":
                    time_module_names.add(bound)
                elif alias.name == "os":
                    os_names.add(bound)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            if node.module == "datetime":
                for alias in node.names:
                    if alias.name == "datetime":
                        datetime_names.add(alias.asname or "datetime")
            elif node.module == "time":
                for alias in node.names:
                    if alias.name != "*":
                        time_function_names.add(alias.asname or alias.name)
            elif node.module == "os":
                for alias in node.names:
                    if alias.name == "environ":
                        os_environ_names.add(alias.asname or "environ")

    return _CallAliases(
        datetime_names=frozenset(datetime_names),
        time_module_names=frozenset(time_module_names),
        time_function_names=frozenset(time_function_names),
        os_names=frozenset(os_names),
        os_environ_names=frozenset(os_environ_names),
    )


def _is_datetime_call(
    call: ast.Call, aliases: _CallAliases, attributes: tuple[str, ...]
) -> bool:
    func = call.func
    if not isinstance(func, ast.Attribute) or func.attr not in attributes:
        return False
    return _root_name(func) in aliases.datetime_names


def _is_time_call(call: ast.Call, aliases: _CallAliases) -> bool:
    func = call.func
    if isinstance(func, ast.Attribute):
        return _root_name(func) in aliases.time_module_names
    if isinstance(func, ast.Name):
        return func.id in aliases.time_function_names
    return False


def _is_os_environ_access(node: ast.AST, aliases: _CallAliases) -> bool:
    if isinstance(node, ast.Attribute) and node.attr == "environ":
        return _root_name(node) in aliases.os_names
    if isinstance(node, ast.Name):
        return node.id in aliases.os_environ_names
    return False


def _violations_for_calls(
    path: str,
    tree: ast.AST,
    *,
    datetime_attributes: tuple[str, ...] = (),
    forbid_time: bool = False,
    forbid_os_environ: bool = False,
) -> list[Violation]:
    aliases = _collect_call_aliases(tree)
    violations: list[Violation] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if datetime_attributes and _is_datetime_call(
                node, aliases, datetime_attributes
            ):
                root = _root_name(node.func)
                violations.append(
                    Violation(
                        path,
                        node.lineno,
                        f"llamada prohibida a {root}.{getattr(node.func, 'attr', '')}",
                    )
                )
            elif forbid_time and _is_time_call(node, aliases):
                violations.append(
                    Violation(path, node.lineno, "llamada prohibida a time.*")
                )
        if forbid_os_environ and _is_os_environ_access(node, aliases):
            violations.append(
                Violation(path, node.lineno, "acceso prohibido a os.environ")
            )
    return violations


# --- T-27: domain/ puro ---

_T27_FORBIDDEN_MODULES = (
    "sqlite3",
    "fastapi",
    "requests",
    "os",
    "pathlib",
    "socket",
    "subprocess",
    "http",
    "urllib",
    "time",
    "random",
    "uuid",
    "shutil",
    "ami_next.application",
    "ami_next.infrastructure",
    "ami_next.interfaces",
    "experimental",
)


def check_t27_domain_purity(sources: Mapping[str, str]) -> list[Violation]:
    violations: list[Violation] = []
    for path in sorted(sources):
        if not _is_in_package(path, "domain"):
            continue
        tree = _parse(sources[path])
        for target, line in _iter_import_targets(tree):
            for forbidden in _T27_FORBIDDEN_MODULES:
                if _matches_module_prefix(target, forbidden):
                    violations.append(
                        Violation(
                            path,
                            line,
                            f"import prohibido en domain: {target}",
                        )
                    )
                    break
        violations.extend(
            _violations_for_calls(
                path,
                tree,
                datetime_attributes=("now", "utcnow", "today"),
                forbid_os_environ=True,
            )
        )
    return violations


# --- T-28: application/ no depende de infraestructura ni de relojes/red ---

_T28_FORBIDDEN_MODULES = (
    "ami_next.infrastructure",
    "sqlite3",
    "os",
    "pathlib",
    "requests",
    "fastapi",
    "time",
)


def check_t28_application_purity(sources: Mapping[str, str]) -> list[Violation]:
    violations: list[Violation] = []
    for path in sorted(sources):
        if not _is_in_package(path, "application"):
            continue
        tree = _parse(sources[path])
        for target, line in _iter_import_targets(tree):
            for forbidden in _T28_FORBIDDEN_MODULES:
                if _matches_module_prefix(target, forbidden):
                    violations.append(
                        Violation(
                            path,
                            line,
                            f"import prohibido en application: {target}",
                        )
                    )
                    break
        violations.extend(
            _violations_for_calls(
                path,
                tree,
                datetime_attributes=("now", "utcnow"),
            )
        )
    return violations


# --- T-29: infrastructure/ solo imports de dominio permitidos ---

# EXCEPCION [PROPUESTA, decision D-0xx pendiente]:
# ami_next.domain.services.snapshot_factory se permite solo por
# SnapshotFactory.rehydrate.
_T29_ALLOWED_DOMAIN_MODULES = (
    "ami_next.domain.errors",
    "ami_next.domain.canonical",
    "ami_next.domain.temporal",
    "ami_next.domain.models",
    "ami_next.domain.values",
    "ami_next.domain.services.snapshot_factory",
    "ami_next.application.ports",
)


def _is_allowed_t29_module(module: str) -> bool:
    return any(
        _matches_module_prefix(module, allowed)
        for allowed in _T29_ALLOWED_DOMAIN_MODULES
    )


def check_t29_infrastructure_domain_imports(
    sources: Mapping[str, str],
) -> list[Violation]:
    violations: list[Violation] = []
    for path in sorted(sources):
        if not _is_in_package(path, "infrastructure"):
            continue
        tree = _parse(sources[path])
        for target, line in _iter_import_targets(tree):
            if target == "ami_next" or target.startswith("ami_next."):
                if not _is_allowed_t29_module(target):
                    violations.append(
                        Violation(
                            path,
                            line,
                            f"import de dominio/aplicacion no permitido en infrastructure: {target}",
                        )
                    )
    return violations


# --- T-33: sin imports experimentales ---


def check_t33_no_experimental_imports(sources: Mapping[str, str]) -> list[Violation]:
    violations: list[Violation] = []
    for path in sorted(sources):
        tree = _parse(sources[path])
        for target, line in _iter_import_targets(tree):
            if _matches_module_prefix(target, "experimental") or _matches_module_prefix(
                target, "ami_next.experimental"
            ):
                violations.append(
                    Violation(
                        path,
                        line,
                        f"import experimental prohibido: {target}",
                    )
                )
    return violations


# --- T-X1: sqlite3 solo en infrastructure/persistence/ ---


def check_tx1_sqlite3_only_in_persistence(
    sources: Mapping[str, str],
) -> list[Violation]:
    violations: list[Violation] = []
    for path in sorted(sources):
        in_persistence = _is_in_package(
            path, "infrastructure/persistence"
        )
        tree = _parse(sources[path])
        for target, line in _iter_import_targets(tree):
            if _matches_module_prefix(target, "sqlite3") and not in_persistence:
                violations.append(
                    Violation(
                        path,
                        line,
                        f"sqlite3 solo permitido en infrastructure/persistence/: {target}",
                    )
                )
    return violations


# --- T-X2: reloj y time.* solo en infrastructure/clock/system_clock.py ---


def check_tx2_clock_calls_only_in_system_clock(
    sources: Mapping[str, str],
) -> list[Violation]:
    violations: list[Violation] = []
    allowed_path = "infrastructure/clock/system_clock.py"
    for path in sorted(sources):
        if _normalize_path(path) == allowed_path:
            continue
        tree = _parse(sources[path])
        violations.extend(
            _violations_for_calls(
                path,
                tree,
                datetime_attributes=("now", "utcnow", "today"),
                forbid_time=True,
            )
        )
    return violations


# --- T-30 / T-31: soporte de decoradores dataclass ---


def _dataclass_decorator_info(decorator: ast.AST) -> tuple[bool, bool, bool]:
    """Devuelve (es_dataclass, frozen_true, slots_true) para un decorador."""
    if isinstance(decorator, ast.Call):
        func = decorator.func
        call = decorator
    else:
        func = decorator
        call = None

    is_dataclass = (
        isinstance(func, ast.Name) and func.id == "dataclass"
    ) or (isinstance(func, ast.Attribute) and func.attr == "dataclass")
    if not is_dataclass:
        return False, False, False

    frozen = False
    slots = False
    if call is not None:
        for keyword in call.keywords:
            if (
                isinstance(keyword.value, ast.Constant)
                and keyword.value.value is True
            ):
                if keyword.arg == "frozen":
                    frozen = True
                elif keyword.arg == "slots":
                    slots = True
    return True, frozen, slots


def _dataclass_decorators(class_node: ast.ClassDef) -> list[ast.AST]:
    decorators: list[ast.AST] = []
    for decorator in class_node.decorator_list:
        is_dataclass, _frozen, _slots = _dataclass_decorator_info(decorator)
        if is_dataclass:
            decorators.append(decorator)
    return decorators


# --- T-30: dataclasses de domain con frozen=True y slots=True ---


def check_t30_domain_dataclasses_are_frozen_slotted(
    sources: Mapping[str, str],
) -> list[Violation]:
    violations: list[Violation] = []
    for path in sorted(sources):
        if not _is_in_package(path, "domain"):
            continue
        tree = _parse(sources[path])
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            for decorator in _dataclass_decorators(node):
                _is_dc, frozen, slots = _dataclass_decorator_info(decorator)
                if not frozen or not slots:
                    violations.append(
                        Violation(
                            path,
                            decorator.lineno,
                            (
                                f"clase dataclass {node.name} en domain debe usar "
                                "@dataclass(frozen=True, slots=True)"
                            ),
                        )
                    )
    return violations


# --- T-31: campos inmutables y sin float en domain ---

_T31_FORBIDDEN_ANNOTATION_NAMES = frozenset(
    {
        "list",
        "dict",
        "set",
        "List",
        "Dict",
        "Set",
        "MutableMapping",
        "MutableSequence",
        "MutableSet",
        "bytearray",
        "float",
    }
)


def _forbidden_annotation_names(annotation: ast.AST) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(annotation):
        if isinstance(node, ast.Name):
            name = node.id
        elif isinstance(node, ast.Attribute):
            name = node.attr
        else:
            continue
        if name in _T31_FORBIDDEN_ANNOTATION_NAMES:
            found.add(name)
    return found


def check_t31_domain_value_constraints(
    sources: Mapping[str, str],
) -> list[Violation]:
    violations: list[Violation] = []
    for path in sorted(sources):
        if not _is_in_package(path, "domain"):
            continue
        tree = _parse(sources[path])
        is_model_or_value = _is_in_package(
            path, "domain/models"
        ) or _is_in_package(path, "domain/values")

        if is_model_or_value:
            for node in ast.walk(tree):
                if not isinstance(node, ast.ClassDef):
                    continue
                if not _dataclass_decorators(node):
                    continue
                for statement in node.body:
                    if not isinstance(statement, ast.AnnAssign):
                        continue
                    for name in sorted(
                        _forbidden_annotation_names(statement.annotation)
                    ):
                        violations.append(
                            Violation(
                                path,
                                statement.lineno,
                                (
                                    f"tipo prohibido en campo de {node.name}: "
                                    f"{name}"
                                ),
                            )
                        )

        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, float):
                violations.append(
                    Violation(
                        path,
                        node.lineno,
                        "constante float prohibida en domain",
                    )
                )
            elif isinstance(node, ast.Call):
                func = node.func
                is_float_call = (
                    isinstance(func, ast.Name) and func.id == "float"
                ) or (
                    isinstance(func, ast.Attribute) and func.attr == "float"
                )
                if is_float_call:
                    violations.append(
                        Violation(
                            path,
                            node.lineno,
                            "llamada a float() prohibida en domain",
                        )
                    )
    return violations


# --- T-32: solo SnapshotFactory construye MarketSnapshot / MarketPreview ---


def check_t32_market_snapshot_only_in_factory(
    sources: Mapping[str, str],
) -> list[Violation]:
    violations: list[Violation] = []
    allowed_path = "domain/services/snapshot_factory.py"
    for path in sorted(sources):
        if _normalize_path(path) == allowed_path:
            continue
        tree = _parse(sources[path])
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            is_market_snapshot_call = (
                isinstance(func, ast.Name) and func.id == "MarketSnapshot"
            ) or (
                isinstance(func, ast.Attribute)
                and func.attr == "MarketSnapshot"
            )
            if is_market_snapshot_call:
                violations.append(
                    Violation(
                        path,
                        node.lineno,
                        "MarketSnapshot solo puede construirse en SnapshotFactory",
                    )
                )
    return violations


def check_t32_market_preview_only_in_factory(
    sources: Mapping[str, str],
) -> list[Violation]:
    violations: list[Violation] = []
    allowed_path = "domain/services/snapshot_factory.py"
    for path in sorted(sources):
        if _normalize_path(path) == allowed_path:
            continue
        tree = _parse(sources[path])
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            is_market_preview_call = (
                isinstance(func, ast.Name) and func.id == "MarketPreview"
            ) or (
                isinstance(func, ast.Attribute)
                and func.attr == "MarketPreview"
            )
            if is_market_preview_call:
                violations.append(
                    Violation(
                        path,
                        node.lineno,
                        "MarketPreview solo puede construirse en SnapshotFactory",
                    )
                )
    return violations


# --- T-34: higiene de comentarios TODO/FIXME/XXX/HACK ---

_T34_MARKER_PATTERN = re.compile(r"\b(?:TODO|FIXME|XXX|HACK)\b")
_T34_REFERENCE_PATTERN = re.compile(r"\b(D|R|G|DP|C|F)-(\d+|0xx)\b")


def _t34_in_scope(path: str) -> bool:
    normalized = path.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    if normalized.startswith("ami-next/"):
        normalized = normalized[len("ami-next/") :]
    if normalized.startswith("tests/architecture/"):
        return False
    return normalized.startswith("src/") or normalized.startswith("tests/")


def check_t34_todo_comments_have_reference(
    sources: Mapping[str, str],
) -> list[Violation]:
    violations: list[Violation] = []
    for path in sorted(sources):
        if not _t34_in_scope(path):
            continue
        tokens = tokenize.generate_tokens(io.StringIO(sources[path]).readline)
        for token in tokens:
            if token.type != tokenize.COMMENT:
                continue
            if _T34_MARKER_PATTERN.search(token.string) is None:
                continue
            if _T34_REFERENCE_PATTERN.search(token.string) is not None:
                continue
            violations.append(
                Violation(
                    path,
                    token.start[0],
                    f"comentario sin referencia trazable: {token.string.strip()}",
                )
            )
    return violations
