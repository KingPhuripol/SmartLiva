import type { AgentId } from '../domain'

/** What each reader scored when it was measured. Shown next to its answer. */
export const EVIDENCE: Record<AgentId, string> = {
  fibrosis: 'แยกพังผืด F2 ขึ้นไปได้ AUROC 0.72 จากการตรวจ 730 ครั้ง เทียบกับ FibroScan',
  steatosis: 'งานทดลอง AUROC 0.85 จากผู้ป่วยเพียง 55 คน (ช่วงเชื่อมั่น 0.71–0.95) และอาจแม่นน้อยลงกับเครื่องอัลตราซาวด์อื่น',
  lesion: 'จาก 2,500 ภาพทดสอบ เตือนภาพที่มีรอยโรคได้ 89% และเตือนผิด 23% ของภาพที่ไม่มี หาตำแหน่ง HCC เจอ 65% และ CCA 64% กับโรงพยาบาลอื่นเตือนผิด 32%',
  fluke: 'คำนวณจากประวัติและผลเลือด ไม่ได้อ่านจากภาพ',
}
