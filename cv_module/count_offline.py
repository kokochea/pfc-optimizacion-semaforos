"""
Aforo offline por maniobra: procesa un video grabado completo y exporta el conteo en el formato
del conteo manual de CIEMSA.

Uso:
    python count_offline.py --video ~/Desktop/UM/Tesis/57.mp4 --hora-inicio 13:00
    python count_offline.py --video ... --reid clip_veri.pt      # huella de vehiculos (lento en CPU)
    python count_offline.py --video ... --desde 0 --hasta 300   # solo un tramo (segundos)

A diferencia de la interfaz en vivo, las uniones de fragmentos se deciden con todo el video a la
vista (seguimiento offline):
  1. Primera pasada: deteccion + tracking (+ re-identificacion) y se guardan todos los fragmentos.
  2. Union global: costo de unir cada fragmento que termina con cada uno que empieza despues
     (geometria + tiempo + huella), y se elige el mejor conjunto de uniones de todo el video a la
     vez (asignacion hungara). Cada fragmento tiene a lo sumo un antecesor y un sucesor.
  3. Conteo: cada cadena de fragmentos es un vehiculo; se asigna a la curva modelo mas parecida y
     se cuenta si llega a la salida.

Salidas en --salida (por defecto salidas_offline/):
  - aforo_<video>.xlsx: bloques de 15 min x maniobra, columnas como el Excel de CIEMSA.
  - eventos_<video>.csv: un vehiculo por fila (maniobra, clase, tiempos, fragmentos unidos).
"""
import argparse
import collections
import copy
import csv
import os
import pickle
import time

import numpy as np
from scipy.optimize import linear_sum_assignment

from maneuver_counter import BASE_DIR, CLASSES, ManeuverCounter, Track, load_config, maneuver_order

# Clase del detector -> columna del Excel de CIEMSA. YOLO (COCO) no distingue camion liviano y
# pesado: todos los camiones van a T1 hasta afinar el detector.
CLASE_A_COLUMNA = {"moto": "Motos", "auto": "Autos", "bus": "Buses", "camion": "T1"}
COLUMNAS = ["Relevador", "Corredor", "Cruce", "Dia", "Hora", "Minuto", "Maniobra",
            "Motos", "Autos", "Buses", "T1", "T2", "Vol", "Livianos", "Pesados"]


def first_pass(counter, t1, log_every=60):
    """Procesa el video y devuelve todos los fragmentos (tracks) sin contar maniobras."""
    t0, last = time.time(), 0.0
    while counter.time_s < t1:
        if counter.step() is None:
            break
        if counter.time_s - last >= log_every:
            last = counter.time_s
            el = time.time() - t0
            print(f"  t={counter.time_s:6.0f}s de video | {el:5.0f}s de proceso | {len(counter.tracks)} fragmentos", flush=True)
    return [t for t in counter.tracks.values() if len(t.points) >= 3]


def endpoints(counter, f):
    """(termina_en_salida, empieza_en_entrada) del fragmento segun su curva mas parecida."""
    m, _ = counter.match(f)
    if m is None:
        return False, False
    exit_s = counter.par("counting", "exit_s")
    return m[3] >= exit_s, m[2] <= 1.0 - exit_s


def global_link(counter, frags):
    """Asignacion hungara: une fragmentos (fin de A -> inicio de B) minimizando el costo total.

    Reglas para no unir autos distintos:
      - un fragmento que ya llego a la salida de una curva no tiene continuacion (el auto se fue);
      - uno que empieza en la entrada de una curva no tiene antecesor (el auto recien llega);
      - la trayectoria combinada tiene que parecerse a una curva sin ambiguedad.
    """
    n = len(frags)
    big = 1e6
    cost = np.full((n, n), big)
    ends = [endpoints(counter, f) for f in frags]
    for i, a in enumerate(frags):
        if ends[i][0]:
            continue
        for j, b in enumerate(frags):
            if i == j or a.last_f >= b.first_f or ends[j][1]:
                continue
            sc = counter.link_score(a, b)
            if sc is None:
                continue
            m, _ = counter.match(merge([a, b]))
            if m is None:
                continue
            cost[i, j] = sc + m[0]
    rows, cols = linear_sum_assignment(cost)
    nxt = {i: j for i, j in zip(rows, cols) if cost[i, j] < big}
    has_prev = set(nxt.values())
    chains = []
    for i in range(n):
        if i in has_prev:
            continue
        chain, k = [i], i
        while k in nxt:
            k = nxt[k]
            chain.append(k)
        chains.append([frags[k] for k in chain])
    return chains, len(nxt)


def merge(chain):
    t = Track(chain[0].tid, chain[0].first_f, None, chain[-1].box)
    for f in chain:
        t.points += f.points
        t.votes.update(f.votes)
    t.last_f = chain[-1].last_f
    t.stitched = len(chain) - 1
    return t


def count_chains(counter, chains):
    ev, why = [], collections.Counter()
    exit_s = counter.par("counting", "exit_s")
    for chain in chains:
        t = merge(chain)
        m, reason = counter.match(t)
        if m is None or m[3] < exit_s:
            why["corta" if reason == "corta" else ("sin salida" if m is not None else reason)] += 1
            continue
        fps = counter.fps / counter.stride
        ev.append({"maniobra": m[1], "clase": CLASSES.get(t.cls, "auto"), "t_inicio": round(t.first_f / fps, 1),
                   "t_fin": round(t.last_f / fps, 1), "fragmentos": len(chain), "id": t.tid})
    return ev, why


def write_outputs(events, cfg, args, name):
    os.makedirs(args.salida, exist_ok=True)
    with open(os.path.join(args.salida, f"eventos_{name}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "maniobra", "clase", "t_inicio", "t_fin", "fragmentos"])
        w.writeheader()
        w.writerows(sorted(events, key=lambda e: e["t_fin"]))

    from openpyxl import Workbook

    hh, mm = (int(x) for x in args.hora_inicio.split(":"))
    bins = collections.defaultdict(collections.Counter)      # (bloque, maniobra) -> columna -> n
    for e in events:
        minuto_abs = hh * 60 + mm + int(e["t_fin"] // 60)
        bloque = minuto_abs - minuto_abs % 15
        bins[(bloque, e["maniobra"])][CLASE_A_COLUMNA[e["clase"]]] += 1
    wb = Workbook()
    ws = wb.active
    ws.title = "Hoja1"
    ws.append(COLUMNAS)
    bloques = sorted({b for b, _ in bins}) or []
    for b in bloques:
        for man in maneuver_order(cfg["maneuvers"]):
            c = bins.get((b, man), collections.Counter())
            liv = c["Motos"] + c["Autos"]
            pes = c["Buses"] + c["T1"] + c["T2"]
            ws.append(["CV (automatico)", args.corredor, args.cruce, args.dia, b // 60, b % 60, int(man) if man.isdigit() else man,
                       c["Motos"], c["Autos"], c["Buses"], c["T1"], c["T2"], liv + pes, liv, pes])
    path = os.path.join(args.salida, f"aforo_{name}.xlsx")
    wb.save(path)
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--video", required=True)
    ap.add_argument("--config", default=os.path.join(BASE_DIR, "configs", "video57.json"))
    ap.add_argument("--reid", default=None, help="pesos de re-identificacion (ej. clip_veri.pt); por defecto los del JSON")
    ap.add_argument("--desde", type=float, default=0.0)
    ap.add_argument("--hasta", type=float, default=1e9)
    ap.add_argument("--hora-inicio", default="00:00", help="hora real del comienzo del video, HH:MM")
    ap.add_argument("--dia", default="")
    ap.add_argument("--corredor", default="")
    ap.add_argument("--cruce", default="")
    ap.add_argument("--salida", default=os.path.join(BASE_DIR, "salidas_offline"))
    ap.add_argument("--reusar", action="store_true", help="reutiliza los fragmentos de una corrida previa (cambia solo union/conteo)")
    args = ap.parse_args()

    cfg = copy.deepcopy(load_config(args.config))
    cfg.setdefault("link", {})["max_chain"] = 0          # las uniones se hacen despues, globalmente
    if args.reid:
        cfg.setdefault("boxmot", {"tracker": "botsort"})["reid_weights"] = args.reid
    counter = ManeuverCounter(cfg, args.video, collect_only=True)   # sin conteo en vivo: solo fragmentos
    counter.reset(args.desde)

    name = os.path.splitext(os.path.basename(args.video))[0]
    os.makedirs(args.salida, exist_ok=True)
    cache = os.path.join(args.salida, f"fragmentos_{name}_{args.desde:.0f}_{min(args.hasta, 1e6):.0f}_{os.path.basename(cfg.get('boxmot', {}).get('reid_weights', 'bytetrack'))}.pkl")
    if args.reusar and os.path.exists(cache):
        with open(cache, "rb") as f:
            frags = pickle.load(f)
        print(f"1/3 Primera pasada: reutilizo {len(frags)} fragmentos de {cache}")
    else:
        print(f"1/3 Primera pasada ({args.desde:.0f}s -> {'fin' if args.hasta > 1e8 else f'{args.hasta:.0f}s'})...")
        t0 = time.time()
        frags = first_pass(counter, args.hasta)
        print(f"    {len(frags)} fragmentos en {time.time() - t0:.0f}s")
        with open(cache, "wb") as f:
            pickle.dump(frags, f)

    print("2/3 Union global de fragmentos...")
    chains, n_links = global_link(counter, frags)
    print(f"    {n_links} uniones -> {len(chains)} vehiculos candidatos")

    print("3/3 Conteo por maniobra...")
    events, why = count_chains(counter, chains)
    path = write_outputs(events, cfg, args, name)

    tot = collections.Counter(e["maniobra"] for e in events)
    print("\nResultado:")
    for man in maneuver_order(cfg["maneuvers"]):
        print(f"  M{man} {cfg['maneuvers'][man].get('name', '')}: {tot[man]}")
    print(f"  Total: {len(events)} | no contados: {dict(why)}")
    print(f"\nExcel: {path}")


if __name__ == "__main__":
    main()
