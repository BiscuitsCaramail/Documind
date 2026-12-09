import { CloudUpload, FileUp } from "lucide-react";
import { useRef, useState } from "react";

interface UploadDropzoneProps {
  onSelect: (file: File) => void;
  disabled?: boolean;
  progress?: number | null;
  hint?: string;
}

export function UploadDropzone({
  onSelect,
  disabled = false,
  progress = null,
  hint,
}: UploadDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  const uploading = progress !== null && disabled;

  const handleFiles = (files: FileList | null) => {
    if (!files || files.length === 0) return;
    onSelect(files[0]);
  };

  return (
    <div
      onDragOver={(event) => {
        event.preventDefault();
        if (!disabled) setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        if (!disabled) handleFiles(event.dataTransfer.files);
      }}
      className={`relative overflow-hidden rounded-2xl border-2 border-dashed p-6 text-center transition-colors ${
        dragging
          ? "border-moss bg-lime/10"
          : "border-line-strong/70 bg-white/60 hover:border-line-strong"
      } ${disabled ? "opacity-70" : ""}`}
    >
      <input
        ref={inputRef}
        type="file"
        accept="application/pdf,.pdf"
        className="sr-only"
        disabled={disabled}
        onChange={(event) => {
          handleFiles(event.target.files);
          event.target.value = "";
        }}
      />

      <div className="mx-auto flex max-w-md flex-col items-center">
        <span className="grid size-12 place-items-center rounded-full bg-ink text-lime">
          <CloudUpload size={22} aria-hidden="true" />
        </span>
        <p className="mt-4 text-sm font-medium text-ink">
          {uploading ? "กำลังอัปโหลด..." : "ลากไฟล์ PDF มาวาง หรือเลือกไฟล์"}
        </p>
        <p className="mt-1 text-[12px] leading-6 text-muted">
          {hint ?? "PDF ที่มี text layer, ไม่เกิน 20 MB และไม่เกิน 100 หน้า"}
        </p>

        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          disabled={disabled}
          className="mt-4 inline-flex h-9 items-center gap-2 rounded-full bg-ink px-4 text-[12px] font-medium text-white transition-colors hover:bg-moss disabled:opacity-60"
        >
          <FileUp size={14} aria-hidden="true" />
          เลือกไฟล์ PDF
        </button>
      </div>

      {progress !== null && (
        <div className="mt-5">
          <div className="h-1.5 overflow-hidden rounded-full bg-paper-deep">
            <div
              className="h-full rounded-full bg-moss transition-[width] duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
          <p className="mt-2 font-mono text-[10px] uppercase tracking-[0.16em] text-muted">
            {progress}%
          </p>
        </div>
      )}
    </div>
  );
}
