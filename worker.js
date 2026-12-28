self.oninstall = (e) =>
  e.waitUntil(
    caches
      .open(version)
      .then((c) =>
        c.addAll(files.map((f) => new Request(f, { cache: "reload" }))),
      )
      .then(() => self.skipWaiting()),
  );
self.onactivate = (e) =>
  e.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((k) => k.startsWith("takt-") && k !== version)
            .map((k) => caches.delete(k)),
        ),
      )
      .then(() => clients.claim()),
  );
self.onfetch = (e) => {
  if (!e.request.url.startsWith(self.registration.scope)) return;
  e.respondWith(
    caches.open(version).then(async (c) => {
      const hit = await c.match(e.request, { ignoreSearch: true });
      if (e.request.mode === "navigate") {
        try {
          const page = await fetch(e.request, { cache: "no-cache" });
          if (page.ok) return page;
        } catch {}
      }
      if (e.request.url.includes("/events.json")) {
        try {
          const r = await fetch(e.request, { cache: "no-store" });
          if (r.ok && (await r.clone().json()).events.length) {
            await c.put(e.request, r.clone());
            return r;
          }
        } catch {}
      }
      return hit || fetch(e.request);
    }),
  );
};
