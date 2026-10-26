"""
Genera planes semaforicos (archivos .add.xml de SUMO) para el cruce RIB_Horneros.

Uso (desde la raiz del repo):
    python3 sumo_simulation/tools/build_plan.py        # regenera los planes del Plan 5 en plans/

Los grupos semaforicos se asignan por movimiento (edge origen -> edge destino) segun
core_logic/intersection.py, no por linkIndex: el plan sigue siendo valido si se regeneran
conexiones en netedit. La secuencia de etapas, amarillos y rojos sale de la misma definicion.
"""
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402
from core_logic.intersection import (  # noqa: E402
    GROUPS, PLAN5_GREENS, TL_ID, cycle_length, group_movements, plan_phases,
)

GROUP_DOC = (
    "  Grupos -> maniobras:  G1 A+ (O->E, O->S)  G2 A- (E->O, E->N)  G3 A+G (O->N)  G4 A-G (E->S)\n"
    "                        G5 N-S (N->E, N->S) G6 S-N (S->O, S->N) G7 N-S G (N->O) G8 S-N G (S->E)\n"
    "  NO MODELADO: peatonales G9-G12 (la red no tiene cruces peatonales) ni offset de coordinacion."
)


def link_groups(net_file=config.NET_FILE):
    """Devuelve (n_links, {grupo: [linkIndex]}) a partir de las conexiones semaforizadas."""
    by_move = {}
    n_links = 0
    for c in ET.parse(net_file).getroot().iter("connection"):
        if c.get("tl") != TL_ID:
            continue
        idx = int(c.get("linkIndex"))
        n_links = max(n_links, idx + 1)
        by_move.setdefault((c.get("from"), c.get("to")), []).append(idx)
    groups, assigned = {}, set()
    for g in GROUPS:
        groups[g] = sorted(i for mv in group_movements(g) for i in by_move.get(mv, []))
        if not groups[g]:
            raise SystemExit(f"{g}: ningun link para {group_movements(g)} en {net_file}")
        assigned.update(groups[g])
    missing = sorted(set(range(n_links)) - assigned)
    if missing:
        raise SystemExit(f"links sin grupo asignado: {missing}")
    return n_links, groups


def signal_state(n_links, groups, green, yellow=()):
    s = ["r"] * n_links
    for g in green:
        for i in groups[g]:
            s[i] = "G"
    for g in yellow:
        for i in groups[g]:
            s[i] = "y"
    return "".join(s)


def phase_states(greens, net_file=config.NET_FILE):
    """[(nombre, duracion, state, (min, max) | None)] para un plan con verdes `greens`."""
    n_links, groups = link_groups(net_file)
    return [(name, dur, signal_state(n_links, groups, gr, ye), mm)
            for name, dur, gr, ye, mm in plan_phases(greens)]


def write_plan(out_file, greens, program_id, tl_type="static", comment="", net_file=config.NET_FILE):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             f"<!--\n  {comment}\n  Ciclo {cycle_length(greens)} s. Verdes: "
             + ", ".join(f"{k} {v} s" for k, v in greens.items())
             + f"\n  Generado por sumo_simulation/tools/build_plan.py.\n{GROUP_DOC}\n-->",
             "<additional>",
             f'    <tlLogic id="{TL_ID}" type="{tl_type}" programID="{program_id}" offset="0">']
    if tl_type == "actuated":
        lines.append('        <param key="max-gap" value="4.0"/>')
        lines.append('        <param key="detector-gap" value="2.0"/>')
    for name, dur, st, mm in phase_states(greens, net_file):
        if tl_type == "actuated" and mm:
            lines.append(f'        <phase duration="{dur}" state="{st}" minDur="{mm[0]}" maxDur="{mm[1]}" name="{name}"/>')
        else:
            lines.append(f'        <phase duration="{dur}" state="{st}" name="{name}"/>')
    lines.append("    </tlLogic>")
    # el WAUT fuerza este programa desde t=0 (la red trae otro programa, el "4" de netedit)
    lines.append(f'    <WAUT id="{program_id}_aut" refTime="0" startProg="{program_id}"/>')
    lines.append(f'    <wautJunction wautID="{program_id}_aut" junctionID="{TL_ID}"/>')
    lines.append("</additional>")
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    with open(out_file, "w") as f:
        f.write("\n".join(lines) + "\n")
    return out_file


def build_plan5():
    a = write_plan(os.path.join(config.PLANS_DIR, "plan5_actuado_sumo.add.xml"), PLAN5_GREENS, "plan5",
                   "actuated", "Plan 5 CIEMSA como actuado NATIVO de SUMO (el ciclo se acorta si sobra verde).")
    f = write_plan(os.path.join(config.PLANS_DIR, "plan5_fijo.add.xml"), PLAN5_GREENS, "plan5_fijo",
                   "static", "Plan 5 CIEMSA a tiempos fijos con verdes nominales (= maximos de Tabla 1-8).")
    print(f"{os.path.relpath(a)}\n{os.path.relpath(f)}  (ciclo {cycle_length(PLAN5_GREENS)} s)")


if __name__ == "__main__":
    build_plan5()
