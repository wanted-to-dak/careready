import { isAnswered, missing, elapsedSeconds, buildResponse } from './survey.js'
import { save } from './save.js'

const app = document.getElementById('app')
const answers = {}
let survey, step = 0, consented = false, sending = false

// 태그를 만든다. 문항 파일의 글은 모두 textContent로 넣어 HTML로 해석되지 않게 한다
function h(tag, props = {}, ...children) {
  const el = Object.assign(document.createElement(tag), props)
  el.append(...children.filter(c => c != null))
  return el
}

function choice(item, option, kind) {
  const picked = answers[item.id]
  const input = h('input', { type: kind, name: item.id, value: option })
  input.checked = kind === 'radio' ? picked === option : (picked || []).includes(option)
  input.onchange = () => {
    if (kind === 'radio') answers[item.id] = option
    else answers[item.id] = [...document.querySelectorAll(`input[name="${item.id}"]:checked`)].map(i => i.value)
  }
  return h('label', { className: 'choice' }, input, h('span', {}, option))
}

function scale(item) {
  const row = h('div', { className: 'scale' })
  for (let n = 1; n <= 5; n++) {
    const input = h('input', { type: 'radio', name: item.id, value: n })
    input.checked = answers[item.id] === n
    input.onchange = () => { answers[item.id] = n }
    row.append(h('label', {}, input, h('span', {}, String(n))))
  }
  return h('div', {}, row, h('div', { className: 'ends' }, h('span', {}, '전혀 아니다'), h('span', {}, '매우 그렇다')))
}

function task(item) {
  const box = h('div', { className: 'task' })
  const draw = () => {
    const v = answers[item.id]
    box.replaceChildren()
    if (!v) {
      box.append(h('button', { type: 'button', textContent: '시작하기', onclick: () => {
        answers[item.id] = { startedAt: Date.now() }
        if (survey.prototypeUrl) window.open(survey.prototypeUrl, 'careready-prototype')
        draw()
      } }))
    } else if (v.startedAt) {
      const end = done => () => { answers[item.id] = { seconds: elapsedSeconds(v.startedAt, Date.now()), done }; draw() }
      box.append(
        h('p', {}, '시간을 재고 있어요. 다 했으면 이 화면으로 돌아와 눌러 주세요.'),
        h('button', { type: 'button', textContent: '끝냈어요', onclick: end(true) }),
        h('button', { type: 'button', className: 'ghost', textContent: '못 하겠어요', onclick: end(false) }))
    } else {
      box.append(h('p', {}, `${v.done ? '끝냈어요' : '끝내지 못했어요'}. ${v.seconds}초 걸렸어요.`))
    }
  }
  draw()
  return box
}

function field(item) {
  const body =
    item.type === 'single' ? item.options.map(o => choice(item, o, 'radio')) :
    item.type === 'multi' ? item.options.map(o => choice(item, o, 'checkbox')) :
    item.type === 'scale' ? [scale(item)] :
    item.type === 'task' ? [task(item)] :
    [h('textarea', { rows: 4, maxLength: 1000, value: answers[item.id] || '', oninput: e => { answers[item.id] = e.target.value } })]
  const legend = h('legend', {}, item.label, item.required ? null : h('span', { className: 'optional' }, ' (선택)'))
  const error = h('p', { className: 'error', hidden: true, role: 'alert' }, '이 문항에 답해 주세요.')
  const set = h('fieldset', { id: `q-${item.id}` }, legend,
    item.hint ? h('p', { className: 'hint' }, item.hint) : null, ...body, error)
  // 답하면 오류 문구를 바로 지운다. 과업은 버튼으로 답하므로 click도 본다
  const clear = () => { if (isAnswered(item, answers[item.id])) error.hidden = true }
  set.addEventListener('change', clear)
  set.addEventListener('click', clear)
  return set
}

function intro() {
  const box = h('input', { type: 'checkbox', checked: consented, onchange: e => { consented = e.target.checked } })
  const error = h('p', { className: 'error', hidden: true, role: 'alert' }, '동의해야 시작할 수 있어요.')
  return [
    h('h1', {}, survey.title),
    h('ul', { className: 'notice' }, ...survey.intro.lines.map(l => h('li', {}, l))),
    h('label', { className: 'choice' }, box, h('span', {}, survey.intro.consent)),
    error,
    h('button', { type: 'button', textContent: '시작하기', onclick: () => { if (consented) go(1); else error.hidden = false } }),
  ]
}

function page(p, last) {
  const status = h('p', { className: 'error', hidden: true, role: 'alert' })
  const next = async () => {
    const lacking = missing(p.items, answers)
    for (const i of p.items) document.querySelector(`#q-${i.id} .error`).hidden = !lacking.includes(i.id)
    if (lacking.length) return document.getElementById(`q-${lacking[0]}`).scrollIntoView({ behavior: 'smooth' })
    if (!last) return go(step + 1)
    if (sending) return
    sending = true
    status.hidden = true
    try {
      await save(buildResponse(survey, answers))
      go(step + 1)
    } catch {
      // 답한 내용은 그대로 두고 다시 누를 수 있게 한다
      status.textContent = '저장하지 못했어요. 잠시 뒤 다시 눌러 주세요. 답한 내용은 그대로 있어요.'
      status.hidden = false
    } finally { sending = false }
  }
  return [
    h('p', { className: 'progress' }, `${step} / ${survey.pages.length}`),
    h('h1', {}, p.title),
    ...p.items.map(field),
    status,
    h('div', { className: 'nav' },
      h('button', { type: 'button', className: 'ghost', textContent: '이전', onclick: () => go(step - 1) }),
      h('button', { type: 'button', textContent: last ? '제출하기' : '다음', onclick: next })),
  ]
}

function go(n) {
  step = n
  const pages = survey.pages
  app.replaceChildren(...(
    n === 0 ? intro() :
    n <= pages.length ? page(pages[n - 1], n === pages.length) :
    [h('h1', {}, '제출했어요'), h('p', {}, '참여해 주셔서 고맙습니다. 창을 닫아도 돼요.')]))
  const title = app.querySelector('h1')
  title.tabIndex = -1 // 화면이 바뀌면 화면 낭독기가 새 제목부터 읽게 한다
  title.focus()
  window.scrollTo(0, 0)
}

try {
  const res = await fetch('../questions/questions.json')
  if (!res.ok) throw new Error(res.status)
  survey = await res.json()
  document.title = survey.title
  go(0)
} catch {
  app.replaceChildren(h('h1', {}, '설문을 불러오지 못했어요'), h('p', {}, '잠시 뒤 새로고침해 주세요.'))
}
