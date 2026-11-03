"""
Interfaz web local para ver el procesamiento de CV y editar zonas y maniobras a mano.

Uso:
    python ui_server.py --video ~/Desktop/UM/Tesis/57.mp4 --config configs/video57.json
    # abrir http://localhost:8765

Solo usa la libreria estandar para el servidor (sin Flask): el video anotado se sirve como
MJPEG y la pagina (ui/index.html) consulta /api/state para los contadores.
"""
import argparse
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_VENV_PY = os.path.join(BASE_DIR, "venv", "bin", "python")
if os.path.isfile(_VENV_PY) and os.path.realpath(sys.executable) != os.path.realpath(_VENV_PY):
    os.execv(_VENV_PY, [_VENV_PY, os.path.abspath(__file__), *sys.argv[1:]])

import cv2  # noqa: E402
from maneuver_counter import ManeuverCounter, load_config, save_config  # noqa: E402


class Runner:
    """Corre el pipeline en un hilo y guarda el ultimo fotograma anotado."""

    def __init__(self, counter, config_path):
        self.counter = counter
        self.config_path = config_path
        self.lock = threading.Lock()
        self.cond = threading.Condition(self.lock)
        self.jpeg = None
        self.version = 0
        self.playing = False
        self.finished = False
        self.speed = 1.0                       # 0 = lo mas rapido posible
        self.end_s = None
        threading.Thread(target=self._loop, daemon=True).start()
        self._push(self._raw_frame(0.0))

    def _raw_frame(self, t):
        cap = cv2.VideoCapture(self.counter.video_path)
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * self.counter.fps))
        ok, frame = cap.read()
        cap.release()
        return frame if ok else None

    def _push(self, frame):
        if frame is None:
            return
        ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        with self.cond:
            self.jpeg = buf.tobytes()
            self.version += 1
            self.cond.notify_all()

    def _loop(self):
        while True:
            if not self.playing or self.finished:
                time.sleep(0.05)
                continue
            t_start = time.time()
            with self.lock:
                c = self.counter
            frame = c.step()
            if frame is None or (self.end_s is not None and c.time_s >= self.end_s):
                self.finished, self.playing = True, False
                continue
            self._push(frame)
            if self.speed > 0:
                target = self.counter.stride / self.counter.fps / self.speed
                time.sleep(max(0.0, target - (time.time() - t_start)))

    # --- controles
    def control(self, body):
        a = body.get("action")
        if a == "play":
            self.finished = False
            self.playing = True
        elif a == "pause":
            self.playing = False
        elif a == "restart":
            self.playing = False
            t = float(body.get("t", 0))
            self.counter.reset(t)
            self.end_s = float(body["end"]) if body.get("end") not in (None, "") else None
            self.finished = False
            self._push(self._raw_frame(t))
        if "speed" in body:
            self.speed = float(body["speed"])
        if "overlays" in body:
            self.counter.overlays.update(body["overlays"])
        return {"ok": True}

    def status(self):
        s = self.counter.state()
        s.update({"playing": self.playing, "terminado": self.finished, "velocidad": self.speed,
                  "overlays": self.counter.overlays, "ancho": self.counter.width, "alto": self.counter.height})
        return s


class Handler(BaseHTTPRequestHandler):
    runner = None

    def log_message(self, *args):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        r = self.runner
        if u.path in ("/", "/index.html"):
            with open(os.path.join(BASE_DIR, "ui", "index.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif u.path == "/api/config":
            self._send(200, r.counter.cfg)
        elif u.path == "/api/state":
            self._send(200, r.status())
        elif u.path == "/api/frame":
            frame = r._raw_frame(float(q.get("t", ["0"])[0]))
            if frame is None:
                self._send(404, {"error": "fotograma fuera de rango"})
            else:
                self._send(200, cv2.imencode(".jpg", frame)[1].tobytes(), "image/jpeg")
        elif u.path == "/api/stream":
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            last = -1
            try:
                while True:
                    with r.cond:
                        r.cond.wait_for(lambda: r.version != last, timeout=2)
                        jpeg, last = r.jpeg, r.version
                    self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(jpeg))
                    self.wfile.write(jpeg + b"\r\n")
            except (BrokenPipeError, ConnectionResetError):
                pass
        else:
            self._send(404, {"error": "no encontrado"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        r = self.runner
        if self.path == "/api/control":
            self._send(200, r.control(body))
        elif self.path == "/api/config":
            # se guarda en disco y se recarga; los contadores se reinician con "Reiniciar"
            save_config(r.config_path, body)
            r.counter.reload_config(body)
            self._send(200, {"ok": True})
        else:
            self._send(404, {"error": "no encontrado"})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--video", default="57.mp4", help="Ruta del video (si no se indica, busca 57.mp4 automaticamente)")
    ap.add_argument("--config", default=os.path.join(BASE_DIR, "configs", "video57.json"))
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()

    cfg_path = a.config
    if not os.path.isfile(cfg_path) and os.path.isfile(os.path.join(BASE_DIR, cfg_path)):
        cfg_path = os.path.join(BASE_DIR, cfg_path)
    cfg = load_config(cfg_path)
    Handler.runner = Runner(ManeuverCounter(cfg, a.video), cfg_path)
    ThreadingHTTPServer.allow_reuse_address = True
    server = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    print(f"Interfaz en http://localhost:{a.port}   (Ctrl+C para salir)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
