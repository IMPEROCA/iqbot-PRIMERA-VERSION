import time
import pandas as pd
from core.features import (
    ema,
    atr,
    sma,
    heikin_ashi,
    ha_consolidation,
    ha_strong_direction,
    fractals,
    parabolic_sar,
)
from core.indicators import elite_stoch_rsi, cross_ema3_sma6


def _last_true_within(series: pd.Series, lookback: int):
    sub = series.tail(lookback)
    idx = sub[sub].index
    return idx[-1] if len(idx) else None


def build_signal(m1: pd.DataFrame, m5: pd.DataFrame, m15: pd.DataFrame, asset: str, cfg: dict):
    now = int(time.time())

    # =======================
    # 1) BIAS 15m (tendencia)
    # =======================
    m15["ema20"] = ema(m15["c"], 20)
    m15["ema100"] = ema(m15["c"], 100)
    ema20_15 = float(m15["ema20"].iloc[-1])
    ema100_15 = float(m15["ema100"].iloc[-1])

    bias_call = ema20_15 > ema100_15
    bias_put = ema20_15 < ema100_15

    # filtro simple de compresión / lateralidad (puedes ajustar luego)
    compression = abs(ema20_15 - ema100_15) / max(1e-9, float(m15["c"].iloc[-1])) < 0.0004
    if compression:
        return None

    # =======================
    # 2) ATR 5m (fuerza + exp)
    # =======================
    atr_cfg = cfg["atr"]
    zones_cfg = cfg["zones"]
    antifail = cfg["antifail"]
    elite_cfg = cfg["elite"]

    m5["atr"] = atr(m5, atr_cfg["period"])
    m5["atr_ma"] = sma(m5["atr"], atr_cfg["ma_period"])

    ATR = m5["atr"].iloc[-1]
    ATR_ma = m5["atr_ma"].iloc[-1]
    if pd.isna(ATR) or pd.isna(ATR_ma) or float(ATR_ma) == 0:
        return None

    atr_ratio = float(ATR / ATR_ma)

    # filtro de mercado flojo
    if atr_ratio < float(atr_cfg["no_trade_below_ratio"]):
        return None

    # expiración sugerida por fuerza
    expiry = 5 if atr_ratio >= float(atr_cfg["expiry_5m_ratio"]) else 3

    # vela anómala (spike/news)
    last_range = float(m5["h"].iloc[-1] - m5["l"].iloc[-1])
    if last_range > float(antifail["spike_range_atr_mult"]) * float(ATR):
        return None

    # =======================
    # 3) EMAs 5m (S/R dinámico)
    # =======================
    m5["ema5"] = ema(m5["c"], 5)
    m5["ema20"] = ema(m5["c"], 20)
    m5["ema100"] = ema(m5["c"], 100)

    close5 = float(m5["c"].iloc[-1])
    ema20_5 = float(m5["ema20"].iloc[-1])
    ema100_5 = float(m5["ema100"].iloc[-1])

    near_ema20 = abs(close5 - ema20_5) <= float(zones_cfg["near_ema20_atr_mult"]) * float(ATR)
    near_ema100 = abs(close5 - ema100_5) <= float(zones_cfg["near_ema100_atr_mult"]) * float(ATR)

    # zona pesada: si está cerca de EMA100, preferimos 3m
    if near_ema100 and expiry == 5:
        expiry = 3

    # =======================
    # 4) SAR 5m + Fractal(10)
    # =======================
    psar = parabolic_sar(m5)
    sar_bull = close5 > float(psar.iloc[-1])
    sar_bear = close5 < float(psar.iloc[-1])

    fhigh, flow = fractals(m5, period=10)
    m5["fhigh"] = fhigh
    m5["flow"] = flow

    last_fhigh = m5["fhigh"].dropna().iloc[-1] if m5["fhigh"].notna().any() else None
    last_flow = m5["flow"].dropna().iloc[-1] if m5["flow"].notna().any() else None

    # ruptura por CIERRE (no solo mecha)
    fractal_break_call = (last_fhigh is not None) and (close5 > float(last_fhigh))
    fractal_break_put = (last_flow is not None) and (close5 < float(last_flow))

    # =======================
    # 5) Elite 5m (StochRSI)
    # =======================
    k_period_5m = int(elite_cfg["k_period_map"]["300"])
    K5, D5 = elite_stoch_rsi(
        m5["c"],
        rsi_period=int(elite_cfg["rsi_period"]),
        k_period=k_period_5m,
        smooth=int(elite_cfg["smooth_k"]),
        d_period=int(elite_cfg["d_period"]),
    )

    k5 = float(K5.iloc[-1])
    d5 = float(D5.iloc[-1])
    k5_prev = float(K5.iloc[-2]) if len(K5) >= 2 else k5

    oversold = float(elite_cfg["oversold"])
    overbought = float(elite_cfg["overbought"])

    # salida de 20/80 (tu punto fuerte)
    elite_up_from_20 = (k5_prev <= oversold) and (k5 > oversold) and (k5 > d5)
    elite_down_from_80 = (k5_prev >= overbought) and (k5 < overbought) and (k5 < d5)

    # continuidad (tendencia fuerte)
    elite_momo_call = (k5 > d5) and (k5 > k5_prev)
    elite_momo_put = (k5 < d5) and (k5 < k5_prev)

    # =======================
    # 6) Cruce EMA3/SMA6 en 5m
    # =======================
    buy5, sell5, _, _ = cross_ema3_sma6(m5["c"])

    lookback = int(antifail["signal_valid_bars"])
    cross_call = _last_true_within(buy5, lookback=lookback) is not None
    cross_put = _last_true_within(sell5, lookback=lookback) is not None

    # =======================
    # 7) Timing 1m con Heikin Ashi
    # =======================
    ha1 = heikin_ashi(m1)

    # anti-lateralidad HA
    if ha_consolidation(ha1, lookback=3, doji_ratio=0.10):
        return None

    ha_dir = ha_strong_direction(ha1)  # CALL/PUT/None
    if ha_dir is None:
        return None

    # =======================
    # 8) Confluencia FINAL
    # =======================
    call_ok = (
        bias_call
        and sar_bull
        and (elite_up_from_20 or elite_momo_call)
        and cross_call
        and (fractal_break_call or near_ema20)
        and (ha_dir == "CALL")
    )

    put_ok = (
        bias_put
        and sar_bear
        and (elite_down_from_80 or elite_momo_put)
        and cross_put
        and (fractal_break_put or near_ema20)
        and (ha_dir == "PUT")
    )

    if not (call_ok or put_ok):
        return None

    direction = "CALL" if call_ok else "PUT"
    market = cfg.get("market", "both")

    return {
        "ts": now,
        "asset": asset,
        "market": market,
        "signal": direction,
        "expiry_min": int(expiry),
        "atr_ratio_5m": round(atr_ratio, 3),
        "near_ema20_5m": bool(near_ema20),
        "near_ema100_5m": bool(near_ema100),
        "sar_5m": "bull" if sar_bull else "bear",
        "elite_5m": {"k": round(k5, 2), "d": round(d5, 2)},
        "fractal_break_5m": bool(fractal_break_call if direction == "CALL" else fractal_break_put),
        "why": "bias15 + fractal/sar + elite + cross(EMA3/SMA6) + HA + ATR",
    }
