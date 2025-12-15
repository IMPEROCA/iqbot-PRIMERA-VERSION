import os
import csv
from datetime import datetime, timezone, timedelta

LIMA = timezone(timedelta(hours=-5))


def notify_console(signal: dict):
    dt = datetime.fromtimestamp(signal["ts"], tz=LIMA).strftime("%Y-%m-%d %H:%M:%S")
    print("\n=== SIGNAL ===")
    print(f"{dt} (Lima) | {signal['asset']} | {signal['market']}")
    print(f"SEÑAL: {signal['signal']} | EXP: {signal['expiry_min']} min")
    print(
        f"ATR_ratio_5m: {signal['atr_ratio_5m']} | "
        f"nearEMA20: {signal['near_ema20_5m']} | "
        f"nearEMA100: {signal['near_ema100_5m']}"
    )
    print(
        f"SAR_5m: {signal['sar_5m']} | "
        f"Elite_5m K/D: {signal['elite_5m']['k']}/{signal['elite_5m']['d']}"
    )
    print(f"FractalBreak_5m: {signal['fractal_break_5m']}")
    print("WHY:", signal["why"])


def log_csv(signal: dict, path="logs/signals.csv"):
    os.makedirs(os.path.dirname(path), exist_ok=True)

    exists = os.path.exists(path)
    fields = [
        "ts",
        "asset",
        "market",
        "signal",
        "expiry_min",
        "atr_ratio_5m",
        "near_ema20_5m",
        "near_ema100_5m",
        "sar_5m",
        "elite_k_5m",
        "elite_d_5m",
        "fractal_break_5m",
        "why",
    ]

    row = {
        "ts": signal["ts"],
        "asset": signal["asset"],
        "market": signal["market"],
        "signal": signal["signal"],
        "expiry_min": signal["expiry_min"],
        "atr_ratio_5m": signal["atr_ratio_5m"],
        "near_ema20_5m": int(signal["near_ema20_5m"]),
        "near_ema100_5m": int(signal["near_ema100_5m"]),
        "sar_5m": signal["sar_5m"],
        "elite_k_5m": signal["elite_5m"]["k"],
        "elite_d_5m": signal["elite_5m"]["d"],
        "fractal_break_5m": int(signal["fractal_break_5m"]),
        "why": signal["why"],
    }

    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if not exists:
            w.writeheader()
        w.writerow(row)
