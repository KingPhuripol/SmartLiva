<!-- Converted from CLAUDE.md on 2026-12-22 for Codex. CLAUDE.md is unchanged; keep both in step while Claude is still used. -->
# SmartLiva frontend

ลำดับงาน: รับภาพ, ตรวจความละเอียด, ยืนยันว่าเป็นตับ, วาดขอบเขตตับ, อ่านสี่เรื่อง, แพทย์ตรวจทีละเรื่อง, บันทึก

## กฎที่ห้ามละเมิด

1. ทิศทาง dependency คือ `domain/` ← `engine/` ← `components/` ห้าม import ย้อน
2. `Region.points` เก็บเป็นสัดส่วน 0..1 เสมอ แปลงเป็น pixel ที่ `components/viewer/ImageCanvas.tsx` ที่เดียว
3. `StudyRecord` ห้ามแก้หลัง pipeline จบ คำตัดสินของแพทย์อยู่ใน `PhysicianReview`
4. `PhysicianReview.events` เพิ่มได้อย่างเดียว
5. ตัวอ่านที่ตอบไม่ได้ต้องแสดงว่า "ไม่ได้ประเมิน" ห้ามใส่ค่าแทน เพราะ F0 ที่แต่งขึ้นอ่านเหมือนตับปกติ
6. verdict `incorrect` ต้องมี `reason`
7. พังผืดแสดงเป็นกลุ่มความเสี่ยง ระดับ F มาจากแพทย์เท่านั้น
8. ตัวเลขผลทดสอบใน `config/evidence.ts` ต้องตรงกับผลที่วัดจริง
9. ข้อความ error อยู่ใน `config/messages.ts`

## คำสั่ง

`npm run dev`, `npm run build` (ออกที่ `../public`), `npm run lint`

TypeScript เปิด `erasableSyntaxOnly` และ `verbatimModuleSyntax` สีและ token อยู่ใน `src/index.css` สีของตัวอ่านอยู่ใน `config/agentDisplay.ts`
