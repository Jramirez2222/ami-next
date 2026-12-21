"""Pruebas de serializacion canonica y hash de contenido (R-021, R-033)."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any

import pytest

from ami_next.domain.canonical import (
    HASH_PREFIX,
    canonical_json,
    content_hash,
    short_id,
    to_canonical,
)
from ami_next.domain.errors import CanonicalizationError

SRC = Path(__file__).resolve().parents[3] / "src"


class Color(Enum):
    RED = "red"


class EtiquetaStr(str, Enum):
    A = "a"


# T-10
def test_mismo_hash_con_distinto_orden_de_claves() -> None:
    primero = {"b": {"y": 2, "x": 1}, "a": [1, 2]}
    segundo = {"a": [1, 2], "b": {"x": 1, "y": 2}}

    assert canonical_json(primero) == canonical_json(segundo)
    assert content_hash(primero) == content_hash(segundo)


def test_to_canonical_ordena_claves() -> None:
    assert list(to_canonical({"b": 1, "a": 2})) == ["a", "b"]


# T-11
def test_hash_cambia_si_cambia_el_ultimo_digito_de_un_decimal() -> None:
    assert content_hash({"v": Decimal("1.2345")}) != content_hash({"v": Decimal("1.2346")})


# T-12
def test_hash_estable_entre_procesos_con_distinto_python_hashseed() -> None:
    script = (
        "from decimal import Decimal\n"
        "from ami_next.domain.canonical import content_hash\n"
        "print(content_hash({'z': [Decimal('1.10'), Decimal('2')],"
        " 'a': {'y': 1, 'x': 2}}))\n"
    )

    salidas = []
    for seed in ("0", "1"):
        env = os.environ.copy()
        env["PYTHONHASHSEED"] = seed
        env["PYTHONPATH"] = str(SRC) + (
            os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
        )
        resultado = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            env=env,
            check=True,
        )
        salidas.append(resultado.stdout.strip())

    assert salidas[0].startswith("sha256:")
    assert salidas[0] == salidas[1]


# T-13
def test_decimal_1_10_y_1_1_producen_hash_distinto() -> None:
    assert to_canonical(Decimal("1.10")) == "1.10"
    assert to_canonical(Decimal("1.1")) == "1.1"
    assert content_hash({"v": Decimal("1.10")}) != content_hash({"v": Decimal("1.1")})


# T-14
def test_short_id_reproducible_con_prefijo_y_longitud_correctos() -> None:
    payload = {"a": 1}
    identificador = short_id(payload)

    assert identificador == short_id(payload)
    assert identificador.startswith("snap-")
    assert len(identificador) == len("snap-") + 16
    assert all(c in "0123456789abcdef" for c in identificador.removeprefix("snap-"))


def test_short_id_admite_prefijo_alternativo() -> None:
    identificador = short_id({"a": 1}, prefix="prev")

    assert identificador.startswith("prev-")
    assert len(identificador) == len("prev-") + 16


def test_short_id_deriva_del_content_hash() -> None:
    payload = {"a": 1}
    digest = content_hash(payload).removeprefix("sha256:")

    assert short_id(payload) == f"snap-{digest[:16]}"


def test_prefijo_de_dominio_forma_parte_del_hash() -> None:
    cuerpo = canonical_json({"a": 1}).encode("utf-8")
    sin_prefijo = "sha256:" + hashlib.sha256(cuerpo).hexdigest()

    assert content_hash({"a": 1}) != sin_prefijo
    assert content_hash({"a": 1}) == (
        "sha256:" + hashlib.sha256(f"{HASH_PREFIX}\n{canonical_json({'a': 1})}".encode("utf-8")).hexdigest()
    )


def test_float_rechazado() -> None:
    with pytest.raises(CanonicalizationError, match="float prohibido"):
        to_canonical(1.5)
    with pytest.raises(CanonicalizationError, match="float prohibido"):
        canonical_json({"v": 1.5})


@pytest.mark.parametrize("valor", [Decimal("NaN"), Decimal("Infinity"), Decimal("-Infinity")])
def test_decimal_no_finito_rechazado(valor: Decimal) -> None:
    with pytest.raises(CanonicalizationError, match="Decimal no finito"):
        to_canonical(valor)


def test_datetime_sin_zona_rechazado() -> None:
    with pytest.raises(CanonicalizationError, match="datetime sin zona horaria"):
        to_canonical(datetime(2026, 1, 1, 12, 0, 0))


def test_datetime_equivalente_en_distinta_zona_produce_el_mismo_hash() -> None:
    utc = datetime(2026, 1, 1, 12, 0, 0, 123456, tzinfo=timezone.utc)
    otra_zona = utc.astimezone(timezone(timedelta(hours=-5)))

    assert canonical_json(utc) == '"2026-01-01T12:00:00.123456Z"'
    assert content_hash({"t": utc}) == content_hash({"t": otra_zona})


def test_enum_se_serializa_por_su_valor() -> None:
    assert to_canonical(Color.RED) == "red"
    assert canonical_json(Color.RED) == '"red"'
    assert content_hash({"c": Color.RED}) == content_hash({"c": "red"})


def test_tipo_desconocido_rechazado() -> None:
    with pytest.raises(CanonicalizationError, match="object"):
        to_canonical(object())


def test_bool_no_se_confunde_con_int() -> None:
    assert canonical_json(True) == "true"
    assert canonical_json(False) == "false"
    assert canonical_json(1) == "1"
    assert canonical_json(0) == "0"
    assert content_hash({"v": True}) != content_hash({"v": 1})
    assert content_hash({"v": False}) != content_hash({"v": 0})


def test_rechaza_clave_int() -> None:
    with pytest.raises(CanonicalizationError, match="int"):
        to_canonical({1: "a"})


def test_rechaza_colision_entre_int_y_str() -> None:
    with pytest.raises(CanonicalizationError, match="clave no-string"):
        to_canonical({1: "a", "1": "b"})


def test_rechaza_clave_enum() -> None:
    with pytest.raises(CanonicalizationError, match="clave no-string"):
        to_canonical({Color.RED: "a"})


def test_rechaza_clave_enum_que_hereda_de_str() -> None:
    with pytest.raises(CanonicalizationError, match="clave no-string"):
        to_canonical({EtiquetaStr.A: "a"})


def test_claves_str_normales_siguen_funcionando_incluso_anidadas() -> None:
    payload = {"a": {"b": [{"c": 1}]}}
 
    assert canonical_json(payload) == '{"a":{"b":[{"c":1}]}}'
    assert content_hash(payload) == content_hash({"a": {"b": [{"c": 1}]}})


def _nested_list(depth: int) -> list[Any]:
    value: Any = "ok"
    for _ in range(depth):
        value = [value]
    return value


def _nested_dict(depth: int) -> dict[str, Any]:
    value: Any = "ok"
    for _ in range(depth):
        value = {"k": value}
    return value


def test_profundidad_10_aceptada_y_33_rechazada() -> None:
    assert to_canonical(_nested_list(10)) is not None
    with pytest.raises(CanonicalizationError, match="profundidad maxima"):
        to_canonical(_nested_list(33))


def test_ciclo_lista_no_causa_recursion_error() -> None:
    valor: list[Any] = []
    valor.append(valor)
    with pytest.raises(CanonicalizationError, match="profundidad maxima"):
        to_canonical(valor)


def test_ciclo_dict_no_causa_recursion_error() -> None:
    valor: dict[str, Any] = {}
    valor["self"] = valor
    with pytest.raises(CanonicalizationError, match="profundidad maxima"):
        to_canonical(valor)


def test_surrogate_como_valor_rechazado() -> None:
    with pytest.raises(CanonicalizationError, match="UTF-8"):
        to_canonical("\ud800")


def test_surrogate_como_clave_rechazado() -> None:
    with pytest.raises(CanonicalizationError, match="UTF-8"):
        to_canonical({"\ud800": "x"})


def test_decimal_exponente_grande_rechazado() -> None:
    with pytest.raises(CanonicalizationError, match="Decimal excede longitud maxima"):
        to_canonical(Decimal("1E+100"))
    with pytest.raises(CanonicalizationError, match="Decimal excede longitud maxima"):
        to_canonical(Decimal("1E-100"))


def test_decimales_validos_siguen_aceptados() -> None:
    assert to_canonical(Decimal("1E-8")) == "0.00000001"
    assert to_canonical(Decimal("123456789012345.12345678")) == "123456789012345.12345678"


def test_content_hash_payload_normal_no_cambia() -> None:
    assert content_hash({"a": 1, "b": [2, 3]}) == (
        "sha256:f1b1acc7a00a774758e799f525760d7564fa27c340aa635b706c12266e58e025"
    )
