import numpy as np
import pandas as pd
from core.features import sma, ema


def ssma(series: pd.Series, period: int) -> pd.Series:
    """
    Aproximación estable de SSMA (smoothed moving average).
    Usamos RMA/Wilder (alpha=1/period), que suele ser la más cercana práctica.
    """
    return series.ewm(alpha=1 / period, adjust=False).mean()


def elite_stoch_rsi(
    close: pd.Series,
    rsi_period: int,
    k_period: int,
    smooth: int,
    d_period: int,
):
    """
    Replica la estructura del Lua Elite: StochRSI (RSI -> Stochastic -> SMA smooth -> %D).
    Devuelve (K, D) en escala 0-100.
    """
    delta = close - close.shift(1)

    up = ssma(delta.clip(lower=0), rsi_period)
    down = ssma((-delta).clip(lower=0), rsi_period)

    rs = up / down.replace(0, np.nan)
    rsi = 1 - 1 / (1 + rs)
    rsi = rsi.fillna(0.5)

    ll = rsi.rolling(k_period).min()
    hh = rsi.rolling(k_period).max()

    rk = (rsi - ll) / (hh - ll).replace(0, np.nan)
    rk = rk.fillna(0.0)

    k = sma(rk, smooth) * 100
    d = sma(k, d_period)

    return k, d


def cross_ema3_sma6(close: pd.Series):
    """
    Replica tu script:
    BUY_CONDITION y SELL_CONDITION por cruce con pendiente/confirmación.
    """
    ema3 = ema(close, 3)
    sma6 = close.rolling(6).mean()

    buy = (
        (ema3 > sma6)
        & (ema3 > sma6.shift(1))
        & (ema3.shift(1) < sma6)
        & (ema3.shift(1) < sma6.shift(1))
    )

    sell = (
        (ema3 < sma6)
        & (ema3 < sma6.shift(1))
        & (ema3.shift(1) > sma6)
        & (ema3.shift(1) > sma6.shift(1))
    )

    return buy, sell, ema3, sma6
