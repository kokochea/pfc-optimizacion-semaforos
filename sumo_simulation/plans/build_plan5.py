"""
Genera plans/plan5_ciemsa.add.xml para la red indicada.

Uso:
    python3 plans/build_plan5.py [--net osm.net.xml] [--out plans/plan5_ciemsa.add.xml]

Los grupos semaforicos se asignan por movimiento (edge origen -> edge destino),
no por linkIndex, asi el plan sigue siendo valido si se regeneran conexiones.

Fuente: Detalle de Funcionamiento Ruta IB / Cno. Horneros (CSIT-MTOP, Julio 2025)
  Tabla 1-2 amarillos (A+/A- 4 s, resto 3 s) y rojo 1 s
  Tabla 1-5 grupos por fase
  Tabla 1-7 ciclo Plan 5 = 150 s
  Tabla 1-8 verde minimo/maximo Plan 5
"""
import argparse
import os
import xml.etree.ElementTree as ET

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TL_ID = "RIB_Horneros"

# grupo -> movimientos (from, to) de la red
GROUPS = {
    "G1": [("E1", "WE_end"), ("E1", "NS_mid")],              # A+   O->E, O->S
    "G2": [("EW_start", "EW_mid"), ("EW_start", "E0")],      # A-   E->O, E->N
    "G3": [("E1", "E0")],                                    # A+G  O->N
    "G4": [("EW_start", "NS_mid")],                          # A-G  E->S
    "G5": [("-E0", "NS_mid"), ("-E0", "WE_end")],            # N-S  N->S, N->E
    "G6": [("SN_mid", "E0"), ("SN_mid", "EW_mid")],          # S-N  S->N, S->O
    "G7": [("-E0", "EW_mid")],                               # N-S G  N->O
    "G8": [("SN_mid", "WE_end")],                            # S-N G  S->E
}

# (nombre, duracion, min, max, verdes, amarillos)
PHASES = [
    ("S1 Recto Ruta A+/A- (Vm20 VM50)", 50, 20, 50, ["G1", "G2"], []),
    ("S1 amarillo 4s A+/A-", 4, 4, 4, [], ["G1", "G2"]),
    ("S1 rojo 1s", 1, 1, 1, [], []),
    ("S2 Giros Ruta A+G/A-G + N-S G/S-N G (Vm8-9 VM21)", 21, 9, 21, ["G3", "G4", "G7", "G8"], []),
    ("S2 amarillo 3s A+G/A-G/S-N G", 3, 3, 3, ["G7"], ["G3", "G4", "G8"]),
    ("S2 rojo 1s (N-S G sigue)", 1, 1, 1, ["G7"], []),
    ("S3 N-S Horneros + N-S G (Vm10 VM21, pasivo hasta fin de etapa=30)", 30, 10, 30, ["G5", "G7"], []),
    ("S3 amarillo 3s N-S", 3, 3, 3, [], ["G5", "G7"]),
    ("S3 rojo 2s (PO amarillo 4 + 1)", 2, 2, 2, [], []),
    ("S4 S-N Horneros + S-N G (Vm9 VM15, pasivo hasta fin de etapa=30)", 30, 9, 30, ["G6", "G8"], []),
    ("S4 amarillo 3s S-N", 3, 3, 3, [], ["G6", "G8"]),
    ("S4 rojo 2s (PE amarillo 4 + 1)", 2, 2, 2, [], []),
]

HEADER = """<!--
  Plan semaforico 5 de CIEMSA - Ruta 200 / Horneros (Detalle de Funcionamiento, Julio 2025).
  Vigente lunes a viernes de 07:00 a 16:30 y sabado/domingo 07:30-21:00.
  Generado por plans/build_plan5.py a partir de {net}.

  Grupos -> movimientos:  G1 A+ (O->E, O->S)  G2 A- (E->O, E->N)  G3 A+G (O->N)  G4 A-G (E->S)
                          G5 N-S (N->E, N->S) G6 S-N (S->O, S->N) G7 N-S G (N->O) G8 S-N G (S->E)
  NO MODELADO: peatonales G9-G12 (la red no tiene cruces peatonales) ni offset de coordinacion (60 s).
  Para compensar los peatones, S3 y S4 mantienen 30 s de verde pasivo (= verde de PO/PE) y 2 s de rojo.
-->"""


def link_groups(net_file):
    """Returns (n_links, {group: [linkIndex]}) from the tl-controlled connections."""
    by_move = {}
    n_links = 0
    for c in ET.parse(net_file).getroot().iter("connection"):
        if c.get("tl") != TL_ID:
            continue
        idx = int(c.get("linkIndex"))
        n_links = max(n_links, idx + 1)
        by_move.setdefault((c.get("from"), c.get("to")), []).append(idx)

    groups = {}
    assigned = set()
    for g, moves in GROUPS.items():
        groups[g] = sorted(i for m in moves for i in by_move.get(m, []))
        if not groups[g]:
            raise SystemExit(f"{g}: ningun link para {moves} en {net_file}")
        assigned.update(groups[g])
    missing = sorted(set(range(n_links)) - assigned)
    if missing:
        raise SystemExit(f"links sin grupo asignado: {missing}")
    return n_links, groups


def state(n_links, groups, green, yellow):
    s = ["r"] * n_links
    for g in green:
        for i in groups[g]:
            s[i] = "G"
    for g in yellow:
        for i in groups[g]:
            s[i] = "y"
    return "".join(s)


def build(net_file, out_file):
    n_links, groups = link_groups(net_file)
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', HEADER.format(net=os.path.basename(net_file)), "<additional>"]
    lines.append(f'    <tlLogic id="{TL_ID}" type="actuated" programID="plan5" offset="0">')
    lines.append('        <param key="max-gap" value="4.0"/>')
    lines.append('        <param key="detector-gap" value="2.0"/>')
    for name, dur, mn, mx, green, yellow in PHASES:
        st = state(n_links, groups, green, yellow)
        if mn == mx == dur:
            lines.append(f'        <phase duration="{dur}" state="{st}" name="{name}"/>')
        else:
            lines.append(
                f'        <phase duration="{dur}" state="{st}" minDur="{mn}" maxDur="{mx}" name="{name}"/>'
            )
    lines.append("    </tlLogic>")
    lines.append('    <WAUT id="plan5_aut" refTime="0" startProg="plan5"/>')
    lines.append(f'    <wautJunction wautID="plan5_aut" junctionID="{TL_ID}"/>')
    lines.append("</additional>")
    with open(out_file, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"{out_file}: {n_links} links, ciclo {sum(p[1] for p in PHASES)} s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--net", default=os.path.join(BASE_DIR, "osm.net.xml"))
    ap.add_argument("--out", default=os.path.join(BASE_DIR, "plans", "plan5_ciemsa.add.xml"))
    a = ap.parse_args()
    build(a.net, a.out)
