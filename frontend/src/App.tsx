import { useCallback, useEffect, useRef, useState } from 'react'
import type {
  AgentId,
  AgentVerdict,
  ClinicalData,
  ImageIntake,
  PhysicianReview,
  Region,
  ReviewEventKind,
  StageId,
  StageStatus,
  StudyRecord,
} from './domain'
import { createReview } from './domain'
import { analysisPipeline, createIntake, decodeImage, saveReview } from './engine'
import { UI_ERRORS } from './config/messages'
import { TopBar } from './components/TopBar'
import { UploadScreen } from './components/UploadScreen'
import { PipelineScreen } from './components/screens/PipelineScreen'
import { RejectScreen } from './components/screens/RejectScreen'
import { StudyViewer } from './components/viewer/StudyViewer'
import type { AnnotationTool } from './components/viewer/LayerControls'
import { ReviewSheet } from './components/review/ReviewSheet'
import { PatientDialog } from './components/PatientDialog'
import { HistoryDialog } from './components/HistoryDialog'
import { PrintReport } from './components/PrintReport'
import { Toast } from './components/ui/Toast'

let eventSeq = 0

/** Applies a change and appends its event. Events are never edited or removed. */
function withEvent(
  review: PhysicianReview,
  change: Partial<PhysicianReview>,
  kind: ReviewEventKind,
  summary: string,
  agentId?: AgentId,
): PhysicianReview {
  eventSeq += 1
  const event = { eventId: `ev-${eventSeq}`, at: new Date().toISOString(), actor: 'physician' as const, kind, agentId, summary }
  return { ...review, ...change, events: [...review.events, event] }
}

export default function App() {
  const [intake, setIntake] = useState<ImageIntake | null>(null)
  const [study, setStudy] = useState<StudyRecord | null>(null)
  const [review, setReview] = useState<PhysicianReview | null>(null)
  const [statuses, setStatuses] = useState<Partial<Record<StageId, StageStatus>>>({})
  const [clinical, setClinical] = useState<ClinicalData | null>(null)
  const [editing, setEditing] = useState<AgentId | null>(null)
  const [tool, setTool] = useState<AnnotationTool>('none')
  const [dialog, setDialog] = useState<'patient' | 'history' | null>(null)
  const [saveState, setSaveState] = useState<'idle' | 'saving' | 'saved'>('idle')
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [toast, setToast] = useState<string | null>(null)
  const abortRef = useRef<AbortController | null>(null)

  useEffect(() => () => abortRef.current?.abort(), [])

  const reset = () => {
    abortRef.current?.abort()
    setIntake(null)
    setStudy(null)
    setReview(null)
    setUploadError(null)
    // The next image may be another patient.
    setClinical(null)
  }

  const run = async (next: ImageIntake) => {
    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller
    setIntake(next)
    setStudy(null)
    setReview(null)
    setStatuses({})
    setEditing(null)
    setTool('none')
    setSaveState('idle')
    const record = await analysisPipeline.run(next, {
      signal: controller.signal,
      onProgress: (p) => setStatuses((prev) => ({ ...prev, [p.stageId]: p.status })),
    })
    if (controller.signal.aborted) return
    setStudy(record)
    if (!record.halt) setReview(createReview(record.studyId, new Date().toISOString()))
  }

  const openFile = async (file: File) => {
    setUploadError(null)
    try {
      await run(createIntake(file, await decodeImage(file), clinical))
    } catch {
      setIntake(null)
      setUploadError(UI_ERRORS.unreadable)
    }
  }

  const openSample = async (name: string) => {
    const blob = await (await fetch(`/scans/${name}.jpg`)).blob()
    await openFile(new File([blob], `${name}.jpg`, { type: 'image/jpeg' }))
  }

  /** Any change after saving makes the saved copy out of date. */
  const update = (change: (r: PhysicianReview) => PhysicianReview) => {
    setSaveState('idle')
    setReview((r) => r && change(r))
  }

  const setVerdict = (verdict: AgentVerdict, kind: ReviewEventKind, summary: string) => {
    update((r) =>
      withEvent(r, { verdicts: { ...r.verdicts, [verdict.agentId]: verdict } }, kind, summary, verdict.agentId),
    )
    setEditing(null)
    setTool('none')
  }

  const setNote = useCallback((finalNote: string) => {
    setSaveState('idle')
    setReview((r) => r && { ...r, finalNote })
  }, [])

  const addMark = (region: Region) => {
    update((r) =>
      withEvent(r, { annotations: [...r.annotations, region] }, 'annotation_added', region.shape, region.linkedAgentId),
    )
    setTool('none')
  }

  const save = async () => {
    if (!study || !review) return
    setSaveState('saving')
    try {
      await saveReview(study, { ...review, completedAt: new Date().toISOString() })
      setSaveState('saved')
      setToast('บันทึกผลแล้ว')
    } catch {
      setSaveState('idle')
      setToast(UI_ERRORS.save)
    }
  }

  return (
    <>
      <div className="no-print flex h-dvh flex-col overflow-y-auto lg:overflow-hidden">
        <TopBar
          studyId={study?.studyId ?? null}
          busy={intake !== null && study === null}
          onReset={reset}
          onOpenHistory={() => setDialog('history')}
        />
        {!intake ? (
          <UploadScreen
            error={uploadError}
            hasPatientData={clinical !== null}
            onFile={openFile}
            onSample={openSample}
            onOpenPatient={() => setDialog('patient')}
          />
        ) : !study ? (
          <PipelineScreen imageUrl={intake.source} imageName={intake.fileName} statuses={statuses} />
        ) : study.halt || !review ? (
          <RejectScreen study={study} onRetry={() => run(intake)} onNewImage={reset} />
        ) : (
          <main className="flex flex-1 shrink-0 flex-col lg:min-h-0 lg:shrink lg:flex-row">
            <StudyViewer
              key={study.studyId}
              study={study}
              isolatedSource={editing}
              tool={tool}
              linkTo={editing}
              annotations={review.annotations}
              onAddAnnotation={addMark}
              highlightRegionId={null}
            />
            <ReviewSheet
              key={`sheet-${study.studyId}`}
              study={study}
              review={review}
              saveState={saveState}
              tool={tool}
              editing={editing}
              onEdit={(id) => {
                setEditing(id)
                setTool('none')
              }}
              onTool={setTool}
              onAgree={(agentId) =>
                setVerdict(
                  { agentId, verdict: 'correct', reviewedAt: new Date().toISOString() },
                  'verdict_set',
                  `${agentId}: correct`,
                )
              }
              onCorrect={(agentId, value, reason) =>
                setVerdict(
                  {
                    agentId,
                    verdict: 'incorrect',
                    correctedValue: value as AgentVerdict['correctedValue'],
                    reason,
                    reviewedAt: new Date().toISOString(),
                  },
                  'value_corrected',
                  `${agentId}: ${reason}`,
                )
              }
              onMarkLabel={(id, label) =>
                update((r) => ({
                  ...r,
                  annotations: r.annotations.map((a) => (a.regionId === id ? { ...a, label } : a)),
                }))
              }
              onMarkRemove={(id) =>
                update((r) =>
                  withEvent(r, { annotations: r.annotations.filter((a) => a.regionId !== id) }, 'annotation_removed', id),
                )
              }
              onNote={setNote}
              onAddHistory={() => setDialog('patient')}
              onSave={save}
            />
          </main>
        )}
      </div>

      {study && review && <PrintReport study={study} review={review} />}
      {dialog === 'patient' && (
        <PatientDialog
          initial={clinical}
          onClose={() => setDialog(null)}
          onSave={(data) => {
            setClinical(data)
            setDialog(null)
            if (study && intake && data) void run({ ...intake, clinical: data })
          }}
        />
      )}
      {dialog === 'history' && <HistoryDialog onClose={() => setDialog(null)} />}
      {toast && <Toast message={toast} onDismiss={() => setToast(null)} />}
    </>
  )
}
