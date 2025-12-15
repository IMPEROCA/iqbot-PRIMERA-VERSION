import numpy as np
import pandas as pd


def ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False).mean()


def sma(series: pd.Series, period: int) -> pd.Series:
    return series.rolling(period).mean()


def true_range(df: pd.DataFrame) -> pd.Series:
    prev_close = df["c"].shift(1)
    tr = pd.concat(
        [
            (df["h"] - df["l"]),
            (df["h"] - prev_close).abs(),
            (df["l"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return tr


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    return sma(true_range(df), period)


def heikin_ashi(df: pd.DataFrame) -> pd.DataFrame:
    ha = df.copy()

    ha_close = (df["o"] + df["h"] + df["l"] + df["c"]) / 4
    ha_open = np.zeros(len(df))
    ha_open[0] = (df.loc[0, "o"] + df.loc[0, "c"]) / 2

    for i in range(1, len(df)):
        ha_open[i] = (ha_open[i - 1] + ha_close.iloc[i - 1]) / 2

    ha_high = pd.concat(
        [df["h"], pd.Series(ha_open, index=df.index), ha_close], axis=1
    ).max(axis=1)
    ha_low = pd.concat(
        [df["l"], pd.Series(ha_open, index=df.index), ha_close], axis=1
    ).min(axis=1)

    ha["ha_o"] = pd.Series(ha_open, index=df.index)
    ha["ha_c"] = ha_close
    ha["ha_h"] = ha_high
    ha["ha_l"] = ha_low
    return ha


def ha_consolidation(
    ha: pd.DataFrame, lookback: int = 3, doji_ratio: float = 0.10
) -> bool:
    sub = ha.tail(lookback)
    if len(sub) < lookback:
        return True

    body = (sub["ha_c"] - sub["ha_o"]).abs()
    rng = (sub["ha_h"] - sub["ha_l"]).replace(0, np.nan)
    doji = (body <= doji_ratio * rng).fillna(True)

    colors = (sub["ha_c"] > sub["ha_o"]).astype(int)
    alternating = colors.nunique() > 1

    return doji.sum() >= 2 or alternating


def ha_strong_direction(ha: pd.DataFrame):
    sub = ha.tail(2)
    if len(sub) < 2:
        return None

    def strength(row):
        body = abs(row["ha_c"] - row["ha_o"])
        rng = row["ha_h"] - row["ha_l"]
        if rng == 0:
            return None

        upper = row["ha_h"] - max(row["ha_o"], row["ha_c"])
        lower = min(row["ha_o"], row["ha_c"]) - row["ha_l"]

        if row["ha_c"] > row["ha_o"] and lower <= 1e-9 and body / rng >= 0.45:
            return "CALL"
        if row["ha_c"] < row["ha_o"] and upper <= 1e-9 and body / rng >= 0.45:
            return "PUT"
        return None

    s1 = strength(sub.iloc[0])
    s2 = strength(sub.iloc[1])
    return s2 if s1 == s2 else None


def fractals(df: pd.DataFrame, period: int = 10):
    """
    Fractal tipo Bill Williams adaptado.
    Interpretamos 'period' como ancho total de ventana.
    half = period//2 (mínimo 2).
    Devuelve (fractal_high, fractal_low).
    """
    half = max(2, period // 2)

    highs = df["h"].values
    lows = df["l"].values

    fhigh = np.full(len(df), np.nan)
    flow = np.full(len(df), np.nan)

    for i in range(half, len(df) - half):
        window_h = highs[i - half : i + half + 1]
        window_l = lows[i - half : i + half + 1]

        if highs[i] == np.max(window_h):
            fhigh[i] = highs[i]
        if lows[i] == np.min(window_l):
            flow[i] = lows[i]

    return pd.Series(fhigh, index=df.index), pd.Series(flow, index=df.index)


def parabolic_sar(df: pd.DataFrame, step: float = 0.02, max_step: float = 0.2) -> pd.Series:
    """
    PSAR clásico (aprox estable). Devuelve la serie PSAR.
    """
    high = df["h"].values
    low = df["l"].values

    psar = np.zeros(len(df))
    bull = True
    af = step
    ep = high[0]
    psar[0] = low[0]

    for i in range(1, len(df)):
        prev_psar = psar[i - 1]

        if bull:
            psar[i] = prev_psar + af * (ep - prev_psar)
            psar[i] = min(psar[i], low[i - 1], low[i - 2] if i >= 2 else low[i - 1])

            if low[i] < psar[i]:
                bull = False
                psar[i] = ep
                af = step
                ep = low[i]
            else:
                if high[i] > ep:
                    ep = high[i]
                    af = min(af + step, max_step)

        else:
            psar[i] = prev_psar + af * (ep - prev_psar)
            psar[i] = max(psar[i], high[i - 1], high[i - 2] if i >= 2 else high[i - 1])

            if high[i] > psar[i]:
                bull = True
                psar[i] = ep
                af = step
                ep = high[i]
            else:
                if low[i] < ep:
                    ep = low[i]
                    af = min(af + step, max_step)

    return pd.Series(psar, index=df.index)
