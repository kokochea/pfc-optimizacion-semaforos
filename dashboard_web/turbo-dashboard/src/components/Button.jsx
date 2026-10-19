// Primary (amber) button. Pass fullWidth for form buttons.
export default function Button({
  children,
  fullWidth = false,
  type = "button",
  className = "",
  ...props
}) {
  return (
    <button
      type={type}
      className={`rounded-lg bg-amber-400 px-5 font-semibold text-zinc-900 transition hover:bg-amber-300 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-zinc-900 active:translate-y-px disabled:cursor-progress disabled:opacity-60 ${
        fullWidth ? "w-full py-3" : "py-2.5"
      } ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
