import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { fetchTraffic, fetchSources } from "../api/traffic";
import { Button, DataCard, TrafficSignal } from "../components";


const TABLES = [
  {
    id: "traffic",
    title: "Fuente a comparar 1",
    note: "Recorded at the intersection",
    load: fetchTraffic,
    bar: "bg-emerald-500",
    chip: "bg-emerald-100 text-emerald-800",
  },
  {
    id: "simulated",
    title: "Fuente a comparar 2",
    note: "Output of the simulation",
    load: fetchTraffic,
    bar: "bg-amber-400",
    chip: "bg-amber-100 text-amber-900",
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

  // The day the tables on screen were actually loaded for
  const [loadedDay, setLoadedDay] = useState("");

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
          setSources({ status: "error", list: [], error: err.message || "Could not load the sources." });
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
              : { status: "error", error: outcome.reason?.message || "Could not load this table." },
          ];
        })
      )
    );
    setLoadedDay(day);
    setLoading(false);
  }

  const hasStarted = Object.keys(results).length > 0;
  const sourcePlaceholder = {
    loading: "Loading sources…",
    error: "Sources unavailable",
    done: "Select a source",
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
          <TrafficSignal lit="green" />
        </div>
      </header>

      <main className="mx-auto -mt-8 max-w-4xl px-5 pb-16">
        <div className="flex flex-wrap items-end gap-4 rounded-2xl bg-white p-4 shadow-md ring-1 ring-black/5">
          <label className={fieldLabel}>
            Fecha
            <input
              type="date"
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

          <div className="ml-auto flex items-center gap-3">
            <button
              type="button"
              onClick={handleLoad}
              disabled={!canLoad}
              className="rounded-lg border border-zinc-300 bg-white px-4 py-2.5 font-semibold text-zinc-800 shadow-sm hover:bg-zinc-50 focus:outline-none focus:ring-2 focus:ring-zinc-400 disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:bg-white"
            >
              {loading ? "Cargando..." : hasStarted ? "Recargar tablas" : "Cargar tablas"}
            </button>

            <Button onClick={() => navigate("/simulation")}>Correr simulación</Button>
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
            <DataCard key={table.id} table={table} result={results[table.id]} day={loadedDay} />
          ))}
        </div>
      </main>
    </div>
  );
}
