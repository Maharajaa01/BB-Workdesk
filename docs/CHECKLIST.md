# Client requirement checklist

Updated after each phase. Phases 1 (foundation), 2 (tasks), 3 (employee app), 4 (mistakes) and 5 (HR and manager app) are done.

* **Done**: people can use it in the app.
* **Data ready**: the DocTypes and rules exist.
* **Server ready**: the feature works and is tested on the server, but has no screen yet.

| ID | Client requirement | Status | Screen in phase | Files so far |
|---|---|---|---|---|
| R1 | Pending tasks carry forward | Done | 3 | `services/scheduling.py`, `services/tasks.py`, `frontend/src/pages/Home.vue`, `frontend/src/components/CarriedGroup.vue` |
| R2 | Cancel work | Done | 5 | `services/tasks.py`, `api/tasks.py`, `api/worklists.py`, `frontend/src/components/StaffTasks.vue`, `frontend/src/pages/WorklistForm.vue` |
| R3 | Day-wise pending report | Server ready (the rule for past dates) | 6 | `services/tasks.py` |
| R4 | Weekly mistakes | Not started | 6 | |
| R5 | Monthly mistakes and who made them | Not started | 6 | |
| R6 | Tap an employee to see mistakes and pending | Done | 5 | `services/team.py`, `api/team.py`, `frontend/src/pages/Team.vue`, `frontend/src/pages/Employee.vue` |
| R7 | Mistakes identified by an employee | Done | 4, 5 | `services/mistakes.py`, `services/team.py`, `frontend/src/pages/ToCheck.vue`, `frontend/src/pages/Employee.vue` |
| R8 | Staff must acknowledge, otherwise goes to Manager | Done | 4 | `services/mistakes.py`, `hooks.py`, `frontend/src/components/AnswerGate.vue` |
| R9 | Accept or deny on opening the app, Manager resolves denials | Done | 4 | `frontend/src/components/AnswerGate.vue`, `frontend/src/pages/Decide.vue`, `api/mistakes.py` |
| R10 | Voice note for Manager | Done | 4 | `frontend/src/pages/Decide.vue`, `frontend/src/components/VoiceRecorder.vue`, `services/voice.py` |
| R11 | Weekly report of no mistakes made and none noted | Weekly list done; report in phase 6 | 5, 6 | `services/reviews.py`, `frontend/src/pages/Reviews.vue` |
| R12 | Manager reviews clean employees and their checkers | Done | 5 | `services/reviews.py`, `frontend/src/pages/Reviews.vue`, `frontend/src/pages/Review.vue` |
| R13 | Weekly worklist shows day and date | Done | 5 | `services/worklists.py`, `frontend/src/pages/Worklists.vue` |
| R14 | Audio when creating a worklist | Done | 5 | `frontend/src/pages/WorklistForm.vue`, `frontend/src/components/VoiceRecorder.vue`, `services/voice.py` |
| R15 | Monthly carry forward, Manager and Senior Manager can delete | Done | 5 | `services/tasks.py`, `api/tasks.py`, `frontend/src/pages/Carried.vue` |
| R16 | Report of worklists without voice | Not started | 6 | |
| R17 | Prompt to add a voice note on daily and weekly work | Done | 5 | `frontend/src/pages/WorklistForm.vue`, `frontend/src/components/WorklistCard.vue` |
| R18 | Employee dashboard shows daily, weekly and monthly work | Done | 3 | `services/tasks.py`, `frontend/src/pages/Home.vue` |
