# sumo_simulation

Simulacion SUMO/TraCI del cruce Ruta Interbalnearia / Camino de los Horneros.

## Correr

```bash
sumo-gui -c simulation.sumocfg --start --delay 100   # GUI
python3 main.py --no-gui                             # headless + metricas CSV en sim_output/
```

## Archivos

| Archivo | Que es |
|---|---|
| `osm.net.xml` | Red vial (conexiones carril a carril; sin entrecruzamientos en la Ruta) |
| `simulation.sumocfg` | Une red + rutas + plan semaforico + mapa satelital (`decal/`) |
| `routes.rou.xml` | Demanda generada por `build_demand.py` (no editar a mano) |
| `build_demand.py` | Genera la demanda desde el conteo manual de CIEMSA (`--hour 8/13/17/22`) |
| `plans/build_plan5.py` | Genera el Plan 5 de CIEMSA para la red actual |
| `plans/plan5_ciemsa.add.xml` | Plan 5 (ciclo 150 s), cargado por `simulation.sumocfg` |
| `main.py` | Cliente TraCI: metricas por carril y globales a `sim_output/` |

## Datos del sponsor (no versionados)

`build_demand.py` lee `Conteo Feb2024 - Ruta Interbalnearia y Camino de los Horneros.xlsx`,
el conteo manual de CIEMSA (feb-2024, viernes 1/3/2024; horas 8, 13, 17 y 22).
**No esta en el repo**: pedirlo a CIEMSA / al equipo y copiarlo en esta carpeta.

## Notas importantes

- **No regenerar el semaforo desde netedit**: al cambiar conexiones netedit reescribe el
  programa. El plan vigente de la simulacion es el de `plans/plan5_ciemsa.add.xml`;
  tras tocar la red correr `python3 plans/build_plan5.py`.
- Plan 5 aplica de lunes a viernes 07:00-16:30 (calendario CIEMSA, jul-2025). Para otras horas
  (17 h = Plan 9, 22 h = Plan 2) hay que cargar el plan correspondiente.
- No modelado: peatonales (G9-G12) ni offset de coordinacion.
