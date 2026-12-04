import { ArrowLeft } from "lucide-react";
import { Link } from "react-router-dom";

export function NotFound() {
  return (
    <main className="flex min-h-[calc(100vh-4rem)] items-center justify-center px-5 py-12 lg:min-h-screen">
      <div className="animate-rise w-full max-w-md rounded-[28px] border border-line bg-white p-8 text-center shadow-card">
        <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-muted">Error 404</p>
        <p className="mt-4 font-mono text-7xl font-medium tracking-tight text-moss">404</p>
        <h1 className="mt-4 text-xl font-semibold tracking-tight">ไม่พบหน้าที่คุณกำลังหา</h1>
        <p className="mt-2 text-sm leading-6 text-muted">
          หน้านี้อาจถูกย้าย ถูกลบ หรือยังไม่ได้เริ่มพัฒนาใน Phase นี้
        </p>
        <Link
          to="/"
          className="mt-6 inline-flex h-10 items-center gap-2 rounded-full bg-ink px-4 text-[13px] font-medium text-white transition-colors hover:bg-moss focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-moss focus-visible:ring-offset-2"
        >
          <ArrowLeft size={14} aria-hidden="true" />
          กลับไปภาพรวม
        </Link>
      </div>
    </main>
  );
}
