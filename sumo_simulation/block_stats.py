"""
Acumulador de metricas por (dia, bloque de 8 h) y envio por HTTP a la API.

Bloques: 0 = 00-08, 1 = 08-16, 2 = 16-24.
Se guardan sumas corridas (no listas), asi la memoria es constante y los promedios
se calculan recien en row().
"""
import json
import os
import time
from collections import defaultdict
from dataclasses import dataclass, field

API_URL = "http://localhost:8081/mamon" # TODO: Placeholder url para deshardcodiar

# True  -> send_rows() imprime las filas en consola y NO hace ningun request (para depurar)
# False -> send_rows() las envia por HTTP a API_URL
DEBUG_PRINT = True

STAGE_IDS = ("S1", "S2", "S3", "S4")


def block_of(hour):
    """Hora del dia (0-23) -> bloque 0, 1 o 2."""
    return int(hour) // 8


@dataclass
class BlockStats:
    day: str
    block: int
    hours: int = 0            # horas simuladas acumuladas en este bloque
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
            "block": self.block,
            "vehicles_per_hour": round(self.vehicles / self.hours, 1) if self.hours else None,
            "avg_cycle_s": avg(self.cycle_sum, self.cycle_n),
            **{f"green_{s.lower()}_s": avg(self.green_sum[s], self.green_n[s]) for s in STAGE_IDS},
            "avg_wait_s": avg(self.wait_sum, self.served),
            "avg_delay_s": avg(self.delay_sum, self.served),
        }


def send_rows(rows, url=API_URL, retries=3, timeout=10):
    """POST una lista de dicts como JSON (sin autenticacion). Devuelve True si salio bien.
    Si DEBUG_PRINT es True, imprime las filas y no envia nada."""
    if not rows:
        return True

    if DEBUG_PRINT:
        print(f"[send_rows] DEBUG_PRINT activo: no se envia nada (destino: {url})")
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return True

    import requests   # import perezoso: run.py / experiments.py no lo necesitan para correr

    for attempt in range(1, retries + 1):
        try:
            resp = requests.post(url, json=rows, timeout=timeout)   # json= pone Content-Type
            resp.raise_for_status()                                 # lanza error en 4xx/5xx
            return True
        except requests.RequestException as err:
            print(f"[send_rows] intento {attempt}/{retries} fallo: {err}")
            if attempt < retries:
                time.sleep(2 ** attempt)     # 2 s, despues 4 s
    return False
