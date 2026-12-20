import { useState } from "react";
import { login } from "../api/auth";
import { Alert, Button, PasswordField, TextField, TrafficSignal } from "../components";

const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// onLogin(data) is called after a successful sign in with the server's response.
export default function LoginPage({ onLogin }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [status, setStatus] = useState("idle"); // idle | loading | success | error
  const [error, setError] = useState("");

  const busy = status === "loading" || status === "success";
  const signalColor = status === "loading" ? "amber" : status === "success" ? "green" : "red";
  const buttonText = {
    idle: "Iniciar sesión",
    error: "Iniciar sesión",
    loading: "Iniciando sesión…",
    success: "Sesión iniciada",
  }[status];

  async function handleSubmit(event) {
    event.preventDefault();
    if (busy) return;

    setStatus("loading");
    setError("");
    try {
      const data = await login({ email: email.trim(), password });
      setStatus("success");
      await pause(700); // lets the green light show before moving on
      onLogin?.(data);
    } catch (err) {
      setStatus("error");
      setError(err.message || "Algo salió mal. Probá de nuevo.");
    }
  }

  return (
    <div className="min-h-screen bg-[#e6e9eb] font-sans text-zinc-900">
      <div className="h-64 bg-[#1d2227]" />

      <main className="mx-auto -mt-44 w-full max-w-md px-5 pb-16">
        <div className="mb-6 flex items-center gap-4 text-white">
          <TrafficSignal lit={signalColor} />
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Monitor de tránsito</h1>
            <p className="text-zinc-300"></p>
          </div>
        </div>

        <form
          onSubmit={handleSubmit}
          noValidate
          className="rounded-2xl bg-white p-6 shadow-md ring-1 ring-black/5"
        >
          <div className="flex flex-col gap-5">
            <TextField
              label="Correo electrónico"
              type="email"
              autoComplete="username"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={busy}
            />
            <PasswordField
              label="Contraseña"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={busy}
            />
          </div>

          {status === "error" && <Alert className="mt-5">{error}</Alert>}

          <Button type="submit" fullWidth disabled={busy} className="mt-6">
            {buttonText}
          </Button>
        </form>
      </main>
    </div>
  );
}
