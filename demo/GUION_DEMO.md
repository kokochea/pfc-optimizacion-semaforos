# Guion Paso a Paso para la Reunión con CIEMSA (09:30 hs) y Comandos de Grabación / Demo en Vivo

Este documento contiene:
1. **Los comandos exactos** para abrir y grabar (o mostrar en vivo) las simulaciones de SUMO y la interfaz de Visión Computacional.
2. **La estructura sugerida de 30–40 minutos** para conducir la reunión con los ingenieros de tránsito de CIEMSA (orientada 100 % a resultados viales, sin mostrar código).

---

## PARTE 1 — Preparación hoy (Grabación de respaldo + Conteo manual CV)

### A. Abrir la presentación interactiva HTML
No requiere servidor ni internet. Abrila directo en el navegador:
```bash
xdg-open /home/kokochea/Desktop/UM/Tesis/pfc-optimizacion-semaforos/demo/index.html
```
*(O arrastrá `demo/index.html` a Chrome/Firefox).*

En la **Pestaña 5 (Aforo Automático por Cámara CV)** tenés la tabla editable donde ya están cargados los conteos automáticos del sistema para el video 57 en dos ventanas (`0–150 s` y `0–300 s`). Cuando termines tu conteo manual de `0–150 s`, tipeá tus números en la columna **Conteo Manual**: el navegador calcula solo la diferencia y el % de exactitud y **lo deja guardado en `localStorage`** para mañana.

---

### B. Comandos para grabar pantalla de SUMO (Comparación Base vs. Optimizado)

> **Atajo nativo de Ubuntu/GNOME para grabar pantalla:** presioná **`Ctrl + Shift + Alt + R`** (o `Impr Pant` -> pestaña Video -> seleccionar ventana). Los videos se guardan en `~/Vídeos/Grabaciones de pantalla/`.

Para que la comparación visual sea impactante y no tengas que esperar los 15 minutos de calentamiento (`0–900 s`), usá estos comandos desde la raíz del repositorio (`/home/kokochea/Desktop/UM/Tesis/pfc-optimizacion-semaforos`), que **arrancan directamente en el segundo `900` (13:00 hs, con tráfico real)** con el mapa satelital de fondo:

#### 1️⃣ Video / Demo 1: Plan 5 CIEMSA con verdes nominales fijos (`50 / 21 / 30 / 30 s`, Ciclo 150 s)
Muestra cómo con 50 s de verde en la Ruta Interbalnearia la cola del acceso Este (`EW_start`) y Oeste (`E1`) no llega a descargar y satura el acceso:
```bash
sumo-gui \
  -n sumo_simulation/network/osm.net.xml \
  -r sumo_simulation/demand/routes.rou.xml \
  -a sumo_simulation/plans/plan5_fijo.add.xml \
  -g sumo_simulation/network/decal/settings.xml \
  --seed 1 --begin 900 --end 4500 --delay 50 --start
```

#### 2️⃣ Video / Demo 2: Escenario B — Optimizado con Webster manteniendo el Ciclo de 150 s (`76 / 17 / 26 / 12 s`)
Muestra cómo, **respetando el ciclo de 150 s de la coordinación arterial**, el reparto de Webster despeja las colas de la Ruta en cada ciclo y baja la demora un **91 %** (de 534 s a 47 s, LOS D):
```bash
sumo-gui \
  -n sumo_simulation/network/osm.net.xml \
  -r sumo_simulation/demand/routes.rou.xml \
  -a sumo_simulation/plans/webster_150.add.xml \
  -g sumo_simulation/network/decal/settings.xml \
  --seed 1 --begin 900 --end 4500 --delay 50 --start
```

#### 3️⃣ Video / Demo 3: Escenario C — Webster Ciclo Óptimo de 129 s (`63 / 15 / 22 / 10 s`)
Muestra el ciclo óptimo para la intersección aislada (ciclos más cortos = menor espera máxima en Horneros y en giros):
```bash
sumo-gui \
  -n sumo_simulation/network/osm.net.xml \
  -r sumo_simulation/demand/routes.rou.xml \
  -a sumo_simulation/plans/webster_libre.add.xml \
  -g sumo_simulation/network/decal/settings.xml \
  --seed 1 --begin 900 --end 4500 --delay 50 --start
```

#### 4️⃣ (Opcional) Correr los escenarios con controlador Coordinado-Actuado en vivo (`A` o `C_act`)
Si en la reunión quieren ver el controlador actuado que devuelve el verde sobrante a la Ruta:
```bash
# Escenario A: Plan 5 coordinado-actuado 150 s (sobrante a Ruta)
python3 sumo_simulation/run.py --escenario A --gui --delay 40

# Escenario C_act: Webster 129 s + actuado (el mejor desempeño global: 41,4 s/veh)
python3 sumo_simulation/run.py --escenario C_act --gui --delay 40
```

> **Tip visual dentro de `sumo-gui`:**
> - En la barra superior, cambiá el desplegable que dice **`Standard`** a **`by waiting time`** (colorea los vehículos de verde a rojo según cuánto llevan esperando en la cola) y para las calles o autos aumentá **`Scale`** a `1.5` si el proyector se ve chico.

---

### C. Comando para levantar la Demo de Visión Computacional (`cv_module`)

En otra terminal:
```bash
cd /home/kokochea/Desktop/UM/Tesis/pfc-optimizacion-semaforos/cv_module
source venv/bin/activate
python ui_server.py --video <RUTA_A_TU_VIDEO_57.mp4>
```
Luego abrí en el navegador: **`http://localhost:8765`**
- Ahí podés mostrar en vivo cómo dibuja las cajas, mantiene el ID en la cola en rojo, sigue las curvas de cada maniobra y suma al contador por maniobra y clase vehicular.

---

## PARTE 2 — Guion sugerido para la reunión (30–40 min)

### Minuto 0–5: Apertura y Enfoque (Pestaña 1: *Resumen Ejecutivo*)
- **Mensaje clave:** *"Tomamos los dos insumos que nos compartieron —el aforo manual de Febrero 2024 y el documento de funcionamiento del Plan 5 de Julio 2025— y construimos tres herramientas conectadas: (1) un sistema de visión computacional para automatizar ese mismo aforo desde cámaras, (2) un gemelo digital calibrado del cruce en SUMO y (3) el módulo de optimización de ciclos y repartos con el método de Webster."*
- Destacar que todo se evaluó en el horario de **13:00 a 14:00 hs** (3.500 veh/h), donde rige el Plan 5 (ciclo 150 s).

### Minuto 5–10: Credibilidad del Modelo (Pestaña 2: *Gemelo Digital y Validación GEH*)
- Antes de hablar de mejoras, mostrarles que **el simulador reproduce exactamente sus datos de campo**:
  - Se modelaron las 12 maniobras del plano de CIEMSA con su porcentaje real de camiones y ómnibus (ej. 23,6 % de pesados viniendo desde Montevideo).
  - Se usaron llegadas aleatorias (Poisson), 15 minutos de calentamiento previos a la hora medida y 10 corridas independientes con distintas semillas siguiendo el estándar de la FHWA.
  - Señalar la tabla de la derecha: **el estadístico GEH da `< 0,7` en las 12 maniobras** (cuando la norma internacional pide `< 5,0`).

### Minuto 10–20: El Hallazgo sobre el Plan 5 y la Optimización con Webster (Pestaña 3 + Videos SUMO)
- Mostrar las **barras de colores de reparto del ciclo**:
  - *"Cuando miramos la tabla del Plan 5, la fase principal S1 (recto por Ruta Interbalnearia) tiene un verde máximo de 50 s sobre 150 s, mientras que S3 y S4 tienen 30 s cada una. Pero a las 13 hs la Ruta trae 1.450 veh/h del Este y 1.090 del Oeste con ~20 % de pesados."*
  - *"Con 50 s de verde fijo (`A_fijo`) o si S3 y S4 duran 30 s fijos por el cruce peatonal (`A_pasivo`), la Ruta supera su capacidad y se forma una cola permanente (demora > 340 s, Nivel de Servicio F)."* → **Acá mostrás 20 segundos del Video 1 vs. Video 2 de SUMO.**
- Explicar por qué trajimos **tres escenarios de optimización** (y no uno solo):
  1. **Escenario B (Webster con ciclo fijo de 150 s — `76 / 17 / 26 / 12 s`):** *"Sabemos que el ciclo de 150 s viene dado por la coordinación con el resto del corredor. Por eso calculamos primero el óptimo de Webster **manteniendo fijo el ciclo de 150 s** y respetando sus verdes mínimos de la Tabla 1-8. Solo redistribuyendo los verdes, la demora cae a **47,4 s/veh (LOS D)**, eliminando la saturación de la Ruta."*
  2. **Escenario C (Webster ciclo óptimo libre de 129 s — `63 / 15 / 22 / 10 s`):** *"Si el cruce pudiera operar a su ciclo óptimo aislado, Webster da 129 s (46,4 s/veh)."*
  3. **Escenario A vs. `C_act` (El efecto de la actuación):** *"También modelamos qué pasa si el controlador es coordinado-actuado y todo el verde que sobra cuando cortan S2, S3 y S4 se le devuelve a la Ruta (`A`). Y curiosamente, los verdes promedio que terminan ocurriendo solos en `A` (`80 / 17 / 23 / 11 s`) son casi idénticos a los que calcula Webster en `B` (`76 / 17 / 26 / 12 s`). Cuando además combinamos el ciclo y repartos de Webster con actuación (`C_act`), logramos la menor demora de todas: **41,4 s/veh**."*

### Minuto 20–25: Desglose por Acceso y Aforo con Cámara (Pestañas 4 y 5 + Video CV)
- En la **Pestaña 4**, hacer clic entre `A_pasivo`, `B` y `C_act` para que vean cómo cambia el Nivel de Servicio acceso por acceso, y mencionar que se diseñó con el Factor de Hora Pico ($\text{PHF} = 0,971$) para que el plan sea más estable ante ráfagas.
- Pasar a la **Pestaña 5 (Visión Computacional)** y mostrar la interfaz o grabación del CV:
  - *"Como vimos que el aforo que usamos era manual y de febrero de 2024, desarrollamos este módulo que toma video de una cámara fija, sigue cada vehículo incluso cuando frena en el semáforo en rojo, lo asigna a una de las curvas de maniobra y exporta automáticamente el Excel con el mismo formato que usa CIEMSA."*
  - Mostrar la tabla comparativa contra tu conteo manual.

### Minuto 25–35: Próximo Paso (Mamdani ante Incidentes) y Cierre con Preguntas (Pestañas 6 y 7)
- En la **Pestaña 6**, presentar en 2 minutos cómo va a funcionar el controlador difuso **Mamdani ciclo a ciclo**:
  - *"Webster es ideal para la demanda normal, pero si hay un choque o un camión roto que deja un solo carril en la Ruta, el plan fijo no se entera. Nuestra siguiente etapa —que ya está diseñada— ajusta los verdes al final de cada ciclo mirando la cola residual que quedó sin cruzar al ponerse en amarillo, sin romper el ciclo de coordinación."*
- Terminar en la **Pestaña 7 (*Puntos a Validar con CIEMSA*)** para abrir la conversación con ellos sobre las 7 preguntas (especialmente cómo maneja hoy el controlador el verde sobrante y si podemos acceder a un clip de video de la intersección).

