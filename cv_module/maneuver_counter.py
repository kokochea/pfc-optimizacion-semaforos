"""
Nucleo de deteccion, seguimiento y conteo por maniobra.

Flujo por fotograma:
  1. YOLO detecta vehiculos y un tracker los sigue: BoT-SORT con re-identificacion (BoxMOT, clave
     "boxmot" del JSON) o, si esa clave no esta, ByteTrack de ultralytics (clave "tracker").
  2. Se descartan detecciones fuera de la mascara ROI (si hay una).
  3. Restricciones fisicas ("gating"): si el ID del tracker salta a una posicion imposible
     (demasiado rapido, marcha atras, cambio brusco de tamano), se corta: es otro vehiculo.
  4. Costura: si el tracker pierde un auto y crea un ID nuevo cerca, poco despues, en la
     misma direccion, con tamano y huella (o color) similares, se une al track anterior.
  5. Conteo, segun cfg["counting"]["method"]:
       - "paths" (por defecto): la maniobra la decide la curva modelo mas parecida a toda la
         trayectoria; el conteo se dispara al llegar al tramo final (salida) de esa curva.
       - "zones": par zona de entrada -> zona de salida.
  6. Union retrospectiva: al llegar a la salida, se buscan fragmentos perdidos en los segundos
     previos compatibles (geometria + tiempo + huella) y se unen antes de decidir la maniobra.
  7. La clase final de cada vehiculo es por votacion a lo largo de su trayectoria.

Los vehiculos detenidos (cola en rojo) se siguen igual: no hay filtros de velocidad minima.
"""
import collections
import json
import os
import time

import cv2
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Clases COCO relevantes -> nombre
CLASSES = {2: "auto", 3: "moto", 5: "bus", 7: "camion"}
VEHICLE_IDS = list(CLASSES)

ZONE_COLORS = [
    (0, 200, 255), (255, 120, 0), (0, 220, 0), (0, 0, 255), (255, 255, 0),
    (0, 128, 255), (255, 0, 255), (200, 200, 0), (120, 255, 120), (255, 160, 200),
]
PATH_COLORS = [(0, 255, 255), (255, 0, 255), (0, 255, 0), (255, 128, 0), (0, 128, 255), (255, 255, 255)]

DEFAULTS = {
    "gating": {"max_step_diag": 0.5, "max_area_ratio": 2.5, "reverse_cos": -0.3},
    "stitch": {"max_gap_s": 5.0, "radius_diag": 0.6, "radius_per_frame_diag": 0.25, "max_radius_diag": 2.5,
               "min_dir_cos": 0.3, "max_area_ratio": 2.0, "corr_min": 0.5},
    # Union retrospectiva (y criterio comun de compatibilidad entre fragmentos)
    "link": {"window_s": 8.0, "max_dist_diag": 2.0, "dist_per_frame_diag": 0.15, "max_area_ratio": 2.2,
             "min_dir_cos": 0.0, "app_min": 0.5, "app_weight": 1.0, "max_score": 1.6, "max_chain": 3},
    # Distancias en "tamanos de auto" (diagonal de la caja): asi el umbral no depende de la perspectiva.
    "counting": {"method": "paths", "max_dist_diag": 1.0, "max_p90_diag": 1.6, "min_coverage": 0.25,
                 "coverage_weight": 1.0, "ambiguity": 0.15, "min_len_px": 60, "exit_s": 0.85,
                 "exit_min_coverage": 0.5},
}


def maneuver_order(maneuvers):
    """Numeros de maniobra en orden numerico ("2" antes que "10")."""
    return sorted(maneuvers, key=lambda k: (not k.isdigit(), int(k) if k.isdigit() else 0, k))


def load_config(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_config(path, cfg):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def point_in_polygon(pt, polygon):
    return cv2.pointPolygonTest(np.array(polygon, np.float32), (float(pt[0]), float(pt[1])), False) >= 0


def resample(points, n):
    """Remuestrea una polilinea a n puntos equiespaciados por longitud de arco (columnas x, y, ...)."""
    p = np.asarray(points, float)
    if len(p) < 2:
        return np.repeat(p[:1], n, 0)
    seg = np.hypot(*np.diff(p[:, :2], axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    if cum[-1] == 0:
        return np.repeat(p[:1], n, 0)
    t = np.linspace(0, cum[-1], n)
    return np.stack([np.interp(t, cum, p[:, k]) for k in range(p.shape[1])], axis=1)


class PathTemplate:
    """Curva modelo de una maniobra, densamente muestreada para proyectar puntos."""

    def __init__(self, num, points, dense=300):
        self.num = num
        self.p = resample(points, dense)
        self.s = np.linspace(0.0, 1.0, dense)

    def project(self, pts):
        d = np.hypot(pts[:, None, 0] - self.p[None, :, 0], pts[:, None, 1] - self.p[None, :, 1])
        i = d.argmin(1)
        return d[np.arange(len(pts)), i], self.s[i]


class Track:
    """Estado de un vehiculo (id canonico propio, independiente de los ids del tracker)."""

    def __init__(self, tid, frame, color_hist, box):
        self.tid = tid
        self.first_f = frame
        self.last_f = frame
        self.points = []            # [(frame, x, y, diag)] trayectoria completa; diag = tamano del auto en px
        self.votes = collections.Counter()
        self.hist = color_hist
        self.box = box
        self.visits = []            # [(zona, frame)]
        self.cur_zone = None
        self.counted = set()
        self.stitched = 0
        self.done = False           # zones: ya completo una maniobra
        self.finalized = False      # paths: ya se evaluo
        self.result = None          # paths: numero de maniobra / "sin asignar" / "sin salida" / "unido"
        self.feat = None            # huella visual (embedding normalizado de la re-identificacion)
        self.used = False           # fue absorbido por otro track en una union retrospectiva
        self.linked_back = False

    @property
    def cls(self):
        return self.votes.most_common(1)[0][0] if self.votes else 2

    @property
    def diag(self):
        x1, y1, x2, y2 = self.box
        return max(float(np.hypot(x2 - x1, y2 - y1)), 8.0)

    @property
    def area(self):
        x1, y1, x2, y2 = self.box
        return max((x2 - x1) * (y2 - y1), 1.0)

    def velocity(self):
        if len(self.points) < 2:
            return 0.0, 0.0
        pts = self.points[-6:]
        df = max(pts[-1][0] - pts[0][0], 1)
        return (pts[-1][1] - pts[0][1]) / df, (pts[-1][2] - pts[0][2]) / df


def box_area(box):
    return max((box[2] - box[0]) * (box[3] - box[1]), 1.0)


class ManeuverCounter:
    def __init__(self, cfg, video_path, base_dir=BASE_DIR, collect_only=False):
        self.cfg = cfg
        self.collect_only = collect_only      # offline: solo seguir y guardar fragmentos, sin contar
        self.base_dir = base_dir
        self.video_path = self._resolve_video(video_path)
        self.cap = cv2.VideoCapture(self.video_path)
        if not self.cap.isOpened():
            raise FileNotFoundError(f"El archivo existe pero OpenCV no pudo abrir el video: {self.video_path}")
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.n_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.model = None
        self.overlays = {"zones": True, "paths": True, "trails": True, "ids": True, "boxes": True, "roi": True}
        self.reset(0.0)

    def _resolve_video(self, video_path):
        p = os.path.expanduser(video_path or "57.mp4")
        if os.path.isfile(p):
            return os.path.abspath(p)
        name = os.path.basename(p) or "57.mp4"
        home = os.path.expanduser("~")
        candidates = [
            os.path.join(self.base_dir, name),
            os.path.join(os.path.dirname(self.base_dir), name),
            os.path.join(home, "Desktop", "UM", "Tesis", name),
            os.path.join(home, "Documents", "UM", "Tesis", name),
            os.path.join(home, "Desktop", name),
            os.path.join(home, "Downloads", name),
            os.path.join(home, "Documents", name),
            os.path.join(home, "Videos", name),
        ]
        for c in candidates:
            if os.path.isfile(c):
                print(f"[cv_module] Video encontrado en: {c}")
                return c
        # Busqueda rapida en subcarpetas de Desktop, Documents y Downloads (hasta nivel 3)
        for root_dir in (os.path.join(home, "Desktop"), os.path.join(home, "Documents"), os.path.join(home, "Downloads"), os.path.join(home, "Videos")):
            if not os.path.isdir(root_dir):
                continue
            for r, dirs, files in os.walk(root_dir):
                if name in files:
                    found = os.path.join(r, name)
                    print(f"[cv_module] Video encontrado en: {found}")
                    return found
                if r[len(root_dir):].count(os.sep) >= 3:
                    dirs[:] = []
        raise FileNotFoundError(
            f"No se encontro el archivo de video '{video_path}'. "
            f"Pasale la ruta real con: --video /ruta/al/{name}"
        )

    def par(self, section, key):
        return self.cfg.get(section, {}).get(key, DEFAULTS[section][key])

    # ------------------------------------------------------------------ estado
    def reset(self, t0=0.0):
        from ultralytics import YOLO  # import tardio: arranca mas rapido la interfaz

        mpath = self.cfg.get("model", "yolov8n.pt")
        if not os.path.isabs(mpath) and os.path.isfile(os.path.join(self.base_dir, mpath)):
            mpath = os.path.join(self.base_dir, mpath)
        self.model = YOLO(mpath)  # modelo nuevo = tracker limpio
        self.boxmot = self._make_boxmot()
        self.stride = int(self.cfg.get("stride", 2))
        self.frame_idx = int(t0 * self.fps)
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, self.frame_idx)
        self.tracks = {}
        self.alias = {}                      # id crudo del tracker -> id canonico
        self.next_id = 1
        self.events = []
        self.counts = collections.defaultdict(collections.Counter)   # maniobra -> clase -> n
        self.stats = collections.Counter()   # cosidos, cortes, uniones, sin asignar, ambiguo, sin salida
        self.raw_ids_seen = set()
        self.proc_fps = 0.0
        self.active_ids = set()
        self._feats = {}
        self._t_last = time.time()
        self._build_layers()

    def reload_config(self, cfg):
        self.cfg = cfg
        self._build_layers()

    def _build_layers(self):
        self.zone_order = list(self.cfg.get("zones", {}))
        layer = np.zeros((self.height, self.width, 3), np.uint8)
        for i, name in enumerate(self.zone_order):
            cv2.fillPoly(layer, [np.array(self.cfg["zones"][name]["polygon"], np.int32)], ZONE_COLORS[i % len(ZONE_COLORS)])
        self.zone_layer = layer
        mans = self.cfg.get("maneuvers", {})
        self.templates = [PathTemplate(n, mans[n]["path"]) for n in maneuver_order(mans) if len(mans[n].get("path") or []) >= 2]

    @property
    def method(self):
        return self.par("counting", "method") if self.templates else "zones"

    def zone_color(self, name):
        return ZONE_COLORS[self.zone_order.index(name) % len(ZONE_COLORS)]

    @property
    def time_s(self):
        return self.frame_idx / self.fps

    def _new_track(self, fno, hist, box):
        t = Track(self.next_id, fno, hist, box)
        self.tracks[t.tid] = t
        self.next_id += 1
        return t

    # ------------------------------------------------------------------ geometria
    def zone_of(self, pt):
        for name in self.zone_order:
            if point_in_polygon(pt, self.cfg["zones"][name]["polygon"]):
                return name
        return None

    def in_roi(self, pt):
        roi = self.cfg.get("roi")
        return True if not roi else point_in_polygon(pt, roi)

    @staticmethod
    def color_hist(frame, box):
        x1, y1, x2, y2 = [int(v) for v in box]
        x1, y1 = max(x1, 0), max(y1, 0)
        crop = frame[y1:y2, x1:x2]
        if crop.shape[0] < 6 or crop.shape[1] < 6:
            return None
        hsv = cv2.cvtColor(cv2.resize(crop, (16, 16)), cv2.COLOR_BGR2HSV)
        h = cv2.calcHist([hsv], [0, 1], None, [16, 8], [0, 180, 0, 256])
        return cv2.normalize(h, h).flatten()

    # ------------------------------------------------------------------ 1. restricciones fisicas
    def _implausible(self, t, pos, box, fno):
        """Motivo ("velocidad", "tamano", "direccion") si seguir a este track con esta deteccion es
        fisicamente imposible (ID switch), o None si es plausible."""
        gap = max(fno - t.last_f, 1)
        lx, ly = t.points[-1][1], t.points[-1][2]
        dx, dy = pos[0] - lx, pos[1] - ly
        disp = float(np.hypot(dx, dy))
        if disp > self.par("gating", "max_step_diag") * t.diag * gap + 0.5 * t.diag:
            return "velocidad"
        ratio = box_area(box) / t.area
        mx = self.par("gating", "max_area_ratio")
        if ratio > mx or ratio < 1 / mx:
            return "tamano"
        vx, vy = t.velocity()
        speed = float(np.hypot(vx, vy))
        if speed > 1.0 and disp > 0.5 * t.diag:
            cos = (vx * dx + vy * dy) / (speed * disp)
            if cos < self.par("gating", "reverse_cos"):
                return "direccion"
        return None

    # ------------------------------------------------------------------ 2. costura
    def _try_stitch(self, pos, box, hist, fno, feat=None):
        """Une un ID nuevo del tracker a un track perdido compatible en espacio, tiempo, direccion y aspecto."""
        max_gap = int(self.par("stitch", "max_gap_s") * self.fps / self.stride)
        best, best_score = None, 1e9
        for t in self.tracks.values():
            gap = fno - t.last_f
            if t.done or t.finalized or gap <= 1 or gap > max_gap or len(t.points) < 2:
                continue
            vx, vy = t.velocity()
            lx, ly = t.points[-1][1], t.points[-1][2]
            px, py = lx + vx * gap, ly + vy * gap
            d = float(np.hypot(pos[0] - px, pos[1] - py))
            radius = min(self.par("stitch", "radius_diag") * t.diag + self.par("stitch", "radius_per_frame_diag") * t.diag * gap,
                         self.par("stitch", "max_radius_diag") * t.diag)
            if d > radius:
                continue
            ratio = box_area(box) / t.area
            mx = self.par("stitch", "max_area_ratio")
            if ratio > mx or ratio < 1 / mx:
                continue
            speed, mdx, mdy = float(np.hypot(vx, vy)), pos[0] - lx, pos[1] - ly
            mdisp = float(np.hypot(mdx, mdy))
            if speed > 1.0 and mdisp > 0.3 * t.diag and (vx * mdx + vy * mdy) / (speed * mdisp) < self.par("stitch", "min_dir_cos"):
                continue
            corr = 1.0
            if feat is not None and t.feat is not None:
                corr = float(np.dot(t.feat, feat))     # similitud de huella (coseno)
                if corr < self.par("link", "app_min"):
                    continue
            elif hist is not None and t.hist is not None:
                corr = float(cv2.compareHist(t.hist.astype("float32"), hist.astype("float32"), cv2.HISTCMP_CORREL))
                if corr < self.par("stitch", "corr_min"):
                    continue
            score = d / radius + (1.0 - corr)
            if score < best_score:
                best, best_score = t, score
        return best

    # ------------------------------------------------------------------ un paso
    def step(self):
        """Procesa el siguiente fotograma muestreado. Devuelve el fotograma anotado o None al terminar."""
        ok, frame = self.cap.read()
        if not ok:
            self.finalize_all()
            return None
        self.frame_idx += 1
        for _ in range(self.stride - 1):
            if not self.cap.grab():
                break
            self.frame_idx += 1
        fno = self.frame_idx // self.stride

        dets = []
        for rid, box, c, p in self._detect_track(frame):
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            if self.in_roi((cx, cy)):
                dets.append((rid, box, c, p, (cx, cy)))

        active = set()
        shown = []
        for rid, box, c, p, pos in dets:
            self.raw_ids_seen.add(rid)
            t = self.tracks.get(self.alias.get(rid))
            if t is not None and (t.finalized or t.last_f < fno and self._implausible(t, pos, box, fno)):
                if not t.finalized:
                    self.stats["cortes"] += 1        # ID switch detectado: este id ahora es otro vehiculo
                t = None
            if t is None:
                hist = self.color_hist(frame, box)
                t = self._try_stitch(pos, box, hist, fno, self._feats.get(rid))
                if t is not None:
                    t.stitched += 1
                    self.stats["cosidos"] += 1
                else:
                    t = self._new_track(fno, hist, box)
                self.alias[rid] = t.tid
            if t.tid in active:                      # dos detecciones al mismo track: la segunda va aparte
                t = self._new_track(fno, self.color_hist(frame, box), box)
                self.alias[rid] = t.tid
            active.add(t.tid)
            t.last_f = fno
            t.points.append((fno, pos[0], pos[1], float(np.hypot(box[2] - box[0], box[3] - box[1]))))
            t.box = box
            t.votes[c] += p
            f = self._feats.get(rid)
            if f is not None:
                f = np.asarray(f, float)
                t.feat = f if t.feat is None else (0.8 * t.feat + 0.2 * f) / np.linalg.norm(0.8 * t.feat + 0.2 * f)
            h = self.color_hist(frame, box)
            if h is not None:
                t.hist = h if t.hist is None else 0.9 * t.hist + 0.1 * h
            if self.method == "zones":
                self._update_zones(t, pos)
            elif not t.counted and not self.collect_only:
                self._check_exit(t)
            shown.append((t, box))

        self._finalize_stale(fno)
        now = time.time()
        self.proc_fps = 0.9 * self.proc_fps + 0.1 / max(now - self._t_last, 1e-3)
        self._t_last = now
        self.active_ids = active
        return self.annotate(frame, shown)

    def _make_boxmot(self):
        """Tracker de BoxMOT con re-identificacion por apariencia (huella del vehiculo), si se configura.

        cfg["boxmot"] = {"tracker": "botsort" | "deepocsort" | "strongsort", "reid_weights": "clip_veri.pt"}
        Los pesos se descargan solos a weights/ la primera vez.
        """
        bm = self.cfg.get("boxmot")
        if not bm:
            return None
        from pathlib import Path
        import boxmot

        cls = {"botsort": boxmot.BotSort, "deepocsort": boxmot.DeepOcSort, "strongsort": boxmot.StrongSort}[bm.get("tracker", "botsort")]
        wdir = os.path.join(self.base_dir, "weights")
        os.makedirs(wdir, exist_ok=True)
        return cls(reid_weights=Path(os.path.join(wdir, bm.get("reid_weights", "osnet_x0_25_msmt17.pt"))), device="cpu", half=False)

    def _detect_track(self, frame):
        """Devuelve [(id_tracker, caja xyxy, clase, confianza)] con ultralytics o con BoxMOT."""
        imgsz, conf = int(self.cfg.get("imgsz", 640)), float(self.cfg.get("conf", 0.2))
        if self.boxmot is None:
            r = self.model.track(frame, persist=True, tracker=self._tracker_path(), classes=VEHICLE_IDS,
                                 imgsz=imgsz, conf=conf, verbose=False)[0]
            if r.boxes.id is None:
                return []
            return list(zip(r.boxes.id.int().tolist(), r.boxes.xyxy.tolist(), r.boxes.cls.int().tolist(), r.boxes.conf.tolist()))
        r = self.model.predict(frame, classes=VEHICLE_IDS, imgsz=imgsz, conf=conf, verbose=False)[0]
        b = r.boxes
        dets = np.c_[b.xyxy.numpy(), b.conf.numpy(), b.cls.numpy()].astype(np.float32) if len(b) else np.empty((0, 6), np.float32)
        out = self.boxmot.update(dets, frame)
        self._feats = {trk.id: trk.smooth_feat for trk in getattr(self.boxmot, "active_tracks", [])
                       if getattr(trk, "smooth_feat", None) is not None}
        return [(int(o[4]), o[:4].tolist(), int(o[6]), float(o[5])) for o in out]

    def _tracker_path(self):
        p = self.cfg.get("tracker", "bytetrack.yaml")
        if p in ("bytetrack.yaml", "botsort.yaml") or os.path.isabs(p):
            return p
        return os.path.join(self.base_dir, p)

    # ------------------------------------------------------------------ conteo por zonas
    def _update_zones(self, t, pos):
        zone = self.zone_of(pos)
        if zone is None or zone == t.cur_zone:
            t.cur_zone = zone if zone else t.cur_zone
            return
        t.cur_zone = zone
        t.visits.append((zone, t.last_f))
        for num, m in self.cfg.get("maneuvers", {}).items():
            if m.get("to") == zone and num not in t.counted and any(v[0] == m.get("from") for v in t.visits[:-1]):
                t.counted.add(num)
                t.done = True
                self._count(t, num)

    def _count(self, t, num):
        cls = CLASSES.get(t.cls, "auto")
        self.counts[num][cls] += 1
        self.events.append({"t": round(t.last_f * self.stride / self.fps, 1), "maniobra": num, "id": t.tid,
                            "clase": cls, "cosido": t.stitched})

    # ------------------------------------------------------------------ conteo por trayectoria modelo
    def _finalize_stale(self, fno):
        if self.method != "paths" or self.collect_only:
            return
        wait = int(self.par("stitch", "max_gap_s") * self.fps / self.stride) + 1
        for t in list(self.tracks.values()):
            if not t.finalized and fno - t.last_f > wait:
                self._finalize(t)

    def finalize_all(self):
        if self.method == "paths" and not self.collect_only:
            for t in list(self.tracks.values()):
                if not t.finalized:
                    self._finalize(t)

    def match(self, t):
        """Compara la trayectoria con las curvas modelo y devuelve ((score, maniobra, s0, s1), motivo).

        score = distancia media normalizada por el tamano del auto + peso * (1 - cobertura):
        entre dos curvas que pasan cerca, gana la que el auto recorre en mayor proporcion.
        """
        arr = np.array([[q[1], q[2], q[3]] for q in t.points])
        if len(arr) < 3 or float(np.hypot(*(arr[-1, :2] - arr[0, :2]))) < self.par("counting", "min_len_px"):
            return None, "corta"
        rs = resample(arr, 24)
        pts, diag = rs[:, :2], np.maximum(rs[:, 2], 8.0)
        cands = []
        for tpl in self.templates:
            d, s = tpl.project(pts)
            nd = d / diag
            cov = s[-1] - s[0]                 # negativa = recorrida en sentido contrario
            if cov < self.par("counting", "min_coverage"):
                continue
            if nd.mean() > self.par("counting", "max_dist_diag") or np.percentile(nd, 90) > self.par("counting", "max_p90_diag"):
                continue
            score = float(nd.mean()) + self.par("counting", "coverage_weight") * (1.0 - cov)
            cands.append((score, tpl.num, float(s[0]), float(s[-1])))
        if not cands:
            return None, "sin asignar"
        cands.sort()
        if len(cands) > 1 and cands[1][0] - cands[0][0] < self.par("counting", "ambiguity"):
            return None, "ambiguo"
        return cands[0], "ok"

    def _exits_near(self, q):
        """Maniobras en cuyo tramo de salida esta el punto q = (frame, x, y, diag)."""
        last = np.array([[q[1], q[2]]])
        exit_s, max_d = self.par("counting", "exit_s"), self.par("counting", "max_dist_diag")
        near = []
        for tpl in self.templates:
            d, s = tpl.project(last)
            if s[0] >= exit_s and d[0] / max(q[3], 8.0) <= max_d:
                near.append(tpl.num)
        return near

    def _check_exit(self, t):
        """Cuenta al llegar a la salida: cuando el auto entra al tramo final (exit_s) de una curva.

        La maniobra la decide toda la trayectoria (match); la salida solo dispara el conteo.
        Asi un auto se cuenta una sola vez aunque el tracker lo fragmente antes: los fragmentos
        que mueren a mitad de camino nunca llegan a la salida.
        """
        exit_s = self.par("counting", "exit_s")
        near = self._exits_near(t.points[-1])
        if not near:
            return
        if not t.linked_back:
            t.linked_back = True
            self._link_back(t)
        m, why = self.match(t)
        # Solo se decide en la salida si ya recorrio buena parte de la curva: con un trozo corto, el
        # final de una maniobra puede parecerse al comienzo de otra (M5 arranca por donde termina M2).
        if m is not None and m[1] in near and m[3] >= exit_s and m[3] - m[2] >= self.par("counting", "exit_min_coverage"):
            t.result = m[1]
            t.counted.add(m[1])
            t.done = True                      # no se le cosen fragmentos nuevos: ya salio
            self._count(t, m[1])

    # ------------------------------------------------------------------ union retrospectiva
    def link_score(self, a, b):
        """Costo de que el fragmento b (posterior) sea la continuacion del fragmento a (anterior).

        Combina geometria (empalme con la posicion predicha, tamano, direccion) y apariencia
        (similitud de huella de la re-identificacion). None = incompatible.
        """
        P = lambda k: self.par("link", k)
        gap = b.first_f - a.last_f
        if gap < 1 or gap > P("window_s") * self.fps / self.stride or len(a.points) < 2:
            return None
        vx, vy = a.velocity()
        ax, ay, adiag = a.points[-1][1], a.points[-1][2], max(a.points[-1][3], 8.0)
        bx, by, bdiag = b.points[0][1], b.points[0][2], max(b.points[0][3], 8.0)
        d = float(np.hypot(bx - (ax + vx * gap), by - (ay + vy * gap))) / adiag
        limit = P("max_dist_diag") + P("dist_per_frame_diag") * gap
        if d > limit:
            return None
        r = (bdiag / adiag) ** 2
        if r > P("max_area_ratio") or r < 1 / P("max_area_ratio"):
            return None
        speed, mx, my = float(np.hypot(vx, vy)), bx - ax, by - ay
        mdisp = float(np.hypot(mx, my))
        if speed > 1.0 and mdisp > 0.3 * adiag and (vx * mx + vy * my) / (speed * mdisp) < P("min_dir_cos"):
            return None
        app = 0.5                               # sin huella: penalizacion neutra
        if a.feat is not None and b.feat is not None:
            sim = float(np.dot(a.feat, b.feat))
            if sim < P("app_min"):
                return None
            app = 1.0 - sim
        score = d / limit + P("app_weight") * app
        return score if score <= P("max_score") else None

    def _link_back(self, t):
        """Une a t los fragmentos perdidos que lo preceden (hasta max_chain), el mejor cada vez."""
        for _ in range(int(self.par("link", "max_chain"))):
            cands = []
            for a in self.tracks.values():
                if a is t or a.counted or a.used or a.last_f >= t.first_f:
                    continue
                sc = self.link_score(a, t)
                if sc is not None:
                    cands.append((sc, a.tid, a))
            if not cands:
                return
            _, _, a = min(cands)
            if a.finalized and a.result in ("sin salida", "sin asignar", "ambiguo"):
                self.stats[a.result] -= 1        # ya no es un fragmento perdido: es parte de t
            a.used, a.finalized, a.result = True, True, "unido"
            t.points = a.points + t.points
            t.first_f = a.first_f
            t.votes.update(a.votes)
            t.stitched += 1 + a.stitched
            self.stats["uniones"] += 1

    def _finalize(self, t):
        """Al perder definitivamente un track no contado, se registra por que no se conto."""
        t.finalized = True
        if t.counted or t.used:
            return
        m, why = self.match(t)
        if m is not None and m[3] >= self.par("counting", "exit_s"):
            t.result = m[1]                    # llego a la salida pero recorrio poco: se decide ahora, con todo
            t.counted.add(m[1])
            self._count(t, m[1])
            return
        if m is None:
            t.result = why
        else:
            t.result = why = "sin salida"      # la trayectoria es de una maniobra pero no llego al final
        if why != "corta":
            self.stats[why] += 1

    # ------------------------------------------------------------------ dibujo
    def annotate(self, frame, shown):
        ov = self.overlays
        out = frame
        if ov["zones"] and self.zone_order and self.method == "zones":
            out = cv2.addWeighted(out, 1.0, self.zone_layer, 0.28, 0)
            for name in self.zone_order:
                poly = np.array(self.cfg["zones"][name]["polygon"], np.int32)
                col = self.zone_color(name)
                cv2.polylines(out, [poly], True, col, 2)
                cv2.putText(out, name, (int(poly[:, 0].min()) + 4, int(poly[:, 1].min()) + 16),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, col, 2, cv2.LINE_AA)
        if ov["paths"]:
            for i, tpl in enumerate(self.templates):
                col = PATH_COLORS[i % len(PATH_COLORS)]
                pts = tpl.p[::6].astype(np.int32)
                cv2.polylines(out, [pts], False, col, 1, cv2.LINE_AA)
                cv2.arrowedLine(out, tuple(map(int, tpl.p[-12])), tuple(map(int, tpl.p[-1])), col, 2, tipLength=0.6)
                cv2.putText(out, "M" + tpl.num, tuple(map(int, tpl.p[0] + [4, -4])), cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 2, cv2.LINE_AA)
        if ov["roi"] and self.cfg.get("roi"):
            cv2.polylines(out, [np.array(self.cfg["roi"], np.int32)], True, (255, 255, 255), 1, cv2.LINE_AA)

        for t, box in shown:
            col = ZONE_COLORS[t.tid % len(ZONE_COLORS)]
            x1, y1, x2, y2 = [int(v) for v in box]
            if ov["trails"] and len(t.points) > 1:
                cv2.polylines(out, [np.array([[q[1], q[2]] for q in t.points[-60:]], np.int32)], False, col, 2, cv2.LINE_AA)
            if ov["boxes"]:
                cv2.rectangle(out, (x1, y1), (x2, y2), col, 2 if t.counted else 1)
            if ov["ids"]:
                lab = f"#{t.tid} {CLASSES.get(t.cls, '?')}" + (f" ~{t.stitched}" if t.stitched else "")
                if t.counted:
                    lab += " M" + ",".join(sorted(t.counted))
                cv2.putText(out, lab, (x1, max(y1 - 4, 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.putText(out, lab, (x1, max(y1 - 4, 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.42, col, 1, cv2.LINE_AA)

        mans = [(n, self.cfg["maneuvers"][n]) for n in maneuver_order(self.cfg.get("maneuvers", {}))]
        total = sum(sum(c.values()) for c in self.counts.values())
        cv2.rectangle(out, (0, 0), (220, 20 + 15 * (len(mans) + 1)), (0, 0, 0), -1)
        cv2.putText(out, f"t={self.time_s:6.1f}s  total={total}", (6, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        for i, (num, m) in enumerate(mans):
            cv2.putText(out, f"M{num}: {sum(self.counts[num].values())}  {m.get('name', '')[:22]}", (6, 30 + 15 * i),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
        return out

    def state(self):
        mans = self.cfg.get("maneuvers", {})
        return {
            "t": round(self.time_s, 1),
            "duracion": round(self.n_frames / self.fps, 1),
            "fps_proc": round(self.proc_fps, 1),
            "metodo": self.method,
            "activos": len(self.active_ids),
            "tracks": len(self.tracks),
            "ids_tracker": len(self.raw_ids_seen),
            "cosidos": self.stats["cosidos"],
            "cortes": self.stats["cortes"],
            "sin_asignar": self.stats["sin asignar"],
            "ambiguos": self.stats["ambiguo"],
            "sin_salida": self.stats["sin salida"],
            "uniones": self.stats["uniones"],
            "maniobras": {n: {"nombre": mans[n].get("name", ""), "de": mans[n].get("from", ""), "a": mans[n].get("to", ""),
                              "clases": dict(self.counts[n]), "total": sum(self.counts[n].values())}
                          for n in maneuver_order(mans)},
            "eventos": self.events[-30:][::-1],
        }
