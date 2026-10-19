# cv_module

Visión computacional para estimar el **aforo por maniobra** a partir de video de cámaras de
tránsito: detección + seguimiento con re-identificación + asignación de cada vehículo a una
maniobra, con salida en el formato del conteo manual de CIEMSA.

Lo que funcionó, lo que no y por qué está en [LECCIONES_APRENDIDAS.md](LECCIONES_APRENDIDAS.md).

## Archivos

| Archivo | Qué es |
|---|---|
| `maneuver_counter.py` | Núcleo: detección, seguimiento, restricciones físicas, costura, conteo por maniobra |
| `ui_server.py` + `ui/index.html` | Interfaz web local: ver el procesamiento y editar ROI, zonas y curvas |
| `count_offline.py` | Aforo de un video grabado completo → Excel con formato CIEMSA |
| `configs/video57.json` | Configuración del video 57 de AI City (ROI, zonas, maniobras y curvas, parámetros) |
| `trackers/bytetrack_tuned.yaml` | ByteTrack ajustado (solo se usa si la config no tiene la clave `boxmot`) |
| `weights/`, `salidas_offline/` | Pesos de re-identificación y salidas (no se versionan) |

## Setup

```bash
sudo apt install -y python3-venv          # una sola vez
cd cv_module
python3 -m venv venv
source venv/bin/activate

# PyTorch solo CPU (sin GPU). Con GPU NVIDIA: pip install torch torchvision
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt

# ultralytics instala opencv-python y choca con la variante headless: dejar solo headless
pip uninstall -y opencv-python
pip install --force-reinstall opencv-python-headless

# re-identificacion (BoxMOT): sin dependencias, porque fija numpy==1.26 (no existe para Python 3.14)
pip install --no-deps boxmot==12.0.2
pip install filterpy ftfy gdown gitpython lapx loguru pandas pyyaml regex scikit-learn yacs

python -c "import cv2, torch, ultralytics, boxmot; print(cv2.__version__, torch.__version__, ultralytics.__version__)"
```

- Síntoma del conflicto de OpenCV: `cv2.VideoCapture(...).isOpened()` devuelve `False` aunque el
  archivo exista.
- Pesos de re-identificación en `weights/`: `osnet_x0_25_msmt17.pt` se descarga solo.
  `clip_veri.pt` (CLIP-ReID entrenado en VeRi-776, vehículos, ~500 MB) hay que bajarlo a mano; la
  primera vez descarga además el CLIP base de OpenAI (~350 MB a `~/.cache/clip`).

## Interfaz web

```bash
python ui_server.py --video ~/Desktop/UM/Tesis/57.mp4      # abrir http://localhost:8765
```

- **Video en vivo:** el video anotado (cajas, `#id clase`, trayectorias, curvas, ROI) con
  contadores por maniobra y clase, estadísticas del seguimiento y eventos. Controles: reproducir,
  pausa, reiniciar desde/hasta un segundo, velocidad y capas visibles.
- **Editar zonas y maniobras:** sobre un fotograma se dibuja la **máscara ROI** (se ignoran las
  detecciones fuera de ella) y la **curva modelo** de cada maniobra (botón ✎): clic a lo largo del
  centro del carril, **desde la entrada hasta la salida** (el sentido importa), doble clic para
  terminar. «Guardar y aplicar» escribe el JSON; después, ⟲ Reiniciar en «Video en vivo».
- Etiquetas: `~n` = veces que se reconectó la trayectoria; `Mx` = maniobra ya contada.

## Cómo se cuenta

1. **Detección y seguimiento:** YOLOv8n a 640 px + BoT-SORT con re-identificación (BoxMOT, clave
   `boxmot` del JSON; por defecto OSNet). Sin esa clave se usa ByteTrack (clave `tracker`).
2. **Restricciones físicas (`gating`):** si un ID salta a una posición imposible (más de ~½ diagonal
   del auto por fotograma), da marcha atrás o cambia bruscamente de tamaño, se corta: es otro vehículo.
3. **Costura (`stitch`):** si el tracker pierde un auto y aparece un ID nuevo donde debería estar
   (posición predicha, misma dirección, tamaño y huella similares), se reconecta.
4. **Maniobra por curva modelo (`counting`):** la trayectoria se compara con cada curva; puntaje =
   distancia media en *tamaños de auto* (no depende de la perspectiva) + penalización por la parte
   de la curva que no recorrió. Si dos curvas empatan, queda "ambiguo" y no se cuenta.
5. **Conteo en la salida:** se cuenta cuando el auto llega al último 15 % de su curva, y solo si ya
   recorrió al menos la mitad; si no, se decide cuando se lo pierde, con todo el recorrido.
6. **Unión retrospectiva (`link`):** al llegar a la salida, se buscan fragmentos perdidos en los 8 s
   previos compatibles en geometría, tiempo y huella, y se unen antes de decidir la maniobra.
7. **Los vehículos detenidos (cola en rojo) se siguen igual**: no hay filtro de velocidad mínima.
8. La clase final es por votación a lo largo de la trayectoria.

Alternativa más simple: `"counting": {"method": "zones"}` cuenta por par zona de entrada → zona de
salida (campos `from` / `to` de cada maniobra). Pierde los autos con trayectoria cortada.

## Aforo offline (video grabado → Excel con formato CIEMSA)

```bash
python count_offline.py --video ~/Desktop/UM/Tesis/57.mp4 --hora-inicio 13:00
python count_offline.py --video ... --desde 0 --hasta 300          # solo un tramo
python count_offline.py --video ... --reid clip_veri.pt            # huella de vehículos (lento en CPU)
python count_offline.py --video ... --reusar                       # reusa la detección, recalcula unión y conteo
```

1. **Primera pasada:** detección + seguimiento + re-identificación; se guardan todos los fragmentos
   (caché en `salidas_offline/`).
2. **Unión global** (asignación húngara) con todo el video a la vista. No se une un fragmento que ya
   llegó a la salida de una curva, ni uno que empieza en una entrada, y la trayectoria combinada
   tiene que parecerse a una curva.
3. **Conteo** por curva modelo y regla de salida. Salidas: `aforo_<video>.xlsx` (bloques de 15 min ×
   maniobra) y `eventos_<video>.csv` (un vehículo por fila).

Requiere curvas modelo en la config. Los camiones van todos a la columna T1: YOLO (COCO) no
distingue camión liviano de pesado.

## Velocidad (CPU sin GPU, 16 núcleos, video 800×410 a 15 fps efectivos)

| Configuración | Velocidad aprox. |
|---|---|
| YOLOv8n + ByteTrack | ~24 fps (tiempo real) |
| YOLOv8n + BoT-SORT + OSNet (predeterminado) | ~13–23 fps |
| YOLOv8n + BoT-SORT + CLIP-ReID VeRi | ~260 ms por fotograma con 4 autos: solo offline |

Con GPU todo es entre 10 y 30 veces más rápido.

## Videos

No se versionan (`*.mp4` en `.gitignore`). Se usan localmente, por ejemplo el video 57 del AI City
Challenge 2021 (track 4). Revisar su licencia antes de mostrarlos fuera del equipo, y pedir permiso
a CIEMSA para usar o subir su video.

Limitaciones conocidas: YOLO confunde SUVs con camiones y no detecta autos muy lejanos.
