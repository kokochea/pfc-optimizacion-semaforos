# Datos de CIEMSA (`data/ciemsa/`)

En esta carpeta se ubica la planilla original de aforo manual provista por el sponsor (CIEMSA):

- `Conteo Feb2024 - Ruta Interbalnearia y Camino de los Horneros.xlsx`

Por tratarse de información del sponsor, los archivos `.xlsx` dentro de `data/ciemsa/` están excluidos del control de versiones en `.gitignore`. Para regenerar la demanda de simulación (`python3 sumo_simulation/tools/build_demand.py`) o correr la suite de experimentos (`python3 sumo_simulation/experiments.py`), asegurarse de copiar el archivo en esta ruta.

