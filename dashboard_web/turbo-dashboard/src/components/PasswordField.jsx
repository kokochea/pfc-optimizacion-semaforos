import { useState } from "react";
import TextField from "./TextField";

// TextField with a Show / Hide toggle.
export default function PasswordField({ label = "Password", ...props }) {
  const [visible, setVisible] = useState(false);

  return (
    <TextField
      {...props}
      label={label}
      type={visible ? "text" : "password"}
      trailing={
        <button
          type="button"
          onClick={() => setVisible((v) => !v)}
          aria-pressed={visible}
          className="absolute inset-y-0 right-0 rounded-r-lg px-3 text-sm font-medium text-zinc-600 hover:text-zinc-900 focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-zinc-900"
        >
          {visible ? "Hide" : "Show"}
        </button>
      }
    />
  );
}
