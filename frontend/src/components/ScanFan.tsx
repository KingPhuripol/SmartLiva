/**
 * The home screen illustration: a computer-drawn scan with the outlines it was drawn from.
 */
const APEX = { x: 511.5, y: -157 }
const RINGS = [340, 460, 580, 700, 820]
const HALF_ANGLE = (38 * Math.PI) / 180

function arc(r: number, sweep: 0 | 1): string {
  const dx = r * Math.sin(HALF_ANGLE)
  const y = APEX.y + r * Math.cos(HALF_ANGLE)
  const [from, to] = sweep ? [APEX.x + dx, APEX.x - dx] : [APEX.x - dx, APEX.x + dx]
  return `${from},${y} A${r},${r} 0 0 ${sweep} ${to},${y}`
}

const SECTOR = `M${arc(222, 0)} L${arc(940, 1)} Z`

const LIVER =
  '706,124 683,117 653,132 627,132 582,141 541,159 474,159 417,186 402,187 402,223 395,232 386,234 384,241 372,243 371,269 352,276 351,293 343,314 322,316 321,339 308,343 310,350 322,359 319,394 310,399 309,423 280,428 289,444 288,487 271,490 270,496 284,507 284,523 275,538 275,550 267,553 264,568 245,569 228,558 197,510 190,484 176,474 176,486 192,526 217,562 275,608 293,605 302,599 332,599 382,620 440,626 447,623 489,623 550,604 551,589 562,580 567,570 567,556 591,534 586,523 578,519 571,510 575,503 575,481 612,465 620,450 638,436 647,423 637,417 621,417 616,405 607,407 608,415 601,417 595,411 596,399 618,397 615,392 619,379 630,368 638,374 663,380 722,371 750,338 774,319 784,300 807,279 805,272 773,271 772,244 766,226 739,223 738,201 726,197 724,169 717,164 719,140'
const LESION =
  '470,148 466,158 460,162 456,164 450,168 428,188 424,194 420,200 418,204 414,210 412,214 410,218 406,224 400,232 394,240 388,294 410,308 422,322 432,330 436,332 440,334 444,336 450,338 480,340 484,342 490,344 494,346 498,348 552,354 556,344 560,342 566,338 570,336 574,334 578,332 582,330 586,328 592,324 598,320 606,314 612,310 618,306 624,302 632,296 640,290 646,282 650,276 654,270 660,262 666,212 654,206 648,198 646,194 642,188 638,182 624,166 616,160 608,154'

export function ScanFan({ dragging }: { dragging: boolean }) {
  return (
    <svg viewBox="-80 5 1183 790" className="block h-auto w-full" aria-hidden="true">
      <defs>
        <linearGradient id="fan" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#0f7d78" />
          <stop offset="0.42" stopColor="#0a3a72" />
          <stop offset="1" stopColor="#061a3a" />
        </linearGradient>
        <clipPath id="sector">
          <path d={SECTOR} />
        </clipPath>
      </defs>
      <g clipPath="url(#sector)">
        <path d={SECTOR} fill="url(#fan)" />
        {RINGS.map((r) => (
          <path key={r} d={`M${arc(r, 0)}`} fill="none" stroke="#9fe3ff" strokeOpacity="0.22" />
        ))}
        {/* Screen blending drops the scan's black ground and keeps the echo. */}
        <image href="/scans/drawn-lesion.jpg" width="1024" height="768" style={{ mixBlendMode: 'screen' }} />
        <polygon
          points={LIVER}
          pathLength={1}
          strokeDasharray={1}
          className="animate-trace"
          fill="#34d399"
          fillOpacity="0.08"
          stroke="#34d399"
          strokeWidth="3"
          strokeLinejoin="round"
        />
        <polygon
          points={LESION}
          pathLength={1}
          strokeDasharray={1}
          className="animate-trace"
          fill="none"
          stroke="#ff5fbb"
          strokeWidth="3"
          strokeLinejoin="round"
        />
      </g>
      <path
        d={SECTOR}
        fill="none"
        stroke="#29b6f6"
        strokeWidth={dragging ? 10 : 0}
        style={{ transition: 'stroke-width 0.15s' }}
      />
      <g fontWeight="500" fill="#ffffff" className="text-[44px] sm:text-[25px]">
        <text x="452" y="250">รอยโรค</text>
        <text x="352" y="500">ขอบเขตตับ</text>
      </g>
    </svg>
  )
}
