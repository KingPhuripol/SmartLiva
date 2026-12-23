import type { StageId, StageStatus } from '../../domain'
import { STAGE_ORDER } from '../../domain'
import { STAGE_LABELS } from '../../config/stages'
import { CheckIcon } from '../ui/Icons'

interface PipelineScreenProps {
  imageUrl: string
  imageName: string
  statuses: Partial<Record<StageId, StageStatus>>
}

/** Same two columns as the review screen, so the image does not move when results arrive. */
export function PipelineScreen({ imageUrl, imageName, statuses }: PipelineScreenProps) {
  return (
    <main className="flex min-h-0 flex-1 flex-col lg:flex-row">
      <section data-surface="dark" className="bg-page flex min-h-[44vh] flex-1 items-center justify-center p-5 lg:min-h-0">
        <div className="relative overflow-hidden">
          <img src={imageUrl} alt={imageName} className="block max-h-[72vh] max-w-full" />
          <div className="animate-scan bg-accent absolute inset-x-0 h-0.5" />
        </div>
      </section>
      <section aria-live="polite" className="bg-card px-6 py-8 lg:w-[44%] lg:px-10">
        <h1 className="text-[1.7rem] font-semibold">กำลังอ่านภาพ</h1>
        <ol className="mt-6">
          {STAGE_ORDER.map((id) => {
            const status = statuses[id] ?? 'pending'
            const done = status === 'passed'
            return (
              <li key={id} className="border-line flex min-h-14 items-center gap-4 border-b py-3">
                <span
                  className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full border-2 ${
                    done
                      ? 'border-verified bg-verified text-white'
                      : status === 'running'
                        ? 'border-primary border-t-transparent animate-spin'
                        : 'border-line'
                  }`}
                >
                  {done && <CheckIcon className="h-4 w-4" />}
                </span>
                <span>
                  <span className={`block text-[1.1rem] ${status === 'pending' ? 'text-ink-muted' : 'font-medium'}`}>
                    {STAGE_LABELS[id].title}
                  </span>
                  {status === 'running' && (
                    <span className="text-ink-muted text-[0.95rem]">{STAGE_LABELS[id].detail}</span>
                  )}
                </span>
              </li>
            )
          })}
        </ol>
      </section>
    </main>
  )
}
