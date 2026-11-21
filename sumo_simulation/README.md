# `sumo_simulation/` — Simulación y Evaluación de Planes Semafóricos

Simulación microscópica en **SUMO** de la intersección **Ruta Interbalnearia y Camino de los Horneros (`RIB_Horneros`)** con demanda real de **13:00–14:00 hs** (aforo manual CIEMSA feb-2024, llegadas Poisson + calentamiento de 15 min) y comparación estadística entre el **Plan 5 vigente de CIEMSA** y los planes optimizados por el método de **Webster** (`core_logic/webster.py`).



## Estructura de la carpeta

```text
sumo_simulation/
├── config.py                     # Rutas y ventanas de tiempo (calentamiento 900 s + medición 3600 s)
├── scenarios.py                  # Definición de los escenarios de comparación (A, B, C, C_act, sensibilidad y Mamdani)
├── run.py                        # Ejecuta 1 escenario (con o sin GUI) e imprime métricas completas
├── experiments.py                # Suite de N réplicas (semillas 1..10), IC 95 %, prueba t pareada y GEH
├── incidents.py                  # Incidente reproducible (opción --incidente carril_E)
├── run_day.py / block_stats.py   # Simula varias horas del día y envía bloques de 8 h a la API
├── run_mamdani.py                # Mamdani versión 1 (referencia, escenario B_mamdani_v0)
├── run_webster_incident.py       # Webster con el incidente de la versión 1 (referencia)
├── simulation.sumocfg            # Configuración rápida para abrir sumo-gui directo
├── controllers/
│   ├── coordinated_actuated.py   # Controlador coordinado-actuado en ciclo cerrado vía TraCI/libsumo
│   └── mamdani.py                # Mamdani ciclo a ciclo sobre Webster 150 o Plan 5 (docs/SIMULACION_MAMDANI.md)
├── network/
│   ├── osm.net.xml               # Red vial editada (conexiones por carril según plano CIEMSA)
│   └── decal/                    # Mapa satelital de fondo y settings visuales de sumo-gui
├── demand/
│   ├── routes.rou.xml            # Demanda 13:00-14:00 generada por tools/build_demand.py
│   └── verificar_maniobras.rou.xml # 1 vehículo por maniobra para inspección visual
├── plans/
│   ├── plan5_actuado_sumo.add.xml
│   ├── plan5_fijo.add.xml
│   ├── webster_150.add.xml       # Escenario B (ciclo 150 s, repartos Webster)
│   ├── webster_libre.add.xml     # Escenario C (ciclo óptimo 129 s, repartos Webster)
│   ├── saturacion.json           # Flujos de saturación y equivalencias UVE medidos en SUMO
│   └── webster.json              # Parámetros y resultados del cálculo de Webster
├── tools/
│   ├── build_demand.py           # Genera demand/routes.rou.xml desde el Excel de CIEMSA
│   ├── build_plan.py             # Genera los planes base del Plan 5
│   ├── medir_saturacion.py       # Mide flujos de saturación y UVE por maniobra en SUMO
│   └── build_webster.py          # Calcula y escribe los planes de Webster
└── output/                       # Resultados (experimentos.json, resumen_escenarios.csv)
```

---

## Comandos rápidos (desde la raíz del repositorio)

### 1. Abrir cualquier escenario en `sumo-gui` (para ver o grabar pantalla)

```bash
# Plan 5 CIEMSA nominal a tiempos fijos (muestra la saturación en la Ruta con 50 s de verde)
python3 sumo_simulation/run.py --escenario A_fijo --gui --delay 50

# Plan 5 CIEMSA con S3/S4 pasivos 30 s (lectura literal peatones PO/PE)
python3 sumo_simulation/run.py --escenario A_pasivo --gui --delay 50

# Plan 5 CIEMSA coordinado-actuado (sobrante de S2-S4 vuelve a la Ruta)
python3 sumo_simulation/run.py --escenario A --gui --delay 50

# Escenario B: Webster manteniendo el ciclo de coordinación de 150 s (repartos 76/17/26/12)
python3 sumo_simulation/run.py --escenario B --gui --delay 50

# Escenario C: Webster ciclo óptimo 129 s a tiempos fijos (63/15/22/10)
python3 sumo_simulation/run.py --escenario C --gui --delay 50

# Escenario C_act: Webster ciclo óptimo 129 s + actuación con retorno a Ruta
python3 sumo_simulation/run.py --escenario C_act --gui --delay 50
```

> **Tip para grabar pantalla sin esperar el calentamiento:** también podés abrir directo con `sumo-gui` arrancando en el segundo `900` (inicio de la hora medida `13:00`):
> ```bash
> # Plan 5 fijo nominal (colapsa la Ruta)
> sumo-gui -n sumo_simulation/network/osm.net.xml -r sumo_simulation/demand/routes.rou.xml -a sumo_simulation/plans/plan5_fijo.add.xml -g sumo_simulation/network/decal/settings.xml --begin 900 --end 4500 --delay 50 --start
>
> # Webster ciclo 150 s (resuelve la saturación respetando la coordinación)
> sumo-gui -n sumo_simulation/network/osm.net.xml -r sumo_simulation/demand/routes.rou.xml -a sumo_simulation/plans/webster_150.add.xml -g sumo_simulation/network/decal/settings.xml --begin 900 --end 4500 --delay 50 --start
>
> # Webster ciclo óptimo 129 s
> sumo-gui -n sumo_simulation/network/osm.net.xml -r sumo_simulation/demand/routes.rou.xml -a sumo_simulation/plans/webster_libre.add.xml -g sumo_simulation/network/decal/settings.xml --begin 900 --end 4500 --delay 50 --start
> ```

### 2. Reproducir los experimentos completos (10 semillas × 8 escenarios)

```bash
python3 sumo_simulation/experiments.py --seeds 10
```
Corre las 80 simulaciones en ~18 segundos usando `libsumo` en paralelo y genera `sumo_simulation/output/experimentos.json` y `sumo_simulation/output/resumen_escenarios.csv`.

### 3. Mamdani e incidente

```bash
# Ver Mamdani sobre Webster 150 s con el auto detenido (1800-3000 s) en sumo-gui
python3 sumo_simulation/run.py --escenario B_mamdani --incidente carril_E --gui --delay 50

# Comparación con 10 semillas (A, B, A_mamdani, B_mamdani, controles y v1), sin y con incidente
python3 sumo_simulation/experiments.py --seeds 10 --escenarios mamdani
python3 sumo_simulation/experiments.py --seeds 10 --escenarios mamdani --incidente carril_E
```

Detalle y resultados en [docs/SIMULACION_MAMDANI.md](../docs/SIMULACION_MAMDANI.md).

### 4. Regenerar demanda o planes

```bash
python3 sumo_simulation/tools/build_demand.py       # requiere el .xlsx en data/ciemsa/
python3 sumo_simulation/tools/medir_saturacion.py   # mide s_i y UVE en SUMO
python3 sumo_simulation/tools/build_webster.py      # recalcula planes B, C y C_horario
```
