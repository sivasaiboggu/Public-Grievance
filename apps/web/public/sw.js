const CACHE="gg-offline-v1";
self.addEventListener("install", event=>{
 event.waitUntil(caches.open(CACHE).then(cache=>cache.add("/offline.html")));
});
self.addEventListener("activate",event=>{
 event.waitUntil(self.clients.claim());
});
self.addEventListener("fetch",event=>{
 const request=event.request;
 // Never cache authenticated responses, report pages, API calls or evidence.
 if(request.mode!=="navigate"||request.method!=="GET"||new URL(request.url).origin!==self.location.origin)return;
 event.respondWith(fetch(request).catch(()=>caches.match("/offline.html")));
});
