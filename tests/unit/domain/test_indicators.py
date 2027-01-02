"""Pruebas unitarias de indicadores auxiliares con valores calculados a mano.

Cobertura: SMA20, EMA20/EMA50, RSI14 (Wilder), MACD(12,26,9) con histograma real,
volatilidad 20d anualizada, semillas, umbrales minimos de cierres, propiedad de
prefijo (anti-lookahead), precision Decimal y validaciones de entrada.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from decimal import Decimal
from typing import Sequence

import pytest

from ami_next.domain.errors import ValidationError
from ami_next.domain.indicators import (
    _equal_highs_lows,
    _fakeout_events,
    _swing_high_low,
    compute_auxiliary_indicators,
    ema,
    ema_series,
    macd_series,
    rsi_series,
    sample_std,
    simple_returns,
    sma,
    sma_series,
    volatility_20d,
)

D = Decimal


def _seq(values: Sequence[int | str]) -> list[Decimal]:
    return [D(str(v)) for v in values]


# --- SMA ---------------------------------------------------------------------


def test_sma20_calculo_a_mano_y_frontera_19_20() -> None:
    closes = _seq(list(range(1, 21)))  # 1..20 -> media 10.5
    assert sma(closes, 20) == D("10.5")

    s19 = sma_series(closes[:19], 20)
    assert len(s19) == 19
    assert s19 == tuple([None] * 19)
    assert sma(closes[:19], 20) is None

    s20 = sma_series(closes, 20)
    assert s20[:19] == tuple([None] * 19)
    assert s20[19] == D("10.5")

    # Ultimos 19 valores iguales a 2 y el vigesimo igual a 42: (19*2 + 42)/20 = 4.
    custom = [D("2")] * 19 + [D("42")]
    assert sma(custom, 20) == D("4")


def test_sma_solo_usa_ultima_ventana() -> None:
    closes = [D("999")] * 5 + _seq([10, 20, 30])
    assert sma(closes, 3) == D("20")


# --- EMA ---------------------------------------------------------------------


def test_ema_span3_recurrencia_manual_con_semilla_primer_cierre() -> None:
    # span=3 -> alpha = 2/4 = 0.5 (exacto en decimal).
    # EMA0 = 10
    # EMA1 = 0.5*13 + 0.5*10 = 11.5
    # EMA2 = 0.5*16 + 0.5*11.5 = 13.75
    # EMA3 = 0.5*19 + 0.5*13.75 = 16.375
    closes = _seq([10, 13, 16, 19])
    series = ema_series(closes, 3)

    assert len(series) == 4
    assert series[0] is None
    assert series[1] is None
    # Aunque el primer punto grafico se publica en i = span-1 = 2, incorpora la
    # recurrencia completa desde C_0 (por eso vale 13.75 y no 14.5).
    assert series[2] == D("13.75")
    assert series[3] == D("16.375")
    assert ema(closes, 3) == D("16.375")
    assert ema(closes[:2], 3) is None
    assert ema_series(closes[:2], 3) == (None, None)


def test_ema20_y_ema50_semilla_c0_y_umbral_escalar() -> None:
    # 20 cierres: diecinueve en 100 y el ultimo en 120.
    # EMA se mantiene en 100 hasta i=18. En i=19:
    # EMA_19 = alpha*120 + (1-alpha)*100 con alpha = 2/21.
    closes = [D("100")] * 19 + [D("120")]
    alpha = D(2) / D(21)
    expected_ema20 = alpha * D("120") + (D(1) - alpha) * D("100")

    e20_series = ema_series(closes, 20)
    assert len(e20_series) == 20
    assert e20_series[:19] == tuple([None] * 19)
    assert e20_series[19] is not None
    assert abs(e20_series[19] - expected_ema20) < D("1e-25")
    assert ema(closes[:19], 20) is None

    # EMA50 exige 50 cierres para el escalar y su serie empieza en indice 49.
    c49 = _seq([D("100") + D(i) for i in range(49)])
    assert ema(c49, 50) is None
    assert all(v is None for v in ema_series(c49, 50))
    c50 = c49 + [D("200")]
    e50 = ema_series(c50, 50)
    assert e50[48] is None
    assert e50[49] is not None
    assert ema(c50, 50) == e50[49]


# --- RSI (Wilder) ------------------------------------------------------------


def test_rsi_wilder_cadena_exacta_calculada_a_mano() -> None:
    # period = 2, closes = [10, 16, 14, 12, 11]
    # deltas: +6, -2, -2, -1
    # i=2: avg_gain = (6+0)/2 = 3, avg_loss = (0+2)/2 = 1 -> RS = 3 -> RSI = 100 - 25 = 75
    # i=3 (delta -2): avg_gain = (3*1+0)/2 = 1.5, avg_loss = (1*1+2)/2 = 1.5
    #     -> RS = 1 -> RSI = 50
    # i=4 (delta -1): avg_gain = (1.5*1+0)/2 = 0.75, avg_loss = (1.5*1+1)/2 = 1.25
    #     -> RS = 0.6 -> RSI = 100 - 100/1.6 = 100 - 62.5 = 37.5
    closes = _seq([10, 16, 14, 12, 11])
    out = rsi_series(closes, 2)
    assert out == (None, None, D("75"), D("50"), D("37.5"))


def test_rsi14_frontera_14_15_semillas_y_casos_extremos() -> None:
    # Solo subidas: 1..15 -> 14 deltas positivos -> RSI = 100.
    c15_up = _seq(list(range(1, 16)))
    r15_up = rsi_series(c15_up, 14)
    assert len(r15_up) == 15
    assert r15_up[:14] == tuple([None] * 14)
    assert r15_up[14] == D("100")
    assert rsi_series(c15_up[:14], 14) == tuple([None] * 14)

    # Solo bajadas: 30..16 -> RSI = 0.
    c15_down = _seq(range(30, 15, -1))
    assert rsi_series(c15_down, 14)[-1] == D("0")

    # Serie plana (sin ganancias ni perdidas): RSI = 50.
    flat = [D("123.45")] * 16
    assert rsi_series(flat, 14)[14:] == (D("50"), D("50"))
    assert rsi_series(flat, 14)[13] is None


def test_rsi14_recurrencia_posterior_coincide_con_wilder_no_sma() -> None:
    # Construye cierres explicitos para conocer cada delta exactamente.
    closes = [D("100")] + [D("100") + D(i) for i in range(1, 20)] + [D("118")]
    # deltas en indices 1..19 = +1 -> avg_gain = 1, avg_loss = 0 hasta i = 19 (RSI = 100).
    # En i = 20 hay un delta -1 (close 119 -> 118, gain = 0, loss = 1):
    # avg_gain = (1*13 + 0)/14 = 13/14, avg_loss = (0*13 + 1)/14 = 1/14 -> RS = 13.
    # RSI = 100 - 100/(1 + 13) = 100 - 100/14 = 650/7 = 92.857142857...
    r = rsi_series(closes, 14)
    assert r[14] == D("100")
    assert r[19] == D("100")
    assert abs(r[20] - D(650) / D(7)) < D("1e-25")


# --- MACD --------------------------------------------------------------------


def test_macd_parametros_pequenos_calculados_a_mano_exactos() -> None:
    # fast=3 (alpha=0.5), slow=7 (alpha=0.25), signal=3 (alpha=0.5).
    # Minimo exigido = slow + signal - 1 = 7 + 3 - 1 = 9 cierres.
    # start = slow - 1 = 6 (indice del septimo cierre).
    closes = _seq([10, 11, 12, 13, 14, 15, 16, 17, 18])

    # n = 8 < 9: las tres series completas son None.
    short = macd_series(closes[:8], fast=3, slow=7, signal=3)
    for s in short:
        assert s == tuple([None] * 8)

    line, sig, hist = macd_series(closes, fast=3, slow=7, signal=3)
    assert len(line) == len(sig) == len(hist) == 9
    assert line[:6] == (None,) * 6
    assert sig[:6] == (None,) * 6
    assert hist[:6] == (None,) * 6

    # EMA3 manual: [10, 10.5, 11.25, 12.125, 13.0625, 14.03125, 15.015625, 16.0078125, 17.00390625]
    # EMA7 manual: [10, 10.25, 10.6875, 11.265625, 11.94921875, 12.7119140625,
    #               13.533935546875, 14.40045166015625, 15.3003387451171875]
    assert line[6] == D("15.015625") - D("13.533935546875")
    assert line[6] == D("1.481689453125")
    # Semilla de senal en el primer valor de linea (NO media simple):
    assert sig[6] == line[6]
    assert hist[6] == D("0")

    # line[7] = 16.0078125 - 14.40045166015625 = 1.60736083984375
    # sig[7]  = 0.5*line[7] + 0.5*sig[6] = 1.544525146484375
    # hist[7] = line[7] - sig[7] = 0.062835693359375
    assert line[7] == D("1.60736083984375")
    assert sig[7] == D("1.544525146484375")
    assert hist[7] == D("0.062835693359375")

    # line[8] = 17.00390625 - 15.3003387451171875 = 1.7035675048828125
    # sig[8]  = 0.5*line[8] + 0.5*sig[7] = 1.62404632568359375
    # hist[8] = 0.07952117919921875
    assert line[8] == D("1.7035675048828125")
    assert sig[8] == D("1.62404632568359375")
    assert hist[8] == D("0.07952117919921875")


def test_macd_12_26_9_frontera_33_34_e_histograma_real() -> None:
    closes = _seq([D("100") + D((i * 7) % 19) * D("0.5") for i in range(40)])
    l33, s33, h33 = macd_series(closes[:33])
    assert l33 == (None,) * 33
    assert s33 == (None,) * 33
    assert h33 == (None,) * 33

    l34, s34, h34 = macd_series(closes[:34])
    assert l34[:25] == (None,) * 25
    assert s34[:25] == (None,) * 25
    assert h34[:25] == (None,) * 25
    assert s34[25] == l34[25]
    assert h34[25] == D("0")
    for i in range(25, 34):
        assert l34[i] is not None and s34[i] is not None and h34[i] is not None
        assert h34[i] == l34[i] - s34[i]


# --- Volatilidad 20d anualizada ----------------------------------------------


def test_volatilidad_window3_caso_exacto_y_annualizacion() -> None:
    # Retornos simples exactos: 110/100 - 1 = 0.1; 132/110 - 1 = 0.2; 171.6/132 - 1 = 0.3.
    # Media = 0.2. Desviaciones: -0.1, 0, +0.1 -> suma cuadrados = 0.02.
    # Varianza muestral (ddof=1): 0.02 / 2 = 0.01 -> std = 0.1 (exacto).
    # Con periods_per_year = 100 -> sqrt(100) = 10 -> vol = 0.1 * 10 = 1.
    # Con periods_per_year = 400 -> sqrt(400) = 20 -> vol = 0.1 * 20 = 2.
    closes = _seq(["100", "110", "132", "171.6"])
    assert simple_returns(closes) == (D("0.1"), D("0.2"), D("0.3"))
    assert volatility_20d(closes, window=3, periods_per_year=100) == D("1")
    assert volatility_20d(closes, window=3, periods_per_year=400) == D("2")


def test_volatilidad_20d_frontera_20_21_y_ratio_365_252() -> None:
    # 21 cierres alternando 100 y 200 -> 20 retornos alternando +1 y -0.5.
    closes = [D("100") if i % 2 == 0 else D("200") for i in range(21)]
    assert volatility_20d(closes[:20], 20, 365) is None

    v365 = volatility_20d(closes, 20, 365)
    v252 = volatility_20d(closes, 20, 252)
    assert v365 is not None and v252 is not None
    # Media de los 20 retornos = (10*1 + 10*(-0.5))/20 = 0.25.
    # Suma de (r - media)^2 = 20 * (0.75)^2 = 11.25; varianza = 11.25/19.
    std_expected = (D("11.25") / D("19")).sqrt()
    assert abs(v365 - std_expected * D(365).sqrt()) < D("1e-25")
    assert abs(v252 - std_expected * D(252).sqrt()) < D("1e-25")
    assert abs((v365 / v252) - (D(365) / D(252)).sqrt()) < D("1e-25")

    # Serie constante -> retornos nulos -> volatilidad 0.
    flat = [D("500")] * 25
    assert volatility_20d(flat, 20, 365) == D("0")

    # sample_std devuelve None con menos de 2 datos.
    assert sample_std([D("1")]) is None
    assert sample_std([]) is None


# --- Agregado, inmutabilidad, anti-lookahead y validaciones ------------------


def test_compute_auxiliary_indicators_estructura_y_unidades() -> None:
    closes = _seq([D("100") + D(i) * D("0.5") for i in range(60)])
    res = compute_auxiliary_indicators(closes, periods_per_year=365, currency="USDT")
    assert res.n_bars == 60
    assert res.periods_per_year == 365
    assert res.ema20.required_bars == 20 and res.ema20.value is not None
    assert res.ema50.required_bars == 50 and res.ema50.value is not None
    assert res.sma20.required_bars == 20 and res.sma20.value is not None
    assert res.rsi14.required_bars == 15 and res.rsi14.value is not None
    assert res.macd.required_bars == 34 and res.macd.value is not None
    assert res.volatility_20d.required_bars == 21 and res.volatility_20d.value is not None
    assert res.ema20.unit == "USDT"
    assert res.volatility_20d.unit == "%"

    with pytest.raises(FrozenInstanceError):
        res.n_bars = 1  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        res.ema20.value = D("1")  # type: ignore[misc]


@pytest.mark.parametrize("n", [5, 15, 20, 21, 34, 50, 80])
def test_prefijo_y_no_lookahead_en_series(n: int) -> None:
    full_closes = _seq([D("200") + D(((i * 17) % 31) - 15) * D("0.7") for i in range(120)])
    full = compute_auxiliary_indicators(full_closes, periods_per_year=365)
    prefix_closes = full_closes[:n]
    part = compute_auxiliary_indicators(prefix_closes, periods_per_year=365)

    series_pairs = [
        (part.ema20_series, full.ema20_series),
        (part.ema50_series, full.ema50_series),
        (part.sma20_series, full.sma20_series),
        (part.rsi14_series, full.rsi14_series),
        (part.macd_line_series, full.macd_line_series),
        (part.macd_signal_series, full.macd_signal_series),
        (part.macd_histogram_series, full.macd_histogram_series),
    ]
    for part_s, full_s in series_pairs:
        assert len(part_s) == n
        assert part_s == full_s[:n]

    # El valor escalar de un prefijo es exactamente el punto n-1 de la serie
    # completa cuando el prefijo alcanza el minimo del indicador.
    for part_card, full_series in (
        (part.ema20, full.ema20_series),
        (part.ema50, full.ema50_series),
        (part.sma20, full.sma20_series),
        (part.rsi14, full.rsi14_series),
        (part.macd, full.macd_line_series),
    ):
        if n >= part_card.required_bars:
            assert part_card.value is not None
            assert part_card.value == full_series[n - 1]
        else:
            assert part_card.value is None

    assert (part.volatility_20d.value is not None) == (n >= 21)
    if n == 120:
        assert part.volatility_20d.value == full.volatility_20d.value


def test_valores_no_finitos_no_se_fabrican() -> None:
    # Con cierres extremos validos (positivos), nunca aparece NaN/Infinity en la salida.
    closes = [D("1e-12")] * 30 + [D("1e12")] + [D("1e-12")] * 30
    res = compute_auxiliary_indicators(closes, periods_per_year=365)
    for card in (res.ema20, res.ema50, res.sma20, res.rsi14, res.macd, res.volatility_20d):
        if card.value is not None:
            assert card.value.is_finite()


@pytest.mark.parametrize("bad_value", [100.0, 100, "100", D("NaN"), D("Infinity"), D("-Infinity")])
def test_rechaza_cierres_que_no_sean_decimal_finito(bad_value: object) -> None:
    closes: list[object] = [D("10")] * 25 + [bad_value]
    with pytest.raises(ValidationError):
        sma_series(closes, 20)  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        compute_auxiliary_indicators(closes)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "call",
    [
        lambda: sma([], 0),
        lambda: ema_series([], -1),
        lambda: rsi_series([], 0),
        lambda: macd_series([], 0, 26, 9),
        lambda: volatility_20d([], 1, 365),
        lambda: volatility_20d([], 20, 0),
        lambda: volatility_20d([], 20, True),
        lambda: sma("not-a-sequence-of-decimals", 20),  # str contiene chars, falla en elemento
    ],
)
def test_parametros_invalidos_lanzan_validation_error(call: object) -> None:
    with pytest.raises(ValidationError):
        call()  # type: ignore[operator]


# --- DET-02: Swing High / Swing Low ---


def test_swing_high_basico_y_5_anteriores_5_posteriores() -> None:
    """Swing high: high[5] estrictamente mayor que sus 5 anteriores y 5 posteriores.

    Calculo manual: highs = [10, 11, 12, 13, 14, 100, 15, 16, 17, 18, 19].
    En i=5: 100 > 10,11,12,13,14 y 100 > 15,16,17,18,19. Confirmacion en i+5=10.
    """
    closes = [D("10")] * 11
    highs = [
        D("10"), D("11"), D("12"), D("13"), D("14"), D("100"),
        D("15"), D("16"), D("17"), D("18"), D("19"),
    ]
    lows = [D("5")] * 11  # todos iguales: no hay swing low por empate
    result = _swing_high_low(closes, highs, lows)
    assert result == ((5, D("100"), "HIGH", "10"),)
    idx, precio, tipo, confirmacion_idx = result[0]
    assert idx == 5
    assert tipo == "HIGH"
    assert precio == D("100")
    assert confirmacion_idx == "10"


def test_swing_low_basico() -> None:
    """Swing low: low[5] estrictamente menor que sus 5 anteriores y 5 posteriores.

    Calculo manual: lows = [10, 11, 12, 13, 14, 1, 15, 16, 17, 18, 19].
    En i=5: 1 < 10,11,12,13,14 y 1 < 15,16,17,18,19. Confirmacion en i+5=10.
    """
    closes = [D("10")] * 11
    highs = [D("100")] * 11  # todos iguales: no hay swing high por empate
    lows = [
        D("10"), D("11"), D("12"), D("13"), D("14"), D("1"),
        D("15"), D("16"), D("17"), D("18"), D("19"),
    ]
    result = _swing_high_low(closes, highs, lows)
    assert result == ((5, D("1"), "LOW", "10"),)
    idx, precio, tipo, confirmacion_idx = result[0]
    assert idx == 5
    assert tipo == "LOW"
    assert precio == D("1")
    assert confirmacion_idx == "10"


def test_swing_empates_no_cuentan_alto() -> None:
    """Un empate en el maximo impide el swing high; el swing low conocido si cuenta.

    Calculo manual con 12 velas (i=5 e i=6 son los unicos indices con 5 a cada lado):
    highs[5]=highs[6]=100 (empate, ninguno es estricto); lows[6]=1 y el resto lows=10
    (i=6 es minimo estricto: 1 < 10 en sus 10 vecinas). Resultado: LOW en i=6, precio 1,
    confirmacion en i+5=11. No debe existir ningun HIGH.
    """
    closes = [D("10")] * 12
    highs = [D("50")] * 12
    highs[5] = D("100")
    highs[6] = D("100")
    lows = [D("10")] * 12
    lows[6] = D("1")
    result = _swing_high_low(closes, highs, lows)
    assert result == ((6, D("1"), "LOW", "11"),)
    idx, precio, tipo, confirmacion_idx = result[0]
    assert idx == 6
    assert tipo == "LOW"
    assert precio == D("1")
    assert confirmacion_idx == "11"
    assert all(p[2] != "HIGH" for p in result)


def test_swing_empates_no_cuentan_bajo() -> None:
    """Un empate en el minimo impide el swing low; el swing high conocido si cuenta.

    Calculo manual con 12 velas: lows[5]=lows[6]=10 (empate, ninguno es estricto);
    highs[6]=200 y el resto highs=50 (i=6 es maximo estricto: 200 > 50 en sus 10
    vecinas). Resultado: HIGH en i=6, precio 200, confirmacion en i+5=11. No debe
    existir ningun LOW.
    """
    closes = [D("10")] * 12
    highs = [D("50")] * 12
    highs[6] = D("200")
    lows = [D("50")] * 12
    lows[5] = D("10")
    lows[6] = D("10")
    result = _swing_high_low(closes, highs, lows)
    assert result == ((6, D("200"), "HIGH", "11"),)
    idx, precio, tipo, confirmacion_idx = result[0]
    assert idx == 6
    assert tipo == "HIGH"
    assert precio == D("200")
    assert confirmacion_idx == "11"
    assert all(p[2] != "LOW" for p in result)


def test_menos_de_11_velas_no_disponible() -> None:
    """Con menos de 11 velas no hay puntos: no existe i con 5 anteriores y 5 posteriores.

    Con 10 velas (indices 0..9), i=5 tendria high=100 y seria el candidato esperado
    (indice 5, tipo HIGH, precio 100, confirmacion 10), pero faltan las 5 velas
    posteriores; el resultado debe ser vacio. Con 9 velas tampoco hay candidatos.
    """
    closes = [D("10")] * 10
    highs = [D("10")] * 10
    highs[5] = D("100")
    lows = [D("5")] * 10
    result10 = _swing_high_low(closes, highs, lows)
    assert result10 == ()
    assert (5, D("100"), "HIGH", "10") not in result10
    result9 = _swing_high_low(closes[:9], highs[:9], lows[:9])
    assert result9 == ()
    assert (5, D("100"), "HIGH", "10") not in result9


def test_swing_high_con_11_velas_exactas() -> None:
    """Con exactamente 11 velas solo i=5 tiene 5 vecinas a cada lado.

    Calculo manual: highs = [10]*5 + [123.45] + [10]*5; lows todos 5.
    En i=5: 123.45 > 10 en las 10 vecinas. Resultado: indice 5, HIGH, precio 123.45,
    confirmacion en i+5=10.
    """
    closes = [D("10")] * 11
    highs = [D("10")] * 11
    highs[5] = D("123.45")
    lows = [D("5")] * 11
    result = _swing_high_low(closes, highs, lows)
    assert result == ((5, D("123.45"), "HIGH", "10"),)
    idx, precio, tipo, confirmacion_idx = result[0]
    assert idx == 5
    assert tipo == "HIGH"
    assert precio == D("123.45")
    assert confirmacion_idx == "10"


def test_swing_low_con_11_velas_exactas() -> None:
    """Con exactamente 11 velas solo i=5 tiene 5 vecinas a cada lado.

    Calculo manual: highs todos 100 (empate); lows[5]=0.5 y el resto 10.
    En i=5: 0.5 < 10 en las 10 vecinas. Resultado: indice 5, LOW, precio 0.5,
    confirmacion en i+5=10.
    """
    closes = [D("10")] * 11
    highs = [D("100")] * 11
    lows = [D("10")] * 11
    lows[5] = D("0.5")
    result = _swing_high_low(closes, highs, lows)
    assert result == ((5, D("0.5"), "LOW", "10"),)
    idx, precio, tipo, confirmacion_idx = result[0]
    assert idx == 5
    assert tipo == "LOW"
    assert precio == D("0.5")
    assert confirmacion_idx == "10"


def test_swing_points_estructura_dto() -> None:
    """El DTO incluye swing_points con fecha, tipo, precio y fecha de confirmacion.

    Datos manuales (11 velas desde 2024-01-01 en intervalo 1d): lows todos 10;
    highs de las vecinas 20 y high[5]=50. El unico punto es i=5 (2024-01-06),
    HIGH, precio 50 ("50" como string), confirmado en i+5=10 (2024-01-11).
    """
    from datetime import datetime, timedelta, timezone

    from ami_next.application.services.indicators_service import build_indicators_payload
    from ami_next.domain import canonical
    from ami_next.domain.models.snapshot import (
        Candle,
        MarketSnapshot,
        Provenance,
        QualityReport,
        compose_payload,
    )

    base_time = datetime(2024, 1, 1, tzinfo=timezone.utc)
    bars = []
    for i in range(11):
        bar_time = base_time + timedelta(days=i)
        high = D("50") if i == 5 else D("20")
        bars.append(
            Candle(
                open_time_utc=bar_time,
                close_time_utc=bar_time + timedelta(days=1),
                available_at_utc=bar_time + timedelta(days=1),
                open=D("15"),
                high=high,
                low=D("10"),
                close=D("15"),
                volume=D("100"),
                currency="USD",
                provider="test",
                is_simulated=True,
            )
        )

    provenance = Provenance(
        source_type="simulated",
        provider="test",
        license="MIT",
        fetched_at_utc=base_time,
        is_simulated=True,
    )
    quality = QualityReport(
        quality_status="ok",
        staleness_minutes=0,
        bars_used=11,
        provenance=provenance,
        is_simulated=True,
    )
    payload = compose_payload(
        symbol="TEST",
        interval="1d",
        bars=tuple(bars),
        provider="test",
        provenance=provenance,
        quality=quality,
        market_ts_utc=bars[-1].close_time_utc,
        ingested_at_utc=base_time + timedelta(days=13),
        as_of_utc=base_time + timedelta(days=12),
        is_simulated=True,
        contract_version="1.0.0",
        metadata={},
    )
    snapshot = MarketSnapshot(
        snapshot_id=canonical.short_id(payload),
        symbol="TEST",
        interval="1d",
        bars=tuple(bars),
        provider="test",
        provenance=provenance,
        quality=quality,
        market_ts_utc=bars[-1].close_time_utc,
        ingested_at_utc=base_time + timedelta(days=13),
        as_of_utc=base_time + timedelta(days=12),
        is_simulated=True,
        content_hash=canonical.content_hash(payload),
        contract_version="1.0.0",
    )

    result = build_indicators_payload(
        snapshot,
        source="test",
        symbol="TEST",
        currency="USD",
        interval="1d",
    )
    assert "swing_points" in result
    points = result["swing_points"]
    assert points == (
        {
            "date": "2024-01-06",
            "type": "HIGH",
            "price": "50",
            "confirmed_date": "2024-01-11",
        },
    )
    punto = points[0]
    assert punto["date"] == "2024-01-06"
    assert punto["type"] == "HIGH"
    assert punto["price"] == "50"
    assert punto["confirmed_date"] == "2024-01-11"


def test_swing_points_json_serializable() -> None:
    """El DTO completo con un punto swing real es serializable con json.dumps."""
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal
    import json

    from ami_next.application.services.indicators_service import build_indicators_payload
    from ami_next.domain import canonical
    from ami_next.domain.models.snapshot import (
        Candle,
        MarketSnapshot,
        Provenance,
        QualityReport,
        compose_payload,
    )

    base_time = datetime(2024, 1, 1, tzinfo=timezone.utc)
    bars = []
    for i in range(11):
        bar_time = base_time + timedelta(days=i)
        high = Decimal("50") if i == 5 else Decimal("20")
        bars.append(
            Candle(
                open_time_utc=bar_time,
                close_time_utc=bar_time + timedelta(days=1),
                available_at_utc=bar_time + timedelta(days=1),
                open=Decimal("15"),
                high=high,
                low=Decimal("10"),
                close=Decimal("15"),
                volume=Decimal("100"),
                currency="USD",
                provider="test",
                is_simulated=True,
            )
        )

    provenance = Provenance(
        source_type="simulated",
        provider="test",
        license="MIT",
        fetched_at_utc=base_time,
        is_simulated=True,
    )
    quality = QualityReport(
        quality_status="ok",
        staleness_minutes=0,
        bars_used=11,
        provenance=provenance,
        is_simulated=True,
    )
    payload = compose_payload(
        symbol="TEST",
        interval="1d",
        bars=tuple(bars),
        provider="test",
        provenance=provenance,
        quality=quality,
        market_ts_utc=bars[-1].close_time_utc,
        ingested_at_utc=base_time + timedelta(days=13),
        as_of_utc=base_time + timedelta(days=12),
        is_simulated=True,
        contract_version="1.0.0",
        metadata={},
    )
    snapshot = MarketSnapshot(
        snapshot_id=canonical.short_id(payload),
        symbol="TEST",
        interval="1d",
        bars=tuple(bars),
        provider="test",
        provenance=provenance,
        quality=quality,
        market_ts_utc=bars[-1].close_time_utc,
        ingested_at_utc=base_time + timedelta(days=13),
        as_of_utc=base_time + timedelta(days=12),
        is_simulated=True,
        content_hash=canonical.content_hash(payload),
        contract_version="1.0.0",
    )

    result = build_indicators_payload(
        snapshot,
        source="test",
        symbol="TEST",
        currency="USD",
        interval="1d",
    )
    serialized = json.dumps(result, allow_nan=False)
    parsed = json.loads(serialized)
    assert parsed["swing_points"] == [
        {
            "date": "2024-01-06",
            "type": "HIGH",
            "price": "50",
            "confirmed_date": "2024-01-11",
        }
    ]


def test_swing_anti_lookahead_futuras_velas() -> None:
    """Anti-lookahead: las velas futuras no cambian los puntos ya confirmados.

    Calculo manual: highs[5]=100, highs[15]=500, el resto 10; lows todos 5.
    Con 10 velas no hay punto (faltan las 5 posteriores a i=5). Con 11..16 velas
    el unico punto confirmado es i=5 (HIGH 100, confirmado en i+5=10): el pico
    de 500 en i=15 no altera el punto ya confirmado.
    """
    closes = [D("10")] * 16
    highs = [D("10")] * 16
    highs[5] = D("100")
    highs[15] = D("500")
    lows = [D("5")] * 16
    punto = (5, D("100"), "HIGH", "10")
    assert _swing_high_low(closes[:10], highs[:10], lows[:10]) == ()
    for n in range(11, 17):
        assert _swing_high_low(closes[:n], highs[:n], lows[:n]) == (punto,)


# End of DET-02 tests


# --- DET-06 / DET-07: Equal Highs / Equal Lows --------------------------------


def test_equal_high_par_valido() -> None:
    """Par valido: ref=100, segundo=100.05, tol=0.001 => |0.05| <= 0.1."""
    closes = [D("50")] * 21
    swings = (
        (5, D("100"), "HIGH", "10"),
        (15, D("100.05"), "HIGH", "20"),
    )
    result = _equal_highs_lows(swings, closes)
    assert result == (
        {
            "type": "HIGH",
            "ref_price": D("100"),
            "ref_idx": 5,
            "swing_indices": (5, 15),
            "confirmed_idx": 20,
            "status": "active",
            "broken_idx": None,
        },
    )


def test_equal_high_borde_y_fuera_tolerancia() -> None:
    """Borde incluido (100.10) y fuera excluido (100.11) con ref=100, tol=0.001."""
    closes = [D("50")] * 35
    swings = (
        (5, D("100"), "HIGH", "10"),
        (15, D("100.10"), "HIGH", "20"),  # borde: |0.10| <= 100*0.001 = 0.10
        (25, D("100.11"), "HIGH", "30"),  # fuera: |0.11| <= 0.10 es falso
    )
    result = _equal_highs_lows(swings, closes)
    assert len(result) == 1
    level = result[0]
    assert level["type"] == "HIGH"
    assert level["ref_price"] == D("100")
    assert level["swing_indices"] == (5, 15)
    assert level["confirmed_idx"] == 20
    assert level["status"] == "active"
    assert level["broken_idx"] is None


def test_equal_high_tres_toques() -> None:
    """Tres toques en un mismo nivel: confirmacion se mantiene en el segundo."""
    closes = [D("50")] * 35
    swings = (
        (5, D("100"), "HIGH", "10"),
        (15, D("100.05"), "HIGH", "20"),
        (25, D("99.95"), "HIGH", "30"),
    )
    # |100.05-100|=0.05 <= 0.1; |99.95-100|=0.05 <= 0.1
    result = _equal_highs_lows(swings, closes)
    assert result == (
        {
            "type": "HIGH",
            "ref_price": D("100"),
            "ref_idx": 5,
            "swing_indices": (5, 15, 25),
            "confirmed_idx": 20,
            "status": "active",
            "broken_idx": None,
        },
    )


def test_equal_high_ruptura_antes_de_confirmar() -> None:
    """Si rompe antes del segundo swing, el nivel no se emite."""
    closes = [D("50")] * 25
    closes[12] = D("101")  # > 100*1.001 = 100.1 => rompe antes del 2do swing
    swings = (
        (5, D("100"), "HIGH", "10"),
        (15, D("100.05"), "HIGH", "20"),
    )
    result = _equal_highs_lows(swings, closes)
    assert result == ()


def test_equal_high_ruptura_despues_de_confirmar() -> None:
    """Si rompe despues de confirmar, se conserva como roto."""
    closes = [D("50")] * 30
    closes[22] = D("100.2")  # > 100.1 => rompe despues de confirmar
    swings = (
        (5, D("100"), "HIGH", "10"),
        (15, D("100.05"), "HIGH", "20"),
    )
    result = _equal_highs_lows(swings, closes)
    assert result == (
        {
            "type": "HIGH",
            "ref_price": D("100"),
            "ref_idx": 5,
            "swing_indices": (5, 15),
            "confirmed_idx": 20,
            "status": "broken",
            "broken_idx": 22,
        },
    )


def test_equal_high_roto_no_admite_mas_swings() -> None:
    """Un nivel roto no admite mas swings."""
    closes = [D("50")] * 35
    closes[22] = D("100.2")  # rompe
    swings = (
        (5, D("100"), "HIGH", "10"),
        (15, D("100.05"), "HIGH", "20"),
        (28, D("100.02"), "HIGH", "33"),
    )
    result = _equal_highs_lows(swings, closes)
    assert len(result) == 1
    assert result[0]["swing_indices"] == (5, 15)
    assert result[0]["status"] == "broken"
    assert result[0]["broken_idx"] == 22


def test_equal_high_menos_de_dos_swings() -> None:
    """Con menos de dos swings no se emite nivel."""
    closes = [D("50")] * 20
    swings = ((5, D("100"), "HIGH", "10"),)
    assert _equal_highs_lows(swings, closes) == ()
    assert _equal_highs_lows((), closes) == ()


def test_equal_high_usa_nivel_mas_antiguo_cuando_encaja_en_varios() -> None:
    """Si encaja en varios niveles activos, usa el mas antiguo."""
    closes = [D("50")] * 35
    swings = (
        (5, D("100"), "HIGH", "10"),     # nivel A ref=100
        (15, D("100.2"), "HIGH", "20"),   # |0.2|>0.1 => nivel B ref=100.2
        (25, D("100.1"), "HIGH", "30"),   # encaja en A (0.1<=0.1) y en B (0.1<=0.1002) => A
    )
    result = _equal_highs_lows(swings, closes)
    assert len(result) == 1
    assert result[0]["ref_price"] == D("100")
    assert result[0]["swing_indices"] == (5, 25)
    assert result[0]["confirmed_idx"] == 30


def test_equal_low_par_valido_y_ruptura() -> None:
    """LOW simetrico: par valido y ruptura por debajo de ref*(1-tol)."""
    closes = [D("150")] * 30
    swings = (
        (5, D("100"), "LOW", "10"),
        (15, D("99.95"), "LOW", "20"),
    )
    # |99.95-100|=0.05 <= 100*0.001=0.1 => par valido
    r1 = _equal_highs_lows(swings, [D("150")] * 21)
    assert len(r1) == 1
    assert r1[0]["type"] == "LOW"
    assert r1[0]["ref_price"] == D("100")
    assert r1[0]["swing_indices"] == (5, 15)
    assert r1[0]["confirmed_idx"] == 20
    assert r1[0]["status"] == "active"

    # ruptura: close < 100*(1-0.001)=99.9
    closes[22] = D("99.8")
    r2 = _equal_highs_lows(swings, closes)
    assert r2[0]["status"] == "broken"
    assert r2[0]["broken_idx"] == 22


def test_equal_high_anti_lookahead_futuras_velas() -> None:
    """Velas futuras pueden marcar roto, no borrar ni adelantar niveles."""
    swings = (
        (5, D("100"), "HIGH", "10"),
        (15, D("100.05"), "HIGH", "20"),
    )
    assert _equal_highs_lows(swings, [D("50")] * 20) == ()
    closes_short = [D("50")] * 21
    r1 = _equal_highs_lows(swings, closes_short)
    assert len(r1) == 1
    assert r1[0]["status"] == "active"
    assert r1[0]["swing_indices"] == (5, 15)
    assert r1[0]["confirmed_idx"] == 20

    closes_long = [D("50")] * 30
    closes_long[25] = D("101")  # ruptura futura
    r2 = _equal_highs_lows(swings, closes_long)
    assert len(r2) == 1
    assert r2[0]["status"] == "broken"
    assert r2[0]["broken_idx"] == 25
    # no borra ni adelanta
    assert r2[0]["swing_indices"] == (5, 15)
    assert r2[0]["confirmed_idx"] == 20
    assert r2[0]["ref_price"] == D("100")
    assert r2[0]["ref_idx"] == 5


def test_equal_levels_dto_estructura_y_json_serializable() -> None:
    """DTO de equal levels: estructura esperada y JSON serializable."""
    from datetime import datetime, timedelta, timezone
    import json

    from ami_next.application.services.indicators_service import build_indicators_payload
    from ami_next.domain import canonical
    from ami_next.domain.models.snapshot import (
        Candle,
        MarketSnapshot,
        Provenance,
        QualityReport,
        compose_payload,
    )

    base_time = datetime(2024, 1, 1, tzinfo=timezone.utc)
    bars = []
    for i in range(25):
        bar_time = base_time + timedelta(days=i)
        if i == 5:
            high = D("100")
        elif i == 15:
            high = D("100.05")
        else:
            high = D("60")
        bars.append(
            Candle(
                open_time_utc=bar_time,
                close_time_utc=bar_time + timedelta(days=1),
                available_at_utc=bar_time + timedelta(days=1),
                open=D("15"),
                high=high,
                low=D("10"),
                close=D("50"),
                volume=D("100"),
                currency="USD",
                provider="test",
                is_simulated=True,
            )
        )

    provenance = Provenance(
        source_type="simulated",
        provider="test",
        license="MIT",
        fetched_at_utc=base_time,
        is_simulated=True,
    )
    quality = QualityReport(
        quality_status="ok",
        staleness_minutes=0,
        bars_used=25,
        provenance=provenance,
        is_simulated=True,
    )
    payload = compose_payload(
        symbol="TEST",
        interval="1d",
        bars=tuple(bars),
        provider="test",
        provenance=provenance,
        quality=quality,
        market_ts_utc=bars[-1].close_time_utc,
        ingested_at_utc=base_time + timedelta(days=27),
        as_of_utc=base_time + timedelta(days=26),
        is_simulated=True,
        contract_version="1.0.0",
        metadata={},
    )
    snapshot = MarketSnapshot(
        snapshot_id=canonical.short_id(payload),
        symbol="TEST",
        interval="1d",
        bars=tuple(bars),
        provider="test",
        provenance=provenance,
        quality=quality,
        market_ts_utc=bars[-1].close_time_utc,
        ingested_at_utc=base_time + timedelta(days=27),
        as_of_utc=base_time + timedelta(days=26),
        is_simulated=True,
        content_hash=canonical.content_hash(payload),
        contract_version="1.0.0",
    )

    result = build_indicators_payload(
        snapshot,
        source="test",
        symbol="TEST",
        currency="USD",
        interval="1d",
    )
    assert "equal_levels" in result
    levels = result["equal_levels"]
    assert levels == (
        {
            "type": "HIGH",
            "ref_price": "100",
            "swing_dates": ["2024-01-06", "2024-01-16"],
            "confirmed_date": "2024-01-21",
            "status": "active",
            "broken_date": None,
        },
    )
    # precios con format(x, "f") y DTO serializable
    assert levels[0]["ref_price"] == format(D("100"), "f")
    serialized = json.dumps(result, allow_nan=False)
    parsed = json.loads(serialized)
    assert parsed["equal_levels"][0]["ref_price"] == "100"
    assert parsed["equal_levels"][0]["status"] == "active"


# --- DET-14: Fakeouts / Falsas rupturas --------------------------------------


def test_fakeout_ambas_direcciones() -> None:
    """Fakeout alcista sobre HIGH y bajista sobre LOW."""
    highs_lvl = [{"type": "HIGH", "ref_price": D("100"), "ref_idx": 1, "swing_indices": (1, 5), "confirmed_idx": 5, "status": "active", "broken_idx": None}]
    highs = [D("50")] * 10
    lows = [D("10")] * 10
    closes = [D("50")] * 10
    highs[6] = D("101")   # > 100.1
    closes[6] = D("100")  # <= 100.1 => fakeout up
    r = _fakeout_events(highs_lvl, highs, lows, closes)
    assert len(r) == 1
    assert r[0]["level_type"] == "HIGH"
    assert r[0]["direction"] == "up"
    assert r[0]["idx"] == 6
    assert r[0]["wick_extreme"] == D("101")
    assert r[0]["close"] == D("100")
    assert r[0]["status"] == "confirmed"
    assert r[0]["invalidated_idx"] is None

    lows_lvl = [{"type": "LOW", "ref_price": D("100"), "ref_idx": 1, "swing_indices": (1, 5), "confirmed_idx": 5, "status": "active", "broken_idx": None}]
    highs2 = [D("150")] * 10
    lows2 = [D("110")] * 10
    closes2 = [D("120")] * 10
    lows2[6] = D("99.8")   # < 99.9
    closes2[6] = D("100")  # >= 99.9 => fakeout down
    r2 = _fakeout_events(lows_lvl, highs2, lows2, closes2)
    assert len(r2) == 1
    assert r2[0]["level_type"] == "LOW"
    assert r2[0]["direction"] == "down"
    assert r2[0]["idx"] == 6
    assert r2[0]["wick_extreme"] == D("99.8")
    assert r2[0]["close"] == D("100")
    assert r2[0]["status"] == "confirmed"


def test_fakeout_igualdad_en_bordes() -> None:
    """Empates en borde: mecha estricta, cierre inclusivo."""
    level = [{"type": "HIGH", "ref_price": D("100"), "ref_idx": 1, "swing_indices": (1, 5), "confirmed_idx": 5, "status": "active", "broken_idx": None}]
    # high == upper (100.1) NO es > 100.1 => no fakeout
    highs = [D("50")] * 10
    lows = [D("10")] * 10
    closes = [D("50")] * 10
    highs[6] = D("100.1")
    closes[6] = D("100")
    assert _fakeout_events(level, highs, lows, closes) == ()

    # high > upper pero close == upper (100.1) => SI es fakeout (cierre inclusivo)
    highs2 = [D("50")] * 10
    closes2 = [D("50")] * 10
    highs2[6] = D("100.2")
    closes2[6] = D("100.1")
    r = _fakeout_events(level, highs2, lows, closes2)
    assert len(r) == 1
    assert r[0]["close"] == D("100.1")

    # LOW: low == lower (99.9) NO es < 99.9
    level_low = [{"type": "LOW", "ref_price": D("100"), "ref_idx": 1, "swing_indices": (1, 5), "confirmed_idx": 5, "status": "active", "broken_idx": None}]
    highs3 = [D("150")] * 10
    lows3 = [D("110")] * 10
    closes3 = [D("120")] * 10
    lows3[6] = D("99.9")
    closes3[6] = D("100")
    assert _fakeout_events(level_low, highs3, lows3, closes3) == ()

    # LOW: low < lower y close == lower => SI
    lows4 = [D("110")] * 10
    closes4 = [D("120")] * 10
    lows4[6] = D("99.8")
    closes4[6] = D("99.9")
    r2 = _fakeout_events(level_low, highs3, lows4, closes4)
    assert len(r2) == 1
    assert r2[0]["close"] == D("99.9")


def test_fakeout_vela_confirmacion_excluida() -> None:
    """No se evalua la vela j == confirmed_idx."""
    level = [{"type": "HIGH", "ref_price": D("100"), "ref_idx": 1, "swing_indices": (1, 5), "confirmed_idx": 5, "status": "active", "broken_idx": None}]
    highs = [D("50")] * 10
    lows = [D("10")] * 10
    closes = [D("50")] * 10
    highs[5] = D("101")   # seria fakeout, pero es la vela de confirmacion
    closes[5] = D("100")
    assert _fakeout_events(level, highs, lows, closes) == ()


def test_fakeout_invalidacion_en_j3_y_no_en_j4() -> None:
    """Invalida en j+3; no invalida en j+4."""
    level = [{"type": "HIGH", "ref_price": D("100"), "ref_idx": 1, "swing_indices": (1, 5), "confirmed_idx": 5, "status": "active", "broken_idx": None}]
    # invalidacion en j+3 (j=6 => j+3=9)
    highs = [D("50")] * 12
    lows = [D("10")] * 12
    closes = [D("50")] * 12
    highs[6] = D("101"); closes[6] = D("100")  # fakeout en j=6
    closes[9] = D("100.2")  # > 100.1 en j+3 => invalida
    r = _fakeout_events(level, highs, lows, closes)
    assert len(r) == 1
    assert r[0]["status"] == "invalidated"
    assert r[0]["invalidated_idx"] == 9

    # sin invalidacion en j+4
    highs2 = [D("50")] * 12
    lows2 = [D("10")] * 12
    closes2 = [D("50")] * 12
    highs2[6] = D("101"); closes2[6] = D("100")
    closes2[10] = D("100.2")  # j+4, fuera de ventana
    r2 = _fakeout_events(level, highs2, lows2, closes2)
    assert len(r2) == 1
    assert r2[0]["status"] == "confirmed"
    assert r2[0]["invalidated_idx"] is None


def test_fakeout_repeticion_suprimida() -> None:
    """No emite otra falsa ruptura del mismo nivel entre j+1 y j+3."""
    level = [{"type": "HIGH", "ref_price": D("100"), "ref_idx": 1, "swing_indices": (1, 5), "confirmed_idx": 5, "status": "active", "broken_idx": None}]
    highs = [D("50")] * 12
    lows = [D("10")] * 12
    closes = [D("50")] * 12
    highs[6] = D("101"); closes[6] = D("100")  # fakeout en j=6
    highs[8] = D("102"); closes[8] = D("100")  # otro fakeout en j+2, debe suprimirse
    r = _fakeout_events(level, highs, lows, closes)
    assert len(r) == 1
    assert r[0]["idx"] == 6


def test_fakeout_nivel_ya_roto() -> None:
    """No emite fakeout sobre nivel ya roto."""
    level = [{"type": "HIGH", "ref_price": D("100"), "ref_idx": 1, "swing_indices": (1, 5), "confirmed_idx": 5, "status": "broken", "broken_idx": 6}]
    highs = [D("50")] * 10
    lows = [D("10")] * 10
    closes = [D("50")] * 10
    highs[7] = D("101"); closes[7] = D("100")
    assert _fakeout_events(level, highs, lows, closes) == ()


def test_fakeout_anti_lookahead() -> None:
    """Velas futuras pueden invalidar, no borrar ni adelantar el evento."""
    level = [{"type": "HIGH", "ref_price": D("100"), "ref_idx": 1, "swing_indices": (1, 5), "confirmed_idx": 5, "status": "active", "broken_idx": None}]
    highs = [D("50")] * 8
    lows = [D("10")] * 8
    closes = [D("50")] * 8
    highs[6] = D("101"); closes[6] = D("100")  # fakeout en j=6
    r1 = _fakeout_events(level, highs, lows, closes)
    assert len(r1) == 1
    assert r1[0]["status"] == "confirmed"
    assert r1[0]["idx"] == 6

    # agregar velas futuras: invalidacion en j+2
    highs2 = [D("50")] * 12
    lows2 = [D("10")] * 12
    closes2 = [D("50")] * 12
    highs2[6] = D("101"); closes2[6] = D("100")
    closes2[8] = D("100.2")  # invalida en j+2
    r2 = _fakeout_events(level, highs2, lows2, closes2)
    assert len(r2) == 1
    assert r2[0]["idx"] == 6
    assert r2[0]["status"] == "invalidated"
    assert r2[0]["invalidated_idx"] == 8
    assert r2[0]["wick_extreme"] == D("101")
    assert r2[0]["close"] == D("100")
