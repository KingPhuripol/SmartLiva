import { useState } from 'react'
import type { ClinicalData, LabData, PatientHistory } from '../domain'
import { fib4 } from '../lib/fib4'
import { Dialog } from './ui/Dialog'

const RISKS: Array<[keyof PatientHistory, string]> = [
  ['raw_fish_consumption', 'กินปลาน้ำจืดดิบ'],
  ['fluke_infection_history', 'เคยติดพยาธิใบไม้ตับ'],
  ['family_cancer_history', 'ครอบครัวมีมะเร็งท่อน้ำดี'],
  ['endemic_area', 'อยู่ในพื้นที่ระบาด'],
  ['hbv_positive', 'ไวรัสตับอักเสบบี'],
  ['hcv_positive', 'ไวรัสตับอักเสบซี'],
  ['alcohol_history', 'ดื่มแอลกอฮอล์ประจำ'],
  ['diabetes', 'เบาหวาน'],
]
const LABS: Array<[keyof LabData, string, string]> = [
  ['ast', 'AST', 'U/L'],
  ['alt', 'ALT', 'U/L'],
  ['platelets', 'Platelets', '10^9/L'],
  ['alp', 'ALP', 'U/L'],
  ['ca19_9', 'CA 19-9', 'U/mL'],
]

interface PatientDialogProps {
  initial: ClinicalData | null
  onSave: (data: ClinicalData | null) => void
  onClose: () => void
}

export function PatientDialog({ initial, onSave, onClose }: PatientDialogProps) {
  const [history, setHistory] = useState<PatientHistory>(initial?.history ?? {})
  const [lab, setLab] = useState<LabData>(initial?.lab ?? {})
  const score = fib4(history.age, lab.ast, lab.alt, lab.platelets)
  const num = (text: string) => (text === '' ? undefined : Number(text))

  return (
    <Dialog title="ข้อมูลผู้ป่วย" onClose={onClose}>
      <form
        className="px-6 pt-5 pb-6"
        onSubmit={(e) => {
          e.preventDefault()
          onSave({ history, lab })
        }}
      >
        <p className="text-ink-muted">ใช้คำนวณความเสี่ยงพยาธิใบไม้ตับและ FIB-4 ไม่ต้องกรอกชื่อหรือเลขประจำตัวผู้ป่วย</p>
        <div className="mt-5 grid grid-cols-2 gap-4 sm:grid-cols-3">
          <label>
            อายุ (ปี)
            <input
              type="number"
              min={1}
              max={120}
              className="field tnum mt-1"
              value={history.age ?? ''}
              onChange={(e) => setHistory({ ...history, age: num(e.target.value) })}
            />
          </label>
          <label>
            เพศ
            <select
              className="field mt-1"
              value={history.gender ?? ''}
              onChange={(e) => setHistory({ ...history, gender: (e.target.value || undefined) as PatientHistory['gender'] })}
            >
              <option value="">ไม่ระบุ</option>
              <option value="F">หญิง</option>
              <option value="M">ชาย</option>
            </select>
          </label>
        </div>

        <fieldset className="mt-6">
          <legend className="text-[1.1rem] font-semibold">ประวัติ</legend>
          <div className="mt-1 grid sm:grid-cols-2">
            {RISKS.map(([key, label]) => (
              <label key={key} className="flex min-h-11 cursor-pointer items-center gap-3">
                <input
                  type="checkbox"
                  className="accent-primary h-5 w-5"
                  checked={Boolean(history[key])}
                  onChange={(e) => setHistory({ ...history, [key]: e.target.checked })}
                />
                {label}
              </label>
            ))}
          </div>
        </fieldset>

        <fieldset className="mt-5">
          <legend className="text-[1.1rem] font-semibold">ผลเลือด</legend>
          <div className="mt-2 grid grid-cols-2 gap-4 sm:grid-cols-3">
            {LABS.map(([key, label, unit]) => (
              <label key={key}>
                {label} <span className="text-ink-muted text-[0.9rem]">({unit})</span>
                <input
                  type="number"
                  min={0}
                  step="any"
                  className="field tnum mt-1"
                  value={lab[key] ?? ''}
                  onChange={(e) => setLab({ ...lab, [key]: num(e.target.value) })}
                />
              </label>
            ))}
          </div>
        </fieldset>

        {score && (
          <p className="bg-sunken tnum mt-5 rounded-lg px-4 py-3">
            FIB-4 ได้ <strong>{score.score.toFixed(2)}</strong> ความเสี่ยงพังผืด{score.tier}
          </p>
        )}

        <div className="mt-6 flex gap-3">
          <button className="btn btn-primary">ใช้ข้อมูลนี้</button>
          <button type="button" className="btn btn-quiet" onClick={() => onSave(null)}>
            ล้างข้อมูล
          </button>
        </div>
      </form>
    </Dialog>
  )
}
