"""
Simula varias horas de un dia, las agrupa en bloques de 8 h (00-08, 08-16, 16-24)
y envia una fila por bloque a la API.

Uso (desde la raiz del repo, igual que run.py):
    python3 sumo_simulation/run_day.py --escenario C --day 2026-11-03
    python3 sumo_simulation/run_day.py --hours 8,13,17,22 --seed 2

URL de la API: variable de entorno TRAFFIC_API_URL o --url (sin autenticacion).
Para depurar sin enviar nada: poner DEBUG_PRINT = True al inicio de block_stats.py.
"""
import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402
from run import run  # noqa: E402
from tools.build_demand import build  # noqa: E402
from scenarios import SCENARIOS  # noqa: E402
import block_stats  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--escenario", default="A", choices=list(SCENARIOS))
    ap.add_argument("--day", default=datetime.date.today().isoformat(), help="YYYY-MM-DD")
    ap.add_argument("--hours", default="8,13,17,22",
                    help="horas con demanda (el conteo de CIEMSA solo tiene 8, 13, 17 y 22)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--url", default=block_stats.API_URL)
    a = ap.parse_args()

    hours = [int(h) for h in a.hours.split(",")]
    stats = {}
    original_routes = config.ROUTES_FILE
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    try:
        for hour in hours:
            routes = os.path.join(config.OUTPUT_DIR, f"routes_h{hour:02d}.rou.xml")
            build(hour=hour, out=routes)          # demanda de esa hora
            config.ROUTES_FILE = routes           # run.sumo_cmd la lee en cada llamada
            print(f"[{a.day}] hora {hour:02d}:00 -> bloque {block_stats.block_of(hour)} ...")
            run(a.escenario, a.seed, stats=stats, day=a.day, hour=hour)
    finally:
        config.ROUTES_FILE = original_routes

    rows = [{**s.row(), "scenario": a.escenario} for _, s in sorted(stats.items())]
    if block_stats.send_rows(rows, url=a.url):
        if not block_stats.DEBUG_PRINT:
            print(f"Enviadas {len(rows)} filas a {a.url}")
    else:
        path = os.path.join(config.OUTPUT_DIR, "unsent_rows.json")
        with open(path, "w") as f:
            json.dump(rows, f, indent=2, ensure_ascii=False)
        print(f"No se pudo enviar; guardadas en {path}")


if __name__ == "__main__":
    main()
