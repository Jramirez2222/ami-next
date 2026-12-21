"""Pruebas de reglas estructurales de dominio (T-30, T-31, T-32)."""

from __future__ import annotations

import pytest

from architecture_helpers import load_sources
from rules import (
    check_t30_domain_dataclasses_are_frozen_slotted,
    check_t31_domain_value_constraints,
    check_t32_market_preview_only_in_factory,
    check_t32_market_snapshot_only_in_factory,
)


# --- T-30: dataclasses de domain con frozen=True y slots=True ---

def test_t30_codigo_real_domain_usa_dataclasses_frozen_slots() -> None:
    assert check_t30_domain_dataclasses_are_frozen_slotted(
        load_sources("domain")
    ) == []


@pytest.mark.parametrize(
    "codigo",
    [
        (
            "from dataclasses import dataclass\n"
            "@dataclass\n"
            "class X:\n"
            "    pass\n"
        ),
        (
            "from dataclasses import dataclass\n"
            "@dataclass()\n"
            "class X:\n"
            "    pass\n"
        ),
        (
            "from dataclasses import dataclass\n"
            "@dataclass(frozen=True)\n"
            "class X:\n"
            "    pass\n"
        ),
        (
            "from dataclasses import dataclass\n"
            "@dataclass(slots=True)\n"
            "class X:\n"
            "    pass\n"
        ),
        (
            "from dataclasses import dataclass\n"
            "@dataclass(frozen=False, slots=True)\n"
            "class X:\n"
            "    pass\n"
        ),
    ],
)
def test_t30_detecta_dataclass_sin_frozen_y_slots(codigo: str) -> None:
    fuentes = {"src/ami_next/domain/models/x.py": codigo}

    assert check_t30_domain_dataclasses_are_frozen_slotted(fuentes) != []


def test_t30_no_marca_dataclass_con_frozen_y_slots() -> None:
    codigo = (
        "import dataclasses\n"
        "from dataclasses import dataclass\n"
        "@dataclass(frozen=True, slots=True, eq=False)\n"
        "class X:\n"
        "    value: str\n"
        "@dataclasses.dataclass(frozen=True, slots=True)\n"
        "class Y:\n"
        "    value: str\n"
        "class Z:\n"
        "    pass\n"
    )
    fuentes = {"src/ami_next/domain/models/x.py": codigo}

    assert check_t30_domain_dataclasses_are_frozen_slotted(fuentes) == []


def test_t30_solo_revisa_domain() -> None:
    codigo = (
        "from dataclasses import dataclass\n"
        "@dataclass\n"
        "class X:\n"
        "    pass\n"
    )
    fuentes = {"src/ami_next/infrastructure/x.py": codigo}

    assert check_t30_domain_dataclasses_are_frozen_slotted(fuentes) == []


# --- T-31: campos sin mutables ni float en domain ---

def test_t31_codigo_real_domain_cumple_restricciones() -> None:
    assert check_t31_domain_value_constraints(load_sources("domain")) == []


@pytest.mark.parametrize(
    "anotacion",
    [
        "list[int]",
        "dict[str, int]",
        "tuple[list[int], ...]",
        "float",
        "set[str] | None",
        "List[int]",
        "Dict[str, int]",
        "Set[str]",
        "MutableMapping[str, int]",
        "MutableSequence[int]",
        "MutableSet[str]",
        "bytearray",
    ],
)
def test_t31_detecta_tipos_prohibidos_en_campos_dataclass(
    anotacion: str,
) -> None:
    codigo = (
        "from dataclasses import dataclass\n"
        "@dataclass(frozen=True, slots=True)\n"
        "class X:\n"
        f"    value: {anotacion}\n"
    )
    fuentes = {"src/ami_next/domain/models/x.py": codigo}

    assert check_t31_domain_value_constraints(fuentes) != []


def test_t31_detecta_tipo_prohibido_en_domain_values() -> None:
    codigo = (
        "from dataclasses import dataclass\n"
        "@dataclass(frozen=True, slots=True)\n"
        "class X:\n"
        "    values: list[str]\n"
    )
    fuentes = {"src/ami_next/domain/values/x.py": codigo}

    assert check_t31_domain_value_constraints(fuentes) != []


def test_t31_detecta_constante_float_en_domain() -> None:
    fuentes = {"src/ami_next/domain/services/x.py": "RATIO = 0.5\n"}

    assert check_t31_domain_value_constraints(fuentes) != []


def test_t31_detecta_llamada_float_en_domain() -> None:
    fuentes = {"src/ami_next/domain/services/x.py": "valor = float('1')\n"}

    assert check_t31_domain_value_constraints(fuentes) != []


def test_t31_no_marca_retorno_de_metodo_ni_tipos_permitidos() -> None:
    codigo = (
        "from dataclasses import dataclass\n"
        "from typing import Any, Mapping\n"
        "@dataclass(frozen=True, slots=True)\n"
        "class X:\n"
        "    value: Mapping[str, Any]\n"
        "    bars: tuple[str, ...]\n"
        "    def to_payload(self) -> dict[str, Any]:\n"
        "        temporal: list[int] = []\n"
        "        return {'value': self.value, 'temporal': temporal}\n"
    )
    fuentes = {"src/ami_next/domain/models/x.py": codigo}

    assert check_t31_domain_value_constraints(fuentes) == []


def test_t31_no_marca_isinstance_float_ni_float_fuera_de_domain() -> None:
    fuentes = {
        "src/ami_next/domain/canonical.py": (
            "def f(value):\n"
            "    return isinstance(value, float)\n"
        ),
        "src/ami_next/infrastructure/x.py": (
            "RATIO = 0.5\n"
            "valor = float('1')\n"
        ),
    }

    assert check_t31_domain_value_constraints(fuentes) == []


# --- T-32: solo SnapshotFactory construye MarketSnapshot ---

def test_t32_codigo_real_solo_factory_construye_snapshot() -> None:
    assert check_t32_market_snapshot_only_in_factory(load_sources("")) == []


def test_t32_detecta_llamada_directa_fuera_de_factory() -> None:
    codigo = (
        "from ami_next.domain.models.snapshot import MarketSnapshot\n"
        "snapshot = MarketSnapshot()\n"
    )
    fuentes = {"src/ami_next/domain/services/x.py": codigo}

    assert check_t32_market_snapshot_only_in_factory(fuentes) != []


def test_t32_detecta_llamada_por_atributo_fuera_de_factory() -> None:
    codigo = "snapshot = snapshot_module.MarketSnapshot()\n"
    fuentes = {"src/ami_next/infrastructure/x.py": codigo}

    assert check_t32_market_snapshot_only_in_factory(fuentes) != []


def test_t32_permite_llamada_en_snapshot_factory() -> None:
    codigo = (
        "from ami_next.domain.models.snapshot import MarketSnapshot\n"
        "snapshot = MarketSnapshot()\n"
    )
    fuentes = {"src/ami_next/domain/services/snapshot_factory.py": codigo}

    assert check_t32_market_snapshot_only_in_factory(fuentes) == []


def test_t32_no_marca_definicion_de_clase_ni_referencia_sin_llamada() -> None:
    fuentes = {
        "src/ami_next/domain/models/snapshot.py": (
            "class MarketSnapshot:\n"
            "    pass\n"
        ),
        "src/ami_next/domain/services/x.py": (
            "from ami_next.domain.models.snapshot import MarketSnapshot\n"
            "clase = MarketSnapshot\n"
        ),
    }

    assert check_t32_market_snapshot_only_in_factory(fuentes) == []


# --- T-32 (ampliado): solo SnapshotFactory construye MarketPreview ---


def test_t32_codigo_real_solo_factory_construye_preview() -> None:
    assert check_t32_market_preview_only_in_factory(load_sources("")) == []


def test_t32_detecta_llamada_directa_market_preview_fuera_de_factory() -> None:
    codigo = (
        "from ami_next.domain.models.preview import MarketPreview\n"
        "preview = MarketPreview()\n"
    )
    fuentes = {"src/ami_next/domain/services/x.py": codigo}

    assert check_t32_market_preview_only_in_factory(fuentes) != []


def test_t32_detecta_llamada_por_atributo_market_preview_fuera_de_factory() -> None:
    codigo = "preview = preview_module.MarketPreview()\n"
    fuentes = {"src/ami_next/infrastructure/x.py": codigo}

    assert check_t32_market_preview_only_in_factory(fuentes) != []


def test_t32_permite_llamada_market_preview_en_snapshot_factory() -> None:
    codigo = (
        "from ami_next.domain.models.preview import MarketPreview\n"
        "preview = MarketPreview()\n"
    )
    fuentes = {"src/ami_next/domain/services/snapshot_factory.py": codigo}

    assert check_t32_market_preview_only_in_factory(fuentes) == []


def test_t32_no_marca_definicion_ni_referencia_sin_llamada_market_preview() -> None:
    fuentes = {
        "src/ami_next/domain/models/preview.py": (
            "class MarketPreview:\n"
            "    pass\n"
        ),
        "src/ami_next/domain/services/x.py": (
            "from ami_next.domain.models.preview import MarketPreview\n"
            "clase = MarketPreview\n"
        ),
    }

    assert check_t32_market_preview_only_in_factory(fuentes) == []


def test_t30_t31_cubren_nuevos_modulos_de_dominio() -> None:
    fuentes = load_sources("domain")
    rutas = "\n".join(fuentes.keys())
    assert "domain/models/open_candle.py" in rutas
    assert "domain/models/preview.py" in rutas
    assert check_t30_domain_dataclasses_are_frozen_slotted(fuentes) == []
    assert check_t31_domain_value_constraints(fuentes) == []
