"""
Corre UN escenario de la comparacion (una semilla) y devuelve / imprime sus metricas.

Uso (desde la raiz del repo):
    python3 sumo_simulation/run.py --escenario A --gui            # ver el Plan 5 actual en sumo-gui
    python3 sumo_simulation/run.py --escenario B --gui --seed 3   # Webster ciclo 150, otra semilla
    python3 sumo_simulation/run.py --escenario C                  # sin ventana, imprime metricas
    python3 sumo_simulation/run.py --lista                        # escenarios disponibles

Ventanas de tiempo: 0-900 s calentamiento (no se mide), 900-4500 s hora medida (13:00-14:00);
despues la simulacion sigue sin nuevas llegadas hasta vaciar la red, para medir completos a
los vehiculos que llegaron dentro de la hora.

Metricas (solo vehiculos con llegada programada dentro de la hora medida):
  demora      = timeLoss + departDelay (s/veh): tiempo perdido respecto de circular a la
                velocidad deseada, incluida la espera para entrar a la red. Aproxima la
                "demora de control" del HCM, que define el nivel de servicio (LOS).
  detenciones = cantidad de veces que el vehiculo se detuvo (waitingCount).
  cola        = vehiculos detenidos por acceso (y su largo estimado en m), muestreado cada 1 s.
  CO2 / combustible: modelo de emisiones por defecto de SUMO (HBEFA).
"""
import argparse
import collections
import json
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
for _p in ("/usr/lib/python3/dist-packages", "/usr/share/sumo/tools"):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.append(_p)
import config  # noqa: E402
from core_logic.intersection import APPROACHES, MANEUVERS, STAGES, TL_ID  # noqa: E402
from scenarios import SCENARIOS  # noqa: E402
from tools.build_plan import link_groups, signal_state  # noqa: E402
from block_stats import BlockStats, block_of  # noqa: E402
from incidents import INCIDENTS, StoppedVehicle  # noqa: E402

FUEL_DENSITY_G_PER_L = 800.0      # supuesto: mezcla nafta (745) / gasoil (835)
LOS_LIMITS = [(10, "A"), (20, "B"), (35, "C"), (55, "D"), (80, "E")]   # HCM, cruces semaforizados


def los(delay):
    for lim, letter in LOS_LIMITS:
        if delay <= lim:
            return letter
    return "F"


def maneuver_of(veh_id):
    return int(veh_id[1:3]) if veh_id.startswith("f") else None


def sumo_cmd(scenario, seed, gui, delay_ms, tripinfo, end):
    sc = SCENARIOS[scenario]
    cmd = ["sumo-gui" if gui else "sumo",
           "-n", config.NET_FILE, "-r", config.ROUTES_FILE,
           "--seed", str(seed), "--step-length", str(config.STEP_LENGTH),
           "--begin", "0", "--end", str(end),
           "--tripinfo-output", tripinfo, "--tripinfo-output.write-unfinished", "true",
           "--device.emissions.probability", "1",
           "--no-step-log", "true", "--no-warnings", "true", "--duration-log.disable", "true"]
    if "additional" in sc:
        if not os.path.exists(sc["additional"]):
            raise SystemExit(f"Falta {sc['additional']}: correr python3 sumo_simulation/tools/build_webster.py")
        cmd += ["-a", sc["additional"]]
    if gui:
        cmd += ["-g", config.GUI_SETTINGS, "--start", "true", "--delay", str(delay_ms)]
    return cmd


def run(scenario, seed=1, gui=False, delay_ms=50, keep_tripinfo=False, end=None,
        stats=None, day=None, hour=13, incident=None):
    """stats: dict {(day, bloque): BlockStats} donde se acumulan las metricas por bloque de 8 h.
    Si se pasa, hay que pasar tambien day (str 'YYYY-MM-DD') y hour (hora del dia que se simula)."""
    if stats is not None and day is None:
        raise ValueError("si se pasa stats, hay que pasar tambien day")
    if gui:
        import traci as tc
    else:
        import libsumo as tc          # mismo API que traci, en proceso: ~10x mas rapido
    os.makedirs(os.path.join(config.OUTPUT_DIR, "runs"), exist_ok=True)
    tag = f"_{incident}" if incident else ""
    tripinfo = os.path.join(config.OUTPUT_DIR, "runs", f"{scenario}{tag}_s{seed}_tripinfo.xml")
    inc = StoppedVehicle(incident) if incident else None
    end = end or config.MAX_END
    tc.start(sumo_cmd(scenario, seed, gui, delay_ms, tripinfo, end))

    controller = SCENARIOS[scenario].get("controller")
    controller = controller() if controller else None
    if controller:
        controller.start(tc)

    # estados de verde de cada etapa -> para registrar ciclos y verdes reales
    n_links, groups = link_groups()
    stage_of_state = {signal_state(n_links, groups, st.green): st.sid for st in STAGES}
    lanes = {a: [f"{e}_{k}" for e in d["edges"] for k in range(tc.edge.getLaneNumber(e))]
             for a, d in APPROACHES.items()}

    loaded_at, departed = {}, set()
    queue_veh = collections.defaultdict(list)
    queue_m = collections.defaultdict(list)
    greens = collections.defaultdict(list)
    cycle_starts = []
    cur_stage, stage_start = None, 0.0
    t = 0.0
    try:
        while t < end:
            tc.simulationStep()
            t = tc.simulation.getTime()
            for v in tc.simulation.getLoadedIDList():
                loaded_at[v] = t
            departed.update(tc.simulation.getDepartedIDList())
            if inc:
                inc.step(tc, t)
            if controller:
                controller.step(t)

            stg = stage_of_state.get(tc.trafficlight.getRedYellowGreenState(TL_ID))
            if stg != cur_stage:
                if cur_stage is not None and config.MEASURE_START <= stage_start < config.MEASURE_END:
                    greens[cur_stage].append(t - stage_start)
                if stg is not None:
                    if stg == STAGES[0].sid:
                        cycle_starts.append(t)
                    stage_start = t
                cur_stage = stg if stg is not None else None

            if config.MEASURE_START <= t < config.MEASURE_END:
                for a, lns in lanes.items():
                    halting = [tc.lane.getLastStepHaltingNumber(ln) for ln in lns]
                    queue_veh[a].append(sum(halting))
                    queue_m[a].append(max(h * (tc.lane.getLastStepLength(ln) + 2.5) if h else 0.0
                                          for h, ln in zip(halting, lns)))
            if t >= config.MEASURE_END and tc.simulation.getMinExpectedNumber() == 0:
                break
        teleports = tc.simulation.getEndingTeleportNumber()
    except Exception as e:  # ventana cerrada por el usuario en modo GUI
        if not gui:
            raise
        print(f"Simulacion interrumpida: {e}")
        teleports = 0
    finally:
        try:
            tc.close()
        except Exception:
            pass

    stat = None
    if stats is not None:
        key = (day, block_of(hour))
        stat = stats.setdefault(key, BlockStats(day, block_of(hour)))
    window = (INCIDENTS[incident]["start"], INCIDENTS[incident]["end"]) if incident else None
    res = summarize(scenario, seed, tripinfo, loaded_at, departed, queue_veh, queue_m,
                    greens, cycle_starts, t, stat, window)
    res["teleports"] = teleports
    if inc:
        res["incidente"] = inc.report()
    if controller is not None and hasattr(controller, "report"):
        res["controlador"] = controller.report()
    if not keep_tripinfo and os.path.exists(tripinfo):
        os.remove(tripinfo)
    return res


def summarize(scenario, seed, tripinfo, loaded_at, departed, queue_veh, queue_m, greens, cycle_starts, t_end,
              stat=None, window=None):
    """window = (t0, t1): ademas de la hora, demora de los vehiculos que llegaron en [t0, t1)."""
    ms, me = config.MEASURE_START, config.MEASURE_END
    # solo vehiculos de la demanda (excluye p. ej. el vehiculo del incidente)
    in_window = {v for v, t in loaded_at.items() if ms <= t < me and maneuver_of(v)}
    delays_win = []
    trips = {}
    if os.path.exists(tripinfo):
        for ti in ET.parse(tripinfo).getroot().iter("tripinfo"):
            trips[ti.get("id")] = ti

    delays, travel, stops, waits, co2, fuel = [], [], [], [], 0.0, 0.0
    by_app = collections.defaultdict(list)
    throughput = collections.Counter()
    finished = 0
    for vid, ti in trips.items():
        arrival = float(ti.get("arrival"))
        man = maneuver_of(vid)
        if arrival >= 0 and ms <= arrival < me and man:
            throughput[man] += 1
        if vid not in in_window:
            continue
        if arrival < 0:        # quedo dentro de la red al final (write-unfinished)
            continue
        finished += 1
        d = float(ti.get("timeLoss")) + float(ti.get("departDelay"))
        delays.append(d)
        if window and window[0] <= loaded_at[vid] < window[1]:
            delays_win.append(d)
        travel.append(float(ti.get("duration")) + float(ti.get("departDelay")))
        stops.append(int(ti.get("waitingCount")))
        waits.append(float(ti.get("waitingTime")))
        by_app[MANEUVERS[man].approach].append(d)
        em = ti.find("emissions")
        if em is not None:
            co2 += float(em.get("CO2_abs"))
            fuel += float(em.get("fuel_abs"))

    n_dem = len(in_window)
    not_served = n_dem - finished
    mean = (lambda xs: sum(xs) / len(xs) if xs else 0.0)
    delay = mean(delays)
    cycles = [b - a for a, b in zip(cycle_starts, cycle_starts[1:]) if ms <= a < me]
    res = {
        "escenario": scenario,
        "semilla": seed,
        "demanda_hora": n_dem,
        "atendidos": finished,
        "no_atendidos": not_served,
        "flujo_hora": sum(throughput.values()),
        "flujo_por_maniobra": {m: throughput.get(m, 0) for m in MANEUVERS},
        "demora_media_s": round(delay, 2),
        "los": los(delay),
        "tiempo_viaje_s": round(mean(travel), 2),
        "espera_media_s": round(mean(waits), 2),
        "detenciones_media": round(mean(stops), 3),
        "co2_kg": round(co2 / 1e6, 2),
        "co2_g_por_veh": round(co2 / 1e3 / finished, 1) if finished else 0.0,
        "combustible_l": round(fuel / 1e3 / FUEL_DENSITY_G_PER_L, 1),
        "ciclo_medio_s": round(mean(cycles), 1),
        "verde_medio_s": {s.sid: round(mean(greens[s.sid]), 1) for s in STAGES},
        "t_fin": t_end,
        "por_acceso": {},
    }
    for a in APPROACHES:
        d = mean(by_app[a])
        res["por_acceso"][a] = {
            "demora_media_s": round(d, 2),
            "los": los(d),
            "vehiculos": len(by_app[a]),
            "cola_media_veh": round(mean(queue_veh[a]), 2),
            "cola_max_veh": max(queue_veh[a]) if queue_veh[a] else 0,
            "cola_max_m": round(max(queue_m[a]), 1) if queue_m[a] else 0.0,
        }
    if window:
        res["demora_media_incidente_s"] = round(mean(delays_win), 2)
    res["cola_max_veh"] = max(v["cola_max_veh"] for v in res["por_acceso"].values())
    res["cola_max_m"] = max(v["cola_max_m"] for v in res["por_acceso"].values())

    if stat is not None:               # acumular esta hora simulada en su bloque de 8 h
        stat.hours += 1
        stat.vehicles += res["flujo_hora"]
        stat.served += finished
        stat.wait_sum += sum(waits)
        stat.delay_sum += sum(delays)
        stat.cycle_sum += sum(cycles)
        stat.cycle_n += len(cycles)
        for sid, lst in greens.items():
            stat.green_sum[sid] += sum(lst)
            stat.green_n[sid] += len(lst)
    return res


def print_result(r):
    sc = SCENARIOS[r["escenario"]]
    print(f"\n== {r['escenario']}: {sc['label']} (semilla {r['semilla']}) ==")
    print(f"Demanda en la hora: {r['demanda_hora']} veh | atendidos: {r['atendidos']} | "
          f"no atendidos: {r['no_atendidos']} | flujo que cruzo: {r['flujo_hora']} veh/h")
    print(f"Demora media: {r['demora_media_s']} s/veh (LOS {r['los']}) | viaje: {r['tiempo_viaje_s']} s | "
          f"detenciones: {r['detenciones_media']} | CO2: {r['co2_kg']} kg | combustible: {r['combustible_l']} L")
    print(f"Ciclo medio: {r['ciclo_medio_s']} s | verdes medios: {r['verde_medio_s']}")
    if "demora_media_incidente_s" in r:
        print(f"Demora media de los que llegaron durante el incidente: {r['demora_media_incidente_s']} s/veh "
              f"({r['incidente']})")
    for a, d in r["por_acceso"].items():
        print(f"  {APPROACHES[a]['label']:<32} demora {d['demora_media_s']:>6} s (LOS {d['los']}) "
              f"cola media {d['cola_media_veh']:>5} veh, max {d['cola_max_veh']} veh / {d['cola_max_m']} m")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--escenario", default="A", choices=list(SCENARIOS))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--gui", action="store_true", help="abrir sumo-gui")
    ap.add_argument("--delay", type=int, default=50, help="ms entre pasos en el GUI (0 = maximo)")
    ap.add_argument("--hasta", type=int, default=None, help="cortar la simulacion en este segundo")
    ap.add_argument("--json", action="store_true", help="imprimir el resultado como JSON")
    ap.add_argument("--lista", action="store_true", help="listar escenarios")
    ap.add_argument("--incidente", default=None, choices=list(INCIDENTS), help="agregar un incidente")
    a = ap.parse_args()
    if a.lista:
        for k, v in SCENARIOS.items():
            print(f"{k:<10} {v['label']}: {v['desc']}")
        sys.exit()
    r = run(a.escenario, a.seed, a.gui, a.delay, end=a.hasta, incident=a.incidente)
    print(json.dumps(r, indent=2, ensure_ascii=False) if a.json else "")
    if not a.json:
        print_result(r)
