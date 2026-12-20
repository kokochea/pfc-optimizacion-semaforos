import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { fetchTraffic, fetchSources } from "../api/traffic";
import { Button, DataCard, TrafficSignal } from "../components";


const TABLES = [
  {
    id: "traffic",
    title: "Fuente a comparar 1",
    load: fetchTraffic,
    bar: "bg-emerald-500",
  },
  {
    id: "simulated",
    title: "Fuente a comparar 2",
    load: fetchTraffic,
    bar: "bg-amber-400",
  },
];

const fieldLabel = "flex flex-col gap-1 text-sm font-medium text-zinc-700";
const fieldControl =
  "rounded-lg border border-zinc-300 bg-white px-3 py-2 text-base text-zinc-900 shadow-sm focus:outline-none focus:ring-2 focus:ring-zinc-400 disabled:bg-zinc-100 disabled:text-zinc-400";

// The backend groups rows by source ({ "<source>": [rows] }). We ask for one source,
// so flatten whatever comes back into a single list of rows (an array passes through as-is).
// Each row is kept intact (DataTable uses `id` as the React key) and the hour is
// exposed as its own first column, since it only lives inside `id`.
const toRows = (data) =>
  Object.values(data ?? {})
    .flat()
    .map((row) => ({ hour: row.hour ?? row.id?.hour, ...row }));

export default function TrafficPage() {
  const navigate = useNavigate();

  // results[tableId] = { status: "loading" | "done" | "error", rows, error }
  const [results, setResults] = useState({});
  const [loading, setLoading] = useState(false);

  // What is picked in the controls right now
  const [pickedDay, setPickedDay] = useState(""); // "YYYY-MM-DD"
  const [pickedSources, setPickedSources] = useState({}); // pickedSources[tableId] = source

  // When on, the tables show only the row for hour 13
  const [onlyHour13, setOnlyHour13] = useState(false);

  // The day the tables on screen were actually loaded for
  const [loadedDay, setLoadedDay] = useState("");

  // The source each table on screen was actually loaded with (for the card titles)
  const [loadedSources, setLoadedSources] = useState({});

  // Every source that exists, from the backend
  const [sources, setSources] = useState({ status: "loading", list: [] });

  useEffect(() => {
    let cancelled = false;
    fetchSources()
      .then((list) => {
        if (!cancelled) setSources({ status: "done", list });
      })
      .catch((err) => {
        if (!cancelled) {
          setSources({ status: "error", list: [], error: err.message || "No se pudieron cargar las fuentes." });
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // Only tables that have a source picked get loaded.
  const tablesToLoad = TABLES.filter((t) => pickedSources[t.id]);
  const canLoad = !loading && pickedDay !== "" && tablesToLoad.length > 0;

  async function handleLoad() {
    if (!canLoad) return;
    const day = pickedDay;
    const daySources = Object.fromEntries(tablesToLoad.map((t) => [t.id, pickedSources[t.id]]));

    setLoading(true);
    setResults(Object.fromEntries(tablesToLoad.map((t) => [t.id, { status: "loading" }])));

    // allSettled: if one table fails, the other still shows.
    const settled = await Promise.allSettled(
      tablesToLoad.map((t) => t.load(day, pickedSources[t.id]))
    );

    setResults(
      Object.fromEntries(
        tablesToLoad.map((table, i) => {
          const outcome = settled[i];
          return [
            table.id,
            outcome.status === "fulfilled"
              ? { status: "done", rows: toRows(outcome.value) }
              : { status: "error", error: outcome.reason?.message || "No se pudo cargar esta tabla." },
          ];
        })
      )
    );
    setLoadedDay(day);
    setLoadedSources(daySources);
    setLoading(false);
  }

  const hasStarted = Object.keys(results).length > 0;
  const sourcePlaceholder = {
    loading: "Cargando fuentes…",
    error: "Fuentes no disponibles",
    done: "Seleccionar fuente",
  }[sources.status];

  return (
    <div className="min-h-screen bg-[#e6e9eb] font-sans text-zinc-900">
      <header className="bg-[#1d2227] pb-16 pt-10 text-white">
        <div className="mx-auto flex max-w-4xl items-center justify-between gap-6 px-5">
          <div>
            <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">Intersección Cno. Horneros x RIB</h1>
            <p className="mt-2 max-w-md text-zinc-300">
              Comparación de simulaciones
            </p>
          </div>
          <div className="flex items-center gap-5">
            <Button onClick={() => navigate("/simulation")}>Correr simulación</Button>
            <TrafficSignal lit="green" />
          </div>
        </div>
      </header>

      <main className="mx-auto -mt-8 max-w-4xl px-5 pb-16">
        <div className="flex flex-wrap items-end gap-4 rounded-2xl bg-white p-4 shadow-md ring-1 ring-black/5">
          <label className={fieldLabel}>
            Fecha
            <input
              type="date"
              lang="es"
              value={pickedDay}
              onChange={(e) => setPickedDay(e.target.value)}
              className={fieldControl}
            />
          </label>

          {TABLES.map((table) => (
            <label key={table.id} className={fieldLabel}>
              {table.title}
              <select
                value={pickedSources[table.id] ?? ""}
                onChange={(e) =>
                  setPickedSources((prev) => ({ ...prev, [table.id]: e.target.value }))
                }
                disabled={sources.status !== "done"}
                className={fieldControl}
              >
                <option value="">{sourcePlaceholder}</option>
                {sources.list.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </label>
          ))}

          <label className="flex cursor-pointer items-center gap-2 pb-2.5 text-sm font-medium text-zinc-700">
            <input
              type="checkbox"
              role="switch"
              checked={onlyHour13}
              onChange={(e) => setOnlyHour13(e.target.checked)}
              className="peer sr-only"
            />
            <span className="relative h-6 w-11 rounded-full bg-zinc-300 transition-colors after:absolute after:left-0.5 after:top-0.5 after:h-5 after:w-5 after:rounded-full after:bg-white after:shadow after:transition-transform after:content-[''] peer-checked:bg-[#f59e0b] peer-checked:after:translate-x-5 peer-focus-visible:ring-2 peer-focus-visible:ring-zinc-400" />
            Solo hora 13
          </label>

          <div className="ml-auto">
            <Button onClick={handleLoad} disabled={!canLoad}>
              {loading ? "Cargando..." : hasStarted ? "Recargar tablas" : "Cargar tablas"}
            </Button>
          </div>
        </div>

        {sources.status === "error" && (
          <p className="mt-3 text-sm text-red-600">{sources.error}</p>
        )}

        {!hasStarted && (
          <p className="mt-6 text-zinc-600">
            Nada cargado todavía. Elegir fecha, fuentes y apretar "Cargar tablas".
          </p>
        )}

        <div className="mt-6 flex flex-col gap-6">
          {TABLES.map((table) => (
            <DataCard
              key={table.id}
              table={{
                ...table,
                title: loadedSources[table.id] ? `Plan ${loadedSources[table.id]}` : table.title,
              }}
              result={results[table.id]}
              day={loadedDay}
              onlyHour13={onlyHour13}
            />
          ))}
        </div>
      </main>
    </div>
  );
}
