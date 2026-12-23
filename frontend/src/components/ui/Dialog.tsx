import { useEffect, useRef } from 'react'
import type { ReactNode } from 'react'
import { CloseIcon } from './Icons'

/** Native modal dialog: focus trap, Esc and backdrop come from the browser. */
export function Dialog({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    ref.current?.showModal()
  }, [])
  return (
    <dialog
      ref={ref}
      onClose={onClose}
      aria-label={title}
      className="no-print max-h-[90dvh] w-[min(44rem,94vw)] overflow-y-auto rounded-2xl"
    >
      <div className="border-line bg-card sticky top-0 z-10 flex items-center border-b px-6 py-4">
        <h2 className="text-[1.3rem] font-semibold">{title}</h2>
        <button
          type="button"
          aria-label="ปิด"
          onClick={() => ref.current?.close()}
          className="hover:bg-sunken ml-auto flex h-11 w-11 cursor-pointer items-center justify-center rounded-lg"
        >
          <CloseIcon className="h-5 w-5" />
        </button>
      </div>
      {children}
    </dialog>
  )
}
