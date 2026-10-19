// Traffic light. `lit` is "red", "amber" or "green".
const LIGHTS = [
  {
    color: "red",
    on: "bg-red-500 shadow-[0_0_14px_3px_rgba(239,68,68,0.5)]",
    off: "bg-red-500/25",
  },
  {
    color: "amber",
    on: "bg-amber-400 shadow-[0_0_14px_3px_rgba(251,191,36,0.5)]",
    off: "bg-amber-400/25",
  },
  {
    color: "green",
    on: "bg-emerald-400 shadow-[0_0_14px_3px_rgba(52,211,153,0.55)]",
    off: "bg-emerald-400/25",
  },
];

export default function TrafficSignal({ lit = "green" }) {
  return (
    <div
      aria-hidden="true"
      className="flex shrink-0 flex-col gap-2 rounded-2xl bg-black/40 p-3 ring-1 ring-white/10"
    >
      {LIGHTS.map((light) => (
        <span
          key={light.color}
          className={`h-4 w-4 rounded-full transition-all duration-300 ${
            lit === light.color ? light.on : light.off
          }`}
        />
      ))}
    </div>
  );
}
