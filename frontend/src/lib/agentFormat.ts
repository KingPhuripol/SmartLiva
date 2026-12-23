import type {
  AgentOutput,
  AgentId,
  FibrosisStage,
  FlukeResult,
  LesionResult,
} from '../domain'

/** Short qualifiers shown beneath each stage value. */
export const FIBROSIS_NOTES: Record<FibrosisStage, string> = {
  F0: 'ไม่พบพังผืด',
  F1: 'พังผืดบริเวณ portal ไม่มี septa',
  F2: 'พังผืดพร้อม septa เล็กน้อย',
  F3: 'septa จำนวนมาก ยังไม่เป็นตับแข็ง',
  F4: 'ตับแข็ง',
}

/** One-line summary of an agent's answer, used on cards and in reports. */
export function formatAgentValue(agentId: AgentId, value: unknown): string {
  switch (agentId) {
    case 'fibrosis':
      return value as FibrosisStage
    case 'steatosis':
      return value === 'Positive' ? 'มีไขมัน' : value === 'Negative' ? 'ไม่มีไขมัน' : String(value) // old reviews hold S0–S3
    case 'fluke':
      return (value as FlukeResult) === 'Positive' ? 'มีปัจจัยเสี่ยง' : 'ไม่พบปัจจัยเสี่ยง'
    case 'lesion': {
      const result = value as LesionResult
      if (!result || result.findings.length === 0) return 'ไม่พบตำแหน่ง'
      const counts = new Map<string, number>()
      for (const f of result.findings) counts.set(f.label, (counts.get(f.label) ?? 0) + 1)
      return [...counts.entries()].map(([label, n]) => (n > 1 ? `${label} ${n} จุด` : label)).join(', ')
    }
    default:
      return String(value)
  }
}

/** What the system says. A lesion class is always a suspicion, never a diagnosis. */
export function aiAnswer(output: AgentOutput): string {
  if (output.headline) return output.headline
  const text = formatAgentValue(output.agentId, output.value)
  const found = output.agentId === 'lesion' && (output.value as LesionResult).findings.length > 0
  return found ? `สงสัย ${text}` : text
}
