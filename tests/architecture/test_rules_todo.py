"""Pruebas de higiene de comentarios TODO (T-34)."""

from __future__ import annotations

import pytest

from architecture_helpers import load_sources, load_tests_sources
from rules import check_t34_todo_comments_have_reference


def test_t34_codigo_real_sin_comentarios_pendientes_sin_referencia() -> None:
    fuentes = {**load_sources(""), **load_tests_sources()}

    assert check_t34_todo_comments_have_reference(fuentes) == []


@pytest.mark.parametrize("marca", ["TODO", "FIXME", "XXX", "HACK"])
def test_t34_detecta_comentario_sin_referencia(marca: str) -> None:
    codigo = f"# {marca} arreglar\nvalor = 1\n"
    fuentes = {"src/ami_next/domain/x.py": codigo}

    assert check_t34_todo_comments_have_reference(fuentes) != []


def test_t34_detecta_comentario_en_tests_fuera_de_architecture() -> None:
    fuentes = {"tests/unit/test_x.py": "# TODO arreglar\nvalor = 1\n"}

    assert check_t34_todo_comments_have_reference(fuentes) != []


@pytest.mark.parametrize(
    "comentario",
    [
        "# TODO(D-0xx): arreglar",
        "# TODO D-01",
        "# FIXME R-021",
        "# HACK G-13",
        "# TODO DP-01",
        "# XXX C-02",
        "# TODO F-1",
    ],
)
def test_t34_acepta_comentario_con_referencia(comentario: str) -> None:
    codigo = f"{comentario}\nvalor = 1\n"
    fuentes = {"src/ami_next/domain/x.py": codigo}

    assert check_t34_todo_comments_have_reference(fuentes) == []


def test_t34_no_marca_strings_ni_docstrings() -> None:
    codigo = (
        'texto = "TODO arreglar"\n'
        "otro = '# FIXME sin referencia'\n"
        '"""Docstring con HACK y XXX."""\n'
    )
    fuentes = {"src/ami_next/domain/x.py": codigo}

    assert check_t34_todo_comments_have_reference(fuentes) == []


def test_t34_referencia_debe_estar_en_el_mismo_comentario() -> None:
    codigo = "# TODO arreglar\n# D-01\nvalor = 1\n"
    fuentes = {"src/ami_next/domain/x.py": codigo}

    assert check_t34_todo_comments_have_reference(fuentes) != []


def test_t34_excluye_tests_architecture() -> None:
    fuentes = {
        "tests/architecture/test_rules_todo.py": (
            "# TODO arreglar\nvalor = 1\n"
        )
    }

    assert check_t34_todo_comments_have_reference(fuentes) == []


def test_t34_ignora_rutas_fuera_de_src_y_tests() -> None:
    fuentes = {"docs/ejemplo.py": "# TODO arreglar\nvalor = 1\n"}

    assert check_t34_todo_comments_have_reference(fuentes) == []
