import { computed, reactive } from 'vue'
import { get, post } from '../api'
import { __ } from '../i18n'
import { session } from '../session'
import { showNotice } from '../undo'
import { useLoader } from './useLoader'

/** The signed-in employee's own work, with Done, No work and Undo. */
export function useMyWork() {
  const { data: work, error, load } = useLoader(async () => (session.boot.employee ? get('tasks.my_work') : null))
  const busy = reactive(new Set())

  // unfinished work from earlier days, oldest day first
  const lateDays = computed(() => {
    const days = {}
    for (const group of work.value?.carried || []) for (const task of group.tasks) (days[task.due_date] ||= []).push(task)
    return Object.keys(days).sort().map((day) => ({ day, tasks: days[day] }))
  })

  async function change(method, task, extra) {
    busy.add(task.name)
    try {
      await post(method, { name: task.name, ...extra })
      await load()
      return true
    } catch (reason) {
      showNotice(reason.message, { tone: 'error' })
      load()
      return false
    } finally {
      busy.delete(task.name)
    }
  }

  async function done(task, no_work = 0) {
    if (await change('tasks.mark_done', task, { no_work })) {
      showNotice(no_work ? __('{0}: no work', [task.title]) : __('{0}: done', [task.title]), { undo: () => change('tasks.undo_done', task) })
    }
  }

  return { work, error, load, busy, lateDays, done }
}
