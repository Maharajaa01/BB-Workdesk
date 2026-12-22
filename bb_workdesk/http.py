"""Work and mistakes are private, so neither the app page nor its answers may be kept in a cache."""


def after_request(response, request):
	path = request.path or ""
	if path.startswith("/api/method/bb_workdesk.") or path == "/workdesk" or path.startswith("/workdesk/"):
		response.headers["Cache-Control"] = "private, no-store, max-age=0"
		response.headers["X-Content-Type-Options"] = "nosniff"
	return response
