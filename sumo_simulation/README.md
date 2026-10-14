# sumo_simulation

Simulacion SUMO del cruce **Ruta Interbalnearia / Camino de los Horneros**, con el
**Plan 5 de CIEMSA** (ciclo 150 s) y la demanda real de **13:00-14:00** (conteo de feb-2024).

## Correr la simulacion en el GUI

### 1. Requisitos (una sola vez)

- SUMO 1.25 o superior (`sumo-gui` en el PATH). Verificar: `sumo-gui --version`
- Python 3 con `traci` solo si se usa `main.py` (paso 4)

### 2. Abrir

Desde esta carpeta (`sumo_simulation/`):

```bash
sumo-gui -c simulation.sumocfg
```

La simulacion arranca sola (100 ms por paso) con el mapa satelital de fondo y
corre 3600 s (1 hora simulada).

Tambien se puede abrir `simulation.sumocfg` desde `sumo-gui` con *File > Open Simulation*.

### 3. Controles utiles en la ventana

| Quiero... | Como |
|---|---|
| Pausar / continuar | Boton **Stop** / **Play** de la barra superior |
| Avanzar un paso | Boton **Step** (junto a Play) |
| Mas rapido / lento | Campo **Delay (ms)**: menor = mas rapido (0 = maximo) |
| Zoom y mover | Rueda del mouse / arrastrar con boton izquierdo |
| Colorear autos por espera | Desplegable **Standard** de la barra > *by waiting time* o *by speed* |
| Ver ids de calles / nombres | **Edit > Edit Visualization > Streets**: *Show edge id* / *Show street name* |
| Ver ids de vehiculos | **Edit > Edit Visualization > Vehicles**: *Show vehicle id* |
| Seguir un auto | Clic derecho sobre el auto > **Start Tracking** |
| Ver su recorrido | Clic derecho sobre el auto > **Show Current Route** |
| Ver el semaforo | Clic derecho sobre el semaforo > **Show Parameter** (el programa debe decir `plan5`) |
| Ver las fases en curso | **Windows > Traffic Lights** |
| Buscar una calle | **Locate > Edges** y escribir el id (ej. `E1`, `EW_start`, `-E0`) |

### 4. Con metricas CSV (opcional)

```bash
python3 main.py                  # GUI + CSV en sim_output/
python3 main.py --no-gui         # sin ventana (~3 s)
python3 main.py --delay 0.05     # mas rapido
python3 main.py --steps 600      # solo 10 min simulados
```

Salidas en `sim_output/` (no se versionan):

- `metricas_carriles.csv`: cola, vehiculos, ocupacion y espera por carril y estado de luz
- `metricas_globales.csv`: vehiculos activos, detenidos, llegados, velocidad media
- `tripinfo.xml`, `summary.xml`: resumen de SUMO por viaje y por paso

## Que movimiento es cada maniobra

La demanda sigue la numeracion del plano *Maniobras Conteo Manual* de CIEMSA:

| # | Movimiento | Calles en SUMO |
|---|---|---|
| 1 | Ruta (desde Montevideo) -> Horneros norte | `E1 -> E0` |
| 2 | Ruta (desde Montevideo) -> recto al este | `E1 -> WE_end` |
| 3 | Ruta (desde Montevideo) -> Horneros sur | `E1 -> NS_mid -> NS_end` |
| 4 | Ruta (desde el este) -> Horneros sur | `EW_start -> NS_mid -> NS_end` |
| 5 | Ruta (desde el este) -> recto a Montevideo | `EW_start -> EW_mid -> EW_end` |
| 6 | Ruta (desde el este) -> Horneros norte | `EW_start -> E0` |
| 7 | Horneros norte -> Ruta al este | `-E0 -> WE_end` |
| 8 | Horneros norte -> Horneros sur | `-E0 -> NS_mid -> NS_end` |
| 9 | Horneros norte -> Ruta a Montevideo | `-E0 -> EW_mid -> EW_end` |
| 10 | Horneros sur -> Ruta a Montevideo | `SN_start -> SN_mid -> EW_mid -> EW_end` |
| 11 | Horneros sur -> Horneros norte | `SN_start -> SN_mid -> E0` |
| 12 | Horneros sur -> Ruta al este | `SN_start -> SN_mid -> WE_end` |

Para ver un auto de cada maniobra, uno por uno y con su numero como nombre:

```bash
sumo-gui -n osm.net.xml -a plans/plan5_ciemsa.add.xml -r verificar_maniobras.rou.xml -g decal/settings.xml --delay 200
```

## Archivos

| Archivo | Que es |
|---|---|
| `osm.net.xml` | Red vial (conexiones carril a carril; sin entrecruzamientos en la Ruta) |
| `simulation.sumocfg` | Une red + rutas + plan semaforico + mapa satelital (`decal/`) |
| `routes.rou.xml` | Demanda generada por `build_demand.py` (no editar a mano) |
| `build_demand.py` | Genera la demanda desde el conteo de CIEMSA (`--hour 8/13/17/22`) |
| `plans/build_plan5.py` | Genera el Plan 5 para la red actual |
| `plans/plan5_ciemsa.add.xml` | Plan 5, cargado por `simulation.sumocfg` |
| `main.py` | Cliente TraCI: metricas por carril y globales |
| `verificar_maniobras.rou.xml` | Un auto por maniobra, para verificar rutas en el GUI |

## Regenerar la demanda (otra hora)

Requiere el conteo de CIEMSA, que **no esta en el repo** (dato del sponsor):
`Conteo Feb2024 - Ruta Interbalnearia y Camino de los Horneros.xlsx`. Pedirlo a CIEMSA o al
equipo y copiarlo en esta carpeta.

```bash
python3 build_demand.py --hour 13    # horas disponibles: 8, 13, 17, 22
```

## Notas importantes

- **No regenerar el semaforo desde netedit**: al cambiar conexiones netedit reescribe el
  programa. El plan vigente de la simulacion es el de `plans/plan5_ciemsa.add.xml`;
  tras tocar la red correr `python3 plans/build_plan5.py`.
- El Plan 5 rige de lunes a viernes 07:00-16:30 (calendario CIEMSA, jul-2025). Para otras
  horas (17 h = Plan 9, 22 h = Plan 2) hay que cargar el plan correspondiente.
- No modelado: peatonales (G9-G12) ni offset de coordinacion (60 s).
- Los resultados dependen de la semilla: para comparar planes usar varias (`--seed N`).
