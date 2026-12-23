import { useEffect, useState } from 'react'
import type { PhysicianReview, StudyRecord } from '../../domain'
import { draftReport, findingsFor } from '../../engine'
import type { Draft } from '../../engine'
import { UI_ERRORS } from '../../config/messages'

interface ReportDraftProps {
  study: StudyRecord
  review: PhysicianReview
  onNote: (text: string) => void
  /** True while the text on screen may not match the findings. */
  onDrafting: (drafting: boolean) => void
}

/** The draft follows the findings until the physician types; after that it is theirs. */
export function ReportDraft({ study, review, onNote, onDrafting }: ReportDraftProps) {
  const [draft, setDraft] = useState<Draft | null>(null)
  const [failed, setFailed] = useState(false)
  const [edited, setEdited] = useState(false)
  const [round, setRound] = useState(0)
  const findings = JSON.stringify(findingsFor(study, review))
  const [drafted, setDrafted] = useState('')

  useEffect(() => {
    if (edited) return
    const abort = new AbortController()
    onDrafting(true)
    draftReport(JSON.parse(findings), abort.signal).then(
      (d) => {
        setDraft(d)
        setDrafted(findings)
        setFailed(false)
        onNote(d.text)
        onDrafting(false)
      },
      () => {
        if (abort.signal.aborted) return
        setFailed(true)
        // The old draft described older findings.
        onNote('')
        onDrafting(false)
      },
    )
    return () => {
      abort.abort()
      onDrafting(false)
    }
  }, [findings, edited, round, onNote, onDrafting])

  const stale = edited && drafted !== findings
  return (
    <section className="px-6 py-6 lg:px-8">
      <div className="flex flex-wrap items-baseline gap-x-3">
        <h2 className="text-[1.3rem] font-semibold">ร่างรายงาน</h2>
        <p className="text-ink-muted">
          {edited
            ? 'แพทย์แก้แล้ว'
            : draft && 'เขียนจากแม่แบบตามผลด้านบน'}
        </p>
      </div>
      <textarea
        aria-label="ร่างรายงาน"
        rows={7}
        value={review.finalNote}
        onChange={(e) => {
          setEdited(true)
          onNote(e.target.value)
        }}
        className="field mt-3 leading-[1.75]"
      />
      {failed && <p className="text-alert-ink mt-2">{UI_ERRORS.draft}</p>}
      {stale && <p className="text-modified-ink mt-2">ผลด้านบนเปลี่ยนหลังจากร่างนี้ ตรวจข้อความอีกครั้งก่อนบันทึก</p>}
      {(edited || failed) && (
        <button
          type="button"
          className="text-primary mt-1 min-h-11 cursor-pointer font-medium underline underline-offset-4"
          onClick={() => {
            setEdited(false)
            setRound((n) => n + 1)
          }}
        >
          ร่างใหม่จากผลล่าสุด
        </button>
      )}
    </section>
  )
}
