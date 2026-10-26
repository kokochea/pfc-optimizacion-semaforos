"""
Calcula los planes de Webster para la demanda de CIEMSA y los escribe como planes de SUMO.

Uso (desde la raiz del repo):
    python3 sumo_simulation/tools/build_webster.py

Genera en sumo_simulation/plans/:
  webster_150.add.xml            escenario B: ciclo 150 s (coordinacion), repartos Webster, V/PHF
  webster_libre.add.xml          escenario C: ciclo optimo de Webster, V/PHF
  webster_libre_horario.add.xml  sensibilidad: ciclo optimo con el volumen horario (sin PHF)
  webster.json                   todos los numeros del calculo (para docs y demo)

Necesita plans/saturacion.json (tools/medir_saturacion.py); si no existe, lo genera.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402
from core_logic.demand import load_count  # noqa: E402
from core_logic.intersection import MANEUVERS, PLAN5_CYCLE, PLAN5_GREENS  # noqa: E402
from core_logic.webster import group_ratios, pcu_flows, stage_ratios, webster  # noqa: E402
from tools import medir_saturacion  # noqa: E402
from tools.build_plan import write_plan  # noqa: E402

OUT_JSON = os.path.join(config.PLANS_DIR, "webster.json")
C_MAX = 150


def main(hour=13):
    if not os.path.exists(medir_saturacion.OUT):
        medir_saturacion.main()
    sat_data = json.load(open(medir_saturacion.OUT))
    sat = {int(k): v["sat_veh_h_carril"] for k, v in sat_data["por_maniobra"].items()}
    pcu = sat_data["equivalencia"]

    count = load_count(hour)
    phf = count.phf()
    hourly = count.hourly_all()
    share = {}
    for m in MANEUVERS:
        c = count.by_class(m)
        tot = sum(c.values()) or 1
        share[m] = {k: v / tot for k, v in c.items()}

    design = {m: q / phf for m, q in hourly.items()}
    q_phf = pcu_flows(design, share, pcu)
    q_hour = pcu_flows(hourly, share, pcu)

    plans = {
        "B": (webster(q_phf, sat, fixed_cycle=PLAN5_CYCLE), "webster_150", "Webster ciclo 150 s (V/PHF)"),
        "C": (webster(q_phf, sat, c_max=C_MAX), "webster_libre", "Webster ciclo optimo (V/PHF)"),
        "C_horario": (webster(q_hour, sat, c_max=C_MAX), "webster_libre_horario",
                      "Webster ciclo optimo (volumen horario, sin PHF)"),
    }
    # referencia: grado de saturacion del Plan 5 con verdes nominales
    gy = group_ratios(q_phf, sat)
    out = {
        "hora": hour, "phf_interseccion": round(phf, 3),
        "volumen_horario": hourly, "flujo_diseno_veh_h": {m: round(v) for m, v in design.items()},
        "flujo_diseno_uve_h": {m: round(v) for m, v in q_phf.items()},
        "saturacion_uve_h_carril": sat, "equivalencia": pcu,
        "plan5": {"ciclo_s": PLAN5_CYCLE, "verdes_s": PLAN5_GREENS,
                  "y_etapa": {k: round(v, 4) for k, v in stage_ratios(gy).items()}},
        "planes": {},
    }
    for key, (res, fname, label) in plans.items():
        path = write_plan(os.path.join(config.PLANS_DIR, f"{fname}.add.xml"), res.greens, fname, "static",
                          f"{label}. Escenario {key}. Y = {res.Y:.3f}, L = {res.L} s, C0 = {res.c0:.1f} s.")
        out["planes"][key] = {"archivo": os.path.relpath(path, config.SUMO_DIR), "descripcion": label, **res.as_dict()}
        print(f"{key:<10} ciclo {res.cycle:>3} s  verdes {res.greens}  Y={res.Y:.3f}  C0={res.c0:.1f}  "
              f"X max={max(res.group_x.values()):.2f}  {' '.join(res.notes)}")
    with open(OUT_JSON, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(f"PHF interseccion = {phf:.3f}  -> {os.path.relpath(OUT_JSON)}")


if __name__ == "__main__":
    main()

