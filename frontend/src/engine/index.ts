import { AGENT_IDS } from '../domain'
import { createPipeline } from './pipeline'
import { createLiverUsRunners } from './http/liverUsAdapter'
import { createHttpAgent } from './http/agents'

/** The wiring point: which implementation stands behind each stage. */
export const analysisPipeline = createPipeline({
  ...createLiverUsRunners(),
  agents: AGENT_IDS.map(createHttpAgent),
})

export { createIntake, decodeImage } from './qualityGate'
export { draftReport, findingsFor, listReviews, saveReview } from './http/reports'
export type { Draft, SavedReview } from './http/reports'
