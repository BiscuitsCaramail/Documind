import { ChevronLeft, ChevronRight, Loader2, Minus, Plus } from "lucide-react";
import { getDocument, GlobalWorkerOptions } from "pdfjs-dist";
import type { PDFDocumentProxy, RenderTask } from "pdfjs-dist";
import workerSrc from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import { useEffect, useRef, useState } from "react";

GlobalWorkerOptions.workerSrc = workerSrc;

interface PdfViewerProps {
  src: string;
  title?: string;
  /** Jump to this page whenever the value changes (e.g. from a citation chip). */
  page?: number;
}

export function PdfViewer({ src, title, page }: PdfViewerProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [pdf, setPdf] = useState<PDFDocumentProxy | null>(null);
  const [pageNumber, setPageNumber] = useState(1);
  const [zoom, setZoom] = useState(1);
  const [containerWidth, setContainerWidth] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    const loadingTask = getDocument({ url: src });

    setIsLoading(true);
    setError(null);
    setPdf(null);
    setPageNumber(1);

    void loadingTask.promise
      .then((document) => {
        if (cancelled) return;
        setPdf(document);
        setIsLoading(false);
      })
      .catch(() => {
        if (cancelled) return;
        setError("ไม่สามารถแสดงไฟล์ PDF นี้ได้");
        setIsLoading(false);
      });

    return () => {
      cancelled = true;
      void loadingTask.destroy();
    };
  }, [src]);

  useEffect(() => {
    const element = containerRef.current;
    if (!element) return;

    const observer = new ResizeObserver((entries) => {
      const width = entries[0]?.contentRect.width;
      if (width) setContainerWidth(width);
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (!pdf || !page) return;
    setPageNumber(Math.min(Math.max(1, page), pdf.numPages));
  }, [pdf, page]);

  useEffect(() => {
    if (!pdf || !canvasRef.current) return;

    let cancelled = false;
    let renderTask: RenderTask | null = null;

    void pdf
      .getPage(pageNumber)
      .then((page) => {
        const canvas = canvasRef.current;
        if (cancelled || !canvas) return;

        const baseViewport = page.getViewport({ scale: 1 });
        const availableWidth = Math.max(260, (containerWidth || 720) - 32);
        const fitScale = availableWidth / baseViewport.width;
        const viewport = page.getViewport({ scale: fitScale * zoom });
        const ratio = Math.min(window.devicePixelRatio || 1, 2);

        canvas.width = Math.floor(viewport.width * ratio);
        canvas.height = Math.floor(viewport.height * ratio);
        canvas.style.width = `${Math.floor(viewport.width)}px`;
        canvas.style.height = `${Math.floor(viewport.height)}px`;

        renderTask = page.render({
          canvas,
          viewport,
          transform: ratio === 1 ? undefined : [ratio, 0, 0, ratio, 0, 0],
        });
        return renderTask.promise;
      })
      .catch((caught: unknown) => {
        if (cancelled) return;
        if (caught instanceof Error && caught.name === "RenderingCancelledException") return;
        setError("แสดงหน้านี้ของ PDF ไม่ได้");
      });

    return () => {
      cancelled = true;
      renderTask?.cancel();
    };
  }, [pdf, pageNumber, zoom, containerWidth]);

  const totalPages = pdf?.numPages ?? 0;

  return (
    <div ref={containerRef} className="w-full min-w-0">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line/70 px-3 py-2">
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => setPageNumber((value) => Math.max(1, value - 1))}
            disabled={pageNumber <= 1 || isLoading}
            aria-label="หน้าก่อนหน้า"
            className="grid size-8 place-items-center rounded-full border border-line text-muted transition-colors hover:border-line-strong hover:text-ink disabled:opacity-40"
          >
            <ChevronLeft size={15} aria-hidden="true" />
          </button>
          <span className="min-w-[74px] text-center font-mono text-[11px] tabular-nums text-muted">
            {isLoading ? "— / —" : `${pageNumber} / ${totalPages}`}
          </span>
          <button
            type="button"
            onClick={() => setPageNumber((value) => Math.min(totalPages, value + 1))}
            disabled={pageNumber >= totalPages || isLoading}
            aria-label="หน้าถัดไป"
            className="grid size-8 place-items-center rounded-full border border-line text-muted transition-colors hover:border-line-strong hover:text-ink disabled:opacity-40"
          >
            <ChevronRight size={15} aria-hidden="true" />
          </button>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => setZoom((value) => Math.max(0.5, Number((value - 0.15).toFixed(2))))}
            disabled={isLoading || zoom <= 0.5}
            aria-label="ซูมออก"
            className="grid size-8 place-items-center rounded-full border border-line text-muted transition-colors hover:border-line-strong hover:text-ink disabled:opacity-40"
          >
            <Minus size={14} aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={() => setZoom(1)}
            title="พอดีความกว้าง"
            className="min-w-[54px] rounded-full border border-line px-2 py-1 font-mono text-[10px] tabular-nums text-muted transition-colors hover:border-line-strong hover:text-ink"
          >
            {Math.round(zoom * 100)}%
          </button>
          <button
            type="button"
            onClick={() => setZoom((value) => Math.min(3, Number((value + 0.15).toFixed(2))))}
            disabled={isLoading || zoom >= 3}
            aria-label="ซูมเข้า"
            className="grid size-8 place-items-center rounded-full border border-line text-muted transition-colors hover:border-line-strong hover:text-ink disabled:opacity-40"
          >
            <Plus size={14} aria-hidden="true" />
          </button>
        </div>
      </div>

      <div className="max-h-[74vh] overflow-auto bg-paper-deep/40 p-4">
        {isLoading && (
          <div className="grid h-[60vh] place-items-center">
            <div className="flex flex-col items-center gap-3">
              <Loader2 size={22} className="animate-spin text-muted" aria-hidden="true" />
              <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted">
                กำลังโหลด PDF
              </p>
            </div>
          </div>
        )}

        {error && !isLoading && (
          <div className="grid h-[40vh] place-items-center px-6 text-center">
            <p className="text-[13px] text-danger">{error}</p>
          </div>
        )}

        <div className={isLoading || error ? "hidden" : "flex justify-center"}>
          <canvas
            ref={canvasRef}
            aria-label={title ? `เนื้อหา PDF ${title} หน้า ${pageNumber}` : "เนื้อหา PDF"}
            className="rounded-lg bg-white shadow-card"
          />
        </div>
      </div>
    </div>
  );
}
