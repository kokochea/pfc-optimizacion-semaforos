"""
Ejecuta el banco completo de experimentos (N replicas con semillas comunes por escenario),
calcula medias, desvios, intervalos de confianza del 95 %, pruebas t pareadas, y validacion GEH
contra el aforo manual de CIEMSA.

Uso (desde la raiz del repo):
    python3 sumo_simulation/experiments.py --seeds 10

Salidas en sumo_simulation/output/:
    experimentos.json         todos los resultados detallados + estadisticos + GEH
    resumen_escenarios.csv    tabla resumen lista para importar
"""
import argparse
import concurrent.futures
import csv
import json
import math
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402
from core_logic.demand import load_count  # noqa: E402
from core_logic.intersection import APPROACHES, MANEUVERS, STAGES  # noqa: E402
from run import los, run  # noqa: E402
from incidents import INCIDENTS  # noqa: E402
from scenarios import MAIN, MAMDANI, SCENARIOS, SENSITIVITY  # noqa: E402

# Valores criticos t de Student (dos colas, alpha=0.05) para gl = 1..30
T_CRIT_95 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262,
    10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110,
    18: 2.101, 19: 2.093, 20: 2.086, 25: 2.060, 30: 2.042,
}


def t_crit(df):
    if df in T_CRIT_95:
        return T_CRIT_95[df]
    return 1.96 if df > 30 else T_CRIT_95[min(T_CRIT_95, key=lambda k: abs(k - df))]


def mean_ci(xs):
    n = len(xs)
    if n == 0:
        return {"mean": 0.0, "sd": 0.0, "ci95": 0.0, "min": 0.0, "max": 0.0}
    m = statistics.mean(xs)
    sd = statistics.stdev(xs) if n > 1 else 0.0
    ci = t_crit(n - 1) * sd / math.sqrt(n) if n > 1 else 0.0
    # tamaño de muestra requerido FHWA para error relativo del 10 % con 95 % de confianza
    n_req = ((t_crit(n - 1) * sd) / (0.10 * m)) ** 2 if m > 0 and n > 1 else 1.0
    return {
        "mean": round(m, 2),
        "sd": round(sd, 2),
        "ci95": round(ci, 2),
        "min": round(min(xs), 2),
        "max": round(max(xs), 2),
        "n_req_10pct": math.ceil(n_req),
    }


def paired_t(xs, ys):
    """Prueba t pareada (semilla a semilla) entre dos escenarios: diferencia media y significancia."""
    diffs = [y - x for x, y in zip(xs, ys)]
    n = len(diffs)
    if n < 2:
        return {"diff": 0.0, "ci95": 0.0, "t": 0.0, "significativo_95": False}
    m = statistics.mean(diffs)
    sd = statistics.stdev(diffs)
    se = sd / math.sqrt(n) if sd > 0 else 0.0
    t_val = abs(m / se) if se > 0 else (0.0 if m == 0 else float("inf"))
    tc = t_crit(n - 1)
    return {
        "diff": round(m, 2),
        "pct": round(100.0 * m / statistics.mean(xs), 1) if statistics.mean(xs) else 0.0,
        "ci95": round(tc * se, 2),
        "t": round(t_val, 2),
        "t_crit": tc,
        "significativo_95": bool(t_val > tc),
    }


def geh(m, c):
    """Estadistico GEH entre flujo simulado M y conteo observado C (veh/h)."""
    return math.sqrt(2.0 * (m - c) ** 2 / (m + c)) if (m + c) > 0 else 0.0


def _worker(args):
    sc, seed, incident = args
    return run(sc, seed=seed, gui=False, incident=incident)


def observed_hourly():
    """Aforo horario por maniobra: del Excel de CIEMSA si esta, si no del resumen de Webster."""
    try:
        return load_count(13).hourly_all()
    except SystemExit:
        with open(os.path.join(config.PLANS_DIR, "webster.json")) as f:
            return {int(k): v for k, v in json.load(f)["volumen_horario"].items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=10, help="cantidad de replicas (semillas 1..N)")
    ap.add_argument("--workers", type=int, default=8, help="procesos en paralelo")
    ap.add_argument("--escenarios", default="todos",
                    help="'todos' (principales + sensibilidad), 'mamdani', o lista separada por comas")
    ap.add_argument("--incidente", default=None, choices=list(INCIDENTS))
    args = ap.parse_args()

    if args.escenarios == "todos":
        scenarios = MAIN + SENSITIVITY
    elif args.escenarios == "mamdani":
        scenarios = MAMDANI
    else:
        scenarios = args.escenarios.split(",")
    seeds = list(range(1, args.seeds + 1))
    jobs = [(sc, s, args.incidente) for sc in scenarios for s in seeds]

    print(f"Corriendo {len(jobs)} simulaciones ({len(scenarios)} escenarios x {len(seeds)} semillas)...")
    by_sc = {sc: [] for sc in scenarios}
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as ex:
        for r in ex.map(_worker, jobs):
            by_sc[r["escenario"]].append(r)
    for sc in scenarios:
        by_sc[sc].sort(key=lambda r: r["semilla"])

    obs = observed_hourly()

    summary = {}
    for sc in scenarios:
        runs = by_sc[sc]
        d_stats = mean_ci([r["demora_media_s"] for r in runs])
        # GEH por maniobra sobre el caudal medio atendido en la hora
        geh_by_m = {}
        for m in MANEUVERS:
            sim_m = statistics.mean(r["flujo_por_maniobra"][m] for r in runs)
            g = geh(sim_m, obs[m])
            geh_by_m[m] = {
                "maniobra": MANEUVERS[m].name,
                "observado_veh_h": obs[m],
                "simulado_media_veh_h": round(sim_m, 1),
                "diferencia_pct": round(100.0 * (sim_m - obs[m]) / obs[m], 1) if obs[m] else 0.0,
                "geh": round(g, 2),
                "cumple_geh_5": g < 5.0,
            }
        summary[sc] = {
            "escenario": sc,
            "label": SCENARIOS[sc]["label"],
            "desc": SCENARIOS[sc]["desc"],
            "replicas": len(runs),
            "demanda_hora": mean_ci([r["demanda_hora"] for r in runs]),
            "atendidos": mean_ci([r["atendidos"] for r in runs]),
            "flujo_hora": mean_ci([r["flujo_hora"] for r in runs]),
            "demora_media_s": d_stats,
            "los": los(d_stats["mean"]),
            **({"demora_media_incidente_s": mean_ci([r["demora_media_incidente_s"] for r in runs])}
               if args.incidente else {}),
            "tiempo_viaje_s": mean_ci([r["tiempo_viaje_s"] for r in runs]),
            "espera_media_s": mean_ci([r["espera_media_s"] for r in runs]),
            "detenciones_media": mean_ci([r["detenciones_media"] for r in runs]),
            "cola_max_veh": mean_ci([r["cola_max_veh"] for r in runs]),
            "cola_max_m": mean_ci([r["cola_max_m"] for r in runs]),
            "co2_kg": mean_ci([r["co2_kg"] for r in runs]),
            "combustible_l": mean_ci([r["combustible_l"] for r in runs]),
            "ciclo_medio_s": mean_ci([r["ciclo_medio_s"] for r in runs]),
            "verde_medio_s": {
                st.sid: round(statistics.mean(r["verde_medio_s"][st.sid] for r in runs), 1)
                for st in STAGES
            },
            "por_acceso": {
                a: {
                    "label": APPROACHES[a]["label"],
                    "demora_media_s": mean_ci([r["por_acceso"][a]["demora_media_s"] for r in runs]),
                    "los": los(statistics.mean(r["por_acceso"][a]["demora_media_s"] for r in runs)),
                    "cola_media_veh": mean_ci([r["por_acceso"][a]["cola_media_veh"] for r in runs]),
                    "cola_max_veh": mean_ci([r["por_acceso"][a]["cola_max_veh"] for r in runs]),
                    "cola_max_m": mean_ci([r["por_acceso"][a]["cola_max_m"] for r in runs]),
                }
                for a in APPROACHES
            },
            "validacion_geh": {
                "por_maniobra": geh_by_m,
                "geh_max": round(max(v["geh"] for v in geh_by_m.values()), 2),
                "geh_medio": round(statistics.mean(v["geh"] for v in geh_by_m.values()), 2),
                "pct_bajo_5": round(100.0 * sum(1 for v in geh_by_m.values() if v["cumple_geh_5"]) / len(geh_by_m), 1),
            },
        }

    # Comparaciones pareadas clave en demora media
    pairs = [
        ("A_fijo", "B", "Plan 5 fijo nominal vs Webster 150 s (ambos tiempos fijos, ciclo 150 s)"),
        ("A_fijo", "C", "Plan 5 fijo nominal vs Webster ciclo optimo 129 s"),
        ("A_pasivo", "B", "Plan 5 coordinado con S3/S4 pasivos 30 s vs Webster 150 s"),
        ("A_pasivo", "C_act", "Plan 5 coordinado con S3/S4 pasivos 30 s vs Webster 129 s + actuado"),
        ("A", "B", "Plan 5 coordinado-actuado (sobrante a Ruta) vs Webster 150 s fijo"),
        ("A", "C", "Plan 5 coordinado-actuado (sobrante a Ruta) vs Webster 129 s fijo"),
        ("A", "C_act", "Plan 5 coordinado-actuado (150 s) vs Webster 129 s + actuado"),
        ("B", "C", "Webster 150 s fijo vs Webster 129 s fijo"),
        ("C", "C_act", "Webster 129 s fijo vs Webster 129 s + actuado"),
        ("C", "C_horario", "Webster con V/PHF (129 s) vs Webster con volumen horario (122 s)"),
        ("A", "A_traci", "Control: Plan 5 actuado vs el mismo ejecutado por el controlador de Mamdani sin adaptar"),
        ("B", "B_traci", "Control: Webster 150 s en .add.xml vs el mismo plan ejecutado por TraCI"),
        ("B", "B_mamdani", "Webster 150 s fijo vs Webster 150 s + Mamdani"),
        ("B", "B_mamdani_v0", "Webster 150 s fijo vs Mamdani version 1"),
        ("B_mamdani_v0", "B_mamdani", "Mamdani version 1 vs Mamdani mejorado"),
        ("A", "A_mamdani", "Plan 5 coordinado-actuado vs Plan 5 actuado + Mamdani"),
        ("C_act", "A_mamdani", "Webster 129 s + actuado vs Plan 5 actuado + Mamdani"),
    ]
    comparisons = []
    for base, alt, desc in pairs:
        if base in by_sc and alt in by_sc:
            xb = [r["demora_media_s"] for r in by_sc[base]]
            xa = [r["demora_media_s"] for r in by_sc[alt]]
            comp = {"base": base, "alternativa": alt, "descripcion": desc, **paired_t(xb, xa)}
            if args.incidente:
                comp["durante_incidente"] = paired_t([r["demora_media_incidente_s"] for r in by_sc[base]],
                                                     [r["demora_media_incidente_s"] for r in by_sc[alt]])
            comparisons.append(comp)

    out_data = {
        "parametros": {
            "hora": 13,
            "semillas": seeds,
            "calentamiento_s": config.WARMUP,
            "ventana_medicion_s": config.MEASURE,
            "incidente": INCIDENTS[args.incidente] | {"id": args.incidente} if args.incidente else None,
        },
        "escenarios": summary,
        "comparaciones_pareadas_demora": comparisons,
        "corridas": by_sc,
    }
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    suffix = ("" if args.escenarios == "todos" else f"_{args.escenarios.replace(',', '-')}") + \
        (f"_inc_{args.incidente}" if args.incidente else "")
    json_path = os.path.join(config.OUTPUT_DIR, f"experimentos{suffix}.json")
    with open(json_path, "w") as f:
        json.dump(out_data, f, indent=2, ensure_ascii=False)

    csv_path = os.path.join(config.OUTPUT_DIR, f"resumen_escenarios{suffix}.csv")
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "escenario", "nombre", "ciclo_medio_s", "verde_S1_s", "verde_S2_s", "verde_S3_s", "verde_S4_s",
            "demora_media_s", "demora_ic95_s", "los", "viaje_medio_s", "detenciones_veh",
            "cola_max_veh", "cola_max_m", "flujo_hora_veh", "co2_kg", "combustible_l", "geh_max",
        ])
        for sc in scenarios:
            s = summary[sc]
            vm = s["verde_medio_s"]
            w.writerow([
                sc, s["label"], s["ciclo_medio_s"]["mean"],
                vm["S1"], vm["S2"], vm["S3"], vm["S4"],
                s["demora_media_s"]["mean"], s["demora_media_s"]["ci95"], s["los"],
                s["tiempo_viaje_s"]["mean"], s["detenciones_media"]["mean"],
                s["cola_max_veh"]["mean"], s["cola_max_m"]["mean"],
                s["flujo_hora"]["mean"], s["co2_kg"]["mean"], s["combustible_l"]["mean"],
                s["validacion_geh"]["geh_max"],
            ])

    print(f"\n{'Escenario':<10} {'Ciclo':>6} {'Verdes (S1/S2/S3/S4)':<22} {'Demora (IC95)':<18} {'LOS':<4} {'ColaMax':<9} {'CO2 kg':>7} {'GEH max':>7}")
    print("-" * 92)
    for sc in scenarios:
        s = summary[sc]
        vm = s["verde_medio_s"]
        v_str = f"{vm['S1']:.0f}/{vm['S2']:.0f}/{vm['S3']:.0f}/{vm['S4']:.0f}"
        d_str = f"{s['demora_media_s']['mean']:>6.1f} ± {s['demora_media_s']['ci95']:<4.1f} s"
        q_str = f"{s['cola_max_m']['mean']:>5.0f} m"
        print(f"{sc:<10} {s['ciclo_medio_s']['mean']:>5.0f}s {v_str:<22} {d_str:<18} {s['los']:<4} {q_str:<9} {s['co2_kg']['mean']:>7.1f} {s['validacion_geh']['geh_max']:>7.2f}")
    print("\nComparaciones pareadas (demora media, alternativa - base):")
    for c in comparisons:
        extra = ""
        if "durante_incidente" in c:
            di = c["durante_incidente"]
            extra = f" | durante incidente {di['diff']:+.1f} s ({di['pct']:+.1f} %){' *' if di['significativo_95'] else ''}"
        print(f"  {c['base']:>12} -> {c['alternativa']:<13} {c['diff']:+6.1f} s ({c['pct']:+5.1f} %)"
              f"{' *' if c['significativo_95'] else '  '}{extra}")
    print("  (* = diferencia significativa al 95 %, t pareada)")
    print(f"\nGuardado en:\n  {os.path.relpath(json_path)}\n  {os.path.relpath(csv_path)}")


if __name__ == "__main__":
    main()

