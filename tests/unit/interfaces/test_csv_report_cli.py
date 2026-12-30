"""Pruebas del comando de consola de informe de calidad CSV (interfaces.cli)."""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path

import pytest

from ami_next.interfaces.cli import main

_HEADER = "open_time_utc,open,high,low,close,volume"
_UTC = timezone.utc
_NOW = datetime(2026, 1, 6, 12, 0, tzinfo=_UTC)


class FixedClock:
    def __init__(self, instant: datetime) -> None:
        self._instant = instant

    def now_utc(self) -> datetime:
        return self._instant


def _write_csv(path: Path, rows: list[str]) -> Path:
    content = _HEADER + "\n" + "\n".join(rows) + ("\n" if rows else "")
    path.write_text(content, encoding="utf-8", newline="")
    return path


def _rows(*dates: str) -> list[str]:
    return [f"{day},100,110,95,105,1000" for day in dates]


def _base_args(
    path: Path,
    *,
    symbol: str = "BTCUSDT",
    currency: str = "USDT",
    bars: int = 5,
    min_bars: int = 3,
    stale_after_days: str | float = 2,
) -> list[str]:
    return [
        str(path),
        "--symbol",
        symbol,
        "--currency",
        currency,
        "--bars",
        str(bars),
        "--min-bars",
        str(min_bars),
        "--stale-after-days",
        str(stale_after_days),
    ]


def _replace_flag(args: list[str], flag: str, value: object) -> list[str]:
    updated = list(args)
    indice = updated.index(flag)
    updated[indice + 1] = str(value)
    return updated


def test_informe_ok_con_snapshot_y_sin_guardar_archivos(tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path / "velas.csv",
        _rows(
            "2026-01-01",
            "2026-01-02",
            "2026-01-03",
            "2026-01-04",
            "2026-01-05",
        ),
    )

    out = StringIO()
    err = StringIO()
    code = main(
        _base_args(csv_path),
        clock=FixedClock(_NOW),
        stdout=out,
        stderr=err,
    )

    assert code == 0
    assert err.getvalue() == ""
    texto = out.getvalue()
    assert "Estado de calidad: ok" in texto
    assert "Motivos: ninguno" in texto
    assert "Cantidad de velas: 5" in texto
    assert "Primer dia: 2026-01-01" in texto
    assert "Ultimo dia: 2026-01-05" in texto
    assert "Snapshot ID: snap-" in texto
    assert "Content hash: sha256:" in texto

    # No se guarda nada: solo existe el CSV de entrada.
    assert [p.name for p in tmp_path.iterdir()] == ["velas.csv"]


def test_usa_sys_stdout_por_defecto_con_capsys(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    csv_path = _write_csv(
        tmp_path / "velas.csv",
        _rows("2026-01-03", "2026-01-04", "2026-01-05"),
    )

    code = main(_base_args(csv_path), clock=FixedClock(_NOW))

    captured = capsys.readouterr()
    assert code == 0
    assert "Estado de calidad: ok" in captured.out
    assert "Cantidad de velas: 3" in captured.out
    assert captured.err == ""


def test_bars_limita_la_cantidad_y_el_rango_de_dias(tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path / "velas.csv",
        _rows(
            "2026-01-01",
            "2026-01-02",
            "2026-01-03",
            "2026-01-04",
            "2026-01-05",
        ),
    )

    out = StringIO()
    code = main(
        _base_args(csv_path, bars=3),
        clock=FixedClock(_NOW),
        stdout=out,
        stderr=StringIO(),
    )

    assert code == 0
    texto = out.getvalue()
    assert "Estado de calidad: ok" in texto
    assert "Cantidad de velas: 3" in texto
    assert "Primer dia: 2026-01-03" in texto
    assert "Ultimo dia: 2026-01-05" in texto


def test_csv_solo_cabecera_informe_insufficient_sin_snapshot(
    tmp_path: Path,
) -> None:
    csv_path = _write_csv(tmp_path / "vacio.csv", [])

    out = StringIO()
    err = StringIO()
    code = main(
        _base_args(csv_path),
        clock=FixedClock(_NOW),
        stdout=out,
        stderr=err,
    )

    assert code == 0
    assert err.getvalue() == ""
    texto = out.getvalue()
    assert "Estado de calidad: insufficient" in texto
    assert "Motivos:" in texto
    assert "sin velas cerradas" in texto
    assert "menos velas cerradas que el minimo" in texto
    assert "Cantidad de velas: 0" in texto
    assert "Primer dia: -" in texto
    assert "Ultimo dia: -" in texto
    assert "Snapshot ID:" not in texto
    assert "Content hash:" not in texto


def test_valores_incoherentes_calidad_error_sin_snapshot(tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path / "invalida.csv",
        ["2026-01-05,100,110,95,105,-1"],
    )

    out = StringIO()
    code = main(
        _base_args(csv_path, min_bars=1),
        clock=FixedClock(_NOW),
        stdout=out,
        stderr=StringIO(),
    )

    assert code == 0
    texto = out.getvalue()
    assert "Estado de calidad: error" in texto
    assert "volume: debe ser >= 0" in texto
    assert "calidad error" in texto
    assert "Snapshot ID:" not in texto
    assert "Content hash:" not in texto


def test_velas_antiguas_se_muestra_estado_stale_y_motivo(tmp_path: Path) -> None:
    csv_path = _write_csv(
        tmp_path / "antiguas.csv",
        _rows("2026-01-01", "2026-01-02", "2026-01-03"),
    )

    out = StringIO()
    code = main(
        _base_args(csv_path, stale_after_days=1),
        clock=FixedClock(datetime(2026, 1, 10, 12, 0, tzinfo=_UTC)),
        stdout=out,
        stderr=StringIO(),
    )

    assert code == 0
    texto = out.getvalue()
    assert "Estado de calidad: stale" in texto
    assert "calidad stale" in texto
    assert "Primer dia: 2026-01-01" in texto
    assert "Ultimo dia: 2026-01-03" in texto


def test_archivo_inexistente_error_claro_y_codigo_distinto_de_cero(
    tmp_path: Path,
) -> None:
    csv_path = tmp_path / "no_existe.csv"

    out = StringIO()
    err = StringIO()
    code = main(
        _base_args(csv_path),
        clock=FixedClock(_NOW),
        stdout=out,
        stderr=err,
    )

    assert code != 0
    assert out.getvalue() == ""
    assert "Error CSV/proveedor" in err.getvalue()
    assert "ProviderUnavailable" in err.getvalue()


@pytest.mark.parametrize(
    "contenido",
    [
        "",
        "a,b,c\n1,2,3\n",
        _HEADER + "\n2026-01-05,100,1e3,95,105,1000\n",
        _HEADER + '\n"2026-01-05,100,110,95,105,1000\n',
    ],
)
def test_csv_mal_formado_error_claro_y_codigo_distinto_de_cero(
    tmp_path: Path, contenido: str
) -> None:
    csv_path = tmp_path / "malo.csv"
    csv_path.write_text(contenido, encoding="utf-8", newline="")

    out = StringIO()
    err = StringIO()
    code = main(
        _base_args(csv_path),
        clock=FixedClock(_NOW),
        stdout=out,
        stderr=err,
    )

    assert code != 0
    assert out.getvalue() == ""
    assert "Error CSV/proveedor" in err.getvalue()
    assert "ProviderProtocolError" in err.getvalue()


def test_csv_no_utf8_error_claro_y_codigo_distinto_de_cero(tmp_path: Path) -> None:
    csv_path = tmp_path / "utf16.csv"
    csv_path.write_bytes(
        (_HEADER + "\n2026-01-05,100,110,95,105,1000\n").encode("utf-16")
    )

    out = StringIO()
    err = StringIO()
    code = main(
        _base_args(csv_path),
        clock=FixedClock(_NOW),
        stdout=out,
        stderr=err,
    )

    assert code != 0
    assert out.getvalue() == ""
    assert "Error CSV/proveedor" in err.getvalue()


@pytest.mark.parametrize(
    ("flag", "valor"),
    [
        ("--symbol", "btcusdt"),
        ("--symbol", "BAD SYMBOL"),
        ("--currency", "us"),
        ("--currency", "usd"),
        ("--bars", 0),
        ("--bars", 5000),
        ("--min-bars", 0),
        ("--stale-after-days", "0.5"),
        ("--stale-after-days", "0"),
        ("--stale-after-days", "-2"),
        ("--stale-after-days", "nan"),
        ("--stale-after-days", "inf"),
    ],
)
def test_argumentos_invalidos_devuelven_codigo_no_cero(
    tmp_path: Path, flag: str, valor: object
) -> None:
    csv_path = _write_csv(
        tmp_path / "velas.csv",
        _rows("2026-01-03", "2026-01-04", "2026-01-05"),
    )
    args = _replace_flag(_base_args(csv_path), flag, valor)

    out = StringIO()
    err = StringIO()
    code = main(
        args,
        clock=FixedClock(_NOW),
        stdout=out,
        stderr=err,
    )

    assert code != 0
    assert out.getvalue() == ""
    assert err.getvalue() != ""


@pytest.mark.parametrize(
    "flag_a_quitar",
    [
        "ruta",
        "--symbol",
        "--currency",
        "--bars",
        "--min-bars",
        "--stale-after-days",
    ],
)
def test_argumentos_obligatorios_ausentes_terminan_con_error(
    tmp_path: Path, flag_a_quitar: str
) -> None:
    csv_path = _write_csv(
        tmp_path / "velas.csv",
        _rows("2026-01-03", "2026-01-04", "2026-01-05"),
    )
    args = _base_args(csv_path)

    if flag_a_quitar == "ruta":
        incompleto = args[1:]
    else:
        indice = args.index(flag_a_quitar)
        incompleto = args[:indice] + args[indice + 2 :]

    with pytest.raises(SystemExit) as exc_info:
        main(incompleto, clock=FixedClock(_NOW))

    assert exc_info.value.code != 0


def _run_module_subprocess(args: list[str]) -> subprocess.CompletedProcess[str]:
    project_root = Path(__file__).resolve().parents[3]
    src_dir = project_root / "src"
    env = dict(os.environ)
    previous_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = (
        str(src_dir)
        if not previous_pythonpath
        else str(src_dir) + os.pathsep + previous_pythonpath
    )
    return subprocess.run(
        [sys.executable, "-m", "ami_next.interfaces.cli", *args],
        cwd=project_root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_modulo_ejecutable_en_powershell_ok(tmp_path: Path) -> None:
    # Usa la fecha UTC real para que las velas diarias esten cerradas ahora.
    hoy = datetime.now(_UTC).date()
    dias = [
        (hoy - timedelta(days=delta)).isoformat()
        for delta in (3, 2, 1)
    ]
    csv_path = _write_csv(tmp_path / "sub.csv", _rows(*dias))

    proc = _run_module_subprocess(_base_args(csv_path))

    assert proc.returncode == 0, proc.stderr
    assert "Estado de calidad: ok" in proc.stdout
    assert "Cantidad de velas: 3" in proc.stdout
    assert f"Primer dia: {dias[0]}" in proc.stdout
    assert f"Ultimo dia: {dias[-1]}" in proc.stdout
    assert "Snapshot ID: snap-" in proc.stdout
    assert "Content hash: sha256:" in proc.stdout


def test_modulo_ejecutable_error_csv_sale_con_codigo_no_cero(
    tmp_path: Path,
) -> None:
    inexistente = tmp_path / "no_existe.csv"

    proc = _run_module_subprocess(_base_args(inexistente))

    assert proc.returncode != 0
    assert "Error CSV/proveedor" in proc.stderr
