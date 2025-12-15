import time
import yaml
from datetime import datetime
from core.engine import SignalEngine
from core.notify import notify_console, log_csv


def main():
    cfg = yaml.safe_load(
        open("config/settings.yaml", "r", encoding="utf-8")
    )

    engine = SignalEngine(cfg)
    engine.connect()

    print("=== IQ OPTION SIGNALS BOT ===")
    print("Activo:", cfg.get("asset"))
    print("Modo:", cfg.get("mode"), "| Mercado:", cfg.get("market"))

    poll = int(cfg.get("poll_seconds", 10))

    # ---- HEARTBEAT ----
    last_heartbeat = 0
    heartbeat_seconds = 60  # imprime ALIVE cada 60 segundos

    while True:
        try:
            signal = engine.tick()

            # ---- ALIVE ----
            now = time.time()
            if now - last_heartbeat >= heartbeat_seconds:
                print(
                    f"[ALIVE] {datetime.now().strftime('%H:%M:%S')} "
                    f"Analizando {cfg.get('asset')}..."
                )
                last_heartbeat = now

            if signal:
                notify_console(signal)
                log_csv(signal, path="logs/signals.csv")

            time.sleep(poll)

        except KeyboardInterrupt:
            print("Bot detenido por el usuario.")
            break

        except Exception as e:
            print("ERROR:", e)
            time.sleep(5)


if __name__ == "__main__":
    main()
