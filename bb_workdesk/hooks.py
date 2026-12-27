app_name = "bb_workdesk"
app_title = "BB Work Desk"
app_publisher = "maharaja"
app_description = "Daily, weekly and monthly work lists, checking and mistakes for BB Academy staff"
app_email = "vijayamaharajan38@gmail.com"
app_license = "mit"

# Apps
# ------------------

required_apps = ["erpnext"]

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "bb_workdesk",
# 		"logo": "/assets/bb_workdesk/logo.png",
# 		"title": "Bb Workdesk",
# 		"route": "/bb_workdesk",
# 		"has_permission": "bb_workdesk.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/bb_workdesk/css/bb_workdesk.css"
# app_include_js = "/assets/bb_workdesk/js/bb_workdesk.js"

# include js, css files in header of web template
# web_include_css = "/assets/bb_workdesk/css/bb_workdesk.css"
# web_include_js = "/assets/bb_workdesk/js/bb_workdesk.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "bb_workdesk/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "bb_workdesk/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "bb_workdesk.utils.jinja_methods",
# 	"filters": "bb_workdesk.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "bb_workdesk.install.before_install"
# after_install = "bb_workdesk.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "bb_workdesk.uninstall.before_uninstall"
# after_uninstall = "bb_workdesk.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "bb_workdesk.utils.before_app_install"
# after_app_install = "bb_workdesk.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "bb_workdesk.utils.before_app_uninstall"
# after_app_uninstall = "bb_workdesk.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "bb_workdesk.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"bb_workdesk.tasks.all"
# 	],
# 	"daily": [
# 		"bb_workdesk.tasks.daily"
# 	],
# 	"hourly": [
# 		"bb_workdesk.tasks.hourly"
# 	],
# 	"weekly": [
# 		"bb_workdesk.tasks.weekly"
# 	],
# 	"monthly": [
# 		"bb_workdesk.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "bb_workdesk.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "bb_workdesk.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "bb_workdesk.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["bb_workdesk.utils.before_request"]
# after_request = ["bb_workdesk.utils.after_request"]

# Job Events
# ----------
# before_job = ["bb_workdesk.utils.before_job"]
# after_job = ["bb_workdesk.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"bb_workdesk.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []


# Setup
before_install = "bb_workdesk.setup.install.before_install"
after_install = "bb_workdesk.setup.install.after_install"
after_migrate = "bb_workdesk.setup.install.after_migrate"

# Permissions
permission_query_conditions = {
	"WD Worklist": "bb_workdesk.permissions.worklist_query",
	"WD Task": "bb_workdesk.permissions.task_query",
	"WD Mistake": "bb_workdesk.permissions.mistake_query",
	"WD Weekly Review": "bb_workdesk.permissions.review_query",
	"File": "bb_workdesk.permissions.file_query",
}
has_permission = {
	"WD Worklist": "bb_workdesk.permissions.has_worklist_permission",
	"WD Task": "bb_workdesk.permissions.has_task_permission",
	"WD Mistake": "bb_workdesk.permissions.has_mistake_permission",
	"WD Weekly Review": "bb_workdesk.permissions.has_review_permission",
}

# Jobs (times are in the site's timezone)
scheduler_events = {
	"daily": ["bb_workdesk.services.voice.delete_unused_recordings"],
	"hourly": ["bb_workdesk.services.mistakes.escalate_overdue"],
	"cron": {
		"5 0 * * *": ["bb_workdesk.services.scheduling.run_daily"],
		"20 0 * * *": ["bb_workdesk.services.reviews.run_daily"],
	},
}

# The app's pages
website_route_rules = [
	{"from_route": "/workdesk/<path:app_path>", "to_route": "workdesk"},
]
after_request = ["bb_workdesk.http.after_request"]

# Tile on the apps screen
add_to_apps_screen = [
	{
		"name": "bb_workdesk",
		"logo": "/assets/bb_workdesk/frontend/icons/icon-192.png",
		"title": "Work Desk",
		"route": "/workdesk",
		"desk_route": "/desk/work-desk",
		"has_permission": "bb_workdesk.permissions.check_app_permission",
		"sequence_id": 0.4,
	}
]
