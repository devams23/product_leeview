import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/layout/AppShell";
import { Overview } from "./pages/Overview";
import { History } from "./pages/History";
import { SessionDetail } from "./pages/SessionDetail";
import { NotFound } from "./pages/NotFound";
import { Profile } from "./pages/Profile";
import { Analytics } from "./pages/Analytics";

/** A local install has one user and no sign-in, so every page opens straight away. */
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppShell />}>
          <Route path="/dashboard" element={<Overview />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/history" element={<History />} />
          <Route path="/session/:sessionId" element={<SessionDetail />} />
          <Route path="/profile" element={<Profile />} />
        </Route>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/settings" element={<Navigate to="/profile" replace />} />
        <Route path="/login" element={<Navigate to="/dashboard" replace />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </BrowserRouter>
  );
}
