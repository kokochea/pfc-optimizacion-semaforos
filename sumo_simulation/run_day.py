"""
Simula las horas con aforo de CIEMSA (8, 13, 17 y 22), una simulacion por hora,
y envia una fila por hora a la API en un unico POST.

Uso (desde la raiz del repo, igual que run.py):
    python3 sumo_simulation/run_day.py --escenario B_mamdani --day 2026-11-03
    python3 sumo_simulation/run_day.py --escenario A --incidente carril_E --seed 2
    python3 sumo_simulation/run_day.py --hours 13,17        # solo para pruebas por consola

Variables de entorno:
    TRAFFIC_API_URL  destino del POST (por defecto http://localhost:8081/save); tambien --url
    SERVICE_API_KEY  si esta definida, se envia en el header X-API-Key
    DEBUG_PRINT=1    imprime las filas en consola y no envia nada
"""
import argparse
import datetime
import json
import os
import sys

sys.stdout.reconfigure(line_buffering=True)   # con stdout a un archivo, que el log se vea en vivo
print(f"[run_day] script iniciado (python {sys.version.split()[0]}, {sys.executable})")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402
from core_logic.demand import AVAILABLE_HOURS  # noqa: E402
from incidents import INCIDENTS  # noqa: E402
from run import run  # noqa: E402
from tools.build_demand import build  # noqa: E402
from scenarios import SCENARIOS  # noqa: E402
import block_stats  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--escenario", default="A", choices=list(SCENARIOS))
    ap.add_argument("--day", default=datetime.date.today().isoformat(), help="YYYY-MM-DD")
    ap.add_argument("--hours", default=",".join(str(h) for h in AVAILABLE_HOURS),
                    help="horas a simular, separadas por coma (por defecto las del aforo de CIEMSA)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--incidente", default=None, choices=list(INCIDENTS), help="agregar un incidente")
    ap.add_argument("--url", default=block_stats.API_URL)
    a = ap.parse_args()

    print(f"[run_day] args: escenario={a.escenario} day={a.day} seed={a.seed} "
          f"incidente={a.incidente} hours={a.hours}")
    print(f"[run_day] cwd={os.getcwd()} | url={a.url} | "
          f"SERVICE_API_KEY definida: {'SERVICE_API_KEY' in os.environ} | DEBUG_PRINT={block_stats.DEBUG_PRINT}")

    hours = [int(h) for h in a.hours.split(",")]
    stats = {}
    skipped = []
    original_routes = config.ROUTES_FILE
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    try:
        for hour in hours:
            routes = os.path.join(config.OUTPUT_DIR, f"routes_h{hour:02d}.rou.xml")
            try:
                build(hour=hour, out=routes)          # demanda de esa hora
            except SystemExit as err:                 # load_count usa SystemExit si no hay datos
                print(f"[{a.day}] hora {hour:02d}:00 omitida: {err}")
                skipped.append(hour)
                continue
            config.ROUTES_FILE = routes               # run.sumo_cmd la lee en cada llamada
            print(f"[{a.day}] hora {hour:02d}:00 ...")
            run(a.escenario, a.seed, stats=stats, day=a.day, hour=hour, incident=a.incidente)
    finally:
        config.ROUTES_FILE = original_routes

    if not stats:
        sys.exit("Ninguna hora tuvo datos; no se envia nada.")
    if skipped:
        print(f"Horas omitidas por falta de datos: {skipped}")

    rows = [{**s.row(), "scenario": a.escenario, "incident": a.incidente} for _, s in sorted(stats.items())]
    if block_stats.send_rows(rows, url=a.url):
        if not block_stats.DEBUG_PRINT:
            print(f"Enviadas {len(rows)} filas a {a.url}")
    else:
        path = os.path.join(config.OUTPUT_DIR, "unsent_rows.json")
        with open(path, "w") as f:
            json.dump(rows, f, indent=2, ensure_ascii=False)
        print(f"No se pudo enviar; guardadas en {path}")
        sys.exit(1)


if __name__ == "__main__":
    main()