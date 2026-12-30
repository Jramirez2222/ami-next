"""Comando de consola de informe de calidad CSV (F2).

Lee un CSV con CsvMarketDataProvider, lo procesa con MarketDataEngine y
muestra el QualityReport por salida estandar. No persiste ni guarda datos.

Umbrales de calidad (min_bars y stale_after) no estan aprobados en docs/,
por lo que se exigen como argumentos obligatorios (--min-bars y
--stale-after-days). El TTL de preview por defecto para 1d (21600 s) sigue el
valor documentado en docs/plan/11_MULTI_TIMEFRAME_DESIGN.md (seccion 7).
"""

from __future__ import annotations

import argparse
import math
import sys
from datetime import timedelta
from pathlib import Path
from typing import Sequence, TextIO

from ami_next.application.ports.clock import Clock
from ami_next.application.ports.market_data_provider import ProviderError
from ami_next.application.services.market_data_engine import (
    EngineConfig,
    IntervalSpec,
    MarketDataEngine,
)
from ami_next.domain.errors import DomainError
from ami_next.domain.services.snapshot_factory import SnapshotFactory
from ami_next.domain.values.interval import IntervalCatalog
from ami_next.infrastructure.clock.system_clock import SystemClock
from ami_next.infrastructure.providers.csv_market_data_provider import (
    CsvMarketDataProvider,
)

_INTERVAL = "1d"
_DURATION = timedelta(days=1)
_CONTRACT_VERSION = "0.1.0"
_DEFAULT_PREVIEW_TTL_SECONDS = 21600
_DEFAULT_LICENSE = "unknown"

EXIT_OK = 0
EXIT_PROVIDER_ERROR = 1
EXIT_VALIDATION_ERROR = 2


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="csv-quality-report",
        description=(
            "Informe de calidad de velas diarias (1d) leidas desde un CSV. "
            "No guarda datos ni usa red."
        ),
    )
    parser.add_argument(
        "ruta",
        type=str,
        help="Ruta al archivo CSV (cabecera open_time_utc,open,high,low,close,volume).",
    )
    parser.add_argument(
        "--symbol",
        required=True,
        help="Simbolo configurado del CSV (A-Z, 0-9, punto, guion o guion bajo).",
    )
    parser.add_argument(
        "--currency",
        required=True,
        help="Codigo de moneda de cotizacion (3 a 10 caracteres A-Z0-9, p. ej. USDT).",
    )
    parser.add_argument(
        "--bars",
        required=True,
        type=int,
        help="Cantidad de velas solicitadas (entre 1 y 4999).",
    )
    parser.add_argument(
        "--min-bars",
        required=True,
        type=int,
        help=(
            "Minimo de velas cerradas (min_bars). Obligatorio porque este "
            "umbral no esta aprobado en docs/."
        ),
    )
    parser.add_argument(
        "--stale-after-days",
        required=True,
        type=float,
        help=(
            "Antiguedad maxima en dias (stale_after; >= 1 dia para 1d). "
            "Obligatorio porque este umbral no esta aprobado en docs/."
        ),
    )
    parser.add_argument(
        "--license",
        default=_DEFAULT_LICENSE,
        help=f"Etiqueta de licencia de procedencia (por defecto: {_DEFAULT_LICENSE}).",
    )
    parser.add_argument(
        "--preview-ttl-seconds",
        default=_DEFAULT_PREVIEW_TTL_SECONDS,
        type=int,
        help=(
            "TTL en segundos para preview (IntervalSpec.preview_ttl_seconds; "
            f"por defecto: {_DEFAULT_PREVIEW_TTL_SECONDS})."
        ),
    )
    return parser


def _write_report(result, out: TextIO) -> None:
    quality = result.quality
    snapshot = result.snapshot
    motivos = "; ".join(quality.limitations) if quality.limitations else "ninguno"

    if snapshot is not None and snapshot.bars:
        first_day = snapshot.bars[0].open_time_utc.date().isoformat()
        last_day = snapshot.bars[-1].open_time_utc.date().isoformat()
    else:
        first_day = "-"
        last_day = "-"

    print(f"Estado de calidad: {quality.quality_status}", file=out)
    print(f"Motivos: {motivos}", file=out)
    print(f"Cantidad de velas: {quality.bars_used}", file=out)
    print(f"Primer dia: {first_day}", file=out)
    print(f"Ultimo dia: {last_day}", file=out)
    if snapshot is not None:
        print(f"Snapshot ID: {snapshot.snapshot_id}", file=out)
        print(f"Content hash: {snapshot.content_hash}", file=out)


def main(
    argv: Sequence[str] | None = None,
    *,
    clock: Clock | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    """Ejecuta el comando y devuelve un codigo de salida (0 = informe emitido)."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    out = sys.stdout if stdout is None else stdout
    err = sys.stderr if stderr is None else stderr
    active_clock: Clock = clock if clock is not None else SystemClock()

    if not math.isfinite(args.stale_after_days) or args.stale_after_days <= 0:
        print(
            "Error de validacion: --stale-after-days debe ser un numero "
            "positivo finito.",
            file=err,
        )
        return EXIT_VALIDATION_ERROR

    try:
        provider = CsvMarketDataProvider(
            Path(args.ruta),
            symbol=args.symbol,
            license=args.license,
            clock=active_clock,
        )
        spec = IntervalSpec(
            interval=_INTERVAL,
            duration=_DURATION,
            min_bars=args.min_bars,
            stale_after=timedelta(days=args.stale_after_days),
            preview_ttl_seconds=args.preview_ttl_seconds,
        )
        config = EngineConfig(specs=(spec,))
        factory = SnapshotFactory(
            contract_version=_CONTRACT_VERSION,
            interval_catalog=IntervalCatalog((_INTERVAL,)),
        )
        engine = MarketDataEngine(
            provider,
            active_clock,
            factory,
            config,
        )
        result = engine.build(
            args.symbol,
            _INTERVAL,
            bars=args.bars,
            currency=args.currency,
        )
    except ProviderError as exc:
        print(
            f"Error CSV/proveedor ({type(exc).__name__}): {exc}",
            file=err,
        )
        return EXIT_PROVIDER_ERROR
    except (DomainError, OverflowError, ValueError) as exc:
        print(
            f"Error de validacion ({type(exc).__name__}): {exc}",
            file=err,
        )
        return EXIT_VALIDATION_ERROR

    _write_report(result, out)
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
