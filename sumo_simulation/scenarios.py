"""
Escenarios de la comparacion. Cada escenario es un plan semaforico (archivo .add.xml) o un
controlador TraCI. Los planes de Webster los genera tools/build_webster.py.
"""
import os

import config
from controllers.coordinated_actuated import CoordinatedActuated
from controllers.mamdani import MamdaniSplits, MartinV0
from core_logic.intersection import PLAN5_GREENS, STAGES

WEBSTER_150 = {"S1": 76, "S2": 17, "S3": 26, "S4": 12}
PASSIVE = ("S2", "S3", "S4")          # S2-S4 duran exactamente su verde -> tiempos fijos
PLAN5_MAX = {st.sid: st.max_green for st in STAGES}

P = config.PLANS_DIR

SCENARIOS = {
    "A_fijo": {
        "label": "Plan 5 CIEMSA (tiempos fijos nominales)",
        "desc": "Ciclo 150 s con verdes nominales de la tabla (50/21/30/30) a tiempos fijos.",
        "additional": os.path.join(P, "plan5_fijo.add.xml"),
    },
    "A_pasivo": {
        "label": "Plan 5 CIEMSA (coordinado, S3/S4 pasivos 30 s)",
        "desc": "Ciclo 150 s; S2 corta por hueco pero S3 y S4 duran 30 s por peatones ('pasivo hasta fin de etapa').",
        "controller": lambda: CoordinatedActuated(passive=("S3", "S4")),
    },
    "A": {
        "label": "Plan 5 CIEMSA (coordinado-actuado, sobrante a Ruta)",
        "desc": "Ciclo fijo 150 s; S2-S4 cortan por hueco y todo el tiempo sobrante se asigna a S1 (Ruta).",
        "controller": lambda: CoordinatedActuated(),
    },
    "B": {
        "label": "Webster ciclo 150 s (tiempos fijos)",
        "desc": "Mismo ciclo de coordinacion (150 s), repartos optimizados por Webster (76/17/26/12). Sin detectores.",
        "additional": os.path.join(P, "webster_150.add.xml"),
    },
    "C": {
        "label": "Webster ciclo optimo 129 s (tiempos fijos)",
        "desc": "Ciclo (129 s) y repartos (63/15/22/10) optimos de Webster a tiempos fijos.",
        "additional": os.path.join(P, "webster_libre.add.xml"),
    },
    "C_act": {
        "label": "Webster ciclo optimo 129 s + actuado",
        "desc": "Ciclo optimo de Webster (129 s) con margen de actuacion (+3 s en S2-S4) y retorno de sobrante a S1.",
        "controller": lambda: CoordinatedActuated(cycle=129, greens={"S1": 54, "S2": 18, "S3": 25, "S4": 13}),
    },
    # ---- sensibilidad adicional ----
    "A_sumo": {
        "label": "Plan 5: actuado libre de SUMO (sin coordinacion)",
        "desc": "Actuado nativo de SUMO: si sobra verde el ciclo se acorta (~113 s, rompe coordinacion).",
        "additional": os.path.join(P, "plan5_actuado_sumo.add.xml"),
    },
    "C_horario": {
        "label": "Webster ciclo optimo (volumen horario sin PHF)",
        "desc": "Como C pero disenado con el volumen promedio de la hora (ciclo 122 s).",
        "additional": os.path.join(P, "webster_libre_horario.add.xml"),
    },
}

SCENARIOS.update({
    # ---- Mamdani (docs/DISENO_MAMDANI.md) ----
    "A_traci": {
        "label": "Plan 5 actuado ejecutado por el controlador de Mamdani (control, sin Mamdani)",
        "desc": "Igual que A, pero con MamdaniSplits(adapt=False): verifica que el ejecutor no cambia nada.",
        "controller": lambda: MamdaniSplits(150, PLAN5_GREENS, hi={"S1": 131, **{s: PLAN5_MAX[s] for s in PASSIVE}}, adapt=False),
    },
    "B_traci": {
        "label": "Webster 150 s ejecutado por TraCI (control, sin Mamdani)",
        "desc": "Mismo plan que B, pero ejecutado por el controlador TraCI que usa Mamdani (verifica que el ejecutor no cambia nada).",
        "controller": lambda: MamdaniSplits(150, WEBSTER_150, passive=PASSIVE, adapt=False),
    },
    "B_mamdani": {
        "label": "Webster 150 s + Mamdani (ciclo a ciclo)",
        "desc": "Ciclo fijo 150 s; Mamdani ajusta los repartos de Webster cada ciclo segun cola residual y grado de saturacion.",
        "controller": lambda: MamdaniSplits(150, WEBSTER_150, passive=PASSIVE),
    },
    "A_mamdani": {
        "label": "Plan 5 coordinado-actuado + Mamdani",
        "desc": "Como A (S2-S4 cortan por hueco, sobrante a Ruta), con Mamdani ajustando cada ciclo los topes de S2-S4 y el punto de cedencia de S1.",
        "controller": lambda: MamdaniSplits(150, PLAN5_GREENS, hi={"S1": 131, **{s: PLAN5_MAX[s] for s in PASSIVE}}),
    },
    "B_mamdani_v0": {
        "label": "Webster 150 s + Mamdani version 1 (run_mamdani.py)",
        "desc": "Primera implementacion (referencia): ajustes acumulativos, cola maxima durante el verde por acceso.",
        "controller": lambda: MartinV0(),
    },
})

MAIN = ["A_fijo", "A_pasivo", "A", "B", "C", "C_act"]
SENSITIVITY = ["A_sumo", "C_horario"]
MAMDANI = ["A", "A_traci", "A_mamdani", "B", "B_traci", "B_mamdani", "B_mamdani_v0", "C_act"]

