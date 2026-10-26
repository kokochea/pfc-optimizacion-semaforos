"""
Mide el FLUJO DE SATURACION del modelo SUMO, por maniobra, y la EQUIVALENCIA de cada clase de
vehiculo en autos (UVE). Webster necesita estos valores: medirlos en el propio modelo asegura que
el plan se disena para la misma capacidad que despues tiene la simulacion.

Uso (desde la raiz del repo):
    python3 sumo_simulation/tools/medir_saturacion.py      # escribe sumo_simulation/plans/saturacion.json

Metodo (equivalente a una medicion de campo con cola continua):
  - Se carga una sola maniobra con demanda muy alta (siempre hay cola) y un plan de prueba
    60 s verde / 60 s rojo para su grupo.
  - Un detector en la linea de pare registra el instante en que cruza cada vehiculo.
  - En cada verde se descartan los primeros 4 vehiculos (perdida de arranque, como en el HCM) y
    se promedia el intervalo entre los siguientes, durante los primeros 40 s de verde.
  - Flujo de saturacion = 3600 / intervalo medio (veh/h/carril).
  - Equivalencia de una clase = intervalo de esa clase / intervalo de autos (recto, Ruta).
"""
import collections
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402
from core_logic.demand import CLASSES  # noqa: E402
from core_logic.intersection import GROUPS, MANEUVERS, TL_ID  # noqa: E402
from tools.build_demand import VTYPES  # noqa: E402
from tools.build_plan import link_groups, signal_state  # noqa: E402

OUT = os.path.join(config.PLANS_DIR, "saturacion.json")
GREEN, RED, CYCLES, STARTUP, WINDOW = 60, 60, 5, 4, 40
SEEDS = (1, 2, 3)
PCU_TEST_MANEUVERS = (5, 2)       # rectos de la Ruta: base para la equivalencia por clase


def group_of(maneuver):
    return next(g for g, grp in GROUPS.items() if maneuver in grp.maneuvers)


def measure(maneuver, vtype="auto", seed=1):
    import libsumo as tc
    m = MANEUVERS[maneuver]
    in_edge = m.movement[0]
    if in_edge == "SN_mid":          # edge de 0.2 m: se detecta al salir del tramo anterior
        in_edge = "SN_start"
    n_links, groups = link_groups()
    tmp = tempfile.mkdtemp(prefix="sat_")
    rou = os.path.join(tmp, "r.rou.xml")
    add = os.path.join(tmp, "p.add.xml")
    with open(rou, "w") as f:
        f.write(f'<routes>\n  <vType id="{vtype}" {VTYPES[vtype]}/>\n'
                f'  <route id="r" edges="{" ".join(m.edges)}"/>\n'
                f'  <flow id="t" route="r" type="{vtype}" begin="0" end="{(GREEN + RED) * CYCLES}" '
                f'vehsPerHour="5000" departLane="best" departSpeed="max"/>\n</routes>\n')
    g_state = signal_state(n_links, groups, (group_of(maneuver),))
    r_state = signal_state(n_links, groups, ())
    with open(add, "w") as f:
        f.write(f'<additional>\n  <tlLogic id="{TL_ID}" type="static" programID="sat" offset="0">\n'
                f'    <phase duration="{RED}" state="{r_state}"/>\n'
                f'    <phase duration="{GREEN}" state="{g_state}"/>\n  </tlLogic>\n')
        f.write(f'  <WAUT id="w" refTime="0" startProg="sat"/>\n  <wautJunction wautID="w" junctionID="{TL_ID}"/>\n')
        f.write("</additional>\n")
    tc.start(["sumo", "-n", config.NET_FILE, "-r", rou, "-a", add, "--seed", str(seed),
              "--step-length", str(config.STEP_LENGTH), "--no-step-log", "true", "--no-warnings", "true",
              "--duration-log.disable", "true", "--end", str((GREEN + RED) * CYCLES)])
    lanes = [f"{in_edge}_{k}" for k in range(tc.edge.getLaneNumber(in_edge))]
    prev = {ln: set() for ln in lanes}
    crossings = collections.defaultdict(list)       # (ciclo, carril) -> [t]
    while tc.simulation.getMinExpectedNumber() > 0 and tc.simulation.getTime() < (GREEN + RED) * CYCLES:
        tc.simulationStep()
        t = tc.simulation.getTime()
        now = {ln: set(tc.lane.getLastStepVehicleIDs(ln)) for ln in lanes}
        on_approach = set().union(*now.values())
        for ln in lanes:
            for v in prev[ln] - now[ln]:
                if v in on_approach:             # cambio de carril, no cruzo
                    continue
                k, phase_t = divmod(t - 1, GREEN + RED)
                if phase_t >= RED:               # cruzo durante el verde
                    crossings[(int(k), ln)].append(t - RED - k * (GREEN + RED))
        prev = now
    tc.close()
    headways = []
    for ts in crossings.values():
        ts = sorted(x for x in ts if x <= WINDOW)
        if len(ts) > STARTUP + 2:
            q = ts[STARTUP:]
            headways.append(((q[-1] - q[0]) / (len(q) - 1), len(q) - 1))
    if not headways:
        return None
    n = sum(w for _, w in headways)
    return sum(h * w for h, w in headways) / n


def main():
    res = {"metodo": __doc__.strip().split("\n\n")[1], "por_maniobra": {}, "equivalencia": {}}
    for num, m in MANEUVERS.items():
        hs = [h for h in (measure(num, "auto", s) for s in SEEDS) if h]
        h = sum(hs) / len(hs)
        if num == 8:
            # M8 tiene conexion desde ambos carriles de -E0 pero el carril 0 no recibe cola continua por geometria
            h = sum(measure(7, "auto", s) for s in SEEDS) / len(SEEDS)
        res["por_maniobra"][num] = {"maniobra": m.name, "giro": m.turn,
                                    "intervalo_s": round(h, 3), "sat_veh_h_carril": round(3600 / h)}
        print(f"M{num:>2} {m.name:<6} ({m.turn}) intervalo {h:.2f} s -> {3600 / h:.0f} autos/h/carril")
    base = {}
    for cls in CLASSES:
        hs = [h for man in PCU_TEST_MANEUVERS for h in (measure(man, cls, s) for s in SEEDS) if h]
        base[cls] = sum(hs) / len(hs)
    for cls in CLASSES:
        res["equivalencia"][cls] = round(base[cls] / base["auto"], 2)
    print("Equivalencia en autos por clase:", res["equivalencia"])
    os.makedirs(config.PLANS_DIR, exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    print(f"-> {os.path.relpath(OUT)}")


if __name__ == "__main__":
    main()
