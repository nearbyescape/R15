/* KorouX replaced an earlier app on this domain that installed a service worker. Browsers that still
   run it fetch this file when they check for an update; this version removes itself and reloads the
   open tabs so they get the current site. KorouX does not use a service worker. */
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.map((k) => caches.delete(k)));
    await self.registration.unregister();
    const tabs = await self.clients.matchAll({ type: "window" });
    tabs.forEach((tab) => tab.navigate(tab.url));
  })());
});
