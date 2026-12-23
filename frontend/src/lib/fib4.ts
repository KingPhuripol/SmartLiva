/** FIB-4 = age x AST / (platelets x sqrt(ALT)). Null until all four are known. */
export function fib4(age?: number, ast?: number, alt?: number, platelets?: number) {
  if (!age || !ast || !alt || !platelets) return null
  const score = (age * ast) / (platelets * Math.sqrt(alt))
  // The lower cut-off rises to 2.0 from age 65.
  const tier = score < (age >= 65 ? 2 : 1.3) ? 'ต่ำ' : score > 2.67 ? 'สูง' : 'ปานกลาง'
  return { score: Math.round(score * 100) / 100, tier }
}
