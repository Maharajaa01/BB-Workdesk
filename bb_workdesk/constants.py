"""Names shared by the whole app: DocTypes, roles and statuses."""

WORKLIST = "WD Worklist"
TASK = "WD Task"
MISTAKE = "WD Mistake"
REVIEW = "WD Weekly Review"
SETTINGS = "WD Settings"
WD_FILE_PARENTS = (WORKLIST, MISTAKE, REVIEW)

ROLE_EMPLOYEE = "Workdesk Employee"
ROLE_HR = "Workdesk HR"
ROLE_MANAGER = "Workdesk Manager"
ROLE_SENIOR = "Workdesk Senior Manager"

# Staff already hold roles from HRMS and BB Help Desk, so those count as well and
# nobody needs a second set. The Workdesk roles can still be given to one person at a time.
EMPLOYEE_ROLES = (ROLE_EMPLOYEE, "Employee")
HR_ROLES = (ROLE_HR, "HR Manager", "HR User")
MANAGER_ROLES = (ROLE_MANAGER, "Helpdesk Manager")
SENIOR_ROLES = (ROLE_SENIOR, "Helpdesk Senior Manager", "Helpdesk MD")


class Frequency:
	DAILY = "Daily"
	WEEKLY = "Weekly"
	MONTHLY = "Monthly"
	ONE_TIME = "One Time"


class TaskStatus:
	PENDING = "Pending"
	COMPLETED = "Completed"
	CANCELLED = "Cancelled"
	REMOVED = "Removed"


class CheckStatus:
	NOT_CHECKED = "Not Checked"
	CORRECT = "Correct"
	MISTAKE = "Mistake Found"


class MistakeStatus:
	PENDING = "Pending Response"
	ACCEPTED = "Accepted"
	ESCALATED = "Escalated"
	UPHELD = "Upheld"
	DISMISSED = "Dismissed"


# The only allowed steps in the mistake flow.
MISTAKE_STEPS = {
	MistakeStatus.PENDING: (MistakeStatus.ACCEPTED, MistakeStatus.ESCALATED),
	MistakeStatus.ESCALATED: (MistakeStatus.UPHELD, MistakeStatus.DISMISSED),
}


class ReviewType:
	EMPLOYEE = "Employee With No Mistake"
	CHECKER = "Checker With No Mistake Noted"


class ReviewResult:
	PENDING = "Pending"
	CORRECT = "Correct"
	NOT_CORRECT = "Not Correct"


WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
