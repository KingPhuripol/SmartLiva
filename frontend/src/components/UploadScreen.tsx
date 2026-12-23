import { useRef, useState } from 'react'
import { ScanFan } from './ScanFan'
import { UploadIcon } from './ui/Icons'

/** Drawn by computer. The repository holds no patient images. */
const SAMPLES = [
  { label: 'ภาพที่ 1', name: 'drawn-plain' },
  { label: 'ภาพที่ 2', name: 'drawn-lesion' },
]

interface UploadScreenProps {
  error: string | null
  hasPatientData: boolean
  onFile: (file: File) => void
  onSample: (name: string) => void
  onOpenPatient: () => void
}

export function UploadScreen({ error, hasPatientData, onFile, onSample, onOpenPatient }: UploadScreenProps) {
  const input = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)

  return (
    <main
      className="flex min-h-0 flex-1 flex-col overflow-x-hidden overflow-y-auto"
      onDragOver={(e) => {
        e.preventDefault()
        setDragging(true)
      }}
      onDragLeave={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setDragging(false)
      }}
      onDrop={(e) => {
        e.preventDefault()
        setDragging(false)
        const file = e.dataTransfer.files[0]
        if (file) onFile(file)
      }}
    >
      <div className="grid flex-1 items-center gap-8 px-5 pb-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:gap-4 lg:px-8">
        <div className="relative z-10 pt-6 lg:pt-0 lg:pl-4">
          <h1 className="text-[clamp(2.3rem,4.3vw,4rem)] leading-[1.25] font-semibold tracking-[-0.01em]">
            ช่วยอ่าน
            <br />
            อัลตราซาวด์ตับ
          </h1>
          <p className="text-ink-muted mt-5 max-w-[27rem] text-[1.15rem]">
            ใส่ภาพหนึ่งภาพ ระบบจะวาดขอบเขตตับ ประเมินพังผืด ไขมัน และรอยโรค แล้วร่างรายงานให้แพทย์แก้และยืนยัน
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <button type="button" className="btn btn-primary" onClick={() => input.current?.click()}>
              <UploadIcon className="h-5 w-5" />
              เลือกภาพ
            </button>
            <button type="button" className="btn btn-quiet" onClick={onOpenPatient}>
              {hasPatientData ? 'แก้ข้อมูลผู้ป่วย' : 'กรอกข้อมูลผู้ป่วย'}
            </button>
          </div>
          <input
            ref={input}
            type="file"
            accept="image/png,image/jpeg,image/webp,image/bmp,.dcm,.dicom"
            className="sr-only"
            aria-label="เลือกภาพอัลตราซาวด์"
            tabIndex={-1}
            onChange={(e) => {
              const file = e.target.files?.[0]
              e.target.value = ''
              if (file) onFile(file)
            }}
          />
          <p className="text-ink-muted tnum mt-4 text-[0.95rem]">
            หรือลากภาพมาวางตรงไหนก็ได้ รับ JPG, PNG และ DICOM ตั้งแต่ 512 x 384 พิกเซล
          </p>
          {error && (
            <p role="alert" className="text-alert-ink mt-3 font-medium">
              {error}
            </p>
          )}
        </div>
        <div className="lg:-mt-10 lg:-mr-24">
          <ScanFan dragging={dragging} />
        </div>
      </div>

      <section className="border-line bg-card border-t px-5 py-5 lg:px-8">
        <div className="flex flex-wrap items-end gap-x-8 gap-y-5 lg:pl-4">
          <div className="w-full xl:w-auto xl:self-center">
            <h2 className="text-[1.1rem] font-semibold">ลองด้วยภาพตัวอย่าง</h2>
            <p className="text-ink-muted text-[0.95rem]">วาดด้วยคอมพิวเตอร์ ไม่ใช่ภาพผู้ป่วย</p>
          </div>
          {SAMPLES.map(({ label, name }) => (
            <div key={name}>
              <p className="text-ink-muted mb-1.5 text-[0.95rem]">{label}</p>
              <button
                type="button"
                onClick={() => onSample(name)}
                aria-label={`ลอง${label}`}
                className="hover:outline-accent cursor-pointer overflow-hidden rounded-md bg-black outline-2 outline-transparent transition-[outline-color]"
              >
                <img src={`/scans/${name}.jpg`} alt="" className="h-[74px] w-[104px] object-cover" />
              </button>
            </div>
          ))}
          <p className="text-ink-muted max-w-[23rem] text-balance text-[0.95rem] xl:ml-auto">
            ต้นแบบงานวิจัย ใช้ประกอบการอ่านของแพทย์ ไม่ใช้แทนการวินิจฉัย
          </p>
        </div>
      </section>
    </main>
  )
}
