"""
Genera routes.rou.xml a partir del conteo manual de CIEMSA (Conteo Feb2024).

Uso:
    python3 build_demand.py --hour 13

Lee el .xlsx con la libreria estandar (sin openpyxl) y crea un flujo por
maniobra y por bloque de 15 min, con el volumen observado expresado en veh/h.

Las 12 maniobras siguen la numeracion del plano "Maniobras Conteo Manual":
    1 O->N   2 O->E   3 O->S      (acceso oeste de la Ruta, E1)
    4 E->S   5 E->O   6 E->N      (acceso este de la Ruta, EW_start)
    7 N->E   8 N->S   9 N->O      (Camino de los Horneros norte, -E0)
   10 S->O  11 S->N  12 S->E      (Camino de los Horneros sur, SN_start)
"""
import argparse
import collections
import os
import re
import xml.etree.ElementTree as ET
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
XLSX = os.path.join(
    BASE_DIR, "Conteo Feb2024 - Ruta Interbalnearia y Camino de los Horneros.xlsx"
)
OUT = os.path.join(BASE_DIR, "routes.rou.xml")

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

# maniobra -> (nombre, edges de la red osm.net.xml)
MANIOBRAS = {
    1: ("O_a_N", "E1 E0"),
    2: ("O_a_E", "E1 WE_end"),
    3: ("O_a_S", "E1 NS_mid NS_end"),
    4: ("E_a_S", "EW_start NS_mid NS_end"),
    5: ("E_a_O", "EW_start EW_mid EW_end"),
    6: ("E_a_N", "EW_start E0"),
    7: ("N_a_E", "-E0 WE_end"),
    8: ("N_a_S", "-E0 NS_mid NS_end"),
    9: ("N_a_O", "-E0 EW_mid EW_end"),
    10: ("S_a_O", "SN_start SN_mid EW_mid EW_end"),
    11: ("S_a_N", "SN_start SN_mid E0"),
    12: ("S_a_E", "SN_start SN_mid WE_end"),
}

# Parametros de conduccion (modelo Krauss): defaults de SUMO. Con la geometria del cruce corregida
# el modelo atiende ~99% del conteo con estos valores; ajustarlos solo si se calibra contra
# mediciones de campo. Nota: tau debe ser >= step-length (1 s) o aparecen colisiones.
DRIVER = 'sigma="0.5" tau="1.0" minGap="2.5"'

# Columnas del Excel: H motos, I autos, J buses, K T1, L T2, M vol total
CLASES = {"H": "moto", "I": "auto", "J": "bus", "K": "camion_liviano", "L": "camion_pesado"}


def read_sheet(path):
    with zipfile.ZipFile(path) as z:
        ss = [
            "".join(t.text or "" for t in si.iter(NS + "t"))
            for si in ET.fromstring(z.read("xl/sharedStrings.xml"))
        ]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    rows = collections.defaultdict(dict)
    for c in sheet.iter(NS + "c"):
        v = c.find(NS + "v")
        if v is None:
            continue
        val = ss[int(v.text)] if c.get("t") == "s" else v.text
        col = re.match(r"[A-Z]+", c.get("r")).group()
        rows[int(c.get("r")[len(col):])][col] = val
    return rows


def load_counts(hour):
    """Returns {minuto: {maniobra: veh}} y la composicion de la hora."""
    counts = collections.defaultdict(dict)
    comp = collections.Counter()
    for r, d in read_sheet(XLSX).items():
        if r == 1 or "E" not in d or "F" not in d or "G" not in d:
            continue
        try:
            h, m, man = int(d["E"]), int(d["F"]), int(d["G"])
        except ValueError:
            continue
        if h != hour:
            continue
        counts[m][man] = int(float(d["M"]))
        for col, name in CLASES.items():
            comp[name] += int(float(d.get(col, 0)))
    return counts, comp


def build(hour):
    counts, comp = load_counts(hour)
    if not counts:
        raise SystemExit(f"No hay datos para la hora {hour}. Horas disponibles: 8, 13, 17, 22.")
    total = sum(comp.values())

    out = []
    out.append('<?xml version="1.0" encoding="UTF-8"?>')
    out.append(
        f"""<!--
  Demanda generada por build_demand.py desde el conteo manual de CIEMSA
  (Feb 2024, viernes 1/3/2024), franja {hour}:00-{hour + 1}:00.
  Cada flujo = una maniobra x un bloque de 15 min, en veh/h (volumen x 4).
  No incluye calle auxiliar / Lider Falco (sin datos de conteo).
  Composicion vehicular del conteo; largos/aceleraciones de camiones y buses son supuestos.
-->"""
    )
    out.append(
        '<routes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/routes_file.xsd">'
    )
    out.append(f'    <vType id="moto"           vClass="motorcycle" length="2.2"  width="0.8" accel="3.5" decel="4.5" {DRIVER} maxSpeed="22.2"/>')
    out.append(f'    <vType id="auto"           vClass="passenger"  length="4.8"  accel="2.6" decel="4.5" {DRIVER} maxSpeed="20.83"/>')
    out.append(f'    <vType id="bus"            vClass="bus"        length="12.0" accel="1.2" decel="4.0" {DRIVER} maxSpeed="19.4"/>')
    out.append(f'    <vType id="camion_liviano" vClass="truck"      length="7.5"  accel="1.5" decel="4.0" {DRIVER} maxSpeed="19.4"/>')
    out.append(f'    <vType id="camion_pesado"  vClass="truck"      length="12.0" accel="1.0" decel="4.0" {DRIVER} maxSpeed="19.4"/>')
    out.append("")
    # Mezcla vehicular observada: la distribucion referencia los vType definidos arriba
    out.append(
        '    <vTypeDistribution id="mix" vTypes="'
        + " ".join(CLASES.values())
        + '" probabilities="'
        + " ".join(f"{comp[n] / total:.4f}" for n in CLASES.values())
        + '"/>'
    )
    out.append("")

    for man, (name, edges) in MANIOBRAS.items():
        out.append(f'    <route id="m{man:02d}_{name}" edges="{edges}"/>')
    out.append("")

    for i, minute in enumerate(sorted(counts)):
        begin, end = i * 900, (i + 1) * 900
        out.append(f"    <!-- {hour}:{minute:02d} -->")
        for man, (name, _) in MANIOBRAS.items():
            vph = counts[minute].get(man, 0) * 4
            if vph <= 0:
                continue
            out.append(
                f'    <flow id="f{man:02d}_{name}_{minute:02d}" route="m{man:02d}_{name}" '
                f'type="mix" begin="{begin}" end="{end}" vehsPerHour="{vph}" '
                f'departLane="best" departSpeed="max"/>'
            )
    out.append("</routes>")

    with open(OUT, "w") as f:
        f.write("\n".join(out) + "\n")

    per_man = collections.Counter()
    for minute in counts:
        for man, v in counts[minute].items():
            per_man[man] += v
    print(f"{OUT} generado para {hour}:00-{hour + 1}:00")
    print("veh/h por maniobra:", {m: per_man[m] for m in sorted(per_man)})
    print("total veh/h:", sum(per_man.values()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--hour", type=int, default=13, help="hora del conteo (8, 13, 17 o 22)")
    build(ap.parse_args().hour)
