import type { AgentId } from '../domain'

/**
 * Presentation metadata for the agents — kept out of `src/domain/` so the
 * domain layer stays free of anything UI-shaped.
 *
 * Each agent owns a colour: labels on the image, the agent's card border and
 * its toggle in the viewer all use the same one, so "which agent drew this?"
 * is answerable at a glance.
 */
export interface AgentDisplay {
  label: string
  color: string
}

export const AGENT_DISPLAY: Record<AgentId, AgentDisplay> = {
  fibrosis: { label: 'พังผืด', color: '#A78BFA' },
  steatosis: { label: 'ไขมันในตับ', color: '#38BDF8' },
  // Magenta, not red: red means severity and nothing else.
  lesion: { label: 'รอยโรค', color: '#DD389D' },
  fluke: { label: 'ความเสี่ยงพยาธิใบไม้ตับ', color: '#FBBF24' },
}

/** Colour for the U-Net liver outline — distinct from every agent colour. */
export const SEGMENTATION_COLOR = '#34D399'

/** Colour for marks the physician draws themselves. */
export const PHYSICIAN_COLOR = '#F8FAFC'
