import { useState } from 'react'
import type { AgentId, PhysicianReview, StudyRecord } from '../../domain'
import { AGENT_IDS, pendingAgents } from '../../domain'
import { AGENT_DISPLAY } from '../../config/agentDisplay'
import type { AnnotationTool } from '../viewer/LayerControls'
import { ReaderRow } from './ReaderRow'
import { ReportDraft } from './ReportDraft'

interface ReviewSheetProps {
  study: StudyRecord
  review: PhysicianReview
  saveState: 'idle' | 'saving' | 'saved'
  tool: AnnotationTool
  editing: AgentId | null
  onEdit: (agentId: AgentId | null) => void
  onTool: (tool: AnnotationTool) => void
  onAgree: (agentId: AgentId) => void
  onCorrect: (agentId: AgentId, value: unknown, reason: string) => void
  onMarkLabel: (regionId: string, label: string) => void
  onMarkRemove: (regionId: string) => void
  onNote: (text: string) => void
  onAddHistory: () => void
  onSave: () => void
}

export function ReviewSheet(props: ReviewSheetProps) {
  const { study, review, saveState, editing } = props
  const assessed = AGENT_IDS.filter((id) => study.agents[id])
  const [drafting, setDrafting] = useState(false)
  const left = pendingAgents(review, assessed).length

  return (
    <section className="bg-card flex min-h-0 flex-col lg:w-[44%]">
      <div className="min-h-0 flex-1 lg:overflow-y-auto">
        <h1 className="border-line border-b px-6 py-5 text-[1.7rem] font-semibold lg:px-8">ผลที่ระบบอ่านได้</h1>
        <ul>
          {AGENT_IDS.map((id) => {
            const output = study.agents[id]
            if (output) {
              return (
                <ReaderRow
                  key={id}
                  output={output}
                  verdict={review.verdicts[id]}
                  marks={review.annotations.filter((r) => r.linkedAgentId === id)}
                  tool={props.tool}
                  editing={editing === id}
                  onEdit={(open) => props.onEdit(open ? id : null)}
                  onTool={props.onTool}
                  onAgree={() => props.onAgree(id)}
                  onCorrect={(value, reason) => props.onCorrect(id, value, reason)}
                  onMarkLabel={props.onMarkLabel}
                  onMarkRemove={props.onMarkRemove}
                />
              )
            }
            return (
              <li key={id} className="border-line border-b px-6 py-5 lg:px-8">
                <h3 className="text-ink-muted font-medium">{AGENT_DISPLAY[id].label}</h3>
                <p className="mt-0.5 text-[1.3rem] font-semibold">ไม่ได้ประเมิน</p>
                <p className="mt-1">{study.agentErrors[id]}</p>
                {/* Reading again starts a new review, so only offer it before any work is done. */}
                {id === 'fluke' && !study.intake.clinical?.history && review.events.length === 0 && (
                  <button
                    type="button"
                    className="text-primary mt-1 min-h-11 cursor-pointer font-medium underline underline-offset-4"
                    onClick={props.onAddHistory}
                  >
                    กรอกประวัติแล้วอ่านใหม่
                  </button>
                )}
              </li>
            )
          })}
        </ul>
        <ReportDraft study={study} review={review} onNote={props.onNote} onDrafting={setDrafting} />
      </div>
      <footer className="border-line bg-card sticky bottom-0 z-10 flex flex-wrap items-center gap-3 border-t px-6 py-4 lg:px-8">
        <p className="text-ink-muted tnum mr-auto max-sm:w-full">
          {saveState === 'saved'
            ? 'บันทึกไว้ในเครื่องที่รันระบบแล้ว'
            : left > 0
              ? `ยังไม่ได้ตรวจ ${left} จาก ${assessed.length} เรื่อง`
              : drafting
                ? 'กำลังร่างรายงาน'
                : 'ตรวจครบแล้ว'}
        </p>
        <button type="button" className="btn btn-quiet" disabled={left > 0 || drafting} onClick={() => window.print()}>
          พิมพ์
        </button>
        <button
          type="button"
          className="btn btn-primary"
          disabled={left > 0 || drafting || assessed.length === 0 || saveState !== 'idle'}
          onClick={props.onSave}
        >
          {saveState === 'saved' ? 'บันทึกแล้ว' : 'บันทึกผล'}
        </button>
      </footer>
    </section>
  )
}
