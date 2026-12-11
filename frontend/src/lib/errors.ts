export const ERROR_MESSAGES: Record<string, string> = {
  NETWORK_ERROR: "เชื่อมต่อเซิร์ฟเวอร์ไม่ได้ กรุณาตรวจสอบว่า API ทำงานอยู่",
  UNAUTHORIZED: "เซสชันหมดอายุ กรุณาเข้าสู่ระบบอีกครั้ง",
  INVALID_CREDENTIALS: "อีเมลหรือรหัสผ่านไม่ถูกต้อง",
  EMAIL_ALREADY_EXISTS: "อีเมลนี้ถูกใช้งานแล้ว",
  SIGNUP_DISABLED: "ระบบปิดการสมัครสมาชิกชั่วคราว",
  RATE_LIMITED: "พยายามบ่อยเกินไป กรุณารอสักครู่แล้วลองใหม่",
  VALIDATION_ERROR: "ข้อมูลไม่ถูกต้อง กรุณาตรวจสอบอีกครั้ง",
  INVALID_FILE_TYPE: "รองรับเฉพาะไฟล์ PDF เท่านั้น",
  FILE_TOO_LARGE: "ไฟล์มีขนาดใหญ่เกินกำหนด",
  INVALID_PDF: "ไฟล์นี้ไม่ใช่ PDF ที่อ่านได้ หรือมีรหัสผ่านป้องกัน",
  TOO_MANY_PAGES: "จำนวนหน้าเกินกำหนดของระบบ",
  DAILY_FILE_QUOTA_EXCEEDED: "อัปโหลดครบโควตารายวันแล้ว กรุณาลองใหม่พรุ่งนี้",
  DAILY_PAGE_QUOTA_EXCEEDED: "จำนวนหน้ารวมวันนี้ครบโควตาแล้ว กรุณาลองใหม่พรุ่งนี้",
  GLOBAL_QUOTA_EXCEEDED: "ระบบมีงานเข้าครบโควตาวันนี้แล้ว กรุณาลองใหม่พรุ่งนี้",
  DOCUMENT_NOT_FOUND: "ไม่พบเอกสารนี้",
  DOCUMENT_BUSY: "เอกสารกำลังประมวลผลอยู่ กรุณารอให้เสร็จก่อน",
  SUMMARY_NOT_FOUND: "ยังไม่มี Summary สำหรับเอกสารนี้",
  STORAGE_ERROR: "จัดเก็บไฟล์ไม่สำเร็จ กรุณาลองใหม่",
  NO_TEXT_LAYER: "PDF นี้ไม่มีข้อความที่อ่านได้ (อาจเป็นไฟล์สแกน)",
  PROCESSING_TIMEOUT: "ประมวลผลนานเกินกำหนด กรุณาลองประมวลผลใหม่",
  QUEUE_TIMEOUT: "คิวประมวลผลไม่ตอบสนอง กรุณาลองใหม่",
  AI_ERROR: "AI ประมวลผลไม่สำเร็จ กรุณาลองประมวลผลใหม่",
  AI_RATE_LIMITED: "AI ถูกใช้งานครบโควตาชั่วคราว กรุณาลองใหม่ภายหลัง",
  TASK_NOT_FOUND: "ไม่พบงานนี้",
  INVALID_STATUS_TRANSITION: "ไม่สามารถเปลี่ยนสถานะงานในลำดับนี้ได้",
  DOCUMENT_NOT_READY: "เอกสารยังประมวลผลไม่เสร็จ กรุณารอให้เสร็จก่อนแชท",
  DOCUMENT_NOT_INDEXED: "เอกสารนี้ยังไม่มีดัชนีค้นหา กรุณาสั่งประมวลผลใหม่",
  CHAT_SESSION_NOT_FOUND: "ไม่พบแชทนี้",
  CHAT_AI_UNAVAILABLE: "AI ไม่พร้อมใช้งานชั่วคราว กรุณาลองใหม่ภายหลัง",
  NOTIFICATION_NOT_FOUND: "ไม่พบการแจ้งเตือนนี้",
  AI_QUOTA_EXHAUSTED:
    "โควตา AI ของวันนี้ใกล้หมด ระบบหยุดประมวลผลชั่วคราวและจะกลับมาทำงานเองหลังเที่ยงคืน",
};

export function translateErrorCode(code?: string | null, fallback?: string): string {
  if (code && ERROR_MESSAGES[code]) return ERROR_MESSAGES[code];
  return fallback || "เกิดข้อผิดพลาดบางอย่าง กรุณาลองใหม่";
}
