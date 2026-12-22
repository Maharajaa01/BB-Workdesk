// BB Work Desk service worker.
//
// 1. Work, mistakes and voice notes are never stored on the phone: only this app's own built files are.
// 2. Pages always come from the network. Without internet a short notice is shown instead.
// 3. Built files have a new name whenever they change, so a stored one is never out of date.
// Phone alerts are handled by /OneSignalSDKWorker.js, not here.

const CACHE = "workdesk-files-1"
const KEEP = 150
const FILES = "/assets/bb_workdesk/frontend/assets/"

const OFFLINE = `<!doctype html><html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#2563eb"><title>BB Work Desk</title><style>
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#f8fafc;color:#0f172a;font:16px/1.5 system-ui,sans-serif}
main{max-width:20rem;padding:2rem;text-align:center}h1{font-size:1.25rem;margin:0 0 .5rem}p{color:#475569;margin:0 0 1.5rem}
button{min-height:3rem;padding:0 1.5rem;border:0;border-radius:.75rem;background:#2563eb;color:#fff;font:inherit;font-weight:600}
</style></head><body><main><h1>No internet connection</h1><p>Please check your connection and try again.</p>
<button onclick="location.reload()">Try again</button></main></body></html>`

self.addEventListener("install", () => self.skipWaiting())

self.addEventListener("activate", (event) => {
	event.waitUntil(
		caches
			.keys()
			.then((names) => Promise.all(names.filter((n) => n.startsWith("workdesk-") && n !== CACHE).map((n) => caches.delete(n))))
			.then(() => self.clients.claim()),
	)
})

async function fromCache(request) {
	const cache = await caches.open(CACHE)
	const stored = await cache.match(request)
	if (stored) return stored
	const response = await fetch(request)
	if (response.ok && response.type === "basic") {
		await cache.put(request, response.clone())
		const all = await cache.keys() // oldest first
		await Promise.all(all.slice(0, Math.max(0, all.length - KEEP)).map((old) => cache.delete(old)))
	}
	return response
}

self.addEventListener("fetch", (event) => {
	const { request } = event
	const url = new URL(request.url)
	if (request.method !== "GET" || url.origin !== self.location.origin) return
	if (request.mode === "navigate" && (url.pathname === "/workdesk" || url.pathname.startsWith("/workdesk/"))) {
		const notice = () => new Response(OFFLINE, { status: 503, headers: { "Content-Type": "text/html; charset=utf-8" } })
		event.respondWith(fetch(request).catch(notice))
	} else if (url.pathname.startsWith(FILES)) {
		event.respondWith(fromCache(request))
	}
})
