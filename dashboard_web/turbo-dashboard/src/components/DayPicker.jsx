import StepButton from "./StepButton";
import { formatDay } from "../lib/tableUtils";

// Previous / next arrows around a dropdown of the available days.
export default function DayPicker({ days, day, onChange }) {
  const index = days.indexOf(day);

  return (
    <div className="flex items-center gap-2">
      <StepButton
        label="Previous day"
        disabled={index <= 0}
        onClick={() => onChange(days[index - 1])}
      >
        ‹
      </StepButton>

      <select
        value={day}
        onChange={(e) => onChange(e.target.value)}
        aria-label="Day to show"
        className="rounded-lg border border-zinc-300 bg-white px-3 py-2 font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-zinc-900"
      >
        {days.map((d) => (
          <option key={d} value={d}>
            {formatDay(d)}
          </option>
        ))}
      </select>

      <StepButton
        label="Next day"
        disabled={index >= days.length - 1}
        onClick={() => onChange(days[index + 1])}
      >
        ›
      </StepButton>
    </div>
  );
}
