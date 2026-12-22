import { __ } from './i18n'

const LOOKS = {
  wait: 'bg-amber-100 text-amber-800',
  counts: 'bg-red-100 text-red-700',
  clear: 'bg-emerald-100 text-emerald-800',
}

/** Plain words for each status. `mine`: the reader is the person the mistake is about. */
export function statusLabel(status, mine) {
  return {
    'Pending Response': { text: mine ? __('Waiting for your reply') : __('Waiting for reply'), look: LOOKS.wait },
    Escalated: { text: __('Manager is deciding'), look: LOOKS.wait },
    Accepted: { text: mine ? __('You accepted · Counts') : __('Accepted · Counts'), look: LOOKS.counts },
    Upheld: { text: __('Manager upheld · Counts'), look: LOOKS.counts },
    Dismissed: { text: __('Dismissed · Does not count'), look: LOOKS.clear },
  }[status]
}
