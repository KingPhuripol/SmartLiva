import type { AgentId, AgentInput, AgentOutput, AgentRunner } from '../../domain'
import { AgentError } from '../../domain'
import { LIVER_US_SERVICE } from '../../config/service'

/**
 * One runner for every reader: same request, same envelope back.
 * A reader that cannot answer throws with the service's own reason. There is no
 * stand-in value, because a made-up "F0" reads exactly like a normal liver.
 */
export function createHttpAgent<K extends AgentId>(agentId: K): AgentRunner<K> {
  return {
    agentId,
    async run(input: AgentInput, signal?: AbortSignal): Promise<AgentOutput<K>> {
      const { intake } = input
      const form = new FormData()
      form.append('file', await (await fetch(intake.source, { signal })).blob(), intake.fileName)
      if (intake.clinical?.history) {
        form.append('history_json', JSON.stringify(intake.clinical.history))
        form.append('lab_json', JSON.stringify(intake.clinical.lab ?? {}))
        if (intake.clinical.view) form.append('view', intake.clinical.view)
      }
      const res = await fetch(`${LIVER_US_SERVICE.baseUrl}/api/v1/agents/${agentId}`, {
        method: 'POST',
        body: form,
        signal,
      })
      const data = await res.json().catch(() => null)
      if (!res.ok || !data || data.value == null) {
        const reason = typeof data?.detail === 'string' ? data.detail : 'ตัวอ่านนี้ไม่ตอบ'
        throw new AgentError(agentId, reason)
      }
      return { ...data, agentId, confidence: data.confidence ?? null } as AgentOutput<K>
    },
  }
}
