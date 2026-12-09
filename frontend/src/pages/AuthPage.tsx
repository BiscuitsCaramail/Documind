import {
  ArrowRight,
  Eye,
  EyeOff,
  FileText,
  ListChecks,
  Loader2,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import type { FormEvent } from "react";
import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { BrandMark } from "../components/Brand";
import { useAuth } from "../context/AuthContext";
import { ApiError } from "../services/api";

type Mode = "login" | "register";

interface AuthPageProps {
  mode: Mode;
}

const highlights = [
  { icon: FileText, text: "อัปโหลด PDF แล้วได้ Summary ภาษาไทยพร้อม key points" },
  { icon: Sparkles, text: "AI สกัด Action Items เป็น Task Draft ให้ตรวจก่อนยืนยัน" },
  { icon: ListChecks, text: "จัดการงาน กำหนดส่ง และสถานะได้ในที่เดียว" },
  { icon: ShieldCheck, text: "ไฟล์และข้อมูลแยกตามผู้ใช้ พร้อม JWT rotation" },
];

export function AuthPage({ mode }: AuthPageProps) {
  const isLogin = mode === "login";
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname;

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [submitting, setSubmitting] = useState(false);

  const validate = (): boolean => {
    const next: Record<string, string> = {};
    if (!isLogin && !name.trim()) next.name = "กรุณากรอกชื่อ";
    if (!email.trim()) {
      next.email = "กรุณากรอกอีเมล";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      next.email = "รูปแบบอีเมลไม่ถูกต้อง";
    }
    if (!password) {
      next.password = "กรุณากรอกรหัสผ่าน";
    } else if (!isLogin && password.length < 8) {
      next.password = "รหัสผ่านต้องมีอย่างน้อย 8 ตัวอักษร";
    }
    if (!isLogin && confirmPassword !== password) {
      next.confirmPassword = "รหัสผ่านทั้งสองช่องไม่ตรงกัน";
    }
    setFieldErrors(next);
    return Object.keys(next).length === 0;
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    if (!validate()) return;

    setSubmitting(true);
    try {
      if (isLogin) {
        await login({ email: email.trim(), password });
      } else {
        await register({ name: name.trim(), email: email.trim(), password });
      }
      navigate(from || "/", { replace: true });
    } catch (caught) {
      setError(
        caught instanceof ApiError ? caught.message : "ดำเนินการไม่สำเร็จ กรุณาลองใหม่",
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-[1.05fr_1fr]">
      <section className="relative hidden overflow-hidden bg-ink p-10 text-white lg:flex lg:flex-col lg:justify-between">
        <div className="bg-dots absolute inset-0 opacity-60" aria-hidden="true" />
        <div
          className="absolute -bottom-40 -left-24 size-96 rounded-full bg-lime/10 blur-3xl"
          aria-hidden="true"
        />

        <div className="relative flex items-center gap-3">
          <BrandMark className="size-10" />
          <div>
            <p className="text-[15px] font-semibold tracking-tight">
              DocuMind <span className="text-lime">AI</span>
            </p>
            <p className="mt-0.5 font-mono text-[9px] uppercase tracking-[0.2em] text-white/35">
              Document intelligence
            </p>
          </div>
        </div>

        <div className="relative max-w-lg">
          <span className="inline-flex items-center gap-2 rounded-full border border-lime/25 bg-lime/10 px-3 py-1 font-mono text-[10px] uppercase tracking-[0.18em] text-lime">
            <Sparkles size={12} aria-hidden="true" />
            From document to action
          </span>
          <h1 className="mt-6 text-[42px] font-semibold leading-[1.12] tracking-tight">
            อ่านน้อยลง
            <br />
            ทำงานได้<span className="text-lime">มากขึ้น</span>
          </h1>
          <p className="mt-5 text-[14px] leading-7 text-white/55">
            เปลี่ยนรายงานประชุมและเอกสารยาว ๆ ให้เป็น Summary ที่อ่านเร็ว
            พร้อมรายการงานที่ต้องทำ โดยยังคงการตรวจสอบของคนก่อนยืนยัน
          </p>

          <ul className="mt-8 space-y-3">
            {highlights.map((item) => {
              const Icon = item.icon;
              return (
                <li key={item.text} className="flex items-start gap-3 text-[13px] text-white/65">
                  <span className="mt-0.5 grid size-7 shrink-0 place-items-center rounded-full border border-white/10 bg-white/5 text-lime">
                    <Icon size={14} aria-hidden="true" />
                  </span>
                  <span className="leading-6">{item.text}</span>
                </li>
              );
            })}
          </ul>
        </div>

        <p className="relative font-mono text-[10px] uppercase tracking-[0.2em] text-white/25">
          DocuMind AI · v1.0
        </p>
      </section>

      <section className="flex min-h-screen flex-col bg-paper">
        <div className="flex items-center gap-2.5 px-6 pt-6 lg:hidden">
          <BrandMark className="size-9" />
          <span className="text-sm font-semibold tracking-tight">
            DocuMind <span className="text-moss">AI</span>
          </span>
        </div>

        <div className="flex flex-1 items-center justify-center px-5 py-10 sm:px-8">
          <div className="w-full max-w-[420px]">
            <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-muted">
              {isLogin ? "Welcome back" : "Create account"}
            </p>
            <h2 className="mt-2 text-2xl font-semibold tracking-tight text-ink">
              {isLogin ? "เข้าสู่ระบบ" : "สมัครสมาชิก"}
            </h2>
            <p className="mt-2 text-[13px] leading-6 text-muted">
              {isLogin
                ? "ใช้บัญชีเดิมเพื่อกลับไปยังเอกสารและงานของคุณ"
                : "สร้างบัญชีเพื่อเริ่มเปลี่ยนเอกสารให้เป็นงานที่ต้องทำ"}
            </p>

            <form onSubmit={(event) => void submit(event)} className="mt-7 space-y-4" noValidate>
              {!isLogin && (
                <Field
                  label="ชื่อ"
                  value={name}
                  onChange={setName}
                  placeholder="เช่น สมชาย ใจดี"
                  autoComplete="name"
                  error={fieldErrors.name}
                />
              )}

              <Field
                label="อีเมล"
                type="email"
                value={email}
                onChange={setEmail}
                placeholder="you@example.com"
                autoComplete="email"
                error={fieldErrors.email}
              />

              <div>
                <label className="mb-1.5 block text-[12px] font-medium text-ink" htmlFor="password">
                  รหัสผ่าน
                </label>
                <div className="relative">
                  <input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    autoComplete={isLogin ? "current-password" : "new-password"}
                    placeholder={isLogin ? "รหัสผ่านของคุณ" : "อย่างน้อย 8 ตัวอักษร"}
                    className={`h-11 w-full rounded-xl border bg-white px-3.5 pr-11 text-[13px] text-ink outline-none transition-colors placeholder:text-muted/60 focus:border-moss focus:ring-2 focus:ring-moss/15 ${
                      fieldErrors.password ? "border-danger/60" : "border-line"
                    }`}
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((value) => !value)}
                    aria-label={showPassword ? "ซ่อนรหัสผ่าน" : "แสดงรหัสผ่าน"}
                    className="absolute right-1.5 top-1.5 grid size-8 place-items-center rounded-lg text-muted transition-colors hover:bg-paper-deep hover:text-ink"
                  >
                    {showPassword ? (
                      <EyeOff size={16} aria-hidden="true" />
                    ) : (
                      <Eye size={16} aria-hidden="true" />
                    )}
                  </button>
                </div>
                <FieldError message={fieldErrors.password} />
              </div>

              {!isLogin && (
                <Field
                  label="ยืนยันรหัสผ่าน"
                  type="password"
                  value={confirmPassword}
                  onChange={setConfirmPassword}
                  placeholder="พิมพ์รหัสผ่านอีกครั้ง"
                  autoComplete="new-password"
                  error={fieldErrors.confirmPassword}
                />
              )}

              {error && (
                <div
                  role="alert"
                  className="rounded-xl border border-danger/20 bg-danger/5 px-3.5 py-3 text-[12px] leading-6 text-danger"
                >
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={submitting}
                className="flex h-11 w-full items-center justify-center gap-2 rounded-xl bg-ink text-[13px] font-medium text-white transition-colors hover:bg-moss disabled:opacity-60"
              >
                {submitting ? (
                  <Loader2 size={16} className="animate-spin" aria-hidden="true" />
                ) : (
                  <ArrowRight size={16} aria-hidden="true" />
                )}
                {submitting
                  ? "กำลังดำเนินการ..."
                  : isLogin
                    ? "เข้าสู่ระบบ"
                    : "สร้างบัญชีและเข้าสู่ระบบ"}
              </button>
            </form>

            <p className="mt-6 text-center text-[12px] text-muted">
              {isLogin ? "ยังไม่มีบัญชี?" : "มีบัญชีอยู่แล้ว?"}{" "}
              <Link
                to={isLogin ? "/register" : "/login"}
                className="font-medium text-moss underline-offset-4 hover:underline"
              >
                {isLogin ? "สมัครสมาชิก" : "เข้าสู่ระบบ"}
              </Link>
            </p>
          </div>
        </div>

        <p className="px-6 pb-6 text-center text-[11px] text-muted/70">
          การใช้งานถือว่ายอมรับนโยบายการเก็บไฟล์ชั่วคราวเพื่อประมวลผล
        </p>
      </section>
    </div>
  );
}

interface FieldProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  type?: string;
  autoComplete?: string;
  error?: string;
}

function Field({
  label,
  value,
  onChange,
  placeholder,
  type = "text",
  autoComplete,
  error,
}: FieldProps) {
  return (
    <div>
      <label className="mb-1.5 block text-[12px] font-medium text-ink">
        {label}
      </label>
      <input
        type={type}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        autoComplete={autoComplete}
        className={`h-11 w-full rounded-xl border bg-white px-3.5 text-[13px] text-ink outline-none transition-colors placeholder:text-muted/60 focus:border-moss focus:ring-2 focus:ring-moss/15 ${
          error ? "border-danger/60" : "border-line"
        }`}
      />
      <FieldError message={error} />
    </div>
  );
}

function FieldError({ message }: { message?: string }) {
  if (!message) return null;
  return <p className="mt-1.5 text-[11px] text-danger">{message}</p>;
}
