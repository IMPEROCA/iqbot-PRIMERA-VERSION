import time
import pandas as pd
from iqoptionapi.stable_api import IQ_Option


class IQData:
    def __init__(self, email: str, password: str, account_type: str = "PRACTICE"):
        self.email = email
        self.password = password
        self.account_type = account_type
        self.iq = None

    def connect(self):
        self.iq = IQ_Option(self.email, self.password)
        ok, reason = self.iq.connect()
        if not ok:
            raise RuntimeError(f"Login failed: {reason}")

        # Seleccionar cuenta: PRACTICE | TOURNAMENT | REAL
        self.iq.change_balance(self.account_type)
        print("Cuenta activa:", self.iq.get_balance_mode())

        return True

    def candles(self, asset: str, tf_sec: int, count: int = 400) -> pd.DataFrame:
        end = time.time()
        raw = self.iq.get_candles(asset, tf_sec, count, end)

        df = pd.DataFrame(raw)
        df = df.rename(
            columns={
                "open": "o",
                "close": "c",
                "min": "l",
                "max": "h",
                "from": "t",
            }
        )

        df = df.sort_values("t").reset_index(drop=True)
        return df[["t", "o", "h", "l", "c", "volume"]]
