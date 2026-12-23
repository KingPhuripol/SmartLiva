import type { StageId } from '../domain'

export interface StageLabel {
  title: string
  detail: string
}

/** Physician-facing names for each pipeline stage. */
export const STAGE_LABELS: Record<StageId, StageLabel> = {
  intake: { title: 'รับภาพ', detail: 'อ่านไฟล์และวัดขนาด' },
  quality: { title: 'ตรวจความละเอียด', detail: 'ต้องไม่ต่ำกว่า 512 x 384 พิกเซล' },
  organ: { title: 'ยืนยันว่าเป็นภาพตับ', detail: 'ถ้าเป็นอวัยวะอื่นหรือไม่แน่ใจ ระบบจะหยุดที่นี่' },
  segmentation: { title: 'วาดขอบเขตตับ', detail: 'ตัวอ่านทุกตัวดูเฉพาะในขอบเขตนี้' },
  agents: { title: 'อ่านสี่เรื่อง', detail: 'พังผืด ไขมัน รอยโรค และความเสี่ยงพยาธิใบไม้ตับ' },
  report: { title: 'พร้อมให้แพทย์ตรวจ', detail: '' },
}
