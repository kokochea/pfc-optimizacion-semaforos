import Alert from "./Alert";
import DataTable from "./DataTable";
import { dayOf } from "../lib/tableUtils";

// One table card: title, row count, and loading / error / empty states.
// `table` comes from TABLES in TrafficPage, `result` is { status, rows, error }.
export default function DataCard({ table, result, day }) {
  if (!result) return null;

  const done = result.status === "done";
  const rows = done ? result.rows.filter((row) => dayOf(row) === day) : [];

  return (
    <section className="overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-black/5">
      <div className={`h-1.5 ${table.bar}`} />

      <div className="flex flex-wrap items-baseline justify-between gap-2 px-5 pb-3 pt-4">
        <div>
          <h2 className="text-lg font-semibold">{table.title}</h2>
          <p className="text-sm text-zinc-500">{table.note}</p>
        </div>
        {done && day && (
          <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${table.chip}`}>
            {rows.length} {rows.length === 1 ? "row" : "rows"}
          </span>
        )}
      </div>

      <div className="px-5 pb-5">
        {result.status === "loading" && <p className="text-zinc-500">Loading…</p>}

        {result.status === "error" && (
          <Alert>{result.error}. Check the endpoint in api/traffic.js and try again.</Alert>
        )}

        {done && result.rows.length === 0 && (
          <p className="text-zinc-500">This table returned no rows.</p>
        )}

        {done && result.rows.length > 0 && rows.length === 0 && (
          <p className="text-zinc-500">No readings for this day.</p>
        )}

        {done && rows.length > 0 && <DataTable rows={rows} allRows={result.rows} />}
      </div>
    </section>
  );
}
