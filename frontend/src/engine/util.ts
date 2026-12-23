/** Small shared helpers for the engine layer. */

let counter = 0

export function nextId(prefix: string): string {
  counter += 1
  return `${prefix}-${counter.toString(36).padStart(4, '0')}`
}

export function now(): string {
  return new Date().toISOString()
}
