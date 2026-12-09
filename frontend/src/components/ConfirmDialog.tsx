import { Modal } from "./Modal";

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  danger?: boolean;
  loading?: boolean;
  onConfirm: () => void;
  onClose: () => void;
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = "ยืนยัน",
  danger = false,
  loading = false,
  onConfirm,
  onClose,
}: ConfirmDialogProps) {
  return (
    <Modal
      open={open}
      title={title}
      description={description}
      onClose={onClose}
      size="sm"
      footer={
        <>
          <button
            type="button"
            onClick={onClose}
            className="inline-flex h-9 items-center rounded-full border border-line bg-white px-4 text-[12px] font-medium text-muted transition-colors hover:border-line-strong hover:text-ink"
          >
            ยกเลิก
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={loading}
            className={`inline-flex h-9 items-center rounded-full px-4 text-[12px] font-medium text-white transition-colors disabled:opacity-60 ${
              danger ? "bg-danger hover:bg-danger/90" : "bg-ink hover:bg-moss"
            }`}
          >
            {loading ? "กำลังดำเนินการ..." : confirmLabel}
          </button>
        </>
      }
    >
      <p className="text-[13px] leading-7 text-muted">{description}</p>
    </Modal>
  );
}
