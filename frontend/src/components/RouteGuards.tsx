import { Navigate, Outlet, useLocation } from "react-router-dom";

import { BrandMark } from "./Brand";
import { useAuth } from "../context/AuthContext";

export function FullPageLoader({ label = "กำลังโหลด..." }: { label?: string }) {
  return (
    <div className="grid min-h-screen place-items-center bg-paper">
      <div className="flex flex-col items-center gap-4">
        <BrandMark className="size-11 animate-pulse" />
        <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-muted">{label}</p>
      </div>
    </div>
  );
}

export function ProtectedRoute() {
  const { status } = useAuth();
  const location = useLocation();

  if (status === "loading") return <FullPageLoader label="กำลังตรวจสอบเซสชัน" />;
  if (status === "anonymous") {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }
  return <Outlet />;
}

export function GuestRoute() {
  const { status } = useAuth();
  const location = useLocation();
  const from = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname;

  if (status === "loading") return <FullPageLoader label="กำลังตรวจสอบเซสชัน" />;
  if (status === "authenticated") return <Navigate to={from || "/"} replace />;
  return <Outlet />;
}
