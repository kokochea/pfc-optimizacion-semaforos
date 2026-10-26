"""
Metodo de Webster (1958) para ciclo optimo y repartos de verde, adaptado a la secuencia
fija de etapas del cruce (core_logic/intersection.py). Independiente de SUMO.

Pasos:
  1. Flujo de diseno por maniobra (veh/h) -> autos equivalentes (UVE/h) con la equivalencia
     de cada clase.
  2. Relacion de flujo de cada grupo: y_g = suma_m q_m / (s_m x carriles_g), con s_m el flujo de
     saturacion de la maniobra (UVE/h/carril).
  3. Relacion critica de cada etapa. Un grupo que esta en verde en varias etapas (G7 en S2+S3,
     G8 en S2+S4) se cubre con la suma de esas etapas: se exige en su ultima etapa lo que falte.
  4. Y = suma de relaciones criticas; L = tiempo perdido = suma de entreverdes (amarillo + rojo).
  5. Ciclo optimo C0 = (1.5 L + 5) / (1 - Y), acotado a [ciclo minimo factible, ciclo maximo].
  6. Verde efectivo total C - L repartido proporcional a y de cada etapa, respetando los
     verdes minimos de CIEMSA (si una etapa queda bajo su minimo, se fija y se reparte el resto).
"""
from dataclasses import dataclass, field

from core_logic.intersection import GROUPS, STAGES, TOTAL_INTERGREEN


@dataclass
class WebsterResult:
    cycle: int
    greens: dict                      # {"S1": s, ...} verde mostrado por etapa
    Y: float
    L: int
    c0: float                         # ciclo optimo teorico (sin acotar)
    stage_y: dict
    group_y: dict
    group_x: dict                     # grado de saturacion por grupo con el plan resultante
    notes: list = field(default_factory=list)

    def as_dict(self):
        return {"ciclo_s": self.cycle, "verdes_s": self.greens, "Y": round(self.Y, 4), "L_s": self.L,
                "C0_teorico_s": round(self.c0, 1),
                "y_etapa": {k: round(v, 4) for k, v in self.stage_y.items()},
                "y_grupo": {k: round(v, 4) for k, v in self.group_y.items()},
                "X_grupo": {k: round(v, 3) for k, v in self.group_x.items()},
                "notas": self.notes}


def pcu_flows(flows_veh, class_share, pcu):
    """veh/h por maniobra -> UVE/h usando la composicion de cada maniobra."""
    return {m: q * sum(class_share[m].get(c, 0) * e for c, e in pcu.items()) for m, q in flows_veh.items()}


def group_ratios(flows_pcu, sat):
    return {g: sum(flows_pcu.get(m, 0.0) / (sat[m] * grp.lanes) for m in grp.maneuvers)
            for g, grp in GROUPS.items()}


def stage_ratios(group_y):
    # En el acceso sur hay un unico carril: G8 en S2 queda bloqueado apenas llega un vehiculo de G6,
    # por lo que S4 debe dimensionarse para descargar todo G6 (que ya incluye M10, M11, M12).
    stages_of = {g: [i for i, st in enumerate(STAGES) if g in st.green and not (g == "G8" and st.sid == "S2")]
                 for g in GROUPS}
    y = [0.0] * len(STAGES)
    for i, st in enumerate(STAGES):
        need = 0.0
        for g in st.green:
            if g == "G8" and st.sid == "S2":
                continue
            ks = stages_of[g]
            if ks[-1] != i:
                continue
            need = max(need, group_y[g] - sum(y[j] for j in ks if j != i))
        y[i] = need
    return {st.sid: y[i] for i, st in enumerate(STAGES)}


def split_greens(stage_y, total_green, mins):
    """Reparte total_green proporcional a y respetando minimos (iterativo)."""
    fixed = {}
    while True:
        free = {k: v for k, v in stage_y.items() if k not in fixed}
        avail = total_green - sum(fixed.values())
        ysum = sum(free.values()) or 1e-9
        g = {k: avail * v / ysum for k, v in free.items()}
        low = {k for k, v in g.items() if v < mins[k]}
        if not low:
            g.update(fixed)
            return g
        for k in low:
            fixed[k] = mins[k]


def round_greens(g, total):
    """Redondea a segundos enteros conservando la suma."""
    r = {k: int(v) for k, v in g.items()}
    rest = int(round(total)) - sum(r.values())
    for k in sorted(g, key=lambda k: g[k] - int(g[k]), reverse=True)[:max(rest, 0)]:
        r[k] += 1
    return r


STARTUP_LOSS_PER_STAGE = 2   # s de perdida neta de arranque por etapa en SUMO (arranque ~3 s - fin en amarillo ~1 s)


def webster(flows_pcu, sat, fixed_cycle=None, c_max=150, mins=None):
    mins = mins or {st.sid: st.min_green for st in STAGES}
    L_inter = TOTAL_INTERGREEN
    L_eff = L_inter + STARTUP_LOSS_PER_STAGE * len(STAGES)
    gy = group_ratios(flows_pcu, sat)
    sy = stage_ratios(gy)
    Y = sum(sy.values())
    notes = []
    c0 = (1.5 * L_eff + 5) / (1 - Y) if Y < 1 else float("inf")
    c_min = sum(mins.values()) + L_inter
    if fixed_cycle:
        C = fixed_cycle
        notes.append(f"Ciclo fijado en {C} s (restriccion de coordinacion).")
    else:
        C = min(max(c0, c_min), c_max)
        if c0 > c_max:
            notes.append(f"C0 = {c0:.0f} s supera el maximo; se usa {c_max} s.")
        if c0 < c_min:
            notes.append(f"C0 = {c0:.0f} s es menor que el ciclo minimo con verdes minimos ({c_min} s).")
        C = int(round(C))
    if Y >= 0.9:
        notes.append(f"Y = {Y:.2f}: interseccion cerca de saturacion; Webster pierde precision.")
    eff_mins = {k: max(1, v - STARTUP_LOSS_PER_STAGE) for k, v in mins.items()}
    eff_greens = split_greens(sy, C - L_eff, eff_mins)
    disp_greens = {k: v + STARTUP_LOSS_PER_STAGE for k, v in eff_greens.items()}
    greens = round_greens(disp_greens, C - L_inter)
    green_of_group = {g: sum(max(1, greens[st.sid] - STARTUP_LOSS_PER_STAGE) for st in STAGES if g in st.green) for g in GROUPS}
    gx = {g: gy[g] * C / green_of_group[g] if green_of_group[g] else 0.0 for g in GROUPS}
    return WebsterResult(C, greens, Y, L_eff, c0, sy, gy, gx, notes)

