import type { AgentId, LesionResult, PhysicianReview, StudyRecord } from '../../domain'
import { buildTrainingFeedback } from '../../domain'
import { formatAgentValue } from '../../lib/agentFormat'
import { LIVER_US_SERVICE } from '../../config/service'

export interface Draft {
  text: string
}

export interface SavedReview {
  id: number
  study_id: string
  filename: string
  timestamp: string
  raw_payload: string
}

async function post<T>(path: string, body: unknown, signal?: AbortSignal): Promise<T> {
  const res = await fetch(LIVER_US_SERVICE.baseUrl + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })
  if (!res.ok) throw new Error(`${path} ${res.status}`)
  return res.json()
}

/** The physician's value wins. A reader that did not answer stays null. */
export function findingsFor(study: StudyRecord, review: PhysicianReview) {
  const corrected = (id: AgentId) =>
    review.verdicts[id]?.verdict === 'incorrect' ? review.verdicts[id]?.correctedValue : undefined
  const lesion = (corrected('lesion') ?? study.agents.lesion?.value) as LesionResult | undefined
  return {
    // The model reports a risk group; only a physician reports a stage.
    fibrosis: corrected('fibrosis') ?? null,
    fibrosis_risk: study.agents.fibrosis?.headline?.replace('เสี่ยง', '') ?? null,
    // "น่าจะ" marks the model's answer; the physician's has none.
    steatosis: corrected('steatosis')
      ? formatAgentValue('steatosis', corrected('steatosis'))
      : (study.agents.steatosis?.headline ?? null),
    lesions: lesion?.findings.map((f) => f.label) ?? null,
    fluke: corrected('fluke') ?? study.agents.fluke?.value ?? null,
  }
}

export const draftReport = (findings: ReturnType<typeof findingsFor>, signal?: AbortSignal) =>
  post<Draft>('/api/v1/report/draft', findings, signal)

export const saveReview = (study: StudyRecord, review: PhysicianReview) =>
  post('/api/feedback', {
    ...buildTrainingFeedback(study, review, new Date().toISOString()),
    intake: { fileName: study.intake.fileName, source: study.intake.source },
    review,
  })

export async function listReviews(): Promise<SavedReview[]> {
  const res = await fetch(`${LIVER_US_SERVICE.baseUrl}/api/feedback/history`)
  if (!res.ok) throw new Error(`history ${res.status}`)
  return (await res.json()).records
}
