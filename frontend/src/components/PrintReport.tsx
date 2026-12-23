import type { PhysicianReview, StudyRecord } from '../domain'
import { AGENT_IDS } from '../domain'
import { AGENT_DISPLAY } from '../config/agentDisplay'
import { aiAnswer, formatAgentValue } from '../lib/agentFormat'

/** One A4 page. Hidden on screen. */
export function PrintReport({ study, review }: { study: StudyRecord; review: PhysicianReview }) {
  return (
    <article className="print-sheet">
      <h1 className="text-[20pt] font-semibold">รายงานอัลตราซาวด์ตับ</h1>
      <p className="tnum">
        {study.studyId} วันที่ {new Date(study.createdAt).toLocaleString('th-TH', { dateStyle: 'long', timeStyle: 'short' })}
      </p>
      <img src={study.intake.source} alt="" className="my-4 max-h-[85mm]" />
      <table className="w-full border-collapse text-left">
        <thead>
          <tr className="border-b">
            <th className="py-1.5">เรื่อง</th>
            <th>ระบบอ่านได้</th>
            <th>แพทย์</th>
          </tr>
        </thead>
        <tbody>
          {AGENT_IDS.map((id) => {
            const out = study.agents[id]
            const verdict = review.verdicts[id]
            return (
              <tr key={id} className="border-b">
                <td className="py-1.5">{AGENT_DISPLAY[id].label}</td>
                <td>{out ? aiAnswer(out) : 'ไม่ได้ประเมิน'}</td>
                <td>
                  {verdict?.verdict === 'incorrect'
                    ? `แก้เป็น ${formatAgentValue(id, verdict.correctedValue)}`
                    : verdict?.verdict === 'correct'
                      ? 'เห็นด้วย'
                      : ''}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
      <p className="mt-4 whitespace-pre-line">{review.finalNote}</p>
      <p className="mt-12">ลงชื่อแพทย์ ................................................................</p>
      <p className="mt-6 text-[9pt]">SmartLiva เป็นต้นแบบงานวิจัย ใช้ประกอบการอ่านของแพทย์ ไม่ใช้แทนการวินิจฉัย</p>
    </article>
  )
}
