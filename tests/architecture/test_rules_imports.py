"""Pruebas de reglas de arquitectura de imports (T-27, T-28, T-29, T-33, T-X1, T-X2)."""

from __future__ import annotations

import warnings

import pytest

from architecture_helpers import PROJECT_ROOT, load_sources
from rules import (
    check_t27_domain_purity,
    check_t28_application_purity,
    check_t29_infrastructure_domain_imports,
    check_t33_no_experimental_imports,
    check_tx1_sqlite3_only_in_persistence,
    check_tx2_clock_calls_only_in_system_clock,
)


# --- T-27: domain/ puro ---

def test_t27_codigo_real_domain_es_puro() -> None:
    assert check_t27_domain_purity(load_sources("domain")) == []


@pytest.mark.parametrize(
    "codigo",
    [
        "import sqlite3\n",
        "from os import environ\n",
        "datetime.now()\n",
        "import ami_next.infrastructure.x\n",
    ],
)
def test_t27_detecta_violaciones_sinteticas(codigo: str) -> None:
    fuentes = {"src/ami_next/domain/x.py": codigo}

    assert check_t27_domain_purity(fuentes) != []


@pytest.mark.parametrize(
    "modulo",
    [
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
    ],
)
def test_t27_detecta_todos_los_modulos_prohibidos(modulo: str) -> None:
    fuentes = {"src/ami_next/domain/x.py": f"import {modulo}\n"}

    assert check_t27_domain_purity(fuentes) != []


@pytest.mark.parametrize(
    "codigo",
    [
        "datetime.utcnow()\n",
        "datetime.today()\n",
        "os.environ['AMI']\n",
    ],
)
def test_t27_detecta_reloj_y_entorno_prohibidos(codigo: str) -> None:
    fuentes = {"src/ami_next/domain/x.py": codigo}

    assert check_t27_domain_purity(fuentes) != []


def test_t27_no_marca_imports_permitidos_ni_datetime_sin_llamada() -> None:
    codigo = (
        "from __future__ import annotations\n"
        "import datetime\n"
        "import decimal\n"
        "import hashlib\n"
        "import json\n"
        "import enum\n"
        "import dataclasses\n"
        "import types\n"
        "import typing\n"
        "import re\n"
        "from datetime import datetime\n"
        "from ami_next.domain.errors import ValidationError\n"
        "from ami_next.domain.models.snapshot import MarketSnapshot\n"
        "datetime.strptime('2026-01-01', '%Y-%m-%d')\n"
    )
    fuentes = {"src/ami_next/domain/x.py": codigo}

    assert check_t27_domain_purity(fuentes) == []


def test_t27_solo_revisa_domain() -> None:
    fuentes = {"src/ami_next/infrastructure/persistence/x.py": "import sqlite3\n"}

    assert check_t27_domain_purity(fuentes) == []


# --- T-28: application/ puro ---

def test_t28_codigo_real_application_es_puro() -> None:
    assert check_t28_application_purity(load_sources("application")) == []


@pytest.mark.parametrize(
    "codigo",
    [
        "from ami_next.infrastructure.x import y\n",
        "import sqlite3\n",
        "import os\n",
        "import pathlib\n",
        "import requests\n",
        "import fastapi\n",
        "import time\n",
        "datetime.now()\n",
        "datetime.utcnow()\n",
    ],
)
def test_t28_detecta_violaciones_sinteticas(codigo: str) -> None:
    fuentes = {"src/ami_next/application/x.py": codigo}

    assert check_t28_application_purity(fuentes) != []


def test_t28_no_marca_datetime_sin_llamada_ni_domain() -> None:
    fuentes = {
        "src/ami_next/application/x.py": (
            "from datetime import datetime\n"
            "from ami_next.domain.errors import DomainError\n"
            "datetime.strptime('2026-01-01', '%Y-%m-%d')\n"
        )
    }

    assert check_t28_application_purity(fuentes) == []


# --- T-29: infrastructure/ solo dominio permitido ---

def test_t29_codigo_real_infrastructure_cumple_whitelist() -> None:
    assert check_t29_infrastructure_domain_imports(
        load_sources("infrastructure")
    ) == []


def test_t29_detecta_import_de_otro_servicio_de_dominio() -> None:
    fuentes = {
        "src/ami_next/infrastructure/x.py": (
            "from ami_next.domain.services.otra_cosa import algo\n"
        )
    }

    assert check_t29_infrastructure_domain_imports(fuentes) != []


def test_t29_detecta_import_de_paquete_services_no_permitido() -> None:
    fuentes = {
        "src/ami_next/infrastructure/x.py": (
            "from ami_next.domain.services import otra_cosa\n"
        )
    }

    assert check_t29_infrastructure_domain_imports(fuentes) != []


def test_t29_permite_domain_temporal_require_utc() -> None:
    fuentes = {
        "src/ami_next/infrastructure/x.py": (
            "from ami_next.domain.temporal import require_utc\n"
        )
    }

    assert check_t29_infrastructure_domain_imports(fuentes) == []


def test_t29_permite_imports_whitelist_y_excepcion_snapshot_factory() -> None:
    codigo = (
        "from ami_next.domain.errors import DomainError\n"
        "from ami_next.domain.canonical import canonical_json\n"
        "from ami_next.domain import canonical\n"
        "from ami_next.domain.models.snapshot import MarketSnapshot\n"
        "from ami_next.domain.values.interval import Interval\n"
        "from ami_next.application.ports.clock import Clock\n"
        "from ami_next.domain.services.snapshot_factory import SnapshotFactory\n"
        "import sqlite3\n"
    )
    fuentes = {"src/ami_next/infrastructure/x.py": codigo}

    assert check_t29_infrastructure_domain_imports(fuentes) == []


def test_t29_detecta_import_de_infraestructura_no_permitido() -> None:
    fuentes = {
        "src/ami_next/infrastructure/x.py": (
            "from ami_next.interfaces.cli import main\n"
        )
    }

    assert check_t29_infrastructure_domain_imports(fuentes) != []


def test_t29_no_revisa_archivos_fuera_de_infrastructure() -> None:
    fuentes = {
        "src/ami_next/domain/x.py": (
            "from ami_next.domain.services.otra_cosa import algo\n"
        )
    }

    assert check_t29_infrastructure_domain_imports(fuentes) == []


# --- T-33: sin experimental ---

def test_t33_codigo_real_no_importa_experimental() -> None:
    assert check_t33_no_experimental_imports(load_sources("")) == []


@pytest.mark.parametrize(
    "codigo",
    [
        "import experimental\n",
        "from experimental import algo\n",
        "import ami_next.experimental\n",
        "from ami_next.experimental.x import y\n",
    ],
)
def test_t33_detecta_imports_experimentales(codigo: str) -> None:
    fuentes = {"src/ami_next/domain/x.py": codigo}

    assert check_t33_no_experimental_imports(fuentes) != []


def test_t33_no_marca_import_normal() -> None:
    fuentes = {"src/ami_next/domain/x.py": "from ami_next.domain.errors import DomainError\n"}

    assert check_t33_no_experimental_imports(fuentes) == []


def test_t33_carpeta_experimental_solo_gitkeep_informativo() -> None:
    experimental = PROJECT_ROOT / "experimental"
    extras = sorted(
        path.name for path in experimental.iterdir() if path.name != ".gitkeep"
    )
    if extras:
        warnings.warn(
            f"T-33: contenido extra en experimental/: {extras}",
            stacklevel=2,
        )


# --- T-X1: sqlite3 solo en infrastructure/persistence/ ---

def test_tx1_codigo_real_solo_importa_sqlite3_en_persistence() -> None:
    assert check_tx1_sqlite3_only_in_persistence(load_sources("")) == []


def test_tx1_detecta_sqlite3_fuera_de_persistence() -> None:
    fuentes = {"src/ami_next/domain/x.py": "import sqlite3\n"}

    assert check_tx1_sqlite3_only_in_persistence(fuentes) != []


def test_tx1_detecta_from_sqlite3_fuera_de_persistence() -> None:
    fuentes = {"src/ami_next/infrastructure/clock/x.py": "from sqlite3 import connect\n"}

    assert check_tx1_sqlite3_only_in_persistence(fuentes) != []


def test_tx1_permite_sqlite3_en_persistence() -> None:
    fuentes = {
        "src/ami_next/infrastructure/persistence/x.py": "import sqlite3\n"
    }

    assert check_tx1_sqlite3_only_in_persistence(fuentes) == []


# --- T-X2: reloj y time.* solo en system_clock.py ---

def test_tx2_codigo_real_solo_usa_reloj_en_system_clock() -> None:
    assert check_tx2_clock_calls_only_in_system_clock(load_sources("")) == []


@pytest.mark.parametrize(
    "codigo",
    [
        "import datetime\ndatetime.now()\n",
        "datetime.utcnow()\n",
        "datetime.today()\n",
        "import time\ntime.sleep(1)\n",
        "from time import sleep\nsleep(1)\n",
    ],
)
def test_tx2_detecta_llamadas_fuera_de_system_clock(codigo: str) -> None:
    fuentes = {"src/ami_next/domain/x.py": codigo}

    assert check_tx2_clock_calls_only_in_system_clock(fuentes) != []


def test_tx2_permite_reloj_en_system_clock() -> None:
    codigo = (
        "from datetime import datetime, timezone\n"
        "def ahora():\n"
        "    return datetime.now(timezone.utc)\n"
    )
    fuentes = {"src/ami_next/infrastructure/clock/system_clock.py": codigo}

    assert check_tx2_clock_calls_only_in_system_clock(fuentes) == []


def test_tx2_no_marca_datetime_strptime_fuera_de_system_clock() -> None:
    codigo = (
        "from datetime import datetime\n"
        "datetime.strptime('2026-01-01', '%Y-%m-%d')\n"
    )
    fuentes = {"src/ami_next/domain/x.py": codigo}

    assert check_tx2_clock_calls_only_in_system_clock(fuentes) == []
