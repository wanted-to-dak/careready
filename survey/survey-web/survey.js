// 화면과 상관없는 규칙만 둔다. 브라우저와 node 테스트가 함께 쓴다.

export function isAnswered(item, value) {
  switch (item.type) {
    case 'single': return typeof value === 'string' && item.options.includes(value)
    case 'multi': return Array.isArray(value) && value.length > 0
    case 'scale': return Number.isInteger(value) && value >= 1 && value <= 5
    case 'text': return typeof value === 'string' && value.trim() !== ''
    case 'task': return !!value && Number.isFinite(value.seconds) && typeof value.done === 'boolean'
    default: return false
  }
}

// 필수인데 비어 있는 문항의 id
export function missing(items, answers) {
  return items.filter(i => i.required && !isAnswered(i, answers[i.id])).map(i => i.id)
}

export function elapsedSeconds(startMs, endMs) {
  return Math.max(0, Math.round((endMs - startMs) / 1000))
}

// 문항 파일에 있는 id의 답만 담는다
export function buildResponse(survey, answers) {
  const kept = {}
  for (const item of survey.pages.flatMap(p => p.items)) {
    const value = answers[item.id]
    if (!isAnswered(item, value)) continue
    kept[item.id] = item.type === 'text' ? value.trim() : value
  }
  return { survey_version: survey.version, answers: kept }
}
