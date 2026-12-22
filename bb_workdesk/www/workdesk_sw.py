"""Serves the app's service worker at /workdesk_sw.js, the only place from which it can look after
/workdesk. This file only switches off Frappe's page cache for it."""

no_cache = 1
