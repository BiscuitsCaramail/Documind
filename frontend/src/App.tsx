import { Route, Routes } from "react-router-dom";

import { AppShell } from "./components/AppShell";
import { NotFound } from "./pages/NotFound";
import { Overview } from "./pages/Overview";

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<Overview />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </AppShell>
  );
}
