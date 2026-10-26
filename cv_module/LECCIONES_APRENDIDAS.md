# Lecciones aprendidas: aforo por maniobra con visión computacional

Prueba de concepto sobre el video 57 del AI City Challenge 2021 (track 4, train): intersección
semaforizada, cámara fija elevada, 800×410 a 30 fps, ~15 min, de día con nieve. Hardware: notebook
sin GPU (CPU de 16 núcleos, 30 GB de RAM), Python 3.14.

Este documento junta lo que funcionó, lo que no y por qué, para aplicarlo a un video de CIEMSA o a
otro video del AI City Challenge. Los detalles de uso están en `README.md`.

---

## 1. Resumen en 10 puntos

1. **Elegir bien el video ahorra más que cualquier ajuste.** El track 4 de AI City (anomalías) es
   casi todo autopista; solo el video 57 tiene una intersección semaforizada.
2. **No contar "tracks": contar trayectorias asignadas a una maniobra.** Contar IDs del tracker
   infla el conteo ~3× (parpadeos, cambios de ID, cambios de clase).
3. **Asignar la maniobra con curvas modelo, no con pares de zonas.** Funciona aunque la trayectoria
   esté cortada; con zonas, un auto que pierde la entrada o la salida no se cuenta.
4. **Medir distancias en "tamaños de auto"** (diagonal de la caja), no en píxeles: la perspectiva
   hace que un carril mida 20 px al fondo y 80 px adelante.
5. **Contar en la salida, decidir la maniobra con toda la trayectoria.** Evita dobles conteos.
6. **No decidir con trayectorias cortas:** el final de una maniobra puede parecerse al comienzo de
   otra. Exigir que haya recorrido al menos la mitad de la curva antes de contar.
7. **Re-identificación (BoT-SORT + OSNet) es la mejora más rentable del seguimiento:** reduce los
   IDs a la mitad sin perder velocidad.
8. **Restricciones físicas (gating) y reglas de "salió / recién entra"** evitan unir autos distintos.
9. **Los autos detenidos se siguen:** nunca filtrar por velocidad (la cola en rojo es información).
10. **Sin conteo manual de referencia no hay forma de saber si un cambio mejora.** Medirlo siempre.

---

## 2. Entorno e instalación (Python 3.14, sin GPU)

| Problema | Síntoma | Solución |
|---|---|---|
| Ubuntu sin `pip` ni `venv` | `No module named pip` / `ensurepip` | `sudo apt install python3-pip python3-venv` |
| PyTorch con CUDA innecesario | descarga de ~3 GB | `pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu` |
| `ultralytics` instala `opencv-python` y choca con `opencv-python-headless` | `VideoCapture(...).isOpened()` da `False` aunque el archivo exista | desinstalar `opencv-python` y reinstalar solo headless |
| BoxMOT fija `numpy==1.26.4` (no existe para 3.14) | falla compilando numpy | `pip install --no-deps boxmot==12.0.2` + sus dependencias a mano (ver README) |
| CLIP-ReID necesita además el CLIP base de OpenAI | error de red al cargar `clip_veri.pt` | se baja solo (~350 MB a `~/.cache/clip`) si hay red |
| Descargas desde Google Drive fallan intermitentemente | `Network is unreachable` hacia `googleusercontent.com` | bajar el archivo desde el navegador y copiarlo a `weights/` |
| El archivo de video "desaparece" | `isOpened()` `False` | verificar la ruta antes de culpar a OpenCV (se había movido) |

Al copiar un `.pth` bajado de internet, cargarlo con `torch.load(..., weights_only=True)`: no ejecuta
código del archivo.

---

## 3. Elegir el video

Checklist antes de invertir tiempo:

- [ ] Intersección **semaforizada** con los cabezales en cuadro (permite leer las fases).
- [ ] Cámara **fija y elevada**, donde se vean entradas **y** salidas.
- [ ] Muchas maniobras visibles y **volumen suficiente** (con 1–4 autos por maniobra cada 5 min,
      un solo error es un 25–100 % de error).
- [ ] Resolución ≥ 1280×720 (con 800×410 los autos lejanos no se detectan).
- [ ] De día, poca oclusión por camiones.
- [ ] **Licencia o permiso** para mostrarlo (AI City tiene acuerdo de licencia; video de CIEMSA
      requiere su autorización, sobre todo si se sube a servicios en la nube).

Herramienta útil: una **hoja de contactos** (un fotograma por video) para revisar 100+ videos en
segundos.

---

## 4. Detección (YOLO)

| Configuración | Trayectorias clasificables (0–150 s) | Velocidad |
|---|---|---|
| YOLOv8n a 640 px | **73 %** | ~22–38 fps |
| YOLOv8n a 960 px | 61 % | ~19 fps |
| YOLOv8s a 960 px | (más tracks espurios) | ~8 fps |

- Más resolución **no** mejoró: generó más detecciones intermitentes de autos lejanos, que
  fragmentan el seguimiento.
- Una **máscara ROI** que excluya la zona lejana reduce ruido.
- **Clases:** YOLO entrenado en COCO confunde SUVs con camiones y no distingue camión liviano de
  pesado (T1/T2 del conteo de CIEMSA). La clase de una detección suelta cambia entre fotogramas:
  usar **votación por trayectoria**. Para separar T1/T2 hay que **afinar el detector** con
  fotogramas etiquetados de la cámara real.

---

## 5. Seguimiento y re-identificación

Medido en 0–150 s del video 57:

| Tracker | IDs del tracker | Reconexiones que tuvimos que hacer | Velocidad |
|---|---|---|---|
| ByteTrack ajustado | 109 | 36 | ~10 fps* |
| **BoT-SORT + OSNet** (pesos de personas) | **53** | **2** | ~13 fps* |
| BoT-SORT + CLIP-ReID VeRi (pesos de vehículos) | (pendiente) | | ~260 ms/fotograma |

\* con la máquina cargada por otras corridas; sin carga, ByteTrack va a ~24 fps.

- La re-identificación con **OSNet** ayuda mucho aunque esté entrenada con **personas** (MSMT17).
- **CLIP-ReID VeRi** (vehículos) es más precisa pero ~20× más lenta en CPU: **solo offline**, o con GPU.
- Un **histograma de color** como "huella" es débil: dos autos grises son idénticos para él.
- Dar más memoria al tracker (`track_buffer` 90) ayuda con autos detenidos y oclusiones cortas.

---

## 6. Restricciones físicas y costura de fragmentos

- **Gating:** cortar un ID si salta más de ~½ diagonal del auto por fotograma, si da marcha atrás o
  si su caja cambia de tamaño más de 2.5×. Detecta los cambios de ID entre autos.
- **Costura:** un ID nuevo se une a uno perdido si aparece donde debería estar (posición predicha
  por su velocidad), en la misma dirección, con tamaño y huella similares.
- **Radios relativos al tamaño del auto**, no en píxeles. Un radio fijo de 180 px unía autos
  distintos en las colas.
- Lo que veíamos en la interfaz como "la línea salta de un auto a otro" era justamente esto.

---

## 7. Conteo por maniobra

**Zonas (entrada → salida):** simple, pero pierde los autos con trayectoria cortada.

**Curvas modelo (lo que usamos):**
- Una curva por maniobra, dibujada **por el centro del carril y en el sentido de circulación**.
  Un primer borrador se puede obtener promediando (mediana) trayectorias reales ya clasificadas.
  Con una sola trayectoria de ejemplo (M5) la curva sale mala: corregirla a mano.
- Puntaje = distancia media normalizada por el tamaño del auto + penalización por la parte de la
  curva que **no** recorrió. Sin esta penalización, dos maniobras que comparten un tramo (M4 y M5)
  quedan "ambiguas".
- Umbrales en "tamaños de auto": un umbral fijo de 30 px rechazaba a casi todos los autos de M2,
  que usan 2–3 carriles cerca de la cámara.

**Cuándo contar:**
- **En la salida** (último 15 % de la curva), con la maniobra decidida por toda la trayectoria.
  Contar al terminar cada fragmento producía dobles conteos.
- **Solo si recorrió al menos la mitad de la curva.** Caso real: los autos de M5 arrancan
  moviéndose por el tramo final de M2, y con 1.5 s de recorrido se contaban como M2. Si no llega a
  la mitad, se decide al perder el auto, con todo el recorrido.

**Unión retrospectiva en vivo:** al llegar a la salida, buscar fragmentos perdidos en los 8 s
previos, compatibles en geometría + tiempo + huella, y decidir la maniobra con el recorrido completo.

---

## 8. Aforo offline

- Primera pasada guardando todos los fragmentos (con caché: los ajustes de unión y conteo se
  prueban en segundos con `--reusar`).
- **Unión global con asignación húngara.** La versión ingenua **empeoró** el conteo: unía un auto
  que salía de cuadro con otro que entraba por el mismo lugar (M2 sale por donde entran M3 y M4).
  Reglas necesarias:
  - un fragmento que ya llegó a la salida de una curva no tiene continuación;
  - uno que empieza en una entrada no tiene antecesor;
  - la trayectoria combinada tiene que parecerse a una curva sin ambigüedad.
- Con OSNet, offline y en vivo dan prácticamente lo mismo (no quedan uniones legítimas). El
  offline rinde cuando se usa la huella de vehículos (CLIP-ReID), que es lenta para ir en vivo.
- Salida directa al formato del Excel de CIEMSA (bloques de 15 min × maniobra).

---

## 9. Validación

- **Métricas indirectas** útiles mientras no hay referencia: cantidad de IDs del tracker (menos =
  menos cortes), trayectorias sin asignar, ambiguas y que no llegan a la salida.
- **No reemplazan un conteo manual.** Contar a mano un tramo (5–15 min) por maniobra y clase, y si
  se puede anotar el segundo de salida de cada vehículo, para comparar vehículo a vehículo.
- Al contar a mano en la interfaz, **apagar las capas** (cajas, etiquetas) para no sesgarse.
- Una observación humana simple ya sirvió: "M5 tiene al menos 3 autos" destapó el error de la
  sección 7.

---

## 10. Checklist para un video nuevo (CIEMSA u otro de AI City)

1. Revisar el video con el checklist de la sección 3 y confirmar licencia o permiso.
2. Crear `configs/<video>.json` copiando el de `video57.json`.
3. Levantar la interfaz (`ui_server.py --video ... --config ...`):
   - dibujar la **máscara ROI** (excluir zonas lejanas o sin interés);
   - definir las maniobras con la **numeración del sponsor** (para CIEMSA: el plano de maniobras);
   - dibujar las **curvas modelo** por el centro del carril y en el sentido correcto.
4. Correr unos minutos y revisar visualmente: cortes de ID, saltos entre autos, autos sin contar.
5. Hacer el **conteo manual** de referencia de un tramo.
6. Ajustar parámetros en el JSON (`gating`, `stitch`, `link`, `counting`) comparando contra la
   referencia, de a un cambio por vez.
7. Aforo final con `count_offline.py` (idealmente con `--reid clip_veri.pt` y GPU).
8. Si las clases importan (T1/T2): etiquetar 300–1000 fotogramas de esa cámara y afinar YOLO en una
   GPU (Colab/Kaggle), separando entrenamiento y validación **por tramos de tiempo**.

---

## 11. Validación contra conteo manual (video 57, primeros 318 s)

| Maniobra | Conteo Manual | Conteo CV Automático | Diferencia | Exactitud |
|---|---:|---:|---:|---:|
| **M1** | 5 | 5 | 0 | **100,0 %** |
| **M2** | 56 | 52 | -4 | **92,9 %** |
| **M3** | 5 | 4 | -1 | **80,0 %** |
| **M4** | 46 | 39 | -7 | **84,8 %** |
| **M5** | 5 | 4 | -1 | **80,0 %** |
| **Total** | **117** | **104** | **-13** | **88,9 %** |

---

## 12. Pendientes y límites conocidos

- Comparación offline con CLIP-ReID VeRi sobre los 15 min.
- Homografía (píxeles → metros) para velocidades y colas en metros; para CIEMSA se puede usar el
  plano a escala 1:500.
- Afinar el detector con clases de CIEMSA (moto, auto, bus, camión liviano, camión pesado).
- Sin GPU: en vivo solo con OSNet; CLIP-ReID solo offline (más de una hora para 15 min de video).
