# Client requirement checklist

Updated after each phase. Phases 1 (foundation), 2 (tasks) and 3 (employee app) are done.

* **Done**: people can use it in the app.
* **Data ready**: the DocTypes and rules exist.
* **Server ready**: the feature works and is tested on the server, but has no screen yet.

| ID | Client requirement | Status | Screen in phase | Files so far |
|---|---|---|---|---|
| R1 | Pending tasks carry forward | Done | 3 | `services/scheduling.py`, `services/tasks.py`, `frontend/src/pages/Home.vue`, `frontend/src/components/CarriedGroup.vue` |
| R2 | Cancel work | Server ready | 5 | `services/tasks.py`, `api/tasks.py`, `api/worklists.py` |
| R3 | Day-wise pending report | Server ready (the rule for past dates) | 6 | `services/tasks.py` |
| R4 | Weekly mistakes | Not started | 6 | |
| R5 | Monthly mistakes and who made them | Not started | 6 | |
| R6 | Tap an employee to see mistakes and pending | Not started | 5 | |
| R7 | Mistakes identified by an employee | Data ready | 4, 5 | `doctype/wd_mistake` |
| R8 | Staff must acknowledge, otherwise goes to Manager | Data ready | 4 | `services/mistakes.py` |
| R9 | Accept or deny on opening the app, Manager resolves denials | Data ready | 4 | `services/mistakes.py`, `permissions.py` |
| R10 | Voice note for Manager | Server ready, recorder built | 4 | `frontend/src/components/VoiceRecorder.vue`, `services/voice.py`, `doctype/wd_mistake` |
| R11 | Weekly report of no mistakes made and none noted | Data ready | 5, 6 | `doctype/wd_weekly_review` |
| R12 | Manager reviews clean employees and their checkers | Data ready | 5 | `doctype/wd_weekly_review` |
| R13 | Weekly worklist shows day and date | Data ready | 5 | `doctype/wd_worklist` |
| R14 | Audio when creating a worklist | Server ready, recorder built | 5 | `frontend/src/components/VoiceRecorder.vue`, `doctype/wd_worklist`, `services/voice.py` |
| R15 | Monthly carry forward, Manager and Senior Manager can delete | Server ready | 5 | `services/tasks.py`, `api/tasks.py` |
| R16 | Report of worklists without voice | Not started | 6 | |
| R17 | Prompt to add a voice note on daily and weekly work | Not started | 5 | |
| R18 | Employee dashboard shows daily, weekly and monthly work | Done | 3 | `services/tasks.py`, `frontend/src/pages/Home.vue` |
