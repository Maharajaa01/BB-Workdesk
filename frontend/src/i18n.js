// Every text on screen goes through __(). To add Tamil, fill `messages` with { English: Tamil }.
let messages = {}

export function setMessages(next) {
  messages = next || {}
}

export function __(text, values = []) {
  const translated = messages[text] || text
  return translated.replace(/\{(\d+)\}/g, (match, i) => (values[i] === undefined ? match : String(values[i])))
}
