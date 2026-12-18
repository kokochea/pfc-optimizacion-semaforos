"""
Lectura del aforo manual de CIEMSA (Conteo Feb2024) y estadisticos de demanda.

Lee el .xlsx con la libreria estandar (sin openpyxl). Columnas de la planilla:
  E hora, F minuto (bloque de 15 min), G maniobra,
  H motos, I autos, J buses, K T1 (camion liviano), L T2 (camion pesado), M volumen total.
  "Livianos" (N) = motos + autos;  "Pesados" (O) = buses + T1 + T2  (verificado en la planilla).
"""
import collections
import os
import re
import xml.etree.ElementTree as ET
import zipfile

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_XLSX = os.path.join(
    REPO_DIR, "data", "ciemsa", "Conteo Feb2024 - Ruta Interbalnearia y Camino de los Horneros.xlsx"
)
AVAILABLE_HOURS = (8, 13, 17, 22)

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
CLASS_COLUMNS = {"H": "moto", "I": "auto", "J": "bus", "K": "camion_liviano", "L": "camion_pesado"}
CLASSES = tuple(CLASS_COLUMNS.values())
HEAVY = ("bus", "camion_liviano", "camion_pesado")


def _read_sheet(path):
    with zipfile.ZipFile(path) as z:
        shared = [
            "".join(t.text or "" for t in si.iter(_NS + "t"))
            for si in ET.fromstring(z.read("xl/sharedStrings.xml"))
        ]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    rows = collections.defaultdict(dict)
    for c in sheet.iter(_NS + "c"):
        v = c.find(_NS + "v")
        if v is None:
            continue
        val = shared[int(v.text)] if c.get("t") == "s" else v.text
        col = re.match(r"[A-Z]+", c.get("r")).group()
        rows[int(c.get("r")[len(col):])][col] = val
    return rows


class Count:
    """
    Aforo de una hora: blocks[minuto][maniobra][clase] = vehiculos en ese bloque de 15 min.
    """

    def __init__(self, hour, blocks, source):
        self.hour = hour
        self.blocks = blocks
        self.source = source

    @property
    def minutes(self):
        return sorted(self.blocks)

    def block_total(self, minute, maneuver=None):
        b = self.blocks[minute]
        mans = [maneuver] if maneuver else b.keys()
        return sum(sum(b.get(m, {}).values()) for m in mans)

    def hourly(self, maneuver):
        """Volumen de la hora (veh/h) de una maniobra."""
        return sum(self.block_total(mi, maneuver) for mi in self.minutes)

    def hourly_all(self):
        return {m: self.hourly(m) for m in range(1, 13)}

    def by_class(self, maneuver):
        """Vehiculos por clase en la hora para una maniobra."""
        c = collections.Counter()
        for mi in self.minutes:
            c.update(self.blocks[mi].get(maneuver, {}))
        return {k: c.get(k, 0) for k in CLASSES}

    def heavy_share(self, maneuver):
        c = self.by_class(maneuver)
        tot = sum(c.values())
        return sum(c[k] for k in HEAVY) / tot if tot else 0.0

    def phf(self, maneuvers=None):
        """
        Factor de hora pico = V_hora / (4 x V_15min_max). Por defecto, de toda la interseccion
        (practica HCM). Con `maneuvers` se calcula para ese subconjunto.
        """
        mans = maneuvers or range(1, 13)
        per_block = [sum(self.block_total(mi, m) for m in mans) for mi in self.minutes]
        return sum(per_block) / (4 * max(per_block)) if max(per_block) else 1.0

    def total(self):
        return sum(self.hourly_all().values())


def load_count(hour=13, xlsx=DEFAULT_XLSX):
    if not os.path.exists(xlsx):
        raise SystemExit(
            f"No se encuentra el aforo de CIEMSA:\n  {xlsx}\n"
            "Es dato del sponsor y no se versiona: copiarlo en data/ciemsa/ (ver data/ciemsa/README.md)."
        )
    blocks = collections.defaultdict(lambda: collections.defaultdict(dict))
    for r, d in _read_sheet(xlsx).items():
        if r == 1 or not all(k in d for k in "EFG"):
            continue
        try:
            h, mi, man = int(float(d["E"])), int(float(d["F"])), int(float(d["G"]))
        except ValueError:
            continue
        if h != hour:
            continue
        blocks[mi][man] = {name: int(float(d.get(col, 0))) for col, name in CLASS_COLUMNS.items()}
    if not blocks:
        raise SystemExit(f"No hay datos para la hora {hour}. Horas disponibles: {AVAILABLE_HOURS}.")
    return Count(hour, blocks, os.path.basename(xlsx))

