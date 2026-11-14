import { useState } from "react";
import { Navigate, Route, Routes, useNavigate } from "react-router";
import LoginPage from "./pages/LoginPage";
import TrafficPage from "./pages/TrafficPage";

// Only shows its children when logged in, otherwise sends you to /login.
function RequireAuth({ session, children }) {
  return session ? children : <Navigate to="/login" replace />;
}

export default function App() {
  const [session, setSession] = useState(null);
  const navigate = useNavigate();

  function handleLogin(userData) {
    setSession(userData); // <-- Update the session state here!
    navigate("/traffic", { replace: true });
  }

  return (
    <Routes>
      <Route path="/login" element={<LoginPage onLogin={handleLogin} />} />
      <Route
        path="/traffic"
        element={
          <RequireAuth session={session}>
            <TrafficPage />
          </RequireAuth>
        }
      />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}

