"""
Genera demand/routes.rou.xml a partir del aforo manual de CIEMSA (Conteo Feb2024).

Uso (desde la raiz del repo):
    python3 sumo_simulation/tools/build_demand.py               # 13 h, llegadas Poisson + calentamiento
    python3 sumo_simulation/tools/build_demand.py --uniforme    # llegadas equiespaciadas (version anterior)

- Un flujo por maniobra y por bloque de 15 min, con el volumen observado en veh/h (volumen x 4).
- Llegadas aleatorias (Poisson): el tiempo entre vehiculos es exponencial, con la media observada.
  La semilla de SUMO (--seed) decide la secuencia concreta.
- Calentamiento: los primeros WARMUP s repiten el primer bloque (13:00) para cargar la red;
  la hora medida va de WARMUP a WARMUP + 3600.
- Composicion vehicular POR MANIOBRA (la maniobra 2 tiene 24 % de pesados y la 6 solo 2 %).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402
from core_logic.demand import CLASSES, load_count  # noqa: E402
from core_logic.intersection import MANEUVERS  # noqa: E402

# Parametros de conduccion (modelo Krauss): defaults de SUMO. tau debe ser >= step-length (1 s).
DRIVER = 'sigma="0.5" tau="1.0" minGap="2.5"'
VTYPES = {
    "moto": f'vClass="motorcycle" length="2.2" width="0.8" accel="3.5" decel="4.5" {DRIVER} maxSpeed="22.2"',
    "auto": f'vClass="passenger" length="4.8" accel="2.6" decel="4.5" {DRIVER} maxSpeed="20.83"',
    "bus": f'vClass="bus" length="12.0" accel="1.2" decel="4.0" {DRIVER} maxSpeed="19.4"',
    "camion_liviano": f'vClass="truck" length="7.5" accel="1.5" decel="4.0" {DRIVER} maxSpeed="19.4"',
    "camion_pesado": f'vClass="truck" length="12.0" accel="1.0" decel="4.0" {DRIVER} maxSpeed="19.4"',
}


def vtype_lines():
    return [f'    <vType id="{k}" {v}/>' for k, v in VTYPES.items()]


def build(hour=13, poisson=True, warmup=config.WARMUP, out=config.ROUTES_FILE):
    count = load_count(hour)
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', f"""<!--
  Generado por sumo_simulation/tools/build_demand.py desde el aforo manual de CIEMSA
  ({count.source}, viernes 1/3/2024), franja {hour}:00-{hour + 1}:00.
  Llegadas: {"Poisson (period=exp)" if poisson else "equiespaciadas"}. Calentamiento: {warmup} s
  (repite el bloque {hour}:00). Hora medida: {warmup}-{warmup + 3600} s.
  No incluye calle auxiliar / Liber Falco (sin conteo). Largos/aceleraciones de pesados: supuestos.
  NO EDITAR A MANO.
-->""", '<routes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/routes_file.xsd">']
    lines += vtype_lines() + [""]

    for num in MANEUVERS:
        c = count.by_class(num)
        tot = sum(c.values()) or 1
        probs = " ".join(f"{c[k] / tot:.4f}" for k in CLASSES)
        lines.append(f'    <vTypeDistribution id="mix_m{num:02d}" vTypes="{" ".join(CLASSES)}" probabilities="{probs}"/>')
    lines.append("")
    for m in MANEUVERS.values():
        lines.append(f'    <route id="{m.route_id}" edges="{" ".join(m.edges)}"/>')

    blocks = []
    if warmup > 0:
        blocks.append(("w", count.minutes[0], 0, warmup))
    for i, mi in enumerate(count.minutes):
        blocks.append((f"{mi:02d}", mi, warmup + i * 900, warmup + (i + 1) * 900))

    for tag, mi, begin, end in blocks:
        lines.append("")
        note = f"calentamiento (repite {hour}:{mi:02d})" if tag == "w" else f"{hour}:{mi:02d}"
        lines.append(f"    <!-- {note} -->")
        for num, m in MANEUVERS.items():
            vph = count.block_total(mi, num) * 4
            if vph <= 0:
                continue
            arrival = f'period="exp({vph / 3600:.6f})"' if poisson else f'vehsPerHour="{vph}"'
            lines.append(
                f'    <flow id="f{num:02d}_{m.name}_{tag}" route="{m.route_id}" type="mix_m{num:02d}" '
                f'begin="{begin}" end="{end}" {arrival} departLane="best" departSpeed="max"/>'
            )
    lines.append("</routes>")
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")

    print(f"{os.path.relpath(out)} generado para {hour}:00-{hour + 1}:00 "
          f"({'Poisson' if poisson else 'uniforme'}, calentamiento {warmup} s)")
    print("veh/h por maniobra:", count.hourly_all(), "| total:", count.total(),
          f"| PHF interseccion: {count.phf():.3f}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hour", type=int, default=13, help="hora del conteo (8, 13, 17 o 22)")
    ap.add_argument("--uniforme", action="store_true", help="llegadas equiespaciadas en vez de Poisson")
    ap.add_argument("--warmup", type=int, default=config.WARMUP, help="segundos de calentamiento")
    a = ap.parse_args()
    build(a.hour, poisson=not a.uniforme, warmup=a.warmup)
