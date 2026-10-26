"""
Rutas y parametros comunes de la simulacion SUMO (un solo lugar).
"""
import os
import sys

SUMO_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(SUMO_DIR)
if REPO_DIR not in sys.path:          # permite "import core_logic" corriendo scripts sueltos
    sys.path.insert(0, REPO_DIR)

NET_FILE = os.path.join(SUMO_DIR, "network", "osm.net.xml")
GUI_SETTINGS = os.path.join(SUMO_DIR, "network", "decal", "settings.xml")
ROUTES_FILE = os.path.join(SUMO_DIR, "demand", "routes.rou.xml")
PLANS_DIR = os.path.join(SUMO_DIR, "plans")
OUTPUT_DIR = os.path.join(SUMO_DIR, "output")

# Ventanas de tiempo (s). La demanda del primer bloque de 15 min se repite durante el
# calentamiento para que la red arranque cargada; las metricas solo cuentan la hora medida.
WARMUP = 900
MEASURE = 3600
MEASURE_START = WARMUP
MEASURE_END = WARMUP + MEASURE
MAX_END = MEASURE_END + 2700      # tope para vaciar la red (si no se vacia, hay sobresaturacion)
STEP_LENGTH = 1.0

