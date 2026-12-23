import type { StudyRecord } from '../../domain'
import { HALT_HELP, HALT_MESSAGES, QUALITY_REJECT_MESSAGES } from '../../config/messages'

interface RejectScreenProps {
  study: StudyRecord
  onRetry: () => void
  onNewImage: () => void
}

/** Says what stopped the study and what to do about it. */
export function RejectScreen({ study, onRetry, onNewImage }: RejectScreenProps) {
  const { halt, quality } = study
  if (!halt) return null
  const serviceDown = halt.reason === 'ENGINE_ERROR'

  return (
    <main className="flex min-h-0 flex-1 flex-col lg:flex-row">
      <section data-surface="dark" className="bg-page flex min-h-[40vh] flex-1 items-center justify-center p-5 lg:min-h-0">
        <img src={study.intake.source} alt={study.intake.fileName} className="max-h-[72vh] max-w-full opacity-60" />
      </section>
      <section role="alert" className="bg-card px-6 py-8 lg:w-[44%] lg:px-10">
        <h1 className="text-[1.7rem] font-semibold">{HALT_MESSAGES[halt.reason].th}</h1>
        <p className="text-ink-muted mt-3 max-w-[34rem] text-[1.1rem]">{HALT_HELP[halt.reason]}</p>
        {quality && quality.rejections.length > 0 && (
          <ul className="border-line mt-6 border-t">
            {quality.rejections.map((code) => (
              <li key={code} className="border-line border-b py-3">
                {QUALITY_REJECT_MESSAGES[code].th}
              </li>
            ))}
            <li className="tnum text-ink-muted py-3">
              ภาพนี้มีขนาด {quality.measured.width} x {quality.measured.height} พิกเซล
            </li>
          </ul>
        )}
        <div className="mt-8 flex flex-wrap gap-3">
          <button type="button" className="btn btn-primary" onClick={serviceDown ? onRetry : onNewImage}>
            {serviceDown ? 'ลองอีกครั้ง' : 'เลือกภาพใหม่'}
          </button>
          {serviceDown && (
            <button type="button" className="btn btn-quiet" onClick={onNewImage}>
              เลือกภาพใหม่
            </button>
          )}
        </div>
      </section>
    </main>
  )
}
