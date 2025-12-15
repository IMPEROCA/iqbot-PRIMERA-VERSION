from core.iq import IQData
from core.signals import build_signal


class SignalEngine:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.asset = cfg["asset"]

        self.data = IQData(
            cfg["iq_email"],
            cfg["iq_password"],
            cfg.get("account_type", "PRACTICE"),
        )

    def connect(self):
        self.data.connect()

    def tick(self):
        m1 = self.data.candles(self.asset, 60, 500)
        m5 = self.data.candles(self.asset, 300, 500)
        m15 = self.data.candles(self.asset, 900, 500)

        signal = build_signal(
            m1=m1,
            m5=m5,
            m15=m15,
            asset=self.asset,
            cfg=self.cfg,
        )
        return signal
