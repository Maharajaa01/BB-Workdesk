import { reactive } from 'vue'

const SHOW_FOR = 7000
let timer

export const notice = reactive({ text: '', tone: 'done', undo: null })

export function showNotice(text, { undo = null, tone = 'done' } = {}) {
  clearTimeout(timer)
  Object.assign(notice, { text, undo, tone })
  timer = setTimeout(hideNotice, SHOW_FOR)
}

export function hideNotice() {
  clearTimeout(timer)
  Object.assign(notice, { text: '', undo: null })
}
