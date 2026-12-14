"""
Acumulador de metricas por (dia, hora) y envio por HTTP a la API.

Cada hora simulada es una fila; el receptor decide como agruparlas.
Se guardan sumas corridas (no listas), asi la memoria es constante y los promedios
se calculan recien en row().

Configuracion por variables de entorno:
    TRAFFIC_API_URL  destino del POST (por defecto http://localhost:8081/save)
    SERVICE_API_KEY  si esta definida, se manda en el header X-API-Key
    DEBUG_PRINT      "1"/"true": imprime las filas y NO envia nada
"""
import json
import os
import time
from collections import defaultdict
from dataclasses import dataclass, field

API_URL = os.environ.get("TRAFFIC_API_URL", "http://localhost:8081/save")
API_KEY = os.environ.get("SERVICE_API_KEY")
API_KEY_HEADER = "X-API-Key"
DEBUG_PRINT = os.environ.get("DEBUG_PRINT", "").lower() in ("1", "true", "yes")

STAGE_IDS = ("S1", "S2", "S3", "S4")


@dataclass
class HourStats:
    day: str
    hour: int
    hours: int = 0            # simulaciones acumuladas en esta (dia, hora); >1 si se promedian semillas
    vehicles: int = 0         # vehiculos que cruzaron (flujo_hora de run.py)
    served: int = 0           # vehiculos con espera/demora medida (atendidos)
    wait_sum: float = 0.0     # waitingTime sumado
    delay_sum: float = 0.0    # timeLoss + departDelay sumado
    cycle_sum: float = 0.0
    cycle_n: int = 0
    green_sum: dict = field(default_factory=lambda: defaultdict(float))   # "S1".."S4"
    green_n: dict = field(default_factory=lambda: defaultdict(int))

    def row(self):
        avg = lambda s, n: round(s / n, 2) if n else None
        return {
            "day": self.day,
            "hour": self.hour,
            "vehicles_per_hour": round(self.vehicles / self.hours, 1) if self.hours else None,
            "avg_cycle_s": avg(self.cycle_sum, self.cycle_n),
            **{f"green_{s.lower()}_s": avg(self.green_sum[s], self.green_n[s]) for s in STAGE_IDS},
            "avg_wait_s": avg(self.wait_sum, self.served),
            "avg_delay_s": avg(self.delay_sum, self.served),
        }


def send_rows(rows, url=API_URL, retries=3, timeout=10):
    """POST una lista de dicts como JSON (un unico request). Devuelve True si salio bien.
    Si DEBUG_PRINT esta activo, imprime las filas y no envia nada."""
    if not rows:
        return True

    if DEBUG_PRINT:
        print(f"[send_rows] DEBUG_PRINT activo: no se envia nada (destino: {url})")
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return True

    import requests   # import perezoso: run.py / experiments.py no lo necesitan para correr

    headers = {API_KEY_HEADER: API_KEY} if API_KEY else {}
    for attempt in range(1, retries + 1):
        try:
            resp = requests.post(url, json=rows, headers=headers, timeout=timeout)
            resp.raise_for_status()                                 # lanza error en 4xx/5xx
            return True
        except requests.RequestException as err:
            print(f"[send_rows] intento {attempt}/{retries} fallo: {err}")
            status = getattr(getattr(err, "response", None), "status_code", None)
            if status is not None and 400 <= status < 500:
                break                    # error del cliente (400/401/403...): reintentar no sirve
            if attempt < retries:
                time.sleep(2 ** attempt)     # 2 s, despues 4 s
    return False
