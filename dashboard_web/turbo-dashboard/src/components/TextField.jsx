import { useId } from "react";

const inputClass =
  "w-full rounded-lg border border-zinc-300 bg-white px-3.5 py-2.5 text-base placeholder:text-zinc-400 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-zinc-900 disabled:bg-zinc-100 disabled:text-zinc-500";

// Label + input. Any extra props (type, value, onChange, required, ...) go to the input.
// `trailing` is an optional element shown inside the right edge of the input.
export default function TextField({ label, id, trailing, ...inputProps }) {
  const autoId = useId();
  const inputId = id ?? autoId;

  return (
    <div>
      <label htmlFor={inputId} className="mb-1.5 block text-sm font-semibold text-zinc-700">
        {label}
      </label>
      <div className="relative">
        <input
          id={inputId}
          className={`${inputClass} ${trailing ? "pr-16" : ""}`}
          {...inputProps}
        />
        {trailing}
      </div>
    </div>
  );
}
