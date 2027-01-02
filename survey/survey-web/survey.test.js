import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { isAnswered, missing, elapsedSeconds, buildResponse } from './survey.js'

const survey = JSON.parse(readFileSync(new URL('../questions/questions.json', import.meta.url)))
const items = survey.pages.flatMap(p => p.items)

test('문항 파일: id가 겹치지 않고 종류가 다섯 가지 안에 있다', () => {
  const ids = items.map(i => i.id)
  assert.equal(new Set(ids).size, ids.length)
  for (const i of items) {
    assert.ok(['single', 'multi', 'scale', 'text', 'task'].includes(i.type), i.id)
    if (i.type === 'single' || i.type === 'multi') assert.ok(i.options.length > 1, i.id)
  }
})

test('답했는지: 종류마다 빈 값을 걸러 낸다', () => {
  const single = { type: 'single', options: ['가', '나'] }
  assert.equal(isAnswered(single, '가'), true)
  assert.equal(isAnswered(single, '다'), false)
  assert.equal(isAnswered({ type: 'multi' }, []), false)
  assert.equal(isAnswered({ type: 'multi' }, ['가']), true)
  assert.equal(isAnswered({ type: 'scale' }, 0), false)
  assert.equal(isAnswered({ type: 'scale' }, 5), true)
  assert.equal(isAnswered({ type: 'text' }, '   '), false)
  assert.equal(isAnswered({ type: 'task' }, { seconds: 12, done: false }), true)
  assert.equal(isAnswered({ type: 'task' }, { startedAt: 1 }), false)
})

test('빠진 문항: 필수만 알려 준다', () => {
  const page = [
    { id: 'a', type: 'scale', required: true },
    { id: 'b', type: 'text', required: false },
    { id: 'c', type: 'multi', required: true },
  ]
  assert.deepEqual(missing(page, { c: ['x'] }), ['a'])
})

test('과업 시간: 초로 반올림하고 음수는 0', () => {
  assert.equal(elapsedSeconds(1000, 13400), 12)
  assert.equal(elapsedSeconds(5000, 1000), 0)
})

test('응답: 문항 파일에 없는 값은 버리고 글은 앞뒤 공백을 뗀다', () => {
  const r = buildResponse(survey, { feedback: '  좋아요 ', easy_record: 4, hacked: 'x', satisfaction: 9 })
  assert.deepEqual(r, { survey_version: survey.version, answers: { feedback: '좋아요', easy_record: 4 } })
})
