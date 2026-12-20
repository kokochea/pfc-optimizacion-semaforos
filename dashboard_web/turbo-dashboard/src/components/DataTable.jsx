import { formatCell, getColumns, isNumeric, labelFor } from "../lib/tableUtils";

// Columns that are never shown: date and source are already visible in the
// page controls, and `id` is only used as the React key.
const HIDDEN_COLUMNS = ["id", "recordDate", "source"];

// Spanish column titles, keyed by the English label that labelFor() produces.
// Anything not listed here falls back to labelFor() as is.
const LABELS_ES = {
  Hour: "Hora",
  "Avg wait": "Espera prom.",
  "Avg delay": "Demora prom.",
  Volume: "Volumen",
  "Cycle len": "Largo de ciclo",
};

const headerLabel = (key) => {
  const label = key === "hour" ? "Hour" : labelFor(key);
  return LABELS_ES[label] ?? label;
};

// `rows` are the rows to show. `allRows` are all loaded rows, so the
// columns stay the same when you switch days.
export default function DataTable({ rows, allRows }) {
  const columns = getColumns(allRows).filter((key) => !HIDDEN_COLUMNS.includes(key));

  return (
    <div className="max-h-[380px] overflow-auto rounded-xl border border-zinc-200">
      <table className="w-full border-collapse text-sm tabular-nums">
        <thead>
          <tr>
            {columns.map((key) => (
              <th
                key={key}
                className={`sticky top-0 z-10 whitespace-nowrap border-b border-zinc-200 bg-zinc-50 px-4 py-2.5 font-semibold text-zinc-600 ${
                  isNumeric(allRows, key) ? "text-right" : "text-left"
                }`}
              >
                {headerLabel(key)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr
              key={`${row.id.recordDate}-${row.id.hour}-${row.id.source}`}
              className="border-b border-zinc-100 transition-colors last:border-b-0 even:bg-zinc-50/70 hover:bg-amber-50"
            >
              {columns.map((key) => (
                <td
                  key={key}
                  className={`whitespace-nowrap px-4 py-2.5 ${
                    isNumeric(allRows, key) ? "text-right" : "text-left"
                  }`}
                >
                  {formatCell(key, row[key])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
